#!/usr/bin/env python3
"""
J.A.R.V.I.S. INTERNAL 3D CYBERSPACE — Cinema VFX Edition (v1.1)
---------------------------------------------------------------
Movie-realistic unlimited 3D metallic-glass cyberspace inspired by the
Avengers: Age of Ultron digital data-city (Animal Logic VFX):

- Photorealistic procedural smoked-glass & brushed-titanium cube textures
  (micro-circuitry, Stark data ledgers, blueprints, warm amber memory cores,
  and specular glass reflections — zero flat untextured game polygons).
- Truly unlimited 3D architectural canyon world streaming deterministic chunks
  around your camera in all directions with cinema depth fog & anamorphic glare.
- 100% ON-DEMAND holographic display (hidden by default until requested via JSON):
    * Video playback across 4 to 12 joined metallic cubes (`video_path`)
    * Image viewer on a single 3D glass-metal cube (`1`) or giant multi-cube wall (`2..12`)
    * Crisp Stark holographic text readout on `1..12` cubes (`display_text`, `display_title`)
    * On-demand live telemetry screen (`display_mode: "telemetry"`)
    * Clean dismissal (`display_mode: "none"` or `clear_display: true`)
- Strictly stationary by default (never moves, drifts, or rotates on its own).
- Zero HUD/upper bar, zero keyboard controls, adaptive PC screen window.
- Controlled live by mouse (Left-Drag rotate, Right/Middle-Drag pan, Scroll
  fly/zoom) and `jarvis_internal_state.json` (or UDP 127.0.0.1:50556).

Requirements:
    pip install pygame PyOpenGL numpy psutil
Optional (for local MP4/MOV/AVI video playback):
    pip install opencv-python
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import math
import os
import socket
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
import psutil
import pygame
from pygame.locals import (
    DOUBLEBUF,
    FULLSCREEN,
    MOUSEBUTTONDOWN,
    MOUSEBUTTONUP,
    MOUSEMOTION,
    OPENGL,
    QUIT,
    RESIZABLE,
    VIDEORESIZE,
)
from OpenGL.GL import (
    GL_ARRAY_BUFFER,
    GL_BLEND,
    GL_CLAMP_TO_EDGE,
    GL_COLOR_ARRAY,
    GL_COLOR_BUFFER_BIT,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_EXP2,
    GL_FLOAT,
    GL_FOG,
    GL_FOG_COLOR,
    GL_FOG_DENSITY,
    GL_FOG_HINT,
    GL_FOG_MODE,
    GL_LESS,
    GL_LINEAR,
    GL_LINES,
    GL_LINE_SMOOTH,
    GL_LINE_SMOOTH_HINT,
    GL_MODELVIEW,
    GL_NICEST,
    GL_ONE,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_PROJECTION,
    GL_QUADS,
    GL_RGB,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_STATIC_DRAW,
    GL_TEXTURE_2D,
    GL_TEXTURE_COORD_ARRAY,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_WRAP_S,
    GL_TEXTURE_WRAP_T,
    GL_TRIANGLES,
    GL_UNSIGNED_BYTE,
    GL_VERTEX_ARRAY,
    glBegin,
    glBindBuffer,
    glBindTexture,
    glBlendFunc,
    glBufferData,
    glClear,
    glClearColor,
    glColor4f,
    glColorPointer,
    glCopyTexSubImage2D,
    glDeleteBuffers,
    glDeleteTextures,
    glDepthFunc,
    glDepthMask,
    glDisable,
    glDisableClientState,
    glDrawArrays,
    glEnable,
    glEnableClientState,
    glEnd,
    glFogf,
    glFogfv,
    glFogi,
    glGenBuffers,
    glGenTextures,
    glHint,
    glLineWidth,
    glLoadIdentity,
    glMatrixMode,
    glOrtho,
    glPopMatrix,
    glPushMatrix,
    glRotatef,
    glTexCoord2f,
    glTexCoordPointer,
    glTexImage2D,
    glTexParameteri,
    glTexSubImage2D,
    glTranslatef,
    glVertex2f,
    glVertex3f,
    glVertexPointer,
    glViewport,
)
from OpenGL.GLU import gluPerspective

MOUSEWHEEL_EVENT = getattr(pygame, "MOUSEWHEEL", None)

STATE_FILE = "jarvis_internal_state.json"
UDP_HOST = "127.0.0.1"
UDP_PORT = 50556
TARGET_FPS = 60
DEFAULT_WINDOW_SCALE = 0.85
MIN_WINDOW_WIDTH = 320
MIN_WINDOW_HEIGHT = 240

# Movie-accurate dark obsidian-steel & Stark-cyan themes:
# (metallic_body_rgb, edge_glow_rgb, specular_hot_rgb, amber_accent_rgb, bg_fog_rgb)
COLOR_THEMES: Dict[
    str,
    Tuple[
        Tuple[float, float, float],
        Tuple[float, float, float],
        Tuple[float, float, float],
        Tuple[float, float, float],
        Tuple[float, float, float],
    ],
] = {
    "stark_blue": (
        (0.11, 0.21, 0.29),
        (0.26, 0.78, 0.96),
        (0.84, 0.97, 1.00),
        (1.00, 0.56, 0.10),
        (0.008, 0.018, 0.028),
    ),
    "ice_blue": (
        (0.14, 0.26, 0.36),
        (0.42, 0.86, 1.00),
        (0.90, 0.99, 1.00),
        (0.96, 0.68, 0.24),
        (0.010, 0.022, 0.036),
    ),
    "cyan": (
        (0.08, 0.24, 0.28),
        (0.10, 0.88, 0.92),
        (0.82, 1.00, 1.00),
        (1.00, 0.54, 0.10),
        (0.005, 0.020, 0.026),
    ),
    "gold": (
        (0.28, 0.18, 0.08),
        (1.00, 0.64, 0.14),
        (1.00, 0.95, 0.78),
        (0.32, 0.82, 1.00),
        (0.018, 0.011, 0.004),
    ),
}

GLOW_LEVEL_PRESETS: Dict[str, Tuple[float, bool]] = {
    "OFF": (0.0, False),
    "LOW": (0.28, False),
    "MEDIUM": (0.56, True),
    "HIGH": (0.88, True),
    "ULTRA": (1.30, True),
}

GLOW_THICKNESS_PRESETS: Dict[str, float] = {
    "THIN": 0.45,
    "LOW": 0.55,
    "MEDIUM": 0.75,
    "NORMAL": 0.75,
    "HIGH": 1.15,
    "THICK": 1.40,
    "ULTRA": 1.85,
}

# Clean cube layouts from single cube (1) up to 12 joined metallic cubes
DISPLAY_CUBE_GRIDS: Dict[int, Tuple[int, int]] = {
    1: (1, 1),
    2: (2, 1),
    4: (2, 2),
    6: (3, 2),
    8: (4, 2),
    9: (3, 3),
    12: (4, 3),
}

_UNIT_CUBE_CORNERS = np.array(
    [
        [-0.5, -0.5, -0.5],
        [0.5, -0.5, -0.5],
        [0.5, 0.5, -0.5],
        [-0.5, 0.5, -0.5],
        [-0.5, -0.5, 0.5],
        [0.5, -0.5, 0.5],
        [0.5, 0.5, 0.5],
        [-0.5, 0.5, 0.5],
    ],
    dtype=np.float32,
)

# 6 faces -> 12 triangles = 36 vertices
_CUBE_TRI_IDX = np.array(
    [
        4, 5, 6, 4, 6, 7,  # +Z front
        1, 0, 3, 1, 3, 2,  # -Z back
        5, 1, 2, 5, 2, 6,  # +X right
        0, 4, 7, 0, 7, 3,  # -X left
        7, 6, 2, 7, 2, 3,  # +Y top
        0, 1, 5, 0, 5, 4,  # -Y bottom
    ],
    dtype=np.int32,
)

# Base per-face UV coordinates for 6 faces (36 vertices)
_FACE_UV = np.array([[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]], dtype=np.float32)
_CUBE_BASE_UV = np.tile(_FACE_UV, (6, 1))

_CUBE_EDGE_IDX = np.array(
    [
        0, 1, 1, 2, 2, 3, 3, 0,
        4, 5, 5, 6, 6, 7, 7, 4,
        0, 4, 1, 5, 2, 6, 3, 7,
    ],
    dtype=np.int32,
)

# Studio-lit brushed obsidian-titanium directional shading
_METALLIC_FACE_SHADE = np.array([1.06, 0.44, 0.78, 0.66, 1.38, 0.30], dtype=np.float32)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def next_pow2(n: int) -> int:
    p = 1
    while p < n:
        p <<= 1
    return p


def _parse_bool(val: Any) -> Optional[bool]:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    if isinstance(val, str):
        s = val.strip().lower()
        if s in ("true", "1", "yes", "on"):
            return True
        if s in ("false", "0", "no", "off"):
            return False
    return None


def detect_screen_window_size(scale: float = DEFAULT_WINDOW_SCALE) -> Tuple[int, int]:
    sc = clamp(float(scale), 0.30, 1.0)
    try:
        info = pygame.display.Info()
        sw = int(getattr(info, "current_w", 0) or 0)
        sh = int(getattr(info, "current_h", 0) or 0)
        if sw >= MIN_WINDOW_WIDTH and sh >= MIN_WINDOW_HEIGHT:
            return max(MIN_WINDOW_WIDTH, int(sw * sc)), max(MIN_WINDOW_HEIGHT, int(sh * sc))
    except Exception:
        pass
    return 960, 600


# ============================================================================
# 1. PROCEDURAL CINEMA METALLIC-GLASS CUBE TEXTURE ATLAS (512x512, 4 VARIANTS)
# ============================================================================


def create_cinema_cube_atlas_texture(theme: str = "stark_blue") -> int:
    """
    Generates a 512x512 2x2 texture atlas of movie-realistic smoked-glass &
    brushed-titanium data cubes (matching Age of Ultron cyberspace frames):
      (0,0): Smoked dark glass + brushed steel bevel + studio reflection streak
      (1,0): Stark data-ledger cube (horizontal glowing micro-code striations)
      (0,1): Schematic / holographic radar-circuitry glass cube
      (1,1): Warm fiery J.A.R.V.I.S. amber-gold internal memory core cube
    """
    body_rgb, edge_rgb, hot_rgb, amber_rgb, _ = COLOR_THEMES.get(theme, COLOR_THEMES["stark_blue"])
    sz = 512
    half = 256
    atlas = np.zeros((sz, sz, 4), dtype=np.uint8)
    rng = np.random.default_rng(77119)

    yy, xx = np.mgrid[0:half, 0:half].astype(np.float32)
    u = xx / float(half - 1)
    v = yy / float(half - 1)

    # Shared brushed titanium metallic micro-grain + glossy diagonal glass reflection
    brushed = 0.88 + 0.12 * np.sin(yy * 1.9 + rng.uniform(-0.2, 0.2, size=(half, 1)))
    spec_diag = np.exp(-((u * 0.72 + v * 0.55 - 0.68) ** 2) * 34.0) * 0.38
    edge_dist = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v))
    bevel_outer = (edge_dist < 0.032).astype(np.float32)
    bevel_inner = ((edge_dist >= 0.032) & (edge_dist < 0.052)).astype(np.float32)
    corner_mark = (((u < 0.12) | (u > 0.88)) & ((v < 0.12) | (v > 0.88)) & (edge_dist < 0.065)).astype(np.float32)

    def _fill_tile(tx: int, ty: int, base_c: Tuple[float, float, float], glow_c: Tuple[float, float, float], pattern: np.ndarray, alpha_base: float) -> None:
        img = np.zeros((half, half, 4), dtype=np.float32)
        for ch in range(3):
            glass = base_c[ch] * brushed * (0.52 + 0.35 * (1.0 - edge_dist))
            pat = glow_c[ch] * pattern
            rim = hot_rgb[ch] * (bevel_outer * 0.78 + corner_mark * 0.55 + spec_diag * 0.72)
            inner_rim = glow_c[ch] * bevel_inner * 0.32
            img[:, :, ch] = np.clip(glass + pat + rim + inner_rim, 0.0, 1.0)
        img[:, :, 3] = np.clip(alpha_base + bevel_outer * 0.35 + pattern * 0.25 + spec_diag * 0.20, 0.55, 0.98)
        atlas[ty * half : (ty + 1) * half, tx * half : (tx + 1) * half, :] = (img * 255.0).astype(np.uint8)

    # Tile (0,0): Dark smoked obsidian glass + fine subtle hex/circuit grid
    grid0 = (((xx.astype(np.int32) % 24) == 0) | ((yy.astype(np.int32) % 24) == 0)).astype(np.float32) * 0.16
    inner_box = ((edge_dist > 0.14) & (edge_dist < 0.155)).astype(np.float32) * 0.30
    _fill_tile(0, 0, body_rgb, edge_rgb, grid0 + inner_box, 0.82)

    # Tile (1,0): Stark horizontal micro-code / server telemetry ledger lines
    row_mask = ((yy.astype(np.int32) % 9) < 3).astype(np.float32)
    row_len = rng.uniform(0.25, 0.92, size=(half // 9 + 1, 1))
    row_len_img = np.repeat(row_len, 9, axis=0)[:half, :]
    bars = row_mask * ((u > 0.10) & (u < row_len_img)).astype(np.float32) * 0.55
    ticks = (((xx.astype(np.int32) % 16) < 2) & ((yy.astype(np.int32) % 18) < 4)).astype(np.float32) * 0.35
    _fill_tile(1, 0, body_rgb, edge_rgb, bars + ticks, 0.84)

    # Tile (0,1): Holographic blueprint / concentric iris-schematic cube
    dx, dy = u - 0.5, v - 0.5
    rr = np.sqrt(dx * dx + dy * dy)
    circ = (np.exp(-np.abs(rr - 0.28) * 55.0) + np.exp(-np.abs(rr - 0.16) * 65.0)) * 0.65
    cross = ((np.abs(dx) < 0.008) | (np.abs(dy) < 0.008)).astype(np.float32) * (rr < 0.36).astype(np.float32) * 0.32
    _fill_tile(0, 1, body_rgb, edge_rgb, circ + cross, 0.83)

    # Tile (1,1): Warm fiery J.A.R.V.I.S. amber-gold memory core cube
    amber_bands = np.exp(-((v - 0.5) ** 2) * 18.0) * (0.45 + 0.45 * np.sin(yy * 0.65) ** 2)
    amber_stripes = (((yy.astype(np.int32) % 6) < 2) & (u > 0.12) & (u < 0.88)).astype(np.float32) * 0.55
    amber_body = (amber_rgb[0] * 0.28, amber_rgb[1] * 0.22, amber_rgb[2] * 0.12)
    _fill_tile(1, 1, amber_body, amber_rgb, np.clip(amber_bands + amber_stripes * 0.5, 0.0, 1.0), 0.88)

    tex_id = int(glGenTextures(1))
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, sz, sz, 0, GL_RGBA, GL_UNSIGNED_BYTE, atlas)
    glBindTexture(GL_TEXTURE_2D, 0)
    return tex_id


# ============================================================================
# 2. UNLIMITED ARCHITECTURAL DATA-CANYON CHUNK WORLD
# ============================================================================


class CinemaCyberspaceChunk:
    """Dense multi-scale textured metallic-glass server canyon sector (matches movie stills)."""

    def __init__(self, key: Tuple[int, int, int], chunk_size: float, theme: str) -> None:
        self.key = key
        self.solid_v = np.zeros((0, 3), dtype=np.float32)
        self.solid_uv = np.zeros((0, 2), dtype=np.float32)
        self.solid_c = np.zeros((0, 4), dtype=np.float32)
        self.edge_v = np.zeros((0, 3), dtype=np.float32)
        self.edge_c = np.zeros((0, 4), dtype=np.float32)
        self.rail_v = np.zeros((0, 3), dtype=np.float32)
        self.rail_c = np.zeros((0, 4), dtype=np.float32)

        self.vbo_sv: Optional[int] = None
        self.vbo_suv: Optional[int] = None
        self.vbo_sc: Optional[int] = None
        self.vbo_ev: Optional[int] = None
        self.vbo_ec: Optional[int] = None
        self.vbo_rv: Optional[int] = None
        self.vbo_rc: Optional[int] = None
        self._build(key, chunk_size, theme)

    def _build(self, key: Tuple[int, int, int], chunk_size: float, theme: str) -> None:
        gx, gy, gz = key
        h = hashlib.blake2b(f"{gx}:{gy}:{gz}:ultron_cyberspace_v11".encode("utf-8"), digest_size=8).digest()
        seed = int.from_bytes(h, "little") & 0xFFFFFFFF
        rng = np.random.default_rng(seed)

        _, edge_rgb, hot_rgb, amber_rgb, _ = COLOR_THEMES.get(theme, COLOR_THEMES["stark_blue"])
        edge_arr = np.array(edge_rgb, dtype=np.float32)
        hot_arr = np.array(hot_rgb, dtype=np.float32)
        amber_arr = np.array(amber_rgb, dtype=np.float32)

        ox, oy, oz = gx * chunk_size, gy * chunk_size, gz * chunk_size
        sv_list: List[np.ndarray] = []
        suv_list: List[np.ndarray] = []
        sc_list: List[np.ndarray] = []
        ev_list: List[np.ndarray] = []
        ec_list: List[np.ndarray] = []
        rv_list: List[np.ndarray] = []
        rc_list: List[np.ndarray] = []

        # Build 4 dense architectural cube-towers / data-clusters per chunk (instead of sparse random boxes!)
        for cl_idx in range(4):
            # Cluster anchor snapped to architectural canyon lanes
            ax = ox + float(rng.uniform(-0.42, 0.42)) * chunk_size
            ay = oy + float(rng.uniform(-0.42, 0.42)) * chunk_size
            az = oz + float(rng.uniform(-0.42, 0.42)) * chunk_size
            is_amber_cluster = (cl_idx == 3) and (rng.random() < 0.22)

            # Pack 11 multi-scale cubes tightly around each tower anchor
            for _ in range(11):
                cx = round((ax + float(rng.normal(0.0, 0.58))) / 0.28) * 0.28
                cy = round((ay + float(rng.normal(0.0, 0.68))) / 0.28) * 0.28
                cz = round((az + float(rng.normal(0.0, 0.58))) / 0.28) * 0.28

                # Keep central viewing corridor clean for on-demand holographic displays
                if abs(cx) < 2.35 and abs(cy) < 1.65 and -1.8 < cz < 4.8:
                    continue

                # Wide cinematic scale mix: micro data-nodes, medium server blocks, glossy monoliths
                tier = float(rng.random())
                if tier < 0.45:
                    base = float(rng.uniform(0.10, 0.22))
                elif tier < 0.82:
                    base = float(rng.uniform(0.24, 0.44))
                else:
                    base = float(rng.uniform(0.48, 0.82))

                sx = base * float(rng.choice([1.0, 1.0, 1.0, 1.45]))
                sy = base * float(rng.choice([1.0, 1.0, 0.55, 1.75]))
                sz = base * float(rng.choice([1.0, 1.0, 1.0, 1.35]))

                center = np.array([cx, cy, cz], dtype=np.float32)
                dims = np.array([sx, sy, sz], dtype=np.float32)
                corners = (_UNIT_CUBE_CORNERS * dims[np.newaxis, :] + center[np.newaxis, :]).astype(np.float32)

                # Choose texture tile from 2x2 cinema atlas
                if is_amber_cluster and rng.random() < 0.65:
                    tx, ty = 1, 1  # Warm J.A.R.V.I.S. amber-gold memory cube
                    edge_col = amber_arr
                else:
                    tile_pick = int(rng.choice([0, 0, 1, 2]))
                    tx, ty = tile_pick % 2, tile_pick // 2
                    edge_col = hot_arr if rng.random() < 0.18 else edge_arr

                uv = _CUBE_BASE_UV * 0.492 + np.array([tx * 0.5 + 0.004, ty * 0.5 + 0.004], dtype=np.float32)
                sv_list.append(corners[_CUBE_TRI_IDX])
                suv_list.append(uv)

                # Directional studio metallic shading modulates the high-res glass-steel texture
                fc = np.empty((36, 4), dtype=np.float32)
                sheen = float(rng.uniform(0.84, 1.16))
                for f_i in range(6):
                    sh = clamp(float(_METALLIC_FACE_SHADE[f_i]) * sheen, 0.28, 1.15)
                    fc[f_i * 6 : (f_i + 1) * 6, :3] = sh
                    fc[f_i * 6 : (f_i + 1) * 6, 3] = 0.94
                sc_list.append(fc)

                # Crisp razor-sharp specular bevel edges (subtler so texture shines through!)
                ev_list.append(corners[_CUBE_EDGE_IDX])
                ec = np.empty((24, 4), dtype=np.float32)
                ec[:, :3] = np.clip(edge_col * float(rng.uniform(0.85, 1.12)), 0.0, 1.0)
                ec[:, 3] = 0.62 if tier < 0.45 else 0.78
                ec_list.append(ec)

        # Architectural fiber-optic light conduits & horizontal data-streams
        for _ in range(10):
            axis = int(rng.choice([0, 0, 1, 2]))
            p0 = np.array(
                [
                    ox + float(rng.uniform(-0.46, 0.46)) * chunk_size,
                    oy + float(rng.uniform(-0.46, 0.46)) * chunk_size,
                    oz + float(rng.uniform(-0.46, 0.46)) * chunk_size,
                ],
                dtype=np.float32,
            )
            p0 = np.round(p0 / 0.56) * 0.56
            if abs(p0[0]) < 2.2 and abs(p0[1]) < 1.6 and -1.8 < p0[2] < 4.8:
                continue
            p1 = p0.copy()
            p1[axis] += float(rng.uniform(1.5, 6.2)) * float(rng.choice([-1.0, 1.0]))
            rv_list.append(np.vstack([p0, p1]))
            rc = np.empty((2, 4), dtype=np.float32)
            col = amber_arr if rng.random() < 0.12 else edge_arr
            rc[:, :3] = col
            rc[0, 3] = 0.36
            rc[1, 3] = 0.05
            rc_list.append(rc)

        if sv_list:
            self.solid_v = np.ascontiguousarray(np.vstack(sv_list), dtype=np.float32)
            self.solid_uv = np.ascontiguousarray(np.vstack(suv_list), dtype=np.float32)
            self.solid_c = np.ascontiguousarray(np.vstack(sc_list), dtype=np.float32)
        if ev_list:
            self.edge_v = np.ascontiguousarray(np.vstack(ev_list), dtype=np.float32)
            self.edge_c = np.ascontiguousarray(np.vstack(ec_list), dtype=np.float32)
        if rv_list:
            self.rail_v = np.ascontiguousarray(np.vstack(rv_list), dtype=np.float32)
            self.rail_c = np.ascontiguousarray(np.vstack(rc_list), dtype=np.float32)

    def upload(self) -> None:
        self.release()
        try:
            def _up(arr: np.ndarray) -> Optional[int]:
                if len(arr) == 0:
                    return None
                bid = int(glGenBuffers(1))
                glBindBuffer(GL_ARRAY_BUFFER, bid)
                glBufferData(GL_ARRAY_BUFFER, arr.nbytes, arr, GL_STATIC_DRAW)
                return bid

            self.vbo_sv = _up(self.solid_v)
            self.vbo_suv = _up(self.solid_uv)
            self.vbo_sc = _up(self.solid_c)
            self.vbo_ev = _up(self.edge_v)
            self.vbo_ec = _up(self.edge_c)
            self.vbo_rv = _up(self.rail_v)
            self.vbo_rc = _up(self.rail_c)
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        except Exception:
            self.release()

    def release(self) -> None:
        bufs = [b for b in (self.vbo_sv, self.vbo_suv, self.vbo_sc, self.vbo_ev, self.vbo_ec, self.vbo_rv, self.vbo_rc) if b is not None]
        if bufs:
            try:
                glDeleteBuffers(len(bufs), bufs)
            except Exception:
                pass
        self.vbo_sv = self.vbo_suv = self.vbo_sc = self.vbo_ev = self.vbo_ec = self.vbo_rv = self.vbo_rc = None

    def draw_textured_solids(self) -> None:
        if len(self.solid_v) == 0:
            return
        if self.vbo_sv is not None and self.vbo_suv is not None and self.vbo_sc is not None:
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo_sv)
            glVertexPointer(3, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo_suv)
            glTexCoordPointer(2, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo_sc)
            glColorPointer(4, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        else:
            glVertexPointer(3, GL_FLOAT, 0, self.solid_v)
            glTexCoordPointer(2, GL_FLOAT, 0, self.solid_uv)
            glColorPointer(4, GL_FLOAT, 0, self.solid_c)
        glDrawArrays(GL_TRIANGLES, 0, len(self.solid_v))

    def _draw_lines(self, vp: Optional[int], vc: Optional[int], ap: np.ndarray, ac: np.ndarray) -> None:
        if len(ap) == 0:
            return
        if vp is not None and vc is not None:
            glBindBuffer(GL_ARRAY_BUFFER, vp)
            glVertexPointer(3, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, vc)
            glColorPointer(4, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        else:
            glVertexPointer(3, GL_FLOAT, 0, ap)
            glColorPointer(4, GL_FLOAT, 0, ac)
        glDrawArrays(GL_LINES, 0, len(ap))

    def draw_edges_and_rails(self, glow_thick: float, dual_pass: bool) -> None:
        glLineWidth(clamp(1.15 * (0.7 + 0.3 * glow_thick), 1.0, 2.4))
        self._draw_lines(self.vbo_ev, self.vbo_ec, self.edge_v, self.edge_c)
        if dual_pass:
            glLineWidth(clamp(2.4 * glow_thick, 1.3, 4.2))
            self._draw_lines(self.vbo_ev, self.vbo_ec, self.edge_v, self.edge_c)
        glLineWidth(1.0)
        self._draw_lines(self.vbo_rv, self.vbo_rc, self.rail_v, self.rail_c)


class UnlimitedCyberspaceWorld:
    """Streams dense textured metallic-glass canyon chunks seamlessly around any camera position."""

    def __init__(self, chunk_size: float = 5.8, radius_chunks: int = 2, theme: str = "stark_blue") -> None:
        self.chunk_size = chunk_size
        self.radius_chunks = radius_chunks
        self.theme = theme if theme in COLOR_THEMES else "stark_blue"
        self.chunks: Dict[Tuple[int, int, int], CinemaCyberspaceChunk] = {}
        self._last_center: Optional[Tuple[int, int, int]] = None
        self.atlas_tex: int = 0

    def ensure_atlas(self) -> None:
        if not self.atlas_tex:
            self.atlas_tex = create_cinema_cube_atlas_texture(self.theme)

    def set_theme(self, theme: str) -> None:
        t = theme.strip().lower()
        if t in COLOR_THEMES and t != self.theme:
            self.release()
            self.theme = t
            self._last_center = None
            self.ensure_atlas()

    def release(self) -> None:
        for ch in self.chunks.values():
            ch.release()
        self.chunks.clear()
        self._last_center = None
        if self.atlas_tex:
            try:
                glDeleteTextures([self.atlas_tex])
            except Exception:
                pass
            self.atlas_tex = 0

    def reupload_all(self) -> None:
        self.atlas_tex = 0
        self.ensure_atlas()
        for ch in self.chunks.values():
            ch.vbo_sv = ch.vbo_suv = ch.vbo_sc = ch.vbo_ev = ch.vbo_ec = ch.vbo_rv = ch.vbo_rc = None
            ch.upload()

    def update_around(self, cam_x: float, cam_y: float, cam_z: float) -> None:
        cx = int(round(cam_x / self.chunk_size))
        cy = int(round(cam_y / self.chunk_size))
        cz = int(round(cam_z / self.chunk_size))
        center = (cx, cy, cz)
        if center == self._last_center and self.chunks:
            return
        self._last_center = center

        r = self.radius_chunks
        needed: Set[Tuple[int, int, int]] = set()
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dy * dy + dz * dz <= (r * r + 2):
                        needed.add((cx + dx, cy + dy, cz + dz))

        for old_k in list(self.chunks.keys()):
            if old_k not in needed:
                self.chunks[old_k].release()
                del self.chunks[old_k]

        for k in needed:
            if k not in self.chunks:
                ch = CinemaCyberspaceChunk(k, self.chunk_size, self.theme)
                ch.upload()
                self.chunks[k] = ch

    def draw(self, glow_thick: float, dual_pass: bool) -> None:
        self.ensure_atlas()
        # 1. Depth-tested textured smoked-glass & brushed-steel cube city
        glEnable(GL_DEPTH_TEST)
        glDepthMask(True)
        glEnable(GL_TEXTURE_2D)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)
        glBindTexture(GL_TEXTURE_2D, self.atlas_tex)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        for ch in self.chunks.values():
            ch.draw_textured_solids()
        glBindTexture(GL_TEXTURE_2D, 0)
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)
        glDisable(GL_TEXTURE_2D)

        # 2. Additive specular edge bevels & fiber-optic light conduits
        glDepthMask(False)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        for ch in self.chunks.values():
            ch.draw_edges_and_rails(glow_thick, dual_pass)
        glDepthMask(True)


# ============================================================================
# 3. ON-DEMAND HOLOGRAPHIC CUBE DISPLAY (VIDEO / IMAGE / TEXT / TELEMETRY)
#    Hidden by default (`display_mode = "none"`) until commanded via JSON!
# ============================================================================


class OnDemandHoloDisplay:
    """
    Materializes 1 to 12 joined realistic brushed-titanium & smoked-glass cubes
    ONLY when you request a video, image, text readout, or telemetry feed via JSON.
    """

    def __init__(self) -> None:
        self.mode: str = "none"  # "none" | "video" | "image" | "text" | "telemetry"
        self.cube_count: int = 1  # 1, 2, 4, 6, 8, 9, or 12 joined cubes
        self.media_path: str = ""
        self.display_title: str = "STARK DATA ARCHIVE"
        self.display_text: str = ""
        self.loop: bool = True
        self.paused: bool = False
        self.scale: float = 1.0
        self.pos: Tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.theme: str = "stark_blue"

        self._materialize: float = 0.0  # smooth 0 -> 1 materialize transition
        self._tex_id: Optional[int] = None
        self._tex_w: int = 512
        self._tex_h: int = 320
        self._cap: Any = None
        self._static_frame: Optional[np.ndarray] = None
        self._dirty_static: bool = False
        self._last_frame_ts: float = 0.0
        self._frame_interval: float = 1.0 / 24.0
        self._buf = np.zeros((320, 512, 3), dtype=np.uint8)
        self._yy, self._xx = np.mgrid[0:320, 0:512].astype(np.float32)

    def release(self) -> None:
        self._close_video()
        if self._tex_id is not None:
            try:
                glDeleteTextures([self._tex_id])
            except Exception:
                pass
            self._tex_id = None

    def _close_video(self) -> None:
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None

    def set_cube_count(self, n: int) -> None:
        ni = int(clamp(n, 1, 12))
        self.cube_count = min(DISPLAY_CUBE_GRIDS.keys(), key=lambda k: abs(k - ni))

    def clear(self) -> None:
        self.mode = "none"
        self.media_path = ""
        self._close_video()
        self._static_frame = None

    def show_video(self, path: str, cubes: Optional[int] = None) -> None:
        p = path.strip()
        self.mode = "video"
        self.set_cube_count(cubes if cubes is not None else max(4, self.cube_count))
        if p == self.media_path and self._cap is not None:
            return
        self.media_path = p
        self._static_frame = None
        self._close_video()
        if p and os.path.exists(p):
            try:
                import cv2  # type: ignore

                cap = cv2.VideoCapture(p)
                if cap is not None and cap.isOpened():
                    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
                    self._frame_interval = 1.0 / clamp(fps, 10.0, 60.0)
                    self._cap = cap
            except Exception:
                self._cap = None

    def show_image(self, path: str, cubes: Optional[int] = None) -> None:
        p = path.strip()
        self.mode = "image"
        if cubes is not None:
            self.set_cube_count(cubes)
        self._close_video()
        self.media_path = p
        self._static_frame = None
        if p and os.path.exists(p):
            try:
                surf = pygame.image.load(p)
                surf = pygame.transform.smoothscale(surf, (self._tex_w, self._tex_h))
                raw = pygame.image.tostring(surf, "RGB", True)
                self._static_frame = np.frombuffer(raw, dtype=np.uint8).reshape((self._tex_h, self._tex_w, 3)).copy()
                self._dirty_static = True
                return
            except Exception:
                pass
        # Clean placeholder graphic if image path is missing
        self._static_frame = self._render_text_surface("IMAGE NOT FOUND", p or "Specify a valid image_path in JSON")
        self._dirty_static = True

    def show_text(self, text: str, title: Optional[str] = None, cubes: Optional[int] = None) -> None:
        self.mode = "text"
        if cubes is not None:
            self.set_cube_count(cubes)
        if title is not None:
            self.display_title = title
        self.display_text = text
        self._close_video()
        self._static_frame = self._render_text_surface(self.display_title, self.display_text)
        self._dirty_static = True

    def show_telemetry(self, cubes: Optional[int] = None) -> None:
        self.mode = "telemetry"
        if cubes is not None:
            self.set_cube_count(cubes)
        self._close_video()
        self._static_frame = None

    def _render_text_surface(self, title: str, body: str) -> np.ndarray:
        """Renders razor-sharp cinema Stark holographic typography onto a smoked-glass surface."""
        w, h = self._tex_w, self._tex_h
        _, edge_rgb, hot_rgb, _, _ = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
        ec = (int(edge_rgb[0] * 255), int(edge_rgb[1] * 255), int(edge_rgb[2] * 255))
        hc = (int(hot_rgb[0] * 255), int(hot_rgb[1] * 255), int(hot_rgb[2] * 255))

        try:
            if not pygame.font.get_init():
                pygame.font.init()
            surf = pygame.Surface((w, h))
            surf.fill((8, 18, 28))
            # Subtle horizontal scanlines + Stark border brackets
            for y in range(0, h, 4):
                pygame.draw.line(surf, (12, 26, 40), (0, y), (w, y), 1)
            pygame.draw.rect(surf, ec, (10, 10, w - 20, h - 20), 2)
            pygame.draw.line(surf, ec, (22, 54), (w - 22, 54), 2)

            f_title = pygame.font.SysFont("consolas,dejavusansmono,monospace", 24, bold=True)
            f_body = pygame.font.SysFont("consolas,dejavusansmono,monospace", 20)
            surf.blit(f_title.render(str(title)[:34].upper(), True, hc), (24, 20))

            # Word-wrap body cleanly across lines
            words = str(body).replace("\r", "").split(" ")
            lines: List[str] = []
            cur = ""
            for wd in words:
                for sub_i, part in enumerate(wd.split("\n")):
                    if sub_i > 0:
                        lines.append(cur)
                        cur = part
                    else:
                        cand = f"{cur} {part}".strip()
                        if len(cand) > 36 and cur:
                            lines.append(cur)
                            cur = part
                        else:
                            cur = cand
            if cur:
                lines.append(cur)

            y_pos = 72
            for ln in lines[:9]:
                surf.blit(f_body.render(ln, True, hc), (24, y_pos))
                y_pos += 26

            raw = pygame.image.tostring(surf, "RGB", True)
            return np.frombuffer(raw, dtype=np.uint8).reshape((h, w, 3)).copy()
        except Exception:
            # Headless fallback when pygame.font is mocked
            return self._render_live_stark_feed(0.0, 25.0)

    def _ensure_texture(self) -> bool:
        if self._tex_id is not None:
            return True
        try:
            self._tex_id = int(glGenTextures(1))
            glBindTexture(GL_TEXTURE_2D, self._tex_id)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, self._tex_w, self._tex_h, 0, GL_RGB, GL_UNSIGNED_BYTE, self._buf)
            glBindTexture(GL_TEXTURE_2D, 0)
            return True
        except Exception:
            self._tex_id = None
            return False

    def _render_live_stark_feed(self, t: float, cpu_load: float) -> np.ndarray:
        h, w = self._tex_h, self._tex_w
        xx, yy = self._xx, self._yy
        nx = (xx - w * 0.5) / (w * 0.5)
        ny = (yy - h * 0.5) / (h * 0.5)
        rr = np.sqrt(nx * nx + ny * ny)
        ang = np.arctan2(ny, nx)

        scan = 0.84 + 0.16 * np.sin(yy * 1.4 + t * 5.0)
        rings = np.exp(-np.abs(np.sin(rr * 12.0 - t * 2.0)) * 11.0) * 0.62
        sweep = np.exp(-np.abs(((ang - t * 1.35 + math.pi) % (2.0 * math.pi)) - math.pi) * 6.5) * 0.55
        amp = 0.24 + 0.22 * clamp(cpu_load / 100.0, 0.0, 1.0)
        wave1 = np.exp(-np.abs(ny - amp * np.sin(nx * 7.2 + t * 4.0) * np.cos(nx * 2.3 - t * 1.3)) * 22.0) * 0.95
        grid = ((np.sin(xx * 0.24) > 0.965) | (np.sin(yy * 0.24) > 0.965)).astype(np.float32) * 0.20

        lum = np.clip((0.12 + rings + sweep + wave1 + grid) * scan, 0.0, 1.0)
        _, edge_rgb, hot_rgb, _, _ = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])

        buf = self._buf
        buf[:, :, 0] = np.clip((edge_rgb[0] * lum + hot_rgb[0] * wave1 * 0.65) * 255.0, 0, 255).astype(np.uint8)
        buf[:, :, 1] = np.clip((edge_rgb[1] * lum + hot_rgb[1] * wave1 * 0.65) * 255.0, 0, 255).astype(np.uint8)
        buf[:, :, 2] = np.clip((edge_rgb[2] * lum + hot_rgb[2] * wave1 * 0.65) * 255.0, 0, 255).astype(np.uint8)
        return buf

    def _update_texture(self, t: float, cpu_load: float) -> None:
        if not self._ensure_texture() or self._tex_id is None:
            return
        if self.mode in ("image", "text"):
            if self._dirty_static and self._static_frame is not None:
                glBindTexture(GL_TEXTURE_2D, self._tex_id)
                glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, self._tex_w, self._tex_h, GL_RGB, GL_UNSIGNED_BYTE, self._static_frame)
                glBindTexture(GL_TEXTURE_2D, 0)
                self._dirty_static = False
            return

        if self.paused and self._last_frame_ts > 0.0:
            return
        now = time.monotonic()
        if (now - self._last_frame_ts) < self._frame_interval:
            return
        self._last_frame_ts = now

        frame: Optional[np.ndarray] = None
        if self.mode == "video" and self._cap is not None:
            try:
                import cv2  # type: ignore

                ok, bgr = self._cap.read()
                if not ok and self.loop:
                    self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, bgr = self._cap.read()
                if ok and bgr is not None:
                    resized = cv2.resize(bgr, (self._tex_w, self._tex_h), interpolation=cv2.INTER_LINEAR)
                    frame = np.ascontiguousarray(resized[::-1, :, ::-1], dtype=np.uint8)
            except Exception:
                frame = None

        if frame is None:
            frame = self._render_live_stark_feed(t, cpu_load)

        glBindTexture(GL_TEXTURE_2D, self._tex_id)
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, self._tex_w, self._tex_h, GL_RGB, GL_UNSIGNED_BYTE, frame)
        glBindTexture(GL_TEXTURE_2D, 0)

    def draw(self, t: float, dt: float, cpu_load: float, internal_glow: float = 1.45) -> None:
        target_m = 1.0 if self.mode != "none" else 0.0
        self._materialize = lerp(self._materialize, target_m, 1.0 - math.exp(-7.5 * max(0.001, dt)))
        if self._materialize <= 0.015:
            return

        self._update_texture(t, cpu_load)
        if self._tex_id is None:
            return

        cols, rows = DISPLAY_CUBE_GRIDS.get(self.cube_count, (1, 1))
        # Single cube is larger & hero-proportioned; multi-cube screens join cleanly
        base_tile = 1.25 if self.cube_count == 1 else (0.95 if self.cube_count <= 4 else 0.74)
        tile = base_tile * clamp(self.scale, 0.35, 3.0) * (0.65 + 0.35 * self._materialize)
        depth = tile * (0.85 if self.cube_count == 1 else 0.38)
        gap = tile * 0.026
        total_w = cols * tile + (cols - 1) * gap
        total_h = rows * tile + (rows - 1) * gap
        x_start = self.pos[0] - total_w * 0.5
        y_start = self.pos[1] - total_h * 0.5
        z_front = self.pos[2] + depth * 0.5
        z_back = self.pos[2] - depth * 0.5

        body_rgb, _, hot_rgb, _, _ = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
        g = clamp(internal_glow, 0.2, 2.5)
        alpha = self._materialize

        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_COLOR_ARRAY)
        glEnable(GL_DEPTH_TEST)
        glDepthMask(True)

        # 1. Brushed dark-titanium 3D metallic cube housings
        glDisable(GL_TEXTURE_2D)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBegin(GL_QUADS)
        for r in range(rows):
            for c in range(cols):
                x0 = x_start + c * (tile + gap)
                x1 = x0 + tile
                y0 = y_start + r * (tile + gap)
                y1 = y0 + tile
                glColor4f(min(1.0, body_rgb[0] * 1.5), min(1.0, body_rgb[1] * 1.5), min(1.0, body_rgb[2] * 1.5), 0.92 * alpha)
                glVertex3f(x0, y1, z_front); glVertex3f(x1, y1, z_front); glVertex3f(x1, y1, z_back); glVertex3f(x0, y1, z_back)
                glColor4f(body_rgb[0] * 0.40, body_rgb[1] * 0.40, body_rgb[2] * 0.40, 0.92 * alpha)
                glVertex3f(x0, y0, z_back); glVertex3f(x1, y0, z_back); glVertex3f(x1, y0, z_front); glVertex3f(x0, y0, z_front)
                glColor4f(body_rgb[0] * 0.85, body_rgb[1] * 0.85, body_rgb[2] * 0.85, 0.90 * alpha)
                glVertex3f(x0, y0, z_back); glVertex3f(x0, y0, z_front); glVertex3f(x0, y1, z_front); glVertex3f(x0, y1, z_back)
                glVertex3f(x1, y0, z_front); glVertex3f(x1, y0, z_back); glVertex3f(x1, y1, z_back); glVertex3f(x1, y1, z_front)
                glColor4f(body_rgb[0] * 0.55, body_rgb[1] * 0.55, body_rgb[2] * 0.55, 0.88 * alpha)
                glVertex3f(x1, y0, z_back); glVertex3f(x0, y0, z_back); glVertex3f(x0, y1, z_back); glVertex3f(x1, y1, z_back)
        glEnd()

        # 2. Seamless high-res display surface across the 1-to-12 joined front cube faces
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self._tex_id)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(1.0, 1.0, 1.0, 0.98 * alpha)
        glBegin(GL_QUADS)
        for r in range(rows):
            for c in range(cols):
                x0 = x_start + c * (tile + gap)
                x1 = x0 + tile
                y0 = y_start + r * (tile + gap)
                y1 = y0 + tile
                u0, u1 = c / float(cols), (c + 1) / float(cols)
                v0, v1 = r / float(rows), (r + 1) / float(rows)
                glTexCoord2f(u0, v0); glVertex3f(x0, y0, z_front + 0.002)
                glTexCoord2f(u1, v0); glVertex3f(x1, y0, z_front + 0.002)
                glTexCoord2f(u1, v1); glVertex3f(x1, y1, z_front + 0.002)
                glTexCoord2f(u0, v1); glVertex3f(x0, y1, z_front + 0.002)
        glEnd()
        glBindTexture(GL_TEXTURE_2D, 0)
        glDisable(GL_TEXTURE_2D)

        # 3. Glowing silver-cyan metallic bevel seams
        glDepthMask(False)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glLineWidth(clamp(1.6 * (0.7 + 0.3 * g), 1.2, 3.0))
        glColor4f(hot_rgb[0], hot_rgb[1], hot_rgb[2], clamp(0.84 * alpha * (0.7 + 0.3 * g), 0.0, 1.0))
        glBegin(GL_LINES)
        for r in range(rows):
            for c in range(cols):
                x0 = x_start + c * (tile + gap)
                x1 = x0 + tile
                y0 = y_start + r * (tile + gap)
                y1 = y0 + tile
                pts = [
                    (x0, y0, z_front + 0.003), (x1, y0, z_front + 0.003), (x1, y1, z_front + 0.003), (x0, y1, z_front + 0.003),
                    (x0, y0, z_back),          (x1, y0, z_back),          (x1, y1, z_back),          (x0, y1, z_back),
                ]
                for a_i, b_i in ((0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)):
                    glVertex3f(*pts[a_i])
                    glVertex3f(*pts[b_i])
        glEnd()
        glDepthMask(True)

        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)


# ============================================================================
# 4. CINEMA ANAMORPHIC OPTICAL BLOOM & GLARE PASS
# ============================================================================


class CinemaAnamorphicBloomPass:
    """Combines crisp specular bloom with subtle cinema horizontal anamorphic lens glare."""

    def __init__(self) -> None:
        self.tex_id: Optional[int] = None
        self.tex_w: int = 0
        self.tex_h: int = 0
        self.failed: bool = False

    def release(self) -> None:
        if self.tex_id is not None:
            try:
                glDeleteTextures([self.tex_id])
            except Exception:
                pass
            self.tex_id = None
        self.tex_w = self.tex_h = 0

    def _ensure_texture(self, win_w: int, win_h: int) -> bool:
        tw, th = next_pow2(max(64, win_w)), next_pow2(max(64, win_h))
        if self.tex_id is not None and self.tex_w == tw and self.tex_h == th:
            return True
        self.release()
        try:
            self.tex_id = int(glGenTextures(1))
            glBindTexture(GL_TEXTURE_2D, self.tex_id)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, tw, th, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
            glBindTexture(GL_TEXTURE_2D, 0)
            self.tex_w, self.tex_h = tw, th
            return True
        except Exception:
            self.failed = True
            self.release()
            return False

    def apply(self, win_w: int, win_h: int, strength: float, thickness: float, theme: str) -> None:
        if self.failed or strength <= 0.01:
            return
        if not self._ensure_texture(win_w, win_h) or self.tex_id is None:
            return
        try:
            _, edge_rgb, _, _, _ = COLOR_THEMES.get(theme, COLOR_THEMES["stark_blue"])
            glDisable(GL_DEPTH_TEST)
            glDisable(GL_FOG)
            glDisableClientState(GL_VERTEX_ARRAY)
            glDisableClientState(GL_COLOR_ARRAY)
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, self.tex_id)
            glCopyTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 0, 0, win_w, win_h)

            glMatrixMode(GL_PROJECTION)
            glPushMatrix()
            glLoadIdentity()
            glOrtho(0, win_w, 0, win_h, -1, 1)
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glLoadIdentity()

            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            u_max = win_w / float(self.tex_w)
            v_max = win_h / float(self.tex_h)
            th = clamp(float(thickness), 0.20, 2.50)

            # Tight radial specular bloom + subtle horizontal cinema anamorphic streak taps
            taps = (
                (1.5 * th, 0.0, 0.056),
                (-1.5 * th, 0.0, 0.056),
                (0.0, 1.5 * th, 0.050),
                (0.0, -1.5 * th, 0.050),
                (4.2 * th, 0.0, 0.034),
                (-4.2 * th, 0.0, 0.034),
                (9.5 * th, 0.0, 0.020),   # cinema horizontal anamorphic streak
                (-9.5 * th, 0.0, 0.020),  # cinema horizontal anamorphic streak
                (2.2 * th, 3.4 * th, 0.022),
                (-2.2 * th, -3.4 * th, 0.022),
            )
            glBegin(GL_QUADS)
            for ox, oy, a_base in taps:
                a = clamp(a_base * strength, 0.0, 0.12)
                glColor4f(0.48 + 0.52 * edge_rgb[0], 0.48 + 0.52 * edge_rgb[1], 0.48 + 0.52 * edge_rgb[2], a)
                glTexCoord2f(0.0, 0.0); glVertex2f(ox, oy)
                glTexCoord2f(u_max, 0.0); glVertex2f(win_w + ox, oy)
                glTexCoord2f(u_max, v_max); glVertex2f(win_w + ox, win_h + oy)
                glTexCoord2f(0.0, v_max); glVertex2f(ox, win_h + oy)
            glEnd()

            glPopMatrix()
            glMatrixMode(GL_PROJECTION)
            glPopMatrix()
            glMatrixMode(GL_MODELVIEW)

            glBindTexture(GL_TEXTURE_2D, 0)
            glDisable(GL_TEXTURE_2D)
            glEnableClientState(GL_VERTEX_ARRAY)
            glEnableClientState(GL_COLOR_ARRAY)
            glEnable(GL_FOG)
            glEnable(GL_DEPTH_TEST)
        except Exception:
            self.failed = True


# ============================================================================
# 5. LIVE JSON + UDP CONTROL HUB
# ============================================================================


@dataclass
class InternalJsonControls:
    internal_color: Optional[str] = None
    glow_level: Optional[str] = None
    glow_thickness: Optional[float] = None
    internal_glow: Optional[float] = None
    bloom: Optional[bool] = None
    display_mode: Optional[str] = None  # "none" | "video" | "image" | "text" | "telemetry"
    display_cubes: Optional[int] = None  # 1, 2, 4, 6, 8, 9, 12
    video_path: Optional[str] = None
    image_path: Optional[str] = None
    display_title: Optional[str] = None
    display_text: Optional[str] = None
    video_paused: Optional[bool] = None
    video_loop: Optional[bool] = None
    display_scale: Optional[float] = None
    clear_display: bool = False
    zoom: Optional[float] = None
    rot_x: Optional[float] = None
    rot_y: Optional[float] = None
    pan_x: Optional[float] = None
    pan_y: Optional[float] = None
    auto_orbit: Optional[bool] = None
    fullscreen: Optional[bool] = None
    window_width: Optional[Any] = None
    window_height: Optional[Any] = None
    window_scale: Optional[float] = None
    reset_camera: bool = False
    exit_requested: bool = False
    revision: int = 0


class InternalStateHub:
    def __init__(self, state_path: str = STATE_FILE, udp_port: int = UDP_PORT) -> None:
        self.state_path = state_path
        self.udp_port = udp_port
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._last_json: Dict[str, Any] = {}
        self.controls = InternalJsonControls()
        self.cpu_pct: float = 0.0

    def apply_payload(self, payload: Dict[str, Any], changed_keys: Optional[List[str]] = None) -> None:
        keys = set(changed_keys) if changed_keys is not None else set(payload.keys())
        with self._lock:
            c = self.controls
            changed = False

            if "internal_color" in keys and isinstance(payload.get("internal_color"), str):
                ic = payload["internal_color"].strip().lower()
                if ic in COLOR_THEMES:
                    c.internal_color = ic
                    changed = True

            if "glow_level" in keys or "glow" in keys:
                gl_raw = payload.get("glow_level", payload.get("glow"))
                if isinstance(gl_raw, str) and gl_raw.strip().upper() in GLOW_LEVEL_PRESETS:
                    c.glow_level = gl_raw.strip().upper()
                    c.bloom = (c.glow_level != "OFF")
                    changed = True

            if "bloom" in keys:
                b = _parse_bool(payload.get("bloom"))
                if b is not None:
                    c.bloom = b
                    changed = True

            if "glow_thickness" in keys:
                gt = payload.get("glow_thickness")
                if isinstance(gt, str) and gt.strip().upper() in GLOW_THICKNESS_PRESETS:
                    c.glow_thickness = GLOW_THICKNESS_PRESETS[gt.strip().upper()]
                    changed = True
                elif isinstance(gt, (int, float)):
                    c.glow_thickness = clamp(float(gt), 0.20, 2.50)
                    changed = True

            if "internal_glow" in keys and isinstance(payload.get("internal_glow"), (int, float)):
                c.internal_glow = clamp(float(payload["internal_glow"]), 0.20, 2.50)
                changed = True

            if "clear_display" in keys and _parse_bool(payload.get("clear_display")) is True:
                c.clear_display = True
                c.display_mode = "none"
                changed = True

            if "display_mode" in keys and isinstance(payload.get("display_mode"), str):
                dm = payload["display_mode"].strip().lower()
                if dm in ("none", "off", "video", "image", "text", "telemetry"):
                    c.display_mode = "none" if dm == "off" else dm
                    changed = True

            if "display_cubes" in keys or "video_cubes" in keys:
                dc = payload.get("display_cubes", payload.get("video_cubes"))
                if isinstance(dc, (int, float)):
                    c.display_cubes = int(clamp(float(dc), 1, 12))
                    changed = True

            if "video_path" in keys and isinstance(payload.get("video_path"), str):
                vp = payload["video_path"].strip()
                c.video_path = vp
                if vp and "display_mode" not in keys:
                    c.display_mode = "video"
                changed = True

            if "image_path" in keys and isinstance(payload.get("image_path"), str):
                ip = payload["image_path"].strip()
                c.image_path = ip
                if ip and "display_mode" not in keys:
                    c.display_mode = "image"
                changed = True

            if "display_title" in keys and isinstance(payload.get("display_title"), str):
                c.display_title = payload["display_title"]
                changed = True

            if "display_text" in keys and isinstance(payload.get("display_text"), str):
                dt_txt = payload["display_text"]
                c.display_text = dt_txt
                if dt_txt.strip() and "display_mode" not in keys:
                    c.display_mode = "text"
                changed = True

            if "video_paused" in keys:
                b = _parse_bool(payload.get("video_paused"))
                if b is not None:
                    c.video_paused = b
                    changed = True

            if "video_loop" in keys:
                b = _parse_bool(payload.get("video_loop"))
                if b is not None:
                    c.video_loop = b
                    changed = True

            if "display_scale" in keys or "video_scale" in keys:
                ds = payload.get("display_scale", payload.get("video_scale"))
                if isinstance(ds, (int, float)):
                    c.display_scale = clamp(float(ds), 0.35, 3.0)
                    changed = True

            if "zoom" in keys and isinstance(payload.get("zoom"), (int, float)):
                c.zoom = clamp(float(payload["zoom"]), -400.0, 400.0)
                changed = True
            if "rot_x" in keys and isinstance(payload.get("rot_x"), (int, float)):
                c.rot_x = clamp(float(payload["rot_x"]), -85.0, 85.0)
                changed = True
            if "rot_y" in keys and isinstance(payload.get("rot_y"), (int, float)):
                c.rot_y = float(payload["rot_y"])
                changed = True
            if "pan_x" in keys and isinstance(payload.get("pan_x"), (int, float)):
                c.pan_x = float(payload["pan_x"])
                changed = True
            if "pan_y" in keys and isinstance(payload.get("pan_y"), (int, float)):
                c.pan_y = float(payload["pan_y"])
                changed = True

            if "auto_orbit" in keys:
                b = _parse_bool(payload.get("auto_orbit"))
                if b is not None:
                    c.auto_orbit = b
                    changed = True

            if "fullscreen" in keys:
                b = _parse_bool(payload.get("fullscreen"))
                if b is not None:
                    c.fullscreen = b
                    changed = True

            if "window_width" in keys:
                ww = payload.get("window_width")
                if isinstance(ww, str) and ww.strip().lower() == "auto":
                    c.window_width = "auto"
                    changed = True
                elif isinstance(ww, (int, float)) and int(ww) >= MIN_WINDOW_WIDTH:
                    c.window_width = int(ww)
                    changed = True

            if "window_height" in keys:
                wh = payload.get("window_height")
                if isinstance(wh, str) and wh.strip().lower() == "auto":
                    c.window_height = "auto"
                    changed = True
                elif isinstance(wh, (int, float)) and int(wh) >= MIN_WINDOW_HEIGHT:
                    c.window_height = int(wh)
                    changed = True

            if "window_scale" in keys and isinstance(payload.get("window_scale"), (int, float)):
                c.window_scale = clamp(float(payload["window_scale"]), 0.30, 1.0)
                changed = True

            if "reset_camera" in keys and _parse_bool(payload.get("reset_camera")) is True:
                c.reset_camera = True
                changed = True

            if "exit" in keys and _parse_bool(payload.get("exit")) is True:
                c.exit_requested = True
                changed = True

            if changed:
                c.revision += 1

    def snapshot(self) -> Tuple[InternalJsonControls, float]:
        with self._lock:
            cp = InternalJsonControls(**self.controls.__dict__)
            self.controls.zoom = None
            self.controls.rot_x = None
            self.controls.rot_y = None
            self.controls.pan_x = None
            self.controls.pan_y = None
            self.controls.reset_camera = False
            self.controls.clear_display = False
            return cp, self.cpu_pct

    def start(self) -> None:
        if not os.path.exists(self.state_path):
            try:
                with open(self.state_path, "w", encoding="utf-8") as f:
                    json.dump(
                        {
                            "internal_color": "stark_blue",
                            "glow_level": "HIGH",
                            "glow_thickness": 0.75,
                            "internal_glow": 1.45,
                            "bloom": True,
                            "display_mode": "none",
                            "display_cubes": 1,
                            "video_path": "",
                            "image_path": "",
                            "display_title": "STARK DATA ARCHIVE",
                            "display_text": "",
                            "display_scale": 1.0,
                            "auto_orbit": False,
                            "fullscreen": False,
                            "window_width": "auto",
                            "window_height": "auto",
                            "exit": False,
                        },
                        f,
                        indent=2,
                    )
            except OSError:
                pass
        threading.Thread(target=self._watch_file, daemon=True).start()
        threading.Thread(target=self._listen_udp, daemon=True).start()

    def stop(self) -> None:
        self._stop.set()

    def _watch_file(self) -> None:
        last_mod = 0.0
        last_cpu = 0.0
        while not self._stop.is_set():
            now = time.monotonic()
            if now - last_cpu >= 0.5:
                last_cpu = now
                try:
                    c = float(psutil.cpu_percent(interval=None))
                    with self._lock:
                        self.cpu_pct = c
                except Exception:
                    pass
            try:
                if os.path.exists(self.state_path):
                    mod = os.path.getmtime(self.state_path)
                    if mod != last_mod:
                        last_mod = mod
                        with open(self.state_path, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        if isinstance(data, dict):
                            changed = [k for k, v in data.items() if self._last_json.get(k) != v]
                            self._last_json = dict(data)
                            self.apply_payload(data, changed_keys=changed)
            except Exception:
                pass
            time.sleep(0.06)

    def _listen_udp(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((UDP_HOST, self.udp_port))
            sock.settimeout(0.25)
            while not self._stop.is_set():
                try:
                    raw, _ = sock.recvfrom(8192)
                except socket.timeout:
                    continue
                except OSError:
                    break
                try:
                    data = json.loads(raw.decode("utf-8"))
                    if isinstance(data, dict):
                        changed = [k for k, v in data.items() if self._last_json.get(k) != v]
                        self._last_json.update(data)
                        self.apply_payload(data, changed_keys=changed)
                except Exception:
                    pass
        except OSError:
            pass
        finally:
            try:
                sock.close()
            except OSError:
                pass


# ============================================================================
# 6. MAIN STANDALONE INTERNAL 3D CYBERSPACE ENGINE
# ============================================================================


class JarvisInternalEngine:
    def __init__(self) -> None:
        self.width = 0
        self.height = 0
        self._windowed_size: Tuple[int, int] = (960, 600)
        self._window_scale: float = DEFAULT_WINDOW_SCALE
        self.fullscreen = False

        self.theme = "stark_blue"
        self.glow_level = "HIGH"
        self.glow_thickness = 0.75
        self.internal_glow = 1.45
        self.show_bloom = True
        self.auto_orbit = False  # Strictly stationary unless explicitly enabled in JSON

        self.cam_z = 4.2
        self.cam_z_target = 4.2
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.pan_x_target = 0.0
        self.pan_y_target = 0.0
        self.rot_x = 6.0
        self.rot_y = 0.0
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.left_down = False
        self.right_down = False

        self.hub = InternalStateHub(STATE_FILE, UDP_PORT)
        self.world = UnlimitedCyberspaceWorld(chunk_size=5.8, radius_chunks=2, theme=self.theme)
        self.display = OnDemandHoloDisplay()
        self.bloom = CinemaAnamorphicBloomPass()
        self._last_rev = -1

    def _setup_gl(self) -> None:
        glViewport(0, 0, max(1, self.width), max(1, self.height))
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LESS)
        glEnable(GL_LINE_SMOOTH)
        glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        self._apply_fog()

    def _apply_fog(self) -> None:
        _, _, _, _, bg = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_EXP2)
        glFogfv(GL_FOG_COLOR, (ctypes.c_float * 4)(bg[0], bg[1], bg[2], 1.0))
        glFogf(GL_FOG_DENSITY, 0.072)
        glHint(GL_FOG_HINT, GL_NICEST)

    def _apply_display_mode(self, width: int, height: int, fullscreen: bool) -> None:
        self.fullscreen = fullscreen
        flags = DOUBLEBUF | OPENGL | (FULLSCREEN if fullscreen else RESIZABLE)
        if fullscreen:
            try:
                info = pygame.display.Info()
                fw, fh = int(getattr(info, "current_w", 0) or 0), int(getattr(info, "current_h", 0) or 0)
                self.width = fw if fw >= MIN_WINDOW_WIDTH else max(MIN_WINDOW_WIDTH, width)
                self.height = fh if fh >= MIN_WINDOW_HEIGHT else max(MIN_WINDOW_HEIGHT, height)
            except Exception:
                self.width, self.height = max(MIN_WINDOW_WIDTH, width), max(MIN_WINDOW_HEIGHT, height)
        else:
            self.width = max(MIN_WINDOW_WIDTH, int(width))
            self.height = max(MIN_WINDOW_HEIGHT, int(height))
            self._windowed_size = (self.width, self.height)

        pygame.display.set_mode((self.width, self.height), flags)
        self._setup_gl()
        self.bloom.tex_id = None
        self.bloom.failed = False
        self.display._tex_id = None
        self.display._dirty_static = True
        self.world.reupload_all()

    def _apply_controls(self, ctrl: InternalJsonControls) -> bool:
        if ctrl.exit_requested:
            return False
        if ctrl.revision == self._last_rev:
            return True
        self._last_rev = ctrl.revision

        if ctrl.internal_color is not None and ctrl.internal_color in COLOR_THEMES:
            self.theme = ctrl.internal_color
            self.world.set_theme(self.theme)
            self.display.theme = self.theme
            self._apply_fog()

        if ctrl.glow_level is not None and ctrl.glow_level in GLOW_LEVEL_PRESETS:
            self.glow_level = ctrl.glow_level
            self.show_bloom = (ctrl.glow_level != "OFF")

        if ctrl.bloom is not None:
            self.show_bloom = ctrl.bloom
        if ctrl.glow_thickness is not None:
            self.glow_thickness = ctrl.glow_thickness
        if ctrl.internal_glow is not None:
            self.internal_glow = ctrl.internal_glow

        if ctrl.video_paused is not None:
            self.display.paused = ctrl.video_paused
        if ctrl.video_loop is not None:
            self.display.loop = ctrl.video_loop
        if ctrl.display_scale is not None:
            self.display.scale = ctrl.display_scale
        if ctrl.display_cubes is not None:
            self.display.set_cube_count(ctrl.display_cubes)

        # On-demand display switching (video / image / text / telemetry / none)
        if ctrl.clear_display or ctrl.display_mode == "none":
            self.display.clear()
        elif ctrl.display_mode == "video":
            self.display.show_video(ctrl.video_path or "", cubes=ctrl.display_cubes)
        elif ctrl.display_mode == "image":
            self.display.show_image(ctrl.image_path or "", cubes=ctrl.display_cubes)
        elif ctrl.display_mode == "text":
            self.display.show_text(ctrl.display_text or "", title=ctrl.display_title, cubes=ctrl.display_cubes)
        elif ctrl.display_mode == "telemetry":
            self.display.show_telemetry(cubes=ctrl.display_cubes)

        if ctrl.auto_orbit is not None:
            self.auto_orbit = ctrl.auto_orbit

        if ctrl.reset_camera:
            self.cam_z_target = 4.2
            self.pan_x_target = 0.0
            self.pan_y_target = 0.0
            self.rot_x = 6.0
            self.rot_y = 0.0
            self.vel_x = self.vel_y = 0.0

        if ctrl.zoom is not None:
            self.cam_z_target = ctrl.zoom
        if ctrl.rot_x is not None:
            self.rot_x = ctrl.rot_x
            self.vel_x = 0.0
        if ctrl.rot_y is not None:
            self.rot_y = ctrl.rot_y
            self.vel_y = 0.0
        if ctrl.pan_x is not None:
            self.pan_x_target = ctrl.pan_x
        if ctrl.pan_y is not None:
            self.pan_y_target = ctrl.pan_y

        if ctrl.window_scale is not None:
            self._window_scale = ctrl.window_scale

        want_fs = self.fullscreen if ctrl.fullscreen is None else ctrl.fullscreen
        auto_w, auto_h = detect_screen_window_size(self._window_scale)
        tw, th = self._windowed_size
        if ctrl.window_width == "auto":
            tw = auto_w
        elif isinstance(ctrl.window_width, int):
            tw = max(MIN_WINDOW_WIDTH, ctrl.window_width)
        if ctrl.window_height == "auto":
            th = auto_h
        elif isinstance(ctrl.window_height, int):
            th = max(MIN_WINDOW_HEIGHT, ctrl.window_height)
        if want_fs != self.fullscreen or ((not want_fs) and (tw != self.width or th != self.height)):
            self._apply_display_mode(tw, th, want_fs)

        return True

    def _handle_events(self) -> bool:
        for ev in pygame.event.get():
            if ev.type == QUIT:
                return False
            elif ev.type == VIDEORESIZE and not self.fullscreen:
                self.width = max(MIN_WINDOW_WIDTH, int(ev.w))
                self.height = max(MIN_WINDOW_HEIGHT, int(ev.h))
                self._windowed_size = (self.width, self.height)
                glViewport(0, 0, self.width, self.height)
                self.bloom.tex_id = None
            elif MOUSEWHEEL_EVENT is not None and ev.type == MOUSEWHEEL_EVENT:
                step = max(0.35, abs(self.cam_z_target) * 0.14)
                self.cam_z_target -= float(ev.y) * step
            elif ev.type == MOUSEBUTTONDOWN:
                if ev.button == 1:
                    self.left_down = True
                elif ev.button in (2, 3):
                    self.right_down = True
                elif MOUSEWHEEL_EVENT is None and ev.button == 4:
                    self.cam_z_target -= max(0.35, abs(self.cam_z_target) * 0.14)
                elif MOUSEWHEEL_EVENT is None and ev.button == 5:
                    self.cam_z_target += max(0.35, abs(self.cam_z_target) * 0.14)
            elif ev.type == MOUSEBUTTONUP:
                if ev.button == 1:
                    self.left_down = False
                elif ev.button in (2, 3):
                    self.right_down = False
            elif ev.type == MOUSEMOTION:
                if self.left_down:
                    self.vel_x = ev.rel[1] * 0.32
                    self.vel_y = ev.rel[0] * 0.32
                    self.rot_x = clamp(self.rot_x + self.vel_x, -85.0, 85.0)
                    self.rot_y += self.vel_y
                elif self.right_down:
                    p_sc = max(0.005, abs(self.cam_z) * 0.0022)
                    self.pan_x_target += ev.rel[0] * p_sc
                    self.pan_y_target -= ev.rel[1] * p_sc
        return True

    def run(self) -> None:
        pygame.init()
        pygame.font.init()
        init_w, init_h = detect_screen_window_size(self._window_scale)
        self.width, self.height = init_w, init_h
        self._windowed_size = (init_w, init_h)
        pygame.display.set_mode((self.width, self.height), DOUBLEBUF | OPENGL | RESIZABLE)
        pygame.display.set_caption("J.A.R.V.I.S. Internal 3D Cyberspace v1.1")

        self._setup_gl()
        self.world.ensure_atlas()
        self.hub.start()
        clock = pygame.time.Clock()
        sim_time = 0.0
        print(f"[J.A.R.V.I.S. Internal v1.1] Window {self.width}x{self.height} | Watching {STATE_FILE} & UDP :{UDP_PORT}")

        try:
            while True:
                dt = min(clock.tick(TARGET_FPS) / 1000.0, 0.05)
                sim_time += dt

                if not self._handle_events():
                    break

                ctrl, cpu_pct = self.hub.snapshot()
                if not self._apply_controls(ctrl):
                    break

                k = 1.0 - math.exp(-9.0 * dt)
                self.cam_z = lerp(self.cam_z, self.cam_z_target, k)
                self.pan_x = lerp(self.pan_x, self.pan_x_target, k)
                self.pan_y = lerp(self.pan_y, self.pan_y_target, k)

                if not self.left_down:
                    self.rot_x = clamp(self.rot_x + self.vel_x, -85.0, 85.0)
                    self.rot_y += self.vel_y
                    damp = math.exp(-5.5 * dt)
                    self.vel_x *= damp
                    self.vel_y *= damp
                    if self.auto_orbit:
                        self.rot_y += 5.0 * dt

                self.world.update_around(-self.pan_x, -self.pan_y, self.cam_z)

                _, _, _, _, bg = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
                glClearColor(bg[0], bg[1], bg[2], 1.0)
                glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

                glMatrixMode(GL_PROJECTION)
                glLoadIdentity()
                gluPerspective(52.0, self.width / max(1, self.height), 0.05, 160.0)

                glMatrixMode(GL_MODELVIEW)
                glLoadIdentity()
                glTranslatef(self.pan_x, self.pan_y, -self.cam_z)
                glRotatef(self.rot_x, 1.0, 0.0, 0.0)
                glRotatef(self.rot_y, 0.0, 1.0, 0.0)

                glow_mult, glow_dual = GLOW_LEVEL_PRESETS.get(self.glow_level, (0.88, True))
                self.world.draw(self.glow_thickness, self.show_bloom and glow_dual)
                self.display.draw(sim_time, dt, cpu_pct, internal_glow=self.internal_glow)

                if self.show_bloom and glow_mult > 0.01:
                    self.bloom.apply(
                        self.width,
                        self.height,
                        strength=glow_mult * clamp(self.internal_glow * 0.85, 0.3, 2.2),
                        thickness=self.glow_thickness,
                        theme=self.theme,
                    )

                pygame.display.flip()
        finally:
            self.hub.stop()
            self.bloom.release()
            self.world.release()
            self.display.release()
            pygame.quit()


def main() -> None:
    JarvisInternalEngine().run()


if __name__ == "__main__":
    main()