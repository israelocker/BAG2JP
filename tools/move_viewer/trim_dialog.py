"""WhatsApp-style visual frame-range trimmer dialog for MoveViewer.

Allows selecting a [start_frame, end_frame] slice of a longer animation up to
`max_frames` (and freely shorter), with live 3D loop preview, root X/Z
re-centering toggle, and exact trimmed byte-size feedback.
"""
from __future__ import annotations

from PySide6.QtCore import QRect, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from tools.move_viewer.anim_view import _ScaledPreviewLabel
from tools.move_viewer.gl_viewport import GLViewport


class _RangeSlider(QWidget):
    """Dual-handle horizontal range bar with max-span clamping and window dragging."""
    range_changed = Signal(int, int)

    def __init__(self, total_frames: int, max_frames: int, min_frames: int = 12, parent: QWidget | None = None):
        super().__init__(parent)
        self._total = max(1, int(total_frames))
        self._max_span = max(min_frames, min(int(max_frames), self._total))
        self._min_span = max(3, min(int(min_frames), self._max_span))
        self._start = 0
        self._end = min(self._total, self._max_span)
        self._drag_mode: str | None = None  # "left", "right", "window"
        self._drag_anchor_x = 0
        self._drag_orig = (0, 0)
        self.setMinimumHeight(42)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    @property
    def start_frame(self) -> int:
        return self._start

    @property
    def end_frame(self) -> int:
        return self._end

    def _track_rect(self) -> QRect:
        m = 14
        return QRect(m, 12, max(10, self.width() - 2 * m), 18)

    def _frame_to_x(self, f: int) -> int:
        r = self._track_rect()
        return r.left() + int(round((f / max(1, self._total)) * r.width()))

    def _x_to_frame(self, x: int) -> int:
        r = self._track_rect()
        ratio = max(0.0, min(1.0, (x - r.left()) / max(1, r.width())))
        return int(round(ratio * self._total))

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self._track_rect()
        # Background track
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor("#2d3748")))
        p.drawRoundedRect(r, 6, 6)
        # Selected window
        x0 = self._frame_to_x(self._start)
        x1 = self._frame_to_x(self._end)
        sel = QRect(x0, r.top(), max(4, x1 - x0), r.height())
        p.setBrush(QBrush(QColor("#3182ce")))
        p.drawRoundedRect(sel, 4, 4)
        p.setPen(QPen(QColor("#90cdf4"), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(sel, 4, 4)
        # Handles
        cy = r.center().y()
        for hx in (x0, x1):
            p.setPen(QPen(QColor("#1a202c"), 2))
            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawEllipse(hx - 7, cy - 7, 14, 14)

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        x = int(event.position().x())
        x0 = self._frame_to_x(self._start)
        x1 = self._frame_to_x(self._end)
        if abs(x - x0) <= 12:
            self._drag_mode = "left"
        elif abs(x - x1) <= 12:
            self._drag_mode = "right"
        elif x0 < x < x1:
            self._drag_mode = "window"
        else:
            # Click outside: center window around click
            span = self._end - self._start
            f = self._x_to_frame(x)
            ns = max(0, min(f - span // 2, self._total - span))
            self._start, self._end = ns, ns + span
            self.update()
            self.range_changed.emit(self._start, self._end)
            self._drag_mode = "window"
        self._drag_anchor_x = x
        self._drag_orig = (self._start, self._end)

    def mouseMoveEvent(self, event) -> None:
        if not self._drag_mode:
            return
        x = int(event.position().x())
        f = self._x_to_frame(x)
        if self._drag_mode == "left":
            ns = max(0, min(f, self._end - self._min_span))
            ne = self._end
            if ne - ns > self._max_span:
                ne = min(self._total, ns + self._max_span)
            self._start, self._end = ns, ne
        elif self._drag_mode == "right":
            ne = max(self._start + self._min_span, min(f, self._total))
            ns = self._start
            if ne - ns > self._max_span:
                ns = max(0, ne - self._max_span)
            self._start, self._end = ns, ne
        elif self._drag_mode == "window":
            os_, oe = self._drag_orig
            span = oe - os_
            df = self._x_to_frame(x) - self._x_to_frame(self._drag_anchor_x)
            ns = max(0, min(os_ + df, self._total - span))
            self._start, self._end = ns, ns + span
        self.update()
        self.range_changed.emit(self._start, self._end)

    def mouseReleaseEvent(self, _event) -> None:
        self._drag_mode = None


class TrimMotionDialog(QDialog):
    """Interactive frame-range trimmer with live 3D loop preview."""

    def __init__(
        self,
        title: str,
        pixmaps: list[QPixmap],
        step: int,
        total_frames: int,
        max_frames: int,
        raw_motion: bytes | None = None,
        parent: QWidget | None = None,
        gl_frames: list[list[tuple]] | None = None,
    ):
        super().__init__(parent)
        self.setWindowTitle(f"Adaptar movimiento — {title}")
        self.resize(440, 560)
        self._pixmaps = pixmaps
        self._gl_frames = gl_frames or []
        self._gl_bounds_init = False
        self._step = max(1, int(step))
        self._total_frames = max(1, int(total_frames))
        self._max_frames = max(12, min(int(max_frames), self._total_frames))
        self._raw_motion = raw_motion
        self._playing = True
        self._cur_idx = 0

        layout = QVBoxLayout(self)
        if self._gl_frames:
            self.gl_view: GLViewport | None = GLViewport()
            self.gl_view.setMinimumSize(240, 260)
            self.preview: _ScaledPreviewLabel | None = None
            layout.addWidget(self.gl_view, 1)
        else:
            self.gl_view = None
            self.preview = _ScaledPreviewLabel()
            self.preview.setMinimumSize(240, 260)
            layout.addWidget(self.preview, 1)

        self.info_label = QLabel("")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.info_label)

        self.slider = _RangeSlider(self._total_frames, self._max_frames, min_frames=12)
        self.slider.range_changed.connect(self._on_range_changed)
        layout.addWidget(self.slider)

        ctrl_row = QHBoxLayout()
        self.play_btn = QPushButton("⏸ Pausa")
        self.play_btn.setFixedWidth(90)
        self.play_btn.clicked.connect(self._toggle_play)
        self.recenter_chk = QCheckBox("Centrar posición inicial (X/Z)")
        self.recenter_chk.setChecked(True)
        self.recenter_chk.toggled.connect(lambda _v: self._update_info())
        ctrl_row.addWidget(self.play_btn)
        ctrl_row.addStretch(1)
        ctrl_row.addWidget(self.recenter_chk)
        layout.addLayout(ctrl_row)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        ok_btn = QPushButton("Aplicar recorte")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(ok_btn)
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)

        self._timer = QTimer(self)
        self._timer.setInterval(62)  # ~1.60x speed (100ms / 1.60)
        self._timer.timeout.connect(self._on_tick)
        self._update_info()
        self._show_frame(0)
        self._timer.start()

    @property
    def selected_range(self) -> tuple[int, int, bool]:
        return (self.slider.start_frame, self.slider.end_frame, self.recenter_chk.isChecked())

    def _frame_count(self) -> int:
        return len(self._gl_frames) if self._gl_frames else len(self._pixmaps)

    def _key_bounds(self) -> tuple[int, int]:
        n = self._frame_count()
        if n == 0:
            return (0, 0)
        k0 = max(0, min(self.slider.start_frame // self._step, n - 1))
        k1 = max(k0, min(self.slider.end_frame // self._step, n - 1))
        return (k0, k1)

    def _on_range_changed(self, _s: int, _e: int) -> None:
        k0, k1 = self._key_bounds()
        if not (k0 <= self._cur_idx <= k1):
            self._cur_idx = k0
        self._show_frame(self._cur_idx)
        self._update_info()

    def _update_info(self) -> None:
        s, e = self.slider.start_frame, self.slider.end_frame
        dur = e - s
        size_txt = ""
        if self._raw_motion is not None:
            try:
                from tools.move_viewer.trim_motion import estimate_trimmed_size
                sz = estimate_trimmed_size(self._raw_motion, s, e, recenter_xz=self.recenter_chk.isChecked())
                size_txt = f" | Tamaño: {sz} B (orig: {len(self._raw_motion)} B)"
            except Exception:
                pass
        warn = " (muy corto)" if dur < 45 else ""
        self.info_label.setText(
            f"Tramo: frame {s} → {e} | Duración: {dur} / máx. {self._max_frames} frames{warn}{size_txt}"
        )

    def _toggle_play(self) -> None:
        self._playing = not self._playing
        if self._playing:
            self.play_btn.setText("⏸ Pausa")
            self._timer.start()
        else:
            self.play_btn.setText("▶ Play")
            self._timer.stop()

    def _on_tick(self) -> None:
        if self._frame_count() == 0:
            return
        k0, k1 = self._key_bounds()
        self._cur_idx = k0 if self._cur_idx >= k1 else self._cur_idx + 1
        self._show_frame(self._cur_idx)

    def _show_frame(self, idx: int) -> None:
        if self.gl_view is not None and 0 <= idx < len(self._gl_frames):
            reset = not self._gl_bounds_init
            self.gl_view.set_actors(self._gl_frames[idx], reset_bounds=reset)
            self._gl_bounds_init = True
        elif self.preview is not None and 0 <= idx < len(self._pixmaps):
            self.preview.setPixmap(self._pixmaps[idx])
