"""Qt widget that plays a character motion with the offline software renderer (F1).

Frames are rendered on demand and cached; playback runs at the motion's key step
(60 Hz game frames). Same assumptions as render_offline.py (orthographic camera,
approximate lighting, linear interpolation).
"""
from __future__ import annotations

import re
from pathlib import Path
from threading import Event

import numpy as np
from PySide6.QtCore import Qt, QSignalBlocker, QThread, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QApplication, 
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from .preparation_worker import PreparationWorker
from tools.workflow.project_config import load_config, require_values

from .model_codec import load_character, parse_model, parse_tim
import struct
from .pose import decode_motion, pose_model, sample_motion, world_meshes
from .render_offline import character_slot_map, render
from .scene import (COMPANION_CHARACTERS, CharacterScene, companion_slot, load_scene,
                    pose_scene, pose_snapshot_scene)
from .render_offline import render_scene
from .pose import animlib
from .gte_lighting import NodeLighting
from .companion_reference import load_reference, reference_matches
from .gl_viewport import GLViewport

anim_list = animlib.anim_list

GAME_FRAME_MS = 1000 / 60
SPEED_MIN_PERCENT = 50
SPEED_MAX_PERCENT = 400
SPEED_DEFAULT_PERCENT = 100
RENDER_SIZE = (300, 430)
VIEW_YAW = 180
TURNTABLE_STEP_DEG = 15
TURNTABLE_ANGLES = tuple(range(0, 360, TURNTABLE_STEP_DEG))  # 24 bins: 0, 15, ..., 345


def _snap_yaw_bin(yaw_deg: float) -> int:
    return (int(round(float(yaw_deg) / TURNTABLE_STEP_DEG)) * TURNTABLE_STEP_DEG) % 360


class _TurntableWorker(QThread):
    """Pre-render all keyframes across all 360° yaw bins with progress before playback starts."""

    progress = Signal(int, int)
    all_ready = Signal(object)
    failed = Signal(str)

    def __init__(self, keys: tuple[int, ...], scene_or_char: tuple, initial_bin: int) -> None:
        super().__init__()
        self._keys = keys
        self._scene_or_char = scene_or_char
        self._initial_bin = initial_bin
        self._cancel = Event()

    def cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:
        try:
            kind = self._scene_or_char[0]
            posed_frames = []
            if kind == 'scene':
                _, scene, slot, placements = self._scene_or_char
                for f in self._keys:
                    if self._cancel.is_set():
                        return
                    posed_frames.append(pose_scene(scene, slot, (float(f),) * len(scene.models), placements))
            else:
                _, model, tims, slot_map, motion = self._scene_or_char
                for f in self._keys:
                    if self._cancel.is_set():
                        return
                    poses = pose_model(model, sample_motion(motion, f), slot_map)
                    posed_frames.append([(model, world_meshes(model, poses), tims)])

            total_angles = len(TURNTABLE_ANGLES)
            ordered = [self._initial_bin] + [a for a in TURNTABLE_ANGLES if a != self._initial_bin]
            cache: dict[int, list[np.ndarray]] = {}
            for done, yaw in enumerate(ordered, start=1):
                if self._cancel.is_set():
                    return
                bufs: list[np.ndarray] = []
                for actors in posed_frames:
                    if self._cancel.is_set():
                        return
                    bufs.append(np.ascontiguousarray(render_scene(actors, size=RENDER_SIZE, yaw_deg=float(yaw))))
                cache[yaw] = bufs
                if not self._cancel.is_set():
                    self.progress.emit(done, total_angles)
            if not self._cancel.is_set():
                self.all_ready.emit(cache)
        except RENDER_ERRORS as error:
            if not self._cancel.is_set():
                self.failed.emit(str(error))
# Render/parse failures that must stop playback and report instead of leaving a timer alive.
RENDER_ERRORS = (OSError, IndexError, KeyError, TypeError, ValueError, ArithmeticError,
                 struct.error, SystemExit, RuntimeError, MemoryError)


def asset_folder(name: str) -> str:
    """Move-table character name -> assets/archive/characters folder (e.g. 'KITTY-N' -> 'kitty_n')."""
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')


class _ScaledPreviewLabel(QLabel):
    """QLabel that scales its pixmap dynamically to fit the available area while preserving aspect ratio."""
    dragged = Signal(float, float)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._raw_pixmap: QPixmap | None = None
        self._drag_pos = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(100, 120)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Arrastra con el ratón para rotar el modelo (yaw / pitch)")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            pos = event.position()
            dx = float(pos.x() - self._drag_pos.x())
            dy = float(pos.y() - self._drag_pos.y())
            self._drag_pos = pos
            if dx != 0.0 or dy != 0.0:
                self.dragged.emit(dx, dy)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._drag_pos is not None:
            self._drag_pos = None
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def setPixmap(self, pixmap: QPixmap) -> None:
        self._raw_pixmap = pixmap
        self._apply_scaled()

    def clear(self) -> None:
        self._raw_pixmap = None
        super().clear()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_scaled()

    def _apply_scaled(self) -> None:
        if self._raw_pixmap is None or self._raw_pixmap.isNull():
            return
        w, h = self.width(), self.height()
        if w > 0 and h > 0:
            scaled = self._raw_pixmap.scaled(
                w, h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            super().setPixmap(scaled)
        else:
            super().setPixmap(self._raw_pixmap)


class AnimationView(QWidget):
    static_reference_shown = Signal()
    preparation_ready = Signal()
    preparation_failed = Signal()

    def show_native_snapshot(self, scene, contexts, evidence: str, *,
                             previous_local_rotations: tuple[dict[int, np.ndarray], ...] | None = None,
                             lighting: tuple[dict[int, NodeLighting], ...] | None = None) -> bool:
        """Display an explicitly captured reference, never start inferred playback."""
        self.cancel_preparation()
        self.timer.stop()
        self._scene = self._motion = None
        self._frames, self._keys, self._index = [], [], 0
        self.image.clear()
        try:
            options = {}
            if previous_local_rotations is not None:
                options['previous_local_rotations'] = previous_local_rotations
            if lighting is not None:
                options['lighting'] = lighting
            actors = pose_snapshot_scene(scene, contexts, **options)
            rgb = np.ascontiguousarray(
                render_scene(actors, size=RENDER_SIZE, yaw_deg=self._yaw_deg, pitch_deg=self._pitch_deg)
            )
            height, width, _ = rgb.shape
            image = QImage(rgb.data, width, height, rgb.strides[0], QImage.Format.Format_RGB888)
            self.image.setPixmap(QPixmap.fromImage(image.copy()))
            qualifiers = ['captured roots', 'approximate rotations']
            if previous_local_rotations is not None:
                qualifiers.append('explicit local history')
            if lighting is not None:
                qualifiers.append('explicit per-node lighting')
            self.status.setText(f'{evidence} — {"; ".join(qualifiers)}; static reference')
            self.static_reference_shown.emit()
            return True
        except RENDER_ERRORS as error:
            self.status.setText(f'snapshot unavailable: {error}')
            self.static_reference_shown.emit()
            return False

    def __init__(self, characters_dir: Path, variant: str = 'a_p1'):
        super().__init__()
        self.characters_dir = characters_dir
        self.variant = variant
        self.gl_view = GLViewport()
        self.image = _ScaledPreviewLabel()
        self.image.hide()
        self._use_gl: bool = True
        self.status = QLabel('-')
        self.progress = QProgressBar()
        self.progress.hide()
        self._worker = None
        self._workers = set()
        self._turntable_worker: _TurntableWorker | None = None
        self._angle_cache: dict[int, list[QPixmap | np.ndarray | None]] = {}
        self._seq_angle_cache: dict[int, list[QPixmap]] = {}
        self._seq_posed_frames: list[tuple] = []
        self._seq_current_idx: int = 0
        self._prepared = False
        self.external_clock = False
        self.reference_button = QPushButton('Captured companion reference (A/P1)')
        self.reference_button.setEnabled(False)
        self.reference_button.clicked.connect(self.show_captured_reference)
        self._reference_character = None
        self.speed_label = QLabel(f'Speed: {SPEED_DEFAULT_PERCENT / 100.0:.2f}x')
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(SPEED_MIN_PERCENT, SPEED_MAX_PERCENT)
        self.speed_slider.setSingleStep(5)
        self.speed_slider.setPageStep(25)
        self.speed_slider.setValue(SPEED_DEFAULT_PERCENT)
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        speed_row = QHBoxLayout()
        speed_row.addWidget(self.speed_label)
        speed_row.addWidget(self.speed_slider, 1)
        self._yaw_deg: float = float(VIEW_YAW)
        self._pitch_deg: float = 0.0
        self.view_label = QLabel(f'View: {int(round(self._yaw_deg))}° / 0°')
        self.yaw_slider = QSlider(Qt.Orientation.Horizontal)
        self.yaw_slider.setRange(0, 360)
        self.yaw_slider.setSingleStep(5)
        self.yaw_slider.setPageStep(30)
        self.yaw_slider.setValue(VIEW_YAW)
        self.yaw_slider.valueChanged.connect(self._on_yaw_slider_changed)
        self.reset_view_button = QPushButton('Reset')
        self.reset_view_button.setFixedWidth(52)
        self.reset_view_button.clicked.connect(self.reset_view)
        view_row = QHBoxLayout()
        view_row.addWidget(self.view_label)
        view_row.addWidget(self.yaw_slider, 1)
        view_row.addWidget(self.reset_view_button)
        self.image.dragged.connect(self._on_view_dragged)
        self.gl_view.camera_changed.connect(self._on_gl_camera_changed)
        self.zoom_title = QLabel("Zoom")
        self.zoom_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.zoom_plus = QLabel("+")
        self.zoom_plus.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.zoom_slider = QSlider(Qt.Orientation.Vertical)
        self.zoom_slider.setRange(35, 350)
        self.zoom_slider.setSingleStep(5)
        self.zoom_slider.setPageStep(25)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setToolTip("Zoom (0.35x – 3.50x)")
        self.zoom_slider.valueChanged.connect(self._on_zoom_slider_changed)
        self.zoom_minus = QLabel("−")
        self.zoom_minus.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.zoom_val_label = QLabel("1.0x")
        self.zoom_val_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        zoom_col = QVBoxLayout()
        zoom_col.setContentsMargins(2, 0, 2, 0)
        zoom_col.setSpacing(2)
        zoom_col.addWidget(self.zoom_title)
        zoom_col.addWidget(self.zoom_plus)
        zoom_col.addWidget(self.zoom_slider, 1, Qt.AlignmentFlag.AlignHCenter)
        zoom_col.addWidget(self.zoom_minus)
        zoom_col.addWidget(self.zoom_val_label)
        viewport_row = QHBoxLayout()
        viewport_row.setContentsMargins(0, 0, 0, 0)
        viewport_row.addWidget(self.gl_view, 1)
        viewport_row.addWidget(self.image, 1)
        viewport_row.addLayout(zoom_col)
        layout = QVBoxLayout(self)
        layout.addLayout(viewport_row, 1)
        layout.addWidget(self.status)
        layout.addWidget(self.progress)
        layout.addLayout(speed_row)
        layout.addLayout(view_row)
        layout.addWidget(self.reference_button)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self._characters: dict[str, tuple] = {}
        self._frames: list[QPixmap | np.ndarray | None] = []
        self._keys: list[int] = []
        self._index = 0
        self._motion = None
        self._character = None
        self._scene = None

    @property
    def speed_multiplier(self) -> float:
        """Current playback speed multiplier in [0.5, 4.0]."""
        return self.speed_slider.value() / 100.0

    def _timer_interval_ms(self) -> int:
        step = max(1, self._motion['step']) if self._motion else 1
        return max(1, round((GAME_FRAME_MS * step) / self.speed_multiplier))

    def _on_speed_changed(self, value: int) -> None:
        self.speed_label.setText(f'Speed: {value / 100.0:.2f}x')
        if self.timer.isActive() and self._motion is not None and not self.external_clock:
            self.timer.setInterval(self._timer_interval_ms())

    def _on_gl_camera_changed(self, yaw_deg: float, pitch_deg: float, zoom: float) -> None:
        self._yaw_deg = float(yaw_deg) % 360.0
        self._pitch_deg = float(pitch_deg)
        self.view_label.setText(f'View: {int(round(self._yaw_deg))}° / {int(round(self._pitch_deg))}° ({zoom:.1f}x)')
        with QSignalBlocker(self.yaw_slider):
            self.yaw_slider.setValue(int(round(self._yaw_deg)) % 360)
        with QSignalBlocker(self.zoom_slider):
            self.zoom_slider.setValue(max(35, min(350, int(round(zoom * 100.0)))))
        self.zoom_val_label.setText(f'{zoom:.1f}x')

    def _on_zoom_slider_changed(self, value: int) -> None:
        zoom = value / 100.0
        self.gl_view.set_camera(self._yaw_deg, self._pitch_deg, zoom)
        self.zoom_val_label.setText(f'{zoom:.1f}x')
        self.view_label.setText(f'View: {int(round(self._yaw_deg))}° / {int(round(self._pitch_deg))}° ({zoom:.1f}x)')

    def _update_view_label(self) -> None:
        if self._use_gl:
            self.view_label.setText(f'View: {int(round(self._yaw_deg))}° / {int(round(self._pitch_deg))}° (GPU)')
            return
        cached = len(self._angle_cache) or len(self._seq_angle_cache)
        suffix = f' ({cached}/{len(TURNTABLE_ANGLES)})' if cached > 0 else ''
        self.view_label.setText(f'View: {int(round(self._yaw_deg))}° / {int(round(self._pitch_deg))}°{suffix}')

    def set_view_angles(self, yaw_deg: float, pitch_deg: float | None = None) -> None:
        """Update interactive camera yaw/pitch while keeping animation playback running."""
        self._yaw_deg = float(yaw_deg) % 360.0
        if pitch_deg is not None:
            self._pitch_deg = max(-75.0, min(75.0, float(pitch_deg)))
        self._update_view_label()
        with QSignalBlocker(self.yaw_slider):
            self.yaw_slider.setValue(int(round(self._yaw_deg)) % 360)
        if self._use_gl:
            self.gl_view.set_camera(self._yaw_deg, self._pitch_deg)
            return
        was_playing = self.timer.isActive()
        if self._worker is not None:
            self.cancel_preparation()
        yaw_bin = _snap_yaw_bin(self._yaw_deg)
        if self._frames:
            cur = (self._index - 1) % len(self._frames)
            if abs(self._pitch_deg) < 1e-3 and self._angle_cache:
                if yaw_bin in self._angle_cache:
                    self._frames = self._angle_cache[yaw_bin]
                else:
                    nearest = min(
                        self._angle_cache.keys(),
                        key=lambda a: min((a - yaw_bin) % 360, (yaw_bin - a) % 360),
                    )
                    self._frames = self._angle_cache[nearest]
            else:
                self._frames = [None] * len(self._frames)
            try:
                self.image.setPixmap(self.frame_pixmap(cur))
            except RENDER_ERRORS:
                pass
            if was_playing and self._motion is not None and not self.external_clock:
                self.timer.start(self._timer_interval_ms())
        elif self._seq_angle_cache:
            if abs(self._pitch_deg) < 1e-3 and yaw_bin in self._seq_angle_cache:
                self._seq_pixmaps = self._seq_angle_cache[yaw_bin]
                self.show_sequence_frame(self._seq_current_idx)
            elif self._seq_posed_frames:
                idx = max(0, min(self._seq_current_idx, len(self._seq_posed_frames) - 1))
                model, wm, tims = self._seq_posed_frames[idx]
                try:
                    rgb = np.ascontiguousarray(
                        render(model, wm, tims, size=RENDER_SIZE, yaw_deg=self._yaw_deg, pitch_deg=self._pitch_deg)
                    )
                    h, w = rgb.shape[:2]
                    self.image.setPixmap(
                        QPixmap.fromImage(QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy())
                    )
                except RENDER_ERRORS:
                    pass

    def _show_overlay_progress(self, text_fmt: str, maximum: int, value: int = 0) -> None:
        if not hasattr(self, "_seq_progress"):
            self._seq_progress = QProgressBar(self.image)
            self._seq_progress.setTextVisible(True)
            self._seq_progress.setFixedHeight(24)
            self._seq_progress.setStyleSheet(
                "QProgressBar { background: rgba(20,20,24,210); color: white; border: 1px solid #666; border-radius: 4px; text-align: center; }"
                "QProgressBar::chunk { background: #2d8cf0; border-radius: 3px; }"
            )
        w_img = max(180, self.image.width())
        h_img = max(120, self.image.height())
        bar_w = max(160, int(w_img * 0.7))
        self._seq_progress.setGeometry((w_img - bar_w) // 2, (h_img - 24) // 2, bar_w, 24)
        self._seq_progress.setRange(0, max(1, maximum))
        self._seq_progress.setValue(value)
        self._seq_progress.setFormat(text_fmt)
        self._seq_progress.show()
        self._seq_progress.raise_()

    def _hide_overlay_progress(self) -> None:
        if hasattr(self, "_seq_progress"):
            self._seq_progress.hide()

    def _start_turntable_precache(self, initial_bin: int) -> bool:
        self._cancel_turntable()
        if not self._keys or getattr(self, '_close_pending', False):
            return False
        if self._scene is not None:
            scene, slot, placements = self._scene
            payload = ('scene', scene, slot, placements)
        elif self._character is not None and self._motion is not None:
            model, _, tims, slot_map = self._character
            payload = ('char', model, tims, slot_map, self._motion)
        else:
            return False
        worker = _TurntableWorker(tuple(self._keys), payload, initial_bin)
        self.destroyed.connect(worker.cancel)
        worker.progress.connect(self._on_turntable_progress)
        worker.all_ready.connect(self._on_turntable_all_ready)
        worker.failed.connect(self._on_turntable_failed)
        worker.finished.connect(self._on_turntable_finished)
        self._turntable_worker = worker
        self._workers.add(worker)
        self.progress.hide()
        self._show_overlay_progress("Cargando 360°... %p%", len(TURNTABLE_ANGLES), 0)
        self.status.setText(f'Cargando vista 360°… 0/{len(TURNTABLE_ANGLES)}')
        worker.start()
        return True

    def _cancel_turntable(self) -> None:
        if self._turntable_worker is not None:
            self._turntable_worker.cancel()
            if not self._turntable_worker.isRunning() and not self._turntable_worker.isFinished():
                self._workers.discard(self._turntable_worker)
                self._turntable_worker.deleteLater()
            self._turntable_worker = None
        self._hide_overlay_progress()
        self._angle_cache.clear()
        self._update_view_label()

    def _on_turntable_progress(self, done: int, total: int) -> None:
        if self.sender() is not self._turntable_worker:
            return
        self._show_overlay_progress("Cargando 360°... %p%", total, done)
        self.status.setText(f'Cargando vista 360°… {done}/{total}')

    def _on_turntable_all_ready(self, cache: dict[int, list[np.ndarray]]) -> None:
        if self.sender() is not self._turntable_worker:
            cache.clear()
            return
        self._angle_cache = {k: list(v) for k, v in cache.items()}
        cache.clear()
        initial_bin = _snap_yaw_bin(self._yaw_deg)
        self._frames = self._angle_cache.get(initial_bin, next(iter(self._angle_cache.values()), []))
        self._prepared = True
        self.progress.hide()
        self._hide_overlay_progress()
        self._update_view_label()
        if not self.advance():
            self.status.setText('prepared frame could not be displayed')
            return
        if not self.external_clock:
            self.timer.start(self._timer_interval_ms())
        self.preparation_ready.emit()

    def _on_turntable_failed(self, message: str) -> None:
        if self.sender() is not self._turntable_worker:
            return
        self.cancel_preparation()
        self._frames = []
        self.image.clear()
        self.status.setText(f'preparation failed: {message}')
        self.preparation_failed.emit()

    def _on_turntable_finished(self) -> None:
        worker = self.sender()
        if worker is self._turntable_worker:
            self._turntable_worker = None
        self._workers.discard(worker)
        worker.deleteLater()
        if getattr(self, '_close_pending', False) and not self._workers:
            self.close()

    def _on_yaw_slider_changed(self, value: int) -> None:
        self.set_view_angles(float(value), self._pitch_deg)

    def _on_view_dragged(self, dx: float, dy: float) -> None:
        # Left-drag rotates pure 360° yaw (pitch stays 0° so turntable cache hits at 60 FPS).
        # Hold Shift while dragging to tilt pitch vertically.
        mods = QApplication.keyboardModifiers()
        if mods & Qt.KeyboardModifier.ShiftModifier:
            self.set_view_angles(self._yaw_deg + dx * 0.8, self._pitch_deg + dy * 0.5)
        else:
            self.set_view_angles(self._yaw_deg + dx * 0.8, 0.0)

    def reset_view(self) -> None:
        if self._use_gl:
            self.gl_view.reset_camera()
            return
        self.set_view_angles(float(VIEW_YAW), 0.0)

    def show_captured_reference(self) -> bool:
        """Open the verified static reference separately from selected-motion playback."""
        self.cancel_preparation()
        self.timer.stop()
        self._scene = self._motion = None
        self._frames, self._keys, self._index = [], [], 0
        self.image.clear()
        try:
            scene, contexts, label = load_reference(self.characters_dir, self._reference_character)
            return self.show_native_snapshot(scene, contexts, label)
        except RENDER_ERRORS as error:
            self.timer.stop()
            self._scene = self._motion = None
            self._frames, self._keys, self._index = [], [], 0
            self.image.clear()
            self.status.setText(f'reference unavailable: {error}')
            self.static_reference_shown.emit()
            return False

    def show_scene(self, scene: CharacterScene, slot: int, placements) -> bool:
        """Preview an explicit actor scene without guessing native placement."""
        self.cancel_preparation()
        self.timer.stop()
        self._frames, self._keys, self._index = [], [], 0
        self._motion = None
        self.image.clear()
        self._scene = None
        try:
            if len(scene.models) == 2:
                if placements is None:
                    raise ValueError('selected motion has no verified joint placement; '
                                     'use Captured companion reference (A/P1) for a separate '
                                     'static reference, not playback of this motion')
                if not reference_matches(self.characters_dir, scene.character):
                    raise ValueError('scene assets not verified for explicit placement')
            slots = [slot]
            if len(scene.models) == 2:
                slots.append(companion_slot(scene.character, slot, len(anim_list(scene.bank))))
            motions = [decode_motion(scene.bank, index) for index in slots]
            duration = min(motion['frames'] for motion in motions)
            if duration <= 0:
                raise ValueError('scene has no shared frames')
            self._scene = (scene, slot, placements)
            return self._start_motion(dict(motions[0], frames=duration))
        except RENDER_ERRORS as error:
            self._scene = None
            self.status.setText(f'scene unavailable: {error}')
            return False

    def _load(self, folder: str):
        if folder not in self._characters:
            base = self.characters_dir / folder
            model, bank, tims = load_character(base / f'model_{self.variant}',
                                               base / f'pack_{self.variant}')
            costume = 0 if self.variant.startswith('a') else 1
            slot_map = character_slot_map(base / f'pack_{self.variant}', costume=costume)
            self._characters[folder] = (model, bank, tims, slot_map)
        return self._characters[folder]

    def show_motion(self, character: str, slot: int | None, bank: bytes | None = None) -> bool:
        """Start looping motion `slot` of `character`; shows a message when unavailable.

        `bank` previews that motion of another bank on the character's own model and slot map
        (what copying it into the character's bank produces); default: the character's bank.
        """
        self.cancel_preparation()
        self._frames, self._keys, self._index = [], [], 0
        self.image.clear()
        self._motion = None
        self._scene = None
        self._reference_character = asset_folder(character)
        self.reference_button.setEnabled(self._reference_character in COMPANION_CHARACTERS)
        if slot is None:
            self.image.clear()
            self.status.setText('-')
            return False
        try:
            self._scene = None
            folder = asset_folder(character)
            if folder in COMPANION_CHARACTERS:
                base = self.characters_dir / folder
                scene = load_scene(base / f'model_{self.variant}', base / f'pack_{self.variant}')
                return self.show_scene(scene, slot, placements=None)
            self._character = self._load(folder)
            motion = decode_motion(self._character[1] if bank is None else bank, slot)
        except RENDER_ERRORS as error:
            self.image.clear()
            self._scene = self._motion = None
            self._frames, self._keys, self._index = [], [], 0
            self._reference_character = None
            self.reference_button.setEnabled(False)
            self.status.setText(f'{character} slot {slot}: no render ({error})')
            return False
        return self._start_motion(motion)

    def show_source(self, source, slot: int) -> bool:
        """Render raw source motion on its own model, textures and native slot map."""
        self.cancel_preparation()
        self._reference_character = None
        self.reference_button.setEnabled(False)
        self.timer.stop()
        self._frames, self._keys, self._index = [], [], 0
        self._motion = None
        self.image.clear()
        try:
            self._scene = None
            if source.model_data is None or source.skeleton.slot_map is None:
                raise ValueError('source model or slot map unavailable')
            model = parse_model(source.model_data, allow_zero_padding=True)
            tims = [parse_tim(data) for data in source.texture_data]
            self._character = (model, source.bank, tims, source.skeleton.slot_map)
            motion = decode_motion(source.bank, slot)
        except RENDER_ERRORS as error:
            self.status.setText(f'{source.label}: no render ({error})')
            return False
        return self._start_motion(motion)

    def _start_motion(self, motion) -> bool:
        if getattr(self, '_close_pending', False):
            self.status.setText('view closed; preparation rejected')
            return False
        self.cancel_preparation()
        frames = motion.get('frames', 0)
        if not frames:
            self.timer.stop()
            self._motion = None
            self._frames, self._keys, self._index = [], [], 0
            self.status.setText('motion has no frames')
            return False
        self._motion = motion
        self._keys = list(range(0, motion['frames'], max(1, motion['step'])))
        self._frames = [None] * len(self._keys)
        if not self.external_clock:
            self._use_gl = True
            self.image.hide()
            self.gl_view.show()
            self.gl_view._bounds_locked = False
            self._index = 0
            self._prepared = True
            self.progress.hide()
            self._hide_overlay_progress()
            self._update_view_label()
            if not self.advance():
                return False
            self.timer.start(self._timer_interval_ms())
            self.preparation_ready.emit()
            return True
        self._use_gl = False
        self.gl_view.hide()
        self.image.show()
        try:
            import sys as _sys
            cfg_root = (
                Path(_sys.executable).resolve().parent / "data"
                if getattr(_sys, "frozen", False)
                and (Path(_sys.executable).resolve().parent / "data" / "config" / "project.toml").is_file()
                else Path(__file__).resolve().parents[2]
            )
            budget, = require_values(load_config(repo_root=cfg_root),
                                      ('viewer.preparation_cache_bytes',))
            if self.external_clock:
                budget //= 2  # Both comparison panels share the configured allowance.
            # Keep RGB only. Reserve one conversion copy (3), the next pixmap (4)
            # and the previously displayed pixmap (4) during replacement.
            # Renderer geometry, z-buffer and allocator overhead are not cache bytes.
            conversion_bytes = 11 * RENDER_SIZE[0] * RENDER_SIZE[1]
            required = len(self._keys) * 3 * RENDER_SIZE[0] * RENDER_SIZE[1] + conversion_bytes
            if required > budget:
                raise ValueError('selected motion exceeds preparation cache budget')
            worker = PreparationWorker(tuple(self._keys), self._render_request(), budget - conversion_bytes)
            self.destroyed.connect(worker.cancel)
            self._worker = worker
            self._workers.add(worker)
            worker.progress.connect(self._preparation_progress)
            worker.prepared.connect(self._preparation_complete)
            worker.failed.connect(self._preparation_error)
            worker.finished.connect(self._preparation_finished)
            self.progress.setRange(0, len(self._keys))
            self.progress.setValue(0)
            self.progress.show()
            self.status.setText('Preparing selected motion…')
            if not any(old is not worker for old in self._workers):
                worker.start()
            else:
                self.status.setText('Waiting for cancelled preparation to release buffers…')
            return True
        except RENDER_ERRORS as error:
            self.status.setText(f'preparation unavailable: {error}')
            self._frames = []
            return False

    def cancel_preparation(self) -> None:
        """Discard stale output without waiting for CPU work on the GUI thread."""
        self.timer.stop()
        self._cancel_turntable()
        if self._worker is not None:
            self._worker.cancel()
            if not self._worker.isRunning() and not self._worker.isFinished():
                self._workers.discard(self._worker)
                self._worker.deleteLater()
        self._worker = None
        self._prepared = False
        self.progress.hide()

    def _preparation_progress(self, done: int, total: int) -> None:
        if self.sender() is self._worker:
            self.progress.setRange(0, total)
            self.progress.setValue(done)

    def _preparation_complete(self, buffers: list[np.ndarray]) -> None:
        if self.sender() is not self._worker:
            buffers.clear()
            return
        try:
            # Transfer array ownership, not all frames into a second GUI cache.
            self._frames = list(buffers)
            self._prepared = True
            self.progress.setValue(self.progress.maximum())
            if not self.advance():
                self._preparation_error('prepared frame could not be displayed')
                return
            if not self.external_clock:
                self.timer.start(self._timer_interval_ms())
            self.preparation_ready.emit()
        except RENDER_ERRORS as error:
            self._preparation_error(str(error))
        finally:
            # Release queued RGB ownership before a finished worker starts its successor.
            buffers.clear()

    def _preparation_error(self, message: str) -> None:
        if self.sender() is not self._worker:
            return
        self.cancel_preparation()
        self._frames = []
        self.image.clear()
        self.status.setText(f'preparation failed: {message}')
        self.preparation_failed.emit()

    def _preparation_finished(self) -> None:
        worker = self.sender()
        pending = self._worker
        resume_pending = pending is not None and pending is not worker and not pending.isRunning()
        if worker is self._worker:
            self._worker = None
        self._workers.discard(worker)
        worker.deleteLater()
        if getattr(self, '_close_pending', False):
            if not self._workers:
                self.close()
            return
        if resume_pending and not any(old is not pending for old in self._workers):
            self.status.setText('Preparing selected motion…')
            pending.start()

    def closeEvent(self, event) -> None:
        """Keep worker objects alive until their cooperative shutdown completes."""
        self._close_pending = True
        self.cancel_preparation()
        self._frames, self._keys, self._index = [], [], 0
        self.image.clear()
        for worker in tuple(self._workers):
            worker.cancel()
        if self._workers:
            self.hide()
            event.ignore()
            return
        super().closeEvent(event)

    def frame_pixmap(self, i: int) -> QPixmap:
        if self._frames[i] is None:
            rgb = self._render_request()(self._keys[i])
            h, w, _ = rgb.shape
            self._frames[i] = QPixmap.fromImage(QImage(rgb.data, w, h, 3 * w,
                                                        QImage.Format.Format_RGB888).copy())
        frame = self._frames[i]
        if isinstance(frame, np.ndarray):
            h, w, _ = frame.shape
            image = QImage(frame.data, w, h, frame.strides[0], QImage.Format.Format_RGB888)
            return QPixmap.fromImage(image.copy())
        return frame

    def _render_request(self):
        """Capture request inputs so CPU rendering never reads changing widget state."""
        selected_scene = self._scene
        character, motion = self._character, self._motion
        yaw_deg, pitch_deg = self._yaw_deg, self._pitch_deg

        def render_frame(frame: int) -> np.ndarray:
            if selected_scene is not None:
                scene, slot, placements = selected_scene
                actors = pose_scene(scene, slot, (float(frame),) * len(scene.models), placements)
                return np.ascontiguousarray(render_scene(actors, size=RENDER_SIZE, yaw_deg=yaw_deg, pitch_deg=pitch_deg))
            model, _, tims, slot_map = character
            poses = pose_model(model, sample_motion(motion, frame), slot_map)
            return np.ascontiguousarray(render(model, world_meshes(model, poses), tims,
                                              size=RENDER_SIZE, yaw_deg=yaw_deg, pitch_deg=pitch_deg))

        return render_frame

    def advance(self) -> bool:
        if self._use_gl and self._keys:
            try:
                frame = self._keys[self._index]
                if self._scene is not None:
                    scene, slot, placements = self._scene
                    actors = pose_scene(scene, slot, (float(frame),) * len(scene.models), placements)
                elif self._character is not None and self._motion is not None:
                    model, _, tims, slot_map = self._character
                    poses = pose_model(model, sample_motion(self._motion, frame), slot_map)
                    actors = [(model, world_meshes(model, poses), tims)]
                else:
                    return False
                self.gl_view.set_actors(actors)
            except RENDER_ERRORS as error:
                self.timer.stop()
                self._scene = None
                self._motion = None
                self._frames, self._keys, self._index = [], [], 0
                self.gl_view.clear_scene()
                self.status.setText(f'render failed: {error}')
                return False
            self.status.setText(f"frame {self._keys[self._index]}/{self._motion['frames'] - 1}"
                                f" (step {self._motion['step']})")
            self._index = (self._index + 1) % len(self._keys)
            return True
        if not self._frames:
            return False
        try:
            self.image.setPixmap(self.frame_pixmap(self._index))
        except RENDER_ERRORS as error:
            self.timer.stop()
            self._scene = None
            self._motion = None
            self._frames, self._keys, self._index = [], [], 0
            self.image.clear()
            self.status.setText(f'render failed: {error}')
            return False
        self.status.setText(f"frame {self._keys[self._index]}/{self._motion['frames'] - 1}"
                            f" (step {self._motion['step']})")
        self._index = (self._index + 1) % len(self._frames)
        return True

    def _build_sequence_turntable(self, model, bank: bytes, tims, slot_map, slots: list[int],
                                  step_override: int, trims: list | None) -> list[int]:
        """Decode sequence poses for instant GPU playback (< 15 ms, free 360°/pitch/zoom)."""
        self._seq_angle_cache = {}
        self._seq_posed_frames = []
        self._seq_pixmaps = []
        self._seq_current_idx = 0
        counts: list[int] = []
        step = max(1, int(step_override))
        total_slots = max(1, len(slots))
        if total_slots > 1:
            self._show_overlay_progress(f"Cargando secuencia (0/{total_slots})…", total_slots, 0)
            QApplication.processEvents()
        for idx, slot in enumerate(slots):
            try:
                motion = decode_motion(bank, int(slot))
                total = max(1, int(motion["frames"]))
                frame_list = list(range(0, total, step))
                if trims and idx < len(trims) and trims[idx] and frame_list:
                    s_f, e_f = int(trims[idx][0]), int(trims[idx][1])
                    k0 = max(0, min(s_f // step, len(frame_list) - 1))
                    k1 = max(k0, min(e_f // step, len(frame_list) - 1))
                    frame_list = frame_list[k0:k1 + 1]
                for f in frame_list:
                    poses = pose_model(model, sample_motion(motion, f), slot_map)
                    self._seq_posed_frames.append((model, world_meshes(model, poses), tims))
                counts.append(len(frame_list))
            except RENDER_ERRORS:
                counts.append(0)
            if total_slots > 1:
                self._show_overlay_progress(f"Cargando secuencia ({idx + 1}/{total_slots})…", total_slots, idx + 1)
                QApplication.processEvents()
        self._use_gl = True
        self.image.hide()
        self.gl_view.show()
        self.gl_view._bounds_locked = False
        self._hide_overlay_progress()
        self._update_view_label()
        if self._seq_posed_frames:
            self.show_sequence_frame(0)
            self.status.setText(f"Secuencia lista: {len(slots)} pasos ({len(self._seq_posed_frames)} frames, GPU)")
        return counts

    def load_sequence(self, character: str, slots: list[int], *, step_override: int = 3, trims: list | None = None) -> list[int]:
        """Pre-render all keyframes of a multi-slot combo sequence across 360° into memory."""
        self.cancel_preparation()
        self.timer.stop()
        folder = asset_folder(character)
        try:
            model, bank, tims, slot_map = self._load(folder)
        except RENDER_ERRORS as error:
            self.status.setText(f"{character}: sequence load failed ({error})")
            return []
        return self._build_sequence_turntable(model, bank, tims, slot_map, slots, step_override, trims)

    def load_source_sequence(self, cache_tag: str, source, slots: list[int], *, step_override: int = 3, trims: list | None = None) -> list[int]:
        """Pre-render all keyframes of a BAG1/BAG3 source multi-slot sequence across 360°."""
        self.cancel_preparation()
        self.timer.stop()
        if not hasattr(self, "_bag1_parsed_cache"):
            self._bag1_parsed_cache = {}
        try:
            parsed = self._bag1_parsed_cache.get(cache_tag)
            if parsed is None:
                if source.model_data is None or source.skeleton.slot_map is None:
                    raise ValueError("source model or slot map unavailable")
                parsed = (
                    parse_model(source.model_data, allow_zero_padding=True),
                    [parse_tim(data) for data in source.texture_data],
                    source.skeleton.slot_map,
                    source.bank,
                )
                self._bag1_parsed_cache[cache_tag] = parsed
            model, tims, slot_map, bank = parsed
        except RENDER_ERRORS as error:
            self.status.setText(f"{cache_tag}: sequence load failed ({error})")
            return []
        return self._build_sequence_turntable(model, bank, tims, slot_map, slots, step_override, trims)

    def show_sequence_frame(self, global_index: int) -> bool:
        """Display a sequence frame on GPU (or pre-cached pixmap fallback) in O(1)."""
        if self._use_gl and self._seq_posed_frames:
            idx = max(0, min(global_index, len(self._seq_posed_frames) - 1))
            self._seq_current_idx = idx
            mdl, wm, tms = self._seq_posed_frames[idx]
            self.gl_view.set_actors([(mdl, wm, tms)])
            return True
        pixmaps = getattr(self, "_seq_pixmaps", None)
        if not pixmaps:
            return False
        idx = max(0, min(global_index, len(pixmaps) - 1))
        self._seq_current_idx = idx
        self.image.setPixmap(pixmaps[idx])
        return True

    def seek_frame(self, target_frame: int) -> bool:
        """Pause internal playback and display the rendered keyframe nearest to target_frame."""
        self.timer.stop()
        if not self._frames or not self._keys:
            return False
        best = 0
        for i, k in enumerate(self._keys):
            if k <= target_frame:
                best = i
            else:
                break
        self._index = best
        try:
            self.image.setPixmap(self.frame_pixmap(best))
        except RENDER_ERRORS:
            return False
        if self._motion:
            self.status.setText(f"frame {self._keys[best]}/{self._motion['frames'] - 1} (step {self._motion['step']})")
        return True


class MotionComparison(QWidget):
    """Original source and exact generated motion, driven by one frame clock.

    Without source assets the left view is explicitly labelled as using the target model.
    Different durations loop independently at their original frame counts.
    """

    def __init__(self, characters_dir: Path):
        super().__init__()
        self.setWindowTitle('Comparación de copia — modelo destino en ambas vistas')
        self.source = AnimationView(characters_dir)
        self.result = AnimationView(characters_dir)
        layout = QHBoxLayout(self)
        self.source_label = QLabel('Origen sin adaptar (modelo destino)')
        for title, view in (('Origen sin adaptar (modelo destino)', self.source),
                            ('Resultado exacto del generador', self.result)):
            column = QVBoxLayout()
            column.addWidget(self.source_label if view is self.source else QLabel(title))
            column.addWidget(view)
            layout.addLayout(column)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.frame = 0
        for view in (self.source, self.result):
            view.external_clock = True
            view.preparation_ready.connect(self._start_when_ready)
            view.preparation_failed.connect(self.invalidate)
            view.static_reference_shown.connect(self.invalidate)

    def _start_when_ready(self) -> None:
        """The shared comparison clock starts only after both caches are complete."""
        if self.source._prepared and self.result._prepared:
            self.timer.start(round(GAME_FRAME_MS))

    def invalidate(self) -> None:
        """A static reference replaces the moving comparison; never leave a live clock."""
        self.timer.stop()
        origin = self.sender()
        for panel in (self.source, self.result):
            panel.cancel_preparation()
            panel.timer.stop()
            if panel is origin:
                continue
            panel._scene = panel._motion = None
            panel._frames, panel._keys, panel._index = [], [], 0
            panel.image.clear()
            panel.status.setText('Comparación invalidada: vista estática')

    def show_banks(self, character: str, source_slot: int, source_bank: bytes,
                   target_slot: int, result_bank: bytes, *, source=None) -> bool:
        self.timer.stop()
        self.frame = 0
        self.setWindowTitle(f'{character}: origen 0x{source_slot:02X} → destino 0x{target_slot:02X}'
                            ' — ambas vistas usan modelo destino')
        self.source_label.setText('Origen: modelo original BAG1/BAG2' if source is not None
                                  else 'Origen sin adaptar (modelo destino)')
        ready = True
        for view, slot, bank in ((self.source, source_slot, source_bank),
                                 (self.result, target_slot, result_bank)):
            if view is self.source and source is not None:
                ready = bool(view.show_source(source, slot)) and ready
            else:
                ready = bool(view.show_motion(character, slot, bank)) and ready
            view.timer.stop()
        if source is not None:
            self.setWindowTitle(f'{source.label}: modelo original → {character}: resultado de copia')
        if not ready:
            self.timer.stop()
            for panel in (self.source, self.result):
                panel.cancel_preparation()
                panel.timer.stop()
                panel._scene = panel._motion = None
                panel._frames, panel._keys, panel._index = [], [], 0
                panel.image.clear()
                panel.status.setText('Comparación invalidada: vista incompleta')
            return False
        self._start_when_ready()
        return True

    def advance(self) -> None:
        for view in (self.source, self.result):
            if view._frames and view._motion:
                local = self.frame % view._motion['frames']
                view._index = min(local // max(1, view._motion['step']), len(view._keys) - 1)
                if not view.advance():
                    self.timer.stop()
                    for panel in (self.source, self.result):
                        panel.image.clear()
                        panel.status.setText('Comparación invalidada: error de renderizado')
                    return
        self.frame += 1

    def closeEvent(self, event) -> None:
        self.timer.stop()
        self.source.close()
        self.result.close()
        super().closeEvent(event)
