"""Build the candidate DFS containers of one profile-driven BAG1 import (Frida replacing Comet).

Generalises build_gaso_assets.py without touching it. Every character fact (target slot,
entry numbers, stock member layout, HUD label, voice base, announcer cues, DBI contract)
comes from the profile; host locations come from the shared configuration.

Per region the output directory receives:
  entry_{57,58,129,130}_pack_{a,b}_{p1,p2}.dfs   pack: [portrait] DBI body1 body2 extra voice VS
  entry_{93,94,165,166}_model_{a,b}_{p1,p2}.dfs  model + rebased motion bank
  entry_21_choreography_a.dfs                    solo fever (member 1 stays stock)
  manifest.json                                  size and sha256 of every built container

Seams (all existing, shared helpers):
  - DBI: stock target DBI + hash-bound word contract derived from the profile's patch spec
    (dbi_word_contract.apply_word_contract)
  - models: model_bag1_to_bag2.convert, checked with check_bag2
  - body textures: tim_retarget.retarget; HUD name: paste_native_glyphs (native BAG2 glyphs)
  - voice: rebase_cues.rebase_sedt + name clip (preserve_announcer) + vab_budget.fit_voice_budget
  - animation cue events: rebase_motion_bank (rebase_cues.rebase_events on every animation)
  - containers: rebuild_dfs_members.build_container

Usage:
    py -3.13 tools/bag1import/build_character_assets.py --profile tools/bag1import/profiles/frida.json \
        --region usa|jp [--out-dir DIR] [--local-config TOML]
"""
import argparse
import hashlib
import json
import struct
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/bag1import"))
sys.path.insert(0, str(ROOT))

from tools.workflow.project_config import ConfigError, ProjectConfig, load_config, require_paths

from anim_remap import EMPTY, fix_events
from animlib import anim_list, info
from dbi_word_contract import DBI_HEADER_BYTES, WORD_BYTES, apply_word_contract
from model_bag1_to_bag2 import check_bag2, convert, pad_colombo_24_to_26
from preserve_announcer import append_cue, cue_record, rename_cue, replace_cue
from rebase_cues import rebase_events, rebase_sedt
from rebuild_dfs_members import build_container, read_members
from tim_retarget import build as build_tim, paste_native_glyphs, parse as parse_tim, retarget
from vab_budget import Vab, fit_voice_budget

COSTUMES = ("a", "b")
SIDES = ("p1", "p2")
PROFILE_KEYS = ("character", "source_layout", "target_entries", "stock_target", "source_members",
                "dbi_patch_spec", "hud_name", "voice_bank", "announcer", "fever")


def _hex(value) -> int:
    return value if isinstance(value, int) else int(value, 16)


# --------------------------------------------------------------------------- DBI

def _assemble_init(stores: list, length: int) -> bytes:
    """Costume-independent init: `addiu v0,zero,val ; sb v0,off(a0)` per store, then `jr ra`."""
    out = b""
    for offset, value in stores:
        out += struct.pack("<I", 0x24020000 | value)
        out += struct.pack("<I", 0xA0820000 | _hex(offset))
    out += struct.pack("<II", 0x03E00008, 0)
    if len(out) > length:
        raise ValueError("Init routine does not fit its replaced slot")
    return out + b"\0" * (length - len(out))


def dbi_contract(spec: dict, variant: str, original: bytes) -> dict:
    """Express one variant of the patch spec as a dbi_word_contract (code-relative words)."""
    entry = spec["variants"][variant]
    if hashlib.sha256(original).hexdigest() != entry["sha256"]:
        raise ValueError(f"Stock DBI for {variant} does not match the patch spec hash")
    patches = []
    for patch in entry["patches"]:
        position = _hex(patch["off"])
        if patch["kind"] == "replace_routine":
            length = patch["len"]
            old = original[position:position + length]
            if hashlib.sha256(old).hexdigest() != patch["orig_sha256"]:
                raise ValueError(f"Routine at {patch['off']} is not the recorded original")
            new = _assemble_init(spec["desired"]["init_map_stores"], length)
            words = [(position + i, *struct.unpack_from("<II", old[i:i + 4] + new[i:i + 4]))
                     for i in range(0, length, WORD_BYTES)]
        elif patch["kind"] == "word":
            words = [(position, _hex(patch["orig"]), _hex(patch["new"]))]
        else:
            raise ValueError(f"Unknown DBI patch kind {patch['kind']!r}")
        patches += [(at - DBI_HEADER_BYTES, old, new) for at, old, new in words if old != new]
    return {
        "source_sha256": [entry["sha256"]],
        "word_guards": {f"{offset:#x}": f"{old:#010x}" for offset, old, _ in patches},
        "patches": [{"offset": offset, "expected": f"{old:#010x}", "replacement": f"{new:#010x}"}
                    for offset, old, new in patches],
    }


def patch_dbi(spec: dict, variant: str, original: bytes) -> bytes:
    """Return the patched DBI for `variant` (a_p1, a_p2, b_p1, b_p2); words are checked first."""
    return apply_word_contract(original, dbi_contract(spec, variant, original))


# --------------------------------------------------------------------------- animation events

def rebase_motion_bank(bank: bytes, old: int, new: int, count: int) -> tuple[bytes, int]:
    """Move sound-cue events old..old+count-1 of every animation to `new`; returns (bank, moved)."""
    out = bytearray(bank)
    moved = 0
    position = 0
    while position + 4 <= len(out):
        size = struct.unpack_from("<I", out, position)[0]
        if size == 0:
            break
        data = bytes(out[position + 4:position + 4 + size])
        if size >= 8:
            moved += sum(1 for kind, _, value in info(data)[1]
                         if kind in (2, 3) and old <= value < old + count)
            rebased = rebase_events(data, old, new, count)
            assert len(rebased) == len(data)
            out[position + 4:position + 4 + size] = rebased
        position += 4 + size
    return bytes(out), moved


# --------------------------------------------------------------------------- HUD

def derive_glyph(source: bytes, rect: tuple[int, int, int, int], derived: dict) -> bytes:
    """Return a copy of a native glyph TIM with a derived edit (experimental glyphs only)."""
    if derived.get("kind") != "copy_row":
        raise ValueError(f"Unknown glyph derivation {derived.get('kind')!r}")
    flags, clut, image = parse_tim(source)
    if flags != 8:
        raise ValueError("Glyph derivation requires a 4bpp TIM")
    data = bytearray(image["data"])
    row_bytes = image["w"] * 2
    x0, y0, x1, _ = rect
    src_row, dst_row = y0 + derived["from_row"], y0 + derived["to_row"]
    for x in range(x0, x1):
        nibble = (data[src_row * row_bytes + x // 2] >> (4 * (x & 1))) & 0xF
        index = dst_row * row_bytes + x // 2
        shift = 4 * (x & 1)
        data[index] = (data[index] & ~(0xF << shift)) | (nibble << shift)
    return build_tim(flags, clut, dict(image, data=bytes(data)))


def build_hud_texture(label: dict, region: str, source: bytes, reference: bytes) -> bytes:
    """Place native BAG2 glyphs inside the BAG1 name artwork area of the retargeted body2 TIM."""
    glyphs = label["glyphs"]
    if "".join(glyph["character"] for glyph in glyphs) != label["text"]:
        raise ValueError("HUD glyph sequence does not match label text")
    target = tuple(label["target_rect"])
    area = label["source_rect"][region]
    if not (area[0] <= target[0] < target[2] <= area[2] and area[1] <= target[1] < target[3] <= area[3]):
        raise ValueError("HUD label must remain inside native name artwork")
    pieces = []
    for glyph in glyphs:
        rect = tuple(glyph["rect"])
        tim = (ROOT / glyph["source"]).read_bytes()
        if "derived" in glyph:
            tim = derive_glyph(tim, rect, glyph["derived"])
        pieces.append((tim, rect))
    return paste_native_glyphs(retarget(source, reference), pieces, target,
                               [glyph.get("spacing_after", 0) for glyph in glyphs])


# --------------------------------------------------------------------------- stock / sources

def read_stock_members(directory: Path) -> list[bytes]:
    """Stock archive members in container order (names come from _container.json)."""
    names = [item["name"] for item in json.loads((directory / "_container.json").read_text())["entries"]]
    return [(directory / name).read_bytes() for name in names]


def _guard_output(out_dir: Path, config: ProjectConfig, protected: Sequence[Path]) -> None:
    """Reject an output directory that collides with inputs, the stable install or configuration."""
    forbidden = [*protected, config.values.get("paths.stable_install"), ROOT / "config"]
    out = out_dir.resolve()
    for base in forbidden:
        if base is None:
            continue
        base = Path(base).resolve()
        if out == base or out.is_relative_to(base):
            raise ConfigError(f"Output collides with a protected location: {out_dir} under {base}")


def write_entry(out_dir: Path, name: str, members: list[bytes], manifest: dict) -> None:
    data = build_container(members)
    (out_dir / name).write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    manifest[name] = {"bytes": len(data), "sha256": digest, "members": [len(m) for m in members]}
    print(f"Built {name}: {len(data)} bytes, sha {digest[:12]}")


def load_profile(path: Path) -> dict:
    profile = json.loads(path.read_text(encoding="utf-8"))
    missing = [key for key in PROFILE_KEYS if key not in profile]
    if missing:
        raise ConfigError(f"Profile {path} lacks build fields: {', '.join(missing)}")
    return profile


# --------------------------------------------------------------------------- voice

def build_voice(profile: dict, source_voice: bytes, stock_voice: bytes, names: bytes) -> tuple[bytes, int]:
    """Rebased source voice bank plus the name clip, fitted to the stock voice budget."""
    bank = profile["voice_bank"]
    rebased, moved = rebase_sedt(source_voice, _hex(bank["source_cue_base"]), _hex(bank["rebased_cue_base"]))
    if moved != bank["cue_count"]:
        raise ValueError(f"Expected {bank['cue_count']} cues rebased, got {moved}")
    if profile["announcer"].get("keep_stock"):
        return fit_voice_budget(rebased, [], bank["max_body_bytes"])
    merged = rebased
    for target, source in profile["announcer"]["voice_cues"].items():
        target, source = _hex(target), _hex(source)
        clip = rename_cue(names, source, target, cue_record(stock_voice, target))
        merged = append_cue(merged, clip, target)
    return fit_voice_budget(merged, [], bank["max_body_bytes"])


def build_vs_bank(profile: dict, side: str, stock_bank: bytes, names: bytes) -> tuple[bytes, int]:
    """Stock VS bank with the target's name cues replaced; stock samples stay exact, stock body size."""
    if profile["announcer"].get("keep_stock"):
        return stock_bank, 128
    bank = stock_bank
    for target, source in profile["announcer"]["vs_cues"][side].items():
        bank = replace_cue(bank, _hex(target), names, _hex(source))
    stock = Vab(stock_bank)
    return fit_voice_budget(bank, stock.samples, stock.body_bytes())


# --------------------------------------------------------------------------- build

def build(profile_path: Path, region: str, out_dir: Path | None = None, *,
          config: ProjectConfig | None = None) -> dict:
    """Build every candidate container of the profile for `region`; returns the manifest."""
    if region not in ("usa", "jp"):
        raise ConfigError(f"Unsupported source region: {region}")
    config = load_config() if config is None else config
    profile = load_profile(profile_path)
    name = profile["character"]
    motions_path, extraction = require_paths(config, (f"inputs.{name}_motions", f"inputs.bag1_{region}_extraction"))
    announcer = profile["announcer"]
    names_root, = require_paths(config, (f"inputs.bag1_{announcer['source_region']}_extraction",))
    out_dir = Path(out_dir) if out_dir else config.values[f"paths.{name}_out_{region}"]
    stock_dir = ROOT / profile["stock_target"]["directory"]
    for label, path in (("motions file", motions_path), ("stock directory", stock_dir)):
        if not (path.is_file() if label == "motions file" else path.is_dir()):
            raise ConfigError(f"{name} {label} is missing: {path}")
    for root in (extraction, names_root):
        if not root.is_dir():
            raise ConfigError(f"{name} extraction root is not a directory: {root}")
    _guard_output(out_dir, config, [extraction, names_root, stock_dir, motions_path.parent])
    out_dir.mkdir(parents=True, exist_ok=True)

    layout, src, stock_layout = profile["source_layout"], profile["source_members"], profile["stock_target"]["pack_members"]
    spec = json.loads((ROOT / profile["dbi_patch_spec"]).read_text(encoding="utf-8"))
    entries = profile["target_entries"]
    manifest: dict = {}

    def read_pack(root: Path, costume: str, file_name: str) -> list[bytes]:
        directory = layout["regions"][root_region[root]]["pack_directories"][f"costume_{costume}"]
        return read_members((root / directory / file_name).read_bytes())[0]

    root_region = {extraction: region, names_root: announcer["source_region"]}
    names = read_pack(names_root, "a", src["packs"]["a_p1"])[src["announcer"]]
    pack_numbers = {("a", "p1"): entries["packs_a"][0], ("a", "p2"): entries["packs_a"][1],
                    ("b", "p1"): entries["packs_b"][0], ("b", "p2"): entries["packs_b"][1]}
    for (costume, side), entry in pack_numbers.items():
        key = f"{costume}_{side}"
        stock = read_stock_members(stock_dir / f"pack_{key}")
        slot = stock_layout[side]
        if len(stock) != len(slot):
            raise ValueError(f"Stock pack_{key} has {len(stock)} members, profile expects {len(slot)}")
        source = read_pack(extraction, costume, src["packs"][key])
        dbi = patch_dbi(spec, key, stock[slot["dbi"]])
        body1 = retarget(source[src["body1"]], stock[slot["body1"]])
        if profile["hud_name"].get("keep_stock_hud"):
            body2 = retarget(source[src["body2"]], stock[slot["body2"]])
            # Preserve stock BAG2 HUD name strip (SHORTY/COLUMBO at x=0..116, y=114..134, 4bpp = 58 B/row)
            def _pix_off(tim_b: bytes) -> tuple[int, int, int]:
                o = 8 + (struct.unpack_from("<I", tim_b, 8)[0] if (struct.unpack_from("<I", tim_b, 4)[0] & 8) else 0)
                _, _, _, pw, ph = struct.unpack_from("<IHHHH", tim_b, o)
                return o + 12, pw * 2, ph
            st_o, st_s, st_h = _pix_off(stock[slot["body2"]])
            b2_o, b2_s, b2_h = _pix_off(body2)
            b2_ba = bytearray(body2)
            for y in range(114, min(134, st_h, b2_h)):
                b2_ba[b2_o + y * b2_s : b2_o + y * b2_s + 58] = stock[slot["body2"]][st_o + y * st_s : st_o + y * st_s + 58]
            # Preserve BAG1 source CLUT Y (e.g. 496) so body2 never overwrites body1's CLUT at 480
            src_cy = struct.unpack_from("<H", source[src["body2"]], 14)[0]
            struct.pack_into("<H", b2_ba, 14, src_cy)
            body2 = bytes(b2_ba)
        else:
            body2 = build_hud_texture(profile["hud_name"], region, source[src["body2"]], stock[slot["body2"]])
        voice, voice_units = build_voice(profile, source[src["voice"]], stock[slot["voice"]], names)
        vs, vs_units = build_vs_bank(profile, side, stock[slot["vs"]], names)
        print(f"[{region}] {key}: voice body {Vab(voice).body_bytes()}/{profile['voice_bank']['max_body_bytes']} "
              f"(resample {voice_units}/128), VS body {Vab(vs).body_bytes()}/{Vab(stock[slot['vs']]).body_bytes()} "
              f"(resample {vs_units}/128)")
        by_name = {"portrait": stock[slot["portrait"]] if "portrait" in slot else None,
                   "dbi": dbi, "body1": body1, "body2": body2,
                   "extra": stock[slot["extra"]] if "extra" in slot else None,
                   "voice": voice, "vs": vs}
        members = [by_name[role] for role, _ in sorted(slot.items(), key=lambda item: item[1])]
        write_entry(out_dir, f"entry_{entry}_pack_{key}.dfs", members, manifest)

    model_sources = {}
    for costume in COSTUMES:
        file_name = src["models"][costume]
        directory = layout[f"costume_{costume}"]["model_directory"]
        members = read_members((extraction / directory / file_name).read_bytes())[0]
        model_sources[costume] = members
        data, stats, _ = convert(members[src["model_member"]])
        if check_bag2(data) != 0:
            raise ValueError(f"Model {costume} layout check failed")
        print(f"[{region}] Model {costume.upper()} converted: {len(data)} bytes, stats {stats}")
        model_sources[costume] = (members, data)

    bank = profile["voice_bank"]
    motions, moved = rebase_motion_bank(motions_path.read_bytes(), _hex(bank["source_cue_base"]),
                                        _hex(bank["rebased_cue_base"]), bank["animation_event_count"])
    print(f"[{region}] Motion bank: {moved} cue events rebased to {bank['rebased_cue_base']}")
    model_numbers = {("a", "p1"): entries["models_a"][0], ("a", "p2"): entries["models_a"][1],
                     ("b", "p1"): entries["models_b"][0], ("b", "p2"): entries["models_b"][1]}
    for (costume, side), entry in model_numbers.items():
        stock_model = read_stock_members(stock_dir / f"model_{costume}_{side}")
        extra_members = list(stock_model[2:]) if len(stock_model) > 2 else []
        if "companion_member" in src and src.get("companion_target_bones") == 26 and len(extra_members) >= 1:
            comp_raw = model_sources[costume][0][src["companion_member"]]
            comp_conv, _, comp_tail = convert(comp_raw)
            if comp_tail != 0 or check_bag2(comp_conv) != 0:
                raise ValueError(f"Companion model {costume} conversion check failed")
            extra_members[0] = pad_colombo_24_to_26(comp_conv)
        write_entry(out_dir, f"entry_{entry}_model_{costume}_{side}.dfs",
                    [model_sources[costume][1], motions, *extra_members], manifest)

    # Solo fever: the profile's BAG1 fever animations; member 1 (choreography data) stays stock.
    stock_fever = read_stock_members(stock_dir / "choreography_a")
    slots = len(anim_list(stock_fever[0]))
    fever_sources = profile["fever"]["sources"]
    if slots < len(fever_sources):
        raise ValueError(f"Stock fever list has {slots} slots, need {len(fever_sources)}")
    source_anims = anim_list(model_sources["a"][0][src["animation_member"]])
    fever = [rebase_events(fix_events(source_anims[index]), _hex(bank["source_cue_base"]),
                           _hex(bank["rebased_cue_base"]), bank["animation_event_count"])
             for index in fever_sources]
    fever += [EMPTY] * (slots - len(fever))
    fever_list = b"".join(struct.pack("<I", len(anim)) + anim for anim in fever) + b"\0" * 4
    write_entry(out_dir, f"entry_{entries['fever_choreography'][0]}_choreography_a.dfs",
                [fever_list, stock_fever[profile["fever"]["solo_member_kept_stock"]]], manifest)

    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"All {len(manifest)} {name} {region} candidate DFS containers built in {out_dir}.")
    return manifest


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--region", choices=("usa", "jp"), required=True)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--local-config", type=Path)
    args = parser.parse_args(argv)
    try:
        build(args.profile, args.region, args.out_dir, config=load_config(local_config=args.local_config))
    except (ConfigError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
