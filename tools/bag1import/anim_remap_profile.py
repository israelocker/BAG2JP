"""Rebuild a BAG1 character's BAG2 model animation list (101 slots) from its profile policy.

Profile-driven form of anim_remap_gaso.py: same shared grid (B2_ROWS, B2_ALT, B1_PATHS, ROLES)
and builder; character id and BAG1 cue base come from profiles/<character>-animation-policy.json.
usage: anim_remap_profile.py [--allow-proposed] <character> <bag1_001.bin> <out_model_001.bin>
"""
import logging
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anim_remap_gaso as shared
from animation_policy import load_policy
from animlib import anim_list

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ACCEPTED_POLICY_STATUSES = {"accepted_local", "verified"}
MODEL_SLOT_COUNT = 101  # Native BAG2 model-bank layout; slots 1/97 are empty.
RESERVED_MODEL_SLOTS = frozenset((1, 97))


def load(character: str) -> dict:
    path = Path(__file__).resolve().parent / "profiles" / f"{character}-animation-policy.json"
    return load_policy(path, PROJECT_ROOT)


def build(b1_anims: list[bytes], policy: dict) -> tuple[bytes, dict[int, int], list[int]]:
    """Shared builder with the profile's character id and source cue base."""
    for rule in policy['roles']:
        target = rule['target']
        if not 0 <= target < MODEL_SLOT_COUNT or target in RESERVED_MODEL_SLOTS:
            raise ValueError(f'Invalid model animation target: {target}')
    saved = shared.CHAR_ID, shared.SOURCE_CUE_BASE
    shared.CHAR_ID = policy["target_character_id"]
    shared.SOURCE_CUE_BASE = policy["source_cue_base"]
    try:
        return shared.build(b1_anims, policy)
    finally:
        shared.CHAR_ID, shared.SOURCE_CUE_BASE = saved


def main() -> int:
    allow_proposed = "--allow-proposed" in sys.argv[1:]
    args = [arg for arg in sys.argv[1:] if arg != "--allow-proposed"]
    if len(args) != 3:
        logging.error(__doc__)
        return 1
    policy = load(args[0])
    if policy.get("status") not in ACCEPTED_POLICY_STATUSES and not allow_proposed:
        logging.error("%s animation policy is not accepted; semantic audit is required", args[0])
        return 2
    b1_anims = anim_list(Path(args[1]).read_bytes())
    data, used, missing = build(b1_anims, policy)
    if missing:
        raise ValueError(f"Unmapped {args[0]} animation slots: {missing}")
    dst = Path(args[2])
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    print(f"Generated {len(data)} bytes ({len(used)} active slots, {len(b1_anims)} source anims) -> {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
