"""Focused native-fixture regressions for region-specific stage previews."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/bag1import/build_stage_previews.py"
ASSETS = ROOT / "mods-src/bag2jp.feature.bag1-content/1.0.0/popup_assets"
# Measured with HEAD's pre-change generator, script SHA256 e4f8da2374b33e305ae231302d47846f4f1abeb89b3058c976d7af9ddcef59c6.
# These are generator baselines, not the older checked-in BAG1 PNGs (which differ).
LEGACY_HASHES = {
    "heat_bag1.png": "496c5ed3c59849fe53802333c4d84eda3650d975de9cb9bf3ffde5328f3c319d",
    "heat_bag2.png": "1b646f4bd637cbc38b24b691c76bec70c919e328825d5d0b8b53503ce00acddf",
    "strike_bag1.png": "76a22b207d0fcf34f1de0861d5b1f1591a111ca8ad5dbda83ed57fd947b0fdb5",
    "strike_bag2.png": "a58c18b45e85ffae22bd868373c9d022a92a6947868817e3629798630e7e8ce7",
}


class StagePreviewTests(unittest.TestCase):
    def run_preview(self, region, source_region=None):
        source = ROOT / ("_work/bag1_disc_full" if (source_region or region) == "usa"
                         else "_work/bag1jp_disc_full") / "DFS1/ST_SEL.BPE"
        if not source.exists():
            self.skipTest("native regional ST_SEL fixture unavailable")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        out = Path(temporary.name) / "output"
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--stage", "frida", "--region", region,
             "--bag1", str(source), "--out", str(out)],
            cwd=temporary.name, capture_output=True, text=True)
        return result, out

    def test_usa_frida_uses_member_24_with_native_provenance(self):
        result, out = self.run_preview("usa")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("member=24", result.stderr)
        self.assertIn("tim_sha256=1bb86dcaff99c7ed1570c0690a4c386d89e03d7273a3e25b0e8b68fb3e7f3ede", result.stderr)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["frida_bag1.png"])

    def test_jp_frida_uses_member_21_not_usa_index(self):
        result, out = self.run_preview("jp")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("member=21", result.stderr)
        self.assertTrue((out / "frida_bag1.png").exists())

    def test_regions_produce_identical_rgb_186_by_60_non_heat(self):
        usa, usa_out = self.run_preview("usa")
        jp, jp_out = self.run_preview("jp")
        self.assertEqual((usa.returncode, jp.returncode), (0, 0), usa.stderr + jp.stderr)
        output = usa_out / "frida_bag1.png"
        self.assertEqual(output.read_bytes(), (jp_out / output.name).read_bytes())
        with Image.open(output) as image:
            self.assertEqual((image.size, image.mode), ((186, 60), "RGB"))
        self.assertNotEqual(hashlib.sha256(output.read_bytes()).digest(),
                            hashlib.sha256((ASSETS / "heat_bag2.png").read_bytes()).digest())

    def test_wrong_region_refuses_before_output(self):
        result, out = self.run_preview("jp", "usa")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("provenance", result.stderr.lower())
        self.assertFalse(out.exists())

    def test_canonical_frida_matches_native_regeneration(self):
        result, out = self.run_preview("usa")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((ASSETS / "frida_bag1.png").read_bytes(),
                         (out / "frida_bag1.png").read_bytes())

    def test_unverified_jp_heat_mapping_fails_before_reading_input(self):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--stage", "heat", "--region", "jp",
             "--bag1", "nonexistent-input.bpe"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unverified jp member mapping", result.stderr)

    def test_legacy_default_heat_strike_images_are_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary) / "output"
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--out", str(out)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(sorted(p.name for p in out.iterdir()),
                             ["heat_bag1.png", "heat_bag2.png", "strike_bag1.png", "strike_bag2.png"])
            for image in out.iterdir():
                with self.subTest(image=image.name):
                    self.assertEqual(hashlib.sha256(image.read_bytes()).hexdigest(),
                                     LEGACY_HASHES[image.name])


if __name__ == "__main__":
    unittest.main()
