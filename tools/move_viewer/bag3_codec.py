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
    vertices: np.ndarray       # (N, 3) float32
    normals: np.ndarray        # (M, 3) float32 (may be empty)
    colors: np.ndarray         # (C, 4) uint8
    triangles: np.ndarray      # (T, 3) int32 vertex indices
    tri_uvs: np.ndarray        # (T, 3, 2) float32 UV per triangle corner (0..1)


@dataclass(frozen=True)
class Bag3Model:
    bones: tuple[Bag3Bone, ...]
    chunks: tuple[Bag3Chunk, ...]


def parse_pom(data: bytes) -> Bag3Texture:
    """Decode a BAG3 ``POM\\x00`` 4-bit linear texture and its RGBA32 CLUTs."""
    if len(data) < 0x34 or data[:4] != POM_MAGIC:
        raise ValueError(f"not a POM\\x00 texture: {data[:4]!r}")
    w, h = struct.unpack_from("<II", data, 4)
    pix_size = (w * h) // 2
    if pix_size <= 0 or pix_size > len(data) - 0x34:
        raise ValueError(f"POM dimensions {w}x{h} exceed buffer size {len(data)}")
    pix_off = len(data) - pix_size
    clut_off = 0x34
    clut_count = max(1, (pix_off - clut_off) // 64)
    cluts: list[np.ndarray] = []
    for c in range(clut_count):
        base = clut_off + c * 64
        if base + 64 > pix_off:
            break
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
    len_table_bytes: bytes,
    max_vert: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Decode BAG3 textured tristrips: 0x48-byte header + 16-byte <4H2f records, split by u32 lengths."""
    if max_vert <= 0 or len(strip_bytes) < 0x48 + 48:
        return np.zeros((0, 3), dtype=np.int32), np.zeros((0, 3, 2), dtype=np.float32)

    rec_bytes = strip_bytes[0x48:]
    n_rec = len(rec_bytes) // 16
    if n_rec < 3:
        return np.zeros((0, 3), dtype=np.int32), np.zeros((0, 3, 2), dtype=np.float32)

    # Read strip lengths from offs[7]..offs[9] (u32 entries, stop at 0)
    strip_lens: list[int] = []
    if len(len_table_bytes) >= 4:
        for (val,) in struct.iter_unpack("<I", len_table_bytes[: (len(len_table_bytes) // 4) * 4]):
            if val == 0:
                break
            if 3 <= val <= n_rec:
                strip_lens.append(val)
    if not strip_lens:
        strip_lens = [n_rec]

    tris: list[tuple[int, int, int]] = []
    uvs: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]] = []
    cursor = 0
    for slen in strip_lens:
        end = min(n_rec, cursor + slen)
        strip_v: list[int] = []
        strip_uv: list[tuple[float, float]] = []
        for idx in range(cursor, end):
            vk, _fk, _nk, _hk, uk, tvk = struct.unpack_from("<4H2f", rec_bytes, idx * 16)
            vi = vk & 0x7FFF
            if vi < max_vert:
                strip_v.append(vi)
                strip_uv.append((uk, tvk))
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
        cursor = end
        if cursor >= n_rec:
            break

    if not tris:
        return np.zeros((0, 3), dtype=np.int32), np.zeros((0, 3, 2), dtype=np.float32)
    return np.array(tris, dtype=np.int32), np.array(uvs, dtype=np.float32)


def _decode_tristrips(strip_bytes: bytes, max_vert: int) -> np.ndarray:
    """Decode PS2 BAG3 tristrip index stream (u16 headers 0x42xx + u16 indices with 0x8000 ADC)."""
    if max_vert <= 0 or len(strip_bytes) < 4:
        return np.zeros((0, 3), dtype=np.int32)
    words = struct.unpack_from(f"<{len(strip_bytes) // 2}H", strip_bytes, 0)
    tris: list[tuple[int, int, int]] = []
    i = 0
    n = len(words)
    while i < n:
        w = words[i]
        if (w & 0xFF00) == 0x4200:
            count = w & 0x00FF
            i += 1
            strip: list[tuple[int, bool]] = []
            for _ in range(count):
                if i >= n:
                    break
                val = words[i]
                i += 1
                v_idx = val & 0x7FFF
                adc = bool(val & 0x8000)
                if v_idx < max_vert:
                    strip.append((v_idx, adc))
            for k in range(2, len(strip)):
                v0, _ = strip[k - 2]
                v1, _ = strip[k - 1]
                v2, adc2 = strip[k]
                if adc2:
                    continue
                if v0 == v1 or v1 == v2 or v0 == v2:
                    continue
                if (k & 1) == 0:
                    tris.append((v0, v1, v2))
                else:
                    tris.append((v1, v0, v2))
        else:
            i += 1
    return np.array(tris, dtype=np.int32) if tris else np.zeros((0, 3), dtype=np.int32)


def parse_mdl(data: bytes) -> Bag3Model:
    """Decode a BAG3 ``MDL\\x00`` skeletal model (bones + per-bone rigid geometry chunks)."""
    if len(data) < 0x30 or data[:4] != MDL_MAGIC:
        raise ValueError(f"not a MDL\\x00 model: {data[:4]!r}")
    bones_off = struct.unpack_from("<I", data, 0x10)[0]
    geom_off = struct.unpack_from("<I", data, 0x14)[0]
    geom_end = struct.unpack_from("<I", data, 0x1C)[0]
    bone_count = struct.unpack_from("<I", data, 0x20)[0]
    chunk_count = struct.unpack_from("<I", data, 0x28)[0]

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
        tex_tris, tex_uvs = _decode_textured_strips(tex_strip_bytes, len_table_bytes, v_count)

        raw_strip_start = offs[10] if offs[11] > offs[10] else offs[7]
        raw_strip_end = offs[11] if offs[11] > raw_strip_start else offs[1]
        flat_tris = _decode_tristrips(data[base + raw_strip_start * 16 : base + raw_strip_end * 16], v_count)

        if len(tex_tris) > 0 and len(flat_tris) > 0:
            tris = np.concatenate([tex_tris, flat_tris], axis=0)
            flat_uvs = np.zeros((len(flat_tris), 3, 2), dtype=np.float32)
            tri_uvs = np.concatenate([tex_uvs, flat_uvs], axis=0)
        elif len(tex_tris) > 0:
            tris, tri_uvs = tex_tris, tex_uvs
        else:
            tris = flat_tris
            tri_uvs = np.zeros((len(flat_tris), 3, 2), dtype=np.float32)

        chunks.append(
            Bag3Chunk(
                index=c,
                bone_index=bone_idx,
                vertices=verts,
                normals=norms,
                colors=cols,
                triangles=tris,
                tri_uvs=tri_uvs,
            )
        )
        pos += tot

    return Bag3Model(bones=tuple(bones), chunks=tuple(chunks))
