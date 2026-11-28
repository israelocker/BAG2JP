"""Host-only Frida DF2_ routing and load-latch integration."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.workflow.project_config import load_config, require_paths, require_values, to_wsl_path

ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / 'mods-src/bag2jp.feature.bag1-content'


class FridaRoutingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        config = load_config(repo_root=ROOT)
        build, work = require_paths(config, ('paths.build_root', 'paths.work_root'))
        distro, mount = require_values(config, ('wsl.distribution', 'wsl.mount_root'))
        cls.wsl = ['wsl.exe', '-d', distro, '--exec']
        runtime = build / 'psxrecomp/runtime/include'
        sdl = build / 'build-win-codex/_deps/sdl3-src/include'
        for header in (runtime / 'mod_plugins.h', sdl / 'SDL3/SDL.h'):
            if not header.is_file():
                raise RuntimeError(f'Required host harness header not found: {header}')

        directory = tempfile.TemporaryDirectory(prefix='frida-routing-', dir=work)
        cls.addClassCleanup(directory.cleanup)

        def linux(path: Path) -> str:
            return to_wsl_path(path, mount_root=mount)

        cls.binary = linux(Path(directory.name) / 'frida-routing')
        result = subprocess.run([
            *cls.wsl, 'gcc', '-std=c11', '-Wall', '-Wextra', '-Werror',
            '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections',
            '-I' + linux(runtime), '-I' + linux(sdl), '-I' + linux(MOD),
            linux(ROOT / 'tools/test/frida_routing_harness.c'), '-o', cls.binary,
        ], capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)

    def run_region(self, region: str) -> None:
        result = subprocess.run([
            *self.wsl, 'sh', '-c', 'ulimit -c 0; exec "$@"', 'frida-routing', self.binary, region,
        ], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_usa_pack_model_fever_and_load_latch(self) -> None:
        self.run_region('international')

    def test_jp_pack_model_fever_and_load_latch(self) -> None:
        self.run_region('japanese')


if __name__ == '__main__':
    unittest.main()
