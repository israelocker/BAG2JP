"""Inventory and metadata for all 14 Bust A Groove 1 (BAG1) characters (costumes A and B).

Reads loose BAG1 disc files from ``inputs.bag1_usa_extraction`` (PLAYER1E/PLAYER2
for costume A and PLAYER3E/PLAYER4 for costume B) via ``tools.workflow.project_config``.
Purely offline host tooling for ``tools/move_viewer`` — never writes to any game install.

Usage:
    py -3.13 tools/move_viewer/bag1_roster.py --inventory
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools" / "bag1import") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools" / "bag1import"))

import animlib  # noqa: E402
from tools.move_viewer.bank_source import DBI_MAGIC, _members  # noqa: E402
from tools.workflow.project_config import (  # noqa: E402
    assert_write_target,
    load_config,
    require_paths,
)

TIM_MAGIC = b"\x10\x00\x00\x00"
COSTUMES = ("a", "b")


@dataclass(frozen=True)
class Bag1CharacterSpec:
    prefix: str
    slug: str
    display_name: str
    bag2_folder: str | None


# Canonical 14 BAG1 playable/boss prefixes present in PLAYER1E/PLAYER2.
BAG1_ROSTER: tuple[Bag1CharacterSpec, ...] = (
    Bag1CharacterSpec("HEAT", "heat", "HEAT", "heat"),
    Bag1CharacterSpec("FRIE", "frida", "FRIDA", None),
    Bag1CharacterSpec("STRI", "strike", "STRIKE", "strike"),
    Bag1CharacterSpec("HAM_", "hamm", "HAMM", None),
    Bag1CharacterSpec("KERY", "kelly", "KELLY", "kelly"),
    Bag1CharacterSpec("SYOW", "shorty", "SHORTY", "shorty"),
    Bag1CharacterSpec("HIRO", "hiro", "HIRO", "hiro"),
    Bag1CharacterSpec("PINK", "pinky", "PINKY", None),
    Bag1CharacterSpec("KITY", "kitty_n", "KITTY-N", "kitty_n"),
    Bag1CharacterSpec("GAS_", "gas_o", "GAS-O", "bi_o"),
    Bag1CharacterSpec("KAPO", "capoeira", "CAPOEIRA", "capoeira"),
    Bag1CharacterSpec("ROBO", "robo_z", "ROBO-Z", "robo_z_gold"),
    Bag1CharacterSpec("PET_", "columbo", "COLUMBO", "columbo"),
    Bag1CharacterSpec("SHOP", "burger_dog", "BURGER DOG", None),
)

ROSTER_BY_SLUG: dict[str, Bag1CharacterSpec] = {c.slug: c for c in BAG1_ROSTER}
ROSTER_BY_PREFIX: dict[str, Bag1CharacterSpec] = {c.prefix: c for c in BAG1_ROSTER}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _model_bone_count(model_bytes: bytes) -> int:
    if len(model_bytes) < 4:
        raise ValueError("model buffer too short")
    return struct.unpack_from("<I", model_bytes, 0)[0]


def inspect_costume(disc_dir: Path, spec: Bag1CharacterSpec, costume: str) -> dict[str, Any]:
    """Inspect PLAYER1E/PLAYER2 (costume A) or PLAYER3E/PLAYER4 (costume B) for Player 1."""
    if costume == "a":
        pack_rel = f"PLAYER1E/P_{spec.prefix}A1.DFS"
        model_rel = f"PLAYER2/P_{spec.prefix}A2.DFS"
    elif costume == "b":
        pack_rel = f"PLAYER3E/P_{spec.prefix}A3.DFS"
        model_rel = f"PLAYER4/P_{spec.prefix}A4.DFS"
    else:
        raise ValueError(f"unsupported costume: {costume!r}")
    pack_path = disc_dir / pack_rel
    model_path = disc_dir / model_rel
    if not pack_path.is_file():
        raise FileNotFoundError(f"missing BAG1 pack: {pack_path}")
    if not model_path.is_file():
        raise FileNotFoundError(f"missing BAG1 model container: {model_path}")

    pack_bytes = pack_path.read_bytes()
    model_dfs_bytes = model_path.read_bytes()
    pack_members = _members(pack_bytes)
    model_members = _members(model_dfs_bytes)

    dbi_indices = [i for i, m in enumerate(pack_members) if len(m) >= 4 and m[:4] == DBI_MAGIC]
    tim_indices = [i for i, m in enumerate(pack_members) if len(m) >= 4 and m[:4] == TIM_MAGIC]

    model_blob = model_members[0]
    motion_blob = model_members[1]
    bone_count = _model_bone_count(model_blob)
    anims = animlib.anim_list(motion_blob)
    non_empty_anims = sum(1 for a in anims if a)

    return {
        "costume": costume,
        "pack_rel": pack_rel,
        "pack_sha256": _sha256(pack_bytes),
        "pack_member_count": len(pack_members),
        "dbi_indices": dbi_indices,
        "tim_indices": tim_indices,
        "model_rel": model_rel,
        "model_dfs_sha256": _sha256(model_dfs_bytes),
        "model_member_count": len(model_members),
        "bone_count": bone_count,
        "motion_count": len(anims),
        "non_empty_motion_count": non_empty_anims,
    }


def build_inventory(disc_dir: Path) -> dict[str, Any]:
    """Build the full 14-character (costumes A and B) BAG1 viewer inventory."""
    characters: list[dict[str, Any]] = []
    for spec in BAG1_ROSTER:
        costumes_data = {c: inspect_costume(disc_dir, spec, c) for c in COSTUMES}
        characters.append(
            {
                "prefix": spec.prefix,
                "slug": spec.slug,
                "display_name": spec.display_name,
                "bag2_folder": spec.bag2_folder,
                "costumes": costumes_data,
            }
        )
    return {
        "schema_version": 1,
        "character_count": len(characters),
        "costumes": list(COSTUMES),
        "characters": characters,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--inventory",
        action="store_true",
        help="Write _work/move-viewer/bag1-roster-inventory.json and print a summary.",
    )
    args = parser.parse_args(argv)
    config = load_config(repo_root=ROOT)
    disc_dir, viewer_work = require_paths(config, ("inputs.bag1_usa_extraction", "paths.move_viewer_work"))
    inv = build_inventory(disc_dir)
    if args.inventory:
        out_path = assert_write_target(
            config, (viewer_work / "bag1-roster-inventory.json").resolve(), role="work"
        )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(inv, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {out_path} ({inv['character_count']} characters, costumes {inv['costumes']})")
    for ch in inv["characters"]:
        a, b = ch["costumes"]["a"], ch["costumes"]["b"]
        print(
            f"  {ch['slug']:10s} ({ch['prefix']}) | "
            f"A: bones={a['bone_count']:2d} anims={a['motion_count']:2d} tims={a['tim_indices']} dbi={a['dbi_indices']} | "
            f"B: bones={b['bone_count']:2d} anims={b['motion_count']:2d} tims={b['tim_indices']} dbi={b['dbi_indices']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
