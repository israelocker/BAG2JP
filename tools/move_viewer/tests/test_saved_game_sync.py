"""The saved viewer's source, not a same-number installed motion, is authoritative."""
from __future__ import annotations

import unittest
from pathlib import Path

from tools.move_viewer import integrate_game as integration
from tools.move_viewer.swap_mod import BankSource, Skeleton


class SavedGameSyncTest(unittest.TestCase):
    def setUp(self) -> None:
        self.saved = {
            'bi_o:GAS-O:L0': [{'slot': 2}, {'slot': 7}, {'slot': 13}, {'slot': 49}],
            'heat:HEAT:R:Pose': [{'slot': 67, 'base_slot': 67},
                                {'slot': 53, 'base_slot': 68, 'trim': [9, 64, True]}],
        }

    def test_saved_self_assignment_is_authoritative(self) -> None:
        self.assertTrue(hasattr(integration, 'saved_assignments'),
                        'missing explicit saved-source assignment resolver')
        assignments = integration.saved_assignments({'heat:HEAT:R:Pose': self.saved['heat:HEAT:R:Pose']}, {})
        self.assertIn((67, 67, None), assignments['heat'])

    def test_level_targets_use_request_table_not_saved_orig_slot(self) -> None:
        self.assertTrue(hasattr(integration, 'saved_assignments'))
        from tools.move_viewer.combo_view import level_requests
        requests = level_requests()[0]
        slots = dict(zip(map(str, requests), (6, 11, 21, 53)))
        assignments = integration.saved_assignments({'bi_o:GAS-O:L0': self.saved['bi_o:GAS-O:L0']}, slots)
        self.assertEqual(assignments['bi_o'], [(6, 2, None), (11, 7, None),
                                               (21, 13, None), (53, 49, None)])

    def test_conflicting_saved_targets_fail(self) -> None:
        self.assertTrue(hasattr(integration, 'saved_assignments'))
        saved = {'heat:HEAT:R:Pose': [{'slot': 53, 'base_slot': 68}],
                 'heat:HEAT:R:Other': [{'slot': 54, 'base_slot': 68}]}
        with self.assertRaisesRegex(ValueError, 'conflict'):
            integration.saved_assignments(saved, {})

    def test_missing_level_mapping_fails_not_silently_skips(self) -> None:
        self.assertTrue(hasattr(integration, 'saved_assignments'))
        with self.assertRaises(ValueError):
            integration.saved_assignments({'bi_o:GAS-O:L0': self.saved['bi_o:GAS-O:L0']}, {})

    def test_source_bytes_replace_target_and_preserve_tail(self) -> None:
        self.assertTrue(hasattr(integration, 'synchronize_bank'))
        source = BankSource('viewer', integration._pack_anim_bank([b'VIEW0', b'VIEW1']),
                            Skeleton((), ()))
        installed = integration._pack_anim_bank([b'OLD0', b'OLD1', b'KEEP']) + b'\0\0\0\0TAIL'
        result = integration.synchronize_bank(installed, source, [(0, 1, None), (1, 0, None)])
        self.assertEqual(result, integration._pack_anim_bank([b'VIEW1', b'VIEW0', b'KEEP'])
                         + b'\0\0\0\0TAIL')
        self.assertEqual(integration.synchronize_bank(result, source, [(0, 1, None), (1, 0, None)]), result)

    def test_unresolved_retarget_refuses_raw_motion_copy(self) -> None:
        source = BankSource('retargeted viewer', integration._pack_anim_bank([b'RAW']),
                            Skeleton((), ()), retarget=object())
        with self.assertRaisesRegex(ValueError, 'retarget'):
            integration.synchronize_bank(source.bank, source, [(0, 0, None)])

    def test_invalid_source_slot_refuses(self) -> None:
        self.assertTrue(hasattr(integration, 'synchronize_bank'))
        source = BankSource('viewer', integration._pack_anim_bank([b'VIEW']), Skeleton((), ()))
        with self.assertRaises(ValueError):
            integration.synchronize_bank(source.bank, source, [(0, 7, None)])

    def test_container_preserves_model_accessory_and_untouched_motion(self) -> None:
        bank = integration._pack_anim_bank([b'OLD', b'KEEP']) + b'\0\0\0\0TAIL'
        source = BankSource('viewer', integration._pack_anim_bank([b'NEW']), Skeleton((), ()))
        container = integration._pack_dfs([b'MODEL', bank, b'ACCESSORY'])
        result = integration.synchronize_container(container, source, [(0, 0, None)])
        members = integration._parse_dfs(result)
        self.assertEqual(members[0], b'MODEL')
        self.assertEqual(members[2], b'ACCESSORY')
        self.assertEqual(members[1], integration._pack_anim_bank([b'NEW', b'KEEP']) + b'\0\0\0\0TAIL')

    def test_container_failure_leaves_input_unchanged(self) -> None:
        source = BankSource('viewer', integration._pack_anim_bank([b'NEW']), Skeleton((), ()))
        container = integration._pack_dfs([b'MODEL', source.bank])
        original = bytes(container)
        with self.assertRaises(ValueError):
            integration.synchronize_container(container, source, [(0, 99, None)])
        self.assertEqual(container, original)

    def test_saved_bag1_integration_requires_explicit_viewer_source(self) -> None:
        with self.assertRaisesRegex(ValueError, 'viewer source'):
            integration.integrate_saved_sequences(
                Path('nonexistent-install/BAG2JP.exe'),
                {'heat:HEAT:R:Pose': [{'slot': 67, 'base_slot': 67}]}, {})


if __name__ == '__main__':
    unittest.main()
