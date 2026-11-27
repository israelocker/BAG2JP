"""Fase D: Encode BAG3 ``ANM\\x00`` animations into BAG2 101-slot ``motions_bag2.bin`` banks.

Maps the 19 primary BAG3 humanoid bones to BAG2's 19 motion tracks (0..18) and
maps BAG3's 47 ``.anm`` files to BAG2's 101 role slots (WAIT, Grid, Solo, Attack,
Miss, Win/Lose, etc.) using ``tools/bag1import/motion_codec.encode``.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools" / "bag1import") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools" / "bag1import"))

import motion_codec  # noqa: E402
from tools.move_viewer import bag3_codec  # noqa: E402

EMPTY_ANIM = b"\x00\x00\x00\x00"
BAG2_SLOTS = 101
BAG2_EMPTY_SLOTS = frozenset((1, 97))
STEP = 3

# 19 primary BAG3 bone IDs -> BAG2 tracks 0..18 (root, spine, chest, head, arms, legs)
BAG3_PRIMARY_BONES: tuple[int, ...] = (
    0, 1, 9, 12,
    11, 19, 20, 21,
    10, 22, 23, 24,
    2, 6, 8,
    3, 4, 5,
    14,
)

# Deterministic mapping of BAG2 role slots -> BAG3 .anm index (0..46)
BAG2_ROLE_TO_BAG3_ANM: dict[int, int] = {
    0: 0,    # NEUTRAL / idle
    71: 0,   # WAIT
    72: 1,   # INDIVIDUAL1 (intro)
    73: 2,   # INDIVIDUAL2 (intro)
    74: 38,  # Attack
    75: 39,
    76: 40,
    77: 41,
    78: 42,
    94: 43,  # Win
    95: 44,
    96: 45,
    98: 46,  # Lose
    99: 46,
    100: 46,
}


def _sample_channel(keys: np.ndarray, frame: int) -> tuple[int, int, int]:
    if len(keys) == 0:
        return 0, 0, 0
    idx = int(np.searchsorted(keys[:, 3], frame, side="right")) - 1
    idx = max(0, min(len(keys) - 1, idx))
    return int(keys[idx, 0]), int(keys[idx, 1]), int(keys[idx, 2])


def _unwrap_12bit(vals: list[int]) -> list[int]:
    """Unwrap 12-bit angles (period 4096) so consecutive deltas stay within [-2048, +2048]."""
    if not vals:
        return vals
    out = [vals[0]]
    for v in vals[1:]:
        prev = out[-1]
        while v - prev > 2048:
            v -= 4096
        while v - prev < -2048:
            v += 4096
        out.append(v)
    return out


def _build_prefix(frames: int, n_bones: int = 19, step: int = STEP) -> bytes:
    """Build a valid 32-byte BAG2 motion prefix (offset=28, streams start at offset+4=32)."""
    header = bytearray(struct.pack("<IHBB", 28, frames, step, n_bones))
    header.extend(range(n_bones))
    while len(header) < 32:
        header.append(0)
    return bytes(header)


def encode_bag3_anm_to_bag2(anm: bag3_codec.Bag3Animation, suffix: bytes = b"") -> bytes:
    """Convert one decoded Bag3Animation into a single BAG2 motion blob."""
    frames = max(STEP + 1, int(anm.frame_count))
    prefix = _build_prefix(frames, len(BAG3_PRIMARY_BONES), STEP)
    n_keys = motion_codec.keyframes(frames, STEP)
    by_bone = {t.bone_id: t for t in anm.tracks}

    # Root translation (track 0)
    root_tr = by_bone.get(BAG3_PRIMARY_BONES[0])
    tx_l, ty_l, tz_l = [], [], []
    for k in range(n_keys):
        fr = min(frames - 1, k * STEP)
        if root_tr is not None and len(root_tr.pos_keys) > 0:
            x, y, z = _sample_channel(root_tr.pos_keys, fr)
        else:
            x, y, z = 0, 0, 0
        tx_l.append(x)
        ty_l.append(y)
        tz_l.append(z)

    rotations: list[list[list[int]]] = []
    for bid in BAG3_PRIMARY_BONES:
        tr = by_bone.get(bid)
        rx_l, ry_l, rz_l = [], [], []
        for k in range(n_keys):
            fr = min(frames - 1, k * STEP)
            if tr is not None and len(tr.rot_keys) > 0:
                rx, ry, rz = _sample_channel(tr.rot_keys, fr)
                # BAG3 16-bit angle (0..65536) -> BAG2 12-bit angle (0..4096)
                rx_l.append(rx >> 4)
                ry_l.append(ry >> 4)
                rz_l.append(rz >> 4)
            else:
                rx_l.append(0)
                ry_l.append(0)
                rz_l.append(0)
        rotations.append([_unwrap_12bit(rx_l), _unwrap_12bit(ry_l), _unwrap_12bit(rz_l)])

    decoded = {
        "frames": frames,
        "step": STEP,
        "bones": len(BAG3_PRIMARY_BONES),
        "translation": [tx_l, ty_l, tz_l],
        "rotations": rotations,
        "tails": [b""] * (3 + 3 * len(BAG3_PRIMARY_BONES)),
    }
    return motion_codec.encode(decoded, prefix) + suffix


def build_bag3_motion_bank(anm_dir: Path, ref_motion_blob: bytes) -> tuple[bytes, dict[int, int]]:
    """Encode all 47 BAG3 .anm files in ``anm_dir`` into a 101-slot BAG2 motion bank."""
    anm_files = sorted(anm_dir.glob("*.anm"))
    if not anm_files:
        raise FileNotFoundError(f"no .anm files in {anm_dir}")
    ref_dec = motion_codec.decode(ref_motion_blob)
    prefix = ref_motion_blob[: ref_dec["offset"]]
    suffix = ref_motion_blob[ref_dec["end"] :]

    encoded_cache: dict[int, bytes] = {}
    out = bytearray()
    slot_map_used: dict[int, int] = {}
    for slot in range(BAG2_SLOTS):
        if slot in BAG2_EMPTY_SLOTS:
            data = EMPTY_ANIM
        else:
            anm_idx = BAG2_ROLE_TO_BAG3_ANM.get(slot, slot % len(anm_files))
            anm_idx = min(anm_idx, len(anm_files) - 1)
            if anm_idx not in encoded_cache:
                anm = bag3_codec.parse_anm(anm_files[anm_idx].read_bytes())
                encoded_cache[anm_idx] = encode_bag3_anm_to_bag2(anm, suffix)
            data = encoded_cache[anm_idx]
            slot_map_used[slot] = anm_idx
        out.extend(struct.pack("<I", len(data)))
        out.extend(data)
    out.extend(b"\x00\x00\x00\x00")
    return bytes(out), slot_map_used
