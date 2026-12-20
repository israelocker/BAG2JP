"""Central selected-motion cache budget validation."""
from pathlib import Path

from tools.workflow.test_project_config import ConfigFixture


class ViewerConfigurationTests(ConfigFixture):
    def test_default_and_local_budget(self):
        self.common.write_bytes((Path(__file__).resolve().parents[2] /
                                 'config/project.toml').read_bytes())
        self.assertEqual(self.load().values['viewer.preparation_cache_bytes'], 134217728)
        self.write_local('[viewer]\npreparation_cache_bytes = 1048576\n')
        self.assertEqual(self.load().values['viewer.preparation_cache_bytes'], 1048576)

    def test_invalid_budget_is_rejected(self):
        for literal in ('0', '-1', 'true', '1.5', '2147483649'):
            with self.subTest(literal=literal):
                self.write_local(f'[viewer]\npreparation_cache_bytes = {literal}\n')
                self.assert_config_error('viewer.preparation_cache_bytes:')
