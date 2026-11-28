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
BAG3_DANCER_NAMES: dict[str, tuple[str, str, str, str]] = {
    "afri":  ("Sahara", "Cindy", "Kei", "Me"),
    "break": ("Suzuki", "Honda", "3D", "G-Pan"),
    "capo":  ("Dragon", "Micro", "Texas", "Utan"),
    "disco": ("Apollo", "Miranda", "Orion", "Planet"),
    "hipm":  ("Bat", "Duck", "Jason", "Meat"),
    "hipw":  ("Betty", "Banbi", "Candy", "Olive"),
    "house": ("Cherry", "Jasmine", "Marguerite", "Saffron"),
    "jazz":  ("Tomoe", "Shogun", "Imawa", "Hamamatsu"),
}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _rgba_to_ps1_bgr555(rgba: np.ndarray) -> int:
    if int(rgba[3]) < 16:
        return 0x0000  # PS1 TIM transparent texel
    r = int(rgba[0]) >> 3
    g = int(rgba[1]) >> 3
    b = int(rgba[2]) >> 3
    bgr = (b << 10) | (g << 5) | r
    return bgr if bgr != 0 else 0x8000  # opaque black uses STP=1 so it is not transparent


def pom_to_tim_pages(tex: bag3_codec.Bag3Texture) -> list[bytes]:
    """Split a BAG3 256x768 4-bit POM texture into 3 standard 256x256 4-bit PS1 TIM files."""
    pages_y = max(1, tex.height // 256)
    clut_rows = max(1, len(tex.cluts))
    clut_data = bytearray()
    for c in range(clut_rows):
        row = tex.cluts[c]
        for i in range(16):
            clut_data.extend(struct.pack("<H", _rgba_to_ps1_bgr555(row[i])))

    tims: list[bytes] = []
    for p in range(pages_y):
        sub = tex.indices[p * 256 : (p + 1) * 256, :]
        h, w = sub.shape
        # Pack 4-bit pixels (2 pixels per byte: low nibble = even x, high nibble = odd x)
        lo = sub[:, 0::2] & 0x0F
        hi = (sub[:, 1::2] & 0x0F) << 4
        pix_bytes = (lo | hi).astype(np.uint8).tobytes()

        out = bytearray()
        # TIM header: magic 0x10, flags 0x08 (4bpp + CLUT)
        out.extend(struct.pack("<II", 0x10, 0x08))
        # CLUT block: bnum, dx, dy, w=16, h=clut_rows
        out.extend(struct.pack("<IHHHH", 12 + len(clut_data), 0, 480, 16, clut_rows))
        out.extend(clut_data)
        # Pixel block: bnum, dx, dy, w=w//4 (in 16-bit halfwords), h=h
        out.extend(struct.pack("<IHHHH", 12 + len(pix_bytes), p * 64, 0, w // 4, h))
        out.extend(pix_bytes)
        tims.append(bytes(out))
    return tims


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
) -> bytes:
    """Pack a rigid mesh (<= 255 verts) into BAG2 type-1 mesh format (FT3 textured or F3 flat)."""
    n_verts = len(verts_xyz)
    n_tris = len(tris)
    use_flat = flat_rgb is not None
    hdr = [0] * MESH_HEADER_WORDS
    hdr[0] = 1                    # type 1 = mesh
    hdr[0x25] = n_verts           # vertex count
    hdr[0x26] = color_base        # unique global color_base in pose.py color table
    hdr[0x27] = 1                 # 1 NormalGroup (color + 1 unit normal)
    if use_flat:
        hdr[0x2B] = n_tris * 2    # F3 double-sided (PS2 GS has no backface culling)
    else:
        hdr[0x2C] = n_tris * 2    # FT3 double-sided (PS2 GS has no backface culling)

    out = bytearray(struct.pack(f"<{MESH_HEADER_WORDS}I", *hdr))
    # Vertices: n_verts * (s16 x, s16 y, s16 z, s16 pad)
    for v in verts_xyz:
        x = max(-32767, min(32767, int(round(float(v[0])))))
        y = max(-32767, min(32767, int(round(float(v[1])))))
        z = max(-32767, min(32767, int(round(float(v[2])))))
        out.extend(struct.pack("<4h", x, y, z, 0))
    # 1 NormalGroup: color=(r,g,b), count=1, normal=(0, 0, 4096, 0)
    r, g, b = flat_rgb if flat_rgb is not None else (128, 128, 128)
    col_word = (r & 0xFF) | ((g & 0xFF) << 8) | ((b & 0xFF) << 16)
    out.extend(struct.pack("<II4h", col_word, 1, 0, 0, 4096, 0))

    col_idx = color_base & 0xFFFF
    if use_flat:
        # F3 records (kind 0x2B, 2 words = 8 bytes each): emit both windings for PS2 GS parity
        for idx in range(n_tris):
            a, b_, c = int(tris[idx, 0]), int(tris[idx, 1]), int(tris[idx, 2])
            out.extend(struct.pack("<4BHH", 0, a, b_, c, col_idx, 0))
            out.extend(struct.pack("<4BHH", 0, a, c, b_, col_idx, 0))
        return bytes(out)

    # FT3 records (kind 0x2C, 4 words = 16 bytes each): emit both windings for PS2 GS parity.
    # PS2 GS TEX0_1 TH must be a power of 2 (768 -> 1024, 512 -> 512, 256 -> 256),
    # so normalized v in [0, tex_height / tex_h_pow2] maps to pixel row v * tex_h_pow2.
    tex_h_pow2 = float(1 << (max(1, tex_height) - 1).bit_length())
    default_clut = clut_row % max(1, max_clut)
    for idx in range(n_tris):
        a, b_, c = int(tris[idx, 0]), int(tris[idx, 1]), int(tris[idx, 2])
        u_vals = [float(tri_uvs[idx, k, 0]) for k in range(3)]
        v_px = [float(tri_uvs[idx, k, 1]) * tex_h_pow2 for k in range(3)]
        v_px_mean = sum(v_px) / 3.0
        page = min(num_pages - 1, max(0, int(v_px_mean // 256.0)))
        page_y0 = page * 256.0
        c_row = (int(tri_cluts[idx]) % max(1, max_clut)) if tri_cluts is not None and idx < len(tri_cluts) else default_clut
        tex_word = (c_row << 8) | (page & 0xFF)
        u0 = max(0, min(255, int(round(u_vals[0] * 255.0))))
        v0 = max(0, min(255, int(round(v_px[0] - page_y0))))
        u1 = max(0, min(255, int(round(u_vals[1] * 255.0))))
        v1 = max(0, min(255, int(round(v_px[1] - page_y0))))
        u2 = max(0, min(255, int(round(u_vals[2] * 255.0))))
        v2 = max(0, min(255, int(round(v_px[2] - page_y0))))
        # word0: d=0, a, b, c (model_codec._indices); word1: col=color_base, 0; word2..3: uv0, uv1, uv2, tex_word
        out.extend(struct.pack("<4BHH6BH", 0, a, b_, c, col_idx, 0, u0, v0, u1, v1, u2, v2, tex_word))
        out.extend(struct.pack("<4BHH6BH", 0, a, c, b_, col_idx, 0, u0, v0, u2, v2, u1, v1, tex_word))
    return bytes(out)


def _split_chunk_submeshes(chunk: bag3_codec.Bag3Chunk) -> list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray | None]]:
    """Split a chunk into submeshes with <= MAX_VERTS_PER_MESH vertices each."""
    if len(chunk.triangles) == 0 or len(chunk.vertices) == 0:
        return []
    if len(chunk.vertices) <= MAX_VERTS_PER_MESH:
        return [(chunk.vertices, chunk.triangles, chunk.tri_uvs, chunk.tri_cluts)]
    # Partition triangles into batches whose unique vertex count <= MAX_VERTS_PER_MESH
    batches: list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray | None]] = []
    cur_tris: list[int] = []
    cur_verts: dict[int, int] = {}
    for t_idx in range(len(chunk.triangles)):
        tri = chunk.triangles[t_idx]
        new_v = [int(v) for v in tri if int(v) not in cur_verts]
        if len(cur_verts) + len(new_v) > MAX_VERTS_PER_MESH and cur_tris:
            v_list = [None] * len(cur_verts)
            for orig, loc in cur_verts.items():
                v_list[loc] = chunk.vertices[orig]
            remapped = np.array([[cur_verts[int(v)] for v in chunk.triangles[ti]] for ti in cur_tris], dtype=np.int32)
            sub_cluts = chunk.tri_cluts[cur_tris] if chunk.tri_cluts is not None else None
            batches.append((np.array(v_list, dtype=np.float32), remapped, chunk.tri_uvs[cur_tris], sub_cluts))
            cur_tris, cur_verts = [], {}
        for v in tri:
            iv = int(v)
            if iv not in cur_verts:
                cur_verts[iv] = len(cur_verts)
        cur_tris.append(t_idx)
    if cur_tris:
        v_list = [None] * len(cur_verts)
        for orig, loc in cur_verts.items():
            v_list[loc] = chunk.vertices[orig]
        remapped = np.array([[cur_verts[int(v)] for v in chunk.triangles[ti]] for ti in cur_tris], dtype=np.int32)
        sub_cluts = chunk.tri_cluts[cur_tris] if chunk.tri_cluts is not None else None
        batches.append((np.array(v_list, dtype=np.float32), remapped, chunk.tri_uvs[cur_tris], sub_cluts))
    return batches


def convert_bag3_model_to_bag2(
    mdl: bag3_codec.Bag3Model,
    num_pages: int = 3,
    max_clut: int = 1,
    tex_height: int = 768,
    anm_bone_pairs: list[tuple[int, int]] | None = None,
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

    def get_world(idx: int) -> np.ndarray:
        if idx in world:
            return world[idx]
        b = mdl.bones[idx]
        m = local_mat(b)
        if 0 <= b.parent < len(mdl.bones) and b.parent != idx:
            m = get_world(b.parent) @ m
        world[idx] = m
        return m

    def get_world_rot(idx: int) -> np.ndarray:
        if idx in world_rot:
            return world_rot[idx]
        b = mdl.bones[idx]
        f = b.matrix.flatten()
        r = bag3_anim_encode.euler_zyx_matrix(float(f[4]), float(f[5]), float(f[6]))
        if 0 <= b.parent < len(mdl.bones) and b.parent != idx:
            r = get_world_rot(b.parent) @ r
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

    # Group submeshes by per-triangle actual bone owner (0..n_bones-1)
    n_bones = len(primary_mdl)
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

        has_uv = bool(np.any(c.tri_uvs != 0.0))
        flat_rgb = None
        if not has_uv:
            if len(c.colors) > 0:
                flat_rgb = (int(c.colors[0, 0]), int(c.colors[0, 1]), int(c.colors[0, 2]))
            else:
                flat_rgb = (180, 180, 180)

        # Assign each triangle to its primary bone (majority bone of its 3 vertices)
        tri_owners = np.empty(len(c.triangles), dtype=np.int32)
        for ti in range(len(c.triangles)):
            v0, v1, v2 = int(c.triangles[ti, 0]), int(c.triangles[ti, 1]), int(c.triangles[ti, 2])
            b0 = nearest_primary_node(int(v_bone_all[v0]))
            b1 = nearest_primary_node(int(v_bone_all[v1]))
            b2 = nearest_primary_node(int(v_bone_all[v2]))
            if b1 == b2:
                tri_owners[ti] = b1
            else:
                tri_owners[ti] = b0

        for owner_node in np.unique(tri_owners):
            owner_i = int(owner_node)
            tmask = tri_owners == owner_i
            sub_tris = c.triangles[tmask]
            sub_uvs = c.tri_uvs[tmask]
            sub_cluts = c.tri_cluts[tmask] if c.tri_cluts is not None else None
            # Compact unique vertices for this bone group
            uniq_v, inv = np.unique(sub_tris.reshape(-1), return_inverse=True)
            compact_wp = wp_all[uniq_v]
            compact_tris = inv.reshape(-1, 3).astype(np.int32)
            c_sub = bag3_codec.Bag3Chunk(
                c.index, c.bone_index, c.bone_indices, v_bone_all[uniq_v],
                compact_wp, len(compact_wp), np.zeros((0, 4), dtype=np.int32),
                c.normals, c.colors, compact_tris, sub_uvs, c.clut_row, sub_cluts,
            )
            origin = primary_world_pos[owner_i]
            for wp, tris, uvs, batch_cluts in _split_chunk_submeshes(c_sub):
                local_wp = (wp - origin[None, :]) * BAG2_WORLD_SCALE
                submeshes_by_bone[owner_i].append(
                    _pack_mesh_bag2(
                        local_wp, tris, uvs,
                        clut_row=c.clut_row, num_pages=num_pages, max_clut=max_clut,
                        flat_rgb=flat_rgb,
                        color_base=next_color_base,
                        tri_cluts=batch_cluts,
                        tex_height=tex_height,
                    )
                )
                next_color_base += 1
                total_verts += len(local_wp)
                total_tris += len(tris)

    # Build articulated tree: nodes 0..n_bones-1 are animated bones; nodes n_bones..N-1 are child submeshes
    mesh_payloads: list[bytes | None] = [None] * n_bones
    node_parents: list[int] = list(primary_parent_node)
    node_trans: list[tuple[int, int, int]] = []
    for idx in range(n_bones):
        p = primary_parent_node[idx]
        rel = primary_world_pos[idx] if p < 0 else (primary_world_pos[idx] - primary_world_pos[p])
        t = tuple(int(round(float(x) * BAG2_WORLD_SCALE)) for x in rel)
        node_trans.append(t)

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

    # Serialize nodes in exact model_codec._walk order (child then sibling)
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
    # Self-audit: must parse cleanly with BAG2 model_codec.parse_model
    parsed = model_codec.parse_model(model_bytes)
    assert len(parsed.nodes) == node_count
    # Exact DFS slot_map matching pose.pose_model's matrix_index = {n: i for i, n in enumerate(model.walk())}
    dfs_slot_map = [nid if nid < n_bones else 255 for nid in parsed.walk()]
    return model_bytes, {
        "node_count": node_count,
        "verts": total_verts,
        "tris": total_tris,
        "bone_count": n_bones,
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

    slot_map = build_info["slot_map"]
    stats = {
        "node_count": build_info["node_count"],
        "verts": build_info["verts"],
        "tris": build_info["tris"],
        "bone_count": build_info["bone_count"],
    }
    dancer_names = BAG3_DANCER_NAMES.get(team)
    dancer_name = dancer_names[dancer_idx] if dancer_names and 0 <= dancer_idx < len(dancer_names) else f"{team.upper()} #{dancer_idx + 1}"
    meta = {
        "schema_version": 1,
        "viewer_only": True,
        "team": team,
        "dancer_index": dancer_idx,
        "display_name": dancer_name,
        "slot_map": slot_map,
        "texture_files": tex_files,
        "audit": stats,
        "inputs": {"mdl_sha256": _sha256(mdl_raw), "pom_sha256": _sha256(pom_raw)},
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
