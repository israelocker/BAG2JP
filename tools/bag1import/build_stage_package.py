"""Build an experimental stage DFS from audited profile data; never deploy it."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from animlib import dfs_entries
import model_bag1_to_bag2 as model
import stage_geometry
import port_bag1_stage as stage
from rebuild_dfs_members import build_container
import tim_retarget as tim

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.workflow.project_config import ConfigError, ProjectConfig, load_config, require_paths  # noqa: E402
from character_workflow import resolve_declared_input  # noqa: E402


def package_paths(root, profile, config):
    """Resolve declared package locations; the host work root comes from configuration."""
    root = Path(root)
    declared = profile['package']
    return {key: resolve_declared_input(root, config, declared[key])
            for key in ('source', 'common', 'exe', 'stock')}


def main_exe_path(root, config):
    """Resolve the BAG2 main executable body that stage call mapping consults."""
    main_exe, = require_paths(config, ("inputs.bag2_main_exe",))
    return main_exe


def destination_layout(package: dict, member_count: int) -> dict[str, int | None]:
    """Validate profile-owned native member ordinals against audited layouts.

    An absent ``destination_layout`` preserves the historical nine-texture
    layout. Explicit layouts must supply every field and match stock count;
    counts alone never opt a profile into a different native loader contract.
    """
    fields = ('member_count', 'texture_start', 'texture_count', 'model_index',
              'camera_index', 'animation_list_index')
    # Legacy builder contracts, plus JP stage index 2 (199_sushi_planet):
    # 8003398C starts at member 2; six descriptors return model ordinal 8.
    # See _work/frida/phase5/texture-loader-contract.md (static evidence only).
    audited = ((13, 2, 9, 11, 12, None), (14, 2, 9, 11, 12, 13),
               (11, 2, 6, 8, 9, 10), (12, 2, 8, 10, 11, None),
               (17, 2, 13, 15, 16, None))
    if 'destination_layout' not in package:
        if member_count not in (13, 14):
            raise ValueError(f'Expected audited 13 or 14-member destination stage, got {member_count}')
        return dict(zip(fields, audited[member_count - 13]))
    declared = package['destination_layout']
    if not isinstance(declared, dict) or set(declared) != set(fields):
        raise ValueError('Explicit destination layout must declare all audited ordinal fields')
    values = tuple(declared[key] for key in fields)
    expanded_match = (values == (17, 2, 13, 15, 16, None) and member_count == 12)
    if (any(type(value) is not int for value in values[:-1]) or
            (values[-1] is not None and type(values[-1]) is not int) or
            values not in audited or
            (declared['member_count'] != member_count and not expanded_match)):
        raise ValueError('Explicit destination layout is unaudited or inconsistent with stock members')
    return dict(declared)


def validate_references(unknown: list[tuple[str, str, str]]) -> None:
    """Reject unresolved relocation evidence before packaging a candidate."""
    for kind in ('call', 'global'):
        unresolved = [item for item in unknown if item[0] == kind]
        if unresolved:
            raise ValueError(f'Unmapped stage {kind}s: {unresolved}')


def build_from_project(root, name, *, config: ProjectConfig | None = None):
    root = Path(root)
    config = config if config is not None else load_config(repo_root=root)
    if config.repo_root != root.resolve():
        raise ConfigError('Stage package configuration belongs to a different project')
    profile = stage.load_profile(name)
    package = profile['package']
    paths = package_paths(root, profile, config)
    source = dfs_entries(paths['source'].read_bytes())
    common = dfs_entries(paths['common'].read_bytes())
    stock = sorted(path for path in paths['stock'].glob('[0-9][0-9][0-9].*')
                    if path.suffix in {'.dbi', '.sedt', '.tim', '.bin'})
    if [int(path.stem) for path in stock] != list(range(len(stock))):
        raise ValueError('Stock stage member ordinals must be unique and contiguous from zero')
    members = [path.read_bytes() for path in stock]
    stock_count = len(members)
    layout = destination_layout(package, stock_count)
    stock_model_index = (stock_count - 1) if layout['animation_list_index'] is None else (stock_count - 2)
    stock_model_index -= 1
    model_index = layout['model_index']
    camera_index = layout['camera_index']
    chart = stage.bag1_chart(paths['exe'].read_bytes(),
                            profile.get('chart_id', profile['stage_id']),
                            table=package['chart_table'], header=0x800)
    members[0], stats, _, unknown = stage.build(source[0], members[0], chart, profile,
        main_exe=main_exe_path(root, config).read_bytes())
    validate_references(unknown)
    if package.get('native_sfx_bank0'):
        import preserve_announcer as pa
        native_banks = pa.banks(source[1])
        stock_banks = pa.banks(members[1])
        members[1] = pa.pack_banks([native_banks[0]] + stock_banks[1:])
    textures = [source[index] for index in package['texture_entries']]
    for item in package['common_textures']:
        flags, clut, image = tim.parse(common[item['entry']])
        if 'image_xy' in item:
            image = dict(image, x=item['image_xy'][0], y=item['image_xy'][1])
        clut = dict(clut, x=item['clut_xy'][0], y=item['clut_xy'][1])
        textures.append(tim.build(flags, clut, image))
    if len(textures) > layout['texture_count']:
        raise ValueError('Too many textures for destination descriptors')
    padding = package.get('padding_texture_entry')
    if padding is not None:
        textures += [source[padding]] * (layout['texture_count'] - len(textures))
    if len(textures) != layout['texture_count']:
        raise ValueError('Insufficient textures for destination descriptors without padding')
    members[layout['texture_start']:stock_model_index] = textures
    scale = tuple(package['model_scale']) if package.get('model_scale') else None
    flatten_type2 = bool(package.get('flatten_type2', False))
    members[model_index], model_stats, tail = model.convert(source[package['model_entry']],
                                                  scale=scale,
                                                  flatten_type2=flatten_type2)
    members[model_index] = stage_geometry.subdivide_ft4_meshes(members[model_index], package.get('ft4_subdivisions', []))
    if tail or model.check_bag2(members[model_index]):
        raise ValueError('Converted model failed structural validation')
    camera = source[package['camera_entry']]
    if camera[-4:] != bytes(4) or struct.unpack_from('<I', camera)[0] + 8 != len(camera):
        raise ValueError('Expected one native intro camera track')
    cam_speed = float(package.get('camera_speed', 1.0))
    if cam_speed != 1.0:
        c_track_len, c_flags_keys = struct.unpack_from('<II', camera, 0)
        c_flags = c_flags_keys >> 16
        c_nkeys = c_flags_keys & 0xFFFF
        c_keys = [struct.unpack_from('<6h', camera, 8 + i * 12) for i in range(c_nkeys)]
        # Target total frames matching stock track 0 (e.g. 165 frames for stage 197)
        first_stock_track = struct.unpack_from('<I', members[camera_index])[0]
        s_flags_keys = struct.unpack_from('<I', members[camera_index], 4)[0]
        s_target_keys = s_flags_keys & 0xFFFF
        resampled_keys = []
        for out_f in range(s_target_keys):
            in_pos = out_f * cam_speed
            if in_pos >= c_nkeys - 1:
                resampled_keys.append(c_keys[-1])
            else:
                i0 = int(in_pos)
                i1 = min(i0 + 1, c_nkeys - 1)
                frac = in_pos - i0
                k0 = c_keys[i0]
                k1 = c_keys[i1]
                resampled_keys.append(tuple(int(round(k0[c] + (k1[c] - k0[c]) * frac)) for c in range(6)))
        new_track_len = 4 + len(resampled_keys) * 12
        new_cam = struct.pack('<II', new_track_len, (c_flags << 16) | len(resampled_keys))
        for rk in resampled_keys:
            new_cam += struct.pack('<6h', *rk)
        new_cam += bytes(4)
        camera = new_cam
    cam_scale = float(package.get('camera_scale', 1.0))
    if cam_scale != 1.0:
        # Keys are s16 eye xyz + target xyz: scale the eye-target distance, keep the target.
        c_track_len, c_flags_keys = struct.unpack_from('<II', camera, 0)
        c_nkeys = c_flags_keys & 0xFFFF
        if c_track_len != 4 + c_nkeys * 12:
            raise ValueError('camera_scale expects 12-byte eye/target keys')
        body = bytearray()
        for i in range(c_nkeys):
            k = struct.unpack_from('<6h', camera, 8 + i * 12)
            eye = [int(round(k[3 + c] + (k[c] - k[3 + c]) * cam_scale)) for c in range(3)]
            if any(not -0x8000 <= v <= 0x7FFF for v in eye):
                raise ValueError(f'camera_scale {cam_scale} overflows s16 at key {i}: {eye}')
            body += struct.pack('<6h', *eye, k[3], k[4], k[5])
        camera = struct.pack('<II', c_track_len, c_flags_keys) + body + bytes(4)
    first_stock_track = struct.unpack_from('<I', members[camera_index])[0]
    members[camera_index] = camera[:-4] + members[camera_index][4 + first_stock_track:]
    if package.get('empty_animation_list') and layout['animation_list_index'] is not None:
        members[layout['animation_list_index']] = bytes(4)
    result = build_container(members)
    if dfs_entries(result) != members:
        raise ValueError('Stage container round-trip failed')
    return result, {'profile': name, 'sha256': hashlib.sha256(result).hexdigest(),
                    'bytes': len(result), 'unmapped_calls': unknown, 'relocations': stats,
                    'model': model_stats, 'experimental': True,
                    'limitations': ['stock stage sound bank', 'empty animation list',
                                    'atlas placement requires live verification']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--local-config', type=Path)
    parser.add_argument('--profile', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    config = load_config(repo_root=args.project, local_config=args.local_config)
    data, report = build_from_project(args.project, args.profile, config=config)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    args.output.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
