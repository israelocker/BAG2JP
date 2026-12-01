"""Full-song autoplay simulator tab ('Simulador') for MoveViewer.

Simulates a complete stage dance (Intro -> Combos L0..L7 -> Solo 8 / Solo 16 -> Fever -> Win)
using the character's current saved sequence overrides from Combos, with:
- Full-dance timeline scrubber + Play/Pause + speed slider (default 1.60x)
- Horizontally scrollable grouped blocks (outer box = phase/combo, inner boxes = individual steps)
- Auto-scrolling highlight on the active step and click-to-jump on any step box.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from tools.move_viewer.anim_view import AnimationView
from tools.move_viewer.combo_view import bag2_rows, sequence_frame_to_step

ROOT = Path(__file__).resolve().parents[2]
SAVED_SEQUENCES_PATH = ROOT / "_work" / "move_viewer_saved_sequences.json"

# Stage presets: (display_name, list of (group_title, kind, key))
# kind: "role" -> role name from move tables; "level" -> int 0..7
STAGE_PRESETS: list[tuple[str, list[tuple[str, str, str | int]]]] = [
    (
        "Escenario GAS-O (Partida real autoplay)",
        [],
    ),
    (
        "Baile Completo (Autoplay L0 → L7 + 1 Solo c/u + Win)",
        [
            ("Intro / Start", "role", "Start"),
            ("Nivel L0", "level", 0),
            ("Nivel L1", "level", 1),
            ("Nivel L2", "level", 2),
            ("Solo 4", "role", "Solo 4"),
            ("Nivel L3", "level", 3),
            ("Nivel L4", "level", 4),
            ("Solo 8", "role", "Solo 8"),
            ("Nivel L5", "level", 5),
            ("Nivel L6", "level", 6),
            ("Solo 16", "role", "Solo 16"),
            ("Nivel L7 (Máximo)", "level", 7),
            ("Fever", "role", "Fever"),
            ("Win", "role", "Win/Lose"),
        ],
    ),
    (
        "Solo Combos (L0 → L7)",
        [
            ("Nivel L0", "level", 0),
            ("Nivel L1", "level", 1),
            ("Nivel L2", "level", 2),
            ("Nivel L3", "level", 3),
            ("Nivel L4", "level", 4),
            ("Nivel L5", "level", 5),
            ("Nivel L6", "level", 6),
            ("Nivel L7 (Máximo)", "level", 7),
        ],
    ),
    (
        "Solos y Especiales (Solo 4 / 8 / 16 + Fever)",
        [
            ("Solo 4", "role", "Solo 4"),
            ("Solo 8", "role", "Solo 8"),
            ("Solo 16", "role", "Solo 16"),
            ("Fever", "role", "Fever"),
            ("Pose", "role", "Pose"),
        ],
    ),
]


class SimView(QWidget):
    """Full-dance autoplay simulator with grouped horizontal step timeline."""

    def __init__(self, characters_dir: Path | None = None):
        super().__init__()
        self._characters_dir = characters_dir or (ROOT / "assets/archive/characters")
        self._tables: dict = {}
        self._request_slot: Mapping[str, int] = {}
        self._bag1_source_fn = None
        self._bag1_chars: list[tuple[int, str, str]] = [
            (0, "HEAT", "heat"),
            (1, "STRIKE", "strike"),
            (2, "FRIDA", "frida"),
            (9, "GAS-O", "bi_o"),
        ]

        self._steps: list[dict] = []
        self._step_counts: list[int] = []
        self._step_buttons: list[QPushButton] = []
        self._playing = False
        self._global_frame = 0
        self._total_frames = 1

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)

        layout = QVBoxLayout(self)

        # --- TOP BAR: Character + Stage Preset + Simulate button ---
        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("Personaje:"))
        self.char_picker = QComboBox()
        self.char_picker.setMinimumWidth(190)
        top_row.addWidget(self.char_picker)

        top_row.addWidget(QLabel("Escenario / Rutina:"))
        self.stage_picker = QComboBox()
        for name, _ in STAGE_PRESETS:
            self.stage_picker.addItem(name)
        top_row.addWidget(self.stage_picker, 1)

        self.load_btn = QPushButton("▶ Simular baile completo")
        self.load_btn.clicked.connect(self.load_simulation)
        top_row.addWidget(self.load_btn)
        layout.addLayout(top_row)

        # --- CENTER DISPLAY ---
        self.view = AnimationView(self._characters_dir)
        self.view.setMinimumSize(320, 240)
        self.view.speed_slider.setValue(160)
        self.view.speed_slider.valueChanged.connect(self._sync_timer_speed)
        self._sync_timer_speed()
        layout.addWidget(self.view, 1)

        # --- PLAYBACK CONTROLS ---
        play_row = QHBoxLayout()
        play_row.addStretch(1)
        self.play_btn = QPushButton("▶ Play")
        self.play_btn.setFixedWidth(104)
        self.play_btn.clicked.connect(self.toggle_play)
        play_row.addWidget(self.play_btn)
        play_row.addStretch(1)
        layout.addLayout(play_row)

        scrub_row = QHBoxLayout()
        self.scrubber = QSlider(Qt.Orientation.Horizontal)
        self.scrubber.setRange(0, 0)
        self.scrubber.sliderMoved.connect(self._on_scrub)
        self.scrubber.valueChanged.connect(self._on_slider_value)
        self.status_label = QLabel("Paso 0/0 | 0 / 0")
        scrub_row.addWidget(self.scrubber, 1)
        scrub_row.addWidget(self.status_label)
        layout.addLayout(scrub_row)

        # --- BOTTOM HORIZONTAL SCROLLABLE GROUPED TIMELINE ---
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFixedHeight(168)
        self.timeline_host = QWidget()
        self.timeline_layout = QHBoxLayout(self.timeline_host)
        self.timeline_layout.setContentsMargins(6, 4, 6, 4)
        self.timeline_layout.setSpacing(10)
        self.scroll.setWidget(self.timeline_host)
        layout.addWidget(self.scroll)

    def set_bag1_source_resolver(self, resolver) -> None:
        self._bag1_source_fn = resolver

    def set_tables(self, tables: dict) -> None:
        self._tables = tables
        self._request_slot = tables.get("global", {}).get("request_slot", {})
        self.char_picker.blockSignals(True)
        self.char_picker.clear()
        by_id = {c["id"]: c for c in tables.get("characters", [])}
        for char_id, display_name, folder in self._bag1_chars:
            if char_id in by_id:
                self.char_picker.addItem(f"[BAG1] {char_id:2d} {display_name}", (display_name, folder, by_id[char_id]))
        for char in tables.get("characters", []):
            self.char_picker.addItem(f"[BAG2] {char['id']:2d} {char['name']}", (char["name"], None, char))
        self.char_picker.blockSignals(False)

    def _load_saved_sequences(self) -> dict[str, list[dict]]:
        if not SAVED_SEQUENCES_PATH.is_file():
            return {}
        try:
            data = json.loads(SAVED_SEQUENCES_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _slot_move_info(self, char_name: str, slot: int) -> tuple[str, str, str, str]:
        slot = int(slot)
        chars = self._tables.get("characters", [])
        ordered = sorted(chars, key=lambda c: 0 if c.get("name") == char_name else 1)
        for char in ordered:
            for move in char.get("moves", []):
                if move.get("slot") is not None and int(move["slot"]) == slot:
                    return (
                        str(move.get("label", f"slot {slot}")),
                        str(move.get("role", "-")),
                        str(move.get("request", "-")),
                        str(move.get("frames_a", "-")),
                    )
        return (f"slot {slot}", "-", "-", "-")

    def _build_real_trace_plan(self, char_name: str, bag1_folder: str | None) -> list[tuple[str, list[int]]]:
        """Parse P1's exact animation sequence from a clean real-game trace (no forced attacks)."""
        import re
        from tools.move_viewer.integrate_game import DEFAULT_GAME_EXE, find_game_exe

        gaso_trace = ROOT / "_work" / "move_viewer_gaso_stage_trace.log"
        clean_trace = ROOT / "_work" / "animation-policy" / "match-logs" / "bag2jp_anim_trace.log"
        exe = find_game_exe() or DEFAULT_GAME_EXE
        trace_path = gaso_trace if gaso_trace.is_file() else (
            clean_trace if clean_trace.is_file() else (exe.parent / "bag2jp_anim_trace.log")
        )
        if not trace_path.is_file():
            return []

        # Build slot override map from saved Combos edits (orig_slot -> new_slot)
        saved_map = self._load_saved_sequences()
        scope = bag1_folder or "bag2"
        slot_override: dict[int, int] = {}
        rows = bag2_rows(self._request_slot, char_name)
        for seq_key, steps in saved_map.items():
            parts = seq_key.split(":")
            if len(parts) < 3 or parts[0] != scope or parts[1] != char_name:
                continue
            if len(parts) == 3 and parts[2].startswith("L"):
                try:
                    lv = int(parts[2][1:])
                except ValueError:
                    continue
                orig_rows = [r for r in rows if r.level == lv and r.slot is not None]
                for r, s in zip(orig_rows, steps):
                    if int(r.slot) != int(s["slot"]):
                        slot_override[int(r.slot)] = int(s["slot"])
            elif len(parts) >= 4 and parts[2] == "R":
                for s in steps:
                    if "base_slot" in s and int(s["base_slot"]) != int(s["slot"]):
                        slot_override[int(s["base_slot"])] = int(s["slot"])

        # Map req -> level for grouping
        req_to_level = {int(r.request): r.level for r in rows}

        pat = re.compile(r"f(\d+) mode(\d+) phase \S+ fever(\d+) \| P1 ch(\d+) anim(\d+) req(\d+)")
        raw_steps: list[tuple[str, int, int]] = []
        started = False
        prev_ar: tuple[int, int] | None = None
        prev_f = -999
        last_anim = -1
        for line in trace_path.read_text(encoding="utf-8", errors="replace").splitlines():
            m = pat.search(line)
            if not m:
                continue
            f, mode, fever, _ch, anim, req = map(int, m.groups())
            if mode == 0 or req == 65535 or anim > 105:
                continue
            if not started:
                if anim == 71 or anim == 72:
                    started = True
                else:
                    continue  # skip pre-match menu/loading idle frames
            if (anim, req) == prev_ar and (f - prev_f) < 15:
                continue  # deduplicate multi-frame log echoes of the same request
            prev_ar = (anim, req)
            prev_f = f
            if anim in (0, 71) and last_anim == anim:
                continue  # collapse repeated WAIT/NEUTRAL idle bars to 1 bar
            last_anim = anim
            if fever:
                group = "Fever"
            elif req in req_to_level:
                group = f"Nivel L{req_to_level[req]}"
            else:
                _, role, _, _ = self._slot_move_info(char_name, anim)
                group = role if role != "-" else "Especial"
            mapped_slot = slot_override.get(anim, anim)
            raw_steps.append((group, mapped_slot, req))

        # Group consecutive steps sharing the same group title, splitting when a combo restarts
        plan: list[tuple[str, list[int]]] = []
        last_req = -1
        for group, slot, req in raw_steps:
            restarted = group.startswith("Nivel L") and req <= last_req
            if plan and plan[-1][0] == group and not restarted:
                plan[-1][1].append(slot)
            else:
                plan.append((group, [slot]))
            last_req = req
        return plan

    def _build_plan(self, char_name: str, bag1_folder: str | None, char_obj: dict, preset_idx: int) -> list[tuple[str, list[int]]]:
        """Build [(group_title, [slot, ...]), ...] applying any saved overrides from Combos."""
        if preset_idx == 0:
            real_plan = self._build_real_trace_plan(char_name, bag1_folder)
            if real_plan:
                return real_plan
        saved_map = self._load_saved_sequences()
        scope = bag1_folder or "bag2"
        _, blocks = STAGE_PRESETS[max(0, min(preset_idx, len(STAGE_PRESETS) - 1))]
        rows = bag2_rows(self._request_slot, char_name)
        plan: list[tuple[str, list[int]]] = []

        for title, kind, key in blocks:
            slots: list[int] = []
            if kind == "level":
                lv = int(key)
                seq_key = f"{scope}:{char_name}:L{lv}"
                saved = saved_map.get(seq_key)
                if saved:
                    slots = [int(s["slot"]) for s in saved]
                else:
                    slots = [int(r.slot) for r in rows if r.level == lv and r.slot is not None]
            elif kind == "role":
                role = str(key)
                seq_key = f"{scope}:{char_name}:R:{role}"
                saved = saved_map.get(seq_key)
                if saved:
                    slots = [int(s["slot"]) for s in saved]
                else:
                    slots = [
                        int(m["slot"])
                        for m in char_obj.get("moves", [])
                        if str(m.get("role", "")) == role and m.get("slot") is not None
                    ]
                # In full-dance autoplay, each Solo plays 1 animation (not all 6 back-to-back)
                if preset_idx == 1 and role in ("Solo 4", "Solo 8", "Solo 16"):
                    slots = slots[:1]
                elif role == "Win/Lose":
                    slots = slots[:3]
                elif role == "Start":
                    slots = slots[:2]
            if slots:
                plan.append((title, slots))
        return plan

    def load_simulation(self) -> None:
        self.stop_sequence()
        data = self.char_picker.currentData()
        if not data:
            return
        char_name, bag1_folder, char_obj = data
        plan = self._build_plan(char_name, bag1_folder, char_obj, self.stage_picker.currentIndex())
        all_slots: list[int] = []
        self._steps = []
        for group_title, slots in plan:
            for slot in slots:
                all_slots.append(slot)
                self._steps.append({"group": group_title, "slot": slot})

        if not all_slots:
            return
        if bag1_folder and self._bag1_source_fn is not None:
            src = self._bag1_source_fn(bag1_folder)
            self._step_counts = (
                self.view.load_source_sequence(bag1_folder, src, all_slots)
                if src is not None else []
            )
        else:
            self._step_counts = self.view.load_sequence(char_name, all_slots)

        self._rebuild_grouped_timeline(char_name, plan)
        self._total_frames = max(1, sum(max(1, c) for c in self._step_counts)) if self._step_counts else 1
        self.scrubber.blockSignals(True)
        self.scrubber.setRange(0, max(0, self._total_frames - 1))
        self.scrubber.setValue(0)
        self.scrubber.blockSignals(False)
        self._global_frame = 0
        self._sync_timeline_ui()
        if self._total_frames > 1:
            self.toggle_play()

    def _rebuild_grouped_timeline(self, char_name: str, plan: list[tuple[str, list[int]]]) -> None:
        while self.timeline_layout.count():
            item = self.timeline_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._step_buttons = []
        global_idx = 0
        for group_title, slots in plan:
            box = QFrame()
            box.setFrameShape(QFrame.Shape.StyledPanel)
            box.setStyleSheet(
                "QFrame { border: 1px solid #4a5568; border-radius: 6px; background: #1e222a; }"
            )
            box_l = QVBoxLayout(box)
            box_l.setContentsMargins(6, 4, 6, 6)
            box_l.setSpacing(4)
            header = QLabel(group_title)
            header.setStyleSheet("border: none; color: #90cdf4; font-weight: bold;")
            box_l.addWidget(header)

            row_l = QHBoxLayout()
            row_l.setSpacing(4)
            for local_i, slot in enumerate(slots):
                tree_label, role, code, frames = self._slot_move_info(char_name, slot)
                btn = QPushButton(
                    f"{local_i + 1}. {tree_label}\n"
                    f"{role}\n"
                    f"Code: {code}\n"
                    f"Slot: {slot}\n"
                    f"Frames: {frames}"
                )
                btn.setCheckable(True)
                btn.setMinimumSize(108, 92)
                idx_copy = global_idx
                btn.clicked.connect(lambda _checked=False, i=idx_copy: self._jump_to_step(i))
                row_l.addWidget(btn)
                self._step_buttons.append(btn)
                global_idx += 1
            box_l.addLayout(row_l)
            self.timeline_layout.addWidget(box)
        self.timeline_layout.addStretch(1)

    def _jump_to_step(self, step_index: int) -> None:
        offset = sum(max(1, c) for c in self._step_counts[:step_index])
        self._global_frame = min(offset, max(0, self._total_frames - 1))
        self._sync_timeline_ui()

    def _sync_timer_speed(self, *_ignored) -> None:
        speed = max(0.05, self.view.speed_slider.value() / 100.0)
        self._timer.setInterval(max(1, int(round(100.0 / speed))))

    def toggle_play(self) -> None:
        if not self._steps or not self._step_counts:
            return
        if self._playing:
            self.stop_sequence()
        else:
            self._playing = True
            self.play_btn.setText("⏸ Pausa")
            self._sync_timer_speed()
            self._timer.start()
            self._sync_timeline_ui()

    def stop_sequence(self) -> None:
        self._playing = False
        self._timer.stop()
        if hasattr(self, "play_btn"):
            self.play_btn.setText("▶ Play")

    def _on_tick(self) -> None:
        if not self._steps or not self._step_counts:
            self.stop_sequence()
            return
        self._global_frame = (self._global_frame + 1) % self._total_frames
        self._sync_timeline_ui()

    def _on_scrub(self, value: int) -> None:
        self.stop_sequence()
        self._global_frame = value
        self._sync_timeline_ui()

    def _on_slider_value(self, value: int) -> None:
        if not self._playing and value != self._global_frame:
            self._global_frame = value
            self._sync_timeline_ui()

    def _sync_timeline_ui(self) -> None:
        if not self._steps or not self._step_counts:
            self.status_label.setText("Paso 0/0 | 0 / 0")
            return
        step_idx, _ = sequence_frame_to_step(self._step_counts, self._global_frame)
        step = self._steps[step_idx]
        self.scrubber.blockSignals(True)
        self.scrubber.setValue(self._global_frame)
        self.scrubber.blockSignals(False)
        for i, btn in enumerate(self._step_buttons):
            btn.setChecked(i == step_idx)
        if 0 <= step_idx < len(self._step_buttons):
            self.scroll.ensureWidgetVisible(self._step_buttons[step_idx], 80, 0)
        self.status_label.setText(
            f"{step['group']} · Paso {step_idx + 1}/{len(self._steps)} (slot {step['slot']}) | "
            f"{self._global_frame} / {self._total_frames - 1}"
        )
        self.view.show_sequence_frame(self._global_frame)
