"""Offline BAG1 -> BAG2 format preparation for all 14 BAG1 characters (costumes A and B).

Prepares viewer-only converted assets under ``_work/move-viewer/bag1_characters/<slug>/<costume>/``:
  - ``model.bin``: BAG1 model converted to BAG2 layout via ``model_bag1_to_bag2.convert``
  - ``motions_bag2.bin``: 101-slot motion bank remapped to BAG2 slot order
  - ``choreography_a.bin``: Fever choreography bank (BAG1 anims 82..83 when present)
  - ``tex_<idx>.tim``: character body TIM textures (pack members >= 4 with TIM magic)
  - ``meta.json``: derived ``slot_map`` (from BAG1 DBI ``0x36B4``), provenance hashes, ``viewer_only: true``

Never modifies any game install, ``mods-src/``, ``patches/`` or runtime payload.

Usage:
    py -3.13 tools/move_viewer/bag1_prepare.py --all --costumes a,b
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools" / "bag1import") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools" / "bag1import"))

import anim_remap  # noqa: E402
import animlib  # noqa: E402
import model_bag1_to_bag2  # noqa: E402
from tools.move_viewer.bag1_roster import (  # noqa: E402
    BAG1_ROSTER,
    COSTUMES,
    ROSTER_BY_SLUG,
    TIM_MAGIC,
    Bag1CharacterSpec,
)
from tools.move_viewer.bank_source import _members  # noqa: E402
from tools.move_viewer.slot_map import derive_bag1_slot_map  # noqa: E402
from tools.workflow.project_config import (  # noqa: E402
    assert_write_target,
    load_config,
    require_paths,
)

EMPTY_ANIM = b"\x00\x00\x00\x00"
BAG2_MODEL_SLOTS = 101
BAG2_EMPTY_SLOTS = frozenset((1, 97))
BAG1_FEVER_INDICES = (82, 83, 82)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _pack_anim_bank(entries: list[bytes]) -> bytes:
    """Pack animlib entries in standard BAG2 bank format: (<I len, data)* + 0x00000000 terminator."""
    out = bytearray()
    for blob in entries:
        data = blob if blob else EMPTY_ANIM
        out.extend(struct.pack("<I", len(data)))
        out.extend(data)
    out.extend(b"\x00\x00\x00\x00")
    return bytes(out)


def remap_bag1_motions_to_bag2(motion_blob: bytes) -> tuple[bytes, bytes | None, dict[int, int]]:
    """Remap a BAG1 motion bank (84/85 anims) to BAG2 101-slot order + optional Fever bank."""
    b1_anims = animlib.anim_list(motion_blob)
    slot_table = anim_remap.dance_slots()
    slot_table.update(anim_remap.ROLES)

    bag2_entries: list[bytes] = []
    used_map: dict[int, int] = {}
    for slot in range(BAG2_MODEL_SLOTS):
        if slot in BAG2_EMPTY_SLOTS:
            bag2_entries.append(EMPTY_ANIM)
            continue
        src = slot_table.get(slot)
        if src is None or not (0 <= src < len(b1_anims)):
            bag2_entries.append(EMPTY_ANIM)
            continue
        bag2_entries.append(b1_anims[src])
        used_map[slot] = src

    fever_blobs = [b1_anims[idx] for idx in BAG1_FEVER_INDICES if idx < len(b1_anims) and b1_anims[idx]]
    fever_bank = _pack_anim_bank(fever_blobs) if fever_blobs else None
    return _pack_anim_bank(bag2_entries), fever_bank, used_map


REGIONS = ("usa", "jp")


def prepare_character_costume(
    disc_dir: Path,
    out_root: Path,
    spec: Bag1CharacterSpec,
    costume: str,
    region: str = "usa",
) -> dict[str, Any]:
    """Convert and write one BAG1 character/region/costume into BAG2 format under ``out_root``."""
    pack_suffix = "E" if region == "usa" else ""
    if costume == "a":
        pack_path = disc_dir / f"PLAYER1{pack_suffix}/P_{spec.prefix}A1.DFS"
        model_path = disc_dir / f"PLAYER2/P_{spec.prefix}A2.DFS"
    elif costume == "b":
        pack_path = disc_dir / f"PLAYER3{pack_suffix}/P_{spec.prefix}A3.DFS"
        model_path = disc_dir / f"PLAYER4/P_{spec.prefix}A4.DFS"
    else:
        raise ValueError(f"unsupported costume: {costume!r}")

    pack_bytes = pack_path.read_bytes()
    model_dfs_bytes = model_path.read_bytes()
    pack_members = _members(pack_bytes)
    model_members = _members(model_dfs_bytes)

    dbi_bytes = pack_members[3]
    try:
        slot_map = derive_bag1_slot_map(dbi_bytes, costume=0 if costume == "a" else 1)
    except ValueError:
        usa_meta = out_root / spec.slug / costume / "meta.json"
        if region != "usa" and usa_meta.is_file():
            slot_map = json.loads(usa_meta.read_text(encoding="utf-8"))["slot_map"]
        else:
            raise

    model_bag2, *_ = model_bag1_to_bag2.convert(model_members[0])
    motions_bag2, fever_bank, used_map = remap_bag1_motions_to_bag2(model_members[1])

    # Body textures live in pack members >= 4 (0..2 are portraits/HUD, 3 is DBI).
    body_tims = [
        (idx, m)
        for idx, m in enumerate(pack_members)
        if idx >= 4 and len(m) >= 4 and m[:4] == TIM_MAGIC
    ]

    variant_dir = costume if region == "usa" else f"{region}_{costume}"
    dest_dir = out_root / spec.slug / variant_dir
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / "model.bin").write_bytes(model_bag2)
    (dest_dir / "motions_bag2.bin").write_bytes(motions_bag2)
    if fever_bank is not None:
        (dest_dir / "choreography_a.bin").write_bytes(fever_bank)

    tex_files: list[str] = []
    for idx, tim_bytes in body_tims:
        fname = f"tex_{idx}.tim"
        (dest_dir / fname).write_bytes(tim_bytes)
        tex_files.append(fname)

    bone_count = struct.unpack_from("<I", model_bag2, 0)[0]
    meta: dict[str, Any] = {
        "schema_version": 1,
        "viewer_only": True,
        "slug": spec.slug,
        "prefix": spec.prefix,
        "display_name": spec.display_name,
        "bag2_folder": spec.bag2_folder,
        "region": region,
        "costume": costume,
        "bone_count": bone_count,
        "slot_map": slot_map,
        "texture_files": tex_files,
        "has_fever": fever_bank is not None,
        "remapped_slot_count": len(used_map),
        "inputs": {
            "pack_rel": str(pack_path.relative_to(disc_dir)).replace("\\", "/"),
            "pack_sha256": _sha256(pack_bytes),
            "model_rel": str(model_path.relative_to(disc_dir)).replace("\\", "/"),
            "model_dfs_sha256": _sha256(model_dfs_bytes),
        },
        "outputs": {
            "model_sha256": _sha256(model_bag2),
            "motions_bag2_sha256": _sha256(motions_bag2),
        },
    }
    (dest_dir / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true", help="Prepare all 14 BAG1 characters.")
    parser.add_argument("--char", action="append", default=[], help="Prepare specific slug(s).")
    parser.add_argument("--costumes", default="a,b", help="Comma-separated costumes (default: a,b).")
    parser.add_argument("--regions", default="usa,jp", help="Comma-separated regions (default: usa,jp).")
    args = parser.parse_args(argv)

    costumes = tuple(c.strip().lower() for c in args.costumes.split(",") if c.strip())
    for c in costumes:
        if c not in COSTUMES:
            raise SystemExit(f"Unsupported costume: {c!r}")
    regions = tuple(r.strip().lower() for r in args.regions.split(",") if r.strip())
    for r in regions:
        if r not in REGIONS:
            raise SystemExit(f"Unsupported region: {r!r}")

    if args.all or not args.char:
        specs = list(BAG1_ROSTER)
    else:
        specs = [ROSTER_BY_SLUG[s] for s in args.char]

    config = load_config(repo_root=ROOT)
    viewer_work, = require_paths(config, ("paths.move_viewer_work",))
    out_root = assert_write_target(config, (viewer_work / "bag1_characters").resolve(), role="work")

    region_keys = {"usa": "inputs.bag1_usa_extraction", "jp": "inputs.bag1_jp_extraction"}
    prepared = 0
    for reg in regions:
        disc_dir, = require_paths(config, (region_keys[reg],))
        for spec in specs:
            for cos in costumes:
                meta = prepare_character_costume(disc_dir, out_root, spec, cos, region=reg)
                prepared += 1
                print(
                    f"  OK {spec.slug:10s} [{reg}:{cos}] -> bones={meta['bone_count']:2d} "
                    f"slots={meta['remapped_slot_count']}/101 tims={len(meta['texture_files'])} "
                    f"fever={meta['has_fever']}"
                )
    print(f"Prepared {prepared} BAG1->BAG2 viewer packages in {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
