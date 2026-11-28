"""Fase 3: Convert BAG3 (PS2) dancers to BAG2 (PS1) viewer-only format.

Converts ``_work/bag3/extracted/teams/<team>/dancer_<0..3>/`` into
``_work/move-viewer/bag3_characters/<team>/dancer_<0..3>/``:
  - ``model.bin``: BAG2 skeletal model (nodes <= 255 verts each, FT3 textured triangles)
  - ``tex_0.tim``, ``tex_1.tim``, ``tex_2.tim``: 256x256 4-bit TIM pages from ``tex.pom``
  - ``motions_bag2.bin``: 101-slot BAG2 motion bank (neutral/stand pose bank for viewer pilot)
  - ``meta.json``: ``viewer_only: true``, ``slot_map``, provenance and conversion audit metrics

Never modifies any game install, ``mods-src/``, ``patches/`` or runtime payload.

Usage:
    py -3.13 tools/move_viewer/bag3_to_bag2.py --team break
    py -3.13 tools/move_viewer/bag3_to_bag2.py --all
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.move_viewer import bag3_anim_encode, bag3_codec, model_codec  # noqa: E402
from tools.move_viewer.bag3_extract import BAG3_TEAMS  # noqa: E402
from tools.workflow.project_config import (  # noqa: E402
    assert_write_target,
    load_config,
    require_paths,
)

# BAG2 model constants (verified against tools/move_viewer/model_codec.py)
MESH_HEADER_WORDS = 0x48
NO_LINK = -1
BAG2_WORLD_SCALE = 12.0   # BAG3 ~175 units -> BAG2 ~2100 PS1 units (fixed-point)
MAX_VERTS_PER_MESH = 250  # FT3 vertex indices are u8 (0..255)

# Official Dance Summit 2001 (BAG3) dancer names by team and dancer_0..3 slot
# Verified against BIN/PROFILE.BIN (0x01ee0..0x020e0), SLPM_620.29 (0x7a8a0..0x7a8f0) and POM .act tables.
BAG3_DANCER_NAMES: dict[str, tuple[str, str, str, str]] = {
    "afri":  ("Cindy", "Sahara", "Kei", "Me"),
    "break": ("Suzuki", "Honda", "3D", "G-Pan"),
    "capo":  ("Micro", "Utan", "Dragon", "Texas"),
    "disco": ("Miranda", "Planet", "Apollo", "Orion"),
    "hipm":  ("Bat", "Meat", "Jason", "Duck"),
    "hipw":  ("Banbi", "Candy", "Betty", "Olive"),
    "house": ("Cherry", "Marguerite", "Saffron", "Jasmine"),
    "jazz":  ("Imawa", "Tomoe", "Shogun", "Hamamatsu"),
}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _rgba_to_ps1_bgr555(rgba: np.ndarray) -> int:
    if int(rgba[3]) < 36:
        return 0x0000  # PS1 TIM transparent texel
    r = int(rgba[0]) >> 3
    g = int(rgba[1]) >> 3
    b = int(rgba[2]) >> 3
    bgr = (b << 10) | (g << 5) | r
    return bgr if bgr != 0 else 0x8000  # opaque black uses STP=1 so it is not transparent


def pom_to_tim_pages(tex: bag3_codec.Bag3Texture) -> list[bytes]:
    """Split a BAG3 4-bit or 8-bit POM texture into standard <=256x256 PS1 TIM files."""
    if not tex.cluts:
        raise ValueError("POM texture has no CLUTs")
    if tex.width <= 0 or tex.height <= 0 or tex.indices.shape != (tex.height, tex.width):
        raise ValueError(f"invalid POM shape: {tex.indices.shape} vs {tex.width}x{tex.height}")
    is_8bpp = tex.bpp == 8
    align = 2 if is_8bpp else 4
    if tex.width % align != 0:
        raise ValueError(f"POM width {tex.width} not divisible by {align} for {tex.bpp}bpp TIM")
    clut_entries = 256 if is_8bpp else 16
    clut_rows = len(tex.cluts)
    clut_data = bytearray()
    for c in range(clut_rows):
        row = tex.cluts[c]
        for i in range(clut_entries):
            clut_data.extend(struct.pack("<H", _rgba_to_ps1_bgr555(row[i])))

    flags = 0x09 if is_8bpp else 0x08  # 8bpp+CLUT or 4bpp+CLUT
    pages_y = max(1, (tex.height + 255) // 256)
    tims: list[bytes] = []
    for p in range(pages_y):
        sub = tex.indices[p * 256 : min(tex.height, (p + 1) * 256), :]
        h, w = sub.shape
        if is_8bpp:
            pix_bytes = sub.astype(np.uint8).tobytes()
            iw = w // 2  # width in 16-bit halfwords (2 pixels per halfword)
        else:
            # Pack 4-bit pixels (2 pixels per byte: low nibble = even x, high nibble = odd x)
            lo = sub[:, 0::2] & 0x0F
            hi = (sub[:, 1::2] & 0x0F) << 4
            pix_bytes = (lo | hi).astype(np.uint8).tobytes()
            iw = w // 4  # width in 16-bit halfwords (4 pixels per halfword)

        out = bytearray()
        out.extend(struct.pack("<II", 0x10, flags))
        out.extend(struct.pack("<IHHHH", 12 + len(clut_data), 0, 480, clut_entries, clut_rows))
        out.extend(clut_data)
        out.extend(struct.pack("<IHHHH", 12 + len(pix_bytes), p * 64, 0, iw, h))
        out.extend(pix_bytes)
        tims.append(bytes(out))
    return tims


def _quantize_normal(vec: np.ndarray) -> tuple[int, int, int]:
    """Quantize a 3D unit normal into PS1 signed 12-bit fixed-point (4096 = 1.0)."""
    nrm = float(np.linalg.norm(vec))
    if nrm < 1e-6:
        return (0, 0, 4096)
    u = vec / nrm
    return (
        max(-4096, min(4096, int(round(float(u[0]) * 4096.0)))),
        max(-4096, min(4096, int(round(float(u[1]) * 4096.0)))),
        max(-4096, min(4096, int(round(float(u[2]) * 4096.0)))),
    )


def _pack_export_mesh_bag2(verts_s16: list[tuple[int, int, int]], gidxs: list[int]) -> bytes:
    """Pack an export-only BAG2 type-1 mesh (0 primitives) that publishes bone boundary vertices."""
    n_verts = len(verts_s16)
    if n_verts == 0 or n_verts > 255 or len(gidxs) != n_verts:
        raise ValueError(f"invalid export anchor mesh: verts={n_verts} gidxs={len(gidxs)}")
    hdr = [0] * MESH_HEADER_WORDS
    hdr[0] = 1
    hdr[0x25] = n_verts
    hdr[0x29] = n_verts  # exports count
    out = bytearray(struct.pack(f"<{MESH_HEADER_WORDS}I", *hdr))
    for x, y, z in verts_s16:
        out.extend(struct.pack("<4h", x, y, z, 0))
    for slot, gidx in enumerate(gidxs):
        out.extend(struct.pack("<I", (slot & 0xFF) | ((gidx & 0xFFFF) << 16)))
    return bytes(out)


def _pack_mesh_bag2(
    verts_xyz: np.ndarray,
    tris: np.ndarray,
    tri_uvs: np.ndarray,
    clut_row: int = 0,
    num_pages: int = 3,
    max_clut: int = 1,
    flat_rgb: tuple[int, int, int] | None = None,
    color_base: int = 0,
    tri_cluts: np.ndarray | None = None,
    tex_height: int = 768,
    tri_tex_ids: np.ndarray | None = None,
    tri_cidx: np.ndarray | None = None,
    slot_rgbs: np.ndarray | None = None,
    slot_normals: np.ndarray | None = None,
    aux_tex_info: tuple[int, int, int] | None = None,
    imports: list[tuple[int, int]] | None = None,
) -> tuple[bytes, int]:
    """Pack a rigid/skinned mesh (<= 255 scratch slots) into BAG2 type-1 mesh format (GT3 or G3).

    ``imports`` is a list of ``(global_idx, local_scratch_slot)`` pairs for cross-bone vertices
    exported by earlier bones in DFS walk order. Returns ``(mesh_bytes, consumed_color_slots)``.
    """
    if num_pages <= 0 or num_pages > 32:
        raise ValueError(f"num_pages must be in 1..32, got {num_pages}")
    n_verts = len(verts_xyz)
    n_tris = len(tris)
    imp_list = imports or []
    if n_tris * 2 > 32767:
        raise ValueError(f"double-sided triangle count {n_tris * 2} exceeds BAG2 s16 limit")
    max_slot = n_verts - 1
    for _gidx, lslot in imp_list:
        if lslot < n_verts or lslot > 255:
            raise ValueError(f"invalid import scratch slot {lslot} for n_verts={n_verts}")
        if lslot > max_slot:
            max_slot = lslot
    if n_verts > 256 or max_slot > 255:
        raise ValueError(f"mesh scratch slots exceed u8 limit (n_verts={n_verts}, max_slot={max_slot})")
    if n_tris > 0 and (int(tris.min()) < 0 or int(tris.max()) > max_slot):
        raise ValueError(f"triangle vertex index out of scratch bounds [0, {max_slot}]")
    use_flat = flat_rgb is not None
    default_rgb = flat_rgb if flat_rgb is not None else (91, 91, 91)

    # Deduplicate (material_rgb, quantized_normal) entries across all triangle corners -> NormalGroups.
    groups_map: dict[tuple[int, int, int], list[tuple[int, int, int]]] = {}
    pair_local: dict[tuple[tuple[int, int, int], tuple[int, int, int]], tuple[tuple[int, int, int], int]] = {}
    tri_keys: list[list[tuple[tuple[int, int, int], tuple[int, int, int]]]] = []
    n_slots = len(slot_rgbs) if slot_rgbs is not None else 0
    n_snorms = len(slot_normals) if slot_normals is not None else 0

    for idx in range(n_tris):
        row_keys: list[tuple[tuple[int, int, int], tuple[int, int, int]]] = []
        for k in range(3):
            rgb = default_rgb
            qn = (0, 0, 4096)
            if tri_cidx is not None and idx < len(tri_cidx):
                ci = int(tri_cidx[idx, k])
                if 0 <= ci < n_slots:
                    srgb = slot_rgbs[ci]
                    rgb = (int(srgb[0]), int(srgb[1]), int(srgb[2]))
                if 0 <= ci < n_snorms:
                    qn = _quantize_normal(slot_normals[ci])
            key = (rgb, qn)
            if key not in pair_local:
                glist = groups_map.setdefault(rgb, [])
                pair_local[key] = (rgb, len(glist))
                glist.append(qn)
            row_keys.append(key)
        tri_keys.append(row_keys)

    if not groups_map:
        groups_map[default_rgb] = [(0, 0, 4096)]

    # Assign contiguous global color indices across sorted NormalGroups
    sorted_rgbs = sorted(groups_map.keys())
    group_base: dict[tuple[int, int, int], int] = {}
    cursor = color_base
    for rgb in sorted_rgbs:
        group_base[rgb] = cursor
        cursor += len(groups_map[rgb])
    consumed = cursor - color_base
    if cursor > 0xFFFF:
        raise ValueError(f"BAG2 color table overflow: {cursor} > 65535")

    hdr = [0] * MESH_HEADER_WORDS
    hdr[0] = 1                    # type 1 = mesh
    hdr[0x25] = n_verts           # local vertex count (slots 0..n_verts-1)
    hdr[0x26] = color_base        # unique global color_base in pose.py color table
    hdr[0x27] = len(sorted_rgbs)  # NormalGroup count (one per unique material RGB)
    hdr[0x2A] = len(imp_list)     # imported cross-bone vertex count
    if use_flat:
        hdr[0x2E] = n_tris * 2    # G3 Gouraud double-sided (PS2 GS has no backface culling)
    else:
        hdr[0x2D] = n_tris * 2    # GT3 textured Gouraud double-sided

    out = bytearray(struct.pack(f"<{MESH_HEADER_WORDS}I", *hdr))
    # Vertices: n_verts * (s16 x, s16 y, s16 z, s16 pad)
    for v in verts_xyz:
        x = max(-32767, min(32767, int(round(float(v[0])))))
        y = max(-32767, min(32767, int(round(float(v[1])))))
        z = max(-32767, min(32767, int(round(float(v[2])))))
        out.extend(struct.pack("<4h", x, y, z, 0))
    # NormalGroups: each has col_word, count, then count * (s16 nx, s16 ny, s16 nz, s16 pad)
    for rgb in sorted_rgbs:
        r, g, b = rgb
        col_word = (r & 0xFF) | ((g & 0xFF) << 8) | ((b & 0xFF) << 16)
        nlist = groups_map[rgb]
        out.extend(struct.pack("<II", col_word, len(nlist)))
        for nx, ny, nz in nlist:
            out.extend(struct.pack("<4h", nx, ny, nz, 0))
    # Imports: (gidx_u16 | (local_slot_u16 << 16))
    for gidx, local_slot in imp_list:
        out.extend(struct.pack("<I", (gidx & 0xFFFF) | ((local_slot & 0xFFFF) << 16)))

    if use_flat:
        # G3 records (kind 0x2E, 3 words = 12 bytes each): emit both windings for PS2 GS parity
        for idx in range(n_tris):
            a, b_, c = int(tris[idx, 0]), int(tris[idx, 1]), int(tris[idx, 2])
            k0, k1, k2 = tri_keys[idx]
            ca = group_base[pair_local[k0][0]] + pair_local[k0][1]
            cb = group_base[pair_local[k1][0]] + pair_local[k1][1]
            cc = group_base[pair_local[k2][0]] + pair_local[k2][1]
            out.extend(struct.pack("<4BHHHH", 0, a, b_, c, ca, cb, cc, 0))
            out.extend(struct.pack("<4BHHHH", 0, a, c, b_, ca, cc, cb, 0))
        return bytes(out), consumed

    # GT3 records (kind 0x2D, 5 words = 20 bytes each): emit both windings for PS2 GS parity.
    # PS2 GS TEX0_1 TH must be a power of 2 (768 -> 1024, 512 -> 512, 256 -> 256, 128 -> 128).
    main_pages = aux_tex_info[0] if aux_tex_info is not None else num_pages
    main_h_pow2 = float(1 << (max(1, tex_height) - 1).bit_length())
    default_clut = clut_row % max(1, max_clut)
    for idx in range(n_tris):
        a, b_, c = int(tris[idx, 0]), int(tris[idx, 1]), int(tris[idx, 2])
        k0, k1, k2 = tri_keys[idx]
        ca = group_base[pair_local[k0][0]] + pair_local[k0][1]
        cb = group_base[pair_local[k1][0]] + pair_local[k1][1]
        cc = group_base[pair_local[k2][0]] + pair_local[k2][1]
        u_vals = [float(tri_uvs[idx, k, 0]) for k in range(3)]
        tex_id = int(tri_tex_ids[idx]) if tri_tex_ids is not None and idx < len(tri_tex_ids) else 0
        if tex_id == 1 and aux_tex_info is not None:
            aux_page0, aux_h, aux_cluts = aux_tex_info
            aux_h_pow2 = float(1 << (max(1, aux_h) - 1).bit_length())
            v_px = [float(tri_uvs[idx, k, 1]) * aux_h_pow2 for k in range(3)]
            page_off = max(0, int((sum(v_px) / 3.0) // 256.0))
            page = min(num_pages - 1, aux_page0 + page_off)
            page_y0 = (page - aux_page0) * 256.0
            c_row = (int(tri_cluts[idx]) % max(1, aux_cluts)) if tri_cluts is not None and idx < len(tri_cluts) else 0
            v_max = min(255, max(0, aux_h - int(page_y0) - 1))
        else:
            v_px = [float(tri_uvs[idx, k, 1]) * main_h_pow2 for k in range(3)]
            page = min(max(1, main_pages) - 1, max(0, int((sum(v_px) / 3.0) // 256.0)))
            page_y0 = page * 256.0
            c_row = (
                (int(tri_cluts[idx]) % max(1, max_clut))
                if tri_cluts is not None and idx < len(tri_cluts)
                else default_clut
            )
            v_max = min(255, max(0, tex_height - int(page_y0) - 1))
        tex_word = ((c_row & 0xFF) << 8) | (page & 0x1F)
        u0 = max(0, min(255, int(round(u_vals[0] * 255.0))))
        v0 = max(0, min(v_max, int(round(v_px[0] - page_y0))))
        u1 = max(0, min(255, int(round(u_vals[1] * 255.0))))
        v1 = max(0, min(v_max, int(round(v_px[1] - page_y0))))
        u2 = max(0, min(255, int(round(u_vals[2] * 255.0))))
        v2 = max(0, min(v_max, int(round(v_px[2] - page_y0))))
        out.extend(struct.pack("<4BHHHH6BH", 0, a, b_, c, ca, cb, cc, 0, u0, v0, u1, v1, u2, v2, tex_word))
        out.extend(struct.pack("<4BHHHH6BH", 0, a, c, b_, ca, cc, cb, 0, u0, v0, u2, v2, u1, v1, tex_word))
    return bytes(out), consumed


def _split_skinned_submeshes(
    vertices: np.ndarray,
    vert_gidxs: np.ndarray,
    triangles: np.ndarray,
    tri_uvs: np.ndarray,
    tri_cluts: np.ndarray | None,
    tri_tex_ids: np.ndarray | None,
    tri_cidx: np.ndarray | None,
) -> list[
    tuple[
        np.ndarray,
        list[tuple[int, int]],
        np.ndarray,
        np.ndarray,
        np.ndarray | None,
        np.ndarray | None,
        np.ndarray | None,
    ]
]:
    """Split a bone's submesh into batches of <= MAX_VERTS_PER_MESH total scratch slots (local + imported)."""
    if len(triangles) == 0 or len(vertices) == 0:
        return []
    batches: list[
        tuple[
            np.ndarray,
            list[tuple[int, int]],
            np.ndarray,
            np.ndarray,
            np.ndarray | None,
            np.ndarray | None,
            np.ndarray | None,
        ]
    ] = []
    cur_tris: list[int] = []
    cur_verts: set[int] = set()

    def _flush() -> None:
        local_orig = sorted(v for v in cur_verts if int(vert_gidxs[v]) < 0)
        imp_orig = sorted(v for v in cur_verts if int(vert_gidxs[v]) >= 0)
        slot_of: dict[int, int] = {}
        local_xyz = np.empty((len(local_orig), 3), dtype=np.float32)
        for slot, orig in enumerate(local_orig):
            slot_of[orig] = slot
            local_xyz[slot] = vertices[orig]
        imports: list[tuple[int, int]] = []
        base_imp = len(local_orig)
        for k, orig in enumerate(imp_orig):
            slot = base_imp + k
            slot_of[orig] = slot
            imports.append((int(vert_gidxs[orig]), slot))
        remapped = np.array([[slot_of[int(v)] for v in triangles[ti]] for ti in cur_tris], dtype=np.int32)
        sub_cluts = tri_cluts[cur_tris] if tri_cluts is not None else None
        sub_tids = tri_tex_ids[cur_tris] if tri_tex_ids is not None else None
        sub_cidx = tri_cidx[cur_tris] if tri_cidx is not None else None
        batches.append((local_xyz, imports, remapped, tri_uvs[cur_tris], sub_cluts, sub_tids, sub_cidx))

    for t_idx in range(len(triangles)):
        tri = triangles[t_idx]
        new_v = [int(v) for v in tri if int(v) not in cur_verts]
        if len(cur_verts) + len(new_v) > MAX_VERTS_PER_MESH and cur_tris:
            _flush()
            cur_tris, cur_verts = [], set()
        for v in tri:
            cur_verts.add(int(v))
        cur_tris.append(t_idx)
    if cur_tris:
        _flush()
    return batches


def _compute_chunk_slot_normals(
    c: bag3_codec.Bag3Chunk,
    wp_all: np.ndarray,
    get_world_rot: Any,
    bone_count: int,
) -> np.ndarray | None:
    """Evaluate exact PS2 VU0 world-space normals per color slot (rigid + subdivided + g3 pair avg)."""
    if c.slot_norm_ids is None or len(c.slot_norm_ids) == 0:
        return None
    n_rigid = len(c.normals)
    n_sub = len(c.subdiv_norm_ops)
    norm_pool = np.zeros((n_rigid + n_sub, 3), dtype=np.float32)

    if n_rigid > 0:
        n_bids = c.normal_bone_ids if c.normal_bone_ids is not None and len(c.normal_bone_ids) == n_rigid else None
        if n_bids is not None:
            for bid in np.unique(n_bids):
                mask = n_bids == bid
                rot = get_world_rot(int(bid)) if 0 <= int(bid) < bone_count else np.eye(3, dtype=np.float64)
                nw = (c.normals[mask].astype(np.float64) @ rot.T).astype(np.float32)
                lens = np.linalg.norm(nw, axis=1, keepdims=True)
                nw = np.where(lens > 1e-6, nw / np.maximum(lens, 1e-6), np.array([0.0, 0.0, 1.0], dtype=np.float32))
                norm_pool[:n_rigid][mask] = nw
        else:
            norm_pool[:n_rigid] = c.normals

    for i, vids in enumerate(c.subdiv_norm_ops):
        if len(vids) >= 3:
            vc = wp_all[vids[0]].astype(np.float64)
            e_prev = wp_all[vids[1]].astype(np.float64) - vc
            acc = np.zeros(3, dtype=np.float64)
            for k in range(2, len(vids)):
                e_cur = wp_all[vids[k]].astype(np.float64) - vc
                acc += np.cross(e_prev, e_cur)
                e_prev = e_cur
            ln = float(np.linalg.norm(acc))
            norm_pool[n_rigid + i] = (acc / ln).astype(np.float32) if ln > 1e-6 else np.array([0.0, 0.0, 1.0], dtype=np.float32)
        else:
            norm_pool[n_rigid + i] = np.array([0.0, 0.0, 1.0], dtype=np.float32)

    n_slots = len(c.slot_norm_ids)
    slot_normals = np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float32), (n_slots, 1))
    pair_src = c.slot_pair_src
    for s in range(n_slots):
        ni = int(c.slot_norm_ids[s])
        if 0 <= ni < len(norm_pool):
            slot_normals[s] = norm_pool[ni]
        elif pair_src is not None and s < len(pair_src) and pair_src[s, 0] >= 0:
            s0, s1 = int(pair_src[s, 0]), int(pair_src[s, 1])
            if 0 <= s0 < s and 0 <= s1 < s:
                avg = slot_normals[s0].astype(np.float64) + slot_normals[s1].astype(np.float64)
                ln = float(np.linalg.norm(avg))
                slot_normals[s] = (avg / ln).astype(np.float32) if ln > 1e-6 else slot_normals[s0]
    return slot_normals


def convert_bag3_model_to_bag2(
    mdl: bag3_codec.Bag3Model,
    num_pages: int = 3,
    max_clut: int = 1,
    tex_height: int = 768,
    anm_bone_pairs: list[tuple[int, int]] | None = None,
    aux_tex_info: tuple[int, int, int] | None = None,
) -> tuple[bytes, dict[str, Any]]:
    """Convert a decoded Bag3Model into a BAG2 ``model.bin`` byte buffer."""
    def local_mat(b: bag3_codec.Bag3Bone) -> np.ndarray:
        f = b.matrix.flatten()
        rx, ry, rz = float(f[4]), float(f[5]), float(f[6])
        sx, sy, sz = float(f[8]), float(f[9]), float(f[10])
        tx, ty, tz = float(f[12]), float(f[13]), float(f[14])
        R = bag3_anim_encode.euler_zyx_matrix(rx, ry, rz).astype(np.float32)
        M = np.eye(4, dtype=np.float32)
        M[:3, :3] = R @ np.diag([sx, sy, sz]).astype(np.float32)
        M[:3, 3] = [tx, ty, tz]
        return M

    world: dict[int, np.ndarray] = {}
    world_rot: dict[int, np.ndarray] = {}
    visiting_w: set[int] = set()
    visiting_r: set[int] = set()

    def get_world(idx: int) -> np.ndarray:
        if idx in world:
            return world[idx]
        if idx in visiting_w:
            return np.eye(4, dtype=np.float32)
        visiting_w.add(idx)
        b = mdl.bones[idx]
        m = local_mat(b)
        if 0 <= b.parent < len(mdl.bones) and b.parent != idx:
            m = get_world(b.parent) @ m
        visiting_w.discard(idx)
        world[idx] = m
        return m

    def get_world_rot(idx: int) -> np.ndarray:
        if idx in world_rot:
            return world_rot[idx]
        if idx in visiting_r:
            return np.eye(3, dtype=np.float64)
        visiting_r.add(idx)
        b = mdl.bones[idx]
        f = b.matrix.flatten()
        r = bag3_anim_encode.euler_zyx_matrix(float(f[4]), float(f[5]), float(f[6]))
        if 0 <= b.parent < len(mdl.bones) and b.parent != idx:
            r = get_world_rot(b.parent) @ r
        visiting_r.discard(idx)
        world_rot[idx] = r
        return r

    if anm_bone_pairs is None:
        primary_mdl = [b for b in bag3_anim_encode.BAG3_PRIMARY_BONES if 0 <= b < len(mdl.bones)]
        if not primary_mdl:
            primary_mdl = [0]
    else:
        primary_mdl = [mdl_bid for _anm_id, mdl_bid in anm_bone_pairs]
    primary_to_node = {bid: idx for idx, bid in enumerate(primary_mdl)}

    def nearest_primary_node(bid: int) -> int:
        cur = bid
        seen: set[int] = set()
        while 0 <= cur < len(mdl.bones) and cur not in seen:
            if cur in primary_to_node:
                return primary_to_node[cur]
            seen.add(cur)
            p = mdl.bones[cur].parent
            if p == cur or p < 0:
                break
            cur = p
        return 0

    # World rest positions and pure rotations of all animated bones
    primary_world_pos: list[np.ndarray] = []
    primary_parent_node: list[int] = []
    rest_world_rots: dict[int, np.ndarray] = {}
    for idx, bid in enumerate(primary_mdl):
        wpos = get_world(bid)[:3, 3] if 0 <= bid < len(mdl.bones) else np.zeros(3, dtype=np.float32)
        rest_world_rots[bid] = get_world_rot(bid) if 0 <= bid < len(mdl.bones) else np.eye(3, dtype=np.float64)
        primary_world_pos.append(wpos)
        if idx == 0:
            primary_parent_node.append(NO_LINK)
        else:
            p_bid = mdl.bones[bid].parent if 0 <= bid < len(mdl.bones) else 0
            p_node = nearest_primary_node(p_bid)
            primary_parent_node.append(p_node if p_node != idx else 0)

    # Compute exact DFS draw order of each bone's submeshes (placed at end of each bone's children)
    n_bones = len(primary_mdl)
    v_children: list[list[int]] = [[] for _ in range(2 * n_bones)]
    for nid in range(1, n_bones):
        v_children[primary_parent_node[nid]].append(nid)
    for b in range(n_bones):
        v_children[b].append(n_bones + b)
    v_links: list[list[int]] = [[NO_LINK, NO_LINK, NO_LINK, NO_LINK] for _ in range(2 * n_bones)]
    for nid in range(2 * n_bones):
        v_links[nid][0] = primary_parent_node[nid] if nid < n_bones else (nid - n_bones)
        kids = v_children[nid]
        if kids:
            v_links[nid][2] = kids[0]
            for k_i in range(len(kids) - 1):
                v_links[kids[k_i]][1] = kids[k_i + 1]
    v_walk = model_codec._walk(v_links, [0])
    submesh_rank: dict[int, int] = {n - n_bones: rank for rank, n in enumerate(v_walk) if n >= n_bones}

    # Deduplicated cross-bone boundary vertex exports (bone_node -> quantized local s16 xyz -> global_idx)
    export_dict_by_bone: list[dict[tuple[int, int, int], int]] = [{} for _ in range(n_bones)]
    export_list_by_bone: list[list[tuple[tuple[int, int, int], int]]] = [[] for _ in range(n_bones)]
    next_gidx = 0

    def get_or_create_export(bone_i: int, wp_bag3: np.ndarray) -> int:
        nonlocal next_gidx
        loc = (wp_bag3 - primary_world_pos[bone_i]) * BAG2_WORLD_SCALE
        q = (
            max(-32767, min(32767, int(round(float(-loc[0]))))),
            max(-32767, min(32767, int(round(float(loc[1]))))),
            max(-32767, min(32767, int(round(float(loc[2]))))),
        )
        existing = export_dict_by_bone[bone_i].get(q)
        if existing is not None:
            return existing
        gidx = next_gidx
        next_gidx += 1
        if gidx > 0xFFFF:
            raise ValueError(f"BAG2 global export vertex overflow: {gidx} > 65535")
        export_dict_by_bone[bone_i][q] = gidx
        export_list_by_bone[bone_i].append((q, gidx))
        return gidx

    # Group submeshes by per-triangle latest-drawn bone owner (so earlier bones export to later bones)
    submeshes_by_bone: list[list[bytes]] = [[] for _ in range(n_bones)]
    total_verts = 0
    total_tris = 0
    next_color_base = 0
    for c in mdl.chunks:
        if len(c.vertices) == 0 or len(c.triangles) == 0:
            continue
        # Transform each rigid vertex by its own bone matrix (per SLPM_620.29 0x00232030)
        wp_all = np.zeros_like(c.vertices)
        v_bone_all = c.vertex_bone_ids.copy()
        rigid_n = min(len(c.vertices), c.blend_start)
        if rigid_n > 0:
            rigid_bids = v_bone_all[:rigid_n]
            for bid in np.unique(rigid_bids):
                mask = rigid_bids == bid
                m = get_world(int(bid)) if 0 <= int(bid) < len(mdl.bones) else np.eye(4, dtype=np.float32)
                v_sub = c.vertices[:rigid_n][mask]
                v4 = np.hstack([v_sub, np.ones((len(v_sub), 1), dtype=np.float32)])
                wp_all[:rigid_n][mask] = (v4 @ m.T)[:, :3]
        # Evaluate exact PS2 VU0 5-loop Loop subdivision vertices (SLPM_620.29 FUN_00232030 lines 457-620)
        if c.subdiv_ops:
            for dst, src_ids, weights in c.subdiv_ops:
                if dst >= len(wp_all):
                    break
                acc = np.zeros(3, dtype=np.float32)
                w_sum = 0.0
                for si, w in zip(src_ids, weights):
                    if 0 <= si < dst:
                        acc += wp_all[si] * w
                        w_sum += w
                if w_sum > 0.0:
                    wp_all[dst] = acc / w_sum if abs(w_sum - 1.0) > 1e-3 else acc
                if src_ids and 0 <= src_ids[0] < dst:
                    v_bone_all[dst] = v_bone_all[src_ids[0]]
        else:
            for bi in range(len(c.blend_indices)):
                dst = rigid_n + bi
                if dst >= len(wp_all):
                    break
                idxs = c.blend_indices[bi]
                valid = [int(i) for i in idxs if 0 <= int(i) < dst]
                if valid:
                    wp_all[dst] = wp_all[valid].mean(axis=0)
                    v_bone_all[dst] = v_bone_all[valid[0]]

        # Compute PS2 world-space normals BEFORE mirroring X, then reflect both positions and normals
        # into left-handed BAG2 coordinates (-X = left, +Y = up, +Z = front).
        slot_normals = _compute_chunk_slot_normals(c, wp_all, get_world_rot, len(mdl.bones))
        if slot_normals is not None:
            slot_normals = slot_normals.copy()
            slot_normals[:, 0] *= -1.0

        has_uv = c.tri_tex_ids is not None or bool(np.any(c.tri_uvs != 0.0))
        flat_rgb = None
        if not has_uv:
            if len(c.colors) > 0:
                flat_rgb = tuple(
                    max(0, min(255, int(round(int(c.colors[0, k]) / bag3_codec._BAG2_FRONT_SCALE))))
                    for k in range(3)
                )
            else:
                flat_rgb = (128, 128, 128)

        # Map every vertex to its primary bone node, then assign each triangle to its latest-drawn bone
        v_node = np.array([nearest_primary_node(int(b)) for b in v_bone_all], dtype=np.int32)
        tri_owners = np.empty(len(c.triangles), dtype=np.int32)
        for ti in range(len(c.triangles)):
            b0 = int(v_node[int(c.triangles[ti, 0])])
            b1 = int(v_node[int(c.triangles[ti, 1])])
            b2 = int(v_node[int(c.triangles[ti, 2])])
            owner = b0
            if submesh_rank[b1] > submesh_rank[owner]:
                owner = b1
            if submesh_rank[b2] > submesh_rank[owner]:
                owner = b2
            tri_owners[ti] = owner

        for owner_node in np.unique(tri_owners):
            owner_i = int(owner_node)
            tmask = tri_owners == owner_i
            sub_tris = c.triangles[tmask]
            sub_uvs = c.tri_uvs[tmask]
            sub_cluts = c.tri_cluts[tmask] if c.tri_cluts is not None else None
            sub_tids = c.tri_tex_ids[tmask] if c.tri_tex_ids is not None else None
            sub_cidx = c.tri_cidx[tmask] if c.tri_cidx is not None else None
            # Compact unique vertices for this bone group; vertices on earlier bones become imports
            uniq_v, inv = np.unique(sub_tris.reshape(-1), return_inverse=True)
            compact_wp = wp_all[uniq_v]
            compact_tris = inv.reshape(-1, 3).astype(np.int32)
            vert_gidxs = np.full(len(uniq_v), -1, dtype=np.int32)
            for local_i, orig_v in enumerate(uniq_v):
                vb = int(v_node[int(orig_v)])
                if vb != owner_i:
                    vert_gidxs[local_i] = get_or_create_export(vb, wp_all[int(orig_v)])
            origin = primary_world_pos[owner_i]
            for wp, imports, tris, uvs, batch_cluts, batch_tids, batch_cidx in _split_skinned_submeshes(
                compact_wp, vert_gidxs, compact_tris, sub_uvs, sub_cluts, sub_tids, sub_cidx
            ):
                local_wp = (wp - origin[None, :]) * BAG2_WORLD_SCALE
                if len(local_wp) > 0:
                    local_wp[:, 0] *= -1.0  # right-handed BAG3 -> left-handed BAG2
                mbytes, consumed = _pack_mesh_bag2(
                    local_wp, tris, uvs,
                    clut_row=c.clut_row, num_pages=num_pages, max_clut=max_clut,
                    flat_rgb=flat_rgb,
                    color_base=next_color_base,
                    tri_cluts=batch_cluts,
                    tex_height=tex_height,
                    tri_tex_ids=batch_tids,
                    tri_cidx=batch_cidx,
                    slot_rgbs=c.slot_rgbs,
                    slot_normals=slot_normals,
                    aux_tex_info=aux_tex_info,
                    imports=imports,
                )
                submeshes_by_bone[owner_i].append(mbytes)
                next_color_base += consumed
                total_verts += len(local_wp)
                total_tris += len(tris)

    # Build articulated tree:
    #   0..n_bones-1 = animated bones
    #   next = export-anchor meshes (so every bone exports BEFORE its draw submeshes & child bones)
    #   last = draw submeshes
    mesh_payloads: list[bytes | None] = [None] * n_bones
    node_parents: list[int] = list(primary_parent_node)
    node_trans: list[tuple[int, int, int]] = []
    for idx in range(n_bones):
        p = primary_parent_node[idx]
        rel = primary_world_pos[idx] if p < 0 else (primary_world_pos[idx] - primary_world_pos[p])
        tx = int(round(float(-rel[0]) * BAG2_WORLD_SCALE))  # right-handed BAG3 -> left-handed BAG2
        ty = int(round(float(rel[1]) * BAG2_WORLD_SCALE))
        tz = int(round(float(rel[2]) * BAG2_WORLD_SCALE))
        node_trans.append((tx, ty, tz))

    for b_node, exp_items in enumerate(export_list_by_bone):
        for off in range(0, len(exp_items), MAX_VERTS_PER_MESH):
            chunk_items = exp_items[off : off + MAX_VERTS_PER_MESH]
            ebytes = _pack_export_mesh_bag2([q for q, _ in chunk_items], [g for _, g in chunk_items])
            mesh_payloads.append(ebytes)
            node_parents.append(b_node)
            node_trans.append((0, 0, 0))

    for b_node, mlist in enumerate(submeshes_by_bone):
        for mbytes in mlist:
            mesh_payloads.append(mbytes)
            node_parents.append(b_node)
            node_trans.append((0, 0, 0))

    node_count = len(mesh_payloads)
    # Build children lists to populate model_codec links = [parent, sibling, child, next_root]
    children_of: list[list[int]] = [[] for _ in range(node_count)]
    for nid in range(1, node_count):
        children_of[node_parents[nid]].append(nid)

    links: list[list[int]] = [[NO_LINK, NO_LINK, NO_LINK, NO_LINK] for _ in range(node_count)]
    for nid in range(node_count):
        links[nid][0] = node_parents[nid]
        kids = children_of[nid]
        if kids:
            links[nid][2] = kids[0]  # child
            for k_i in range(len(kids) - 1):
                links[kids[k_i]][1] = kids[k_i + 1]  # sibling

    # Serialize nodes in exact model_codec._walk order (sibling then child)
    walk_order: list[int] = []
    stack = [0]
    while stack:
        n = stack.pop()
        if n < 0:
            continue
        walk_order.append(n)
        stack.extend((links[n][2], links[n][1]))

    out = bytearray(struct.pack("<I", node_count))
    for row in links:
        out.extend(struct.pack("<4i", *row))

    for n in walk_order:
        mb = mesh_payloads[n]
        if mb is None:
            out.extend(struct.pack("<I", 0))
        else:
            out.extend(mb)
        tx, ty, tz = node_trans[n]
        # Transform: rot=(0,0,0), scale=(4096,4096,4096), pad=0, trans=(tx,ty,tz), pad=0
        out.extend(struct.pack("<3h2x8i", 0, 0, 0, 4096, 4096, 4096, 0, tx, ty, tz, 0))

    model_bytes = bytes(out)
    # Self-audit: must parse cleanly with BAG2 model_codec.parse_model and export before import
    parsed = model_codec.parse_model(model_bytes)
    assert len(parsed.nodes) == node_count
    exported_gidxs: set[int] = set()
    for nid in parsed.walk():
        m = parsed.nodes[nid].mesh
        if m is None:
            continue
        for _slot, gidx in m.exports:
            exported_gidxs.add(gidx)
        for gidx, _slot in m.imports:
            if gidx not in exported_gidxs:
                raise AssertionError(f"node {nid} imports gidx {gidx} before export in walk order")
    # Exact DFS slot_map matching pose.pose_model's matrix_index = {n: i for i, n in enumerate(model.walk())}
    dfs_slot_map = [nid if nid < n_bones else 255 for nid in parsed.walk()]
    return model_bytes, {
        "node_count": node_count,
        "verts": total_verts,
        "tris": total_tris,
        "bone_count": n_bones,
        "color_slots": next_color_base,
        "exported_verts": next_gidx,
        "slot_map": dfs_slot_map,
        "rest_world_rots": rest_world_rots,
        "primary_parent_node": primary_parent_node,
    }


def convert_dancer(bag3_work: Path, viewer_work: Path, team: str, dancer_idx: int, ref_bank: bytes) -> dict[str, Any]:
    src_dir = bag3_work / "extracted" / "teams" / team / f"dancer_{dancer_idx}"
    mdl_raw = (src_dir / "model.mdl").read_bytes()
    pom_raw = (src_dir / "tex.pom").read_bytes()

    mdl = bag3_codec.parse_mdl(mdl_raw)
    pom = bag3_codec.parse_pom(pom_raw)
    tim_pages = pom_to_tim_pages(pom)

    aux_path = src_dir / "tex_aux.pom"
    aux_tex_info: tuple[int, int, int] | None = None
    aux_raw: bytes | None = None
    if aux_path.is_file():
        aux_raw = aux_path.read_bytes()
        aux_pom = bag3_codec.parse_pom(aux_raw)
        aux_page0 = len(tim_pages)
        tim_pages.extend(pom_to_tim_pages(aux_pom))
        aux_tex_info = (aux_page0, aux_pom.height, len(aux_pom.cluts))

    anm_dir = src_dir / "anims"
    anm_files = sorted(anm_dir.glob("*.anm")) if anm_dir.is_dir() else []
    anm_bone_pairs: list[tuple[int, int]] | None = None
    if anm_files:
        anm0 = bag3_codec.parse_anm(anm_files[0].read_bytes())
        anm_bone_pairs = bag3_anim_encode.match_anm_to_mdl(mdl, anm0)

    model_b2, build_info = convert_bag3_model_to_bag2(
        mdl,
        num_pages=len(tim_pages),
        max_clut=len(pom.cluts),
        tex_height=pom.height,
        anm_bone_pairs=anm_bone_pairs,
        aux_tex_info=aux_tex_info,
    )
    for t_bytes in tim_pages:
        model_codec.parse_tim(t_bytes)

    dest = viewer_work / "bag3_characters" / team / f"dancer_{dancer_idx}"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "model.bin").write_bytes(model_b2)
    if anm_files:
        import animlib as _animlib
        ref_blob = _animlib.anim_list(ref_bank)[71]
        motions_bytes, anm_slot_map = bag3_anim_encode.build_bag3_motion_bank(
            anm_dir,
            ref_blob,
            anm_bone_pairs=anm_bone_pairs,
            rest_world_rots=build_info["rest_world_rots"],
            mdl_parent_of_node=build_info["primary_parent_node"],
            world_scale=BAG2_WORLD_SCALE,
        )
    else:
        motions_bytes, anm_slot_map = ref_bank, {}
    (dest / "motions_bag2.bin").write_bytes(motions_bytes)
    tex_files: list[str] = []
    for i, tb in enumerate(tim_pages):
        fname = f"tex_{i}.tim"
        (dest / fname).write_bytes(tb)
        tex_files.append(fname)
    for old_tim in dest.glob("tex_*.tim"):
        if old_tim.name not in tex_files:
            old_tim.unlink()

    slot_map = build_info["slot_map"]
    stats = {
        "node_count": build_info["node_count"],
        "verts": build_info["verts"],
        "tris": build_info["tris"],
        "bone_count": build_info["bone_count"],
        "color_slots": build_info["color_slots"],
        "exported_verts": build_info["exported_verts"],
    }
    dancer_names = BAG3_DANCER_NAMES.get(team)
    dancer_name = dancer_names[dancer_idx] if dancer_names and 0 <= dancer_idx < len(dancer_names) else f"{team.upper()} #{dancer_idx + 1}"
    inputs_meta = {"mdl_sha256": _sha256(mdl_raw), "pom_sha256": _sha256(pom_raw)}
    if aux_raw is not None:
        inputs_meta["aux_pom_sha256"] = _sha256(aux_raw)
    meta = {
        "schema_version": 1,
        "viewer_only": True,
        "team": team,
        "dancer_index": dancer_idx,
        "display_name": dancer_name,
        "slot_map": slot_map,
        "texture_files": tex_files,
        "audit": stats,
        "inputs": inputs_meta,
        "outputs": {"model_sha256": _sha256(model_b2)},
    }
    (dest / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true", help="Convert all 8 teams (32 dancers).")
    parser.add_argument("--team", action="append", default=[], help="Convert specific team(s).")
    args = parser.parse_args(argv)

    config = load_config(repo_root=ROOT)
    bag3_work, viewer_work, assets = require_paths(
        config, ("paths.bag3_work", "paths.move_viewer_work", "inputs.bag2jp_assets")
    )
    assert_write_target(config, (viewer_work / "bag3_characters").resolve(), role="work")
    ref_bank = (assets / "archive/characters/heat/model_a_p1/001.bin").read_bytes()

    teams = [t for t, _ in BAG3_TEAMS] if (args.all or not args.team) else args.team
    count = 0
    for team in teams:
        for d_idx in range(4):
            meta = convert_dancer(bag3_work, viewer_work, team, d_idx, ref_bank)
            count += 1
            a = meta["audit"]
            print(f"  OK {team:6s}/dancer_{d_idx}: nodes={a['node_count']:3d} verts={a['verts']:5d} tris={a['tris']:4d} tims={len(meta['texture_files'])}")
    print(f"Converted {count} BAG3->BAG2 viewer packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
