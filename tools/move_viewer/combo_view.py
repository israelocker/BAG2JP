"""Combos view of the move viewer: BAG2 level grid, BAG1 reference ladder and BAG1 origin cells.

The data functions are pure (no Qt) so tests can check them; ComboView only shows their rows.
BAG2 request numbers per level and Dance View letters come from the Dance View screen; the slot of
each request is read from the extracted exe table (move_tables.resolve_slot), never retyped here.
The BAG1 origin column is the import plan of tools/bag1import/anim_remap.py (b1_path), not a game
dump: it says which BAG1 cell's animation each BAG2 box plays for a BAG1-imported character.
"""
from __future__ import annotations

import logging
import re
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from types import ModuleType
from typing import Mapping

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QSlider, QSplitter, QTableWidget,
                               QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)
from tools.move_viewer.anim_view import AnimationView

logger = logging.getLogger("move_viewer.combo_view")

REMAP_DIR = Path(__file__).resolve().parents[1] / "bag1import"
LEVEL_LENGTHS = (4, 6, 6, 6, 8, 6, 4, 2)       # requests per BAG2 level L0..L7 (last one is FINISH)
LEVEL_START_BAR = (0, 0, 0, 0, 0, 2, 4, 6)     # first active bar (compas) of each level
# Dance View letter -> request, in the order the screen shows them (letter = request number).
DANCE_VIEW_LETTERS = ("A23 B17 C11 D5 E1 F24 G18 H12 I6 J2 K31 L25 M19 N13 O7 P3 Q32 R26 S20 T14 "
                      "U8 V37 W33 X27 Y21 Z15 AA9 BB38 CC34 DD28 EE41 FF39 GG35 HH29")
FINISH_NOTE = "FINISH -> Groovin' si quedan >=4 tiempos, si no POSE"
# BAG1 characters imported into BAG2 with the shared scaled-grid plan (character names as in the exe).
BAG1_IMPORTED = frozenset({"HEAT", "STRIKE", "BI-O"})
BAG1_LAST_BAR = 7                               # bar 7 holds the level's FINISH ("double") cell
BAG1_LEVELS = 7                                 # BAG1 levels L0..L6, FINISH7..FINISH1


def dance_view_labels() -> dict[int, str]:
    """Request -> Dance View letter(s) (A..Z, AA..HH) for the 34 non-FINISH grid requests."""
    pairs = re.findall(r"([A-Z]+)(\d+)", DANCE_VIEW_LETTERS)
    return {int(request): letter for letter, request in pairs}


def level_requests() -> list[list[int]]:
    """Requests of each BAG2 level: L0 1-4, L1 5-10 ... L7 41-42."""
    levels, first = [], 1
    for length in LEVEL_LENGTHS:
        levels.append(list(range(first, first + length)))
        first += length
    return levels


@dataclass(frozen=True)
class ComboRow:
    """One box of the BAG2 grid. bag1_* stay empty for characters without a BAG1 origin."""
    level: int
    bar: int
    request: int
    label: str
    slot: int | None
    finish: bool
    note: str
    bag1_cell: str = ""
    bag1_anim: int | None = None


def bag1_cell_label(bar: int, level: int) -> str:
    """BAG1 cell name: A..Z, ZZ, ZZZ for bars 0-6 (index follows the BAG1 request order), FINISHn at bar 7."""
    if bar == BAG1_LAST_BAR:
        return f"FINISH{BAG1_LEVELS - level}"
    index = bar * (bar + 1) // 2 + (bar - level) + 1
    return chr(ord("A") + index - 1) if index <= 26 else "Z" * (index - 25)


def bag1_ladder() -> list[tuple[int, list[str]]]:
    """BAG1 reference: per level L0..L6 the cell names left to right, FINISH last."""
    return [(level, [bag1_cell_label(bar, level) for bar in range(level, BAG1_LAST_BAR)]
             + [bag1_cell_label(BAG1_LAST_BAR, level)]) for level in range(BAG1_LEVELS)]


def bag1_ladder_text() -> str:
    """Printable BAG1 ladder plus the maximum combo (first step is always A, the clap)."""
    lines = [f"L{level}: " + " ".join(cells[:-1]) + f" | {cells[-1]}" for level, cells in bag1_ladder()]
    maximum = [bag1_cell_label(bar, bar) for bar in range(BAG1_LAST_BAR)] + [bag1_cell_label(BAG1_LAST_BAR, 6)]
    return "BAG1 (referencia, PCSX-Redux)\n" + "\n".join(lines) + "\nCombo maximo: " + " ".join(maximum)


@lru_cache(maxsize=1)
def load_remap() -> ModuleType | None:
    """Import tools/bag1import/anim_remap.py (it needs its own folder on sys.path); None if unavailable."""
    if str(REMAP_DIR) not in sys.path:
        sys.path.insert(0, str(REMAP_DIR))
    try:
        import anim_remap
    except (ImportError, OSError, ValueError) as error:
        logger.warning("BAG1 origin unavailable: %s", error)
        return None
    return anim_remap


def bag2_rows(request_slot: Mapping[str, int], character: str | None = None) -> list[ComboRow]:
    """Grid rows for one character; request_slot is tables['global']['request_slot'] (str keys)."""
    labels = dance_view_labels()
    remap = load_remap() if character in BAG1_IMPORTED else None
    rows: list[ComboRow] = []
    for level, requests in enumerate(level_requests()):
        path = remap.B1_PATHS[level] if remap else []
        for index, request in enumerate(requests):
            finish = index == len(requests) - 1
            cell, anim = "", None
            if path:
                cell = bag1_cell_label(*path[index])
                anim = remap.b1_anim(path[index], path[index - 1] if index else None)
            rows.append(ComboRow(level, LEVEL_START_BAR[level] + index, request,
                                 f"FINISH{len(LEVEL_LENGTHS) - level}" if finish else labels[request],
                                 request_slot.get(str(request)), finish,
                                 FINISH_NOTE if finish else "", cell, anim))
    return rows


COLUMNS = ("Level", "Bar", "Request", "Label", "Slot", "BAG1 origin", "BAG1 anim", "Note")


def sequence_frame_to_step(step_frames: list[int], global_frame: int) -> tuple[int, int]:
    """Map a global timeline frame across a combo sequence to (step_index, local_frame)."""
    if not step_frames:
        return (0, 0)
    total = sum(max(1, f) for f in step_frames)
    pos = max(0, min(global_frame, total - 1))
    acc = 0
    for idx, length in enumerate(step_frames):
        span = max(1, length)
        if pos < acc + span:
            return (idx, pos - acc)
        acc += span
    return (len(step_frames) - 1, max(1, step_frames[-1]) - 1)


class _StepButton(QPushButton):
    """Clickable, draggable and drop-enabled step block in the combo sequence timeline."""
    slot_dropped = Signal(int, int)    # (step_index, new_slot)
    step_reordered = Signal(int, int)  # (from_index, to_index)
    step_hover_shift = Signal(int)     # (target_index) while dragging another step
    MIME_STEP = "application/x-bag2-step-index"

    def __init__(self, step_index: int, text: str) -> None:
        super().__init__(text)
        self._step_index = step_index
        self._drag_start = None
        self.setAcceptDrops(True)
        self.setCheckable(True)
        self.setMinimumHeight(34)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if (
            self._drag_start is not None
            and (event.buttons() & Qt.MouseButton.LeftButton)
        ):
            from PySide6.QtCore import QMimeData
            from PySide6.QtGui import QDrag
            from PySide6.QtWidgets import QApplication
            if (event.position().toPoint() - self._drag_start).manhattanLength() >= QApplication.startDragDistance():
                drag = QDrag(self)
                mime = QMimeData()
                mime.setData(self.MIME_STEP, str(self._step_index).encode("ascii"))
                drag.setMimeData(mime)
                drag.setPixmap(self.grab())
                drag.setHotSpot(self._drag_start)
                self.setStyleSheet("QPushButton { border: 2px dashed #4299e1; opacity: 0.4; }")
                drag.exec(Qt.DropAction.MoveAction)
                self.setStyleSheet("")
                self._drag_start = None
                return
        super().mouseMoveEvent(event)

    def dragEnterEvent(self, event) -> None:
        md = event.mimeData()
        if md.hasFormat(self.MIME_STEP):
            event.acceptProposedAction()
            self.step_hover_shift.emit(self._step_index)
            return
        if md.hasText() or md.hasFormat("application/x-qabstractitemmodeldatalist"):
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        md = event.mimeData()
        if md.hasFormat(self.MIME_STEP):
            raw = bytes(md.data(self.MIME_STEP)).decode("ascii", errors="ignore").strip()
            if raw.isdigit():
                src_idx = int(raw)
                self.step_reordered.emit(src_idx, self._step_index)
                event.acceptProposedAction()
                return
        text = md.text().strip()
        if text.isdigit():
            self.slot_dropped.emit(self._step_index, int(text))
            event.acceptProposedAction()
            return
        # Fallback: parse slot from Moves tree drag if available
        src = event.source()
        if src is not None and hasattr(src, "currentItem"):
            item = src.currentItem()
            if item is not None:
                data = item.data(0, Qt.ItemDataRole.UserRole)
                if isinstance(data, dict) and data.get("slot") is not None:
                    self.slot_dropped.emit(self._step_index, int(data["slot"]))
                    event.acceptProposedAction()


class ComboView(QWidget):
    """3-panel combo sequence editor:
    Left: mini preview + draggable moves tree
    Center: pre-cached sequence player + step blocks + centered Play/Pause + scrubber + Save/Discard
    Right: character picker + clean sequences table (1 row per level sequence).
    """
    slot_selected = Signal(str, int)
    sequence_frame_changed = Signal(str, int, int)  # (character, slot, local_frame)
    save_requested = Signal(str, list)  # (character, [(target_slot, source_slot), ...])

    def __init__(self, characters_dir: Path | None = None) -> None:
        super().__init__()
        self._characters_dir = characters_dir or (Path(__file__).resolve().parents[2] / "assets/archive/characters")
        self._request_slot: Mapping[str, int] = {}
        self._tables: Mapping = {}
        self._rows: list[ComboRow] = []
        self._sequences: list[tuple[int, list[ComboRow]]] = []
        self._orig_steps: list[dict] = []
        self._seq_steps: list[dict] = []
        self._step_counts: list[int] = []
        self._step_buttons: list[_StepButton] = []
        self._playing = False
        self._global_frame = 0
        self._total_frames = 1

        self._timer = QTimer(self)
        self._timer.setInterval(50)  # 20 keyframes/s (step=3 -> 60 game fps)
        self._timer.timeout.connect(self._on_tick)

        # --- LEFT PANEL: Mini display (top 50%) + Draggable Moves Tree (bottom 50%) ---
        left_split = QSplitter(Qt.Orientation.Vertical)
        self.mini_view = AnimationView(self._characters_dir)
        self.mini_view.setMinimumSize(200, 160)
        self.moves_tree = QTreeWidget()
        self.moves_tree.setHeaderLabels(["Move", "Code", "Slot", "Frames"])
        self.moves_tree.setColumnWidth(0, 210)
        self.moves_tree.setColumnWidth(1, 55)
        self.moves_tree.setColumnWidth(2, 48)
        self.moves_tree.setColumnWidth(3, 55)
        self.moves_tree.setDragEnabled(True)
        self.moves_tree.currentItemChanged.connect(self._on_tree_move)
        left_split.addWidget(self.mini_view)
        left_split.addWidget(self.moves_tree)
        left_split.setSizes([240, 260])

        # --- CENTER PANEL: Pre-cached sequence display + Step blocks + Play/Pause + Scrubber + Save/Discard ---
        center_w = QWidget()
        center_l = QVBoxLayout(center_w)
        self.seq_view = AnimationView(self._characters_dir)
        self.seq_view.setMinimumSize(320, 260)
        self.seq_view.speed_slider.setValue(160)
        self.seq_view.speed_slider.valueChanged.connect(self._sync_timer_speed)
        self._sync_timer_speed()
        center_l.addWidget(self.seq_view, 1)

        self.steps_layout = QHBoxLayout()
        self.steps_layout.setSpacing(4)
        center_l.addLayout(self.steps_layout)

        play_row = QHBoxLayout()
        play_row.addStretch(1)
        self.play_btn = QPushButton("▶ Play")
        self.play_btn.setFixedWidth(96)
        self.play_btn.clicked.connect(self.toggle_play)
        play_row.addWidget(self.play_btn)
        play_row.addStretch(1)
        center_l.addLayout(play_row)

        scrub_row = QHBoxLayout()
        self.scrubber = QSlider(Qt.Orientation.Horizontal)
        self.scrubber.setRange(0, 0)
        self.scrubber.sliderMoved.connect(self._on_scrub)
        self.scrubber.valueChanged.connect(self._on_slider_value)
        self.seq_status = QLabel("Paso 0/0 | 0 / 0")
        scrub_row.addWidget(self.scrubber, 1)
        scrub_row.addWidget(self.seq_status)
        center_l.addLayout(scrub_row)

        action_row = QHBoxLayout()
        action_row.addStretch(1)
        self.save_btn = QPushButton("Guardar ajustes")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self._on_save)
        self.discard_btn = QPushButton("Descartar")
        self.discard_btn.setEnabled(False)
        self.discard_btn.clicked.connect(self._on_discard)
        action_row.addWidget(self.save_btn)
        action_row.addWidget(self.discard_btn)
        action_row.addStretch(1)
        center_l.addLayout(action_row)

        # --- RIGHT PANEL: BAG1 / BAG2 Tree of Character Sequences ---
        right_w = QWidget()
        right_l = QVBoxLayout(right_w)
        # Keep hidden picker for backward compatibility with existing tests/set_character()
        self.picker = QComboBox()
        self.picker.hide()
        self.picker.currentTextChanged.connect(self.refresh)
        self.table = QTreeWidget()
        self.table.setHeaderLabels(["Secuencia", "Pasos", "Movimientos (Code)"])
        self.table.currentItemChanged.connect(self._on_seq_tree_item)
        right_l.addWidget(self.table, 1)

        io_row = QHBoxLayout()
        self.export_btn = QPushButton("Exportar config...")
        self.export_btn.clicked.connect(self._on_export_config)
        self.import_btn = QPushButton("Importar config...")
        self.import_btn.clicked.connect(self._on_import_config)
        self.integrate_btn = QPushButton("Integrar al juego")
        self.integrate_btn.clicked.connect(self._on_integrate_game)
        io_row.addWidget(self.export_btn)
        io_row.addWidget(self.import_btn)
        io_row.addWidget(self.integrate_btn)
        right_l.addLayout(io_row)
        self._active_char = ""
        self._active_bag1_folder: str | None = None
        self._bag1_chars: list[tuple[int, str, str]] = [
            (0, "HEAT", "heat"),
            (1, "STRIKE", "strike"),
            (2, "FRIDA", "frida"),
            (9, "GAS-O", "bi_o"),
        ]
        self._bag1_source_fn = None

        main_split = QSplitter(Qt.Orientation.Horizontal)
        main_split.addWidget(left_split)
        main_split.addWidget(center_w)
        main_split.addWidget(right_w)
        main_split.setSizes([280, 480, 340])

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addWidget(main_split, 1)

    def set_tables(self, tables: Mapping) -> None:
        """Load the character list, moves tree, and global request->slot table."""
        self._tables = tables
        self._request_slot = tables.get("global", {}).get("request_slot", {})
        self.picker.blockSignals(True)
        self.picker.clear()
        self.picker.addItems([char["name"] for char in tables.get("characters", [])])
        self.picker.blockSignals(False)
        self._populate_moves_tree()
        self.refresh(self.picker.currentText())

    def set_bag1_source_resolver(self, fn) -> None:
        self._bag1_source_fn = fn

    def _populate_moves_tree(self) -> None:
        self.moves_tree.clear()
        bag1_root = QTreeWidgetItem(self.moves_tree, ["BAG1"])
        bag2_root = QTreeWidgetItem(self.moves_tree, ["BAG2"])
        by_id = {char["id"]: char for char in self._tables.get("characters", [])}
        for char_id, display_name, folder in self._bag1_chars:
            base = by_id.get(char_id)
            if base is None:
                continue
            char_item = QTreeWidgetItem(bag1_root, [f"{char_id:2d} {display_name}"])
            roles: dict[str, QTreeWidgetItem] = {}
            for move in base.get("moves", []):
                role = move.get("role", "Other")
                role_item = roles.get(role)
                if role_item is None:
                    role_item = roles[role] = QTreeWidgetItem(char_item, [role])
                item = QTreeWidgetItem(role_item, [
                    str(move.get("label", "")),
                    str(move.get("request", "")),
                    str(move.get("slot", "")),
                    str(move.get("frames_a", "")),
                ])
                item.setData(0, Qt.ItemDataRole.UserRole, dict(move, character=f"{display_name} (BAG1)", bag1_folder=folder))
        for char in self._tables.get("characters", []):
            char_item = QTreeWidgetItem(bag2_root, [f"{char['id']:2d} {char['name']}"])
            roles = {}
            for move in char.get("moves", []):
                role = move.get("role", "Other")
                role_item = roles.get(role)
                if role_item is None:
                    role_item = roles[role] = QTreeWidgetItem(char_item, [role])
                item = QTreeWidgetItem(role_item, [
                    str(move.get("label", "")),
                    str(move.get("request", "")),
                    str(move.get("slot", "")),
                    str(move.get("frames_a", "")),
                ])
                item.setData(0, Qt.ItemDataRole.UserRole, dict(move, character=char["name"], bag1_folder=None))
        bag1_root.setExpanded(True)
        bag2_root.setExpanded(True)

    def _on_tree_move(self, item: QTreeWidgetItem | None, _prev=None) -> None:
        if item is None:
            return
        move = item.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(move, dict) or move.get("slot") is None:
            return
        folder = move.get("bag1_folder")
        if folder and self._bag1_source_fn is not None:
            src = self._bag1_source_fn(folder)
            if src is not None:
                self.mini_view.show_source(src, int(move["slot"]))
                return
        self.mini_view.show_motion(move["character"], int(move["slot"]))

    def set_character(self, name: str) -> None:
        if name and self.picker.findText(name) >= 0:
            self.picker.setCurrentText(name)

    def refresh(self, _character: str = "") -> None:
        self.stop_sequence()
        self.table.blockSignals(True)
        self.table.clear()
        bag1_root = QTreeWidgetItem(self.table, ["BAG1"])
        bag2_root = QTreeWidgetItem(self.table, ["BAG2"])
        by_id = {char["id"]: char for char in self._tables.get("characters", [])}

        saved_map = self._load_saved_sequences()

        def add_char_sequences(parent: QTreeWidgetItem, label: str, char_name: str, bag1_folder: str | None, char_obj: dict) -> None:
            c_item = QTreeWidgetItem(parent, [label])
            rows = bag2_rows(self._request_slot, char_name)
            for lv in sorted({r.level for r in rows}):
                seq_rows = [r for r in rows if r.level == lv and r.slot is not None]
                seq_key = f"{bag1_folder or 'bag2'}:{char_name}:L{lv}"
                saved_steps = saved_map.get(seq_key)
                if saved_steps:
                    saved_steps = [
                        {
                            "label": self._slot_label(s["slot"]) if str(s.get("label", "")).startswith("slot ") else s["label"],
                            "slot": int(s["slot"]),
                            "orig_slot": int(s["slot"]),
                            "base_slot": int(s.get("base_slot", r.slot)),
                            **({"trim": s["trim"]} if s.get("trim") else {}),
                        }
                        for s, r in zip(saved_steps, seq_rows)
                    ]
                    summary = " | ".join(f"{self._slot_role_label(s['slot'])}({self._slot_code(s['slot'])})" for s in saved_steps)
                else:
                    summary = " | ".join(f"{self._slot_role_label(r.slot)}({self._slot_code(r.slot)})" for r in seq_rows)
                s_item = QTreeWidgetItem(c_item, [f"Nivel L{lv}", f"{len(seq_rows)} pasos", summary])
                s_item.setData(0, Qt.ItemDataRole.UserRole, {
                    "character": char_name,
                    "bag1_folder": bag1_folder,
                    "level": lv,
                    "seq_key": seq_key,
                    "rows": seq_rows,
                    "saved_steps": saved_steps,
                })

            # Add all non-Grid/non-Finish role groups so every character move can be reassigned
            by_role: dict[str, list[dict]] = {}
            for move in char_obj.get("moves", []):
                role = str(move.get("role", ""))
                if role in ("Grid", "Finish/Groovin") or move.get("slot") is None:
                    continue
                by_role.setdefault(role, []).append(move)
            for role, moves in by_role.items():
                seq_key = f"{bag1_folder or 'bag2'}:{char_name}:R:{role}"
                role_steps = [
                    {
                        "label": str(m.get("label", f"slot {m['slot']}")),
                        "slot": int(m["slot"]),
                        "orig_slot": int(m["slot"]),
                        "base_slot": int(m["slot"]),
                    }
                    for m in moves
                ]
                saved_steps = saved_map.get(seq_key)
                if saved_steps and len(saved_steps) == len(role_steps):
                    saved_steps = [
                        {
                            "label": self._slot_label(s["slot"]) if str(s.get("label", "")).startswith("slot ") else s["label"],
                            "slot": int(s["slot"]),
                            "orig_slot": int(s["slot"]),
                            "base_slot": int(s.get("base_slot", base["base_slot"])),
                            **({"trim": s["trim"]} if s.get("trim") else {}),
                        }
                        for s, base in zip(saved_steps, role_steps)
                    ]
                    summary = " | ".join(f"{self._slot_role_label(s['slot'])}({self._slot_code(s['slot'])})" for s in saved_steps)
                else:
                    saved_steps = None
                    summary = " | ".join(f"{self._slot_role_label(s['slot'])}({self._slot_code(s['slot'])})" for s in role_steps)
                s_item = QTreeWidgetItem(c_item, [role, f"{len(role_steps)} pasos", summary])
                s_item.setData(0, Qt.ItemDataRole.UserRole, {
                    "character": char_name,
                    "bag1_folder": bag1_folder,
                    "level": None,
                    "seq_key": seq_key,
                    "rows": [],
                    "role_steps": role_steps,
                    "saved_steps": saved_steps,
                })

        for char_id, display_name, folder in self._bag1_chars:
            if char_id in by_id:
                add_char_sequences(bag1_root, f"{char_id:2d} {display_name}", display_name, folder, by_id[char_id])
        for char in self._tables.get("characters", []):
            add_char_sequences(bag2_root, f"{char['id']:2d} {char['name']}", char["name"], None, char)

        bag1_root.setExpanded(True)
        bag2_root.setExpanded(True)
        self.table.resizeColumnToContents(0)
        self.table.resizeColumnToContents(1)
        self.table.blockSignals(False)
        self._orig_steps = []
        self._seq_steps = []
        self._step_counts = []
        self._rebuild_step_buttons()
        self._update_dirty_buttons()

    def _saved_sequences_path(self) -> Path:
        return Path(__file__).resolve().parents[2] / "_work" / "move_viewer_saved_sequences.json"

    def _load_saved_sequences(self) -> dict[str, list[dict]]:
        path = self._saved_sequences_path()
        if not path.is_file():
            return {}
        try:
            import json
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _persist_saved_sequence(self, seq_key: str, steps: list[dict]) -> None:
        import json
        path = self._saved_sequences_path()
        data = self._load_saved_sequences()
        data[seq_key] = [
            {
                "label": s["label"],
                "slot": int(s["slot"]),
                "orig_slot": int(s["slot"]),
                "base_slot": int(s.get("base_slot", s["orig_slot"])),
                **({"trim": s["trim"]} if s.get("trim") else {}),
            }
            for s in steps
        ]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def _on_export_config(self) -> None:
        import json
        data = self._load_saved_sequences()
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar configuración de secuencias",
            str(self._saved_sequences_path().parent / "combos_config.json"),
            "JSON (*.json)",
        )
        if not out_path:
            return
        Path(out_path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        self.seq_status.setText(f"Exportadas {len(data)} secuencia(s) a {Path(out_path).name}")

    def _on_import_config(self) -> None:
        import json
        in_path, _ = QFileDialog.getOpenFileName(
            self,
            "Importar configuración de secuencias",
            str(self._saved_sequences_path().parent),
            "JSON (*.json)",
        )
        if not in_path:
            return
        try:
            incoming = json.loads(Path(in_path).read_text(encoding="utf-8"))
            if not isinstance(incoming, dict):
                raise ValueError("El archivo JSON debe contener un objeto de secuencias")
            merged = self._load_saved_sequences()
            count = 0
            for k, steps in incoming.items():
                if isinstance(k, str) and isinstance(steps, list) and all(isinstance(s, dict) and "slot" in s for s in steps):
                    merged[k] = [
                        {
                            "label": str(s.get("label") or self._slot_label(s["slot"])),
                            "slot": int(s["slot"]),
                            "orig_slot": int(s["slot"]),
                        }
                        for s in steps
                    ]
                    count += 1
            path = self._saved_sequences_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
            self.refresh()
            self.seq_status.setText(f"Importadas {count} secuencia(s) desde {Path(in_path).name}")
        except Exception as error:
            self.seq_status.setText(f"Error al importar: {error}")

    def _on_integrate_game(self) -> None:
        from tools.move_viewer.integrate_game import (
            find_game_exe,
            integrate_saved_sequences,
            set_game_exe,
        )
        game_exe = find_game_exe()
        if game_exe is None:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle("Ejecutable del juego no encontrado")
            box.setText(
                "No se encontró el ejecutable del juego (BAG2JP.exe).\n"
                "Ubica el archivo BAG2JP.exe para integrar las secuencias."
            )
            locate_btn = box.addButton("Ubicar ejecutable...", QMessageBox.ButtonRole.AcceptRole)
            box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is not locate_btn:
                return
            chosen, _ = QFileDialog.getOpenFileName(
                self,
                "Ubicar ejecutable del juego (BAG2JP.exe)",
                "",
                "Ejecutable (*.exe)",
            )
            if not chosen:
                return
            game_exe = Path(chosen)
            set_game_exe(game_exe)
        try:
            notes = integrate_saved_sequences(game_exe, self._load_saved_sequences(), self._request_slot)
            QMessageBox.information(
                self,
                "Integración completada",
                f"Juego: {game_exe}\n\n" + "\n".join(f"• {n}" for n in notes),
            )
            self.seq_status.setText("Secuencias integradas al juego")
        except Exception as error:
            QMessageBox.critical(self, "Error al integrar", str(error))
            self.seq_status.setText(f"Error al integrar: {error}")

    def _on_seq_tree_item(self, item: QTreeWidgetItem | None, _prev=None) -> None:
        if item is None:
            return
        payload = item.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(payload, dict):
            return
        self.stop_sequence()
        self._active_seq_item = item
        self._active_seq_key = payload.get("seq_key")
        self._active_char = payload["character"]
        self._active_bag1_folder = payload["bag1_folder"]
        saved_steps = payload.get("saved_steps")
        role_steps = payload.get("role_steps")
        if saved_steps:
            self._orig_steps = [
                {
                    "label": s["label"],
                    "slot": int(s["slot"]),
                    "orig_slot": int(s["slot"]),
                    "base_slot": int(s.get("base_slot", s["slot"])),
                    **({"trim": s["trim"]} if s.get("trim") else {}),
                }
                for s in saved_steps
            ]
        elif role_steps:
            self._orig_steps = [dict(s) for s in role_steps]
        else:
            seq_rows = payload["rows"]
            self._orig_steps = [
                {
                    "label": r.label,
                    "slot": int(r.slot),
                    "orig_slot": int(r.slot),
                    "base_slot": int(r.slot),
                }
                for r in seq_rows if r.slot is not None
            ]
        self._seq_steps = [dict(s) for s in self._orig_steps]
        self._load_current_sequence(auto_play=True)
        if self._seq_steps:
            self.slot_selected.emit(self._active_char, self._seq_steps[0]["slot"])

    def _load_current_sequence(self, *, auto_play: bool = False) -> None:
        self.stop_sequence()
        char = self._active_char or self.picker.currentText()
        slots = [s["slot"] for s in self._seq_steps]
        trims = [s.get("trim") for s in self._seq_steps]
        if not slots:
            self._step_counts = []
        elif self._active_bag1_folder and self._bag1_source_fn is not None:
            src = self._bag1_source_fn(self._active_bag1_folder)
            self._step_counts = (
                self.seq_view.load_source_sequence(self._active_bag1_folder, src, slots, trims=trims)
                if src is not None else []
            )
        else:
            self._step_counts = self.seq_view.load_sequence(char, slots, trims=trims)
        self._rebuild_step_buttons()
        self._global_frame = 0
        self._sync_timeline_ui(emit=True)
        self._update_dirty_buttons()
        if auto_play and self._total_frames > 1:
            self.toggle_play()

    def _slot_code(self, slot: int) -> str:
        slot = int(slot)
        for req, s in self._request_slot.items():
            if s is not None and int(s) == slot:
                return str(req)
        for char in self._tables.get("characters", []):
            for move in char.get("moves", []):
                if move.get("slot") is not None and int(move["slot"]) == slot:
                    return str(move.get("request", "-"))
        return "-"

    def _slot_move_info(self, slot: int) -> tuple[str, str, str, str]:
        """Return (tree_label, role, code, frames) for `slot` from move tables."""
        slot = int(slot)
        chars = self._tables.get("characters", [])
        ordered = sorted(chars, key=lambda c: 0 if c.get("name") == self._active_char else 1)
        for char in ordered:
            for move in char.get("moves", []):
                if move.get("slot") is not None and int(move["slot"]) == slot:
                    return (
                        str(move.get("label", f"slot {slot}")),
                        str(move.get("role", "-")),
                        str(move.get("request", "-")),
                        str(move.get("frames_a", "-")),
                    )
        return (f"slot {slot}", "-", self._slot_code(slot), "-")

    def _rebuild_step_buttons(self) -> None:
        while self.steps_layout.count():
            item = self.steps_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._step_buttons = []
        for idx, step in enumerate(self._seq_steps):
            modified = (step["slot"] != step["orig_slot"]) or (step.get("trim") != self._orig_steps[idx].get("trim") if idx < len(self._orig_steps) else False)
            tag = "*" if modified else ""
            tree_label, role, code, frames = self._slot_move_info(step["slot"])
            trim = step.get("trim")
            frames_txt = f"{int(trim[1]) - int(trim[0])} (rec. {trim[0]}-{trim[1]})" if trim else frames
            text = (
                f"{idx + 1}. {tree_label}{tag}\n"
                f"{role}\n"
                f"Code: {code}\n"
                f"Slot: {step['slot']}\n"
                f"Frames: {frames_txt}"
            )
            btn = _StepButton(idx, text)
            btn.setMinimumHeight(92)
            btn.clicked.connect(lambda _checked=False, i=idx: self._jump_to_step(i))
            btn.slot_dropped.connect(self._replace_step_slot)
            btn.step_reordered.connect(self._reorder_step)
            btn.step_hover_shift.connect(self._live_shift_step)
            self.steps_layout.addWidget(btn)
            self._step_buttons.append(btn)
        self._total_frames = max(1, sum(max(1, c) for c in self._step_counts)) if self._step_counts else 1
        self.scrubber.blockSignals(True)
        self.scrubber.setRange(0, max(0, self._total_frames - 1))
        self.scrubber.setValue(0)
        self.scrubber.blockSignals(False)

    def _slot_role_label(self, slot: int) -> str:
        slot = int(slot)
        for char in self._tables.get("characters", []):
            for move in char.get("moves", []):
                if move.get("slot") is not None and int(move["slot"]) == slot:
                    role = str(move.get("role", ""))
                    if role.startswith("Finish"):
                        return "Finish"
                    return role or str(move.get("label", f"slot {slot}"))
        return f"slot {slot}"

    def _slot_label(self, slot: int) -> str:
        slot = int(slot)
        for r in bag2_rows(self._request_slot, self._active_char or None):
            if r.slot is not None and int(r.slot) == slot:
                return r.label
        for char in self._tables.get("characters", []):
            for move in char.get("moves", []):
                if move.get("slot") is not None and int(move["slot"]) == slot:
                    return str(move["label"])
        return f"slot {slot}"

    def _slot_frame_count(self, slot: int) -> int:
        _, _, _, fr = self._slot_move_info(slot)
        try:
            return int(fr)
        except (TypeError, ValueError):
            return 0

    def _replace_step_slot(self, step_index: int, new_slot: int) -> None:
        if not (0 <= step_index < len(self._seq_steps)):
            return
        new_slot = int(new_slot)
        base_slot = int(self._seq_steps[step_index].get("base_slot", self._seq_steps[step_index]["orig_slot"]))
        orig_frames = self._slot_frame_count(base_slot)
        new_frames = self._slot_frame_count(new_slot)
        max_allowed = max(12, orig_frames - 6) if orig_frames > 0 else 0
        trim_choice = None

        if orig_frames > 0 and new_frames > max_allowed:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle("Movimiento demasiado largo")
            box.setText(
                f"El movimiento que quieres asignar tiene {new_frames} frames y no encaja en este hueco "
                f"(límite: {max_allowed} frames).\n\n¿Deseas adaptarlo recortando el tramo de frames que vas a usar?"
            )
            adapt_btn = box.addButton("Adaptar (Recortar)...", QMessageBox.ButtonRole.AcceptRole)
            box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is not adapt_btn:
                return
            # Render/cache full slot pixmaps and get raw motion bytes for byte-size feedback
            char = self._active_char or self.picker.currentText()
            raw_motion = None
            pixmaps = []
            gl_frames = []
            if self._active_bag1_folder and self._bag1_source_fn is not None:
                src = self._bag1_source_fn(self._active_bag1_folder)
                if src is not None:
                    self.seq_view.load_source_sequence(self._active_bag1_folder, src, [new_slot])
                    pixmaps = list(self.seq_view._seq_pixmaps)
                    gl_frames = [[f] for f in getattr(self.seq_view, "_seq_posed_frames", [])]
                    try:
                        import sys
                        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bag1import"))
                        import animlib
                        raw_motion = animlib.anim_list(src.bank)[new_slot]
                    except Exception:
                        raw_motion = None
            else:
                self.seq_view.load_sequence(char, [new_slot])
                pixmaps = list(self.seq_view._seq_pixmaps)
                gl_frames = [[f] for f in getattr(self.seq_view, "_seq_posed_frames", [])]

            from tools.move_viewer.trim_dialog import TrimMotionDialog
            tree_label, _, _, _ = self._slot_move_info(new_slot)
            dlg = TrimMotionDialog(
                tree_label, pixmaps, 3, new_frames, max_allowed,
                raw_motion=raw_motion, parent=self, gl_frames=gl_frames,
            )
            if dlg.exec() != dlg.DialogCode.Accepted:
                self._load_current_sequence(auto_play=False)
                return
            s_f, e_f, recenter = dlg.selected_range
            trim_choice = [int(s_f), int(e_f), bool(recenter)]

        self._seq_steps[step_index]["slot"] = new_slot
        self._seq_steps[step_index]["label"] = self._slot_label(new_slot)
        if trim_choice is not None:
            self._seq_steps[step_index]["trim"] = trim_choice
        else:
            self._seq_steps[step_index].pop("trim", None)
        self._load_current_sequence(auto_play=False)
        self._jump_to_step(step_index)

    def _live_shift_step(self, target_idx: int) -> None:
        """Physically slide step boxes in real time while dragging a step across them."""
        n = len(self._step_buttons)
        if not (0 <= target_idx < n):
            return
        cur_idx = next((i for i, b in enumerate(self._step_buttons) if "dashed" in b.styleSheet()), None)
        if cur_idx is None or cur_idx == target_idx:
            return
        btn = self._step_buttons.pop(cur_idx)
        self._step_buttons.insert(target_idx, btn)
        self.steps_layout.removeWidget(btn)
        self.steps_layout.insertWidget(target_idx, btn)
        for i, b in enumerate(self._step_buttons):
            b._step_index = i
        # Keep _seq_steps (slot, label) in sync with visual order while anchoring orig_slot/base_slot
        moving = (self._seq_steps[cur_idx]["slot"], self._seq_steps[cur_idx]["label"])
        slots_labels = [(s["slot"], s["label"]) for s in self._seq_steps]
        slots_labels.pop(cur_idx)
        slots_labels.insert(target_idx, moving)
        for step, (sl, lbl) in zip(self._seq_steps, slots_labels):
            step["slot"] = sl
            step["label"] = lbl

    def _reorder_step(self, _from_idx: int, to_idx: int) -> None:
        n = len(self._seq_steps)
        if not (0 <= to_idx < n):
            return
        self._load_current_sequence(auto_play=False)
        self._jump_to_step(to_idx)

    def _update_dirty_buttons(self) -> None:
        dirty = any(
            (s["slot"] != s["orig_slot"])
            or (s.get("trim") != (self._orig_steps[i].get("trim") if i < len(self._orig_steps) else None))
            for i, s in enumerate(self._seq_steps)
        )
        self.save_btn.setEnabled(dirty)
        self.discard_btn.setEnabled(dirty)

    def _on_discard(self) -> None:
        self._seq_steps = [dict(s) for s in self._orig_steps]
        self._load_current_sequence(auto_play=False)

    def _on_save(self) -> None:
        pairs = [
            (s["orig_slot"], s["slot"])
            for i, s in enumerate(self._seq_steps)
            if (s["slot"] != s["orig_slot"])
            or (s.get("trim") != (self._orig_steps[i].get("trim") if i < len(self._orig_steps) else None))
        ]
        if not pairs:
            return
        # Commit live in memory, right-panel tree, and persistent JSON
        saved_steps = [
            {
                "label": s["label"],
                "slot": int(s["slot"]),
                "orig_slot": int(s["slot"]),
                "base_slot": int(s.get("base_slot", s["orig_slot"])),
                **({"trim": s["trim"]} if s.get("trim") else {}),
            }
            for s in self._seq_steps
        ]
        self._orig_steps = [dict(s) for s in saved_steps]
        self._seq_steps = [dict(s) for s in saved_steps]
        item = getattr(self, "_active_seq_item", None)
        if item is not None:
            summary = " | ".join(f"{self._slot_role_label(s['slot'])}({self._slot_code(s['slot'])})" for s in saved_steps)
            item.setText(2, summary)
            payload = item.data(0, Qt.ItemDataRole.UserRole)
            if isinstance(payload, dict):
                payload["saved_steps"] = [dict(s) for s in saved_steps]
                item.setData(0, Qt.ItemDataRole.UserRole, payload)
        seq_key = getattr(self, "_active_seq_key", None)
        if seq_key:
            self._persist_saved_sequence(seq_key, saved_steps)
        self._rebuild_step_buttons()
        self._update_dirty_buttons()
        char_name = self._active_char or self.picker.currentText()
        self.save_requested.emit(char_name, pairs)
        self.seq_status.setText(f"Guardada secuencia ({len(pairs)} cambio(s))")

    def _jump_to_step(self, step_index: int) -> None:
        offset = sum(max(1, c) for c in self._step_counts[:step_index])
        self._global_frame = min(offset, max(0, self._total_frames - 1))
        self._sync_timeline_ui(emit=True)

    def _sync_timer_speed(self, *_ignored) -> None:
        # Sequence keyframes are sampled every 3 frames; at 30 fps that is 100 ms/keyframe at 1.0x.
        speed = max(0.05, self.seq_view.speed_slider.value() / 100.0)
        self._timer.setInterval(max(1, int(round(100.0 / speed))))

    def toggle_play(self) -> None:
        if not self._seq_steps or not self._step_counts:
            return
        if self._playing:
            self.stop_sequence()
        else:
            self._playing = True
            self.play_btn.setText("⏸ Pausa")
            self._sync_timer_speed()
            self._timer.start()
            self._sync_timeline_ui(emit=True)

    def stop_sequence(self) -> None:
        self._playing = False
        self._timer.stop()
        if hasattr(self, "play_btn"):
            self.play_btn.setText("▶ Play")

    def _on_tick(self) -> None:
        if not self._seq_steps or not self._step_counts:
            self.stop_sequence()
            return
        self._global_frame = (self._global_frame + 1) % self._total_frames
        self._sync_timeline_ui(emit=True)

    def _on_scrub(self, value: int) -> None:
        self.stop_sequence()
        self._global_frame = value
        self._sync_timeline_ui(emit=True)

    def _on_slider_value(self, value: int) -> None:
        if not self._playing and value != self._global_frame:
            self._global_frame = value
            self._sync_timeline_ui(emit=True)

    def _sync_timeline_ui(self, *, emit: bool) -> None:
        if not self._seq_steps or not self._step_counts:
            self.seq_status.setText("Paso 0/0 | 0 / 0")
            return
        step_idx, local_frame = sequence_frame_to_step(self._step_counts, self._global_frame)
        step = self._seq_steps[step_idx]
        self.scrubber.blockSignals(True)
        self.scrubber.setValue(self._global_frame)
        self.scrubber.blockSignals(False)
        for i, btn in enumerate(self._step_buttons):
            btn.setChecked(i == step_idx)
        self.seq_status.setText(
            f"Paso {step_idx + 1}/{len(self._seq_steps)} (slot {step['slot']}) | "
            f"{self._global_frame} / {self._total_frames - 1}"
        )
        self.seq_view.show_sequence_frame(self._global_frame)
        if emit:
            self.sequence_frame_changed.emit(self.picker.currentText(), step["slot"], local_frame)

