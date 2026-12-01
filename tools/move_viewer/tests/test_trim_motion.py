"""Unit tests for binary animation trimming (trim_motion.py)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools/bag1import") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools/bag1import"))

import animlib  # noqa: E402
import motion_codec  # noqa: E402
from tools.move_viewer.trim_motion import estimate_trimmed_size, trim_motion_bytes  # noqa: E402


class TrimMotionTests(unittest.TestCase):
    def test_trim_roundtrip_reduces_bytes_and_preserves_keyframes(self) -> None:
        bank_path = ROOT / "assets/archive/characters/bi_o/model_a_p1/001.bin"
        if not bank_path.is_file():
            self.skipTest("stock bi_o 001.bin not available")
        anims = animlib.anim_list(bank_path.read_bytes())
        raw = anims[46]  # FINISH L7 (long animation)
        orig = motion_codec.decode(raw)
        self.assertGreater(orig["frames"], 100)

        trimmed = trim_motion_bytes(raw, 30, 93, recenter_xz=True)
        self.assertLess(len(trimmed), len(raw))
        self.assertEqual(len(trimmed), estimate_trimmed_size(raw, 30, 93, recenter_xz=True))

        dec = motion_codec.decode(trimmed)
        self.assertLessEqual(dec["frames"], 66)
        self.assertGreaterEqual(dec["frames"], 55)
        # Re-centered root X and Z start at 0
        self.assertEqual(dec["translation"][0][0], 0)
        self.assertEqual(dec["translation"][2][0], 0)
        # Info block parses cleanly without error
        hdr, evs, _off, _end = animlib.info(trimmed)
        self.assertTrue(len(hdr) >= 4)
        for _t, ev_frame, _v in evs:
            self.assertGreaterEqual(ev_frame, 0)
            self.assertLessEqual(ev_frame, dec["frames"])


if __name__ == "__main__":
    unittest.main()
