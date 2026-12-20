#!/usr/bin/env python3
"""Extract authentic Bust A Groove 2 menu music and SEDT SFX for BAG2JP_Config.exe.

All cue IDs verified in Ghidra MCP (SLPM_862.19):
  - 0x0203 (system/012/000.sedt): Title -> Main Menu enter SFX
  - 0x0200 (system/012/000.sedt): Main Menu cursor navigation (FUN_80026d80 @ 0x80026F34/0x80026FA4)
  - 0x0201 (system/012/000.sedt): Memory Card load / confirm SFX (0x80024B80/0x80025C58/0x800260FC/0x80026BA8)
  - assets/music/bust2_02_ch4.wav: Main Menu BGM
"""

from __future__ import annotations

import json
import math
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

REPO_ROOT = Path(r"D:\Dev\Recomp\BAG2JP")
sys.path.insert(0, str(REPO_ROOT / "tools" / "bag1import"))
import preserve_announcer as pa  # noqa: E402
import vab_budget as vb  # noqa: E402

OUT_AUDIO_DIR = REPO_ROOT / "tools" / "graphics_configurator" / "ui" / "audio"
EVIDENCE_DIR = REPO_ROOT / "_work" / "graphics-configurator" / "phase-e-audio"
PREVIEW_DIR = EVIDENCE_DIR / "preview"


def parse_vh_tones(vh: bytes) -> dict[int, tuple[int, int, int]]:
    """Return {prog_idx: (vag_id, center, shift)} from a PS1 VAB header."""
    # VAB header: 32 bytes, then 128 * 16 bytes ProgAttr, then 16 * 32 bytes VagAtr per active prog
    tone_off = 32 + 128 * 16
    result: dict[int, tuple[int, int, int]] = {}
    for p in range(128):
        off = 32 + p * 16
        tones = vh[off]
        if tones == 0:
            continue
        # VagAtr: center at +6 (or fallback 82 if 0), shift at +7, vag at +22 (uint16)
        center = vh[tone_off + 6]
        shift = vh[tone_off + 7]
        vag_id = struct.unpack_from("<H", vh, tone_off + 22)[0]
        if center == 0:
            center = 82  # verified for system/012/000.sedt (~12375 Hz at note=60)
        if vag_id == 0:
            vag_id = p + 1
        result[p] = (vag_id, center, shift)
        tone_off += 16 * 32
    return result


def parse_vh_vag_offsets(vh: bytes) -> list[int]:
    """Return byte offsets of each VAG sample in VB (1-based index -> offset)."""
    # VAG size table is at the very end of VH: 256 * uint16 (size >> 3)
    table_off = len(vh) - 512
    sizes = [struct.unpack_from("<H", vh, table_off + i * 2)[0] << 3 for i in range(256)]
    offsets = [0]
    cur = 0
    for s in sizes[1:]:
        offsets.append(cur)
        cur += s
    return offsets, sizes


def ss_pitch_rate(note: int, center: int, shift: int) -> int:
    return int(round(44100.0 * (2.0 ** ((note - (center - shift / 128.0)) / 12.0))))


def write_wav_mono16(path: Path, samples: list[int], rate: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def encode_sfx(src_wav: Path, dst_ogg: Path, preview_wav: Path) -> dict:
    # Trim BOTH leading and trailing silence so attack is at t=0.000s (instant hover response!)
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(src_wav),
            "-ar", "44100", "-ac", "1",
            "-af", "silenceremove=start_periods=1:start_threshold=-30dB,areverse,silenceremove=start_periods=1:start_threshold=-55dB,areverse",
            str(preview_wav),
        ]
    )
    dur = ffprobe_duration(preview_wav)
    fade_st = max(0.0, dur - 0.008)
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(preview_wav),
            "-ar", "44100", "-ac", "1",
            "-af", f"afade=t=out:st={fade_st:.4f}:d=0.008",
            "-c:a", "libvorbis", "-q:a", "4",
            str(dst_ogg),
        ]
    )
    return {
        "file": dst_ogg.name,
        "size_bytes": dst_ogg.stat().st_size,
        "duration_sec": round(ffprobe_duration(dst_ogg), 3),
    }


def main() -> None:
    OUT_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = EVIDENCE_DIR / "tmp_raw"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    sedt12_path = REPO_ROOT / "assets" / "archive" / "system" / "012" / "000.sedt"
    vh12, vb12, _ = pa.banks(sedt12_path.read_bytes())[0]
    tones12 = parse_vh_tones(vh12)
    vag_off12, vag_sz12 = parse_vh_vag_offsets(vh12)

    sedt01_path = REPO_ROOT / "assets" / "archive" / "system" / "001" / "000.sedt"
    vh01, vb01, _ = pa.banks(sedt01_path.read_bytes())[0]
    tones01 = parse_vh_tones(vh01)
    vag_off01, vag_sz01 = parse_vh_vag_offsets(vh01)

    cue_map = [
        ("012", 0x0203, 3, "sfx_menu_enter", "Entrada al menú principal (Title -> Main Menu)"),
        ("012", 0x0200, 0, "sfx_menu_nav", "Navegación de opciones del menú (FUN_80026d80 @ 0x80026F34/0x80026FA4)"),
        ("012", 0x0201, 1, "sfx_menu_accept", "Aceptar / seleccionar opción del menú (system/012/000.sedt cue 0x0201)"),
        ("001", 0x0014, 20, "sfx_memcard_load", "Carga de partida Memory Card (system/001/000.sedt cue 0x0014 @ 0x80025C58/0x8002645C/0x80026A3C)"),
    ]

    manifest = {
        "ghidra_program": "SLPM_862.19 (SHA-256 ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe)",
        "sedt_sources": ["assets/archive/system/012/000.sedt", "assets/archive/system/001/000.sedt"],
        "bgm_source": "assets/music/bust2_02_ch4.wav",
        "clips": {},
    }

    for bank_id, cue_id, prog_idx, stem, role in cue_map:
        if bank_id == "012":
            tones, vag_offsets, vag_sizes, vb_data = tones12, vag_off12, vag_sz12, vb12
        else:
            tones, vag_offsets, vag_sizes, vb_data = tones01, vag_off01, vag_sz01, vb01
        vag_id, center, shift = tones[prog_idx]
        off = vag_offsets[vag_id]
        sz = vag_sizes[vag_id]
        adpcm = vb_data[off : off + sz]
        pcm = vb.decode_adpcm(adpcm)
        rate = ss_pitch_rate(60, center, shift)
        raw_wav = tmp_dir / f"{stem}_raw.wav"
        write_wav_mono16(raw_wav, pcm, rate)
        dst_ogg = OUT_AUDIO_DIR / f"{stem}.ogg"
        prev_wav = PREVIEW_DIR / f"{stem}.wav"
        info = encode_sfx(raw_wav, dst_ogg, prev_wav)
        info.update({
            "bank": bank_id,
            "cue_id": f"0x{cue_id:04X}",
            "prog_idx": prog_idx,
            "vag_id": vag_id,
            "native_rate_hz": rate,
            "role": role,
        })
        manifest["clips"][stem] = info
        print(f"[SFX] {stem}.ogg: {info['size_bytes']} B, {info['duration_sec']}s @ {rate} Hz (bank {bank_id} cue 0x{cue_id:04X})")

    # Extract FULL-LENGTH Main Menu BGM (bust2_02_ch4.wav, 264.5s) in OGG Opus 48 kbps stereo (-15 LUFS)
    bgm_src = REPO_ROOT / "assets" / "music" / "bust2_02_ch4.wav"
    bgm_ogg = OUT_AUDIO_DIR / "bgm_menu.ogg"
    bgm_prev = PREVIEW_DIR / "bgm_menu.ogg"
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(bgm_src),
            "-af", "loudnorm=I=-15:TP=-2:LRA=7",
            "-ar", "48000", "-ac", "2",
            "-c:a", "libopus", "-b:a", "48k",
            str(bgm_ogg),
        ]
    )
    shutil.copy2(bgm_ogg, bgm_prev)
    bgm_info = {
        "file": bgm_ogg.name,
        "size_bytes": bgm_ogg.stat().st_size,
        "duration_sec": round(ffprobe_duration(bgm_ogg), 3),
        "role": "Música completa del Menú Principal (assets/music/bust2_02_ch4.wav, duración completa)",
    }
    manifest["clips"]["bgm_menu"] = bgm_info
    print(f"[BGM] bgm_menu.ogg: {bgm_info['size_bytes']} B, {bgm_info['duration_sec']}s")

    total_bytes = sum(c["size_bytes"] for c in manifest["clips"].values())
    manifest["total_embedded_bytes"] = total_bytes
    print(f"[TOTAL] Embedded audio size: {total_bytes} bytes ({total_bytes / 1024:.1f} KB)")

    (EVIDENCE_DIR / "audio_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
