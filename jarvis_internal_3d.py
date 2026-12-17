#!/usr/bin/env python3
"""
J.A.R.V.I.S. PURE INTERNAL ARCHITECTURE — Structured Menger-Fractal Quantum Vault
=================================================================================
Hyper-structured, cinema-grade inside-J.A.R.V.I.S. architecture modeled directly
on Animal Logic's *Avengers: Age of Ultron* fractal cyberspace megastructure:
  - 100% pure internal architecture ONLY (zero outer shell, zero platters, zero
    tape walls, zero emitter deck, zero random floating clutter)
  - TRUE 3D MENGER-SPONGE FRACTAL ARCHITECTURE (`OCTAVE_RATIO = 3.0`):
      * Every octave occupies the exact 20 architectural bays (8 corner citadels
        + 12 stepped bridge vaults) of a precision 3x3x3 megastructure, leaving
        6 crisp orthogonal perspective corridors (`+-X, +-Y, +-Z`) and an exact
        central atrium where the next inner octave nests with ZERO clipping and
        ZERO gaps!
      * Structurally locked architecture (zero chaotic counter-spinning boxes)
      * Recessed dark obsidian-amber glass cores + precision double-frame cages
        + architectural mullions + neatly tiled microchip-wafer wall panels +
        continuous atrium structural rails with live golden data-packets
  - OLDER LAYERS NEVER HIDE ON ZOOM-OUT:
      * Extended inner retention (`k = -5 .. +2`) with 100% inner visibility —
        older inner vaults nest seamlessly inside the center atrium all the way
        down to sub-pixel size while new monumental outer vaults emerge forever!
  - LIVE MEDIA ON CORRIDOR CUBE WALLS:
      * Project live Text, Telemetry/Code, Holographic Animations, Images
        (`.png/.jpg/.bmp/.webp`), or Video/Slideshows directly onto the
        inward-facing architectural cube screens (`M` cycle, `C` tint, `I` load)
  - All 76,800 compositional states + live `jarvis_state.json` & UDP (`50555`)

Dependencies (exact same stack as base prototype):
    pip install pygame PyOpenGL numpy psutil
    (Optional for .mp4/.avi video on cubes: pip install opencv-python)

Interactive Controls:
    Mouse Wheel or W/S : TRUE INFINITE zoom in / zoom out (older layers stay!)
    Left-Click + Drag  : Smooth 3D orbit inside the architectural vault
    Right-Click + Drag : Smooth lateral fly-pan inside the central atrium
    Arrow Keys         : Smooth lateral fly-pan (Left/Right/Up/Down)
    M                  : Cycle Cube Media (TELEMETRY / TEXT / ANIMATION / IMAGE / VIDEO / OFF)
    C                  : Toggle Cube Media color (AMBER HOLOGRAM vs FULL COLOR)
    I                  : Auto-load first image (.png/.jpg) in current folder onto cubes
    1 - 9, 0           : Instant J.A.R.V.I.S. modes
    N / B / G          : Next / Previous / Random state (0 .. 76,799)
    P                  : Cycle 3D choreography pattern (10 patterns)
    [ / ]              : Decrease / Increase energy intensity (0 .. 7)
    T                  : Cycle pure gold thermal tone (5 tones)
    Q                  : Cycle hardware quality (LOW / MEDIUM / HIGH / ULTRA)
    Space              : Toggle gentle cinematic camera orbit
    H                  : Toggle Stark HUD overlay
    R                  : Reset camera to default architectural atrium view
    F / F11            : Toggle fullscreen
    Esc                : Exit
"""

from __future__ import annotations

import ctypes
import glob
import hashlib
import json
import math
import os
import random
import socket
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import psutil
import pygame
from pygame.locals import (
    DOUBLEBUF,
    FULLSCREEN,
    KEYDOWN,
    K_0,
    K_1,
    K_2,
    K_3,
    K_4,
    K_5,
    K_6,
    K_7,
    K_8,
    K_9,
    K_DOWN,
    K_ESCAPE,
    K_F11,
    K_LEFT,
    K_LEFTBRACKET,
    K_RIGHT,
    K_RIGHTBRACKET,
    K_SPACE,
    K_UP,
    K_b,
    K_c,
    K_f,
    K_g,
    K_h,
    K_i,
    K_m,
    K_n,
    K_p,
    K_q,
    K_r,
    K_s,
    K_t,
    K_w,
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
    GL_FALSE,
    GL_FLOAT,
    GL_FOG,
    GL_FOG_COLOR,
    GL_FOG_DENSITY,
    GL_FOG_HINT,
    GL_FOG_MODE,
    GL_LINE_SMOOTH,
    GL_LINE_SMOOTH_HINT,
    GL_LINES,
    GL_LINEAR,
    GL_MODELVIEW,
    GL_NICEST,
    GL_ONE,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_POINT_SMOOTH,
    GL_POINT_SMOOTH_HINT,
    GL_POINTS,
    GL_PROJECTION,
    GL_QUADS,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_STATIC_DRAW,
    GL_TEXTURE_2D,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_WRAP_S,
    GL_TEXTURE_WRAP_T,
    GL_TRIANGLES,
    GL_TRUE,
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
    glDeleteBuffers,
    glDeleteTextures,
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
    glPointSize,
    glPopMatrix,
    glPushMatrix,
    glRotatef,
    glScalef,
    glTexCoord2f,
    glTexImage2D,
    glTexParameteri,
    glTranslatef,
    glVertex2f,
    glVertex3f,
    glVertexPointer,
    glViewport,
)
from OpenGL.GLU import gluPerspective

try:
    import cv2  # type: ignore
except Exception:
    cv2 = None

MOUSEWHEEL_EVENT = getattr(pygame, "MOUSEWHEEL", None)


# ============================================================================
# 1. CONFIGURATION, REALISTIC ARCHITECTURAL PALETTE & QUALITY PROFILES
# ============================================================================

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 800
TARGET_FPS = 60
STATE_FILE = "jarvis_state.json"
UDP_HOST = "127.0.0.1"
UDP_PORT = 50555

# Cinema-grade high-contrast dark-obsidian glass + luminous golden-amber glow
SOLID_FACE_OPACITY_SCALE = 1.00
EDGE_GLOW_INTENSITY = 0.88

# Exact 3D Menger-Sponge Fractal Nesting Constants:
#   Each octave occupies [-1.5, +1.5]^3 (unit cell step = 1.0) with its exact
#   central atrium [-0.5, +0.5]^3 housing octave (k - 1) scaled by 1/3!
#   Because OCTAVE_RATIO == 3.0 exactly, every octave locks together with
#   millimeter architectural precision — ZERO overlap, ZERO gaps!
OCTAVE_RATIO = 3.0
MENGER_UNIT = 1.0
INFINITE_TILE_SPAN = 3.0
FIXED_LOCAL_CAM_Z = -0.42

GOLD_PALETTE = {
    "incandescent": np.array([1.00, 0.97, 0.86], dtype=np.float32),
    "solar_gold": np.array([1.00, 0.82, 0.30], dtype=np.float32),
    "stark_orange": np.array([0.96, 0.54, 0.06], dtype=np.float32),
    "deep_amber": np.array([0.52, 0.21, 0.02], dtype=np.float32),
    "obsidian_bronze": np.array([0.10, 0.04, 0.008], dtype=np.float32),
}

THERMAL_TONES: Dict[str, Tuple[float, float, float]] = {
    "stark_gold": (1.00, 1.00, 1.00),
    "warm_amber": (1.00, 0.88, 0.72),
    "solar_gold": (1.00, 1.06, 1.16),
    "white_gold": (1.00, 1.10, 1.32),
    "deep_honey": (0.96, 0.78, 0.52),
}
TONE_NAMES = list(THERMAL_TONES.keys())

MEDIA_MODES = ["telemetry", "text", "animation", "image", "video", "off"]


@dataclass(frozen=True)
class QualityProfile:
    name: str
    dual_pass_glow: bool
    sub_bays_per_corner: int       # Architectural terraced sub-blocks inside each of 8 corners
    wafer_cells_per_bay: int       # Precision microchip-wafer tiles embedded per bay
    pulse_count: int
    dust_points: int
    octave_range: Tuple[int, int]  # Deep negative min_k keeps older inner octaves visible!


QUALITY_PROFILES: Dict[str, QualityProfile] = {
    "LOW": QualityProfile(
        name="LOW",
        dual_pass_glow=False,
        sub_bays_per_corner=4,
        wafer_cells_per_bay=4,
        pulse_count=48,
        dust_points=600,
        octave_range=(-4, 2),
    ),
    "MEDIUM": QualityProfile(
        name="MEDIUM",
        dual_pass_glow=True,
        sub_bays_per_corner=6,
        wafer_cells_per_bay=6,
        pulse_count=84,
        dust_points=1200,
        octave_range=(-5, 2),
    ),
    "HIGH": QualityProfile(
        name="HIGH",
        dual_pass_glow=True,
        sub_bays_per_corner=8,
        wafer_cells_per_bay=9,
        pulse_count=128,
        dust_points=2000,
        octave_range=(-5, 2),
    ),
    "ULTRA": QualityProfile(
        name="ULTRA",
        dual_pass_glow=True,
        sub_bays_per_corner=8,
        wafer_cells_per_bay=12,
        pulse_count=176,
        dust_points=3000,
        octave_range=(-6, 2),
    ),
}
QUALITY_ORDER = ["LOW", "MEDIUM", "HIGH", "ULTRA"]


# ============================================================================
# 2. MATH, COLOR & PRECISION ARCHITECTURAL PRIMITIVES
# ============================================================================


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def lerp_rgb(c0: np.ndarray, c1: np.ndarray, t: np.ndarray) -> np.ndarray:
    tc = np.clip(t, 0.0, 1.0).astype(np.float32)[:, np.newaxis]
    return (c0[np.newaxis, :] * (1.0 - tc) + c1[np.newaxis, :] * tc).astype(np.float32)


def jarvis_internal_gradient(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0.0, 1.0).astype(np.float32)
    out = np.empty((len(t), 3), dtype=np.float32)
    m1 = t < 0.28
    m2 = (t >= 0.28) & (t < 0.58)
    m3 = (t >= 0.58) & (t < 0.84)
    m4 = t >= 0.84
    if np.any(m1):
        out[m1] = lerp_rgb(GOLD_PALETTE["obsidian_bronze"], GOLD_PALETTE["deep_amber"], t[m1] / 0.28)
    if np.any(m2):
        out[m2] = lerp_rgb(GOLD_PALETTE["deep_amber"], GOLD_PALETTE["stark_orange"], (t[m2] - 0.28) / 0.30)
    if np.any(m3):
        out[m3] = lerp_rgb(GOLD_PALETTE["stark_orange"], GOLD_PALETTE["solar_gold"], (t[m3] - 0.58) / 0.26)
    if np.any(m4):
        out[m4] = lerp_rgb(GOLD_PALETTE["solar_gold"], GOLD_PALETTE["incandescent"], (t[m4] - 0.84) / 0.16)
    return out


def make_rgba(rgb: np.ndarray, alpha: np.ndarray | float) -> np.ndarray:
    n = len(rgb)
    if np.isscalar(alpha):
        a = np.full((n, 1), float(alpha), dtype=np.float32)
    else:
        a = np.asarray(alpha, dtype=np.float32).reshape(n, 1)
    return np.hstack((rgb.astype(np.float32), np.clip(a, 0.0, 1.0))).astype(np.float32)


_CUBE_CORNERS = np.array(
    [
        [-0.5, -0.5, -0.5],
        [+0.5, -0.5, -0.5],
        [+0.5, +0.5, -0.5],
        [-0.5, +0.5, -0.5],
        [-0.5, -0.5, +0.5],
        [+0.5, -0.5, +0.5],
        [+0.5, +0.5, +0.5],
        [-0.5, +0.5, +0.5],
    ],
    dtype=np.float32,
)
_CUBE_TRI_IDX = np.array(
    [
        0, 1, 2, 0, 2, 3,  # Back  (-Z)
        4, 5, 6, 4, 6, 7,  # Front (+Z)
        0, 4, 7, 0, 7, 3,  # Left  (-X)
        1, 5, 6, 1, 6, 2,  # Right (+X)
        3, 2, 6, 3, 6, 7,  # Top   (+Y)
        0, 1, 5, 0, 5, 4,  # Bot   (-Y)
    ],
    dtype=np.int32,
)
# Crisp three-point architectural lighting across all 6 faces
_CUBE_FACE_SHADE = np.repeat(
    np.array([0.62, 0.94, 0.56, 0.82, 1.12, 0.42], dtype=np.float32),
    6,
)
_CUBE_EDGE_IDX = np.array(
    [
        0, 1, 1, 2, 2, 3, 3, 0,
        4, 5, 5, 6, 6, 7, 7, 4,
        0, 4, 1, 5, 2, 6, 3, 7,
    ],
    dtype=np.int32,
)


def make_architectural_bay_cube(
    center: np.ndarray,
    size: np.ndarray,
    face_temp: float,
    edge_temp: float,
    face_alpha: float,
    edge_alpha: float,
    double_frame: bool = False,
    subdivide_level: int = 0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Precision architectural glass-and-frame vault block:
      - Recessed dark obsidian-amber glass body with 3-point directional shading
      - Luminous outer structural frame + optional recessed inner bevel cage
      - Optional architectural window-grid mullions (subdivide_level 1 or 2)
    """
    core_scale = 0.92 if double_frame else 0.97
    core_corners = _CUBE_CORNERS * (size * core_scale)[np.newaxis, :] + center[np.newaxis, :]
    tv = core_corners[_CUBE_TRI_IDX].astype(np.float32)

    face_rgb = jarvis_internal_gradient(np.full(36, face_temp, dtype=np.float32))
    face_rgb = np.clip(face_rgb * _CUBE_FACE_SHADE[:, np.newaxis], 0.0, 1.0)
    tc = make_rgba(face_rgb, clamp(face_alpha * SOLID_FACE_OPACITY_SCALE, 0.10, 0.94))

    outer_corners = _CUBE_CORNERS * size[np.newaxis, :] + center[np.newaxis, :]
    edge_a = clamp(edge_alpha * EDGE_GLOW_INTENSITY, 0.10, 0.98)
    lv_list = [outer_corners[_CUBE_EDGE_IDX].astype(np.float32)]
    lc_list = [make_rgba(jarvis_internal_gradient(np.full(24, edge_temp, dtype=np.float32)), edge_a)]

    if double_frame:
        inner_corners = _CUBE_CORNERS * (size * 0.78)[np.newaxis, :] + center[np.newaxis, :]
        lv_list.append(inner_corners[_CUBE_EDGE_IDX].astype(np.float32))
        lc_list.append(
            make_rgba(
                jarvis_internal_gradient(np.full(24, clamp(edge_temp + 0.08, 0.3, 1.0), dtype=np.float32)),
                edge_a * 0.68,
            )
        )
        # 8 precision corner-bevel struts linking outer structural cage to inner vault
        struts = np.empty((16, 3), dtype=np.float32)
        struts[0::2] = outer_corners
        struts[1::2] = inner_corners
        lv_list.append(struts)
        lc_list.append(
            make_rgba(
                jarvis_internal_gradient(np.full(16, clamp(edge_temp + 0.12, 0.3, 1.0), dtype=np.float32)),
                edge_a * 0.72,
            )
        )

    if subdivide_level >= 1:
        hx, hy, hz = float(size[0]) * 0.5, float(size[1]) * 0.5, float(size[2]) * 0.5
        cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
        fracs = (0.0,) if subdivide_level == 1 else (-0.33, 0.33)
        m_lines: List[List[float]] = []
        for f in fracs:
            ox, oy, oz = f * hx, f * hy, f * hz
            # Front (+Z) & Back (-Z) architectural window grids
            for sz_sign in (-1.0, 1.0):
                z_face = cz + sz_sign * hz
                m_lines.extend([[cx - hx, cy + oy, z_face], [cx + hx, cy + oy, z_face]])
                m_lines.extend([[cx + ox, cy - hy, z_face], [cx + ox, cy + hy, z_face]])
            # Left (-X) & Right (+X) architectural window grids
            for sx_sign in (-1.0, 1.0):
                x_face = cx + sx_sign * hx
                m_lines.extend([[x_face, cy + oy, cz - hz], [x_face, cy + oy, cz + hz]])
                m_lines.extend([[x_face, cy - hy, cz + oz], [x_face, cy + hy, cz + oz]])
        mullions = np.array(m_lines, dtype=np.float32)
        lv_list.append(mullions)
        lc_list.append(
            make_rgba(
                jarvis_internal_gradient(np.full(len(mullions), clamp(edge_temp - 0.16, 0.2, 0.94), dtype=np.float32)),
                edge_a * 0.44,
            )
        )

    return tv, tc, np.vstack(lv_list), np.vstack(lc_list)


# ============================================================================
# 3. TRUE INFINITE MENGER-FRACTAL ZOOM (OLDER INNER LAYERS NEVER HIDE!)
# ============================================================================


@dataclass(frozen=True)
class InfiniteOctaveSlice:
    octave_index: int
    scale: float
    alpha_weight: float
    is_deep_inner_lod: bool


def compute_infinite_zoom_octaves(
    zoom_log: float,
    pan_x: float,
    pan_y: float,
    octave_range: Tuple[int, int] = (-5, 2),
) -> Tuple[float, float, float, int, List[InfiniteOctaveSlice]]:
    """
    Unbounded infinite Menger-fractal zoom (`OCTAVE_RATIO = 3.0`):
      - ZERO arbitrary 90-degree random twisting between octaves so every
        corridor, structural beam, and bay aligns straight into infinity!
      - Older inner octaves (`k <= max_k - 1`) stay at 100% visibility forever
        (`alpha_weight == 1.0`), nesting cleanly inside the exact central atrium
        `[-0.5, +0.5]^3` of each larger octave.
      - Only the brand-new outermost horizon octave (`k == max_k`) fades in
        gently from the warm dark-amber horizon mist.
    """
    base_oct = int(math.floor(zoom_log))
    frac = zoom_log - base_oct  # Smoothly cycles in [0.0, 1.0)

    half_span = INFINITE_TILE_SPAN * 0.5
    wrapped_pan_x = ((pan_x + half_span) % INFINITE_TILE_SPAN) - half_span
    wrapped_pan_y = ((pan_y + half_span) % INFINITE_TILE_SPAN) - half_span

    min_k, max_k = octave_range
    slices: List[InfiniteOctaveSlice] = []
    for k in range(min_k, max_k + 1):
        oct_id = base_oct + k
        rel_exp = float(k) - frac
        scale = OCTAVE_RATIO ** rel_exp

        # NEVER hide older inner layers! Only fade IN the newest outermost horizon octave.
        if rel_exp > (max_k - 0.85):
            alpha_w = clamp(((max_k + 0.15) - rel_exp) / 1.0, 0.0, 1.0)
        else:
            alpha_w = 1.0

        if alpha_w > 0.01:
            slices.append(
                InfiniteOctaveSlice(
                    octave_index=oct_id,
                    scale=scale,
                    alpha_weight=alpha_w,
                    is_deep_inner_lod=(k <= -3),
                )
            )

    return FIXED_LOCAL_CAM_Z, wrapped_pan_x, wrapped_pan_y, base_oct, slices


def format_zoom_scale(zoom_log: float) -> str:
    exp10 = zoom_log * math.log10(OCTAVE_RATIO) + math.log10(3.0)
    if -2.0 <= exp10 < 3.0:
        return f"{10.0 ** exp10:6.1f}m"
    if 3.0 <= exp10 < 6.0:
        return f"{(10.0 ** exp10) / 1_000.0:6.2f}km"
    exp_int = int(math.floor(exp10))
    mant = 10.0 ** (exp10 - exp_int)
    return f"{mant:4.2f}e{exp_int:+d}m"


# ============================================================================
# 4. LIVE CUBE MEDIA PROJECTION ENGINE (CORRIDOR-ALIGNED SCREENS)
# ============================================================================


@dataclass
class CubeScreenQuad:
    """An inward-facing holographic display screen mounted flush on an architectural bay."""

    corners: np.ndarray  # shape (4, 3): bottom-left, bottom-right, top-right, top-left


def make_inward_bridge_screen(bx: int, by: int, bz: int, bay_size: float) -> CubeScreenQuad:
    """
    Mount a clean display screen flush on the corridor-facing side of an
    architectural bridge bay `(bx, by, bz)` facing toward the central atrium!
    """
    half = bay_size * 0.36
    face_off = bay_size * 0.472
    cx, cy, cz = float(bx), float(by), float(bz)

    # Pick the face pointing directly inward toward the central viewing atrium
    if bz != 0:
        z_f = cz - math.copysign(face_off, bz)
        return CubeScreenQuad(
            corners=np.array(
                [
                    [cx - half, cy - half, z_f],
                    [cx + half, cy - half, z_f],
                    [cx + half, cy + half, z_f],
                    [cx - half, cy + half, z_f],
                ],
                dtype=np.float32,
            )
        )
    else:
        x_f = cx - math.copysign(face_off, bx)
        return CubeScreenQuad(
            corners=np.array(
                [
                    [x_f, cy - half, cz - half],
                    [x_f, cy - half, cz + half],
                    [x_f, cy + half, cz + half],
                    [x_f, cy + half, cz - half],
                ],
                dtype=np.float32,
            )
        )


class CubeMediaDisplayManager:
    """Projects live Telemetry, Text, Animations, Images, or Video onto corridor cube walls."""

    def __init__(self, tex_size: int = 256) -> None:
        self.tex_size = tex_size
        self.mode: str = "telemetry"
        self.tint_amber: bool = True
        self.media_source: str = ""
        self.custom_text: str = ""

        self._tex_id: Optional[int] = None
        self._font_lg: Optional[pygame.font.Font] = None
        self._font_md: Optional[pygame.font.Font] = None
        self._font_sm: Optional[pygame.font.Font] = None

        self._loaded_image_path: str = ""
        self._loaded_image_surf: Optional[pygame.Surface] = None
        self._video_cap: Any = None
        self._video_path: str = ""
        self._slideshow_frames: List[pygame.Surface] = []
        self._last_update: float = 0.0

    def init_gl(self) -> None:
        self._font_lg = pygame.font.SysFont("consolas,dejavusansmono,monospace", 24, bold=True)
        self._font_md = pygame.font.SysFont("consolas,dejavusansmono,monospace", 15, bold=True)
        self._font_sm = pygame.font.SysFont("consolas,dejavusansmono,monospace", 12)
        if self._tex_id is None:
            self._tex_id = int(glGenTextures(1))
            glBindTexture(GL_TEXTURE_2D, self._tex_id)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            glBindTexture(GL_TEXTURE_2D, 0)

    def release(self) -> None:
        if self._video_cap is not None:
            try:
                self._video_cap.release()
            except Exception:
                pass
            self._video_cap = None
        if self._tex_id is not None:
            try:
                glDeleteTextures([self._tex_id])
            except Exception:
                pass
            self._tex_id = None

    def set_media(
        self,
        mode: Optional[str] = None,
        source: Optional[str] = None,
        text: Optional[str] = None,
        tint_amber: Optional[bool] = None,
    ) -> None:
        if mode is not None and mode.lower() in MEDIA_MODES:
            self.mode = mode.lower()
        if text is not None:
            self.custom_text = text
        if tint_amber is not None:
            self.tint_amber = tint_amber
        if source is not None and source != self.media_source:
            self.media_source = source
            self._loaded_image_path = ""
            self._loaded_image_surf = None
            if self._video_cap is not None:
                try:
                    self._video_cap.release()
                except Exception:
                    pass
                self._video_cap = None
            self._video_path = ""
            self._slideshow_frames = []

    def auto_load_local_image(self) -> Optional[str]:
        for pattern in ("jarvis_media.*", "*.png", "*.jpg", "*.jpeg", "*.bmp", "*.webp"):
            matches = sorted(glob.glob(pattern))
            if matches:
                self.set_media(mode="image", source=matches[0])
                return matches[0]
        self.set_media(mode="image", source="")
        return None

    def _upload_surface(self, surf: pygame.Surface) -> None:
        if self._tex_id is None:
            return
        if surf.get_width() != self.tex_size or surf.get_height() != self.tex_size:
            surf = pygame.transform.smoothscale(surf, (self.tex_size, self.tex_size))
        raw = pygame.image.tostring(surf, "RGBA", True)
        glBindTexture(GL_TEXTURE_2D, self._tex_id)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, self.tex_size, self.tex_size, 0, GL_RGBA, GL_UNSIGNED_BYTE, raw)
        glBindTexture(GL_TEXTURE_2D, 0)

    def _render_telemetry_surface(self, t: float, sig: "JarvisStateSignature", cpu: float, voice: float) -> pygame.Surface:
        s = self.tex_size
        surf = pygame.Surface((s, s), pygame.SRCALPHA)
        surf.fill((14, 6, 1, 178))
        hi = (255, 240, 178, 248)
        mid = (255, 170, 38, 228)
        dim = (195, 108, 18, 175)

        pygame.draw.rect(surf, mid, (4, 4, s - 8, s - 8), 2)
        pygame.draw.line(surf, dim, (10, 32), (s - 10, 32), 1)
        if self._font_md and self._font_sm:
            surf.blit(self._font_md.render(f"J.A.R.V.I.S // {sig.mode.upper()}", True, hi), (12, 10))
            surf.blit(self._font_sm.render(f"DOM:{sig.domain.upper()}  ID:{sig.state_id:05d}", True, mid), (12, 38))
            surf.blit(self._font_sm.render(f"CPU:{cpu:4.1f}%  SIG:{voice:.2f}", True, mid), (12, 54))

            scroll = int(t * 6.0)
            for row in range(6):
                code_val = ((row + scroll) * 2654435761) & 0xFFFFFFFF
                line = f"0x{code_val:08X}  BAY_{(row + scroll) % 20:02d}  SYNC"
                surf.blit(self._font_sm.render(line, True, dim if row % 2 else mid), (12, 76 + row * 16))

        pts = []
        for x in range(12, s - 12, 6):
            u = (x - 12) / float(s - 24)
            amp = 10.0 + 26.0 * voice
            y = int(206 + math.sin(u * 14.0 + t * 9.0) * amp * math.sin(u * math.pi))
            pts.append((x, y))
        if len(pts) >= 2:
            pygame.draw.lines(surf, hi, False, pts, 2)
        return surf

    def _render_text_surface(self, t: float, text: str) -> pygame.Surface:
        s = self.tex_size
        surf = pygame.Surface((s, s), pygame.SRCALPHA)
        surf.fill((16, 7, 1, 188))
        hi = (255, 242, 185, 250)
        mid = (255, 174, 42, 230)

        pygame.draw.rect(surf, mid, (4, 4, s - 8, s - 8), 2)
        display_txt = (text or "J.A.R.V.I.S. ONLINE").strip()
        words = display_txt.split()
        lines: List[str] = []
        cur = ""
        for w in words:
            if len(cur) + len(w) + 1 <= 15:
                cur = (cur + " " + w).strip()
            else:
                if cur:
                    lines.append(cur)
                cur = w[:15]
        if cur:
            lines.append(cur)
        lines = lines[:6]

        if self._font_lg and self._font_sm:
            surf.blit(self._font_sm.render("VAULT DATA FEED", True, mid), (14, 12))
            pygame.draw.line(surf, mid, (12, 30), (s - 12, 30), 1)
            y0 = max(46, (s - len(lines) * 30) // 2)
            for idx, ln in enumerate(lines):
                ren = self._font_lg.render(ln, True, hi)
                surf.blit(ren, ((s - ren.get_width()) // 2, y0 + idx * 30))
            if int(t * 2.5) % 2 == 0:
                pygame.draw.rect(surf, hi, (14, s - 22, 18, 6))
        return surf

    def _render_animation_surface(self, t: float, voice: float) -> pygame.Surface:
        s = self.tex_size
        surf = pygame.Surface((s, s), pygame.SRCALPHA)
        surf.fill((14, 6, 1, 178))
        hi = (255, 238, 176, 248)
        mid = (255, 166, 34, 228)
        dim = (180, 96, 16, 165)

        cx, cy = s // 2, s // 2 - 14
        for r in (28, 52, 76):
            pygame.draw.circle(surf, dim, (cx, cy), r, 1)
        for k in range(3):
            ang = t * (1.8 + k * 0.7) * (1 if k % 2 == 0 else -1)
            r = 34 + k * 22
            x1 = int(cx + math.cos(ang) * r)
            y1 = int(cy + math.sin(ang) * r)
            pygame.draw.line(surf, hi, (cx, cy), (x1, y1), 2)
            pygame.draw.circle(surf, hi, (x1, y1), 4)

        n_bars = 16
        bw = (s - 24) // n_bars
        for i in range(n_bars):
            wave = abs(math.sin(t * 7.0 + i * 0.55)) * 0.65 + abs(math.cos(t * 11.0 - i * 0.9)) * 0.35
            bh = int(6 + (22 + 34 * voice) * wave)
            bx = 12 + i * bw
            pygame.draw.rect(surf, mid if i % 2 else hi, (bx, s - 12 - bh, max(2, bw - 3), bh))
        pygame.draw.rect(surf, mid, (4, 4, s - 8, s - 8), 2)
        return surf

    def _render_image_surface(self, t: float) -> pygame.Surface:
        path = self.media_source
        if path and path != self._loaded_image_path:
            if os.path.exists(path):
                try:
                    img = pygame.image.load(path).convert_alpha()
                    self._loaded_image_surf = pygame.transform.smoothscale(img, (self.tex_size, self.tex_size))
                    self._loaded_image_path = path
                except Exception:
                    self._loaded_image_surf = None
                    self._loaded_image_path = path
        if self._loaded_image_surf is not None:
            return self._loaded_image_surf
        return self._render_text_surface(t, "DROP IMAGE OR SET media_source")

    def _render_video_surface(self, t: float) -> pygame.Surface:
        src = self.media_source
        if src and os.path.isfile(src) and cv2 is not None:
            if self._video_path != src or self._video_cap is None:
                if self._video_cap is not None:
                    self._video_cap.release()
                self._video_cap = cv2.VideoCapture(src)
                self._video_path = src
            if self._video_cap is not None and self._video_cap.isOpened():
                ok, frame = self._video_cap.read()
                if not ok:
                    self._video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, frame = self._video_cap.read()
                if ok and frame is not None:
                    frame = cv2.resize(frame, (self.tex_size, self.tex_size))
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    surf = pygame.image.frombuffer(frame_rgb.tobytes(), (self.tex_size, self.tex_size), "RGB").convert_alpha()
                    surf.set_alpha(235)
                    return surf

        if src and os.path.isdir(src):
            if not self._slideshow_frames:
                for p in sorted(glob.glob(os.path.join(src, "*.*")))[:60]:
                    if p.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".webp")):
                        try:
                            im = pygame.image.load(p).convert_alpha()
                            self._slideshow_frames.append(pygame.transform.smoothscale(im, (self.tex_size, self.tex_size)))
                        except Exception:
                            pass
            if self._slideshow_frames:
                return self._slideshow_frames[int(t * 8.0) % len(self._slideshow_frames)]

        return self._render_animation_surface(t, 0.55)

    def update(self, t: float, sig: "JarvisStateSignature", transcript: str, cpu: float, voice: float) -> None:
        if self.mode == "off" or self._tex_id is None:
            return
        if t - self._last_update < 0.055:
            return
        self._last_update = t

        if self.mode == "telemetry":
            surf = self._render_telemetry_surface(t, sig, cpu, voice)
        elif self.mode == "text":
            surf = self._render_text_surface(t, self.custom_text or transcript)
        elif self.mode == "animation":
            surf = self._render_animation_surface(t, voice)
        elif self.mode == "image":
            surf = self._render_image_surface(t)
        elif self.mode == "video":
            surf = self._render_video_surface(t)
        else:
            return
        self._upload_surface(surf)

    def draw_screens(self, screens: List[CubeScreenQuad], alpha_scale: float = 1.0) -> None:
        if self.mode == "off" or self._tex_id is None or not screens or alpha_scale <= 0.05:
            return

        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_COLOR_ARRAY)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self._tex_id)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)

        if self.tint_amber and self.mode in ("image", "video"):
            glColor4f(1.0, 0.78, 0.42, clamp(0.86 * alpha_scale, 0.0, 0.94))
        else:
            glColor4f(1.0, 1.0, 1.0, clamp(0.90 * alpha_scale, 0.0, 0.96))

        glBegin(GL_QUADS)
        for q in screens:
            c = q.corners
            glTexCoord2f(0.0, 0.0)
            glVertex3f(float(c[0, 0]), float(c[0, 1]), float(c[0, 2]))
            glTexCoord2f(1.0, 0.0)
            glVertex3f(float(c[1, 0]), float(c[1, 1]), float(c[1, 2]))
            glTexCoord2f(1.0, 1.0)
            glVertex3f(float(c[2, 0]), float(c[2, 1]), float(c[2, 2]))
            glTexCoord2f(0.0, 1.0)
            glVertex3f(float(c[3, 0]), float(c[3, 1]), float(c[3, 2]))
        glEnd()

        glBindTexture(GL_TEXTURE_2D, 0)
        glDisable(GL_TEXTURE_2D)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)


# ============================================================================
# 5. 76,800+ COMPOSITIONAL J.A.R.V.I.S. BEHAVIOR & STATE ENGINE
# ============================================================================

COGNITIVE_MODES: List[str] = [
    "idle",
    "speaking",
    "listening",
    "thinking",
    "scanning",
    "analyzing",
    "compiling",
    "searching",
    "calculating",
    "encrypting",
    "downloading",
    "uploading",
    "calibrating",
    "diagnostics",
    "defense",
    "hibernating",
]

SUBSYSTEM_DOMAINS: List[str] = [
    "core",
    "armor",
    "telemetry",
    "network",
    "vision",
    "audio",
    "security",
    "navigation",
    "weather",
    "reactor",
    "memory",
    "quantum",
]

CHOREOGRAPHY_PATTERNS: List[str] = [
    "harmonic",
    "gyro_lock",
    "radial_burst",
    "equatorial_sweep",
    "polar_scan",
    "helix_cascade",
    "aperture_pulse",
    "orbit_expand",
    "core_focus",
    "ripple_wave",
]

INTENSITY_LEVELS = 8
TOTAL_COMPOSITIONAL_STATES = (
    len(COGNITIVE_MODES)
    * len(SUBSYSTEM_DOMAINS)
    * len(CHOREOGRAPHY_PATTERNS)
    * INTENSITY_LEVELS
    * len(TONE_NAMES)
)  # 76,800 distinct compositional states


@dataclass
class JarvisStateSignature:
    mode: str = "idle"
    domain: str = "core"
    pattern: str = "harmonic"
    intensity: int = 2
    tone: str = "stark_gold"
    custom_seed: int = 0
    raw_event: str = "idle"

    @property
    def state_id(self) -> int:
        m = COGNITIVE_MODES.index(self.mode)
        d = SUBSYSTEM_DOMAINS.index(self.domain)
        p = CHOREOGRAPHY_PATTERNS.index(self.pattern)
        i = int(clamp(self.intensity, 0, INTENSITY_LEVELS - 1))
        t = TONE_NAMES.index(self.tone)
        return ((((m * len(SUBSYSTEM_DOMAINS) + d) * len(CHOREOGRAPHY_PATTERNS) + p) * INTENSITY_LEVELS) + i) * len(TONE_NAMES) + t

    @classmethod
    def from_state_id(cls, state_id: int) -> "JarvisStateSignature":
        sid = int(state_id) % TOTAL_COMPOSITIONAL_STATES
        t = sid % len(TONE_NAMES)
        sid //= len(TONE_NAMES)
        i = sid % INTENSITY_LEVELS
        sid //= INTENSITY_LEVELS
        p = sid % len(CHOREOGRAPHY_PATTERNS)
        sid //= len(CHOREOGRAPHY_PATTERNS)
        d = sid % len(SUBSYSTEM_DOMAINS)
        sid //= len(SUBSYSTEM_DOMAINS)
        m = sid % len(COGNITIVE_MODES)
        return cls(
            mode=COGNITIVE_MODES[m],
            domain=SUBSYSTEM_DOMAINS[d],
            pattern=CHOREOGRAPHY_PATTERNS[p],
            intensity=i,
            tone=TONE_NAMES[t],
            raw_event=f"{COGNITIVE_MODES[m]}_{SUBSYSTEM_DOMAINS[d]}",
        )


@dataclass
class BehaviorPhysics:
    breath_amp: float = 0.008
    breath_freq: float = 1.3
    cube_expand: float = 1.00
    pulse_speed: float = 0.90
    pulse_intensity: float = 0.78
    voice_amp: float = 0.08
    scan_amp: float = 0.0
    scan_speed: float = 1.5
    ripple_amp: float = 0.08
    tilt_x: float = 0.0
    tilt_z: float = 0.0
    tone_r: float = 1.0
    tone_g: float = 1.0
    tone_b: float = 1.0


MODE_PRESETS: Dict[str, Dict[str, float]] = {
    "idle": {"breath_amp": 0.007, "breath_freq": 1.2, "cube_expand": 1.00, "pulse_speed": 0.80, "pulse_intensity": 0.70, "voice_amp": 0.06, "scan_amp": 0.0, "ripple_amp": 0.06},
    "speaking": {"breath_amp": 0.016, "breath_freq": 4.2, "cube_expand": 1.01, "pulse_speed": 1.65, "pulse_intensity": 0.94, "voice_amp": 0.85, "scan_amp": 0.0, "ripple_amp": 0.16},
    "listening": {"breath_amp": 0.010, "breath_freq": 2.2, "cube_expand": 0.99, "pulse_speed": 1.15, "pulse_intensity": 0.80, "voice_amp": 0.40, "scan_amp": 0.18, "ripple_amp": 0.10},
    "thinking": {"breath_amp": 0.012, "breath_freq": 3.4, "cube_expand": 1.00, "pulse_speed": 2.15, "pulse_intensity": 0.95, "voice_amp": 0.12, "scan_amp": 0.26, "ripple_amp": 0.18},
    "scanning": {"breath_amp": 0.009, "breath_freq": 2.4, "cube_expand": 1.01, "pulse_speed": 1.50, "pulse_intensity": 0.86, "voice_amp": 0.10, "scan_amp": 0.88, "ripple_amp": 0.14},
    "analyzing": {"breath_amp": 0.010, "breath_freq": 3.0, "cube_expand": 1.00, "pulse_speed": 1.85, "pulse_intensity": 0.90, "voice_amp": 0.14, "scan_amp": 0.55, "ripple_amp": 0.15},
    "compiling": {"breath_amp": 0.012, "breath_freq": 3.8, "cube_expand": 1.00, "pulse_speed": 2.35, "pulse_intensity": 0.95, "voice_amp": 0.10, "scan_amp": 0.32, "ripple_amp": 0.18},
    "searching": {"breath_amp": 0.010, "breath_freq": 2.8, "cube_expand": 1.01, "pulse_speed": 1.90, "pulse_intensity": 0.88, "voice_amp": 0.12, "scan_amp": 0.72, "ripple_amp": 0.16},
    "calculating": {"breath_amp": 0.012, "breath_freq": 4.2, "cube_expand": 0.99, "pulse_speed": 2.50, "pulse_intensity": 0.96, "voice_amp": 0.10, "scan_amp": 0.24, "ripple_amp": 0.16},
    "encrypting": {"breath_amp": 0.010, "breath_freq": 3.5, "cube_expand": 0.99, "pulse_speed": 2.00, "pulse_intensity": 0.92, "voice_amp": 0.10, "scan_amp": 0.38, "ripple_amp": 0.18},
    "downloading": {"breath_amp": 0.010, "breath_freq": 2.6, "cube_expand": 1.00, "pulse_speed": 2.25, "pulse_intensity": 0.90, "voice_amp": 0.16, "scan_amp": 0.30, "ripple_amp": 0.15},
    "uploading": {"breath_amp": 0.011, "breath_freq": 2.8, "cube_expand": 1.01, "pulse_speed": 2.25, "pulse_intensity": 0.90, "voice_amp": 0.16, "scan_amp": 0.30, "ripple_amp": 0.16},
    "calibrating": {"breath_amp": 0.009, "breath_freq": 1.8, "cube_expand": 1.00, "pulse_speed": 1.10, "pulse_intensity": 0.76, "voice_amp": 0.10, "scan_amp": 0.48, "ripple_amp": 0.12},
    "diagnostics": {"breath_amp": 0.010, "breath_freq": 2.3, "cube_expand": 1.00, "pulse_speed": 1.45, "pulse_intensity": 0.84, "voice_amp": 0.12, "scan_amp": 0.62, "ripple_amp": 0.14},
    "defense": {"breath_amp": 0.018, "breath_freq": 5.2, "cube_expand": 1.02, "pulse_speed": 2.75, "pulse_intensity": 0.98, "voice_amp": 0.35, "scan_amp": 0.70, "ripple_amp": 0.22},
    "hibernating": {"breath_amp": 0.004, "breath_freq": 0.65, "cube_expand": 0.99, "pulse_speed": 0.25, "pulse_intensity": 0.34, "voice_amp": 0.02, "scan_amp": 0.0, "ripple_amp": 0.02},
}

EVENT_ALIASES: Dict[str, Tuple[str, str]] = {
    "idle": ("idle", "core"),
    "standby": ("idle", "core"),
    "tts": ("speaking", "audio"),
    "speak": ("speaking", "audio"),
    "speaking": ("speaking", "audio"),
    "voice": ("speaking", "audio"),
    "stt": ("listening", "audio"),
    "listen": ("listening", "audio"),
    "listening": ("listening", "audio"),
    "wake": ("listening", "core"),
    "processing": ("thinking", "quantum"),
    "think": ("thinking", "quantum"),
    "thinking": ("thinking", "quantum"),
    "reasoning": ("thinking", "quantum"),
    "scan": ("scanning", "vision"),
    "scanning": ("scanning", "vision"),
    "analyze": ("analyzing", "telemetry"),
    "analyzing": ("analyzing", "telemetry"),
    "compile": ("compiling", "memory"),
    "search": ("searching", "network"),
    "calc": ("calculating", "reactor"),
    "calculate": ("calculating", "reactor"),
    "encrypt": ("encrypting", "security"),
    "download": ("downloading", "network"),
    "upload": ("uploading", "network"),
    "calibrate": ("calibrating", "armor"),
    "diagnostics": ("diagnostics", "armor"),
    "alert": ("defense", "security"),
    "defense": ("defense", "security"),
    "sleep": ("hibernating", "core"),
    "hibernate": ("hibernating", "core"),
}


def synthesize_behavior_physics(sig: JarvisStateSignature) -> BehaviorPhysics:
    base = MODE_PRESETS.get(sig.mode, MODE_PRESETS["idle"])
    phys = BehaviorPhysics(**base)

    energy_scale = 0.68 + (clamp(sig.intensity, 0, INTENSITY_LEVELS - 1) / (INTENSITY_LEVELS - 1)) * 0.70
    phys.pulse_speed *= 0.75 + 0.45 * energy_scale
    phys.pulse_intensity = clamp(phys.pulse_intensity * (0.82 + 0.28 * energy_scale), 0.25, 0.98)
    phys.breath_amp *= 0.72 + 0.45 * energy_scale

    d_idx = SUBSYSTEM_DOMAINS.index(sig.domain)
    phys.tilt_x = math.sin(d_idx * 0.92) * 5.0
    phys.tilt_z = math.cos(d_idx * 0.74) * 4.5

    if sig.pattern == "radial_burst":
        phys.cube_expand *= 1.02
        phys.ripple_amp = max(phys.ripple_amp, 0.22)
    elif sig.pattern == "polar_scan":
        phys.scan_amp = max(phys.scan_amp, 0.76)
        phys.scan_speed = 2.0
    elif sig.pattern == "core_focus":
        phys.cube_expand *= 0.99
    elif sig.pattern == "ripple_wave":
        phys.ripple_amp = max(phys.ripple_amp, 0.24)

    if sig.custom_seed:
        s2 = (((sig.custom_seed >> 8) & 0xFF) / 255.0) - 0.5
        phys.tilt_x += s2 * 3.5

    tr, tg, tb = THERMAL_TONES.get(sig.tone, THERMAL_TONES["stark_gold"])
    phys.tone_r, phys.tone_g, phys.tone_b = tr, tg, tb
    return phys


def resolve_event_payload(
    payload: Dict[str, Any]
) -> Tuple[JarvisStateSignature, Optional[str], Optional[float], Dict[str, Any]]:
    raw_event = str(payload.get("event", "")).strip()
    text = payload.get("text")
    text = str(text) if text is not None else None

    media_cmd: Dict[str, Any] = {}
    if "media_type" in payload and payload["media_type"] is not None:
        media_cmd["mode"] = str(payload["media_type"]).strip().lower()
    if "media_source" in payload and payload["media_source"] is not None:
        media_cmd["source"] = str(payload["media_source"]).strip()
    if "media_text" in payload and payload["media_text"] is not None:
        media_cmd["text"] = str(payload["media_text"])
    if "media_tint" in payload and payload["media_tint"] is not None:
        media_cmd["tint_amber"] = str(payload["media_tint"]).strip().lower() not in ("color", "full", "off", "false", "0")

    audio_level: Optional[float] = None
    if "audio_level" in payload and payload["audio_level"] is not None:
        try:
            audio_level = clamp(float(payload["audio_level"]), 0.0, 1.0)
        except (TypeError, ValueError):
            audio_level = None

    if "state_id" in payload and payload["state_id"] is not None:
        try:
            sig = JarvisStateSignature.from_state_id(int(payload["state_id"]))
            sig.raw_event = raw_event or f"state_{sig.state_id}"
            return sig, text, audio_level, media_cmd
        except (TypeError, ValueError):
            pass

    lower = raw_event.lower()
    tokens = [tok for tok in lower.replace("-", "_").replace(":", "_").replace(" ", "_").split("_") if tok]
    digest = int(hashlib.sha256(lower.encode("utf-8")).hexdigest()[:8], 16) if lower else 0

    mode = str(payload.get("mode", "")).lower().strip()
    domain = str(payload.get("domain", "")).lower().strip()
    if mode not in COGNITIVE_MODES:
        mode = ""
        if lower in EVENT_ALIASES:
            mode, alias_dom = EVENT_ALIASES[lower]
            if not domain:
                domain = alias_dom
        else:
            for tok in tokens:
                if tok in COGNITIVE_MODES:
                    mode = tok
                    break
                if tok in EVENT_ALIASES:
                    mode, alias_dom = EVENT_ALIASES[tok]
                    if not domain:
                        domain = alias_dom
                    break
        if not mode:
            mode = COGNITIVE_MODES[digest % len(COGNITIVE_MODES)] if lower else "idle"

    if domain not in SUBSYSTEM_DOMAINS:
        domain = ""
        for tok in tokens:
            if tok in SUBSYSTEM_DOMAINS:
                domain = tok
                break
        if not domain:
            domain = SUBSYSTEM_DOMAINS[(digest >> 5) % len(SUBSYSTEM_DOMAINS)] if lower else "core"

    pattern = str(payload.get("pattern", "")).lower().strip()
    if pattern not in CHOREOGRAPHY_PATTERNS:
        pattern = ""
        for tok in tokens:
            if tok in CHOREOGRAPHY_PATTERNS:
                pattern = tok
                break
        if not pattern:
            defaults = {
                "idle": "harmonic",
                "speaking": "aperture_pulse",
                "listening": "equatorial_sweep",
                "thinking": "helix_cascade",
                "scanning": "polar_scan",
                "analyzing": "gyro_lock",
                "defense": "radial_burst",
                "diagnostics": "ripple_wave",
                "hibernating": "core_focus",
            }
            pattern = defaults.get(mode, CHOREOGRAPHY_PATTERNS[(digest >> 10) % len(CHOREOGRAPHY_PATTERNS)])

    intensity: Optional[int] = None
    if "intensity" in payload and payload["intensity"] is not None:
        try:
            intensity = int(clamp(int(payload["intensity"]), 0, INTENSITY_LEVELS - 1))
        except (TypeError, ValueError):
            intensity = None
    if intensity is None:
        if any(w in tokens for w in ("max", "overdrive", "urgent", "critical", "high")):
            intensity = 6
        elif any(w in tokens for w in ("low", "calm", "quiet", "soft")):
            intensity = 1
        elif mode == "idle":
            intensity = 2
        elif mode == "hibernating":
            intensity = 0
        elif mode in ("speaking", "thinking", "defense"):
            intensity = 5
        else:
            intensity = 3 + ((digest >> 15) % 4)

    tone = str(payload.get("tone", "")).lower().strip()
    if tone not in THERMAL_TONES:
        if mode in ("speaking", "defense"):
            tone = "solar_gold"
        elif mode == "hibernating":
            tone = "deep_honey"
        elif mode in ("analyzing", "calculating"):
            tone = "white_gold"
        else:
            tone = "stark_gold"

    return (
        JarvisStateSignature(
            mode=mode,
            domain=domain,
            pattern=pattern,
            intensity=intensity,
            tone=tone,
            custom_seed=0 if lower in ("idle", "tts", "stt", "processing") else digest,
            raw_event=raw_event or mode,
        ),
        text,
        audio_level,
        media_cmd,
    )


def blend_behavior(current: BehaviorPhysics, target: BehaviorPhysics, dt: float, rate: float = 4.8) -> None:
    k = 1.0 - math.exp(-rate * dt)
    for fname in current.__dataclass_fields__:
        setattr(current, fname, lerp(getattr(current, fname), getattr(target, fname), k))


# ============================================================================
# 6. GPU VBO LAYER WRAPPER
# ============================================================================


@dataclass
class InternalVBOLayer:
    name: str
    primitive: int
    vertices: np.ndarray
    colors: np.ndarray
    blend_mode: str = "alpha"
    depth_write: bool = False
    line_width: float = 1.30
    glow_pass: bool = False
    glow_width: float = 3.20
    glow_alpha_mult: float = 0.28
    point_size: float = 1.50
    keep_in_deep_lod: bool = False

    vbo_pos: Optional[int] = field(default=None, init=False, repr=False)
    vbo_col: Optional[int] = field(default=None, init=False, repr=False)
    glow_colors: Optional[np.ndarray] = field(default=None, init=False, repr=False)
    vbo_glow_col: Optional[int] = field(default=None, init=False, repr=False)
    vertex_count: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        self.vertices = np.ascontiguousarray(self.vertices, dtype=np.float32)
        self.colors = np.ascontiguousarray(self.colors, dtype=np.float32)
        self.vertex_count = int(len(self.vertices))
        if self.glow_pass and self.primitive == GL_LINES and self.vertex_count > 0:
            gc = self.colors.copy()
            gc[:, 1] *= 0.85
            gc[:, 2] *= 0.62
            gc[:, 3] = np.clip(gc[:, 3] * self.glow_alpha_mult, 0.0, 0.45)
            self.glow_colors = np.ascontiguousarray(gc, dtype=np.float32)

    def upload_vbo(self) -> None:
        if self.vertex_count == 0:
            return
        try:
            self.vbo_pos = int(glGenBuffers(1))
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo_pos)
            glBufferData(GL_ARRAY_BUFFER, self.vertices.nbytes, self.vertices, GL_STATIC_DRAW)

            self.vbo_col = int(glGenBuffers(1))
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo_col)
            glBufferData(GL_ARRAY_BUFFER, self.colors.nbytes, self.colors, GL_STATIC_DRAW)

            if self.glow_colors is not None:
                self.vbo_glow_col = int(glGenBuffers(1))
                glBindBuffer(GL_ARRAY_BUFFER, self.vbo_glow_col)
                glBufferData(GL_ARRAY_BUFFER, self.glow_colors.nbytes, self.glow_colors, GL_STATIC_DRAW)

            glBindBuffer(GL_ARRAY_BUFFER, 0)
        except Exception:
            self.vbo_pos = None
            self.vbo_col = None
            self.vbo_glow_col = None

    def release_vbo(self) -> None:
        bufs = [b for b in (self.vbo_pos, self.vbo_col, self.vbo_glow_col) if b is not None]
        if bufs:
            try:
                glDeleteBuffers(len(bufs), bufs)
            except Exception:
                pass
        self.vbo_pos = None
        self.vbo_col = None
        self.vbo_glow_col = None

    def _bind_pos(self) -> None:
        if self.vbo_pos is not None:
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo_pos)
            glVertexPointer(3, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        else:
            glVertexPointer(3, GL_FLOAT, 0, self.vertices)

    def _bind_col(self, cols: np.ndarray, vbo_id: Optional[int], alpha_scale: float) -> None:
        if alpha_scale >= 0.98 and vbo_id is not None:
            glBindBuffer(GL_ARRAY_BUFFER, vbo_id)
            glColorPointer(4, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        elif alpha_scale >= 0.98:
            glColorPointer(4, GL_FLOAT, 0, cols)
        else:
            scaled = cols.copy()
            scaled[:, 3] *= float(alpha_scale)
            glColorPointer(4, GL_FLOAT, 0, scaled)

    def draw(self, alpha_scale: float = 1.0, allow_dual_pass: bool = True) -> None:
        if self.vertex_count == 0 or alpha_scale <= 0.01:
            return

        if self.blend_mode == "alpha":
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glDepthMask(GL_TRUE if self.depth_write else GL_FALSE)
        else:
            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            glDepthMask(GL_FALSE)

        self._bind_pos()

        if self.primitive == GL_TRIANGLES:
            self._bind_col(self.colors, self.vbo_col, alpha_scale)
            glDrawArrays(GL_TRIANGLES, 0, self.vertex_count)
        elif self.primitive == GL_POINTS:
            self._bind_col(self.colors, self.vbo_col, alpha_scale)
            glPointSize(self.point_size)
            glDrawArrays(GL_POINTS, 0, self.vertex_count)
        else:
            if self.glow_pass and allow_dual_pass and self.glow_colors is not None:
                self._bind_col(self.glow_colors, self.vbo_glow_col, alpha_scale)
                glLineWidth(self.glow_width)
                glDrawArrays(GL_LINES, 0, self.vertex_count)

            self._bind_col(self.colors, self.vbo_col, alpha_scale)
            glLineWidth(self.line_width)
            glDrawArrays(GL_LINES, 0, self.vertex_count)


# ============================================================================
# 7. STRUCTURED 3D MENGER-FRACTAL ARCHITECTURAL VAULT BUILDER
# ============================================================================


@dataclass
class JarvisInternalMazeAsset:
    """Precision-structured 3x3x3 Menger-fractal architectural unit vault."""

    solid_layers: List[InternalVBOLayer]
    glow_layers: List[InternalVBOLayer]
    bus_paths: List[np.ndarray]
    media_screens: List[CubeScreenQuad]


def build_structured_menger_vault(profile: QualityProfile, seed: int = 2015) -> JarvisInternalMazeAsset:
    """
    Build one millimeter-aligned 3x3x3 Menger-Sponge architectural vault spanning
    [-1.5, +1.5]^3 (exact central atrium [-0.5, +0.5]^3 + 6 unobstructed axial
    viewing corridors along +-X, +-Y, +-Z):
      - 8 Corner Citadel Bays `(+-1, +-1, +-1)`: Monumental double-walled glass
        towers with terraced internal sub-cubes & glowing amber energy cores.
      - 12 Bridge Vault Bays (e.g. `(+-1, +-1, 0)`): Precision stepped corridor
        archways with architectural window mullions, embedded microchip-wafer
        server grids, and inward-facing live holographic media screens.
      - Continuous Atrium Perspective Girders & Data-Bus Rails framing all 6
        axial corridors cleanly into infinite depth.
    """
    rng = np.random.default_rng(seed)

    # Layer buckets
    macro_tv: List[np.ndarray] = []
    macro_tc: List[np.ndarray] = []
    macro_lv: List[np.ndarray] = []
    macro_lc: List[np.ndarray] = []

    detail_tv: List[np.ndarray] = []
    detail_tc: List[np.ndarray] = []
    detail_lv: List[np.ndarray] = []
    detail_lc: List[np.ndarray] = []

    cell_tv: List[np.ndarray] = []
    cell_tc: List[np.ndarray] = []

    rail_lv: List[np.ndarray] = []
    rail_lc: List[np.ndarray] = []
    bus_paths: List[np.ndarray] = []
    media_screens: List[CubeScreenQuad] = []

    # Exact 20 Menger architectural bays: all (bx, by, bz) in {-1, 0, +1}^3 where at least 2 coords != 0
    for bx in (-1, 0, 1):
        for by in (-1, 0, 1):
            for bz in (-1, 0, 1):
                nz = (bx != 0) + (by != 0) + (bz != 0)
                if nz < 2:
                    continue  # Keep central atrium (0,0,0) and 6 axial viewing corridors open!

                center = np.array([float(bx), float(by), float(bz)], dtype=np.float32) * MENGER_UNIT
                is_corner = (nz == 3)

                if is_corner:
                    # 1. Corner Citadel: Monumental double-walled dark-amber glass vault
                    bay_sz = np.array([0.84, 0.84, 0.84], dtype=np.float32)
                    tv, tc, lv, lc = make_architectural_bay_cube(
                        center,
                        bay_sz,
                        face_temp=0.26,
                        edge_temp=0.88,
                        face_alpha=0.46,
                        edge_alpha=0.92,
                        double_frame=True,
                        subdivide_level=2,
                    )
                    macro_tv.append(tv)
                    macro_tc.append(tc)
                    macro_lv.append(lv)
                    macro_lc.append(lc)

                    # Precision terraced sub-cubes neatly docked at the 8 inner octants of the corner bay
                    oct_offsets = [
                        (sx, sy, sz_s)
                        for sx in (-0.23, 0.23)
                        for sy in (-0.23, 0.23)
                        for sz_s in (-0.23, 0.23)
                    ]
                    for idx, (ox, oy, oz) in enumerate(oct_offsets[: profile.sub_bays_per_corner]):
                        sub_c = center + np.array([ox, oy, oz], dtype=np.float32)
                        sub_sz = np.array([0.28, 0.28, 0.28], dtype=np.float32)
                        if idx % 3 == 0:
                            # Glowing recessed golden-amber energy core inside the citadel
                            tv, tc, lv, lc = make_architectural_bay_cube(
                                sub_c, sub_sz * 0.72, 0.92, 1.00, 0.44, 0.94, double_frame=False, subdivide_level=0
                            )
                            cell_tv.append(tv)
                            cell_tc.append(tc)
                            detail_lv.append(lv)
                            detail_lc.append(lc)
                        else:
                            tv, tc, lv, lc = make_architectural_bay_cube(
                                sub_c, sub_sz, 0.40, 0.82, 0.44, 0.76, double_frame=False, subdivide_level=1
                            )
                            detail_tv.append(tv)
                            detail_tc.append(tc)
                            detail_lv.append(lv)
                            detail_lc.append(lc)
                else:
                    # 2. Bridge Vault Bay: Precision stepped architectural archways lining the 6 corridors
                    bay_sz = np.array([0.82, 0.82, 0.82], dtype=np.float32)
                    tv, tc, lv, lc = make_architectural_bay_cube(
                        center,
                        bay_sz,
                        face_temp=0.34,
                        edge_temp=0.95,
                        face_alpha=0.42,
                        edge_alpha=0.96,
                        double_frame=True,
                        subdivide_level=1,
                    )
                    macro_tv.append(tv)
                    macro_tc.append(tc)
                    macro_lv.append(lv)
                    macro_lc.append(lc)

                    # Mount inward-facing live holographic media screen cleanly on each bridge vault!
                    media_screens.append(make_inward_bridge_screen(bx, by, bz, bay_size=0.82))

                    # Recessed microchip-wafer data-tile matrix aligned cleanly inside the bridge bay
                    n_tiles = profile.wafer_cells_per_bay
                    cols_grid = int(math.ceil(math.sqrt(n_tiles)))
                    for t_idx in range(n_tiles):
                        gx = (t_idx % cols_grid) - (cols_grid - 1) * 0.5
                        gy = (t_idx // cols_grid) - (cols_grid - 1) * 0.5
                        step_t = 0.50 / max(1, cols_grid)
                        if bz != 0:
                            tc_pos = center + np.array([gx * step_t, gy * step_t, -bz * 0.16], dtype=np.float32)
                            tc_sz = np.array([step_t * 0.72, step_t * 0.72, 0.08], dtype=np.float32)
                        elif bx != 0:
                            tc_pos = center + np.array([-bx * 0.16, gy * step_t, gx * step_t], dtype=np.float32)
                            tc_sz = np.array([0.08, step_t * 0.72, step_t * 0.72], dtype=np.float32)
                        else:
                            tc_pos = center + np.array([gx * step_t, -by * 0.16, gy * step_t], dtype=np.float32)
                            tc_sz = np.array([step_t * 0.72, 0.08, step_t * 0.72], dtype=np.float32)

                        is_hot = ((bx + by + bz + t_idx) % 4 == 0)
                        if is_hot:
                            tv, tc, lv, lc = make_architectural_bay_cube(
                                tc_pos, tc_sz, 0.88, 1.00, 0.42, 0.90, double_frame=False, subdivide_level=0
                            )
                            cell_tv.append(tv)
                            cell_tc.append(tc)
                            detail_lv.append(lv)
                            detail_lc.append(lc)
                        else:
                            tv, tc, lv, lc = make_architectural_bay_cube(
                                tc_pos, tc_sz, 0.46, 0.84, 0.40, 0.70, double_frame=False, subdivide_level=0
                            )
                            detail_tv.append(tv)
                            detail_tc.append(tc)
                            detail_lv.append(lv)
                            detail_lc.append(lc)

    # 3. Continuous Architectural Atrium Structural Girders & Corridor Perspective Rails
    #    Strong straight golden-amber beams along +-0.52 and +-1.48 give unmistakable
    #    cathedral-like perspective leading straight into infinite depth!
    for r_box, temp_r, alpha_r in ((0.51, 0.96, 0.78), (1.49, 0.78, 0.56)):
        corners = _CUBE_CORNERS * (2.0 * r_box)
        edges = corners[_CUBE_EDGE_IDX].astype(np.float32)
        rail_lv.append(edges)
        rail_lc.append(
            make_rgba(
                jarvis_internal_gradient(np.full(len(edges), temp_r, dtype=np.float32)),
                alpha_r * EDGE_GLOW_INTENSITY,
            )
        )
        # Add each continuous structural girder edge as a clean live data-bus path!
        for e_i in range(0, len(edges), 2):
            bus_paths.append(np.vstack([edges[e_i], edges[e_i + 1]]).astype(np.float32))

    # 24 Axial Corridor Guide-Rails connecting the inner atrium (0.51) straight out to outer frame (1.49)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for axis in (0, 1, 2):
                for s_dir in (-1.0, 1.0):
                    p0 = np.zeros(3, dtype=np.float32)
                    p1 = np.zeros(3, dtype=np.float32)
                    other = [a for a in (0, 1, 2) if a != axis]
                    p0[other[0]] = sx * 0.51
                    p0[other[1]] = sy * 0.51
                    p0[axis] = s_dir * 0.51
                    p1[other[0]] = sx * 0.51
                    p1[other[1]] = sy * 0.51
                    p1[axis] = s_dir * 1.49
                    seg = np.vstack([p0, p1]).astype(np.float32)
                    rail_lv.append(seg)
                    rail_lc.append(
                        make_rgba(
                            jarvis_internal_gradient(np.array([0.96, 0.72], dtype=np.float32)),
                            np.array([0.82 * EDGE_GLOW_INTENSITY, 0.42 * EDGE_GLOW_INTENSITY], dtype=np.float32),
                        )
                    )
                    bus_paths.append(seg)

    # 4. Subtle structured ambient golden data-motes floating strictly inside the corridor bays
    d_pos = rng.uniform(-1.45, 1.45, (profile.dust_points, 3)).astype(np.float32)
    d_max = np.max(np.abs(d_pos), axis=1)
    d_pos = d_pos[d_max > 0.52]
    d_t = np.clip(0.92 - (np.max(np.abs(d_pos), axis=1) / 1.65) * 0.42, 0.35, 0.96)
    d_cols = make_rgba(jarvis_internal_gradient(d_t), (0.20 + 0.24 * d_t) * EDGE_GLOW_INTENSITY)

    solid_layers = [
        InternalVBOLayer(
            name="menger_macro_vaults_glass",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(macro_tv),
            colors=np.vstack(macro_tc),
            blend_mode="alpha",
            depth_write=True,
            keep_in_deep_lod=True,
        ),
        InternalVBOLayer(
            name="menger_detail_subbays_glass",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(detail_tv),
            colors=np.vstack(detail_tc),
            blend_mode="alpha",
            depth_write=False,
            keep_in_deep_lod=False,
        ),
    ]

    glow_layers: List[InternalVBOLayer] = [
        InternalVBOLayer(
            name="menger_energy_cells_glow",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(cell_tv),
            colors=np.vstack(cell_tc),
            blend_mode="additive",
            depth_write=False,
            keep_in_deep_lod=True,
        ),
        InternalVBOLayer(
            name="menger_macro_frames_glow",
            primitive=GL_LINES,
            vertices=np.vstack(macro_lv),
            colors=np.vstack(macro_lc),
            blend_mode="additive",
            line_width=1.40,
            glow_pass=True,
            glow_width=3.30,
            glow_alpha_mult=0.30,
            keep_in_deep_lod=True,
        ),
        InternalVBOLayer(
            name="menger_corridor_rails_glow",
            primitive=GL_LINES,
            vertices=np.vstack(rail_lv),
            colors=np.vstack(rail_lc),
            blend_mode="additive",
            line_width=1.55,
            glow_pass=True,
            glow_width=3.60,
            glow_alpha_mult=0.34,
            keep_in_deep_lod=True,
        ),
        InternalVBOLayer(
            name="menger_detail_edges",
            primitive=GL_LINES,
            vertices=np.vstack(detail_lv),
            colors=np.vstack(detail_lc),
            blend_mode="additive",
            line_width=1.08,
            glow_pass=False,
            keep_in_deep_lod=False,
        ),
        InternalVBOLayer(
            name="menger_ambient_sparks",
            primitive=GL_POINTS,
            vertices=d_pos,
            colors=d_cols,
            blend_mode="additive",
            point_size=1.45,
            keep_in_deep_lod=False,
        ),
    ]

    return JarvisInternalMazeAsset(
        solid_layers=solid_layers,
        glow_layers=glow_layers,
        bus_paths=bus_paths,
        media_screens=media_screens,
    )


# ============================================================================
# 8. LUMINOUS CORRIDOR RAIL DATA TRAFFIC & OPTICAL SCAN FRAME
# ============================================================================


class InternalBusTraffic:
    """Clean luminous golden data-packets racing along the straight architectural corridor rails."""

    def __init__(self, bus_paths: List[np.ndarray], count: int, seed: int = 202) -> None:
        self.paths = bus_paths
        self.count = max(8, int(count))
        self.rng = np.random.default_rng(seed)

        self.idx = self.rng.integers(0, len(bus_paths), size=self.count)
        self.prog = self.rng.uniform(0.0, 1.0, size=self.count).astype(np.float32)
        self.spd = self.rng.uniform(0.30, 0.85, size=self.count).astype(np.float32)

        self.verts = np.zeros((self.count * 2, 3), dtype=np.float32)
        self.cols = np.zeros((self.count * 2, 4), dtype=np.float32)

    def update(self, dt: float, phys: BehaviorPhysics, voice_energy: float) -> None:
        tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
        head_rgb = np.clip(GOLD_PALETTE["incandescent"] * tone, 0.0, 1.0)
        tail_rgb = np.clip(GOLD_PALETTE["stark_orange"] * tone, 0.0, 1.0)

        speed_mult = phys.pulse_speed * (1.0 + 0.45 * voice_energy)
        self.prog = (self.prog + self.spd * dt * speed_mult) % 1.0
        for i in range(self.count):
            p0, p1 = self.paths[int(self.idx[i])]
            th = float(self.prog[i])
            tt = max(0.0, th - 0.16)
            self.verts[i * 2] = p0 * (1.0 - th) + p1 * th
            self.verts[i * 2 + 1] = p0 * (1.0 - tt) + p1 * tt

        glow_cap = EDGE_GLOW_INTENSITY * (0.95 + 0.35 * voice_energy)
        self.cols[0::2, :3] = head_rgb
        self.cols[0::2, 3] = clamp(0.96 * phys.pulse_intensity * glow_cap, 0.0, 0.98)
        self.cols[1::2, :3] = tail_rgb
        self.cols[1::2, 3] = clamp(0.24 * phys.pulse_intensity * glow_cap, 0.0, 0.50)

    def draw(self, alpha_scale: float = 1.0) -> None:
        if alpha_scale <= 0.05:
            return
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glDepthMask(GL_FALSE)
        cols = self.cols if alpha_scale >= 0.98 else self.cols.copy()
        if alpha_scale < 0.98:
            cols[:, 3] *= float(alpha_scale)
        glVertexPointer(3, GL_FLOAT, 0, self.verts)
        glColorPointer(4, GL_FLOAT, 0, cols)
        glLineWidth(2.3)
        glDrawArrays(GL_LINES, 0, self.count * 2)


def draw_internal_scan_plane(t: float, phys: BehaviorPhysics) -> None:
    if phys.scan_amp < 0.05:
        return
    y = math.sin(t * phys.scan_speed) * 1.45
    s = 1.48 * phys.cube_expand
    v = np.array(
        [
            [-s, y, -s], [s, y, -s],
            [s, y, -s], [s, y, s],
            [s, y, s], [-s, y, s],
            [-s, y, s], [-s, y, -s],
        ],
        dtype=np.float32,
    )
    tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
    rgb = np.clip(GOLD_PALETTE["solar_gold"] * tone, 0.0, 1.0)
    cols = make_rgba(np.tile(rgb, (8, 1)), clamp(0.68 * phys.scan_amp * EDGE_GLOW_INTENSITY, 0.0, 0.78))
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glDepthMask(GL_FALSE)
    glVertexPointer(3, GL_FLOAT, 0, v)
    glColorPointer(4, GL_FLOAT, 0, cols)
    glLineWidth(2.0)
    glDrawArrays(GL_LINES, 0, 8)


# ============================================================================
# 9. DUAL-CHANNEL LIVE STATE HUB (JSON FILE + LOCAL UDP SOCKET)
# ============================================================================


class LiveJarvisStateHub:
    def __init__(self, state_path: str = STATE_FILE, udp_port: int = UDP_PORT) -> None:
        self.state_path = state_path
        self.udp_port = udp_port
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self.signature = JarvisStateSignature()
        self.transcript = "J.A.R.V.I.S. INTERNAL — MENGER QUANTUM VAULT"
        self.audio_level: Optional[float] = None
        self.cpu_usage: float = 0.0
        self.udp_active: bool = False
        self._pending_media: Optional[Dict[str, Any]] = None

    def apply_payload(self, payload: Dict[str, Any]) -> None:
        sig, txt, audio, media_cmd = resolve_event_payload(payload)
        with self._lock:
            self.signature = sig
            if txt is not None:
                self.transcript = txt
            self.audio_level = audio
            if media_cmd:
                self._pending_media = media_cmd

    def set_signature(self, sig: JarvisStateSignature, transcript: Optional[str] = None) -> None:
        with self._lock:
            self.signature = sig
            self.audio_level = None
            if transcript is not None:
                self.transcript = transcript

    def snapshot(self) -> Tuple[JarvisStateSignature, str, Optional[float], float, Optional[Dict[str, Any]]]:
        with self._lock:
            m = self._pending_media
            self._pending_media = None
            return self.signature, self.transcript, self.audio_level, self.cpu_usage, m

    def start(self) -> None:
        if not os.path.exists(self.state_path):
            try:
                with open(self.state_path, "w", encoding="utf-8") as f:
                    json.dump(
                        {
                            "event": "idle",
                            "text": self.transcript,
                            "mode": "idle",
                            "domain": "core",
                            "pattern": "harmonic",
                            "intensity": 2,
                            "tone": "stark_gold",
                            "media_type": "telemetry",
                            "media_source": "",
                            "media_text": "",
                            "media_tint": "amber",
                        },
                        f,
                        indent=2,
                    )
            except OSError:
                pass
        threading.Thread(target=self._watch_file_and_cpu, daemon=True).start()
        threading.Thread(target=self._listen_udp, daemon=True).start()

    def stop(self) -> None:
        self._stop.set()

    def _watch_file_and_cpu(self) -> None:
        last_mod = 0.0
        last_cpu = 0.0
        while not self._stop.is_set():
            now = time.monotonic()
            if now - last_cpu >= 0.5:
                last_cpu = now
                try:
                    cpu = float(psutil.cpu_percent(interval=None))
                    with self._lock:
                        self.cpu_usage = cpu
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
                            self.apply_payload(data)
            except Exception:
                pass
            time.sleep(0.06)

    def _listen_udp(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((UDP_HOST, self.udp_port))
            sock.settimeout(0.25)
            self.udp_active = True
            while not self._stop.is_set():
                try:
                    raw, _ = sock.recvfrom(8192)
                    data = json.loads(raw.decode("utf-8"))
                    if isinstance(data, dict):
                        self.apply_payload(data)
                except socket.timeout:
                    continue
                except Exception:
                    continue
        except OSError:
            self.udp_active = False
        finally:
            try:
                sock.close()
            except Exception:
                pass


# ============================================================================
# 10. STARK HUD OVERLAY
# ============================================================================


class StarkHUDOverlay:
    def __init__(self) -> None:
        self.font_title = pygame.font.SysFont("consolas,dejavusansmono,monospace", 18, bold=True)
        self.font_body = pygame.font.SysFont("consolas,dejavusansmono,monospace", 13)
        self.font_small = pygame.font.SysFont("consolas,dejavusansmono,monospace", 11)
        self._tex_id: Optional[int] = None
        self._tex_w = 0
        self._tex_h = 0
        self._last_key = ""

    def release(self) -> None:
        if self._tex_id is not None:
            try:
                glDeleteTextures([self._tex_id])
            except Exception:
                pass
            self._tex_id = None

    def _rebuild(
        self,
        sig: JarvisStateSignature,
        transcript: str,
        cpu: float,
        fps: float,
        quality: str,
        auto_orbit: bool,
        zoom_log: float,
        base_octave: int,
        media_mode: str,
    ) -> None:
        w, h = 680, 148
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        gold_hi = (255, 232, 156, 236)
        gold_mid = (248, 168, 42, 218)
        gold_dim = (198, 120, 26, 170)

        pygame.draw.line(surf, gold_mid, (8, 8), (34, 8), 2)
        pygame.draw.line(surf, gold_mid, (8, 8), (8, 34), 2)
        pygame.draw.line(surf, gold_dim, (18, 38), (w - 18, 38), 1)

        title = f"J.A.R.V.I.S. INTERNAL  //  STATE #{sig.state_id:05d} / {TOTAL_COMPOSITIONAL_STATES:,}"
        surf.blit(self.font_title.render(title, True, gold_hi), (20, 13))

        row1 = f"MODE: {sig.mode.upper():<11} | CUBE MEDIA: {media_mode.upper():<9} | PATTERN: {sig.pattern.upper()}"
        surf.blit(self.font_body.render(row1, True, gold_mid), (20, 46))

        depth_str = format_zoom_scale(zoom_log)
        row2 = (
            f"SCALE: {depth_str} (OCT {base_octave:+d}) | "
            f"CPU: {cpu:4.1f}% | FPS: {fps:4.1f} | {quality}"
        )
        surf.blit(self.font_body.render(row2, True, gold_mid), (20, 68))

        txt = (transcript[:74] + "...") if len(transcript) > 77 else transcript
        surf.blit(self.font_body.render(f"> {txt}", True, gold_hi), (20, 92))

        orb = "ON" if auto_orbit else "OFF"
        hint = f"[Scroll/W/S] Infinite Zoom  [M] Cube Media  [C] Tint  [I] Load Img  [Q] {quality}  [Space] Orbit:{orb}"
        surf.blit(self.font_small.render(hint, True, gold_dim), (20, 122))

        raw = pygame.image.tostring(surf, "RGBA", True)
        if self._tex_id is None:
            self._tex_id = int(glGenTextures(1))
        glBindTexture(GL_TEXTURE_2D, self._tex_id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, raw)
        glBindTexture(GL_TEXTURE_2D, 0)
        self._tex_w, self._tex_h = w, h

    def draw(
        self,
        win_w: int,
        win_h: int,
        sig: JarvisStateSignature,
        transcript: str,
        cpu: float,
        fps: float,
        quality: str,
        auto_orbit: bool,
        zoom_log: float,
        base_octave: int,
        media_mode: str,
    ) -> None:
        key = f"{sig.state_id}|{transcript}|{int(cpu)}|{int(fps)}|{quality}|{auto_orbit}|{format_zoom_scale(zoom_log)}|{base_octave}|{media_mode}"
        if key != self._last_key or self._tex_id is None:
            self._last_key = key
            self._rebuild(sig, transcript, cpu, fps, quality, auto_orbit, zoom_log, base_octave, media_mode)
        if self._tex_id is None:
            return

        glDisable(GL_FOG)
        glDisable(GL_DEPTH_TEST)
        glDepthMask(GL_FALSE)

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, win_w, 0, win_h, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_COLOR_ARRAY)
        glEnable(GL_TEXTURE_2D)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBindTexture(GL_TEXTURE_2D, self._tex_id)
        glColor4f(1.0, 1.0, 1.0, 1.0)

        x0, y0 = 18, win_h - self._tex_h - 16
        x1, y1 = x0 + self._tex_w, y0 + self._tex_h
        glBegin(GL_QUADS)
        glTexCoord2f(0.0, 0.0)
        glVertex2f(x0, y0)
        glTexCoord2f(1.0, 0.0)
        glVertex2f(x1, y0)
        glTexCoord2f(1.0, 1.0)
        glVertex2f(x1, y1)
        glTexCoord2f(0.0, 1.0)
        glVertex2f(x0, y1)
        glEnd()

        glBindTexture(GL_TEXTURE_2D, 0)
        glDisable(GL_TEXTURE_2D)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_FOG)


# ============================================================================
# 11. MAIN STRUCTURED MENGER-FRACTAL J.A.R.V.I.S. INTERNAL ENGINE
# ============================================================================

QUICK_MODE_KEYS: Dict[int, Tuple[str, str, str, int, str]] = {
    K_1: ("idle", "core", "harmonic", 2, "J.A.R.V.I.S. INTERNAL — MENGER QUANTUM VAULT"),
    K_2: ("speaking", "audio", "aperture_pulse", 5, "AT YOUR SERVICE, SIR. INTERNAL MATRIX NOMINAL."),
    K_3: ("listening", "audio", "equatorial_sweep", 4, "LISTENING — ROUTING SIGNAL INTO MEMORY VAULTS..."),
    K_4: ("thinking", "quantum", "helix_cascade", 5, "SYNTHESIZING PARALLEL QUANTUM CUBE MATRIX..."),
    K_5: ("scanning", "vision", "polar_scan", 5, "SWEEPING INTERNAL MEMORY SECTORS..."),
    K_6: ("analyzing", "telemetry", "gyro_lock", 5, "INSPECTING ARCHITECTURAL LOGIC CORRIDORS..."),
    K_7: ("calculating", "reactor", "core_focus", 6, "CORE COHERENCE AT 100%."),
    K_8: ("diagnostics", "armor", "ripple_wave", 5, "INTERNAL DIAGNOSTICS: ALL DATA BLOCKS INTEGRAL."),
    K_9: ("defense", "security", "radial_burst", 7, "INTERNAL FIREWALL ACTIVE — LOCKING VAULT SECTORS."),
    K_0: ("hibernating", "core", "core_focus", 0, "LOW-POWER INTERNAL STANDBY."),
}


class JarvisInfiniteInternalEngine:
    def __init__(self, initial_quality: str = "MEDIUM") -> None:
        self.width = WINDOW_WIDTH
        self.height = WINDOW_HEIGHT
        self.fullscreen = False
        self.quality_idx = QUALITY_ORDER.index(initial_quality) if initial_quality in QUALITY_ORDER else 1

        self.show_hud = True
        self.auto_orbit = True

        self.zoom_log = 0.0
        self.zoom_log_target = 0.0
        self.cam_rot_x = 18.0
        self.cam_rot_y = 28.0
        self.cam_vel_x = 0.0
        self.cam_vel_y = 0.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.pan_x_target = 0.0
        self.pan_y_target = 0.0
        self.left_down = False
        self.right_down = False

        self.hub = LiveJarvisStateHub(STATE_FILE, UDP_PORT)
        self.physics = BehaviorPhysics()
        self.media = CubeMediaDisplayManager(tex_size=256)

        self.asset: Optional[JarvisInternalMazeAsset] = None
        self.traffic: Optional[InternalBusTraffic] = None
        self.hud: Optional[StarkHUDOverlay] = None

    def _setup_gl(self) -> None:
        glViewport(0, 0, self.width, self.height)
        glEnable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LINE_SMOOTH)
        glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)
        glEnable(GL_POINT_SMOOTH)
        glHint(GL_POINT_SMOOTH_HINT, GL_NICEST)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)

        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_EXP2)
        glFogfv(GL_FOG_COLOR, (0.015, 0.006, 0.002, 1.0))
        glFogf(GL_FOG_DENSITY, 0.058)
        glHint(GL_FOG_HINT, GL_NICEST)

    def _load_quality(self, quality_name: str) -> None:
        if self.asset is not None:
            for layer in self.asset.solid_layers + self.asset.glow_layers:
                layer.release_vbo()

        profile = QUALITY_PROFILES[quality_name]
        print(f"[J.A.R.V.I.S. INTERNAL] Building Structured Menger Quantum Vault ({profile.name})...")
        self.asset = build_structured_menger_vault(profile)
        for layer in self.asset.solid_layers + self.asset.glow_layers:
            layer.upload_vbo()

        self.traffic = InternalBusTraffic(self.asset.bus_paths, count=profile.pulse_count)
        all_layers = self.asset.solid_layers + self.asset.glow_layers
        total_v = sum(l.vertex_count for l in all_layers)
        print(
            f"[J.A.R.V.I.S. INTERNAL] Online: {len(all_layers)} locked architectural layers, "
            f"{total_v:,} GPU verts/octave, {len(self.asset.media_screens)} corridor screens/octave."
        )

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        flags = DOUBLEBUF | OPENGL | (FULLSCREEN if self.fullscreen else RESIZABLE)
        if self.fullscreen:
            info = pygame.display.Info()
            self.width, self.height = info.current_w, info.current_h
        else:
            self.width, self.height = WINDOW_WIDTH, WINDOW_HEIGHT
        pygame.display.set_mode((self.width, self.height), flags)
        self._setup_gl()
        self.media._tex_id = None
        self.media.init_gl()
        if self.hud is not None:
            self.hud._tex_id = None
        if self.asset is not None:
            for layer in self.asset.solid_layers + self.asset.glow_layers:
                layer.vbo_pos = None
                layer.vbo_col = None
                layer.vbo_glow_col = None
                layer.upload_vbo()

    def _handle_events(self) -> bool:
        for ev in pygame.event.get():
            if ev.type == QUIT:
                return False
            if ev.type == VIDEORESIZE and not self.fullscreen:
                self.width, self.height = max(320, ev.w), max(240, ev.h)
                glViewport(0, 0, self.width, self.height)
            elif ev.type == KEYDOWN:
                if ev.key == K_ESCAPE:
                    return False
                elif ev.key in QUICK_MODE_KEYS:
                    m, d, p, inten, txt = QUICK_MODE_KEYS[ev.key]
                    cur_sig, _, _, _, _ = self.hub.snapshot()
                    self.hub.set_signature(
                        JarvisStateSignature(mode=m, domain=d, pattern=p, intensity=inten, tone=cur_sig.tone, raw_event=m),
                        txt,
                    )
                elif ev.key == K_m:
                    idx = (MEDIA_MODES.index(self.media.mode) + 1) % len(MEDIA_MODES)
                    self.media.set_media(mode=MEDIA_MODES[idx])
                elif ev.key == K_c:
                    self.media.set_media(tint_amber=not self.media.tint_amber)
                elif ev.key == K_i:
                    found = self.media.auto_load_local_image()
                    if found:
                        cur_sig, _, _, _, _ = self.hub.snapshot()
                        self.hub.set_signature(cur_sig, f"PROJECTING IMAGE ON CUBES: {found}")
                elif ev.key == K_n:
                    cur_sig, _, _, _, _ = self.hub.snapshot()
                    nxt = JarvisStateSignature.from_state_id(cur_sig.state_id + 1)
                    self.hub.set_signature(nxt, f"STATE #{nxt.state_id:05d}: {nxt.mode.upper()} / {nxt.domain.upper()}")
                elif ev.key == K_b:
                    cur_sig, _, _, _, _ = self.hub.snapshot()
                    prv = JarvisStateSignature.from_state_id(cur_sig.state_id - 1)
                    self.hub.set_signature(prv, f"STATE #{prv.state_id:05d}: {prv.mode.upper()} / {prv.domain.upper()}")
                elif ev.key == K_g:
                    rid = random.randint(0, TOTAL_COMPOSITIONAL_STATES - 1)
                    rsig = JarvisStateSignature.from_state_id(rid)
                    self.hub.set_signature(rsig, f"STATE #{rsig.state_id:05d}: {rsig.mode.upper()} / {rsig.domain.upper()}")
                elif ev.key == K_p:
                    cur_sig, txt, _, _, _ = self.hub.snapshot()
                    p_idx = (CHOREOGRAPHY_PATTERNS.index(cur_sig.pattern) + 1) % len(CHOREOGRAPHY_PATTERNS)
                    self.hub.set_signature(
                        JarvisStateSignature(
                            mode=cur_sig.mode,
                            domain=cur_sig.domain,
                            pattern=CHOREOGRAPHY_PATTERNS[p_idx],
                            intensity=cur_sig.intensity,
                            tone=cur_sig.tone,
                            raw_event=cur_sig.raw_event,
                        ),
                        txt,
                    )
                elif ev.key in (K_LEFTBRACKET, K_RIGHTBRACKET):
                    cur_sig, txt, _, _, _ = self.hub.snapshot()
                    delta = -1 if ev.key == K_LEFTBRACKET else 1
                    self.hub.set_signature(
                        JarvisStateSignature(
                            mode=cur_sig.mode,
                            domain=cur_sig.domain,
                            pattern=cur_sig.pattern,
                            intensity=int(clamp(cur_sig.intensity + delta, 0, INTENSITY_LEVELS - 1)),
                            tone=cur_sig.tone,
                            raw_event=cur_sig.raw_event,
                        ),
                        txt,
                    )
                elif ev.key == K_t:
                    cur_sig, txt, _, _, _ = self.hub.snapshot()
                    t_idx = (TONE_NAMES.index(cur_sig.tone) + 1) % len(TONE_NAMES)
                    self.hub.set_signature(
                        JarvisStateSignature(
                            mode=cur_sig.mode,
                            domain=cur_sig.domain,
                            pattern=cur_sig.pattern,
                            intensity=cur_sig.intensity,
                            tone=TONE_NAMES[t_idx],
                            raw_event=cur_sig.raw_event,
                        ),
                        txt,
                    )
                elif ev.key == K_SPACE:
                    self.auto_orbit = not self.auto_orbit
                elif ev.key == K_h:
                    self.show_hud = not self.show_hud
                elif ev.key == K_r:
                    self.zoom_log_target = 0.0
                    self.cam_rot_x = 18.0
                    self.cam_rot_y = 28.0
                    self.cam_vel_x = 0.0
                    self.cam_vel_y = 0.0
                    self.pan_x_target = 0.0
                    self.pan_y_target = 0.0
                elif ev.key == K_q:
                    self.quality_idx = (self.quality_idx + 1) % len(QUALITY_ORDER)
                    self._load_quality(QUALITY_ORDER[self.quality_idx])
                elif ev.key in (K_f, K_F11):
                    self._toggle_fullscreen()
            elif MOUSEWHEEL_EVENT is not None and ev.type == MOUSEWHEEL_EVENT:
                self.zoom_log_target -= float(ev.y) * 0.20
            elif ev.type == MOUSEBUTTONDOWN:
                if ev.button == 1:
                    self.left_down = True
                elif ev.button == 3:
                    self.right_down = True
                elif MOUSEWHEEL_EVENT is None and ev.button == 4:
                    self.zoom_log_target -= 0.20
                elif MOUSEWHEEL_EVENT is None and ev.button == 5:
                    self.zoom_log_target += 0.20
            elif ev.type == MOUSEBUTTONUP:
                if ev.button == 1:
                    self.left_down = False
                elif ev.button == 3:
                    self.right_down = False
            elif ev.type == MOUSEMOTION:
                if self.left_down:
                    self.cam_vel_x = ev.rel[1] * 0.34
                    self.cam_vel_y = ev.rel[0] * 0.34
                    self.cam_rot_x = clamp(self.cam_rot_x + self.cam_vel_x, -85.0, 85.0)
                    self.cam_rot_y += self.cam_vel_y
                elif self.right_down:
                    self.pan_x_target += ev.rel[0] * 0.012
                    self.pan_y_target -= ev.rel[1] * 0.012
        return True

    def _render_menger_octave(
        self,
        oct_slice: InfiniteOctaveSlice,
        breath: float,
        sim_time: float,
        allow_dual_pass: bool,
    ) -> None:
        """Render one structurally locked 3x3x3 Menger architectural octave (zero chaotic drift)."""
        assert self.asset is not None and self.traffic is not None

        glPushMatrix()
        ripple = math.sin(sim_time * 3.4 - oct_slice.octave_index * 1.1) * 0.012 * self.physics.ripple_amp
        s = oct_slice.scale * (self.physics.cube_expand + breath + ripple)
        glScalef(s, s, s)

        deep_lod = oct_slice.is_deep_inner_lod

        # Pass 1: Dark obsidian-amber solid architectural glass vaults
        for layer in self.asset.solid_layers:
            if deep_lod and not layer.keep_in_deep_lod:
                continue
            layer.draw(alpha_scale=oct_slice.alpha_weight, allow_dual_pass=False)

        # Pass 2: Inward-facing corridor holographic media screens
        if not deep_lod and self.media.mode != "off":
            self.media.draw_screens(self.asset.media_screens, alpha_scale=oct_slice.alpha_weight)

        # Pass 3: Luminous golden-amber girders, frames, glowing energy cells & sparks
        for layer in self.asset.glow_layers:
            if deep_lod and not layer.keep_in_deep_lod:
                continue
            layer.draw(alpha_scale=oct_slice.alpha_weight, allow_dual_pass=(allow_dual_pass and not deep_lod))

        # Pass 4: Live glowing data-packets racing cleanly along straight architectural rails
        if not deep_lod and oct_slice.alpha_weight > 0.25:
            self.traffic.draw(alpha_scale=oct_slice.alpha_weight)

        glPopMatrix()

    def run(self) -> None:
        pygame.init()
        pygame.font.init()
        pygame.display.set_mode((self.width, self.height), DOUBLEBUF | OPENGL | RESIZABLE)
        pygame.display.set_caption("J.A.R.V.I.S. INTERNAL — Structured Menger Quantum Vault")

        self._setup_gl()
        self.media.init_gl()
        self.hud = StarkHUDOverlay()
        self._load_quality(QUALITY_ORDER[self.quality_idx])
        self.hub.start()

        clock = pygame.time.Clock()
        sim_time = 0.0
        print(f"[J.A.R.V.I.S. INTERNAL] Ready ({TOTAL_COMPOSITIONAL_STATES:,} states, structured Menger vault active).")

        try:
            running = True
            while running:
                dt = min(clock.tick(TARGET_FPS) / 1000.0, 0.05)
                sim_time += dt

                running = self._handle_events()
                if not running:
                    break

                keys = pygame.key.get_pressed()
                pan_spd = 2.0 * dt
                if keys[K_LEFT]:
                    self.pan_x_target += pan_spd
                if keys[K_RIGHT]:
                    self.pan_x_target -= pan_spd
                if keys[K_UP]:
                    self.pan_y_target -= pan_spd
                if keys[K_DOWN]:
                    self.pan_y_target += pan_spd
                if keys[K_w]:
                    self.zoom_log_target -= 1.05 * dt
                if keys[K_s]:
                    self.zoom_log_target += 1.05 * dt

                cam_k = 1.0 - math.exp(-8.5 * dt)
                self.zoom_log = lerp(self.zoom_log, self.zoom_log_target, cam_k)
                self.pan_x = lerp(self.pan_x, self.pan_x_target, cam_k)
                self.pan_y = lerp(self.pan_y, self.pan_y_target, cam_k)

                if not self.left_down:
                    self.cam_rot_x = clamp(self.cam_rot_x + self.cam_vel_x, -85.0, 85.0)
                    self.cam_rot_y += self.cam_vel_y
                    damp = math.exp(-5.5 * dt)
                    self.cam_vel_x *= damp
                    self.cam_vel_y *= damp
                    if self.auto_orbit:
                        self.cam_rot_y += 3.6 * dt

                sig, transcript, ext_audio, cpu_pct, media_cmd = self.hub.snapshot()
                if media_cmd:
                    self.media.set_media(
                        mode=media_cmd.get("mode"),
                        source=media_cmd.get("source"),
                        text=media_cmd.get("text"),
                        tint_amber=media_cmd.get("tint_amber"),
                    )

                target_phys = synthesize_behavior_physics(sig)
                blend_behavior(self.physics, target_phys, dt)

                if ext_audio is not None:
                    voice_energy = ext_audio
                elif sig.mode == "speaking":
                    cadence = 0.50 + 0.34 * math.sin(sim_time * 9.8) + 0.16 * math.sin(sim_time * 22.0)
                    voice_energy = clamp(self.physics.voice_amp * cadence, 0.0, 1.0)
                else:
                    voice_energy = self.physics.voice_amp * (0.65 + 0.35 * math.sin(sim_time * 3.8))

                breath = math.sin(sim_time * self.physics.breath_freq) * self.physics.breath_amp

                assert self.asset is not None and self.traffic is not None
                profile = QUALITY_PROFILES[QUALITY_ORDER[self.quality_idx]]
                self.traffic.update(dt, self.physics, voice_energy)
                self.media.update(sim_time, sig, transcript, cpu_pct, voice_energy)

                local_cam_z, w_pan_x, w_pan_y, base_oct, oct_slices = compute_infinite_zoom_octaves(
                    self.zoom_log,
                    self.pan_x,
                    self.pan_y,
                    octave_range=profile.octave_range,
                )

                glDepthMask(GL_TRUE)
                glClearColor(0.015, 0.006, 0.002, 1.0)
                glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

                glMatrixMode(GL_PROJECTION)
                glLoadIdentity()
                gluPerspective(62.0, self.width / max(1, self.height), 0.015, 75.0)

                glMatrixMode(GL_MODELVIEW)
                glLoadIdentity()
                glTranslatef(w_pan_x * 0.25, w_pan_y * 0.25, local_cam_z)
                glRotatef(self.cam_rot_x + self.physics.tilt_x, 1.0, 0.0, 0.0)
                glRotatef(self.cam_rot_y, 0.0, 1.0, 0.0)
                glRotatef(self.physics.tilt_z, 0.0, 0.0, 1.0)

                for oct_slice in reversed(oct_slices):
                    self._render_menger_octave(oct_slice, breath, sim_time, profile.dual_pass_glow)

                draw_internal_scan_plane(sim_time, self.physics)

                if self.show_hud and self.hud is not None:
                    self.hud.draw(
                        self.width,
                        self.height,
                        sig,
                        transcript,
                        cpu_pct,
                        clock.get_fps(),
                        profile.name,
                        self.auto_orbit,
                        self.zoom_log,
                        base_oct,
                        self.media.mode,
                    )

                pygame.display.flip()
        finally:
            self.hub.stop()
            self.media.release()
            if self.asset is not None:
                for layer in self.asset.solid_layers + self.asset.glow_layers:
                    layer.release_vbo()
            if self.hud is not None:
                self.hud.release()
            pygame.quit()


def main() -> None:
    initial_quality = "MEDIUM"
    if len(sys.argv) > 1 and sys.argv[1].upper() in QUALITY_PROFILES:
        initial_quality = sys.argv[1].upper()
    JarvisInfiniteInternalEngine(initial_quality=initial_quality).run()


if __name__ == "__main__":
    main()