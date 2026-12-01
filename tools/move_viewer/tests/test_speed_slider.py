"""Unit tests for the AnimationView playback speed slider (0.5x to 4.0x)."""
from pathlib import Path
import unittest

from PySide6.QtWidgets import QApplication

from tools.move_viewer.anim_view import (
    AnimationView,
    GAME_FRAME_MS,
    SPEED_DEFAULT_PERCENT,
    SPEED_MAX_PERCENT,
    SPEED_MIN_PERCENT,
)


class SpeedSliderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._app = QApplication.instance() or QApplication([])

    def test_slider_bounds_default_and_interval_scaling(self) -> None:
        view = AnimationView(Path('.'))
        try:
            self.assertEqual(view.speed_slider.minimum(), SPEED_MIN_PERCENT)
            self.assertEqual(view.speed_slider.maximum(), SPEED_MAX_PERCENT)
            self.assertEqual(view.speed_slider.value(), SPEED_DEFAULT_PERCENT)
            self.assertAlmostEqual(view.speed_multiplier, 1.0)
            self.assertEqual(view.speed_label.text(), 'Speed: 1.00x')

            view._motion = {'step': 2, 'frames': 60}
            self.assertEqual(view._timer_interval_ms(), round(GAME_FRAME_MS * 2))

            view.speed_slider.setValue(50)
            self.assertAlmostEqual(view.speed_multiplier, 0.5)
            self.assertEqual(view.speed_label.text(), 'Speed: 0.50x')
            self.assertEqual(view._timer_interval_ms(), round((GAME_FRAME_MS * 2) / 0.5))

            view.speed_slider.setValue(400)
            self.assertAlmostEqual(view.speed_multiplier, 4.0)
            self.assertEqual(view.speed_label.text(), 'Speed: 4.00x')
            self.assertEqual(view._timer_interval_ms(), round((GAME_FRAME_MS * 2) / 4.0))
        finally:
            view.close()

    def test_slider_updates_active_timer_interval_live(self) -> None:
        view = AnimationView(Path('.'))
        try:
            view._motion = {'step': 3, 'frames': 60}
            view.timer.start(view._timer_interval_ms())
            self.assertEqual(view.timer.interval(), round(GAME_FRAME_MS * 3))
            view.speed_slider.setValue(200)
            self.assertEqual(view.timer.interval(), round((GAME_FRAME_MS * 3) / 2.0))
            view.timer.stop()
        finally:
            view.close()


if __name__ == '__main__':
    unittest.main()
