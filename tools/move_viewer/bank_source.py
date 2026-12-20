"""Source banks for the Assign panel (F3.1): a character's own bank, its BAG1-imported
variant bank and other characters' banks whose skeleton and node->track map match.

The variant comes from the accepted BAG1 payload (`inputs.bag1_alt_payload`, built by
tools/bag1import): alt_report.json rows + payload/bag1_alt.bin, where an entry starts at
`alt_off - min(alt_off)` and is a DFS container (member 0 model, member 1 motion bank; the
player-1 costume-A pack entry carries the variant's own DBI, hence its node->track map).
Compatibility itself is decided by swap_mod.incompatibilities / require_compatible.
"""
from __future__ import annotations

import hashlib
import json
import logging
import struct
from pathlib import Path

from .swap_mod import BankSource, incompatibilities, skeleton_of

logger = logging.getLogger('move_viewer.bank_source')
# alt_report.json 'chr' of the characters that have a BAG1 variant (alt_report rows, kind 0).
VARIANT_CHARACTER_ID = {'heat': 0, 'strike': 1, 'frida': 2, 'shorty': 5, 'bi_o': 9}
BAG1_VIEWER_ALIASES = {'bi_o': 'gas_o', 'robo_z_gold': 'robo_z'}
PLAYER_ONE, DBI_MAGIC = 0, b'DBI_'


def _members(container: bytes) -> list[bytes]:
    if len(container) < 8 or container[:4] != b'DFS_':
        raise ValueError('payload entry is not a DFS container')
    count = struct.unpack_from('<I', container, 4)[0]
    table_end = 8 + 8 * count
    if table_end > len(container):
        raise ValueError('truncated DFS directory')
    members = []
    for i in range(count):
        offset, size = struct.unpack_from('<II', container, 8 + 8 * i)
        if offset < table_end or offset + size > len(container):
            raise ValueError('DFS member outside payload')
        members.append(container[offset:offset + size])
    return members


def _slot_map(pack_dir: Path, dbi: bytes | None = None, costume: int = 0) -> list[int] | None:
    """Node->track map from a DBI (None when no player init writes it, see slot_map.py)."""
    from .slot_map import derive_slot_map, find_char_id
    if dbi is None:
        dbis = sorted(pack_dir.glob('*.dbi'))
        if not dbis:
            return None
        dbi = dbis[0].read_bytes()
    try:
        hits = find_char_id(dbi)
        return derive_slot_map(dbi, hits[0][0], costume=costume) if hits else None
    except (IndexError, ValueError, KeyError, struct.error) as error:
        logger.info('slot map not derivable: %s', error)
        return None


def own_source(characters_dir: Path, folder: str, costume: str = 'a', region: str = 'jp') -> BankSource | None:
    """Stock bank of `costume` ('a'/'b'), player 1 of `folder` (archive/characters/<folder>)."""
    cos = costume.strip().lower()
    if cos not in ('a', 'b'):
        raise ValueError(f'unsupported BAG2 costume: {cos!r}')
    base = characters_dir / folder
    bank = base / f'model_{cos}_p1/001.bin'
    model = base / f'model_{cos}_p1/000.bin'
    pack_dir = base / f'pack_{cos}_p1'
    if not (bank.is_file() and model.is_file() and pack_dir.is_dir()):
        return None
    slot_map = _slot_map(pack_dir, costume=0 if cos == 'a' else 1)
    tag = f'{folder} (BAG2 {region.upper()} {cos.upper()})' if (cos != 'a' or region != 'jp') else f'{folder} (BAG2)'
    return BankSource(tag, bank.read_bytes(),
                      skeleton_of(model.read_bytes(), slot_map),
                      model_data=model.read_bytes(),
                      texture_data=tuple(p.read_bytes() for p in sorted(pack_dir.glob('*.tim'))
                                         if p.stem != '000'))


def variant_source(payload_dir: Path, folder: str) -> BankSource | None:
    """BAG1 variant of `folder` (costume A, player 1) from the accepted payload, or None.

    Raises ValueError when the payload does not match its report (hash, layout).
    """
    chr_id = VARIANT_CHARACTER_ID.get(folder)
    report, blob = payload_dir / 'alt_report.json', payload_dir / 'payload/bag1_alt.bin'
    if chr_id is None or not (report.is_file() and blob.is_file()):
        return None
    data = json.loads(report.read_text(encoding='utf-8'))
    payload = blob.read_bytes()
    if hashlib.sha256(payload).hexdigest() != data['payload_sha256']:
        raise ValueError(f'{blob}: sha256 differs from alt_report.json')
    rows = data['rows']
    base = min(r['alt_off'] for r in rows)
    pack = model = None
    for row in sorted((r for r in rows if r['chr'] == chr_id and r['kind'] == PLAYER_ONE),
                      key=lambda r: r['entry']):
        offset, size = row['alt_off'] - base, row['alt_size']
        if offset < 0 or size < 0 or offset + size > len(payload):
            raise ValueError('report entry outside payload')
        entry = payload[offset:offset + size]
        members = _members(entry)
        if len(members) >= 2 and members[1][:4] == DBI_MAGIC:
            pack = pack or members
        elif len(members) >= 2:
            model = model or members
    if pack is None or model is None:
        return None
    from tools.move_viewer.retarget import PROFILES
    return BankSource(f'{folder} (variante BAG1)', model[1],
                      skeleton_of(model[0], _slot_map(Path(), pack[1])), PROFILES.get(folder),
                      model[0], tuple(member for member in pack[1:]
                                      if member[:4] == b'\x10\x00\x00\x00'))


def compatible_others(characters_dir: Path, folder: str, own: BankSource) -> list[BankSource]:
    """Other characters' own banks with no incompatibility against `own` (usually none)."""
    found = []
    for base in sorted(p for p in characters_dir.iterdir() if p.is_dir() and p.name != folder):
        model = base / 'model_a_p1/000.bin'
        if not model.is_file():
            continue
        links = skeleton_of(model.read_bytes(), None).links
        if links != own.skeleton.links:          # cheap prefilter before the slot-map emulation
            continue
        other = own_source(characters_dir, base.name)
        if other is not None and not incompatibilities(own, other):
            found.append(other)
    return found


def parse_bag1_key(folder: str, costume: str = 'a', region: str = 'usa') -> tuple[str, str, str]:
    """Parse '<slug>', '<slug>:b', '<slug>:jp_a', '<slug>:usa_b' into (bag1_slug, costume, region)."""
    raw_slug, _, suffix = folder.partition(':')
    raw_slug = raw_slug.strip().lower()
    reg = region.strip().lower()
    cos = costume.strip().lower()
    if suffix:
        suf = suffix.strip().lower()
        if '_' in suf:
            reg, _, cos = suf.partition('_')
        else:
            cos = suf
    if reg not in ('usa', 'jp'):
        raise ValueError(f'unsupported BAG1 region: {reg!r}')
    if cos not in ('a', 'b'):
        raise ValueError(f'unsupported BAG1 costume: {cos!r}')
    if not raw_slug or '/' in raw_slug or '\\' in raw_slug or '..' in raw_slug:
        raise ValueError(f'invalid BAG1 slug: {raw_slug!r}')
    slug = BAG1_VIEWER_ALIASES.get(raw_slug, raw_slug)
    return slug, cos, reg


def _bag1_variant_dir(viewer_work: Path, slug: str, cos: str, reg: str) -> Path:
    sub = cos if reg == 'usa' else f'{reg}_{cos}'
    return viewer_work / 'bag1_characters' / slug / sub


def bag1_viewer_source(viewer_work: Path, folder: str, costume: str = 'a', region: str = 'usa') -> BankSource | None:
    """Load a viewer-only BAG1->BAG2 prepared package from ``viewer_work/bag1_characters/<slug>/<variant>/``."""
    slug, cos, reg = parse_bag1_key(folder, costume, region)
    pkg_dir = _bag1_variant_dir(viewer_work, slug, cos, reg)
    meta_path = pkg_dir / 'meta.json'
    model_path = pkg_dir / 'model.bin'
    bank_path = pkg_dir / 'motions_bag2.bin'
    if not (meta_path.is_file() and model_path.is_file() and bank_path.is_file()):
        return None
    meta = json.loads(meta_path.read_text(encoding='utf-8'))
    slot_map = meta.get('slot_map')
    model_bytes = model_path.read_bytes()
    bank_bytes = bank_path.read_bytes()
    textures = tuple(
        (pkg_dir / name).read_bytes()
        for name in meta.get('texture_files', ())
        if (pkg_dir / name).is_file()
    )
    label = f"{meta.get('display_name', slug)} (BAG1 {reg.upper()} {cos.upper()})"
    return BankSource(
        label,
        bank_bytes,
        skeleton_of(model_bytes, slot_map),
        model_data=model_bytes,
        texture_data=textures,
        viewer_only=True,
    )


def bag1_viewer_fever(viewer_work: Path, folder: str, costume: str = 'a', region: str = 'usa') -> bytes | None:
    """Load the prepared BAG1 Fever choreography bank if present."""
    slug, cos, reg = parse_bag1_key(folder, costume, region)
    fp = _bag1_variant_dir(viewer_work, slug, cos, reg) / 'choreography_a.bin'
    return fp.read_bytes() if fp.is_file() else None


def bag3_viewer_source(viewer_work: Path, team: str, dancer: str) -> BankSource | None:
    """Load a viewer-only BAG3->BAG2 prepared package from ``viewer_work/bag3_characters/<team>/<dancer>/``."""
    import re
    t_clean = team.strip().lower()
    d_clean = dancer.strip().lower()
    if not (re.fullmatch(r'[a-z0-9_]+', t_clean) and re.fullmatch(r'[a-z0-9_]+', d_clean)):
        raise ValueError(f'invalid BAG3 key: {team!r}/{dancer!r}')
    pkg_dir = viewer_work / 'bag3_characters' / t_clean / d_clean
    meta_path = pkg_dir / 'meta.json'
    model_path = pkg_dir / 'model.bin'
    bank_path = pkg_dir / 'motions_bag2.bin'
    if not (meta_path.is_file() and model_path.is_file() and bank_path.is_file()):
        return None
    meta = json.loads(meta_path.read_text(encoding='utf-8'))
    slot_map = meta.get('slot_map')
    model_bytes = model_path.read_bytes()
    bank_bytes = bank_path.read_bytes()
    textures = tuple(
        (pkg_dir / name).read_bytes()
        for name in meta.get('texture_files', ())
        if (pkg_dir / name).is_file()
    )
    label = f"{meta.get('display_name', f'{t_clean}/{d_clean}')} (BAG3)"
    return BankSource(
        label,
        bank_bytes,
        skeleton_of(model_bytes, slot_map),
        model_data=model_bytes,
        texture_data=textures,
        viewer_only=True,
    )


def sources_for(characters_dir: Path, payload_dir: Path | None, folder: str) -> list[BankSource]:
    """[own, BAG1 variant if any, compatible other characters]; empty without a stock bank."""
    own = own_source(characters_dir, folder)
    if own is None:
        return []
    sources = [own]
    if payload_dir is not None:
        try:
            variant = variant_source(payload_dir, folder)
        except (OSError, ValueError, KeyError) as error:
            logger.warning('BAG1 variant of %s unavailable: %s', folder, error)
            variant = None
        if variant is not None:
            sources.append(variant)
    return sources + compatible_others(characters_dir, folder, own)
