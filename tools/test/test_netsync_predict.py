"""Exercise the netsync step prediction rules (never an attack from a prediction)."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


def linux_path(path: Path) -> str:
    """Translate canonical Windows paths for the recorded WSL gcc harness."""
    return '/mnt/' + path.drive[0].lower() + path.as_posix()[2:]


class NetsyncPredictTest(unittest.TestCase):
    def test_prediction_rules_on_host(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT / '_work') as folder:
            binary = Path(folder) / 'netsync_predict'
            subprocess.run([
                'wsl.exe', '-d', 'Ubuntu', '--exec', 'gcc', '-std=c11',
                '-Wall', '-Wextra', '-Werror',
                '-I' + linux_path(ROOT / 'mods-src/bag2jp.feature.netsync/src'),
                linux_path(ROOT / 'tools/test/netsync_predict_harness.c'), '-o', linux_path(binary),
            ], check=True, capture_output=True, text=True)
            result = subprocess.run([
                'wsl.exe', '-d', 'Ubuntu', '--exec', linux_path(binary),
            ], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
