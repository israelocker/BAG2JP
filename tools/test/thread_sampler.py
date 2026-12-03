"""Poor-man's sampling profiler for a running Windows x64 process (no WPT/PDB needed).

Every interval each thread is suspended, its RIP read and resumed. Every thread is sampled,
so blocked threads show their wait syscall (e.g. ntdll!NtWaitForSingleObject); a cycle
counter filter was tried and did not separate running from waiting. RIPs inside the main
exe are mapped with an `llvm-nm` listing of the same unstripped exe; common system DLLs by
their nearest export; other modules by name.

Usage: py -3.13 tools/test/thread_sampler.py --name BAG2JP.exe --seconds 60 \
         --nm <nm.txt from `llvm-nm --defined-only -n BAG2JP.exe`> --out <dir> [--hz 500]
Writes report.txt (top functions per hot thread and overall) and samples.json.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import ctypes
import functools
import json
import re
import time
from ctypes import wintypes
from pathlib import Path

import psutil

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)

THREAD_ACCESS = 0x0002 | 0x0008 | 0x0040 | 0x0800  # suspend/resume, get context, query info, query limited
PROCESS_ACCESS = 0x0400 | 0x0010
CONTEXT_CONTROL = 0x00100001
CONTEXT_SIZE, CONTEXT_FLAGS_OFF, CONTEXT_RSP_OFF, CONTEXT_RIP_OFF = 1232, 0x30, 0x98, 0xF8

k32.OpenThread.restype = wintypes.HANDLE
k32.OpenProcess.restype = wintypes.HANDLE
k32.SuspendThread.argtypes = k32.ResumeThread.argtypes = [wintypes.HANDLE]
k32.GetThreadContext.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
k32.QueryThreadCycleTime.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_uint64)]
k32.GetThreadDescription.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)]
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                  ctypes.POINTER(ctypes.c_size_t)]


class ModuleInfo(ctypes.Structure):
    _fields_ = [("base", ctypes.c_void_p), ("size", wintypes.DWORD), ("entry", ctypes.c_void_p)]


def list_modules(pid: int) -> list[tuple[int, int, str]]:
    handle = k32.OpenProcess(PROCESS_ACCESS, False, pid)
    mods = (ctypes.c_void_p * 1024)()
    needed = wintypes.DWORD()
    psapi.EnumProcessModulesEx(handle, mods, ctypes.sizeof(mods), ctypes.byref(needed), 3)
    out = []
    for base in mods[: needed.value // ctypes.sizeof(ctypes.c_void_p)]:
        name = ctypes.create_unicode_buffer(520)
        psapi.GetModuleFileNameExW(handle, ctypes.c_void_p(base), name, 520)
        info = ModuleInfo()
        psapi.GetModuleInformation(handle, ctypes.c_void_p(base), ctypes.byref(info), ctypes.sizeof(info))
        out.append((base, info.size, name.value))
    k32.CloseHandle(handle)
    return sorted(out)


def load_nm(path: Path) -> tuple[list[int], list[str]]:
    """Text symbols (t/T) sorted by address from an `llvm-nm -n` listing."""
    addrs, names = [], []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "tT":
            addrs.append(int(parts[0], 16))
            names.append(parts[2])
    return addrs, names


# Blocking syscalls: a thread sampled here is waiting, not using CPU.
WAIT_RE = re.compile(r"!(Zw|Nt)(WaitFor|Delay|RemoveIo|AlertByThreadId)|NtUserGetMessage|NtUserMsgWaitFor|"
                     r"RtlSleepConditionVariable")
EXPORT_MODULES = {"ntdll.dll", "kernelbase.dll", "kernel32.dll", "win32u.dll", "ucrtbase.dll", "user32.dll"}


@functools.cache
def exports(path: str) -> tuple[list[int], list[str]]:
    """Export RVAs and names of a system DLL (nearest preceding export names the sample)."""
    import pefile
    pe = pefile.PE(path, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
    pairs = sorted((s.address, (s.name or b"?").decode()) for s in pe.DIRECTORY_ENTRY_EXPORT.symbols)
    return [a for a, _ in pairs], [n for _, n in pairs]


def thread_name(handle) -> str:
    text = ctypes.c_wchar_p()
    if k32.GetThreadDescription(handle, ctypes.byref(text)) >= 0 and text.value:
        return text.value
    return ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--hz", type=float, default=500)
    parser.add_argument("--nm", type=Path, required=True)
    parser.add_argument("--image-base", type=lambda s: int(s, 0), default=0x140000000)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--callers", action="store_true", help="attribute non-exe samples to an exe caller")
    parser.add_argument("--stack-bytes", type=int, default=16384)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    procs = [p for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == args.name.lower()]
    if len(procs) != 1:
        raise SystemExit(f"expected one {args.name}, found {len(procs)}")
    proc = procs[0]
    modules = list_modules(proc.pid)
    exe_base = next(b for b, _, n in modules if Path(n).name.lower() == args.name.lower())
    addrs, names = load_nm(args.nm)
    slide = exe_base - args.image_base
    mod_bases = [m[0] for m in modules]

    ctx_raw = ctypes.create_string_buffer(CONTEXT_SIZE + 16)
    ctx = (ctypes.addressof(ctx_raw) + 15) & ~15
    threads: dict[int, dict] = {}
    counts: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    # --callers: for samples outside the exe, scan the stack for the first value inside the
    # exe text (heuristic: may hit a stale pointer, but names the runtime caller of driver time).
    exe_lo, exe_hi = addrs[0] + slide, addrs[-1] + slide + 0x1000
    callers: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    proc_h = k32.OpenProcess(PROCESS_ACCESS, False, proc.pid)
    stack_buf = (ctypes.c_uint64 * (args.stack_bytes // 8))()

    def first_exe_return(rsp: int) -> int:
        got = ctypes.c_size_t()
        k32.ReadProcessMemory(proc_h, ctypes.c_void_p(rsp), stack_buf, ctypes.sizeof(stack_buf), ctypes.byref(got))
        for v in stack_buf[: got.value // 8]:
            if exe_lo <= v < exe_hi:
                return v
        return 0

    interval = 1.0 / args.hz
    deadline = time.perf_counter() + args.seconds
    ticks = 0
    while time.perf_counter() < deadline:
        t0 = time.perf_counter()
        ticks += 1
        if ticks % 200 == 1:
            for t in proc.threads():
                if t.id not in threads:
                    h = k32.OpenThread(THREAD_ACCESS, False, t.id)
                    if h:
                        threads[t.id] = {"h": h, "cyc": None, "name": thread_name(h)}
        for tid, info in threads.items():
            cyc = ctypes.c_uint64()
            if not k32.QueryThreadCycleTime(info["h"], ctypes.byref(cyc)):
                continue
            info["cyc"] = cyc.value
            if k32.SuspendThread(info["h"]) == 0xFFFFFFFF:
                continue
            ctypes.c_uint32.from_address(ctx + CONTEXT_FLAGS_OFF).value = CONTEXT_CONTROL
            ok = k32.GetThreadContext(info["h"], ctx)
            caller = 0
            if ok and args.callers:
                rip = ctypes.c_uint64.from_address(ctx + CONTEXT_RIP_OFF).value
                if not exe_lo <= rip < exe_hi:
                    caller = first_exe_return(ctypes.c_uint64.from_address(ctx + CONTEXT_RSP_OFF).value)
            k32.ResumeThread(info["h"])
            if ok:
                counts[tid][ctypes.c_uint64.from_address(ctx + CONTEXT_RIP_OFF).value] += 1
                if caller:
                    callers[tid][caller] += 1
        time.sleep(max(0.0, interval - (time.perf_counter() - t0)))

    def symbol(rip: int) -> str:
        i = bisect.bisect_right(mod_bases, rip) - 1
        if i >= 0 and rip < modules[i][0] + modules[i][1]:
            if modules[i][0] == exe_base:
                j = bisect.bisect_right(addrs, rip - slide) - 1
                return names[j] if j >= 0 else "exe?"
            mod = Path(modules[i][2]).name
            if mod.lower() in EXPORT_MODULES:
                table = exports(modules[i][2])
                j = bisect.bisect_right(table[0], rip - modules[i][0]) - 1
                return f"{mod}!{table[1][j]}" if j >= 0 else mod
            return mod
        return "?"

    overall: collections.Counter = collections.Counter()
    per_thread = {}
    total = sum(sum(c.values()) for c in counts.values()) or 1
    for tid, c in counts.items():
        funcs: collections.Counter = collections.Counter()
        for rip, n in c.items():
            funcs[symbol(rip)] += n
        overall.update(funcs)
        waiting = sum(n for f, n in funcs.items() if WAIT_RE.search(f))
        per_thread[tid] = {"name": threads[tid]["name"], "samples": sum(c.values()), "waiting": waiting,
                           "top": funcs.most_common(60)}
        if callers[tid]:
            by_caller: collections.Counter = collections.Counter()
            for rip, n in callers[tid].items():
                by_caller[symbol(rip)] += n
            per_thread[tid]["callers"] = by_caller.most_common(25)
    lines = [f"ticks={ticks} hz={args.hz} seconds={args.seconds} running_samples={total}", "", "== overall =="]
    lines += [f"{100 * n / total:6.2f}% {n:7d} {f}" for f, n in overall.most_common(50)]
    for tid, t in sorted(per_thread.items(), key=lambda kv: -kv[1]["samples"])[:8]:
        lines += ["", f"== thread {tid} '{t['name']}' samples={t['samples']} ({100 * t['samples'] / total:.1f}%) =="]
        lines += [f"{100 * n / t['samples']:6.2f}% {n:7d} {f}" for f, n in t["top"]]
    (args.out / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (args.out / "samples.json").write_text(json.dumps({str(k): v for k, v in per_thread.items()}, indent=1),
                                            encoding="utf-8")
    print("\n".join(lines[:40]))


if __name__ == "__main__":
    main()
