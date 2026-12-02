"""Sample CPU, threads, memory, GPU 3D and frame rate of one running process.

Usage: py -3.13 tools/test/perf_sample.py --name <exe> --seconds 300 --out <dir>
       [--duck-url http://127.0.0.1:2347/mcp]   (frame rate from DuckStation MCP)
Writes samples.csv (one row per second) and summary.json into --out.
GPU 3D utilisation comes from typeperf's GPU Engine counters for the PID.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

import psutil


def find_process(name: str) -> psutil.Process:
    matches = [p for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == name.lower()]
    if len(matches) != 1:
        raise SystemExit(f"expected one {name}, found {len(matches)}")
    return matches[0]


def parse_typeperf(path: Path) -> list[float]:
    """Sum every 3D engine column per row; typeperf CSV has a header and quoted values."""
    if not path.exists():
        return []
    rows = list(csv.reader(path.read_text(encoding="utf-8", errors="replace").splitlines()))
    values = []
    for row in rows[1:]:
        total = 0.0
        for cell in row[1:]:
            try:
                total += float(cell)
            except ValueError:
                pass
        values.append(total)
    return values


def summarize(column: list[float]) -> dict[str, float]:
    if not column:
        return {}
    ordered = sorted(column)
    return {"avg": round(statistics.fmean(column), 2), "max": round(max(column), 2),
            "p95": round(ordered[int(0.95 * (len(ordered) - 1))], 2), "min": round(min(column), 2)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--seconds", type=int, default=300)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--duck-url")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    proc = find_process(args.name)
    cores = psutil.cpu_count()
    gpu_csv = args.out / "gpu3d.csv"
    gpu_csv.unlink(missing_ok=True)
    counter = rf"\GPU Engine(pid_{proc.pid}_*engtype_3D)\Utilization Percentage"
    typeperf = subprocess.Popen(["typeperf", counter, "-si", "1", "-sc", str(args.seconds),
                                 "-f", "CSV", "-o", str(gpu_csv), "-y"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    duck = None
    if args.duck_url:
        sys.path.insert(0, str(Path(__file__).parent))
        from duckstation_mcp import DuckMcp
        duck = DuckMcp(args.duck_url)

    def frame() -> int | None:
        return int(duck.call("get_status")["frame_number"]) if duck else None

    threads_prev = {t.id: t.user_time + t.system_time for t in proc.threads()}
    thread_total: dict[int, float] = {}
    cpu_prev = sum(proc.cpu_times()[:2])
    psutil.cpu_percent()
    frame_prev, t_prev = frame(), time.perf_counter()
    rows = []
    for second in range(args.seconds):
        time.sleep(max(0.0, 1.0 - (time.perf_counter() - t_prev)))
        now = time.perf_counter()
        dt = now - t_prev
        cpu_now = sum(proc.cpu_times()[:2])
        threads_now = {t.id: t.user_time + t.system_time for t in proc.threads()}
        deltas = {tid: v - threads_prev.get(tid, 0.0) for tid, v in threads_now.items()}
        for tid, d in deltas.items():
            thread_total[tid] = thread_total.get(tid, 0.0) + d
        top = sorted(deltas.values(), reverse=True)[:3] + [0.0, 0.0, 0.0]
        frame_now = frame()
        fps = (frame_now - frame_prev) / dt if duck else None
        rows.append({"t": second + 1, "cpu_1core": round(100 * (cpu_now - cpu_prev) / dt, 1),
                     "cpu_machine": round(100 * (cpu_now - cpu_prev) / dt / cores, 2),
                     "sys_cpu": psutil.cpu_percent(), "ws_mb": round(proc.memory_info().rss / 2**20, 1),
                     "thread1": round(100 * top[0] / dt, 1), "thread2": round(100 * top[1] / dt, 1),
                     "thread3": round(100 * top[2] / dt, 1), "threads": len(threads_now),
                     "fps": round(fps, 2) if fps is not None else ""})
        cpu_prev, threads_prev, frame_prev, t_prev = cpu_now, threads_now, frame_now, now
    typeperf.wait(timeout=30)
    gpu = parse_typeperf(gpu_csv)
    with (args.out / "samples.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    seconds = len(rows)
    busiest = sorted(thread_total.values(), reverse=True)[:5]
    summary = {"process": args.name, "pid": proc.pid, "logical_cores": cores, "seconds": seconds,
               **{key: summarize([r[key] for r in rows]) for key in
                  ("cpu_1core", "cpu_machine", "sys_cpu", "ws_mb", "thread1", "thread2", "thread3")},
               "fps": summarize([r["fps"] for r in rows if r["fps"] != ""]),
               "gpu3d": summarize(gpu),
               "busiest_threads_avg_pct": [round(100 * v / seconds, 1) for v in busiest]}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
