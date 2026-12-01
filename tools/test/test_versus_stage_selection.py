"""Stage names follow the expanded carousel's verified row semantics."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import versus_session


class StageSelectionTest(unittest.TestCase):
    def test_frida_stock_alternate_and_random_navigation_wrap(self) -> None:
        """Exercise the automation consumer across the new terminal row."""
        for stage, wanted in (('FridaBAG2', 2), ('SushiPlanet', 2),
                              ('FridaBAG1', 15), ('Random', 16)):
            for start in (0, 16):
                with self.subTest(stage=stage, start=start):
                    session = object.__new__(versus_session.Session)
                    row = [start]
                    session.state = Mock(side_effect=lambda: {'stage_position': row[0] << 16})
                    session.wait = Mock()
                    session.shot = Mock()

                    def key(side: int, action: str) -> None:
                        if action == 'left':
                            row[0] = (row[0] + 1) % 17

                    session.key = Mock(side_effect=key)
                    with (patch.object(versus_session.nav, 'require_selector'),
                          patch.object(versus_session.nav, 'verify_gameplay')):
                        session.match(stage, [2, 10], [0, 1])
                    self.assertEqual(row[0], wanted)

    def test_strike_names_stop_at_actual_strike_rows(self):
        for stage, wanted in (('StrikeBAG2', 4), ('StrikeBAG1', 5)):
            with self.subTest(stage=stage):
                session = object.__new__(versus_session.Session)
                row = [0]
                session.state = Mock(side_effect=lambda: {'stage_position': row[0] << 16})
                session.wait = Mock()
                session.shot = Mock()
                def key(side, action):
                    if action == 'left':
                        row[0] += 1
                session.key = Mock(side_effect=key)
                with (patch.object(versus_session.nav, 'require_selector'),
                      patch.object(versus_session.nav, 'verify_gameplay')):
                    session.match(stage, [10, 10], [0, 1])
                self.assertEqual(row[0], wanted)
                session.shot.assert_any_call('stage-selected')


if __name__ == '__main__':
    unittest.main()
