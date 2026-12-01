"""Hardware-accelerated OpenGL 3D viewport for BAG1/BAG2/BAG3 character playback.

Renders posed BAG2 ``Model`` + ``WorldMesh`` + ``Tim`` directly on the GPU via
``PySide6.QtOpenGLWidgets.QOpenGLWidget`` and ``QOpenGLShaderProgram`` (no PyOpenGL needed).
Matches ``render_offline.py`` shading (``tex * vertex_color / 128``), PS1 transparent
texel discard (``0x0000``), and orthographic framing, at 60+ FPS with free real-time
360° yaw, vertical pitch, and scroll zoom.
"""
from __future__ import annotations

import ctypes
import math
from typing import Any

import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QMatrix4x4, QOpenGLFunctions
from PySide6.QtOpenGL import QOpenGLBuffer, QOpenGLShader, QOpenGLShaderProgram, QOpenGLTexture
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from .model_codec import Model, Tim, clut_to_rgba
from .pose import WorldMesh

# OpenGL constants (avoid PyOpenGL dependency)
GL_TRIANGLES = 0x0004
GL_FLOAT = 0x1406
GL_DEPTH_TEST = 0x0B71
GL_BLEND = 0x0BE2
GL_SRC_ALPHA = 0x0302
GL_ONE_MINUS_SRC_ALPHA = 0x0303
GL_CULL_FACE = 0x0B44
GL_COLOR_BUFFER_BIT = 0x4000
GL_DEPTH_BUFFER_BIT = 0x0100
GL_TEXTURE0 = 0x84C0
GL_LEQUAL = 0x0203

_VERT_SRC = """
#version 120
attribute vec3 a_pos;
attribute vec3 a_col;
attribute vec2 a_uv;
uniform mat4 u_mvp;
varying vec3 v_col;
varying vec2 v_uv;
void main() {
    gl_Position = u_mvp * vec4(a_pos, 1.0);
    v_col = a_col;
    v_uv = a_uv;
}
"""

_FRAG_SRC = """
#version 120
uniform sampler2D u_tex;
uniform int u_textured;
uniform float u_alpha;
varying vec3 v_col;
varying vec2 v_uv;
void main() {
    if (u_textured != 0) {
        vec4 t = texture2D(u_tex, v_uv);
        if (t.a < 0.05) discard;
        vec3 rgb = clamp(t.rgb * v_col * 1.9921875, 0.0, 1.0);
        gl_FragColor = vec4(rgb, t.a * u_alpha);
    } else {
        gl_FragColor = vec4(clamp(v_col, 0.0, 1.0), u_alpha);
    }
}
"""


class _ModelDrawIndex:
    """Pre-indexed triangle lookup tables for one BAG2 Model so per-frame VBO packing is vectorized."""

    def __init__(self, model: Model, tims: list[Tim]) -> None:
        # Group triangles by (slot, clut_row, semi_transparency) where slot=-1 means untextured.
        buckets: dict[tuple[int, int, int], list[tuple[Any, ...]]] = {}
        for n, node in enumerate(model.nodes):
            mesh = node.mesh
            if mesh is None or not mesh.primitives:
                continue
            for p in mesh.primitives:
                corners = ((0, 1, 2), (1, 3, 2)) if p.quad else ((0, 1, 2),)
                is_tex = p.uvs is not None and p.texture_slot is not None and 0 <= p.texture_slot < len(tims)
                if is_tex:
                    tim = tims[p.texture_slot]
                    tw = float(max(1, tim.pixels.shape[1]))
                    th = float(max(1, tim.pixels.shape[0]))
                    key = (int(p.texture_slot), int(p.clut_row), int(p.semi_transparency))
                else:
                    tw = th = 1.0
                    key = (-1, 0, int(p.semi_transparency))
                blist = buckets.setdefault(key, [])
                for c0, c1, c2 in corners:
                    v0, v1, v2 = p.vertices[c0], p.vertices[c1], p.vertices[c2]
                    # 0x2F: emit untextured Gouraud base layer first so transparent texels show it.
                    if p.base_colors is not None:
                        bc0, bc1, bc2 = p.base_colors[c0], p.base_colors[c1], p.base_colors[c2]
                        buckets.setdefault((-1, 0, 0), []).append(
                            (n, v0, v1, v2, bc0, bc1, bc2, None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
                        )
                    if p.vertex_rgb:
                        fixed_rgb = (
                            tuple(float(x) / 255.0 for x in p.vertex_rgb[c0]),
                            tuple(float(x) / 255.0 for x in p.vertex_rgb[c1]),
                            tuple(float(x) / 255.0 for x in p.vertex_rgb[c2]),
                        )
                        col0 = col1 = col2 = -1
                    elif p.rgb is not None:
                        rgb_f = tuple(float(x) / 255.0 for x in p.rgb)
                        fixed_rgb = (rgb_f, rgb_f, rgb_f)
                        col0 = col1 = col2 = -1
                    else:
                        fixed_rgb = None
                        col0, col1, col2 = p.colors[c0], p.colors[c1], p.colors[c2]
                    if is_tex:
                        u0, tv0 = p.uvs[c0]
                        u1, tv1 = p.uvs[c1]
                        u2, tv2 = p.uvs[c2]
                        blist.append((n, v0, v1, v2, col0, col1, col2, fixed_rgb,
                                      (u0 + 0.5) / tw, (tv0 + 0.5) / th,
                                      (u1 + 0.5) / tw, (tv1 + 0.5) / th,
                                      (u2 + 0.5) / tw, (tv2 + 0.5) / th))
                    else:
                        blist.append((n, v0, v1, v2, col0, col1, col2, fixed_rgb,
                                      0.0, 0.0, 0.0, 0.0, 0.0, 0.0))

        # Flatten into contiguous numpy arrays per bucket for O(1) vectorized per-frame assembly.
        self.batches: list[dict[str, Any]] = []
        # Sort opaque first (semi == 0), untextured base (-1) before textured, translucent last.
        for key in sorted(buckets.keys(), key=lambda k: (k[2] != 0, k[0], k[1])):
            rows = buckets[key]
            if not rows:
                continue
            nodes_arr = np.array([r[0] for r in rows], dtype=np.int32)
            v_arr = np.array([[r[1], r[2], r[3]] for r in rows], dtype=np.int32)
            c_arr = np.array([[r[4], r[5], r[6]] for r in rows], dtype=np.int32)
            has_fixed = any(r[7] is not None for r in rows)
            if has_fixed:
                fixed_arr = np.full((len(rows), 3, 3), 128.0 / 255.0, dtype=np.float32)
                for i, r in enumerate(rows):
                    if r[7] is not None:
                        fixed_arr[i] = r[7]
                fixed_flat = fixed_arr.reshape(-1, 3)
            else:
                fixed_flat = None
            uv_arr = np.array([[[r[8], r[9]], [r[10], r[11]], [r[12], r[13]]] for r in rows], dtype=np.float32)
            # Group by node inside bucket for fast vectorized slice gathers
            node_groups: list[tuple[int, np.ndarray, np.ndarray]] = []
            for nid in np.unique(nodes_arr):
                mask = nodes_arr == nid
                node_groups.append((int(nid), np.nonzero(mask)[0], v_arr[mask]))
            self.batches.append({
                "key": key,
                "count": len(rows) * 3,
                "n_tris": len(rows),
                "node_groups": node_groups,
                "c_idx": c_arr.reshape(-1),
                "fixed_rgb": fixed_flat,
                "uvs": uv_arr.reshape(-1, 2),
            })


class GLViewport(QOpenGLWidget):
    """Hardware-accelerated 3D display for BAG1/BAG2/BAG3 characters."""

    camera_changed = Signal(float, float, float)  # yaw_deg, pitch_deg, zoom

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumSize(160, 200)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Clic izq: mover modelo | Clic der: rotar 360° / inclinar | Rueda: zoom | Doble clic: reset")

        self._yaw_deg: float = 180.0
        self._pitch_deg: float = 0.0
        self._zoom: float = 1.0
        self._pan_x: float = 0.0
        self._pan_y: float = 0.0
        self._drag_pos = None
        self._drag_mode: str | None = None  # "pan" | "rotate"

        self._actors: list[tuple[Model, WorldMesh, list[Tim]]] = []
        self._model_indices: dict[int, _ModelDrawIndex] = {}
        self._tex_cache: dict[tuple[int, int, int, int], QOpenGLTexture] = {}
        self._tex_cache_dirty: bool = False
        self._center = np.zeros(3, dtype=np.float32)
        self._extent: float = 200.0
        self._bounds_locked: bool = False

        self._program: QOpenGLShaderProgram | None = None
        self._vbo: QOpenGLBuffer | None = None
        self._gl: QOpenGLFunctions | None = None
        self._draw_calls: list[tuple[int, int, tuple[int, int, int] | None, int]] = []
        self._vbo_data: np.ndarray | None = None
        self._vbo_dirty: bool = False
        self._gl_ready: bool = False

    def set_camera(self, yaw_deg: float, pitch_deg: float | None = None, zoom: float | None = None) -> None:
        self._yaw_deg = float(yaw_deg) % 360.0
        if pitch_deg is not None:
            self._pitch_deg = max(-75.0, min(75.0, float(pitch_deg)))
        if zoom is not None:
            self._zoom = max(0.35, min(3.5, float(zoom)))
        self.update()

    def reset_camera(self) -> None:
        self._yaw_deg = 180.0
        self._pitch_deg = 0.0
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self.camera_changed.emit(self._yaw_deg, self._pitch_deg, self._zoom)
        self.update()

    def clear_scene(self) -> None:
        self._actors = []
        self._draw_calls = []
        self._vbo_data = None
        self._bounds_locked = False
        self._model_indices.clear()
        self._tex_cache_dirty = True
        self.update()

    def set_actors(self, actors: list[tuple[Model, WorldMesh, list[Tim]]], *, reset_bounds: bool = False) -> None:
        """Update posed actors and rebuild interleaved VBO array in vectorized NumPy (~1 ms)."""
        self._actors = actors
        if reset_bounds:
            self._bounds_locked = False
            self._model_indices.clear()
            self._tex_cache_dirty = True

        chunks: list[np.ndarray] = []
        draw_calls: list[tuple[int, int, tuple[int, int, int] | None, int]] = []
        vert_cursor = 0
        all_lo = np.array([np.inf, np.inf, np.inf], dtype=np.float32)
        all_hi = np.array([-np.inf, -np.inf, -np.inf], dtype=np.float32)

        for model, world, tims in actors:
            mid = id(model)
            idx_obj = self._model_indices.get(mid)
            if idx_obj is None:
                # Keep cache bounded
                if len(self._model_indices) > 16:
                    self._model_indices.clear()
                idx_obj = _ModelDrawIndex(model, tims)
                self._model_indices[mid] = idx_obj

            colors = world.colors.astype(np.float32) * (1.0 / 255.0)
            n_cols = len(colors)
            default_col = np.array([128.0 / 255.0] * 3, dtype=np.float32)

            for batch in idx_obj.batches:
                n_tris = batch["n_tris"]
                pos_buf = np.zeros((n_tris, 3, 3), dtype=np.float32)
                valid_any = False
                for nid, tri_rows, v_idx in batch["node_groups"]:
                    npos = world.positions.get(nid)
                    if npos is None or len(npos) == 0:
                        continue
                    safe_v = np.clip(v_idx, 0, len(npos) - 1)
                    pos_buf[tri_rows] = npos[safe_v]
                    valid_any = True
                if not valid_any:
                    continue

                flat_pos = pos_buf.reshape(-1, 3)
                if not self._bounds_locked:
                    all_lo = np.minimum(all_lo, flat_pos.min(axis=0))
                    all_hi = np.maximum(all_hi, flat_pos.max(axis=0))

                c_idx = batch["c_idx"]
                fixed_rgb = batch["fixed_rgb"]
                if n_cols > 0:
                    safe_c = np.clip(c_idx, 0, n_cols - 1)
                    flat_col = colors[safe_c]
                    oob = (c_idx < 0) | (c_idx >= n_cols)
                    if oob.any():
                        flat_col = flat_col.copy()
                        if fixed_rgb is not None:
                            fixed_mask = c_idx == -1
                            flat_col[fixed_mask] = fixed_rgb[fixed_mask]
                            other_oob = oob & ~fixed_mask
                            if other_oob.any():
                                flat_col[other_oob] = default_col
                        else:
                            flat_col[oob] = default_col
                elif fixed_rgb is not None:
                    flat_col = fixed_rgb
                else:
                    flat_col = np.tile(default_col, (len(flat_pos), 1))

                inter = np.empty((len(flat_pos), 8), dtype=np.float32)
                inter[:, 0:3] = flat_pos
                inter[:, 3:6] = flat_col
                inter[:, 6:8] = batch["uvs"]
                chunks.append(inter)

                slot, clut_row, semi = batch["key"]
                tex_key = (id(tims[slot]), slot, clut_row, 1 if semi else 0) if slot >= 0 else None
                draw_calls.append((vert_cursor, len(flat_pos), tex_key, semi))
                vert_cursor += len(flat_pos)

        if not self._bounds_locked and np.isfinite(all_lo).all() and np.isfinite(all_hi).all():
            self._center = (all_lo + all_hi) * 0.5
            span = all_hi - all_lo
            self._extent = float(max(span[0], span[1], span[2], 1.0)) * 1.35
            self._bounds_locked = True

        self._vbo_data = np.concatenate(chunks, axis=0) if chunks else None
        self._draw_calls = draw_calls
        self._vbo_dirty = True
        self.update()

    # ------------------------------------------------------------ OpenGL lifecycle

    def initializeGL(self) -> None:
        ctx = self.context()
        if ctx is None:
            return
        self._gl = QOpenGLFunctions(ctx)
        self._gl.initializeOpenGLFunctions()

        prog = QOpenGLShaderProgram(self)
        prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Vertex, _VERT_SRC)
        prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Fragment, _FRAG_SRC)
        prog.bindAttributeLocation("a_pos", 0)
        prog.bindAttributeLocation("a_col", 1)
        prog.bindAttributeLocation("a_uv", 2)
        if not prog.link():
            return
        self._program = prog
        self._loc_mvp = prog.uniformLocation("u_mvp")
        self._loc_tex = prog.uniformLocation("u_tex")
        self._loc_textured = prog.uniformLocation("u_textured")
        self._loc_alpha = prog.uniformLocation("u_alpha")
        self._vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
        self._vbo.create()
        self._gl_ready = True

    def _get_texture(self, tex_key: tuple[int, int, int, int]) -> QOpenGLTexture | None:
        tex = self._tex_cache.get(tex_key)
        if tex is not None:
            return tex
        tim_id, slot, clut_row, semi_flag = tex_key
        target_tim: Tim | None = None
        for _m, _w, tims in self._actors:
            if 0 <= slot < len(tims) and id(tims[slot]) == tim_id:
                target_tim = tims[slot]
                break
        if target_tim is None:
            return None
        row = min(clut_row, len(target_tim.clut) - 1)
        palette_row = target_tim.clut[row]
        rgba = np.ascontiguousarray(clut_to_rgba(palette_row)[target_tim.pixels])
        if semi_flag:
            stp = (palette_row[target_tim.pixels] & 0x8000) != 0
            opaque = rgba[:, :, 3] > 0
            rgba[:, :, 3] = np.where(opaque & stp, 128, rgba[:, :, 3])
        h, w, _ = rgba.shape
        qimg = QImage(rgba.data, w, h, w * 4, QImage.Format.Format_RGBA8888).copy()
        tex = QOpenGLTexture(qimg)
        tex.setMinificationFilter(QOpenGLTexture.Filter.Nearest)
        tex.setMagnificationFilter(QOpenGLTexture.Filter.Nearest)
        tex.setWrapMode(QOpenGLTexture.WrapMode.ClampToEdge)
        if len(self._tex_cache) > 128:
            for old in self._tex_cache.values():
                old.destroy()
            self._tex_cache.clear()
        self._tex_cache[tex_key] = tex
        return tex

    def paintGL(self) -> None:
        gl = self._gl
        if gl is None or not self._gl_ready or self._program is None or self._vbo is None:
            return
        if self._tex_cache_dirty:
            for old in self._tex_cache.values():
                old.destroy()
            self._tex_cache.clear()
            self._tex_cache_dirty = False
        gl.glClearColor(40.0 / 255.0, 40.0 / 255.0, 48.0 / 255.0, 1.0)
        gl.glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        if self._vbo_data is None or not self._draw_calls:
            return

        gl.glEnable(GL_DEPTH_TEST)
        gl.glDepthFunc(GL_LEQUAL)
        gl.glDisable(GL_CULL_FACE)
        gl.glEnable(GL_BLEND)
        gl.glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        w = max(1, self.width())
        h = max(1, self.height())
        aspect = w / float(h)
        half_h = (self._extent * 0.5) / self._zoom
        half_w = half_h * aspect
        z_far = max(2000.0, self._extent * 4.0)

        mvp = QMatrix4x4()
        mvp.ortho(
            half_w + self._pan_x,
            -half_w + self._pan_x,
            -half_h - self._pan_y,
            half_h - self._pan_y,
            -z_far,
            z_far,
        )
        mvp.rotate(self._pitch_deg, 1.0, 0.0, 0.0)
        mvp.rotate(self._yaw_deg + 180.0, 0.0, 1.0, 0.0)
        mvp.translate(-float(self._center[0]), -float(self._center[1]), -float(self._center[2]))

        self._program.bind()
        self._program.setUniformValue(self._loc_mvp, mvp)
        gl.glUniform1i(self._loc_tex, 0)

        self._vbo.bind()
        if self._vbo_dirty:
            buf = np.ascontiguousarray(self._vbo_data, dtype=np.float32)
            self._vbo.allocate(buf.tobytes(), int(buf.nbytes))
            self._vbo_dirty = False

        stride = 8 * 4  # 8 float32 per vertex
        self._program.enableAttributeArray(0)
        self._program.enableAttributeArray(1)
        self._program.enableAttributeArray(2)
        self._program.setAttributeBuffer(0, GL_FLOAT, 0, 3, stride)
        self._program.setAttributeBuffer(1, GL_FLOAT, 12, 3, stride)
        self._program.setAttributeBuffer(2, GL_FLOAT, 24, 2, stride)

        gl.glActiveTexture(GL_TEXTURE0)
        for first, count, tex_key, semi in self._draw_calls:
            if tex_key is not None:
                tex = self._get_texture(tex_key)
                if tex is not None:
                    tex.bind(0)
                    gl.glUniform1f(self._loc_alpha, 1.0)
                    gl.glUniform1i(self._loc_textured, 1)
                else:
                    gl.glUniform1f(self._loc_alpha, 0.5 if semi else 1.0)
                    gl.glUniform1i(self._loc_textured, 0)
            else:
                gl.glUniform1f(self._loc_alpha, 0.5 if semi else 1.0)
                gl.glUniform1i(self._loc_textured, 0)
            gl.glDrawArrays(GL_TRIANGLES, first, count)

        self._program.disableAttributeArray(0)
        self._program.disableAttributeArray(1)
        self._program.disableAttributeArray(2)
        self._vbo.release()
        self._program.release()

    # ------------------------------------------------------------ Mouse camera controls

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.position()
            self._drag_mode = "pan"
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        if event.button() == Qt.MouseButton.RightButton:
            self._drag_pos = event.position()
            self._drag_mode = "rotate"
            self.setCursor(Qt.CursorShape.SizeAllCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and self._drag_mode is not None:
            pos = event.position()
            dx = float(pos.x() - self._drag_pos.x())
            dy = float(pos.y() - self._drag_pos.y())
            self._drag_pos = pos
            if self._drag_mode == "pan" and (event.buttons() & Qt.MouseButton.LeftButton):
                h = max(1, self.height())
                world_per_px = (self._extent / self._zoom) / float(h)
                self._pan_x += dx * world_per_px
                self._pan_y -= dy * world_per_px
                self.update()
                event.accept()
                return
            if self._drag_mode == "rotate" and (event.buttons() & Qt.MouseButton.RightButton):
                self._yaw_deg = (self._yaw_deg + dx * 0.7) % 360.0
                self._pitch_deg = max(-75.0, min(75.0, self._pitch_deg + dy * 0.5))
                self.camera_changed.emit(self._yaw_deg, self._pitch_deg, self._zoom)
                self.update()
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton) and self._drag_pos is not None:
            self._drag_pos = None
            self._drag_mode = None
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.reset_camera()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event) -> None:
        delta = event.angleDelta().y()
        if delta != 0:
            factor = 1.1 if delta > 0 else (1.0 / 1.1)
            self._zoom = max(0.35, min(3.5, self._zoom * factor))
            self.camera_changed.emit(self._yaw_deg, self._pitch_deg, self._zoom)
            self.update()
            event.accept()
            return
        super().wheelEvent(event)
