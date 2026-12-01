"""Host regression of the unchanged production attack callback and fixture header."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PREFIX = ['wsl.exe', '-d', 'Ubuntu', '--exec']


def linux_path(path: Path) -> str:
    """Use the same WSL compiler path convention as test_anim_trace_samples."""
    return '/mnt/' + path.drive[0].lower() + path.as_posix()[2:]


class OrderedAttackCallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.directory = tempfile.TemporaryDirectory(dir=ROOT / '_work')
        cls.addClassCleanup(cls.directory.cleanup)
        directory = Path(cls.directory.name)
        production = ROOT / 'mods-src/bag2jp.debug.anim-trace/bag2jp_anim_trace.c'
        text = production.read_text(encoding='utf-8')
        start = text.index('static void at_attack_input(')
        end = text.index('\n}\n', start) + len('\n}')
        # Literal complete callback, including its private static sequence. Only
        # guest I/O and CPU layout are stubbed; no copied behavioral implementation.
        callback = text[start:end]
        header = production.with_name('bag2jp_attack_fixture.h')
        harness = (ROOT / 'tools/test/ordered_attack_callback_harness.c').read_text()
        source = directory / 'ordered_callback.c'
        source.write_text(harness.replace('/* PRODUCTION_HEADER */',
                          '#include "' + linux_path(header) + '"').replace(
                              '/* PRODUCTION_CALLBACK */', callback), encoding='utf-8')
        cls.binary = directory / 'ordered_callback'
        subprocess.run(PREFIX + ['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                                linux_path(source), '-o', linux_path(cls.binary)],
                       check=True, capture_output=True)

    def run_case(self, mode: str, value: str | None = '1') -> None:
        # Do not let developer opt-ins silently activate a different fixture.
        variables = ('BAG2JP_TEST_STRIKE_ATTACK', 'BAG2JP_TEST_HEAT_ATTACK',
                     'BAG2JP_TEST_GASO_ATTACK', 'BAG2JP_TEST_HEAT_STRIKE_DUEL',
                     'BAG2JP_TEST_ORDERED_DUEL')
        env = os.environ.copy()
        for name in variables:
            env.pop(name, None)
        command = PREFIX + ['env']
        for name in variables:
            command += ['-u', name]
        if value is not None:
            command += ['BAG2JP_TEST_ORDERED_DUEL=' + value]
        result = subprocess.run(command + [linux_path(self.binary), mode], env=env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, 'PASS ' + mode + '\n')

    def test_e0_25_submits_only_three_input_writes_and_preserves_schedule(self) -> None:
        self.run_case('positive')

    def test_exact_opt_in(self) -> None:
        for value in (None, '0', '10'):
            with self.subTest(value=value):
                self.run_case('environment', value)

    def test_callback_gates_do_not_advance_sequence(self) -> None:
        for mode in ('address', 'off', 'no_log', 'under_attack',
                     'wrong_side', 'invalid_side', 'wrong_input'):
            with self.subTest(mode=mode):
                self.run_case(mode)

    def test_readiness_guards_do_not_advance_sequence(self) -> None:
        for index in range(11):
            with self.subTest(guard=index):
                self.run_case('guard' + str(index))


if __name__ == '__main__':
    unittest.main()
