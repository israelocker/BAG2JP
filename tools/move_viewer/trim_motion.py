"""Binary frame-range trimmer for BAG2/BAG1 001.bin delta-compressed animations.

Uses the Ghidra-verified `motion_codec` and `animlib` layout so trimmed motions
shrink proportionally in bytes, preserve valid delta streams and shifted events,
and load cleanly in the native BAG2JP runtime.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BAG1IMPORT_DIR = ROOT / "tools" / "bag1import"
if str(BAG1IMPORT_DIR) not in sys.path:
    sys.path.insert(0, str(BAG1IMPORT_DIR))

import animlib  # noqa: E402
import motion_codec  # noqa: E402


POSE_HOLD_INFO_HDR = bytes.fromhex("000004000001000000000000")


def trim_motion_bytes(
    raw_motion: bytes,
    start_frame: int,
    end_frame: int,
    *,
    recenter_xz: bool = True,
    info_hdr_override: bytes | None = None,
) -> bytes:
    """Trim `raw_motion` to [start_frame, end_frame] (inclusive) and re-encode.

    Aligns the slice to the motion's native keyframe step, optionally re-centers
    root X/Z translation to 0 at the start of the slice, and filters/shifts
    all info-block events into the new frame range.
    """
    dec = motion_codec.decode(raw_motion)
    total = int(dec["frames"])
    step = max(1, int(dec["step"]))
    total_keys = motion_codec.keyframes(total, step)

    s_f = max(0, min(int(start_frame), max(0, total - 1)))
    e_f = max(s_f + step, min(int(end_frame), total))

    k0 = min(s_f // step, total_keys - 2)
    k1 = min(max(k0 + 1, (e_f + step - 1) // step), total_keys - 1)
    new_keys = k1 - k0 + 1
    if step <= 1:
        new_frames = new_keys
    else:
        new_frames = max(2, (new_keys - 2) * step + 2)

    # Slice root translation and optionally re-center X/Z
    trans = [list(axis[k0:k1 + 1]) for axis in dec["translation"]]
    if recenter_xz and trans and trans[0]:
        x0 = trans[0][0]
        z0 = trans[2][0]
        trans[0] = [((v - x0 + 0x8000) % 0x10000) - 0x8000 for v in trans[0]]
        trans[2] = [((v - z0 + 0x8000) % 0x10000) - 0x8000 for v in trans[2]]

    rots = [[list(axis[k0:k1 + 1]) for axis in bone] for bone in dec["rotations"]]
    # Clear opaque tails since we are slicing to a new keyframe count
    empty_tails = [b""] * (3 * (1 + len(rots)))

    new_dec = {
        "offset": dec["offset"],
        "frames": new_frames,
        "step": step,
        "bones": dec["bones"],
        "translation": trans,
        "rotations": rots,
        "tails": empty_tails,
    }

    # Build stream body first so we know exact info offset
    a = dec["offset"]
    dummy_prefix = bytearray(raw_motion[:a + 4])
    struct.pack_into("<H", dummy_prefix, 4, new_frames)
    encoded_with_prefix = motion_codec.encode(new_dec, bytes(dummy_prefix))
    stream_body = encoded_with_prefix[a + 4:]
    # Pad stream_body to 4-byte boundary before info block
    pad = (-len(stream_body)) & 3
    if pad:
        stream_body += b"\x00" * pad

    # Rebuild info block (header + filtered/shifted events + u16 terminator)
    info_hdr, events, _old_off, _old_end = animlib.info(raw_motion)
    if info_hdr_override is not None:
        info_hdr = info_hdr_override
    start_actual = k0 * step
    end_actual = start_actual + new_frames
    ev_bytes = bytearray()
    for ev_type, ev_frame, ev_val in events:
        if start_actual <= ev_frame <= end_actual:
            ev_bytes += struct.pack("<HHH", ev_type, ev_frame - start_actual, ev_val)
    ev_bytes += struct.pack("<H", 0)
    info_block = bytes(info_hdr) + bytes(ev_bytes)
    info_pad = (-len(info_block)) & 3
    if info_pad:
        info_block += b"\x00" * info_pad

    # Write relative offset from `a` to info_block at `prefix[a:a+4]`
    prefix = bytearray(dummy_prefix)
    struct.pack_into("<I", prefix, a, 4 + len(stream_body))
    return bytes(prefix) + stream_body + info_block


def estimate_trimmed_size(
    raw_motion: bytes,
    start_frame: int,
    end_frame: int,
    *,
    recenter_xz: bool = True,
) -> int:
    """Return exact byte length of the trimmed motion."""
    return len(trim_motion_bytes(raw_motion, start_frame, end_frame, recenter_xz=recenter_xz))
