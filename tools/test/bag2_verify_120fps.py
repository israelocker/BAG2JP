"""Anti-bias 120 FPS capture and frame-by-frame verification harness for BAG2JP.

Captures real moving gameplay (1P -Downs 0 or 2P VS Comet -Downs 1, root == 0x0F / 15)
using ddagrab=framerate=120 + h264_nvenc on WinSta0\\Default, then computes the 6
PASS/FAIL gates (G1-G6) and exports zoomed 4-frame strips for visual inspection.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes
import json
import pathlib
import shutil
import subprocess
import sys
import time
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = pathlib.Path(r"D:\Dev\Recomp\BAG2JP")
EXP_DIR = pathlib.Path(r"D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb")
FFMPEG_WGC = pathlib.Path(r"D:\Dev\Tools\ffmpeg-wgc\ffmpeg-n8.1-latest-win64-gpl-8.1\bin\ffmpeg.exe")
FFPROBE_EXE = pathlib.Path(r"D:\ffmpeg\bin\ffprobe.exe")
INVOKE_PS1 = pathlib.Path(r"D:\Dev\interactive-launcher\Invoke-Interactive.ps1")
BAG2_RUN_PS1 = pathlib.Path(r"D:\Dev\Tools\winshot\bag2_run.ps1")
WORK_ROOT = REPO_ROOT / "_work" / "verify_120fps"


def _get_bag2_client_rect() -> tuple[int, int, int, int] | None:
    user32 = ctypes.windll.user32
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
    found: list[tuple[int, int, int, int]] = []

    def cb(hwnd: int, _lp: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        buf = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, buf, 256)
        if "BAG2JP" in buf.value:
            rc = ctypes.wintypes.RECT()
            if user32.GetClientRect(hwnd, ctypes.byref(rc)):
                pt = ctypes.wintypes.POINT(0, 0)
                user32.ClientToScreen(hwnd, ctypes.byref(pt))
                w = (rc.right - rc.left) & ~1
                h = (rc.bottom - rc.top) & ~1
                if w >= 320 and h >= 240:
                    found.append((max(0, pt.x), max(0, pt.y), w, h))
                    return False
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return found[0] if found else None


def _run_interactive(exe: str, args: str, cwd: str) -> dict[str, Any]:
    cmd = [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        f'& "{INVOKE_PS1}" -FilePath "{exe}" -ArgumentList \'{args}\' -WorkingDirectory "{cwd}"',
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    for line in reversed(res.stdout.splitlines()):
        if line.strip().startswith("{") or '"ok"' in line:
            try:
                return json.loads(res.stdout[res.stdout.find("{") :])
            except Exception:
                pass
    return {"raw_stdout": res.stdout, "raw_stderr": res.stderr, "returncode": res.returncode}


def _parse_perf_log(perf_path: pathlib.Path) -> dict[str, Any]:
    if not perf_path.exists():
        return {"rows": 0, "root_f_seconds": 0, "has_practice_19": False, "vbl_drops_in_f": 0, "max_cpu_1core_in_f": 0.0}
    lines = perf_path.read_text(encoding="utf-8", errors="replace").splitlines()
    rows = []
    for l in lines:
        parts = l.split()
        if len(parts) >= 10 and parts[0].isdigit():
            t = int(parts[0])
            vbl = int(parts[1])
            root = parts[2].upper()
            cpu1 = float(parts[4])
            gpu3d = float(parts[8])
            rows.append((t, vbl, root, cpu1, gpu3d))
    f_rows = [r for r in rows if r[2] == "F"]
    has_19 = any(r[2] == "19" for r in rows)
    vbl_drops = sum(1 for r in f_rows if r[1] < 58)
    max_cpu1 = max((r[3] for r in f_rows), default=0.0)
    mean_cpu1 = float(np.mean([r[3] for r in f_rows])) if f_rows else 0.0
    mean_gpu = float(np.mean([r[4] for r in f_rows])) if f_rows else 0.0
    return {
        "rows": len(rows),
        "root_f_seconds": len(f_rows),
        "has_practice_19": has_19,
        "vbl_drops_in_f": vbl_drops,
        "max_cpu_1core_in_f": round(max_cpu1, 2),
        "mean_cpu_1core_in_f": round(mean_cpu1, 2),
        "mean_gpu3d_in_f": round(mean_gpu, 2),
    }


def _parse_pacer_log(pacer_path: pathlib.Path) -> dict[str, Any]:
    if not pacer_path.exists():
        return {"frames": 0, "p99_ms": 0.0, "gt33_count": 0}
    deltas = []
    for l in pacer_path.read_text(encoding="utf-8", errors="replace").splitlines()[300:]:
        parts = l.split()
        if len(parts) == 3:
            deltas.append(int(parts[1]) / 1000.0)
    if not deltas:
        return {"frames": 0, "p99_ms": 0.0, "gt33_count": 0}
    arr = np.sort(np.array(deltas, dtype=np.float64))
    return {
        "frames": len(arr),
        "p50_ms": round(float(arr[len(arr) // 2]), 3),
        "p99_ms": round(float(arr[int(len(arr) * 0.99)]), 3),
        "max_ms": round(float(arr[-1]), 3),
        "gt33_count": int(np.sum(arr > 33.0)),
    }


def cmd_capture(args: argparse.Namespace) -> int:
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    out_dir = WORK_ROOT / args.tag
    out_dir.mkdir(parents=True, exist_ok=True)
    pacer_log = out_dir / "pacer.log"
    perf_dst = out_dir / "bag2jp_perf.log"
    video_dst = out_dir / "video_120fps.mp4"

    subprocess.run(["powershell.exe", "-Command", "Stop-Process -Name BAG2JP -Force -ErrorAction SilentlyContinue"], check=False)
    time.sleep(0.8)

    ps_args = f'-NoProfile -ExecutionPolicy Bypass -File "{BAG2_RUN_PS1}" -Tag "{args.tag}" -Downs {args.downs} -Env "PSX_PACER_LOG={pacer_log}"'
    print(f"[capture] Launching BAG2JP (-Downs {args.downs}) via Invoke-Interactive...")
    _run_interactive("powershell.exe", ps_args, str(REPO_ROOT))

    # Poll bag2jp_perf.log for root == F (15)
    perf_src = EXP_DIR / "bag2jp_perf.log"
    t0 = time.time()
    entered_f = False
    while time.time() - t0 < 115.0:
        if perf_src.exists():
            info = _parse_perf_log(perf_src)
            if info["has_practice_19"]:
                print("[capture] ERROR: Entered Practice mode (root=19), aborting!", file=sys.stderr)
                return 2
            if info["root_f_seconds"] >= 2:
                entered_f = True
                break
        time.sleep(1.0)

    if not entered_f:
        print("[capture] ERROR: Did not reach root=F (15) within 70s", file=sys.stderr)
        return 2

    rect = _get_bag2_client_rect()
    if rect is None:
        print("[capture] ERROR: Could not find visible BAG2JP window rect", file=sys.stderr)
        return 2
    x, y, w, h = rect
    w = w & ~1
    h = h & ~1
    print(f"[capture] Found BAG2JP client rect: x={x} y={y} w={w} h={h}. Starting dxcam 120fps for {args.seconds}s...")

    import dxcam
    import queue
    import threading
    import traceback
    ctypes.windll.winmm.timeBeginPeriod(1)
    cam = None
    ff_proc = None
    err_log = out_dir / "capture_error.log"
    ff_err_log = out_dir / "ffmpeg_err.log"
    err_log.unlink(missing_ok=True)
    try:
        cam = dxcam.create()
        mon_w = ctypes.windll.user32.GetSystemMetrics(0)
        mon_h = ctypes.windll.user32.GetSystemMetrics(1)
        x0 = max(0, min(x, mon_w - 2))
        y0 = max(0, min(y, mon_h - 2))
        w = (min(mon_w, x0 + w) - x0) & ~1
        h = (min(mon_h, y0 + h) - y0) & ~1
        ff_cmd = [
            str(FFMPEG_WGC), "-loglevel", "error", "-nostats", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "120", "-i", "-",
            "-pix_fmt", "yuv420p", "-c:v", "h264_nvenc", "-preset", "p1", "-rc", "constqp", "-qp", "18", str(video_dst),
        ]
        got_new = 0
        total_written = 0
        with open(ff_err_log, "wb") as ff_err_f:
            ff_proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=ff_err_f, creationflags=subprocess.CREATE_NO_WINDOW | 0x00004000)
            q: queue.Queue = queue.Queue(maxsize=256)

            def _writer() -> None:
                while True:
                    buf = q.get()
                    if buf is None:
                        break
                    ff_proc.stdin.write(np.ascontiguousarray(buf[y0:y0 + h, x0:x0 + w]).tobytes())

            wt = threading.Thread(target=_writer, daemon=True)
            wt.start()

            last_frame = None
            t_wait = time.perf_counter()
            while time.perf_counter() - t_wait < 3.0:
                f = cam.grab()
                if f is not None:
                    last_frame = f
                    break
                time.sleep(0.002)
            if last_frame is not None:
                n_frames = int(args.seconds * 120)
                t0 = time.perf_counter()
                step = 1.0 / 120.0
                for idx_f in range(n_frames):
                    deadline = t0 + (idx_f + 1) * step
                    got_this = False
                    while time.perf_counter() < deadline:
                        f = cam.grab()
                        if f is not None:
                            last_frame = f
                            got_new += 1
                            got_this = True
                            break
                        time.sleep(0.001)
                    if not got_this:
                        f = cam.grab()
                        if f is not None:
                            last_frame = f
                            got_new += 1
                    q.put(last_frame)
                    total_written += 1
                    rem = deadline - time.perf_counter()
                    if rem > 0.002:
                        time.sleep(rem - 0.001)
            q.put(None)
            wt.join(timeout=10)
        (out_dir / "capture_debug.log").write_text(f"x0={x0} y0={y0} w={w} h={h} got_new={got_new} total_written={total_written}\n", encoding="utf-8")
    except Exception:
        err_log.write_text(traceback.format_exc(), encoding="utf-8")
    finally:
        if cam is not None:
            try: cam.stop()
            except Exception: pass
        if ff_proc is not None:
            try:
                if ff_proc.stdin: ff_proc.stdin.close()
                ff_proc.wait(timeout=30)
            except Exception: pass
        ctypes.windll.winmm.timeEndPeriod(1)

    if perf_src.exists():
        shutil.copy2(perf_src, perf_dst)
    subprocess.run(["powershell.exe", "-Command", "Stop-Process -Name BAG2JP -Force -ErrorAction SilentlyContinue"], check=False)
    print(f"[capture] Done: {video_dst} ({video_dst.stat().st_size if video_dst.exists() else 0} bytes)")
    return 0 if video_dst.exists() and video_dst.stat().st_size > 100000 else 1


def _phase_corr_shift(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    fa = np.fft.rfft2(a - np.mean(a))
    fb = np.fft.rfft2(b - np.mean(b))
    cross = fa * np.conj(fb)
    mag = np.abs(cross) + 1e-9
    cc = np.fft.irfft2(cross / mag, s=a.shape)
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    h, w = a.shape
    dy = float(iy - h if iy > h // 2 else iy)
    dx = float(ix - w if ix > w // 2 else ix)
    return dx, dy


def _laplacian_energy(img: np.ndarray) -> float:
    f = img.astype(np.float32)
    lap = -4.0 * f[1:-1, 1:-1] + f[:-2, 1:-1] + f[2:, 1:-1] + f[1:-1, :-2] + f[1:-1, 2:]
    return float(np.mean(np.abs(lap)))


def cmd_analyze(args: argparse.Namespace) -> int:
    out_dir = WORK_ROOT / args.tag
    video_path = out_dir / "video_120fps.mp4"
    perf_path = out_dir / "bag2jp_perf.log"
    pacer_path = out_dir / "pacer.log"
    strips_dir = out_dir / "strips"
    strips_dir.mkdir(parents=True, exist_ok=True)

    # Gate 1: ffprobe PTS
    ffp = FFPROBE_EXE if FFPROBE_EXE.exists() else "ffprobe"
    res = subprocess.run(
        [str(ffp), "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(video_path)],
        capture_output=True, text=True, check=True,
    )
    pts = [float(x) for x in res.stdout.splitlines() if x.strip()]
    dur = pts[-1] - pts[0]
    dts_ms = [(pts[i + 1] - pts[i]) * 1000.0 for i in range(len(pts) - 1)]
    captured_fps = (len(pts) - 1) / dur
    max_pts_gap_ms = max(dts_ms)

    # Gate 2 & 6: perf & pacer
    perf_info = _parse_perf_log(perf_path)
    pacer_info = _parse_pacer_log(pacer_path)

    # Decode 6s slice (from t=6s to t=12s) at 640x360 gray for motion analysis
    w_s, h_s = 640, 360
    raw_gray = subprocess.run(
        [str(FFMPEG_WGC), "-v", "error", "-ss", "6", "-t", "6", "-i", str(video_path), "-vf", f"scale={w_s}:{h_s}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    ).stdout
    frames = np.frombuffer(raw_gray, dtype=np.uint8).reshape(-1, h_s, w_s)
    roi3d = frames[:, int(h_s * 0.15) : int(h_s * 0.78), int(w_s * 0.15) : int(w_s * 0.85)]
    roihud = frames[:, int(h_s * 0.80) : int(h_s * 0.96), int(w_s * 0.10) : int(w_s * 0.90)]

    mads = [float(np.mean(np.abs(roi3d[i].astype(np.float32) - roi3d[i - 1].astype(np.float32)))) for i in range(1, len(roi3d))]
    unique_count = sum(1 for m in mads if m > 0.35)
    unique_visual_fps = unique_count / (len(mads) / captured_fps)

    # Static run length
    max_static_run = 0
    cur_static = 0
    for m in mads:
        if m <= 0.35:
            cur_static += 1
            max_static_run = max(max_static_run, cur_static)
        else:
            cur_static = 0

    # Gate 4: phase-correlation motion vectors
    vecs = []
    for i in range(1, len(roi3d)):
        dx, dy = _phase_corr_shift(roi3d[i - 1].astype(np.float32), roi3d[i].astype(np.float32))
        mag = float(np.hypot(dx, dy))
        if mag > 0.15:
            vecs.append((i, dx, dy, mag))
    reversals = 0
    for k in range(1, len(vecs)):
        _, dx0, dy0, m0 = vecs[k - 1]
        _, dx1, dy1, m1 = vecs[k]
        if (dx0 * dx1 + dy0 * dy1) < -0.1 * m0 * m1:
            reversals += 1
    sign_reversal_rate = (reversals / max(1, len(vecs) - 1)) * 100.0
    mags = [v[3] for v in vecs]
    motion_step_cv = float(np.std(mags) / (np.mean(mags) + 1e-9)) if mags else 999.0

    # Gate 5: Laplacian energy ratio (odd vs even frames as proxy for gen vs real)
    laps_3d = [_laplacian_energy(roi3d[i]) for i in range(len(roi3d))]
    laps_hud = [_laplacian_energy(roihud[i]) for i in range(len(roihud))]
    lap_ratio_3d = float(np.mean(laps_3d[1::2]) / (np.mean(laps_3d[0::2]) + 1e-9))
    lap_ratio_hud = float(np.mean(laps_hud[1::2]) / (np.mean(laps_hud[0::2]) + 1e-9))

    # Export 4-frame zoomed strips at peak MAD window
    peak_i = int(np.argmax(mads)) + 1
    peak_t = 6.0 + max(0, peak_i - 1) / captured_fps
    rgb_raw = subprocess.run(
        [str(FFMPEG_WGC), "-v", "error", "-ss", f"{peak_t:.3f}", "-i", str(video_path), "-frames:v", "4", "-vf", "scale=1280:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True,
    ).stdout
    rgb_frames = np.frombuffer(rgb_raw, dtype=np.uint8).reshape(4, -1, 1280, 3)
    rh = rgb_frames.shape[1]

    def save_strip(y0: int, y1: int, x0: int, x1: int, out_png: pathlib.Path, label: str) -> None:
        crops = [Image.fromarray(rgb_frames[k, y0:y1, x0:x1]).resize((360, 270), Image.Resampling.NEAREST) for k in range(4)]
        canvas = Image.new("RGB", (360 * 4, 290), (20, 20, 20))
        draw = ImageDraw.Draw(canvas)
        for k, im in enumerate(crops):
            canvas.paste(im, (k * 360, 20))
            draw.text((k * 360 + 8, 4), f"{label} +{k*8.33:.2f}ms", fill=(255, 255, 0))
        canvas.save(out_png)

    save_strip(int(rh * 0.25), int(rh * 0.72), 360, 920, strips_dir / "dancer_strip.png", "3D")
    save_strip(int(rh * 0.80), int(rh * 0.96), 120, 1160, strips_dir / "hud_strip.png", "HUD")

    gates = {
        "G1_capture_integrity": captured_fps >= 118.0 and max_pts_gap_ms <= 25.0,
        "G2_real_moving_gameplay": perf_info["root_f_seconds"] >= 25 and not perf_info["has_practice_19"],
        "G3_unique_visual_fps": unique_visual_fps >= 110.0,
        "G4_forward_monotonic": sign_reversal_rate < 5.0 and motion_step_cv < 0.35 and max_static_run <= 1,
        "G5_laplacian_ratio": (0.80 <= lap_ratio_3d <= 1.25) and (0.80 <= lap_ratio_hud <= 1.25),
        "G6_zero_slowdowns": perf_info["vbl_drops_in_f"] == 0 and perf_info["max_cpu_1core_in_f"] < 75.0 and pacer_info["gt33_count"] == 0,
    }
    verdict = {
        "tag": args.tag,
        "captured_fps": round(captured_fps, 2),
        "max_pts_gap_ms": round(max_pts_gap_ms, 2),
        "unique_visual_fps": round(unique_visual_fps, 2),
        "max_static_run": max_static_run,
        "sign_reversal_rate_pct": round(sign_reversal_rate, 2),
        "motion_step_cv": round(motion_step_cv, 3),
        "lap_ratio_3d": round(lap_ratio_3d, 3),
        "lap_ratio_hud": round(lap_ratio_hud, 3),
        "perf": perf_info,
        "pacer": pacer_info,
        "gates": gates,
        "all_pass": all(gates.values()),
    }
    (out_dir / "verdict.json").write_text(json.dumps(verdict, indent=2), encoding="utf-8")
    print(json.dumps(verdict, indent=2))
    return 0 if verdict["all_pass"] else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("--tag", required=True)
    c.add_argument("--downs", type=int, default=0)
    c.add_argument("--seconds", type=int, default=32)
    a = sub.add_parser("analyze")
    a.add_argument("--tag", required=True)
    ns = ap.parse_args()
    return cmd_capture(ns) if ns.cmd == "capture" else cmd_analyze(ns)


if __name__ == "__main__":
    raise SystemExit(main())
