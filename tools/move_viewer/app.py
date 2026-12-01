"""BAG2JP move viewer (read-only): Character -> Role -> Move tree with details.

The view plays the selected motion with the software renderer (anim_view.py).
Usage: py -3.13 tools/move_viewer/app.py [--tables move_tables.json] [--smoke]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (QApplication, QComboBox, QFormLayout, QHBoxLayout, QLabel,
                               QMainWindow, QSizePolicy, QSplitter, QTabWidget, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

def _detect_installed_game_dir() -> Path | None:
    """Return installed BAG2JP directory if present on this Windows PC."""
    candidates: list[Path] = []
    if sys.platform == "win32":
        try:
            import winreg
            for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                try:
                    with winreg.OpenKey(
                        hive, r"Software\Microsoft\Windows\CurrentVersion\Uninstall\BAG2JP"
                    ) as key:
                        val, _ = winreg.QueryValueEx(key, "InstallLocation")
                        if val:
                            candidates.append(Path(str(val)))
                except OSError:
                    pass
        except ImportError:
            pass
        import os
        local_app = os.environ.get("LOCALAPPDATA")
        if local_app:
            candidates.append(Path(local_app) / "Programs" / "Bust A Groove 2")
    for cand in candidates:
        if (cand / "BAG2JP.exe").is_file() and (cand / "assets" / "archive" / "characters").is_dir():
            return cand
    return None


def _sync_standalone_game_overlay(data_root: Path) -> None:
    """Point standalone config to an installed BAG2JP if found, else use bundled data."""
    local_cfg = data_root / "config" / "project.local.toml"
    game_dir = _detect_installed_game_dir()
    if game_dir is not None:
        assets_dir = (game_dir / "assets").as_posix()
        game_posix = game_dir.as_posix()
        content = (
            "schema_version = 1\n\n"
            "[inputs]\n"
            f'bag2jp_assets = "{assets_dir}"\n\n'
            "[paths]\n"
            f'experimental_install = "{game_posix}"\n'
        )
        try:
            if not local_cfg.is_file() or local_cfg.read_text(encoding="utf-8") != content:
                local_cfg.write_text(content, encoding="utf-8")
        except OSError:
            pass
    elif local_cfg.is_file():
        try:
            local_cfg.unlink()
        except OSError:
            pass


def _repo_root() -> Path:
    """Source checkout root; a frozen .exe prefers bundled data/ (with installed-game auto-detect)."""
    if not getattr(sys, "frozen", False):
        return Path(__file__).resolve().parents[2]
    exe_dir = Path(sys.executable).resolve().parent
    data_root = exe_dir / "data"
    if (data_root / "config" / "project.toml").is_file():
        _sync_standalone_game_overlay(data_root)
        return data_root
    for parent in exe_dir.parents:
        if (parent / "config/project.toml").is_file():
            return parent
    raise SystemExit("move viewer: place the .exe inside the BAG2JP checkout or next to data/")


ROOT = _repo_root()
sys.path.insert(0, str(ROOT))
from tools.move_viewer import move_tables  # noqa: E402
from tools.move_viewer import bank_source, package_plan, reservations, selector_policy, swap_mod  # noqa: E402

# Native selector authority; checked byte-identical to the installed BAG2JP.exe table (2026-11-21).
SELECTOR_TABLE = ROOT / "mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_alt_index.h"
from tools.move_viewer.anim_view import AnimationView, asset_folder  # noqa: E402
from tools.move_viewer.assign_panel import AssignPanel  # noqa: E402
from tools.move_viewer.combo_view import ComboView  # noqa: E402
from tools.move_viewer.sim_view import SimView  # noqa: E402
from tools.workflow.project_config import (assert_write_target, load_config,  # noqa: E402
                                           require_paths)

MOVE_ROLE = Qt.ItemDataRole.UserRole
DETAIL_FIELDS = ("character", "role", "label", "request", "slot", "frames_a", "frames_b")


def load_tables(path: Path | None) -> dict:
    """Saved JSON if given, otherwise a fresh extraction from the configured binaries."""
    if path is not None:
        return json.loads(path.read_text(encoding="utf-8"))
    return move_tables.load_default()


class MoveViewer(QMainWindow):
    def __init__(self, tables: dict):
        super().__init__()
        self.setWindowTitle("BAG2JP move viewer")
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Move", "Request", "Slot", "Frames A"])
        self.tree.currentItemChanged.connect(self.show_move)
        self.fields = {name: QLabel("-") for name in DETAIL_FIELDS}
        details = QWidget()
        form = QFormLayout()
        for name, label in self.fields.items():
            form.addRow(name, label)
        # Costume / region selector above the 3D view (applies to both BAG1 and BAG2).
        costume_row = QHBoxLayout()
        costume_row.addWidget(QLabel("Traje / Versión:"))
        self.costume_combo = QComboBox()
        self.costume_combo.currentIndexChanged.connect(self._on_costume_changed)
        costume_row.addWidget(self.costume_combo, 1)
        # Slot for the renderer from model_codec.py; replace via set_view_widget().
        self.view_slot = QVBoxLayout()
        self.view_widget: QWidget = QLabel("3D view: pending (model_codec.py)")
        self.view_widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.view_widget.setMinimumSize(320, 240)
        self.view_slot.addWidget(self.view_widget, 1)
        right = QVBoxLayout(details)
        right.addLayout(form)
        right.addLayout(costume_row)
        right.addLayout(self.view_slot, 1)
        self._current_move: dict | None = None
        self._preferred_variant: tuple[str, str] | None = None
        self.combos = ComboView()
        self.combos.set_bag1_source_resolver(bag1_character_source)
        self.combos.slot_selected.connect(self.show_combo_slot)
        self.combos.save_requested.connect(self.apply_combo_saves)
        self.sim = SimView()
        self.sim.set_bag1_source_resolver(bag1_character_source)
        self.tree.setDragEnabled(True)
        self.tree.setColumnWidth(0, 210)
        self.tree.setColumnWidth(1, 55)
        self.tree.setColumnWidth(2, 48)
        self.tree.setColumnWidth(3, 55)
        self.tabs = QTabWidget()
        self.tabs.setMinimumWidth(220)
        self.tabs.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        self.tabs.addTab(self.tree, "Moves")
        self.tabs.addTab(self.combos, "Combos")
        self.tabs.addTab(self.sim, "Simulador")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self._details_widget = details
        splitter = QSplitter()
        splitter.addWidget(self.tabs)
        splitter.addWidget(details)
        self.assign = AssignPanel(self.preview_motion, generate_mod)
        splitter.addWidget(self.assign)
        splitter.setStretchFactor(0, 5)     # Moves/Combos tabs get the extra width
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 3)
        self.splitter = splitter
        self._character = ""
        self.setCentralWidget(splitter)
        self.populate(tables)

    def showEvent(self, event: QShowEvent) -> None:
        """Split the first time by weight; the layout ignores setSizes made before show."""
        super().showEvent(event)
        if not getattr(self, "_sized", False):
            self._sized = True
            self.splitter.setSizes([380, 340, 280])

    def set_view_widget(self, widget: QWidget) -> None:
        self.view_slot.insertWidget(0, widget, 1)
        self.view_slot.removeWidget(self.view_widget)
        self.view_widget.hide()     # deleteLater runs later; hide so it does not paint meanwhile
        self.view_widget.deleteLater()
        self.view_widget = widget

    def show_combo_slot(self, character: str, slot: int) -> None:
        """Preview the slot of the selected Combos row (same renderer as the Moves tree)."""
        self._close_comparison()
        self._character = character
        move = next((m for c in self._tables.get("characters", []) if c["name"] == character
                     for m in c["moves"] if m["slot"] == slot), None)
        for name, label in self.fields.items():
            label.setText(str(move.get(name)) if move else "-")
        self.fields["character"].setText(character)
        self.fields["slot"].setText(str(slot))
        self.assign.set_character(character_bank(character), character_sources(character))
        self.assign.set_slot(slot, move["label"] if move else "")
        self.preview_motion(slot)

    def _on_tab_changed(self, index: int) -> None:
        """Give Combos the full window width for its 3-panel layout; restore Moves sidebars otherwise."""
        tab = self.tabs.widget(index)
        is_moves = tab is self.tree
        self._details_widget.setVisible(is_moves)
        self.assign.setVisible(is_moves)
        if tab is not self.combos:
            self.combos.stop_sequence()
        if tab is not self.sim:
            self.sim.stop_sequence()

    def apply_combo_saves(self, character: str, pairs: list) -> None:
        """Queue modified combo step replacements into AssignPanel's safe mod workflow."""
        self.assign.set_character(character_bank(character), character_sources(character))
        for target_slot, source_slot in pairs:
            self.assign.set_slot(int(target_slot), f"slot {target_slot}")
            if hasattr(self.assign, "queue_pair"):
                self.assign.queue_pair(int(target_slot), int(source_slot))
        self.combos.seq_status.setText(f"Guardados {len(pairs)} ajuste(s) en cola de AssignPanel")

    def populate(self, tables: dict) -> None:
        self._tables = tables
        self.combos.set_tables(tables)
        self.sim.set_tables(tables)
        self.tree.clear()
        bag1_root = QTreeWidgetItem(["BAG1"])
        bag2_root = QTreeWidgetItem(["BAG2"])
        by_id: dict[int, dict] = {}
        for char in tables["characters"]:
            by_id[char["id"]] = char
            char_item = QTreeWidgetItem(bag2_root, [f"{char['id']:2d} {char['name']}"])
            roles: dict[str, QTreeWidgetItem] = {}
            for move in char["moves"]:
                role_item = roles.get(move["role"])
                if role_item is None:
                    role_item = roles[move["role"]] = QTreeWidgetItem(char_item, [move["role"]])
                item = QTreeWidgetItem(role_item, [move["label"], str(move["request"]),
                                                   str(move["slot"]), str(move["frames_a"])])
                item.setData(0, MOVE_ROLE, dict(move, character=char["name"]))
        for char_id, display_name, folder in BAG1_CHARACTERS:
            base_char = by_id.get(char_id) or by_id.get(0)
            if base_char is None:
                continue
            char_item = QTreeWidgetItem(bag1_root, [f"{char_id:2d} {display_name}"])
            roles = {}
            for move in base_char["moves"]:
                role_item = roles.get(move["role"])
                if role_item is None:
                    role_item = roles[move["role"]] = QTreeWidgetItem(char_item, [move["role"]])
                item = QTreeWidgetItem(role_item, [move["label"], str(move["request"]),
                                                   str(move["slot"]), str(move["frames_a"])])
                item.setData(0, MOVE_ROLE, dict(move, character=f"{display_name} (BAG1)",
                                                bag1_folder=folder))
        self.tree.addTopLevelItem(bag1_root)
        self.tree.addTopLevelItem(bag2_root)
        bag3_root = QTreeWidgetItem(["BAG3"])
        base_template = by_id.get(0)
        if base_template is not None:
            for team, dancer, display_name in BAG3_CHARACTERS:
                char_item = QTreeWidgetItem(bag3_root, [display_name])
                roles = {}
                for move in base_template["moves"]:
                    role_item = roles.get(move["role"])
                    if role_item is None:
                        role_item = roles[move["role"]] = QTreeWidgetItem(char_item, [move["role"]])
                    item = QTreeWidgetItem(role_item, [move["label"], str(move["request"]),
                                                       str(move["slot"]), str(move["frames_a"])])
                    item.setData(0, MOVE_ROLE, dict(move, character=f"{display_name} (BAG3)",
                                                    bag3_key=(team, dancer)))
        self.tree.addTopLevelItem(bag3_root)
        bag1_root.setExpanded(True)
        bag2_root.setExpanded(True)
        bag3_root.setExpanded(False)

    def _sync_costume_combo(self, move: dict | None) -> None:
        options = available_costumes(move) if move else []
        prev = self._preferred_variant
        self.costume_combo.blockSignals(True)
        self.costume_combo.clear()
        selected_idx = 0
        for idx, (label, variant) in enumerate(options):
            self.costume_combo.addItem(label, variant)
            if prev is not None and variant == prev:
                selected_idx = idx
        self.costume_combo.setEnabled(bool(options))
        if options:
            self.costume_combo.setCurrentIndex(selected_idx)
        self.costume_combo.blockSignals(False)

    def _on_costume_changed(self, _index: int) -> None:
        variant = self.costume_combo.currentData()
        if isinstance(variant, tuple) and len(variant) == 2:
            self._preferred_variant = variant
        self._render_current_move()

    def _render_current_move(self) -> None:
        move = self._current_move
        if not isinstance(self.view_widget, AnimationView):
            return
        bag1_folder = move.get("bag1_folder") if move else None
        bag3_key = move.get("bag3_key") if move else None
        variant = self.costume_combo.currentData()
        if bag3_key and move:
            team, dancer = bag3_key
            source = bag3_character_source(team, dancer)
            slot = move["slot"]
            if source is not None and slot is not None:
                self.view_widget.show_source(source, slot)
            else:
                self.view_widget.status.setText(f"{move['character']}: BAG3 package unavailable")
        elif bag1_folder and move:
            region, costume = variant if isinstance(variant, tuple) and len(variant) == 2 else ("usa", "a")
            key = bag1_folder if (region == "usa" and costume == "a") else f"{bag1_folder}:{region}_{costume}"
            source = bag1_character_source(key)
            slot = move["slot"]
            role = move.get("role", "")
            if source is not None and slot is not None:
                choreo_bank, local_slot = bag1_choreography_bank_for_move(key, role, slot)
                if choreo_bank is not None and local_slot is not None:
                    from dataclasses import replace
                    source = replace(source, bank=choreo_bank)
                    slot = local_slot
                self.view_widget.show_source(source, slot)
            else:
                self.view_widget.status.setText(f"{move['character']}: BAG1 payload unavailable")
        else:
            char_name = move["character"] if move else ""
            slot = move["slot"] if move else None
            role = move.get("role", "") if move else ""
            choreo_bank, choreo_slot = choreography_bank_for_move(char_name, role, slot)
            if move and isinstance(variant, tuple) and len(variant) == 2 and variant != ("jp", "a"):
                region, costume = variant
                source = bag2_character_source(char_name, costume=costume, region=region)
                if source is not None and choreo_slot is not None:
                    if choreo_bank is not None:
                        from dataclasses import replace
                        source = replace(source, bank=choreo_bank)
                    self.view_widget.show_source(source, choreo_slot)
                    return
            self.view_widget.show_motion(char_name, choreo_slot, choreo_bank)

    def show_move(self, item: QTreeWidgetItem | None, _previous=None) -> None:
        self._close_comparison()
        move = item.data(0, MOVE_ROLE) if item is not None else None
        self._current_move = move
        for name, label in self.fields.items():
            label.setText(str(move.get(name)) if move else "-")
        bag1_folder = move.get("bag1_folder") if move else None
        bag3_key = move.get("bag3_key") if move else None
        if move and not bag1_folder and not bag3_key:
            self._character = move["character"]
            self.combos.set_character(move["character"])
            self.assign.set_character(character_bank(move["character"]),
                                      character_sources(move["character"]))
        elif move and (bag1_folder or bag3_key):
            self._character = ""
            self.assign.set_character(None, [])
        self.assign.set_slot(move["slot"] if move else None, move["label"] if move else "")
        self._sync_costume_combo(move)
        self._render_current_move()

    def _close_comparison(self) -> None:
        if hasattr(self, '_comparison'):
            self._comparison.close()

    def closeEvent(self, event) -> None:
        self._close_comparison()
        if hasattr(self.view_widget, 'timer'):
            self.view_widget.timer.stop()
        super().closeEvent(event)

    def preview_motion(self, index: int | None, bank: bytes | None = None,
                       cross: swap_mod.CrossBank | None = None,
                       target_slot: int | None = None) -> None:
        if index is None:
            self._close_comparison()
            return
        if isinstance(self.view_widget, AnimationView) and self._character:
            if cross is not None and target_slot is not None:
                from tools.move_viewer.anim_view import MotionComparison
                try:
                    if hasattr(self, '_comparison'):
                        self._comparison.close()
                    budget = swap_mod.GROWTH_BUDGET.get(asset_folder(self._character))
                    result = swap_mod.copy_motions(cross.target.bank, [(target_slot, index)],
                                                   max_growth=budget[1] if budget else 0,
                                                   cross=cross)
                    if not hasattr(self, '_comparison'):
                        self._comparison = MotionComparison(self.view_widget.characters_dir)
                    if self._comparison.show_banks(self._character, index, bank,
                                                    target_slot, result, source=cross.source):
                        self._comparison.show()
                    else:
                        self.assign.result.setText('Comparación bloqueada: no se pudo renderizar.')
                except (OSError, ValueError, IndexError) as error:
                    self.assign.result.setText(f'Comparación bloqueada: {error}')
                return
            if hasattr(self, '_comparison'):
                self._comparison.close()
            self.view_widget.show_motion(self._character, index, bank)


BAG1_CHARACTERS = (
    (0, "HEAT", "heat"),
    (1, "STRIKE", "strike"),
    (2, "FRIDA", "frida"),
    (4, "KELLY", "kelly"),
    (5, "SHORTY", "shorty"),
    (7, "KITTY-N", "kitty_n"),
    (8, "HIRO", "hiro"),
    (9, "GAS-O", "bi_o"),
    (10, "CAPOEIRA", "capoeira"),
    (11, "ROBO-Z", "robo_z"),
    (12, "COLUMBO", "columbo"),
    (18, "HAMM", "hamm"),
    (19, "PINKY", "pinky"),
    (20, "BURGER DOG", "burger_dog"),
)


from tools.move_viewer.bag3_to_bag2 import BAG3_DANCER_NAMES as _BAG3_DANCER_NAMES

BAG3_CHARACTERS: tuple[tuple[str, str, str], ...] = tuple(
    (team, f"dancer_{idx}", _BAG3_DANCER_NAMES[team][idx].upper())
    for team in ("afri", "break", "capo", "disco", "hipm", "hipw", "house", "jazz")
    for idx in range(4)
)


def bag3_character_source(team: str, dancer: str):
    import struct as _struct
    config = load_config(repo_root=ROOT)
    viewer_work = config.values.get("paths.move_viewer_work")
    if isinstance(viewer_work, Path):
        try:
            return bank_source.bag3_viewer_source(viewer_work, team, dancer)
        except (OSError, ValueError, KeyError, _struct.error):
            return None
    return None


def _bag2_chars_dir(config, region: str) -> Path | None:
    key = "inputs.bag2jp_assets" if region == "jp" else "inputs.bag2us_assets"
    root = config.values.get(key)
    if not isinstance(root, Path) or not root.is_dir():
        return None
    sub = root / "archive/characters"
    return sub if sub.is_dir() else root


def bag2_character_source(name: str, costume: str = "a", region: str = "jp"):
    config = load_config(repo_root=ROOT)
    cdir = _bag2_chars_dir(config, region)
    if cdir is None:
        return None
    folder = asset_folder(name)
    src = bank_source.own_source(cdir, folder, costume=costume, region=region)
    if src is not None and src.skeleton.slot_map is None and region != "jp":
        jp_dir = _bag2_chars_dir(config, "jp")
        jp_src = bank_source.own_source(jp_dir, folder, costume=costume, region="jp") if jp_dir else None
        if jp_src is not None and jp_src.skeleton.slot_map is not None:
            from dataclasses import replace
            src = replace(src, skeleton=replace(src.skeleton, slot_map=jp_src.skeleton.slot_map))
    return src


def available_costumes(move: dict) -> list[tuple[str, tuple[str, str]]]:
    """Return available (label, (region, costume)) choices for the selected BAG1 or BAG2 move."""
    config = load_config(repo_root=ROOT)
    bag1_folder = move.get("bag1_folder")
    bag3_key = move.get("bag3_key")
    options: list[tuple[str, tuple[str, str]]] = []
    if bag3_key:
        viewer_work = config.values.get("paths.move_viewer_work")
        team, dancer = bag3_key
        if isinstance(viewer_work, Path) and (viewer_work / "bag3_characters" / team / dancer / "model.bin").is_file():
            options.append(("Japonesa (JP) — Base", ("jp", "a")))
        return options
    if bag1_folder:
        viewer_work = config.values.get("paths.move_viewer_work")
        slug, _c, _r = bank_source.parse_bag1_key(bag1_folder)
        for reg, reg_label in (("usa", "Global (USA)"), ("jp", "Japonesa (JP)")):
            for cos in ("a", "b"):
                has_pkg = (
                    isinstance(viewer_work, Path)
                    and (bank_source._bag1_variant_dir(viewer_work, slug, cos, reg) / "model.bin").is_file()
                )
                if has_pkg or (reg == "usa" and cos == "a" and bag1_folder in bank_source.VARIANT_CHARACTER_ID):
                    options.append((f"{reg_label} — Traje {cos.upper()}", (reg, cos)))
    else:
        folder = asset_folder(move.get("character", ""))
        for reg, reg_label in (("usa", "Global (USA)"), ("jp", "Japonesa (JP)")):
            cdir = _bag2_chars_dir(config, reg)
            if cdir is None:
                continue
            for cos in ("a", "b"):
                if (cdir / folder / f"model_{cos}_p1/000.bin").is_file():
                    options.append((f"{reg_label} — Traje {cos.upper()}", (reg, cos)))
    return options


def bag1_choreography_bank_for_move(folder: str, role: str, slot: int | None) -> tuple[bytes | None, int | None]:
    """Resolve BAG1 Fever/Duet bank from bag1_alt.bin (kind=2), falling back to stock choreography."""
    if slot is None or role != "Fever" and not role.startswith("Duet"):
        return None, slot
    local_slot = slot - FEVER_SLOT_BASE if role == "Fever" and slot >= FEVER_SLOT_BASE else (
        slot - DUET_SLOT_BASE if role.startswith("Duet") and slot >= DUET_SLOT_BASE else None
    )
    if local_slot is None:
        return None, slot
    config = load_config(repo_root=ROOT)
    payload_dir = config.values.get("inputs.bag1_alt_payload")
    chr_id = bank_source.VARIANT_CHARACTER_ID.get(folder)
    if isinstance(payload_dir, Path) and chr_id is not None:
        report, blob_path = payload_dir / "alt_report.json", payload_dir / "payload/bag1_alt.bin"
        if report.is_file() and blob_path.is_file():
            try:
                data = json.loads(report.read_text(encoding="utf-8"))
                rows = data.get("rows", data.get("entries", []))
                base_off = min(r["alt_off"] for r in rows)
                for r in rows:
                    if r.get("kind") == 2 and r.get("chr") == chr_id:
                        is_duet = r.get("entry", 0) >= 30
                        if (role.startswith("Duet")) == is_duet:
                            blob = blob_path.read_bytes()
                            chunk = blob[r["alt_off"] - base_off : r["alt_off"] - base_off + r["alt_size"]]
                            return bank_source._members(chunk)[0], local_slot
            except (OSError, ValueError, KeyError, IndexError):
                pass
    viewer_work = config.values.get("paths.move_viewer_work")
    if isinstance(viewer_work, Path) and role == "Fever":
        fever = bank_source.bag1_viewer_fever(viewer_work, folder)
        if fever is not None:
            from tools.move_viewer.pose import animlib as _animlib
            if 0 <= local_slot < len(_animlib.anim_list(fever)):
                return fever, local_slot
    # Fallback to stock BAG2 choreography bank (same as in-game when no BAG1 override exists).
    assets, = require_paths(config, ("inputs.bag2jp_assets",))
    sub = "choreography_a/000.bin" if role == "Fever" else "choreography_b/000.bin"
    from tools.move_viewer import bag1_roster
    slug, _cos, _reg = bank_source.parse_bag1_key(folder)
    spec = bag1_roster.ROSTER_BY_SLUG.get(slug)
    base_folder = (spec.bag2_folder if spec and spec.bag2_folder else slug)
    path = assets / "archive/characters" / base_folder / sub
    return (path.read_bytes(), local_slot) if path.is_file() else (None, slot)


def bag1_character_source(folder: str):
    config = load_config(repo_root=ROOT)
    # Costume A of accepted payload characters (heat, strike, bi_o) uses bag1_alt_payload first.
    if ":" not in folder:
        payload_dir = config.values.get("inputs.bag1_alt_payload")
        if isinstance(payload_dir, Path) and payload_dir.is_dir():
            try:
                src = bank_source.variant_source(payload_dir, folder)
                if src is not None:
                    return src
            except (OSError, ValueError, KeyError):
                pass
    # Viewer-only BAG1->BAG2 prepared package under _work/move-viewer/bag1_characters/<slug>/<costume>/.
    viewer_work = config.values.get("paths.move_viewer_work")
    if isinstance(viewer_work, Path):
        try:
            src = bank_source.bag1_viewer_source(viewer_work, folder)
            if src is not None:
                return src
        except (OSError, ValueError, KeyError):
            return None
    return None


FEVER_SLOT_BASE = 101
DUET_SLOT_BASE = 126


def choreography_bank_for_move(name: str, role: str, slot: int | None) -> tuple[bytes | None, int | None]:
    """Resolve separate choreography_a (Fever) or choreography_b (Duet) bank and local slot."""
    if not name or slot is None:
        return None, slot
    if role == "Fever" and slot >= FEVER_SLOT_BASE:
        sub, local_slot = "choreography_a/000.bin", slot - FEVER_SLOT_BASE
    elif role.startswith("Duet") and slot >= DUET_SLOT_BASE:
        sub, local_slot = "choreography_b/000.bin", slot - DUET_SLOT_BASE
    else:
        return None, slot
    config = load_config(repo_root=ROOT)
    assets, = require_paths(config, ("inputs.bag2jp_assets",))
    path = assets / "archive/characters" / asset_folder(name) / sub
    return (path.read_bytes(), local_slot) if path.is_file() else (None, slot)


def character_bank(name: str) -> Path | None:
    config = load_config(repo_root=ROOT)
    assets, = require_paths(config, ("inputs.bag2jp_assets",))
    path = assets / "archive/characters" / asset_folder(name) / "model_a_p1/001.bin"
    return path if path.is_file() else None


def character_sources(name: str) -> list[swap_mod.BankSource]:
    """Source banks of the Assign panel: own bank, BAG1 variant, compatible other characters."""
    config = load_config(repo_root=ROOT)
    assets, payload = require_paths(config, ("inputs.bag2jp_assets", "inputs.bag1_alt_payload"))
    return bank_source.sources_for(assets / "archive/characters", payload, asset_folder(name))


def generate_mod(bank: Path, pairs: list[tuple[int, int]],
                 cross: swap_mod.CrossBank | None = None) -> str:
    """Write a disabled copy package (slot <- source) for every disc entry holding `bank`.

    With `cross` the sources are motions of cross.source (BAG1 variant / other character).
    """
    if cross is not None and (
        getattr(cross.source, "viewer_only", False)
        or getattr(cross.target, "viewer_only", False)
    ):
        raise ValueError(f"viewer-only source cannot generate a game mod: {cross.source.label}")
    config = load_config(repo_root=ROOT)
    viewer_work = config.values.get("paths.move_viewer_work")
    if isinstance(viewer_work, Path):
        for viewer_sub in ("bag1_characters", "bag3_characters"):
            v_root = (viewer_work / viewer_sub).resolve()
            if v_root in bank.resolve().parents:
                raise ValueError(f"viewer-only bank cannot generate a game mod: {bank}")
    disc, work = require_paths(config, ("inputs.bag2_disc", "paths.move_viewer_work"))
    swap_mod.check_disc(disc)
    folder = bank.parents[1].name
    package_id = f"bag2jp.test.move-assign-{folder.replace('_', '-')}"
    if cross:       # a distinct id keeps it from overwriting the own-bank package
        package_id += "-from-" + re.sub(r"[^a-z0-9]+", "-", cross.source.label.lower()).strip("-")
    out = assert_write_target(config, (work / "f2/pkg" / package_id / "1.0.0").resolve(), role="work")
    data = bank.read_bytes()
    entries = swap_mod.find_entries(disc, data)
    max_growth = 0
    if swap_mod.copy_growth(data, pairs, cross=cross) > 0:
        entries, max_growth = swap_mod.GROWTH_BUDGET[folder]
        entries = list(entries)
    elif cross:
        # Compatibility was checked against costume A only; costume 4 has another skeleton.
        entries = list(swap_mod.GROWTH_BUDGET[folder][0])
    origin = f" from {cross.source.label}" if cross else ""
    name = f"Move assign {folder}{origin}: " + ", ".join(f"{a}<-{b}" for a, b in pairs)
    install, = require_paths(config, ("paths.experimental_install",))
    spans = reservations.inventory((work / 'f2/pkg', install / 'mods/installed'))
    # BAG1 selector entries may only move when the installed exe follows relocated offsets
    # (b1v_bag2_off, bag2jp_bag1_versions.c; recorded take f3-bag1reloc-strike-20261121c).
    blocked = selector_policy.blocked_entries(SELECTOR_TABLE.read_text(encoding="utf-8"))
    if selector_policy.exe_follows_relocation(install / "BAG2JP.exe"):
        blocked = frozenset()
    overlays = package_plan.plan(disc, entries, pairs, spans, max_growth=max_growth,
                                 cross=cross, relocation_blocked=blocked)
    if out.exists():
        raise ValueError(f'Package already exists; preserved: {out}')
    swap_mod.write_package(out, package_id, name, overlays)
    note = " (jugador 1 y 2, traje A; traje 4 queda stock)" if max_growth or cross else ""
    return f"Mod generado (desactivado) en {out} — entradas BUST2.BIN {entries}{note}"


def animation_view() -> AnimationView:
    config = load_config(repo_root=ROOT)
    assets, = require_paths(config, ("inputs.bag2jp_assets",))
    return AnimationView(assets / "archive/characters")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tables", type=Path, help="move_tables.json (default: extract now)")
    parser.add_argument("--smoke", action="store_true", help="open, check the tree and quit")
    args = parser.parse_args(argv)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    window = MoveViewer(load_tables(args.tables))
    window.set_view_widget(animation_view())
    window.resize(1000, 650)
    window.show()
    if args.smoke:
        bag2 = window.tree.topLevelItem(1)
        count = bag2.childCount() if bag2 is not None else 0
        first = bag2.child(0).child(0).child(0) if count > 0 else None
        if first is not None:
            window.tree.setCurrentItem(first)
        print(f"smoke: {count} characters, first move {window.fields['label'].text()}"
              f" request {window.fields['request'].text()}")
        QTimer.singleShot(0, app.quit)
        app.exec()
        return 0 if count > 0 else 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
