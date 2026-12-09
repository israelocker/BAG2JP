"""Generate looping big-head (Capoeira Jammer style) animated avatar clips for Online Profile & VS screen.

Reuses tools.move_viewer (model_codec, pose, render_offline) to render each character's
real 3D TMD model + animations with the head bone scaled up (~2.5x).

Clip format (.bin):
  Header (16 bytes): magic b"B2AV", uint16 w, uint16 h, uint16 frames, uint16 fps, uint32 reserved
  Payload: frames * w * h * 4 bytes (top-down RGBA8888, alpha=0 for background).

Usage:
  py -3.13 tools/online/build_bighead_avatars.py --chars heat --out _work/online_clips_test
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.move_viewer.model_codec import load_character, parse_model, parse_tim  # noqa: E402
from tools.move_viewer.pose import decode_motion, pose_model, sample_motion, world_meshes  # noqa: E402
from tools.move_viewer.render_offline import BACKGROUND, character_slot_map, render_scene  # noqa: E402

# 12 BAG2 dancers (matches s_avatars[0..11] in bag2jp_lobby_ui.c)
CHAR_SPECS: list[tuple[int, str, str]] = [
    (0, "heat", "heat"),
    (1, "hiro", "hiro"),
    (2, "kitty", "kitty_n"),
    (3, "kelly", "kelly"),
    (4, "strike", "strike"),
    (5, "tsutomu", "tsutomu"),
    (6, "shorty", "shorty"),
    (7, "bio", "bi_o"),       # Gas-O / Bi-O slot
    (8, "comet", "comet"),
    (9, "capoeira", "capoeira"),
    (10, "roboz", "robo_z_gold"),
    (11, "pander", "pander"),
    (12, "bag1_heat", "bag1:heat"),
    (13, "bag1_strike", "bag1:strike"),
    (14, "bag1_gaso", "bag1:gas_o"),
    (15, "bag1_frida", "bag1:frida"),
]

# 4 representative looping motions (motion indices in BAG2 001.bin character banks)
POSE_MOTIONS: list[tuple[int, str, int]] = [
    (0, "IDLE", 71),
    (1, "GROOVE", 72),
    (2, "DANCE", 0),
    (3, "SPECIAL", 10),
]


def find_head_nodes(model, slot_map: list[int]) -> set[int]:
    """Identify head node(s): track 11 in BAG2 skeleton, plus any child of that node."""
    heads: set[int] = set()
    for n, tr in enumerate(slot_map):
        if tr == 11 and n < len(model.nodes):
            heads.add(n)
    # Include children of head node (hair, hat, glasses, etc.)
    changed = True
    while changed:
        changed = False
        for i, node in enumerate(model.nodes):
            if i not in heads and node.parent in heads:
                heads.add(i)
                changed = True
    return heads


def apply_big_head(world, model, head_nodes: set[int], scale: float = 3.2):
    """Chibi / Capoeira Jammer big-head effect: huge head (~3.2x) seated on a compact chibi body."""
    if not head_nodes:
        return world
    root = min(head_nodes)
    if root not in world.positions or len(world.positions[root]) == 0:
        return world
    # 1. Compact the body slightly around the feet (chibi proportions)
    body_pts = [pts for n, pts in world.positions.items() if n not in head_nodes and len(pts) > 0]
    if not body_pts:
        return world
    bcat = np.concatenate(body_pts, axis=0)
    feet_y = float(np.min(bcat[:, 1]))
    body_scale_y = 0.62
    for n, pts in world.positions.items():
        if n not in head_nodes and len(pts) > 0:
            p = pts.copy()
            p[:, 1] = feet_y + (p[:, 1] - feet_y) * body_scale_y
            world.positions[n] = p
    # 2. Scale head ~3.2x around its center and seat it directly on top of the shoulders (no long neck)
    pts = world.positions[root]
    head_center = np.array([
        float(np.mean(pts[:, 0])),
        float(np.mean(pts[:, 1])),
        float(np.mean(pts[:, 2])),
    ])
    old_neck_y = float(np.min(pts[:, 1]))
    new_neck_y = feet_y + (old_neck_y - feet_y) * body_scale_y - (float(np.max(pts[:, 1])) - old_neck_y) * 0.25
    # After scaling around head_center, bottom of head moves to head_center[1] - (head_center[1] - old_neck_y) * scale
    scaled_bottom_y = head_center[1] - (head_center[1] - old_neck_y) * scale
    dy = new_neck_y - scaled_bottom_y
    for n in head_nodes:
        if n in world.positions and len(world.positions[n]) > 0:
            p = head_center + (world.positions[n] - head_center) * scale
            p[:, 1] += dy
            world.positions[n] = p
    return world


def img_to_transparent_rgba(img: Image.Image) -> bytes:
    """Convert render_offline RGB image (with solid BACKGROUND) to RGBA with alpha=0 on bg."""
    arr = np.array(img.convert("RGBA"), dtype=np.uint8)
    bg = np.array(BACKGROUND, dtype=np.uint8)
    mask = (arr[:, :, 0] == bg[0]) & (arr[:, :, 1] == bg[1]) & (arr[:, :, 2] == bg[2])
    arr[mask, 3] = 0
    return arr.tobytes()


def build_clip(char_idx: int, char_name: str, pose_idx: int, motion_id: int,
               out_dir: Path, width: int = 96, height: int = 120,
               n_frames: int = 12, fps: int = 12, head_scale: float = 2.5,
               save_preview_png: bool = False) -> Path:
    if char_name.startswith("bag1:"):
        slug = char_name.split(":", 1)[1]
        base = ROOT / "_work" / "move-viewer" / "bag1_characters" / slug / "a"
        if not base.exists():
            raise FileNotFoundError(f"BAG1 prepared pack not found: {base}")
        meta = json.loads((base / "meta.json").read_text(encoding="utf-8"))
        model = parse_model((base / "model.bin").read_bytes())
        bank = (base / "motions_bag2.bin").read_bytes()
        tims = [parse_tim(p.read_bytes()) for p in sorted(base.glob("tex_*.tim"))]
        slot_map = list(meta["slot_map"])
    else:
        base = ROOT / "assets" / "archive" / "characters" / char_name
        if not base.exists():
            raise FileNotFoundError(f"Character pack not found: {base}")
        model, bank, tims = load_character(base / "model_a_p1", base / "pack_a_p1")
        slot_map = character_slot_map(base / "pack_a_p1", costume=0)
    head_nodes = find_head_nodes(model, slot_map)

    try:
        mot = decode_motion(bank, motion_id)
    except Exception:
        mot = decode_motion(bank, 0)
    total = max(1, int(mot["frames"]))
    frame_indices = [int(i * total / n_frames) % total for i in range(n_frames)]

    # Compute consistent bounding box across all frames so the character doesn't jitter
    worlds = []
    all_pts = []
    for fi in frame_indices:
        smp = sample_motion(mot, fi)
        posed = pose_model(model, smp, slot_map)
        w = world_meshes(model, posed)
        w = apply_big_head(w, model, head_nodes, scale=head_scale)
        worlds.append(w)
        for pts in w.positions.values():
            if len(pts) > 0:
                all_pts.append(pts)
    cat = np.concatenate(all_pts, axis=0)
    lo, hi = cat.min(axis=0), cat.max(axis=0)
    center = (lo + hi) * 0.5
    span = float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.12
    bounds = (center, max(span, 1.0))

    raw_frames = bytearray()
    for idx, w in enumerate(worlds):
        img = render_scene([(model, w, tims)], size=(width, height), yaw_deg=180.0, bounds=bounds)
        if save_preview_png and idx == 0:
            out_dir.mkdir(parents=True, exist_ok=True)
            img.save(out_dir / f"preview_c{char_idx}_p{pose_idx}.png")
        raw_frames.extend(img_to_transparent_rgba(img))

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"c{char_idx}_p{pose_idx}.bin"
    header = struct.pack("<4sHHHHI", b"B2AV", width, height, n_frames, fps, 0)
    out_path.write_bytes(header + bytes(raw_frames))
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chars", default="all", help="Comma-separated char names or 'all'")
    ap.add_argument("--out", required=True, help="Output directory for clips")
    ap.add_argument("--width", type=int, default=96)
    ap.add_argument("--height", type=int, default=120)
    ap.add_argument("--frames", type=int, default=12)
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--head-scale", type=float, default=3.2)
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out)
    wanted = None if args.chars == "all" else {s.strip().lower() for s in args.chars.split(",")}
    count = 0
    for cid, cname, folder in CHAR_SPECS:
        if wanted is not None and cname not in wanted:
            continue
        for pid, pname, mid in POSE_MOTIONS:
            try:
                p = build_clip(cid, folder, pid, mid, out_dir, args.width, args.height,
                               args.frames, args.fps, args.head_scale, args.preview)
                print(f"OK {p.name} ({p.stat().st_size} bytes)")
                count += 1
            except Exception as e:
                print(f"SKIP c{cid} {cname} p{pid} ({pname}): {e}")
    print(f"Generated {count} clips in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
