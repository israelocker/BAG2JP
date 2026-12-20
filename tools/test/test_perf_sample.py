"""Check perf_sample's typeperf parsing and summary statistics."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import perf_sample  # noqa: E402


class PerfSampleTests(unittest.TestCase):
    """GPU 3D engines are summed per row; bad cells and missing files are tolerated."""

    def test_parse_typeperf_sums_engines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'gpu.csv'
            path.write_text('"time","a","b"\n"t1","1.5","2.5"\n"t2"," ","4"\n', encoding='utf-8')
            self.assertEqual(perf_sample.parse_typeperf(path), [4.0, 4.0])
            self.assertEqual(perf_sample.parse_typeperf(Path(tmp) / 'missing.csv'), [])

    def test_summarize(self) -> None:
        self.assertEqual(perf_sample.summarize([]), {})
        self.assertEqual(perf_sample.summarize([1.0, 3.0, 2.0]),
                         {'avg': 2.0, 'max': 3.0, 'p95': 2.0, 'min': 1.0})


if __name__ == '__main__':
    unittest.main()
