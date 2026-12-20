"""Profile-driven sprite selection at the shared builder seam."""
import hashlib
from pathlib import Path
import unittest

from tools.bag1import import port_bag1_stage as porter
from tools.bag1import.stage_sprite_adapter import CLONE_SHA256


class StageSpriteSelectionTests(unittest.TestCase):
    def test_audited_variant_selects_complete_private_clone(self) -> None:
        main = (Path(__file__).resolve().parents[2] / '_work/mainexe/slpm.bin').read_bytes()
        sprite = porter.build_profile_sprite(main, {'sprite_variant': 'jp_perspective_14'})
        self.assertEqual(len(sprite), 968)
        self.assertEqual(hashlib.sha256(sprite).hexdigest(), CLONE_SHA256)

    def test_unknown_variant_fails_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, 'sprite variant'):
            porter.build_profile_sprite(b'', {'sprite_variant': 'typo'})


if __name__ == '__main__':
    unittest.main()
