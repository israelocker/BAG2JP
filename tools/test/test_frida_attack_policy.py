"""Regression for the Frida policy's single-launch BAG2 adaptation."""
from pathlib import Path
import sys
import unittest
from copy import deepcopy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bag1import'))
from animlib import anim_list, info
from anim_remap_profile import build, load


class FridaAttackPolicyTests(unittest.TestCase):
    def test_invalid_target_cannot_be_silently_ignored(self) -> None:
        """Out-of-bank and reserved overrides must fail before building."""
        for target in (101, 1, 97):
            with self.subTest(target=target):
                policy = deepcopy(load('frida'))
                policy['roles'][0]['target'] = target
                with self.assertRaisesRegex(ValueError, 'target'):
                    build([], policy)

    def test_attack_has_one_launch_at_original_first_event_frame(self) -> None:
        """Adding a guessed launch frame must not duplicate the preserved event."""
        from tools.workflow.project_config import load_config
        config = load_config(repo_root=Path(__file__).resolve().parents[2])
        source = config.values['paths.work_root'] / 'character_inventory/frida/001.bin'
        if not source.is_file():
            self.skipTest('local Frida inventory unavailable')
        animations = anim_list(source.read_bytes())
        original = [event for event in info(animations[63])[1] if event[0] == 16]
        self.assertTrue(original)
        data, _, missing = build(animations, load('frida'))
        self.assertEqual(missing, [])
        actual = [event for event in info(anim_list(data)[74])[1] if event[0] == 16]
        self.assertEqual(actual, [(16, original[0][1], 0)])
