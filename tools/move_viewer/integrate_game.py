"""Integrate saved MoveViewer combo sequences into a local BAG2JP installation.

Supports:
- Remembering and locating BAG2JP.exe (defaults to BAG2JP-exp-8mb, never BAG2JP-win).
- Backing up the active bag1_alt.bin before any write.
- Applying BAG1 character sequence slot replacements in-place inside the active
  bag1_alt.bin (bundled mod payload preferred) using DFS_ container format and
  the compiled bag2jp_bag1_alt_index.h layout.
"""
from __future__ import annotations

import json
import re
import shutil
import struct
from datetime import datetime
from pathlib import Path
from typing import Mapping

from tools.move_viewer.swap_mod import BankSource, split_bank

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GAME_EXE = Path("D:/Games/Bust A Groove 2 (Japan)/BAG2JP-exp-8mb/BAG2JP.exe")
GAME_EXE_PREF = ROOT / "_work" / "move_viewer_game_exe.txt"
VARIANT_CHARACTER_ID = {"heat": 0, "strike": 1, "bi_o": 9}
# Measured safe RAM growth budgets per BAG1 character (from swap_mod.py)
RAM_BUDGET_BYTES = {9: 672, 0: 912, 1: 4388}

Assignment = tuple[int, int, tuple[int, int, bool] | None]


def saved_assignments(saved_map: Mapping[str, list[dict]],
                      request_slot: Mapping[str, int]) -> dict[str, list[Assignment]]:
    """Resolve saved steps to native destinations, including explicit self assignments.

    Unknown characters are outside this synchronizer's supported payload profiles.
    Incomplete mappings and conflicting destinations fail before any file writes.
    """
    from tools.move_viewer.combo_view import bag2_rows

    result: dict[str, dict[int, Assignment]] = {}
    for key, steps in saved_map.items():
        parts = key.split(':')
        if len(parts) < 3 or parts[0] not in VARIANT_CHARACTER_ID:
            continue
        folder, character, group = parts[:3]
        if group.startswith('L'):
            level = int(group[1:])
            rows = [r for r in bag2_rows(request_slot, character) if r.level == level]
            if len(rows) != len(steps) or any(r.slot is None for r in rows):
                raise ValueError(f'{key}: incomplete native request mapping')
            targets = [int(r.slot) for r in rows]
        elif group == 'R':
            if any('base_slot' not in step for step in steps):
                raise ValueError(f'{key}: missing destination slot')
            targets = [int(step['base_slot']) for step in steps]
        else:
            raise ValueError(f'{key}: unsupported saved group')
        for target, step in zip(targets, steps):
            trim = step.get('trim')
            if trim is not None:
                if len(trim) != 3 or not (0 <= int(trim[0]) < int(trim[1])):
                    raise ValueError(f'{key}: invalid trim')
                trim = (int(trim[0]), int(trim[1]), bool(trim[2]))
            assignment = (target, int(step['slot']), trim)
            assignments = result.setdefault(folder, {})
            if target in assignments and assignments[target] != assignment:
                raise ValueError(f'{key}: conflicting saved target {target}')
            assignments[target] = assignment
    return {folder: list(assignments.values()) for folder, assignments in result.items()}


def synchronize_bank(installed_bank: bytes, source: BankSource,
                     assignments: list[Assignment]) -> bytes:
    """Copy exact viewer motions/trims into a target bank without mutating its other slots.

    Source reads always use an immutable snapshot, so crossed assignments and repeated
    integration cannot cascade. Native bank terminators/opaque tails are preserved.
    """
    from tools.move_viewer.trim_motion import POSE_HOLD_INFO_HDR, trim_motion_bytes
    import animlib

    if source.retarget is not None:
        raise ValueError(f'{source.label}: unresolved viewer retarget; raw motion copy refused')
    target, tail = split_bank(installed_bank)
    original, _ = split_bank(source.bank)
    for destination, source_slot, trim in assignments:
        if not (0 <= destination < len(target) and 0 <= source_slot < len(original)):
            raise ValueError(f'{source.label}: invalid motion slot {destination} <- {source_slot}')
        motion = original[source_slot][4:]
        if trim is not None:
            start, end, recenter = trim
            if end > animlib.frames(motion):
                raise ValueError(f'{source.label}: trim exceeds source duration')
            motion = trim_motion_bytes(motion, start, end, recenter_xz=recenter,
                                       info_hdr_override=POSE_HOLD_INFO_HDR if destination in (67, 68) else None)
        target[destination] = struct.pack('<I', len(motion)) + motion
    return b''.join(target) + tail


def find_game_exe() -> Path | None:
    """Return the configured BAG2JP.exe path if it exists, otherwise None."""
    if GAME_EXE_PREF.is_file():
        saved = Path(GAME_EXE_PREF.read_text(encoding="utf-8").strip())
        if saved.is_file():
            return saved
    if DEFAULT_GAME_EXE.is_file():
        return DEFAULT_GAME_EXE
    return None


def set_game_exe(exe_path: Path) -> None:
    """Persist the user-selected BAG2JP.exe path."""
    GAME_EXE_PREF.parent.mkdir(parents=True, exist_ok=True)
    GAME_EXE_PREF.write_text(str(exe_path), encoding="utf-8")


def _find_alt_rows() -> list[dict]:
    """Read the active BAG1 alt-entry table from bag2jp_bag1_alt_index.h (exact compiled layout)."""
    hdr = ROOT / "mods-src" / "bag2jp.feature.bag1-content" / "bag2jp_bag1_alt_index.h"
    if hdr.is_file():
        rows: list[dict] = []
        num = r"(?:0x[0-9a-fA-F]+|\d+)u?"
        pat = re.compile(
            r"\{\s*" + r"\s*,\s*".join(f"({num})" for _ in range(9)) + r"\s*\}"
        )
        seen_off: set[tuple[int, int]] = set()
        for m in pat.finditer(hdr.read_text(encoding="utf-8", errors="replace")):
            vals = [int(g.rstrip("uU"), 0) for g in m.groups()]
            e, c, k, _oo, _os, ao, asz, jo, jsz = vals
            for off, sz in ((ao, asz), (jo, jsz)):
                if (off, sz) not in seen_off:
                    seen_off.add((off, sz))
                    rows.append({"entry": e, "chr": c, "kind": k, "alt_off": off, "alt_size": sz})
        if rows:
            return rows
    from tools.workflow.project_config import load_config, require_paths
    payload_dir, = require_paths(load_config(repo_root=ROOT), ("inputs.bag1_alt_payload",))
    report = payload_dir / "alt_report.json"
    if report.is_file():
        return json.loads(report.read_text(encoding="utf-8"))["rows"]
    raise FileNotFoundError(f"No se encontró {hdr} ni {report}")


def _parse_dfs(blob: bytes) -> list[bytes]:
    if len(blob) < 8 or blob[:4] != b"DFS_":
        raise ValueError("not a DFS_ container")
    count = struct.unpack_from("<I", blob, 4)[0]
    table_end = 8 + 8 * count
    if table_end > len(blob):
        raise ValueError("truncated DFS_ directory")
    members: list[bytes] = []
    for i in range(count):
        off, sz = struct.unpack_from("<II", blob, 8 + 8 * i)
        if off < table_end or off + sz > len(blob):
            raise ValueError("DFS_ member outside container")
        members.append(blob[off:off + sz])
    return members


def _pack_dfs(members: list[bytes]) -> bytes:
    count = len(members)
    hdr_size = (8 + 8 * count + 3) & ~3
    entries: list[tuple[int, int]] = []
    body = bytearray()
    cur = hdr_size
    for m in members:
        entries.append((cur, len(m)))
        body += m
        pad = (-len(m)) & 3
        if pad:
            body += b"\x00" * pad
        cur += len(m) + pad
    hdr = bytearray(struct.pack("<4sI", b"DFS_", count))
    for o, s in entries:
        hdr += struct.pack("<II", o, s)
    if len(hdr) < hdr_size:
        hdr += b"\x00" * (hdr_size - len(hdr))
    return bytes(hdr + body)


def _unpack_anim_bank(bank: bytes) -> list[bytes]:
    """Unpack a size-prefixed 001.bin animation list."""
    anims: list[bytes] = []
    pos = 0
    n = len(bank)
    while pos + 4 <= n:
        sz = struct.unpack_from("<I", bank, pos)[0]
        if sz == 0 or pos + 4 + sz > n:
            break
        anims.append(bank[pos + 4:pos + 4 + sz])
        pos += 4 + sz
    return anims


def synchronize_container(container: bytes, source: BankSource,
                          assignments: list[Assignment]) -> bytes:
    """Rebuild only the motion member; preserve model/accessory members exactly.

    This is a candidate builder, not permission to overwrite an installed extent:
    its caller must separately validate skeleton compatibility and allocation.
    """
    members = _parse_dfs(container)
    if len(members) < 2 or members[1].startswith(b'DBI_'):
        raise ValueError('DFS_ does not contain a model motion bank')
    members[1] = synchronize_bank(members[1], source, assignments)
    return _pack_dfs(members)


def _pack_anim_bank(anims: list[bytes]) -> bytes:
    out = bytearray()
    for a in anims:
        out += struct.pack("<I", len(a))
        out += a
    return bytes(out)


def _resolve_active_bag1_alt(game_dir: Path) -> Path:
    """Prefer the bundled bag1-content mod payload (what BAG2JP.exe actually loads)."""
    bundled = game_dir / "mods" / "bundled" / "bag2jp.feature.bag1-content" / "1.0.0" / "payload" / "bag1_alt.bin"
    if bundled.is_file():
        return bundled
    root_alt = game_dir / "bag1_alt.bin"
    if root_alt.is_file():
        return root_alt
    raise FileNotFoundError(f"No se encontró bag1_alt.bin en {bundled} ni en {root_alt}")


def _patch_bag1_entries(game_dir: Path, bag1_swaps: dict[str, list[tuple[int, int]]]) -> list[str]:
    """Apply slot replacements in-place inside the active bag1_alt.bin for BAG1 characters."""
    alt_bin = _resolve_active_bag1_alt(game_dir)
    rows = _find_alt_rows()
    base = min(r["alt_off"] for r in rows)
    payload = bytearray(alt_bin.read_bytes())

    # If a stock baseline backup exists, read source animations from it so repeated clicks are idempotent
    stock_alt = alt_bin.with_name("bag1_alt.bin.bak-pre-headroom")
    stock_hdr = ROOT / "mods-src" / "bag2jp.feature.bag1-content" / "bag2jp_bag1_alt_index.h.bak-pre-headroom"
    stock_banks: dict[int, list[bytes]] = {}
    stock_sizes: dict[int, int] = {}
    if stock_alt.is_file() and stock_hdr.is_file():
        s_payload = stock_alt.read_bytes()
        num = r"(?:0x[0-9a-fA-F]+|\d+)u?"
        pat = re.compile(r"\{\s*" + r"\s*,\s*".join(f"({num})" for _ in range(9)) + r"\s*\}")
        s_rows = []
        for m in pat.finditer(stock_hdr.read_text(encoding="utf-8", errors="replace")):
            vals = [int(g.rstrip("uU"), 0) for g in m.groups()]
            s_rows.append({"entry": vals[0], "chr": vals[1], "alt_off": vals[5], "alt_size": vals[6]})
        if s_rows:
            s_base = min(r["alt_off"] for r in s_rows)
            for r in s_rows:
                o, sz = r["alt_off"] - s_base, r["alt_size"]
                if 0 <= o and o + sz <= len(s_payload) and s_payload[o:o + 4] == b"DFS_":
                    ms = _parse_dfs(s_payload[o:o + sz])
                    if len(ms) >= 2 and ms[1][:4] != b"DBI_":
                        a = _unpack_anim_bank(ms[1])
                        if len(a) >= 90:
                            stock_banks[r["entry"]] = a
                            stock_sizes[r["entry"]] = sz

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = alt_bin.with_name(f"bag1_alt.bin.bak-moveviewer-{stamp}")
    shutil.copy2(alt_bin, backup)

    notes: list[str] = []
    for folder, pairs in bag1_swaps.items():
        chr_id = VARIANT_CHARACTER_ID.get(folder)
        if chr_id is None:
            notes.append(f"{folder} (BAG1): sin soporte en bag1_alt.bin (omitido)")
            continue
        patched_entries = 0
        for row in rows:
            if row["chr"] != chr_id:
                continue
            offset, size = row["alt_off"] - base, row["alt_size"]
            if offset < 0 or offset + size > len(payload):
                continue
            entry = bytes(payload[offset:offset + size])
            if entry[:4] != b"DFS_":
                continue
            members = _parse_dfs(entry)
            if len(members) < 2 or members[1][:4] == b"DBI_":
                continue
            anims = _unpack_anim_bank(members[1])
            if len(anims) < 90:
                continue
            orig_anims = list(stock_banks.get(row["entry"], anims))
            anims = list(orig_anims)
            for item in pairs:
                target_slot, source_slot = item[0], item[1]
                trim = item[2] if len(item) > 2 else None
                if 0 <= target_slot < len(anims) and 0 <= source_slot < len(orig_anims):
                    raw_src = orig_anims[source_slot]
                    from tools.move_viewer.trim_motion import POSE_HOLD_INFO_HDR, trim_motion_bytes
                    hdr_override = POSE_HOLD_INFO_HDR if target_slot in (67, 68) else None
                    if trim and len(trim) >= 2:
                        recenter = bool(trim[2]) if len(trim) >= 3 else True
                        raw_src = trim_motion_bytes(
                            raw_src, int(trim[0]), int(trim[1]),
                            recenter_xz=recenter,
                            info_hdr_override=hdr_override,
                        )
                    elif hdr_override is not None:
                        import sys
                        sys.path.insert(0, str(ROOT / "tools/bag1import"))
                        import animlib
                        raw_src = trim_motion_bytes(
                            raw_src, 0, animlib.frames(raw_src),
                            recenter_xz=False,
                            info_hdr_override=hdr_override,
                        )
                    anims[target_slot] = raw_src
            members[1] = _pack_anim_bank(anims)
            rebuilt = _pack_dfs(members)
            # Check verified RAM budget against stock baseline size when available
            budget = RAM_BUDGET_BYTES.get(chr_id)
            stock_sz = stock_sizes.get(row["entry"]) if "stock_sizes" in locals() else None
            if budget is not None and stock_sz is not None:
                delta = len(rebuilt) - stock_sz
                if delta > budget:
                    raise ValueError(
                        f"{folder} entry {row['entry']}: supera el margen seguro de RAM "
                        f"(+{delta} B > +{budget} B máx; causaría cuelgue en Fever Time). "
                        "Usa animaciones más cortas (~60-75 frames en Pose)."
                    )
            if len(rebuilt) > size:
                raise ValueError(
                    f"{folder} entry {row['entry']}: el banco creció ({len(rebuilt)} > {size} B); "
                    "usa animaciones más cortas para caber en el margen reservado"
                )
            payload[offset:offset + len(rebuilt)] = rebuilt
            if len(rebuilt) < size:
                payload[offset + len(rebuilt):offset + size] = b"\x00" * (size - len(rebuilt))
            patched_entries += 1
        if patched_entries == 0:
            raise RuntimeError(f"No se pudo parchear ninguna entrada DFS_ para {folder} en {alt_bin}")
        ram_info = ""
        budget = RAM_BUDGET_BYTES.get(chr_id)
        if budget is not None and stock_sizes:
            first_e = next((r["entry"] for r in rows if r["chr"] == chr_id and r["entry"] in stock_sizes), None)
            if first_e is not None:
                used = max(0, len(rebuilt) - stock_sizes[first_e])
                ram_info = f" | Margen RAM restante: {budget - used} / {budget} B"
        notes.append(f"{folder} (BAG1): {len(pairs)} slot(s) aplicados en {patched_entries} entry(s){ram_info}")

    alt_bin.write_bytes(bytes(payload))
    # Update manifest.toml sha256 if this is a declarative mod payload
    manifest = alt_bin.parent.parent / "manifest.toml"
    if manifest.is_file():
        import hashlib
        new_sha = hashlib.sha256(payload).hexdigest()
        exp_sha = hashlib.sha256(b"\x00" * len(payload)).hexdigest()
        mtxt = manifest.read_text(encoding="utf-8")
        new_mtxt = re.sub(
            r'(file\s*=\s*"payload/bag1_alt\.bin"\s*\r?\n\s*sha256\s*=\s*")([0-9a-fA-F]{64})("\s*\r?\n\s*expected_sha256\s*=\s*")([0-9a-fA-F]{64})(")',
            rf'\g<1>{new_sha}\g<3>{exp_sha}\g<5>',
            mtxt,
        )
        if new_mtxt != mtxt:
            manifest.write_text(new_mtxt, encoding="utf-8")
            notes.append(f"manifest.toml actualizado (sha256={new_sha[:12]})")
    notes.append(f"Archivo actualizado: {alt_bin}")
    notes.append(f"Backup creado: {backup.name}")
    return notes


def integrate_saved_sequences(
    game_exe: Path,
    saved_map: Mapping[str, list[dict]],
    request_slot: Mapping[str, int],
) -> list[str]:
    """Apply all saved sequence edits into the target game installation."""
    from tools.move_viewer.combo_view import bag2_rows

    game_dir = game_exe.parent
    if saved_assignments(saved_map, request_slot):
        # Never silently substitute installed or historical same-number motions
        # for the viewer source. Candidate rebuild integration is required here.
        raise ValueError('Explicit viewer source required; use the audited payload rebuild')
    bag1_swaps: dict[str, list[tuple[int, int]]] = {}
    bag2_swaps: dict[str, list[tuple[int, int]]] = {}

    for seq_key, steps in saved_map.items():
        parts = seq_key.split(":")
        if len(parts) < 3:
            continue
        scope, char_name = parts[0], parts[1]
        pairs: list[tuple[int, int]] = []
        if len(parts) == 3 and parts[2].startswith("L"):
            try:
                lv = int(parts[2][1:])
            except ValueError:
                continue
            orig_rows = [r for r in bag2_rows(request_slot, char_name) if r.level == lv and r.slot is not None]
            if len(orig_rows) != len(steps):
                continue
            pairs = [
                (int(r.slot), int(s["slot"]), s.get("trim"))
                for r, s in zip(orig_rows, steps)
                if int(r.slot) != int(s["slot"]) or s.get("trim")
            ]
        elif len(parts) >= 4 and parts[2] == "R":
            pairs = [
                (int(s["base_slot"]), int(s["slot"]), s.get("trim"))
                for s in steps
                if "base_slot" in s and (int(s["base_slot"]) != int(s["slot"]) or s.get("trim"))
            ]
        if not pairs:
            continue
        if scope == "bag2":
            bag2_swaps.setdefault(char_name, []).extend(pairs)
        else:
            bag1_swaps.setdefault(scope, []).extend(pairs)

    if not bag1_swaps and not bag2_swaps:
        return ["No hay cambios pendientes respecto a las secuencias por defecto."]

    results: list[str] = []
    if bag1_swaps:
        results.extend(_patch_bag1_entries(game_dir, bag1_swaps))
    if bag2_swaps:
        for char_name, pairs in bag2_swaps.items():
            results.append(
                f"{char_name} (BAG2): {len(pairs)} cambio(s) detectado(s) "
                "(usa la pestaña Moves → AssignPanel para generar su mod de disco)"
            )
    return results
