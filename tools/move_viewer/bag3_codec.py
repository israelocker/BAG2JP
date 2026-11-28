"""Fase 2: Pure decoders for Bust A Move: Dance Summit 2001 (BAG3, PS2) native formats.

Decodes:
  - ``DFS\\x00`` containers (``parse_dfs0``)
  - ``POM\\x00`` 4-bit linear PS2 textures + RGBA32 CLUTs (``parse_pom``)
  - ``MDL\\x00`` skeletal models (75-bone hierarchy + per-bone rigid tristrip chunks) (``parse_mdl``)
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Any

import numpy as np

DFS0_MAGIC = b"DFS\x00"
MDL_MAGIC = b"MDL\x00"
POM_MAGIC = b"POM\x00"
ANM_MAGIC = b"ANM\x00"


@dataclass(frozen=True)
class Bag3Texture:
    width: int
    height: int
    indices: np.ndarray        # (H, W) uint8 (0..15 for 4bpp, 0..255 for 8bpp)
    cluts: tuple[np.ndarray, ...]  # each (16, 4) or (256, 4) uint8 RGBA
    bpp: int = 4


@dataclass(frozen=True)
class Bag3Bone:
    index: int
    parent: int
    child: int
    sibling: int
    flags: tuple[int, ...]
    matrix: np.ndarray         # (4, 4) float32


@dataclass(frozen=True)
class Bag3Chunk:
    index: int
    bone_index: int
    bone_indices: tuple[int, ...]
    vertex_bone_ids: np.ndarray  # (N,) int32 bone index per vertex
    vertices: np.ndarray       # (N, 3) float32
    blend_start: int           # first subdivided vertex index (SLPM_620.29 0x0023250c)
    blend_indices: np.ndarray  # (B, 4) int32 raw tail qwords (legacy/inspection)
    normals: np.ndarray        # (M, 3) float32 (rigid pre-subdivision artist normals)
    colors: np.ndarray         # (C, 4) uint8 (raw offs[6] material colors)
    triangles: np.ndarray      # (T, 3) int32 vertex indices
    tri_uvs: np.ndarray        # (T, 3, 2) float32 UV per triangle corner (0..1)
    clut_row: int = 0          # default CLUT index
    tri_cluts: np.ndarray | None = None  # (T,) int32 per-triangle CLUT row index
    subdiv_ops: tuple[tuple[int, tuple[int, ...], tuple[float, ...]], ...] = ()  # (dst_idx, src_indices, weights)
    tri_tex_ids: np.ndarray | None = None  # (T,) int32 per-triangle texture slot (0=main, 1=aux)
    tri_cidx: np.ndarray | None = None     # (T, 3) int32 per-corner color-slot index
    slot_rgbs: np.ndarray | None = None    # (S, 3) uint8 calibrated NormalGroup base RGB per color slot
    slot_norm_ids: np.ndarray | None = None  # (S,) int32 normal index per color slot (-1 if none)
    slot_pair_src: np.ndarray | None = None  # (S, 2) int32 (s0, s1) for g3 averaged color slots
    normal_bone_ids: np.ndarray | None = None  # (N_rigid,) int32 bone index per rigid normal
    subdiv_norm_ops: tuple[tuple[int, ...], ...] = ()  # (v_center, v_ring0, v_ring1, ...) per subdivided normal


@dataclass(frozen=True)
class Bag3Model:
    bones: tuple[Bag3Bone, ...]
    chunks: tuple[Bag3Chunk, ...]


@dataclass(frozen=True)
class Bag3AnimTrack:
    bone_id: int
    rot_keys: np.ndarray    # (K, 4) int32: (rx, ry, rz, frame)
    pos_keys: np.ndarray    # (M, 4) int32: (tx, ty, tz, frame)


@dataclass(frozen=True)
class Bag3Animation:
    frame_count: int
    tracks: tuple[Bag3AnimTrack, ...]


def _unswizzle_ps2_clut256(clut: np.ndarray) -> np.ndarray:
    """Undo PS2 GS CSM1 256-entry CLUT swizzle (swaps entries 8..15 and 16..23 in each 32-entry block)."""
    out = clut.copy()
    for blk in range(0, 256, 32):
        out[blk + 8 : blk + 16] = clut[blk + 16 : blk + 24]
        out[blk + 16 : blk + 24] = clut[blk + 8 : blk + 16]
    return out


def parse_pom(data: bytes) -> Bag3Texture:
    """Decode a BAG3 ``POM\\x00`` 4-bit (16-color) or 8-bit (256-color) linear texture and its RGBA32 CLUTs.

    Verified layout across all 8 teams:
      - 0x00..0x30: 48-byte header (`h` at +0x04, `w` at +0x08, `(n_extra_cluts << 16) | cw` at +0x18).
      - 0x30..pix_off: `clut_count = n_extra_cluts + 1` CLUTs x `cw * 4` bytes (`cw` is 16 for 4bpp, 256 for 8bpp).
      - pix_off..pix_off+pix_size: `(w * h) // 2` (4bpp) or `w * h` (8bpp) bytes of linear pixels.
      - pix_off+pix_size..EOF: 16-byte `.act` palette filename records.
    """
    if len(data) < 0x30 or data[:4] != POM_MAGIC:
        raise ValueError(f"not a POM\\x00 texture: {data[:4]!r}")
    h, w = struct.unpack_from("<II", data, 4)
    cinfo = struct.unpack_from("<I", data, 0x18)[0]
    n_extra_cluts = cinfo >> 16
    cw = cinfo & 0xFFFF
    is_8bpp = cw == 256
    if w <= 0 or h <= 0 or (not is_8bpp and (w % 2 != 0)):
        raise ValueError(f"invalid POM dimensions: {w}x{h} (cw={cw})")
    clut_entries = 256 if is_8bpp else 16
    clut_bytes = clut_entries * 4
    pix_size = (w * h) if is_8bpp else (w * h) // 2
    clut_count = n_extra_cluts + 1
    clut_off = 0x30
    pix_off = clut_off + clut_count * clut_bytes
    if pix_off + pix_size > len(data):
        raise ValueError(f"POM payload {pix_off}+{pix_size} exceeds buffer size {len(data)}")
    cluts: list[np.ndarray] = []
    for c in range(clut_count):
        base = clut_off + c * clut_bytes
        raw = np.frombuffer(data, dtype=np.uint8, count=clut_bytes, offset=base).reshape(clut_entries, 4).copy()
        # PS2 GS alpha is 0..128 (0x80 = opaque); scale to 0..255
        raw[:, 3] = np.clip(raw[:, 3].astype(np.int32) * 2, 0, 255).astype(np.uint8)
        if is_8bpp:
            raw = _unswizzle_ps2_clut256(raw)
        cluts.append(raw)
    if is_8bpp:
        idx = np.frombuffer(data, dtype=np.uint8, count=pix_size, offset=pix_off).reshape(h, w).copy()
        return Bag3Texture(width=w, height=h, indices=idx, cluts=tuple(cluts), bpp=8)
    packed = np.frombuffer(data, dtype=np.uint8, count=pix_size, offset=pix_off)
    lo = packed & 0x0F
    hi = (packed >> 4) & 0x0F
    idx = np.empty(w * h, dtype=np.uint8)
    idx[0::2] = lo
    idx[1::2] = hi
    return Bag3Texture(width=w, height=h, indices=idx.reshape(h, w), cluts=tuple(cluts), bpp=4)


def _decode_textured_strips(
    strip_bytes: bytes,
    _len_table_bytes: bytes,
    max_vert: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Decode BAG3 offs[9]..offs[10] textured primitives per SLPM_620.29 0x00233c48..0x00233d18.

    Stream layout:
      - If u32 at +0x08 == 0: 0x40-byte GS register block (TEX1/TEXA/CLAMP/TEX0);
        u32 at +0x0C & 0xFFFF selects the active texture slot (0 = main tex.pom, 1 = tex_aux.pom).
      - Else count = u32 at +0x08 (>= 3), clut_id = u32 at +0x0C >> 16: 0x10-byte header
        followed by `count` x 16-byte records `<2f2I` = (u, v, v_idx, col_slot_idx).
    """
    if max_vert <= 0 or len(strip_bytes) < 0x10:
        return (
            np.zeros((0, 3), dtype=np.int32),
            np.zeros((0, 3, 2), dtype=np.float32),
            np.zeros((0,), dtype=np.int32),
            np.zeros((0,), dtype=np.int32),
            np.zeros((0, 3), dtype=np.int32),
        )

    tris: list[tuple[int, int, int]] = []
    uvs: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]] = []
    cluts: list[int] = []
    tex_ids: list[int] = []
    cidxs: list[tuple[int, int, int]] = []
    cur_tex = 0
    pos = 0
    n_bytes = len(strip_bytes)
    while pos + 0x10 <= n_bytes:
        count, clut_word = struct.unpack_from("<II", strip_bytes, pos + 8)
        if count == 0:
            cur_tex = clut_word & 0xFFFF
            pos += 0x40
            continue
        strip_clut = (clut_word >> 16) & 0xFFFF
        rec_start = pos + 0x10
        rec_end = rec_start + count * 0x10
        if rec_end > n_bytes:
            break
        strip_v: list[int] = []
        strip_uv: list[tuple[float, float]] = []
        strip_c: list[int] = []
        for k in range(count):
            u, tv, v_raw, c_raw = struct.unpack_from("<2f2I", strip_bytes, rec_start + k * 0x10)
            vi = v_raw & 0x7FFF
            if vi < max_vert:
                strip_v.append(vi)
                strip_uv.append((u, tv))
                strip_c.append(int(c_raw))
        for k in range(2, len(strip_v)):
            a, b, c = strip_v[k - 2], strip_v[k - 1], strip_v[k]
            if a == b or b == c or a == c:
                continue
            ua, ub, uc = strip_uv[k - 2], strip_uv[k - 1], strip_uv[k]
            ca, cb, cc = strip_c[k - 2], strip_c[k - 1], strip_c[k]
            if (k & 1) == 0:
                tris.append((a, b, c))
                uvs.append((ua, ub, uc))
                cidxs.append((ca, cb, cc))
            else:
                tris.append((b, a, c))
                uvs.append((ub, ua, uc))
                cidxs.append((cb, ca, cc))
            cluts.append(strip_clut)
            tex_ids.append(cur_tex)
        pos = rec_end

    if not tris:
        return (
            np.zeros((0, 3), dtype=np.int32),
            np.zeros((0, 3, 2), dtype=np.float32),
            np.zeros((0,), dtype=np.int32),
            np.zeros((0,), dtype=np.int32),
            np.zeros((0, 3), dtype=np.int32),
        )
    return (
        np.array(tris, dtype=np.int32),
        np.array(uvs, dtype=np.float32),
        np.array(cluts, dtype=np.int32),
        np.array(tex_ids, dtype=np.int32),
        np.array(cidxs, dtype=np.int32),
    )


def _decode_g3_strips(data: bytes, start_off: int, strip_count: int, max_vert: int) -> tuple[np.ndarray, np.ndarray]:
    """Decode BAG3 offs[8]..offs[9] Gouraud/flat character strips per SLPM_620.29 FUN_00232030.

    Layout: `strip_count` (= *(base + 0x88)) strips, each starting with 8-byte header `<II`
    where w0 = vertex count `cnt`, followed by `cnt` x 8-byte records `<II` = (v_idx, col_slot_idx).
    """
    if strip_count <= 0 or max_vert <= 0:
        return np.zeros((0, 3), dtype=np.int32), np.zeros((0, 3), dtype=np.int32)
    tris: list[tuple[int, int, int]] = []
    cidxs: list[tuple[int, int, int]] = []
    pos = start_off
    n = len(data)
    for _ in range(strip_count):
        if pos + 8 > n:
            break
        cnt, _hdr1 = struct.unpack_from("<II", data, pos)
        pos += 8
        if cnt > 4096 or pos + cnt * 8 > n:
            break
        strip_v: list[int] = []
        strip_c: list[int] = []
        for i in range(cnt):
            vi, ci = struct.unpack_from("<II", data, pos + i * 8)
            if vi < max_vert:
                strip_v.append(int(vi))
                strip_c.append(int(ci))
        pos += cnt * 8
        for k in range(2, len(strip_v)):
            v0, v1, v2 = strip_v[k - 2], strip_v[k - 1], strip_v[k]
            if v0 == v1 or v1 == v2 or v0 == v2:
                continue
            c0, c1, c2 = strip_c[k - 2], strip_c[k - 1], strip_c[k]
            if (k & 1) == 0:
                tris.append((v0, v1, v2))
                cidxs.append((c0, c1, c2))
            else:
                tris.append((v1, v0, v2))
                cidxs.append((c1, c0, c2))
    if not tris:
        return np.zeros((0, 3), dtype=np.int32), np.zeros((0, 3), dtype=np.int32)
    return np.array(tris, dtype=np.int32), np.array(cidxs, dtype=np.int32)


def _decode_tristrips(strip_bytes: bytes, max_vert: int) -> np.ndarray:
    """Decode BAG3 offs[10]..offs[11] untextured strips per SLPM_620.29 0x002341d8.

    Layout: 2-byte header (u8 count_and_flag, u8 mode) where count = b0 & 0x7F,
    followed by `count` x 4-byte records `<HH` = (v_raw, col_idx).
    """
    if max_vert <= 0 or len(strip_bytes) < 6:
        return np.zeros((0, 3), dtype=np.int32)
    tris: list[tuple[int, int, int]] = []
    pos = 0
    n = len(strip_bytes)
    while pos + 2 <= n:
        b0, b1 = strip_bytes[pos], strip_bytes[pos + 1]
        count = b0 & 0x7F
        if count < 3 or pos + 2 + count * 4 > n or b1 == 0:
            pos += 2
            continue
        pos += 2
        strip: list[tuple[int, bool]] = []
        for _ in range(count):
            v_raw, _c = struct.unpack_from("<HH", strip_bytes, pos)
            pos += 4
            vi = v_raw & 0x7FFF
            kick = (count == 3) or bool(v_raw & 0x8000)
            if vi < max_vert:
                strip.append((vi, kick))
        for k in range(2, len(strip)):
            if not strip[k][1]:
                continue
            v0, v1, v2 = strip[k - 2][0], strip[k - 1][0], strip[k][0]
            if v0 == v1 or v1 == v2 or v0 == v2:
                continue
            if (k & 1) == 0:
                tris.append((v0, v1, v2))
            else:
                tris.append((v1, v0, v2))
    return np.array(tris, dtype=np.int32) if tris else np.zeros((0, 3), dtype=np.int32)


# Exact PS2 VU0 Loop subdivision weight table from SLPM_620.29 @ 0x0028f2b0 (N=0..17)
# For N >= 2: v_out = w_center * v[pu[1]] + w_nbr * sum(v[pu[2..N]]), where w_center + (N-1)*w_nbr == 1.0
_LOOP5_WEIGHTS: tuple[tuple[float, float], ...] = (
    (0.125, 0.125),
    (0.5, 0.5),
    (0.765625, 0.234375),
    (0.390625, 0.3046875),
    (0.4375, 0.1875),
    (0.515625, 0.12109375),
    (0.579534, 0.0840932),
    (0.625, 0.0625),
    (0.656826, 0.0490249),
    (0.679458, 0.0400678),
    (0.695935, 0.033785),
    (0.708222, 0.0291778),
    (0.717592, 0.0256735),
    (0.72488, 0.0229267),
    (0.73065, 0.0207192),
    (0.735291, 0.0189078),
    (0.739075, 0.017395),
    (0.742199, 0.0161126),
)


def _decode_subdiv_ops(
    data: bytes,
    base: int,
    v_start: int,
    v_count: int,
    blend_start: int,
) -> tuple[tuple[int, tuple[int, ...], tuple[float, ...]], ...]:
    """Decode SLPM_620.29 FUN_00232030 (lines 457-620) 5-loop VU0 Loop subdivision ops."""
    if base + 0x70 > len(data) or blend_start >= v_count:
        return ()
    n_l1, n_l2, n_l3, n_l4, n_l5 = struct.unpack_from("<5I", data, base + 0x5C)
    ops: list[tuple[int, tuple[int, ...], tuple[float, ...]]] = []
    byte_end = min(len(data), base + (v_start + v_count) * 16)
    p = base + (v_start + blend_start) * 16
    dst = blend_start

    # Loop 1 (0x28f290): 4-vertex odd edge [3/8, 3/8, 1/8, 1/8]
    for _ in range(n_l1):
        if p + 16 > byte_end:
            break
        i0, i1, i2, i3 = struct.unpack_from("<4I", data, p)
        ops.append((dst, (i0, i1, i2, i3), (0.375, 0.375, 0.125, 0.125)))
        p += 16
        dst += 1

    # Loop 2 (0x28f2a0): 3-vertex crease [7/16, 7/16, 1/8]
    for _ in range(n_l2):
        if p + 16 > byte_end:
            break
        i0, i1, i2, _ = struct.unpack_from("<4I", data, p)
        ops.append((dst, (i0, i1, i2), (0.4375, 0.4375, 0.125)))
        p += 16
        dst += 1

    # Loop 3 (0x28f2b0): 3-vertex boundary crease [1/8, 1/8, 3/4]
    for _ in range(n_l3):
        if p + 16 > byte_end:
            break
        i0, i1, i2, _ = struct.unpack_from("<4I", data, p)
        ops.append((dst, (i0, i1, i2), (0.125, 0.125, 0.75)))
        p += 16
        dst += 1

    # Loop 4 (0x28f2c0): 2-vertex boundary midpoint [1/2, 1/2]
    for _ in range(n_l4):
        if p + 16 > byte_end:
            break
        i0, i1, _, _ = struct.unpack_from("<4I", data, p)
        ops.append((dst, (i0, i1), (0.5, 0.5)))
        p += 16
        dst += 1

    # Loop 5 (0x28f2b0 + N*16): variable N-vertex Loop even vertex
    for _ in range(n_l5):
        if p + 16 > byte_end:
            break
        n_verts = struct.unpack_from("<I", data, p)[0]
        step = (n_verts * 4 + 0x13) & ~0xF
        if n_verts < 2 or p + (n_verts + 1) * 4 > byte_end:
            break
        raw_ids = struct.unpack_from(f"<{n_verts}I", data, p + 4)
        if n_verts < len(_LOOP5_WEIGHTS):
            w_c, w_n = _LOOP5_WEIGHTS[n_verts]
        else:
            w_c = 0.625
            w_n = (1.0 - w_c) / max(1, n_verts - 1)
        weights = (w_c,) + (w_n,) * (n_verts - 1)
        ops.append((dst, raw_ids, weights))
        p += step
        dst += 1

    return tuple(ops)


# Calibration mapping PS2 VU0 material (ambient mat_rgb + offs5 diffuse * gain) into BAG2 pose.py
# NormalGroup.color (where front-facing lit factor is AMBIENT + lam ~= 1.4).
_PS2_DIFFUSE_GAIN = 64.0
_BAG2_FRONT_SCALE = 1.4


def _decode_subdiv_norm_ops(
    data: bytes,
    base: int,
    n_start: int,
    v_start: int,
    n_rigid: int,
    n_sub: int,
    v_count: int,
) -> tuple[tuple[int, ...], ...]:
    """Decode SLPM_620.29 FUN_00232030 (lines 625-673) subdivided normal vertex rings."""
    if n_sub <= 0 or v_count <= 0:
        return ()
    p = base + (n_start + n_rigid) * 16
    end_p = min(len(data), base + v_start * 16)
    ops: list[tuple[int, ...]] = []
    for _ in range(n_sub):
        if p + 4 > end_p:
            break
        cnt = struct.unpack_from("<I", data, p)[0]
        if cnt < 2 or p + (cnt + 1) * 4 > end_p:
            break
        vids = struct.unpack_from(f"<{cnt}I", data, p + 4)
        ops.append(tuple(int(v) for v in vids if v < v_count))
        p = (p + cnt * 4 + 0x13) & ~0xF
    return tuple(ops)


def _decode_chunk_lighting_table(
    data: bytes,
    base: int,
    offs: tuple[int, ...],
    hdr: tuple[int, ...],
    chunk_end: int | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Decode per-slot calibrated RGB, normal index and g3 pair sources (SLPM_620.29 FUN_00232030).

    Layout:
      - offs[5]..offs[6]: diffuse/specular RGB float4 table (`offs5`).
      - offs[6]..offs[7]: `mat_cnt` base material RGBA qwords (`hdr[0x1e]`), followed by
        `n_g1` diffuse entries (`hdr[0x1f]`) and `n_g2` specular-capable entries (`hdr[0x20]`,
        where `q[3] != 0` is followed by a 16-byte specular parameter qword `[diff_idx, spec_idx, pow, mode]`).
      - offs[7]..offs[8]: `n_g3` (`hdr[0x21]`) `<2I` source color-slot pairs `(s0, s1)`.
    """
    limit_end = min(len(data), chunk_end) if chunk_end is not None else len(data)
    if len(hdr) < 0x22:
        return (
            np.zeros((0, 3), dtype=np.uint8),
            np.zeros((0,), dtype=np.int32),
            np.zeros((0, 2), dtype=np.int32),
        )
    mat_cnt, n_g1, n_g2, n_g3 = hdr[0x1E], hdr[0x1F], hdr[0x20], hdr[0x21]
    direct_limit = max(0, offs[7] - offs[6])
    g3_avail = max(0, (offs[8] - offs[7]) * 2)
    max_possible = direct_limit + g3_avail
    total_slots = min(mat_cnt + n_g1 + n_g2 + n_g3, max_possible)
    if total_slots <= 0 or mat_cnt <= 0:
        return (
            np.zeros((0, 3), dtype=np.uint8),
            np.zeros((0,), dtype=np.int32),
            np.zeros((0, 2), dtype=np.int32),
        )

    n_offs5 = max(0, offs[6] - offs[5])
    offs5: list[np.ndarray] = []
    for i in range(n_offs5):
        off = base + (offs[5] + i) * 16
        if off + 16 > limit_end:
            break
        r, g, b, _ = struct.unpack_from("<4f", data, off)
        offs5.append(np.array([r, g, b], dtype=np.float32))
    default_diff = offs5[0] if offs5 else np.zeros(3, dtype=np.float32)

    mats: list[np.ndarray] = []
    for i in range(min(mat_cnt, direct_limit)):
        off = base + (offs[6] + i) * 16
        if off + 16 > limit_end:
            break
        r, g, b, _ = struct.unpack_from("<4I", data, off)
        mats.append(np.array([float(r), float(g), float(b)], dtype=np.float32))
    if not mats:
        return (
            np.zeros((0, 3), dtype=np.uint8),
            np.zeros((0,), dtype=np.int32),
            np.zeros((0, 2), dtype=np.int32),
        )

    def _calib_rgb(mat_idx: int, diff_vec: np.ndarray) -> np.ndarray:
        m_rgb = mats[mat_idx] if 0 <= mat_idx < len(mats) else mats[0]
        return np.clip(np.round((m_rgb + diff_vec * _PS2_DIFFUSE_GAIN) / _BAG2_FRONT_SCALE), 0.0, 255.0).astype(
            np.uint8
        )

    slot_rgbs = np.zeros((total_slots, 3), dtype=np.uint8)
    slot_norm_ids = np.full(total_slots, -1, dtype=np.int32)
    slot_pair_src = np.full((total_slots, 2), -1, dtype=np.int32)

    mat_loaded = min(mat_cnt, len(mats), total_slots)
    for i in range(mat_loaded):
        slot_rgbs[i] = _calib_rgb(i, default_diff)

    r = mat_loaded
    w = mat_loaded
    for _ in range(n_g1):
        if r >= direct_limit or w >= total_slots:
            break
        off = base + (offs[6] + r) * 16
        if off + 16 > limit_end:
            break
        ni, mi, _vi, di = struct.unpack_from("<4I", data, off)
        r += 1
        d_vec = offs5[di] if di < len(offs5) else default_diff
        slot_rgbs[w] = _calib_rgb(mi, d_vec)
        slot_norm_ids[w] = int(ni)
        w += 1

    active_g2_diff = default_diff
    for _ in range(n_g2):
        if r >= direct_limit or w >= total_slots:
            break
        off = base + (offs[6] + r) * 16
        if off + 16 > limit_end:
            break
        ni, mi, _vi, flag = struct.unpack_from("<4I", data, off)
        r += 1
        if flag != 0 and r < direct_limit:
            sp_off = base + (offs[6] + r) * 16
            if sp_off + 16 <= limit_end:
                sp_diff_idx = struct.unpack_from("<I", data, sp_off)[0]
                if sp_diff_idx < len(offs5):
                    active_g2_diff = offs5[sp_diff_idx]
            r += 1
        slot_rgbs[w] = _calib_rgb(mi, active_g2_diff)
        slot_norm_ids[w] = int(ni)
        w += 1

    for i in range(min(n_g3, g3_avail)):
        if w >= total_slots:
            break
        off = base + offs[7] * 16 + i * 8
        if off + 8 > limit_end:
            break
        s0, s1 = struct.unpack_from("<2I", data, off)
        if s0 < w and s1 < w:
            slot_rgbs[w] = ((slot_rgbs[s0].astype(np.int32) + slot_rgbs[s1].astype(np.int32) + 1) // 2).astype(
                np.uint8
            )
            slot_pair_src[w] = (int(s0), int(s1))
        elif s0 < w:
            slot_rgbs[w] = slot_rgbs[s0]
            slot_pair_src[w] = (int(s0), int(s0))
        else:
            slot_rgbs[w] = slot_rgbs[0]
        w += 1

    return slot_rgbs[:w], slot_norm_ids[:w], slot_pair_src[:w]


def parse_mdl(data: bytes) -> Bag3Model:
    """Decode a BAG3 ``MDL\\x00`` skeletal model (bones + per-bone rigid geometry chunks)."""
    if len(data) < 0x30 or data[:4] != MDL_MAGIC:
        raise ValueError(f"not a MDL\\x00 model: {data[:4]!r}")
    bones_off = struct.unpack_from("<I", data, 0x10)[0]
    geom_off = struct.unpack_from("<I", data, 0x14)[0]
    geom_end = struct.unpack_from("<I", data, 0x1C)[0]
    bone_count = struct.unpack_from("<I", data, 0x20)[0]
    chunk_count = struct.unpack_from("<I", data, 0x28)[0]
    if bones_off + bone_count * 80 > len(data):
        raise ValueError(f"MDL bone table exceeds buffer ({bones_off} + {bone_count}*80 > {len(data)})")
    if geom_off > len(data) or geom_end > len(data):
        raise ValueError(f"MDL geometry range [{geom_off}, {geom_end}] exceeds buffer ({len(data)})")

    bones: list[Bag3Bone] = []
    for b in range(bone_count):
        off = bones_off + b * 80
        h = struct.unpack_from("<8h", data, off)
        mat = np.frombuffer(data, dtype="<f4", count=16, offset=off + 16).reshape(4, 4).copy()
        bones.append(
            Bag3Bone(
                index=b,
                parent=h[0],
                child=h[2],
                sibling=h[3],
                flags=h,
                matrix=mat,
            )
        )

    chunks: list[Bag3Chunk] = []
    pos = geom_off
    for c in range(chunk_count):
        if pos >= geom_end or pos + 24 > len(data):
            break
        tot, pay, hoff, _f3, _f4, f5 = struct.unpack_from("<6I", data, pos)
        if tot == 0 or pos + tot > len(data) or pos + hoff + 56 > len(data):
            raise ValueError(f"invalid chunk {c} at 0x{pos:x} (tot=0x{tot:x})")
        bone_idx = (f5 >> 16) & 0xFFFF
        base = pos + hoff
        chunk_end = pos + tot
        hdr = struct.unpack_from("<40I", data, base) if base + 160 <= chunk_end else struct.unpack_from("<14I", data, base)
        offs = hdr[:14]
        # offs[3]..offs[4]: normals; offs[4]..offs[5]: vertices; offs[6]..offs[7]: colors; offs[7]..offs[11]: strips
        n_start, v_start, uv_start, col_start, strip_start = offs[3], offs[4], offs[5], offs[6], offs[7]

        n_count = max(0, v_start - n_start)
        v_count = max(0, uv_start - v_start)
        c_count = max(0, strip_start - col_start)
        n_rigid = int(hdr[0x10]) if len(hdr) > 0x11 else n_count
        n_sub = int(hdr[0x11]) if len(hdr) > 0x11 else 0
        n_rigid = min(n_rigid, n_count)

        verts = (
            np.frombuffer(data, dtype="<f4", count=v_count * 4, offset=base + v_start * 16)
            .reshape(v_count, 4)[:, :3]
            .copy()
            if v_count > 0 and base + (v_start + v_count) * 16 <= len(data)
            else np.zeros((0, 3), dtype=np.float32)
        )
        norms = (
            np.frombuffer(data, dtype="<f4", count=n_rigid * 4, offset=base + n_start * 16)
            .reshape(n_rigid, 4)[:, :3]
            .copy()
            if n_rigid > 0 and base + (n_start + n_rigid) * 16 <= len(data)
            else np.zeros((0, 3), dtype=np.float32)
        )
        cols = (
            np.frombuffer(data, dtype="<u4", count=c_count * 4, offset=base + col_start * 16)
            .reshape(c_count, 4)
            .clip(0, 255)
            .astype(np.uint8)
            if c_count > 0 and base + (col_start + c_count) * 16 <= len(data)
            else np.zeros((0, 4), dtype=np.uint8)
        )
        len_table_bytes = data[base + offs[7] * 16 : base + offs[9] * 16] if offs[9] > offs[7] else b""
        tex_strip_bytes = data[base + offs[9] * 16 : base + offs[10] * 16] if offs[10] > offs[9] else b""
        tex_tris, tex_uvs, tex_cluts, tex_ids, tex_cidx = _decode_textured_strips(
            tex_strip_bytes, len_table_bytes, v_count
        )

        g3_count = struct.unpack_from("<I", data, base + 0x88)[0] if base + 0x8C <= len(data) else 0
        if g3_count > 0:
            g3_tris, g3_cidx = _decode_g3_strips(data, base + offs[8] * 16, g3_count, v_count)
        else:
            g3_tris, g3_cidx = np.zeros((0, 3), dtype=np.int32), np.zeros((0, 3), dtype=np.int32)

        if len(tex_tris) > 0:
            tris, tri_uvs, tri_cidx = tex_tris, tex_uvs, tex_cidx
            extra_g3 = (g3_tris, g3_cidx) if len(g3_tris) > 0 else None
        elif len(g3_tris) > 0:
            tris, tri_cidx = g3_tris, g3_cidx
            tri_uvs = np.zeros((len(g3_tris), 3, 2), dtype=np.float32)
            extra_g3 = None
        else:
            # offs[10]..offs[11] alone (bones 75..91, col=(40,40,40)) is the PS2 shadow/silhouette volume; omit.
            tris = np.zeros((0, 3), dtype=np.int32)
            tri_uvs = np.zeros((0, 3, 2), dtype=np.float32)
            tri_cidx = np.zeros((0, 3), dtype=np.int32)
            extra_g3 = None

        # Per-chunk bone palette from header +0x14 (s16 count, followed by count x s16 bone IDs)
        n_cbones = struct.unpack_from("<h", data, pos + 0x14)[0]
        if n_cbones > 0 and pos + 0x16 + n_cbones * 2 <= base:
            cbones = struct.unpack_from(f"<{n_cbones}h", data, pos + 0x16)
        else:
            cbones = (bone_idx,)

        # Assign each vertex and rigid normal to its bone from SLPM_620.29 0x00232030 tables
        v_bones = np.full(v_count, cbones[0] if cbones else bone_idx, dtype=np.int32)
        n_bones = np.full(n_rigid, cbones[0] if cbones else bone_idx, dtype=np.int32)
        s4 = struct.unpack_from("<I", data, base + 0x38)[0] if base + 0x3C <= len(data) else 0
        if s4 > 0:
            s1_off = base + offs[2] * 16
            t2_off = s1_off + (s4 + 1) * 16
            if v_count > 0:
                cur = 0
                # Pass 1: s1[i].w2 (if >0), Pass 2: t2[i].w3, Pass 3: s1[i].w3
                for tbl_off, field_idx in ((s1_off, 2), (t2_off, 3), (s1_off, 3)):
                    for bi in range(s4):
                        rec_off = tbl_off + bi * 16
                        if rec_off + 16 > len(data):
                            break
                        cnt_v = struct.unpack_from("<4i", data, rec_off)[field_idx]
                        if cnt_v > 0 and cur < v_count:
                            end_v = min(v_count, cur + cnt_v)
                            b_id = cbones[bi] if bi < len(cbones) else cbones[0]
                            v_bones[cur:end_v] = b_id
                            cur = end_v
            if n_rigid > 0:
                cur_n = 0
                for bi in range(s4):
                    rec_off = s1_off + bi * 16
                    if rec_off + 16 > len(data):
                        break
                    cnt_n = struct.unpack_from("<4i", data, rec_off)[0]
                    if cnt_n > 0 and cur_n < n_rigid:
                        end_n = min(n_rigid, cur_n + cnt_n)
                        b_id = cbones[bi] if bi < len(cbones) else cbones[0]
                        n_bones[cur_n:end_n] = b_id
                        cur_n = end_n

        # Blended joint vertices (SLPM_620.29 0x0023250c):
        # start_blend = *(base+0x4c) + *(base+0x50) + *(base+0x54); tail qwords are <4I source vertex indices.
        if base + 0x58 <= len(data):
            b0, b1, b2 = struct.unpack_from("<3I", data, base + 0x4C)
            blend_start = min(v_count, int(b0 + b1 + b2))
        else:
            blend_start = v_count
        blend_count = max(0, v_count - blend_start)
        if blend_count > 0 and base + (v_start + v_count) * 16 <= len(data):
            blend_indices = (
                np.frombuffer(data, dtype="<u4", count=blend_count * 4, offset=base + (v_start + blend_start) * 16)
                .reshape(blend_count, 4)
                .astype(np.int32)
            )
        else:
            blend_indices = np.zeros((0, 4), dtype=np.int32)

        subdiv_ops = _decode_subdiv_ops(data, base, v_start, v_count, blend_start)
        subdiv_norm_ops = _decode_subdiv_norm_ops(data, base, n_start, v_start, n_rigid, n_sub, v_count)
        slot_rgbs, slot_norm_ids, slot_pair_src = _decode_chunk_lighting_table(data, base, offs, hdr, chunk_end=chunk_end)

        chunks.append(
            Bag3Chunk(
                index=c,
                bone_index=cbones[0] if cbones else bone_idx,
                bone_indices=tuple(int(b) for b in cbones),
                vertex_bone_ids=v_bones,
                vertices=verts,
                blend_start=blend_start,
                blend_indices=blend_indices,
                normals=norms,
                colors=cols,
                triangles=tris,
                tri_uvs=tri_uvs,
                clut_row=int(tex_cluts[0]) if len(tex_tris) > 0 and len(tex_cluts) > 0 else 0,
                tri_cluts=tex_cluts if len(tex_tris) > 0 else None,
                subdiv_ops=subdiv_ops,
                tri_tex_ids=tex_ids if len(tex_tris) > 0 else None,
                tri_cidx=tri_cidx if len(tris) > 0 else None,
                slot_rgbs=slot_rgbs if len(slot_rgbs) > 0 else None,
                slot_norm_ids=slot_norm_ids if len(slot_norm_ids) > 0 else None,
                slot_pair_src=slot_pair_src if len(slot_pair_src) > 0 else None,
                normal_bone_ids=n_bones if n_rigid > 0 else None,
                subdiv_norm_ops=subdiv_norm_ops,
            )
        )
        if extra_g3 is not None:
            eg_tris, eg_cidx = extra_g3
            chunks.append(
                Bag3Chunk(
                    index=c,
                    bone_index=cbones[0] if cbones else bone_idx,
                    bone_indices=tuple(int(b) for b in cbones),
                    vertex_bone_ids=v_bones,
                    vertices=verts,
                    blend_start=blend_start,
                    blend_indices=blend_indices,
                    normals=norms,
                    colors=cols,
                    triangles=eg_tris,
                    tri_uvs=np.zeros((len(eg_tris), 3, 2), dtype=np.float32),
                    clut_row=0,
                    subdiv_ops=subdiv_ops,
                    tri_cidx=eg_cidx,
                    slot_rgbs=slot_rgbs if len(slot_rgbs) > 0 else None,
                    slot_norm_ids=slot_norm_ids if len(slot_norm_ids) > 0 else None,
                    slot_pair_src=slot_pair_src if len(slot_pair_src) > 0 else None,
                    normal_bone_ids=n_bones if n_rigid > 0 else None,
                    subdiv_norm_ops=subdiv_norm_ops,
                )
            )
        pos += tot

    return Bag3Model(bones=tuple(bones), chunks=tuple(chunks))


def parse_anm(data: bytes) -> Bag3Animation:
    """Decode a BAG3 ``ANM\\x00`` animation file.

    Verified binary layout:
      - offs[0]..offs[1] (8-byte units from body_off): rotation keys `<4H` = (rx_u16, ry_u16, rz_u16, frame)
        where angles are centered at 0x8000: signed = u16 - 0x8000 (angle_rad = signed * 2*pi / 65536).
      - offs[2]..offs[3] (8-byte units from body_off): translation keys `<4f` = (tx, ty, tz, frame_float) (16 bytes each).
    """
    if len(data) < 0x28 or data[:4] != ANM_MAGIC:
        raise ValueError(f"not an ANM\\x00 animation: {data[:4]!r}")
    body_off = struct.unpack_from("<I", data, 0x10)[0]
    body_end = min(len(data), struct.unpack_from("<I", data, 0x14)[0])
    if body_off + 8 > body_end:
        raise ValueError(f"ANM body range [{body_off}, {body_end}] outside buffer ({len(data)})")
    _flags, frame_count, _f2, n_tracks = struct.unpack_from("<4H", data, body_off)
    if body_off + 8 + n_tracks * 14 > body_end:
        raise ValueError(f"ANM track table ({n_tracks} tracks) exceeds body end {body_end}")

    tracks: list[Bag3AnimTrack] = []
    for t in range(n_tracks):
        rec = struct.unpack_from("<7H", data, body_off + 8 + t * 14)
        offs = rec[:6]
        bone_id = rec[6]

        # offs[0]..offs[1]: rotation keyframes (8 bytes each: <4H, centered at 0x8000)
        rs_byte = body_off + offs[0] * 8
        re_byte = min(body_end, body_off + offs[1] * 8)
        r_cnt = max(0, (re_byte - rs_byte) // 8) if rs_byte <= re_byte else 0
        if r_cnt > 0:
            r_raw = np.frombuffer(data, dtype="<u2", count=r_cnt * 4, offset=rs_byte).reshape(r_cnt, 4).astype(np.int32)
            r_raw[:, :3] -= 0x8000
            rot_keys = r_raw
        else:
            rot_keys = np.zeros((0, 4), dtype=np.int32)

        # offs[2]..offs[3]: translation keyframes (16 bytes each: <4f)
        ps_byte = body_off + offs[2] * 8
        pe_byte = min(body_end, body_off + offs[3] * 8)
        p_cnt = max(0, (pe_byte - ps_byte) // 16) if ps_byte <= pe_byte else 0
        if p_cnt > 0:
            pos_keys = np.frombuffer(data, dtype="<f4", count=p_cnt * 4, offset=ps_byte).reshape(p_cnt, 4).copy()
        else:
            pos_keys = np.zeros((0, 4), dtype=np.float32)

        tracks.append(Bag3AnimTrack(bone_id=bone_id, rot_keys=rot_keys, pos_keys=pos_keys))

    return Bag3Animation(frame_count=frame_count, tracks=tuple(tracks))
