"""Fase 0: Extract and classify Bust A Move: Dance Summit 2001 (BAG3, PS2) character assets.

Reads ``inputs.bag3_disc`` via ``tools.workflow.project_config`` and writes under
``paths.bag3_work`` (``_work/bag3/``):
  - ``extracted/SLPM_620.29`` (PS2 ELF executable for Ghidra reverse engineering)
  - ``extracted/teams/<team>/dancer_<0..3>/{model.mdl, tex.pom, anims/*.anm}``
  - ``inventory.json`` (SHA-256 hashes, member counts, sizes per team/dancer)

Purely offline host tooling; never modifies any game install.

Usage:
    py -3.13 tools/move_viewer/bag3_extract.py --all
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

import iso_extract  # noqa: E402
from tools.workflow.project_config import (  # noqa: E402
    assert_write_target,
    load_config,
    require_paths,
)

DFS0_MAGIC = b"DFS\x00"
MDL_MAGIC = b"MDL\x00"
POM_MAGIC = b"POM\x00"
ANM_MAGIC = b"ANM\x00"
BVA_MAGIC = b"BVA\x00"
CMSP_MAGIC = b"CMSP"

BAG3_TEAMS: tuple[tuple[str, str], ...] = (
    ("afri", "DFS/T_AFRI.DFS"),
    ("break", "DFS/T_BREAK.DFS"),
    ("capo", "DFS/T_CAPO.DFS"),
    ("disco", "DFS/T_DISCO.DFS"),
    ("hipm", "DFS/T_HIPM.DFS"),
    ("hipw", "DFS/T_HIPW.DFS"),
    ("house", "DFS/T_HOUSE.DFS"),
    ("jazz", "DFS/T_JAZZ.DFS"),
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_dfs0(container: bytes) -> list[bytes]:
    """Parse a BAG3 ``DFS\\x00`` container into its member byte blobs."""
    if len(container) < 8 or container[:4] != DFS0_MAGIC:
        raise ValueError(f"not a BAG3 DFS\\x00 container: {container[:4]!r}")
    count = struct.unpack_from("<I", container, 4)[0]
    table_end = 8 + 8 * count
    if table_end > len(container):
        raise ValueError("truncated DFS\\x00 directory")
    members: list[bytes] = []
    for i in range(count):
        offset, size = struct.unpack_from("<II", container, 8 + 8 * i)
        if offset < table_end or offset + size > len(container):
            raise ValueError(f"DFS\\x00 member {i} outside container")
        members.append(container[offset : offset + size])
    return members


def _classify_magic(blob: bytes) -> str:
    head = blob[:4]
    if head == MDL_MAGIC:
        return "MDL"
    if head == POM_MAGIC:
        return "POM"
    if head == ANM_MAGIC:
        return "ANM"
    if head == DFS0_MAGIC:
        return "DFS"
    if head == BVA_MAGIC:
        return "BVA"
    if head == CMSP_MAGIC:
        return "CMSP"
    return "OTHER"


def extract_team(disc: Any, file_map: dict[str, tuple[int, int]], team: str, iso_path: str, out_root: Path) -> dict[str, Any]:
    lba, size = file_map[iso_path]
    raw = disc.read(lba, size)
    members = parse_dfs0(raw)

    mdls = [(i, m) for i, m in enumerate(members) if _classify_magic(m) == "MDL"]
    poms = [(i, m) for i, m in enumerate(members) if _classify_magic(m) == "POM"]
    anm_dfs = [(i, m) for i, m in enumerate(members) if _classify_magic(m) == "DFS"]

    # Pair POMs with dancers: skip 128x128 team FX POMs, and attach any 8-bit (cw==256)
    # auxiliary POM (e.g. Betty's 256x128 rainbow pants in T_HIPW) to the preceding dancer.
    dancer_poms: list[tuple[int, bytes, bytes | None]] = []
    for p_idx, p_bytes in poms:
        if len(p_bytes) < 0x30:
            continue
        ph, pw, _pbpp, _, _, pcinfo = struct.unpack_from("<6I", p_bytes, 4)
        pcw = pcinfo & 0xFFFF
        if pw == 128 and ph == 128:
            continue  # shared team shadow/FX texture
        if pcw == 256 and dancer_poms:
            prev_i, prev_b, _ = dancer_poms[-1]
            dancer_poms[-1] = (prev_i, prev_b, p_bytes)
        else:
            dancer_poms.append((p_idx, p_bytes, None))

    if len(mdls) < 4 or len(dancer_poms) < 4 or len(anm_dfs) < 4:
        raise ValueError(
            f"team {team} incomplete: mdls={len(mdls)} dancer_poms={len(dancer_poms)} anm_dfs={len(anm_dfs)}"
        )
    # First 4 entries of MDL, paired POMs, and nested DFS correspond to the 4 team dancers.
    dancers: list[dict[str, Any]] = []
    for d_idx in range(4):
        d_dir = out_root / "extracted" / "teams" / team / f"dancer_{d_idx}"
        anm_dir = d_dir / "anims"
        anm_dir.mkdir(parents=True, exist_ok=True)

        mdl_idx, mdl_bytes = mdls[d_idx]
        pom_idx, pom_bytes, aux_pom_bytes = dancer_poms[d_idx]
        aux_path = d_dir / "tex_aux.pom"
        if aux_pom_bytes is not None:
            aux_path.write_bytes(aux_pom_bytes)
        elif aux_path.exists():
            aux_path.unlink()
        dfs_idx, dfs_bytes = anm_dfs[d_idx]

        (d_dir / "model.mdl").write_bytes(mdl_bytes)
        (d_dir / "tex.pom").write_bytes(pom_bytes)

        anm_members = parse_dfs0(dfs_bytes)
        for a_idx, a_bytes in enumerate(anm_members):
            (anm_dir / f"{a_idx:03d}.anm").write_bytes(a_bytes)

        dancers.append(
            {
                "dancer_index": d_idx,
                "mdl_member": mdl_idx,
                "mdl_size": len(mdl_bytes),
                "mdl_sha256": _sha256(mdl_bytes),
                "pom_member": pom_idx,
                "pom_size": len(pom_bytes),
                "pom_sha256": _sha256(pom_bytes),
                "anm_dfs_member": dfs_idx,
                "anm_count": len(anm_members),
                "anm_valid_magic_count": sum(1 for a in anm_members if a[:4] == ANM_MAGIC),
            }
        )

    return {
        "team": team,
        "iso_path": iso_path,
        "size": size,
        "sha256": _sha256(raw),
        "member_count": len(members),
        "mdl_count": len(mdls),
        "pom_count": len(poms),
        "anm_dfs_count": len(anm_dfs),
        "dancers": dancers,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true", help="Extract SLPM_620.29 and all 8 teams.")
    parser.add_argument("--team", action="append", default=[], help="Extract specific team(s).")
    args = parser.parse_args(argv)

    config = load_config(repo_root=ROOT)
    disc_path, bag3_work = require_paths(config, ("inputs.bag3_disc", "paths.bag3_work"))
    out_root = assert_write_target(config, bag3_work.resolve(), role="work")
    out_root.mkdir(parents=True, exist_ok=True)

    disc = iso_extract.Disc(str(disc_path))
    file_map = {path: (lba, size) for path, lba, size in disc.walk()}

    # Always extract SLPM_620.29 for Ghidra analysis.
    elf_lba, elf_size = file_map["SLPM_620.29"]
    elf_bytes = disc.read(elf_lba, elf_size)
    elf_out = out_root / "extracted" / "SLPM_620.29"
    elf_out.parent.mkdir(parents=True, exist_ok=True)
    elf_out.write_bytes(elf_bytes)

    selected = list(BAG3_TEAMS) if (args.all or not args.team) else [
        (t, p) for t, p in BAG3_TEAMS if t in set(args.team)
    ]

    teams_inv = []
    for team, iso_path in selected:
        info = extract_team(disc, file_map, team, iso_path, out_root)
        teams_inv.append(info)
        print(
            f"  OK {team:6s} ({iso_path}): members={info['member_count']:2d} "
            f"dancers=4 anms={[d['anm_count'] for d in info['dancers']]}"
        )

    inventory = {
        "schema_version": 1,
        "elf": {"iso_path": "SLPM_620.29", "size": elf_size, "sha256": _sha256(elf_bytes)},
        "team_count": len(teams_inv),
        "dancer_count": sum(len(t["dancers"]) for t in teams_inv),
        "teams": teams_inv,
    }
    inv_path = out_root / "inventory.json"
    inv_path.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {inv_path} ({inventory['team_count']} teams, {inventory['dancer_count']} dancers)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
