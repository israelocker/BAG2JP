"""Export compact pre-decoded 3D character models + 4 looping animations (.b2m) for real-time 60 FPS C rasterizer.

Format (.b2m, little-endian):
  Header:
    magic:      4s = b"B2M1"
    n_nodes:    uint16
    n_tris:     uint32
    n_tex:      uint16
    n_anims:    uint16
    head_node:  int16
    neck_frac:  float32
    bounds_cx, bounds_cy, bounds_cz, bounds_span: 4 x float32
  Textures (n_tex):
    w: uint16, h: uint16, pixels: w*h*4 RGBA8888
  Nodes (n_nodes):
    parent: int16, slot: int16, is_head: uint8, pad: 3B
    rest_t: 3 x float32
    rest_R: 9 x float32 (row-major 3x3)
    n_verts: uint16, pad: uint16
    verts: n_verts x (3 x float32)
  Triangles (n_tris):
    node: uint16, tex: int16 (-1 = untextured), v0,v1,v2: 3 x uint16
    u0,v0,u1,v1,u2,v2: 6 x float32 (pixel coords in texture)
    rgb: 3 x uint8, pad: uint8
  Animations (n_anims):
    n_frames: uint16, n_bones: uint16
    root_t: n_frames x (3 x float32)
    bone_R: n_frames x n_bones x (9 x float32)  (precomputed 3x3 rotation per bone per frame)

Usage:
  py -3.13 tools/online/export_3d_avatars.py --out "D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb\online_avatars\models"
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.move_viewer.bag3_to_bag2 import BAG3_DANCER_NAMES  # noqa: E402
from tools.move_viewer.model_codec import clut_to_rgba, load_character, parse_model, parse_tim  # noqa: E402
from tools.move_viewer.pose import decode_motion, pose_model, sample_motion, world_meshes  # noqa: E402
from tools.move_viewer.render_offline import character_slot_map  # noqa: E402
from tools.online.build_bighead_avatars import POSE_MOTIONS, apply_big_head, find_head_nodes  # noqa: E402

ALL_ROSTER: list[tuple[str, str]] = [
    # BAG2 (18)
    ("HEAT", "heat"), ("HIRO", "hiro"), ("KITTY-N", "kitty_n"), ("KELLY", "kelly"),
    ("STRIKE", "strike"), ("TSUTOMU", "tsutomu"), ("SHORTY", "shorty"), ("BI-O", "bi_o"),
    ("COMET", "comet"), ("CAPOEIRA", "capoeira"), ("ROBO-Z GOLD", "robo_z_gold"), ("PANDER", "pander"),
    ("CHICHI SALLY", "chichi_sally"), ("COLUMBO", "columbo"), ("HUSTLE KONG", "hustle_kong"),
    ("MCLOAD", "mcload"), ("MICHAEL DOI", "michael_doi"), ("SUSHI BOY", "sushi_boy"),
    # BAG1 (14)
    ("BAG1 HEAT", "bag1:heat"), ("BAG1 STRIKE", "bag1:strike"), ("BAG1 GAS-O", "bag1:gas_o"),
    ("BAG1 FRIDA", "bag1:frida"), ("BAG1 HIRO", "bag1:hiro"), ("BAG1 KITTY-N", "bag1:kitty_n"),
    ("BAG1 KELLY", "bag1:kelly"), ("BAG1 SHORTY", "bag1:shorty"), ("BAG1 PINKY", "bag1:pinky"),
    ("BAG1 HAMM", "bag1:hamm"), ("BAG1 CAPOEIRA", "bag1:capoeira"), ("BAG1 ROBO-Z", "bag1:robo_z"),
    ("BAG1 COLUMBO", "bag1:columbo"), ("BAG1 BURGER DOG", "bag1:burger_dog"),
    # BAG3 (32 official dancers with real names)
    *[
        (f"{dname.upper()} (BAG3)", f"bag3:{team}/dancer_{idx}")
        for team in ("afri", "break", "capo", "disco", "hipm", "hipw", "house", "jazz")
        for idx, dname in enumerate(BAG3_DANCER_NAMES[team])
    ],
]


def export_character(cid: int, cname: str, folder: str, out_dir: Path) -> Path:
    if folder.startswith("bag1:") or folder.startswith("bag3:"):
        kind, slug = folder.split(":", 1)
        if kind == "bag1":
            base = ROOT / "_work" / "move-viewer" / "bag1_characters" / slug / "a"
        else:
            team, dancer = slug.split("/", 1) if "/" in slug else (slug, "dancer_0")
            base = ROOT / "_work" / "move-viewer" / "bag3_characters" / team / dancer
        meta = json.loads((base / "meta.json").read_text(encoding="utf-8"))
        model = parse_model((base / "model.bin").read_bytes())
        bank = (base / "motions_bag2.bin").read_bytes()
        tims = [parse_tim(p.read_bytes()) for p in sorted(base.glob("tex_*.tim"))]
        slot_map = list(meta["slot_map"])
    else:
        base = ROOT / "assets" / "archive" / "characters" / folder
        model, bank, tims = load_character(base / "model_a_p1", base / "pack_a_p1")
        slot_map = character_slot_map(base / "pack_a_p1", costume=0)

    # Compute rest world_meshes once: ONLY nodes in rest_world.positions are visible (skips hidden props!)
    rest_world = world_meshes(model, pose_model(model))

    bag3_hipm_torso_head = False
    if folder.startswith("bag3:"):
        # Pick the centered bone in (8, 9, 10) whose direct child meshes reach the highest Y (never an arm bone).
        best_bone, best_ymax = 10, -1e9
        for cand in (10, 9, 8):
            ch = [i for i, n in enumerate(model.nodes) if n.parent == cand and i in rest_world.positions and len(rest_world.positions[i]) > 0]
            if not ch:
                continue
            mean_x = float(np.mean([rest_world.positions[i][:, 0].mean() for i in ch]))
            ymax = max(float(rest_world.positions[i][:, 1].max()) for i in ch)
            if abs(mean_x) < 2.5 and ymax > best_ymax:
                best_ymax = ymax
                best_bone = cand
        if best_bone in (9, 10):
            head_nodes = {best_bone}
            changed = True
            while changed:
                changed = False
                for i, node in enumerate(model.nodes):
                    if i not in head_nodes and node.parent in head_nodes:
                        head_nodes.add(i)
                        changed = True
        else:
            bag3_hipm_torso_head = True
            b8_y = float(pose_model(model)[8].translation[1])
            y_cut = b8_y + 1.0
            head_nodes = {8} | {
                i for i, node in enumerate(model.nodes)
                if node.parent == 8 and i in rest_world.positions and float(rest_world.positions[i][:, 1].min()) >= y_cut
            }
    else:
        head_nodes = find_head_nodes(model, slot_map)
    head_root = min(head_nodes) if head_nodes else -1
    if bag3_hipm_torso_head:
        neck_frac = 8.5  # Y offset from torso bone 8 up to collar so head sits glued to body
    else:
        neck_frac = {
            "kitty_n": 0.14,
            "bag1:heat": 0.14,
            "bag1:kitty_n": 0.28,
            "comet": 0.26,
            "bi_o": -0.22,  # negative = shift pivot up to neck without pinching jaw/face
        }.get(folder, 0.0)

    # Decode unique (texture_slot, clut_row) RGBA textures
    tex_map: dict[tuple[int, int], int] = {}
    tex_list: list[tuple[int, int, bytes]] = []

    def get_tex(slot: int, clut_row: int) -> int:
        if slot is None or slot < 0 or slot >= len(tims):
            return -1
        key = (int(slot), int(clut_row))
        if key not in tex_map:
            tim = tims[slot]
            pal = clut_to_rgba(tim.clut[min(int(clut_row), len(tim.clut) - 1)])
            rgba = pal[tim.pixels]  # H x W x 4 uint8
            h, w = rgba.shape[0], rgba.shape[1]
            tex_map[key] = len(tex_list)
            tex_list.append((w, h, rgba.tobytes()))
        return tex_map[key]

    # Build global export table (gidx -> (src_node, src_vert)) in draw order, matching pose.py world_meshes()
    exported: dict[int, tuple[int, int]] = {}
    node_vmap: dict[int, dict[int, tuple[int, int]]] = {}
    for ni in model.walk():
        node = model.nodes[ni]
        if node.mesh is None or ni not in rest_world.positions:
            continue
        nv = len(node.mesh.vertices)
        vmap: dict[int, tuple[int, int]] = {i: (ni, i) for i in range(nv)}
        for slot, gidx in node.mesh.exports:
            if slot < nv:
                exported[gidx] = (ni, slot)
        for gidx, slot in node.mesh.imports:
            if gidx in exported:
                vmap[slot] = exported[gidx]
        node_vmap[ni] = vmap

    # Collect triangles ONLY for visible nodes, resolving imported joint vertices to their source bone!
    tris_data = bytearray()
    n_tris = 0
    for ni in model.walk():
        node = model.nodes[ni]
        if node.mesh is None or ni not in node_vmap:
            continue
        vmap = node_vmap[ni]
        for p in node.mesh.primitives:
            corners = [(0, 1, 2), (1, 3, 2)] if p.quad else [(0, 1, 2)]
            ti = get_tex(p.texture_slot, p.clut_row) if p.uvs else -1
            for tri in corners:
                i0, i1, i2 = p.vertices[tri[0]], p.vertices[tri[1]], p.vertices[tri[2]]
                if i0 not in vmap or i1 not in vmap or i2 not in vmap:
                    continue
                (n0, v0), (n1, v1), (n2, v2) = vmap[i0], vmap[i1], vmap[i2]
                if p.uvs:
                    u0, vv0 = float(p.uvs[tri[0]][0]), float(p.uvs[tri[0]][1])
                    u1, vv1 = float(p.uvs[tri[1]][0]), float(p.uvs[tri[1]][1])
                    u2, vv2 = float(p.uvs[tri[2]][0]), float(p.uvs[tri[2]][1])
                else:
                    u0 = vv0 = u1 = vv1 = u2 = vv2 = 0.0
                if p.vertex_rgb:
                    c = np.mean([p.vertex_rgb[tri[0]], p.vertex_rgb[tri[1]], p.vertex_rgb[tri[2]]], axis=0)
                elif p.rgb is not None:
                    c = p.rgb
                elif p.colors is not None:
                    cols = [rest_world.colors[p.colors[i]] if p.colors[i] < len(rest_world.colors) else (128, 128, 128) for i in tri]
                    c = np.mean(cols, axis=0)
                else:
                    c = (128, 128, 128)
                r, g, b = int(np.clip(c[0], 0, 255)), int(np.clip(c[1], 0, 255)), int(np.clip(c[2], 0, 255))
                if ti >= 0 and r == 0 and g == 0 and b == 0:
                    r = g = b = 128
                if p.base_colors is not None:
                    bcols = [rest_world.colors[p.base_colors[i]] if p.base_colors[i] < len(rest_world.colors) else (128, 128, 128) for i in tri]
                    bc = np.mean(bcols, axis=0)
                    br, bg, bb, hb = int(np.clip(bc[0], 0, 255)), int(np.clip(bc[1], 0, 255)), int(np.clip(bc[2], 0, 255)), 1
                else:
                    br = bg = bb = hb = 0
                tris_data.extend(struct.pack("<hHHHHHH6f8B", ti, n0, v0, n1, v1, n2, v2, u0, vv0, u1, vv1, u2, vv2, r, g, b, 255, br, bg, bb, hb))
                n_tris += 1

    # Close the open bottom/back-neck cavity on BAG3 merged torso+hood dancers (Bat, Meat, Duck)
    extra_hood_verts: dict[int, list[tuple[float, float, float]]] = {}
    if bag3_hipm_torso_head:
        h_ni = min(i for i in head_nodes if i != 8 and model.nodes[i].mesh is not None and i in rest_world.positions)
        h_all = np.concatenate([rest_world.positions[i] for i in head_nodes if i in rest_world.positions and len(rest_world.positions[i]) > 0], axis=0)
        # Convert world-space hood-base cap into h_ni's local space
        h_pose = pose_model(model)[h_ni]
        R_inv = np.linalg.inv(h_pose.draw)
        t_h = h_pose.translation
        # Back-only curved hood wall (strictly behind cz_h, sin(ang) <= 0, so it NEVER touches the face in front!)
        cx_h, cy_h, cz_h = float(h_all[:, 0].mean()), float(h_all[:, 1].min()), float(h_all[:, 2].mean())
        hh = float(h_all[:, 1].max() - cy_h)
        rx_h = max(2.2, float(h_all[:, 0].max() - h_all[:, 0].min()) * 0.36)
        rz_h = max(2.2, float(h_all[:, 2].max() - h_all[:, 2].min()) * 0.32)
        y_bot, y_top = cy_h + 0.5, cy_h + hh * 0.65
        base_v = len(model.nodes[h_ni].mesh.vertices)
        # 7 points along the back semicircle (ang = pi .. 2*pi => cos = -1..+1, sin = 0..-1..0)
        cap_world = [(cx_h, y_bot, cz_h - 0.5)]
        for k in range(7):
            ang = np.pi + np.pi * k / 6.0
            cap_world.append((cx_h + rx_h * np.cos(ang), y_bot, cz_h - 0.5 + rz_h * np.sin(ang)))
        for k in range(7):
            ang = np.pi + np.pi * k / 6.0
            cap_world.append((cx_h + rx_h * 0.92 * np.cos(ang), y_top, cz_h - 0.5 + rz_h * 0.92 * np.sin(ang)))
        extra_hood_verts[h_ni] = [tuple((np.array(pt) - t_h) @ R_inv.T) for pt in cap_world]
        cr, cg, cb = (18, 18, 22) if "dancer_0" in folder else ((180, 12, 12) if "dancer_1" in folder else (14, 56, 155))
        for k in range(6):
            b0, b1 = base_v + 1 + k, base_v + 2 + k
            t0, t1 = base_v + 8 + k, base_v + 9 + k
            for va, vb, vc in ((base_v, b0, b1), (b0, t0, b1), (b1, t0, t1)):
                tris_data.extend(struct.pack("<hHHHHHH6f8B", -1, h_ni, va, h_ni, vb, h_ni, vc, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, cr, cg, cb, 255, 0, 0, 0, 0))
                n_tris += 1

    # Pre-pose rest & 4 animations to compute stable bounding box and export per-frame node transforms
    # To keep the C engine ultra-simple and 100% exact to pose_model(), export per-frame world (t, R) per node!
    # Wait: 4 anims * 30 frames * ~32 nodes * 12 floats = ~180 KB! Instant O(1) playback at 60 FPS with interpolation!
    anims_packed = bytearray()
    all_pts = []
    n_nodes = len(model.nodes)
    for pid, pname, mid in POSE_MOTIONS:
        try:
            mot = decode_motion(bank, mid)
        except Exception:
            mot = decode_motion(bank, 0)
        total = max(1, int(mot["frames"]))
        # Sample up to 60 frames (every native frame if <=60, else evenly spaced 60)
        n_f = min(total, 60)
        f_ids = [int(i * total / n_f) % total for i in range(n_f)]
        anims_packed.extend(struct.pack("<HH", n_f, n_nodes))
        for fi in f_ids:
            smp = sample_motion(mot, fi)
            posed = pose_model(model, smp, slot_map)
            w = world_meshes(model, posed)
            if folder.startswith("bag3:") and head_root in posed:
                piv = posed[head_root].translation.copy()
                piv[1] += float(neck_frac)
                for hi_node in head_nodes:
                    if hi_node in w.positions and len(w.positions[hi_node]) > 0:
                        w.positions[hi_node] = piv + (w.positions[hi_node] - piv) * 4.0
            else:
                w = apply_big_head(w, posed, head_nodes, scale=4.0, neck_frac=neck_frac)
            if pid == 0 and fi in (f_ids[0], f_ids[len(f_ids) // 2]):
                for pts in w.positions.values():
                    if len(pts) > 0:
                        all_pts.append(pts)
            for ni in range(n_nodes):
                np_n = posed.get(ni)
                if np_n is None:
                    anims_packed.extend(struct.pack("<12f", 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0))
                else:
                    t = np_n.translation
                    R = np_n.draw
                    anims_packed.extend(struct.pack("<3f9f",
                        float(t[0]), float(t[1]), float(t[2]),
                        float(R[0, 0]), float(R[0, 1]), float(R[0, 2]),
                        float(R[1, 0]), float(R[1, 1]), float(R[1, 2]),
                        float(R[2, 0]), float(R[2, 1]), float(R[2, 2])))

    cat = np.concatenate(all_pts, axis=0)
    lo, hi = cat.min(axis=0), cat.max(axis=0)
    if lo[1] < -2.0:
        lo[1] = 0.0  # ignore hanging ponytails/hair below floor (e.g. Dragon)
    center = (lo + hi) * 0.5
    span = float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.10
    if folder == "bag1:shorty":
        center[1] += span * 0.06
        span *= 1.12

    out = bytearray()
    out.extend(struct.pack("<4sHIHHhf4f", b"B2M1", n_nodes, n_tris, len(tex_list), len(POSE_MOTIONS),
                           head_root, float(neck_frac),
                           float(center[0]), float(center[1]), float(center[2]), max(span, 1.0)))
    for w, h, px in tex_list:
        out.extend(struct.pack("<HH", w, h))
        out.extend(px)
    for ni, node in enumerate(model.nodes):
        is_h = 1 if ni in head_nodes else 0
        verts = list(node.mesh.vertices) if (node.mesh is not None and ni in rest_world.positions) else []
        if ni in extra_hood_verts:
            verts.extend(extra_hood_verts[ni])
        out.extend(struct.pack("<hBBI", int(node.parent), is_h, 0, len(verts)))
        for v in verts:
            out.extend(struct.pack("<3f", float(v[0]), float(v[1]), float(v[2])))
    out.extend(tris_data)
    out.extend(anims_packed)

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"c{cid}.b2m"
    out_path.write_bytes(bytes(out))
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    roster_lines: list[str] = []
    cid = 0
    for cname, folder in ALL_ROSTER:
        try:
            p = export_character(cid, cname, folder, out_dir)
            sz = p.stat().st_size
            total_bytes += sz
            roster_lines.append(f"{cid}|{cname}")
            print(f"OK c{cid}.b2m ({cname}: {sz // 1024} KB)")
            cid += 1
        except Exception as e:
            print(f"SKIP {cname} ({folder}): {e}")
    (out_dir / "roster.txt").write_text("\n".join(roster_lines) + "\n", encoding="utf-8")
    print(f"Exported {cid} 3D models ({total_bytes / (1024*1024):.2f} MB total) to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
