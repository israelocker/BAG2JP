#!/usr/bin/env python3
"""BAG2JP Performance Auditor (static + live runtime metrics for low-end/iGPU tuning).

Usage:
    py -3.13 tools/perf/bag2_perf_audit.py --game-dir "D:/Games/Bust A Groove 2 (Japan)/BAG2JP-exp-8mb" --seconds 12
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

LAUNCHER = Path(r"D:\Dev\interactive-launcher\Invoke-Interactive.ps1")
GL_RENDERER = Path(r"D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP\psxrecomp\runtime\src\gpu_gl_renderer.c")
HD_TEX_CPP = Path(r"D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP\psxrecomp\runtime\src\gpu_hd_textures.cpp")


def static_audit(game_dir: Path) -> dict:
    res: dict = {"opengl_hotspots": {}, "hd_pack": {}, "settings": {}, "external_tools": {}}
    if GL_RENDERER.exists():
        txt = GL_RENDERER.read_text(encoding="utf-8", errors="replace")
        for fn in ("glReadPixels", "glFinish", "glFlush", "glGenerateMipmap", "glTexSubImage2D", "glTexImage2D"):
            res["opengl_hotspots"][fn] = len(re.findall(rf"\b{fn}\b", txt))
    tex_dir = game_dir / "mods" / "texture-packs"
    if tex_dir.exists():
        pngs = list(tex_dir.rglob("*.png"))
        total_bytes = sum(p.stat().st_size for p in pngs)
        res["hd_pack"] = {
            "png_count": len(pngs),
            "disk_mb": round(total_bytes / 1048576.0, 2),
        }
    settings_path = game_dir / "settings.toml"
    if settings_path.exists():
        raw = settings_path.read_text(encoding="utf-8", errors="replace")
        for key in (
            "internal_resolution", "texture_filtering", "texture_lod",
            "anisotropic_filtering", "fmv_filter", "geometry_correction",
            "frame_interpolation", "vsync", "render_thread", "present_thread",
        ):
            m = re.search(rf"^\s*{key}\s*=\s*(.+)$", raw, re.MULTILINE)
            res["settings"][key] = m.group(1).strip() if m else "(inherited from game.toml)"
    for tool in ("PresentMon", "PresentMon-2.0.0-x64", "renderdoccmd"):
        res["external_tools"][tool] = bool(shutil.which(tool))
    return res


def live_audit(game_dir: Path, seconds: int) -> dict:
    exe = game_dir / "BAG2JP.exe"
    if not exe.exists():
        return {"error": f"Missing {exe}"}

    ps_launch = [
        "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(LAUNCHER),
        "-FilePath", str(exe),
        "-ArgumentList", "--no-launcher",
        "-WorkingDirectory", str(game_dir),
    ]
    out = subprocess.check_output(ps_launch, text=True, stderr=subprocess.STDOUT)
    j0, j1 = out.find("{"), out.rfind("}")
    info = json.loads(out[j0:j1 + 1]) if j0 >= 0 and j1 > j0 else {}
    if not info.get("ok") or not info.get("pid"):
        return {"error": "Launch failed", "launch": info}

    pid = int(info["pid"])
    samples = []
    try:
        ps_loop = (
            f"$t0 = [DateTime]::UtcNow; $end = $t0.AddSeconds({seconds}); "
            "while ([DateTime]::UtcNow -lt $end) { "
            f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
            "if (-not $p) { break }; "
            "$t = [math]::Round(([DateTime]::UtcNow - $t0).TotalSeconds, 2); "
            "[pscustomobject]@{ "
            "t=$t; ws_mb=[math]::Round($p.WorkingSet64/1MB,1); "
            "priv_mb=[math]::Round($p.PrivateMemorySize64/1MB,1); "
            "cpu_s=[math]::Round($p.CPU,2); threads=$p.Threads.Count; gpu_pct=0.0 "
            "} | ConvertTo-Json -Compress; "
            "Start-Sleep -Milliseconds 500 }"
        )
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_loop],
            capture_output=True, text=True, timeout=seconds + 15,
        )
        for line in r.stdout.splitlines():
            line = line.strip()
            if line.startswith("{"):
                samples.append(json.loads(line))
    finally:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", f"Stop-Process -Id {pid} -Force -ErrorAction SilentlyContinue"],
            capture_output=True,
        )

    if not samples:
        return {"error": "No samples collected", "pid": pid}

    return {
        "pid": pid,
        "sample_count": len(samples),
        "peak_ws_mb": max(s["ws_mb"] for s in samples),
        "peak_priv_mb": max(s["priv_mb"] for s in samples),
        "avg_gpu_pct": round(sum(s["gpu_pct"] for s in samples) / len(samples), 1),
        "peak_gpu_pct": max(s["gpu_pct"] for s in samples),
        "max_threads": max(s["threads"] for s in samples),
        "cpu_seconds_used": round(samples[-1]["cpu_s"] - samples[0]["cpu_s"], 2),
        "samples": samples,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-dir", default=r"D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb")
    ap.add_argument("--seconds", type=int, default=10)
    ap.add_argument("--out", default=r"D:\Dev\Recomp\BAG2JP\_work\perf\audit_latest.json")
    args = ap.parse_args()

    game_dir = Path(args.game_dir)
    report = {
        "game_dir": str(game_dir),
        "static": static_audit(game_dir),
        "live": live_audit(game_dir, args.seconds),
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"static": report["static"], "live": {k: v for k, v in report["live"].items() if k != "samples"}}, indent=2))
    print(f"Saved full report to {out_path}")


if __name__ == "__main__":
    main()
