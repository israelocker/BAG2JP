"""Import/config regression for the task-local historical-card adapter; no game."""

import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]


class HistoricalBridgeConfigTest(unittest.TestCase):
    def load_helper(self):
        spec = importlib.util.spec_from_file_location(
            "historical_bridge_under_test", ROOT / "_work/gaso/capture_sign_gpu.py")
        module = importlib.util.module_from_spec(spec)
        with patch.object(sys, "path", list(sys.path)):
            spec.loader.exec_module(module)
        return module

    def test_import_uses_no_removed_session_globals(self):
        helper = self.load_helper()
        self.assertTrue(callable(helper.historical_test_card_bridge))

    def test_default_bridge_resolves_config_before_side_effects(self):
        helper = self.load_helper()
        with patch.object(helper.session, "load_config", side_effect=ValueError("invalid config")), \
                patch.object(helper.session, "powershell") as shell:
            with self.assertRaisesRegex(ValueError, "invalid config"):
                with helper.historical_test_card_bridge():
                    self.fail("invalid config must not enter bridge")
        shell.assert_not_called()

    def test_wait_default_comes_from_instance_settings(self):
        from types import SimpleNamespace
        helper = self.load_helper()
        target = SimpleNamespace(settings=SimpleNamespace(state_timeout=7.25))
        predicate = object()
        with patch.object(helper, "original_wait", return_value="observed") as wait:
            self.assertEqual(helper.wait_with_intro_capture(target, predicate), "observed")
            wait.assert_called_once_with(target, predicate, 7.25)
            helper.wait_with_intro_capture(target, predicate, 0.5)
            self.assertEqual(wait.call_args.args[-1], 0.5)

    def test_default_bridge_uses_resolved_game(self):
        import tempfile
        from types import SimpleNamespace
        helper = self.load_helper()
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory)
            (game / "saves").mkdir()
            for name in ("one", "two"):
                (game / "saves" / name).write_bytes(b"card")
            baseline = b'[memcard]\ncard1="saves/one"\ncard2="saves/two"\n'
            (game / "settings.toml").write_bytes(baseline)
            with patch.object(helper.session, "load_config", return_value="configuration"), \
                    patch.object(helper.session, "resolve_settings", return_value=SimpleNamespace(game=game, helper_timeout=3.5)) as resolve, \
                    patch.object(helper.session, "powershell", autospec=True, return_value="0") as shell:
                with helper.historical_test_card_bridge():
                    self.assertEqual((game / "settings.toml").read_bytes(), baseline)
                resolve.assert_called_once_with("configuration")
                self.assertEqual(shell.call_args.kwargs['timeout'], 3.5)


if __name__ == "__main__":
    unittest.main()
