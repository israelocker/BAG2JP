"""Encode BAG3 ``ANM\\x00`` animations into BAG2 101-slot ``motions_bag2.bin`` banks.

Matches each character's canonical 49-bone BAG3 humanoid ANM skeleton to its actual
``model.mdl`` bone indices (skipping character-specific skirt/hair/weapon accessory bones),
conjugates animated local rotations into the rest-baked BAG2 frame
(``M_i(t) = Q_parent @ R_i(t) @ Q_i.T``), and encodes all tracks via
``tools/bag1import/motion_codec.encode``.
"""
from __future__ import annotations

import math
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

# Canonical 49-bone humanoid hierarchy shared by BAG3 ANM files
CANONICAL_ANM_PARENT: dict[int, int] = {
    0: -1,
    1: 0,    # spine
    2: 0,    # L thigh
    6: 2,    # L shin
    7: 6,    # L foot
    3: 0,    # R thigh
    4: 3,    # R shin
    5: 4,    # R foot
    8: 1,    # chest
    11: 8,   # neck
    12: 11,  # head
    # Left arm & hand
    10: 8, 14: 10, 15: 14, 16: 15, 17: 16,
    18: 17, 30: 18, 31: 30,
    19: 17, 29: 19,
    20: 17, 27: 20, 28: 27,
    21: 17, 25: 21, 26: 25,
    22: 17, 23: 22, 24: 23,
    # Right arm & hand
    9: 8, 33: 9, 34: 33, 35: 34, 36: 35,
    37: 36, 49: 37, 50: 49,
    38: 36, 48: 38,
    39: 36, 46: 39, 47: 46,
    40: 36, 44: 40, 45: 44,
    41: 36, 42: 41, 43: 42,
}

# Fallback primary bone tuple kept for callers inspecting a default skeleton
BAG3_PRIMARY_BONES: tuple[int, ...] = tuple(CANONICAL_ANM_PARENT.keys())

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


def euler_zyx_matrix(rx: float, ry: float, rz: float) -> np.ndarray:
    """Return 3x3 float64 rotation matrix R = Rz(rz) @ Ry(ry) @ Rx(rx)."""
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]], dtype=np.float64)
    Ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float64)
    Rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    return Rz @ Ry @ Rx


def _wrap_pi(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _mat_to_euler_zyx(m: np.ndarray, prev: tuple[float, float, float] | None = None) -> tuple[float, float, float]:
    """Decompose 3x3 rotation matrix M = Rz(c) @ Ry(b) @ Rx(a) into (a, b, c) radians.

    Chooses between the two equivalent Euler triples (a, b, c) and (a+pi, pi-b, c+pi)
    to stay continuous with ``prev`` and prevent 180-degree gimbal flips.
    """
    sy = max(-1.0, min(1.0, -float(m[2, 0])))
    b1 = math.asin(sy)
    cb1 = math.cos(b1)
    if abs(cb1) > 1e-5:
        a1 = math.atan2(float(m[2, 1]), float(m[2, 2]))
        c1 = math.atan2(float(m[1, 0]), float(m[0, 0]))
    else:
        a1 = math.atan2(-float(m[1, 2]), float(m[1, 1]))
        c1 = 0.0
    sol1 = (a1, b1, c1)
    if prev is None:
        return sol1
    sol2 = (_wrap_pi(a1 + math.pi), _wrap_pi(math.pi - b1), _wrap_pi(c1 + math.pi))

    def _dist(s: tuple[float, float, float]) -> float:
        return sum(_wrap_pi(s[k] - prev[k]) ** 2 for k in range(3))

    return sol1 if _dist(sol1) <= _dist(sol2) else sol2


def match_anm_to_mdl(mdl: bag3_codec.Bag3Model, anm: bag3_codec.Bag3Animation) -> list[tuple[int, int]]:
    """Return topologically ordered ``[(anm_id, mdl_bone_id), ...]`` matching ANM tracks to MDL bones.

    Walks ``CANONICAL_ANM_PARENT`` top-down from root 0, matching each ANM track to the
    exact child (or descendant on neck-less characters) of its matched parent MDL bone
    by rest translation ``pos0``, mirrored-limb ``ry`` orientation, and subtree size.
    """
    anm_pos: dict[int, np.ndarray] = {}
    for tr in anm.tracks:
        if len(tr.pos_keys) > 0:
            anm_pos[tr.bone_id] = tr.pos_keys[0, :3].astype(np.float64)
        else:
            anm_pos[tr.bone_id] = np.zeros(3, dtype=np.float64)

    children: dict[int, list[int]] = {}
    for b in mdl.bones:
        if 0 <= b.parent < len(mdl.bones) and b.parent != b.index:
            children.setdefault(b.parent, []).append(b.index)

    subtree_size: dict[int, int] = {}
    visiting: set[int] = set()

    def _sub_sz(bid: int) -> int:
        if bid in subtree_size:
            return subtree_size[bid]
        if bid in visiting:
            return 0
        visiting.add(bid)
        sz = 1 + sum(_sub_sz(c) for c in children.get(bid, ()))
        visiting.discard(bid)
        subtree_size[bid] = sz
        return sz

    for b in mdl.bones:
        _sub_sz(b.index)

    mdl_t = {b.index: b.matrix.flatten()[12:15].astype(np.float64) for b in mdl.bones}
    mdl_ry = {b.index: abs(float(b.matrix.flatten()[5])) for b in mdl.bones}

    topo: list[int] = []
    seen: set[int] = set()

    def _visit(aid: int) -> None:
        if aid in seen or aid < 0:
            return
        _visit(CANONICAL_ANM_PARENT[aid])
        seen.add(aid)
        topo.append(aid)

    for aid in CANONICAL_ANM_PARENT:
        _visit(aid)

    anm_has_child = set(CANONICAL_ANM_PARENT.values())
    mapping: dict[int, int] = {0: 0}
    used: set[int] = {0}
    result: list[tuple[int, int]] = [(0, 0)]

    for aid in topo:
        if aid == 0 or aid not in anm_pos:
            continue
        # Walk up canonical ancestors if an intermediate bone (e.g. neck 11 in hipm) is absent
        par_aid = CANONICAL_ANM_PARENT[aid]
        while par_aid >= 0 and par_aid not in mapping:
            par_aid = CANONICAL_ANM_PARENT.get(par_aid, -1)
        if par_aid < 0:
            continue
        p_mdl = mapping[par_aid]
        cands = [c for c in children.get(p_mdl, ()) if c not in used]
        if not cands:
            continue
        p0 = anm_pos[aid]

        def _score(c: int) -> float:
            d = float(np.linalg.norm(mdl_t[c] - p0))
            pen = 0.0
            if aid in (3, 9) and mdl_ry[c] < 1.5:
                pen += 100.0
            if aid in (2, 10) and mdl_ry[c] > 1.5:
                pen += 100.0
            if aid in anm_has_child and not children.get(c):
                pen += 50.0
            # Tie-break zero-offset joints (shoulders / upper arms) toward larger subtrees
            if np.linalg.norm(p0) < 1e-2 and aid in anm_has_child:
                pen -= min(20, subtree_size.get(c, 1)) * 0.05
            return d + pen

        best = min(cands, key=_score)
        if float(np.linalg.norm(mdl_t[best] - p0)) < 5.0:
            mapping[aid] = best
            used.add(best)
            result.append((aid, best))

    return result


def _sample_rot_rad(keys: np.ndarray, frame: float) -> tuple[float, float, float]:
    """Sample linearly interpolated (rx, ry, rz) radians from ANM rot_keys."""
    if len(keys) == 0:
        return 0.0, 0.0, 0.0
    scale = (2.0 * math.pi) / 65536.0
    if len(keys) == 1 or frame <= float(keys[0, 3]):
        return float(keys[0, 0]) * scale, float(keys[0, 1]) * scale, float(keys[0, 2]) * scale
    if frame >= float(keys[-1, 3]):
        return float(keys[-1, 0]) * scale, float(keys[-1, 1]) * scale, float(keys[-1, 2]) * scale
    idx = int(np.searchsorted(keys[:, 3], frame, side="right")) - 1
    idx = max(0, min(len(keys) - 2, idx))
    f0, f1 = float(keys[idx, 3]), float(keys[idx + 1, 3])
    t = 0.0 if f1 <= f0 else (frame - f0) / (f1 - f0)
    out = []
    for ch in range(3):
        a0 = float(keys[idx, ch]) * scale
        a1 = float(keys[idx + 1, ch]) * scale
        da = _wrap_pi(a1 - a0)
        out.append(a0 + da * t)
    return out[0], out[1], out[2]


def _sample_pos_f32(keys: np.ndarray, frame: float) -> tuple[float, float, float]:
    """Sample linearly interpolated (tx, ty, tz) float32 from ANM pos_keys."""
    if len(keys) == 0:
        return 0.0, 0.0, 0.0
    if len(keys) == 1 or frame <= float(keys[0, 3]):
        return float(keys[0, 0]), float(keys[0, 1]), float(keys[0, 2])
    if frame >= float(keys[-1, 3]):
        return float(keys[-1, 0]), float(keys[-1, 1]), float(keys[-1, 2])
    idx = int(np.searchsorted(keys[:, 3], frame, side="right")) - 1
    idx = max(0, min(len(keys) - 2, idx))
    f0, f1 = float(keys[idx, 3]), float(keys[idx + 1, 3])
    t = 0.0 if f1 <= f0 else (frame - f0) / (f1 - f0)
    return (
        float(keys[idx, 0]) + (float(keys[idx + 1, 0]) - float(keys[idx, 0])) * t,
        float(keys[idx, 1]) + (float(keys[idx + 1, 1]) - float(keys[idx, 1])) * t,
        float(keys[idx, 2]) + (float(keys[idx + 1, 2]) - float(keys[idx, 2])) * t,
    )


def _unwrap_12bit(vals: list[int]) -> list[int]:
    """Unwrap 12-bit angles (period 4096) so consecutive deltas stay within [-2048, +2047]."""
    if not vals:
        return vals
    out = [vals[0]]
    for v in vals[1:]:
        prev = out[-1]
        while v - prev >= 2048:
            v -= 4096
        while v - prev < -2048:
            v += 4096
        out.append(v)
    return out


def _build_prefix(frames: int, n_bones: int, step: int = STEP) -> bytes:
    """Build a valid 4-byte-aligned BAG2 motion prefix for ``n_bones`` tracks."""
    offset = ((8 + n_bones + 3) & ~3) - 4
    header = bytearray(struct.pack("<IHBB", offset, frames, step, n_bones))
    header.extend(range(n_bones))
    while len(header) < offset + 4:
        header.append(0)
    return bytes(header)


def encode_bag3_anm_to_bag2(
    anm: bag3_codec.Bag3Animation,
    suffix: bytes = b"",
    *,
    anm_bone_pairs: list[tuple[int, int]] | None = None,
    rest_world_rots: dict[int, np.ndarray] | None = None,
    mdl_parent_of_node: list[int] | None = None,
    world_scale: float = 12.0,
) -> bytes:
    """Convert one decoded Bag3Animation into a single BAG2 motion blob."""
    if anm_bone_pairs is None:
        anm_bone_pairs = [(b, b) for b in BAG3_PRIMARY_BONES]
    n_bones = len(anm_bone_pairs)
    frames = max(STEP + 1, int(anm.frame_count))
    prefix = _build_prefix(frames, n_bones, STEP)
    n_keys = motion_codec.keyframes(frames, STEP)
    by_bone = {t.bone_id: t for t in anm.tracks}

    # Root translation (track 0): pose.sample_motion shifts root keys right by 1 (`>> 1`),
    # then pose_model multiplies by player_scale/128 (while non-root bones scale by 128/4096 = 1/32).
    # So stored root = world_units * world_scale / 16.0 -> rendered = stored / 2 = world_units * world_scale / 32.
    # Negate X to convert right-handed BAG3 (+X=left) -> left-handed BAG2 (-X=left).
    root_anm_id = anm_bone_pairs[0][0]
    root_tr = by_bone.get(root_anm_id)
    pos_factor = world_scale / 16.0
    tx_l, ty_l, tz_l = [], [], []
    for k in range(n_keys):
        fr = float(min(frames - 1, k * STEP))
        if root_tr is not None and len(root_tr.pos_keys) > 0:
            x, y, z = _sample_pos_f32(root_tr.pos_keys, fr)
        else:
            x, y, z = 0.0, 0.0, 0.0
        tx_l.append(int(round(-x * pos_factor)))
        ty_l.append(int(round(y * pos_factor)))
        tz_l.append(int(round(z * pos_factor)))

    eye3 = np.eye(3, dtype=np.float64)
    flip_x = np.diag([-1.0, 1.0, 1.0])
    rad_to_b2 = 4096.0 / (2.0 * math.pi)
    rotations: list[list[list[int]]] = []
    for node_idx, (anm_id, mdl_bid) in enumerate(anm_bone_pairs):
        tr = by_bone.get(anm_id)
        Q_i = rest_world_rots.get(mdl_bid, eye3) if rest_world_rots else eye3
        if node_idx == 0 or mdl_parent_of_node is None or mdl_parent_of_node[node_idx] < 0:
            Q_p = eye3
        else:
            p_mdl_bid = anm_bone_pairs[mdl_parent_of_node[node_idx]][1]
            Q_p = rest_world_rots.get(p_mdl_bid, eye3) if rest_world_rots else eye3
        Q_i_T = Q_i.T

        rx_l, ry_l, rz_l = [], [], []
        prev_eul: tuple[float, float, float] | None = None
        for k in range(n_keys):
            fr = float(min(frames - 1, k * STEP))
            if tr is not None and len(tr.rot_keys) > 0:
                rx, ry, rz = _sample_rot_rad(tr.rot_keys, fr)
                R_local = euler_zyx_matrix(rx, ry, rz)
                # Conjugate into rest-baked world axes and mirror X into left-handed BAG2:
                # M_b2 = S @ (Q_p @ R_i(t) @ Q_i^T) @ S, S = diag(-1, 1, 1)
                M_b2 = flip_x @ (Q_p @ R_local @ Q_i_T) @ flip_x
                a, b, c = _mat_to_euler_zyx(M_b2, prev_eul)
                prev_eul = (a, b, c)
                rx_l.append(int(round(a * rad_to_b2)))
                ry_l.append(int(round(b * rad_to_b2)))
                rz_l.append(int(round(c * rad_to_b2)))
            else:
                rx_l.append(0)
                ry_l.append(0)
                rz_l.append(0)
        rotations.append([_unwrap_12bit(rx_l), _unwrap_12bit(ry_l), _unwrap_12bit(rz_l)])

    decoded = {
        "frames": frames,
        "step": STEP,
        "bones": n_bones,
        "translation": [tx_l, ty_l, tz_l],
        "rotations": rotations,
        "tails": [b""] * (3 + 3 * n_bones),
    }
    return motion_codec.encode(decoded, prefix) + suffix


def build_bag3_motion_bank(
    anm_dir: Path,
    ref_motion_blob: bytes,
    *,
    anm_bone_pairs: list[tuple[int, int]] | None = None,
    rest_world_rots: dict[int, np.ndarray] | None = None,
    mdl_parent_of_node: list[int] | None = None,
    world_scale: float = 12.0,
) -> tuple[bytes, dict[int, int]]:
    """Encode all 47 BAG3 .anm files in ``anm_dir`` into a 101-slot BAG2 motion bank."""
    anm_files = sorted(anm_dir.glob("*.anm"))
    if not anm_files:
        raise FileNotFoundError(f"no .anm files in {anm_dir}")
    ref_dec = motion_codec.decode(ref_motion_blob)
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
                encoded_cache[anm_idx] = encode_bag3_anm_to_bag2(
                    anm,
                    suffix,
                    anm_bone_pairs=anm_bone_pairs,
                    rest_world_rots=rest_world_rots,
                    mdl_parent_of_node=mdl_parent_of_node,
                    world_scale=world_scale,
                )
            data = encoded_cache[anm_idx]
            slot_map_used[slot] = anm_idx
        out.extend(struct.pack("<I", len(data)))
        out.extend(data)
    out.extend(b"\x00\x00\x00\x00")
    return bytes(out), slot_map_used
