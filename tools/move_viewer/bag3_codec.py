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
    indices: np.ndarray        # (H, W) uint8 (0..15)
    cluts: tuple[np.ndarray, ...]  # each (16, 4) uint8 RGBA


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
    normals: np.ndarray        # (M, 3) float32 (may be empty)
    colors: np.ndarray         # (C, 4) uint8
    triangles: np.ndarray      # (T, 3) int32 vertex indices
    tri_uvs: np.ndarray        # (T, 3, 2) float32 UV per triangle corner (0..1)
    clut_row: int = 0          # CLUT index
    tri_cluts: np.ndarray | None = None  # (T,) int32 per-triangle CLUT row index
    subdiv_ops: tuple[tuple[int, tuple[int, ...], tuple[float, ...]], ...] = ()  # (dst_idx, src_indices, weights)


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


def parse_pom(data: bytes) -> Bag3Texture:
    """Decode a BAG3 ``POM\\x00`` 4-bit linear texture and its RGBA32 CLUTs.

    Verified layout across all 8 teams:
      - 0x00..0x30: 48-byte header (`h` at +0x04, `w` at +0x08, `(n_extra_cluts << 16) | 16` at +0x18).
      - 0x30..pix_off: `clut_count = n_extra_cluts + 1` CLUTs x 64 bytes (16 RGBA32 entries each).
      - pix_off..pix_off+pix_size: `(w * h) // 2` bytes of 4-bit linear pixels (`256 x 768`).
      - pix_off+pix_size..EOF: 16-byte `.act` palette filename records.
    """
    if len(data) < 0x30 or data[:4] != POM_MAGIC:
        raise ValueError(f"not a POM\\x00 texture: {data[:4]!r}")
    h, w = struct.unpack_from("<II", data, 4)
    if w <= 0 or h <= 0 or (w * h) % 2 != 0:
        raise ValueError(f"invalid POM dimensions: {w}x{h}")
    pix_size = (w * h) // 2
    n_extra_cluts = struct.unpack_from("<I", data, 0x18)[0] >> 16
    clut_count = n_extra_cluts + 1
    clut_off = 0x30
    pix_off = clut_off + clut_count * 64
    if pix_off + pix_size > len(data):
        raise ValueError(f"POM payload {pix_off}+{pix_size} exceeds buffer size {len(data)}")
    cluts: list[np.ndarray] = []
    for c in range(clut_count):
        base = clut_off + c * 64
        raw = np.frombuffer(data, dtype=np.uint8, count=64, offset=base).reshape(16, 4).copy()
        # PS2 GS alpha is 0..128 (0x80 = opaque); scale to 0..255
        raw[:, 3] = np.clip(raw[:, 3].astype(np.int32) * 2, 0, 255).astype(np.uint8)
        cluts.append(raw)
    packed = np.frombuffer(data, dtype=np.uint8, count=pix_size, offset=pix_off)
    lo = packed & 0x0F
    hi = (packed >> 4) & 0x0F
    idx = np.empty(w * h, dtype=np.uint8)
    idx[0::2] = lo
    idx[1::2] = hi
    return Bag3Texture(width=w, height=h, indices=idx.reshape(h, w), cluts=tuple(cluts))


def _decode_textured_strips(
    strip_bytes: bytes,
    _len_table_bytes: bytes,
    max_vert: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Decode BAG3 offs[9]..offs[10] textured primitives per SLPM_620.29 0x00233c48..0x00233d18.

    Stream layout:
      - If u32 at +0x08 == 0: 0x40-byte GS register block (TEX1/TEXA/CLAMP/TEX0).
      - Else count = u32 at +0x08 (>= 3), clut_id = u32 at +0x0C >> 16: 0x10-byte header
        followed by `count` x 16-byte records `<2f2I` = (u, v, v_idx, n_idx).
    """
    if max_vert <= 0 or len(strip_bytes) < 0x10:
        return (
            np.zeros((0, 3), dtype=np.int32),
            np.zeros((0, 3, 2), dtype=np.float32),
            np.zeros((0,), dtype=np.int32),
        )

    tris: list[tuple[int, int, int]] = []
    uvs: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]] = []
    cluts: list[int] = []
    pos = 0
    n_bytes = len(strip_bytes)
    while pos + 0x10 <= n_bytes:
        count, clut_word = struct.unpack_from("<II", strip_bytes, pos + 8)
        if count == 0:
            pos += 0x40
            continue
        strip_clut = (clut_word >> 16) & 0xFFFF
        rec_start = pos + 0x10
        rec_end = rec_start + count * 0x10
        if rec_end > n_bytes:
            break
        strip_v: list[int] = []
        strip_uv: list[tuple[float, float]] = []
        for k in range(count):
            u, tv, v_raw, _n_raw = struct.unpack_from("<2f2I", strip_bytes, rec_start + k * 0x10)
            vi = v_raw & 0x7FFF
            if vi < max_vert:
                strip_v.append(vi)
                strip_uv.append((u, tv))
        for k in range(2, len(strip_v)):
            a, b, c = strip_v[k - 2], strip_v[k - 1], strip_v[k]
            if a == b or b == c or a == c:
                continue
            ua, ub, uc = strip_uv[k - 2], strip_uv[k - 1], strip_uv[k]
            if (k & 1) == 0:
                tris.append((a, b, c))
                uvs.append((ua, ub, uc))
            else:
                tris.append((b, a, c))
                uvs.append((ub, ua, uc))
            cluts.append(strip_clut)
        pos = rec_end

    if not tris:
        return (
            np.zeros((0, 3), dtype=np.int32),
            np.zeros((0, 3, 2), dtype=np.float32),
            np.zeros((0,), dtype=np.int32),
        )
    return (
        np.array(tris, dtype=np.int32),
        np.array(uvs, dtype=np.float32),
        np.array(cluts, dtype=np.int32),
    )


def _decode_g3_strips(data: bytes, start_off: int, strip_count: int, max_vert: int) -> np.ndarray:
    """Decode BAG3 offs[8]..offs[9] Gouraud/flat character strips per SLPM_620.29 FUN_00232030.

    Layout: `strip_count` (= *(base + 0x88)) strips, each starting with 8-byte header `<II`
    where w0 = vertex count `cnt`, followed by `cnt` x 8-byte records `<II` = (v_idx, n_idx).
    """
    if strip_count <= 0 or max_vert <= 0:
        return np.zeros((0, 3), dtype=np.int32)
    tris: list[tuple[int, int, int]] = []
    pos = start_off
    n = len(data)
    for _ in range(strip_count):
        if pos + 8 > n:
            break
        cnt, _hdr1 = struct.unpack_from("<II", data, pos)
        pos += 8
        if cnt > 4096 or pos + cnt * 8 > n:
            break
        strip: list[int] = []
        for i in range(cnt):
            vi, _ni = struct.unpack_from("<II", data, pos + i * 8)
            if vi < max_vert:
                strip.append(vi)
        pos += cnt * 8
        for k in range(2, len(strip)):
            v0, v1, v2 = strip[k - 2], strip[k - 1], strip[k]
            if v0 == v1 or v1 == v2 or v0 == v2:
                continue
            if (k & 1) == 0:
                tris.append((v0, v1, v2))
            else:
                tris.append((v1, v0, v2))
    return np.array(tris, dtype=np.int32) if tris else np.zeros((0, 3), dtype=np.int32)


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
    byte_end = base + (v_start + v_count) * 16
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
        if pos >= geom_end:
            break
        tot, pay, hoff, _f3, _f4, f5 = struct.unpack_from("<6I", data, pos)
        if tot == 0 or pos + tot > len(data):
            raise ValueError(f"invalid chunk {c} at 0x{pos:x} (tot=0x{tot:x})")
        bone_idx = (f5 >> 16) & 0xFFFF
        base = pos + hoff
        offs = struct.unpack_from("<14I", data, base)
        # offs[3]..offs[4]: normals; offs[4]..offs[5]: vertices; offs[6]..offs[7]: colors; offs[7]..offs[11]: strips
        n_start, v_start, uv_start, col_start, strip_start = offs[3], offs[4], offs[5], offs[6], offs[7]
        strip_end = offs[11] if offs[11] > strip_start else offs[1]

        n_count = max(0, v_start - n_start)
        v_count = max(0, uv_start - v_start)
        c_count = max(0, strip_start - col_start)

        verts = (
            np.frombuffer(data, dtype="<f4", count=v_count * 4, offset=base + v_start * 16)
            .reshape(v_count, 4)[:, :3]
            .copy()
            if v_count > 0
            else np.zeros((0, 3), dtype=np.float32)
        )
        norms = (
            np.frombuffer(data, dtype="<f4", count=n_count * 4, offset=base + n_start * 16)
            .reshape(n_count, 4)[:, :3]
            .copy()
            if n_count > 0
            else np.zeros((0, 3), dtype=np.float32)
        )
        cols = (
            np.frombuffer(data, dtype="<u4", count=c_count * 4, offset=base + col_start * 16)
            .reshape(c_count, 4)
            .clip(0, 255)
            .astype(np.uint8)
            if c_count > 0
            else np.zeros((0, 4), dtype=np.uint8)
        )
        len_table_bytes = data[base + offs[7] * 16 : base + offs[9] * 16] if offs[9] > offs[7] else b""
        tex_strip_bytes = data[base + offs[9] * 16 : base + offs[10] * 16] if offs[10] > offs[9] else b""
        tex_tris, tex_uvs, tex_cluts = _decode_textured_strips(tex_strip_bytes, len_table_bytes, v_count)

        g3_count = struct.unpack_from("<I", data, base + 0x88)[0] if base + 0x8C <= len(data) else 0
        g3_tris = _decode_g3_strips(data, base + offs[8] * 16, g3_count, v_count) if g3_count > 0 else np.zeros((0, 3), dtype=np.int32)

        if len(tex_tris) > 0:
            tris, tri_uvs = tex_tris, tex_uvs
            extra_g3 = g3_tris if len(g3_tris) > 0 else None
        elif len(g3_tris) > 0:
            tris = g3_tris
            tri_uvs = np.zeros((len(g3_tris), 3, 2), dtype=np.float32)
            extra_g3 = None
        else:
            # offs[10]..offs[11] alone (bones 75..91, col=(40,40,40)) is the PS2 shadow/silhouette volume; omit.
            tris = np.zeros((0, 3), dtype=np.int32)
            tri_uvs = np.zeros((0, 3, 2), dtype=np.float32)
            extra_g3 = None

        # Per-chunk bone palette from header +0x14 (s16 count, followed by count x s16 bone IDs)
        n_cbones = struct.unpack_from("<h", data, pos + 0x14)[0]
        if n_cbones > 0 and pos + 0x16 + n_cbones * 2 <= base:
            cbones = struct.unpack_from(f"<{n_cbones}h", data, pos + 0x16)
        else:
            cbones = (bone_idx,)

        # Assign each vertex to its bone from SLPM_620.29 0x00232030 tables (s1 at offs[2], t2 at s1+(s4+1)*16)
        v_bones = np.full(v_count, cbones[0] if cbones else bone_idx, dtype=np.int32)
        s4 = struct.unpack_from("<I", data, base + 0x38)[0] if base + 0x3C <= len(data) else 0
        if s4 > 0 and v_count > 0:
            s1_off = base + offs[2] * 16
            t2_off = s1_off + (s4 + 1) * 16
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

        # Blended joint vertices (SLPM_620.29 0x0023250c):
        # start_blend = *(base+0x4c) + *(base+0x50) + *(base+0x54); tail qwords are <4I source vertex indices.
        if base + 0x58 <= len(data):
            b0, b1, b2 = struct.unpack_from("<3I", data, base + 0x4C)
            blend_start = min(v_count, int(b0 + b1 + b2))
        else:
            blend_start = v_count
        blend_count = max(0, v_count - blend_start)
        if blend_count > 0:
            blend_indices = (
                np.frombuffer(data, dtype="<u4", count=blend_count * 4, offset=base + (v_start + blend_start) * 16)
                .reshape(blend_count, 4)
                .astype(np.int32)
            )
        else:
            blend_indices = np.zeros((0, 4), dtype=np.int32)

        subdiv_ops = _decode_subdiv_ops(data, base, v_start, v_count, blend_start)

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
            )
        )
        if extra_g3 is not None:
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
                    triangles=extra_g3,
                    tri_uvs=np.zeros((len(extra_g3), 3, 2), dtype=np.float32),
                    clut_row=0,
                    subdiv_ops=subdiv_ops,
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
    body_end = struct.unpack_from("<I", data, 0x14)[0]
    _flags, frame_count, _f2, n_tracks = struct.unpack_from("<4H", data, body_off)

    tracks: list[Bag3AnimTrack] = []
    for t in range(n_tracks):
        rec = struct.unpack_from("<7H", data, body_off + 8 + t * 14)
        offs = rec[:6]
        bone_id = rec[6]

        # offs[0]..offs[1]: rotation keyframes (8 bytes each: <4H, centered at 0x8000)
        rs_byte = body_off + offs[0] * 8
        re_byte = min(body_end, body_off + offs[1] * 8)
        r_cnt = max(0, (re_byte - rs_byte) // 8)
        if r_cnt > 0:
            r_raw = np.frombuffer(data, dtype="<u2", count=r_cnt * 4, offset=rs_byte).reshape(r_cnt, 4).astype(np.int32)
            r_raw[:, :3] -= 0x8000
            rot_keys = r_raw
        else:
            rot_keys = np.zeros((0, 4), dtype=np.int32)

        # offs[2]..offs[3]: translation keyframes (16 bytes each: <4f)
        ps_byte = body_off + offs[2] * 8
        pe_byte = min(body_end, body_off + offs[3] * 8)
        p_cnt = max(0, (pe_byte - ps_byte) // 16)
        if p_cnt > 0:
            pos_keys = np.frombuffer(data, dtype="<f4", count=p_cnt * 4, offset=ps_byte).reshape(p_cnt, 4).copy()
        else:
            pos_keys = np.zeros((0, 4), dtype=np.float32)

        tracks.append(Bag3AnimTrack(bone_id=bone_id, rot_keys=rot_keys, pos_keys=pos_keys))

    return Bag3Animation(frame_count=frame_count, tracks=tuple(tracks))
