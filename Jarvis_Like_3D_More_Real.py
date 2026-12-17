#!/usr/bin/env python3
"""
J.A.R.V.I.S. 3D — v1.0
----------------------
Real-time OpenGL spherical hologram engine driven by `jarvis_state.json`
(or UDP 127.0.0.1:50555), live PC hardware telemetry (`psutil`), and
mouse camera controls (Left-Drag rotate, Right/Middle-Drag pan, Scroll zoom).

Requirements:
    pip install pygame PyOpenGL numpy psutil
"""

from __future__ import annotations

import ctypes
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
    GL_FLOAT,
    GL_LINE_SMOOTH,
    GL_LINE_SMOOTH_HINT,
    GL_LINES,
    GL_LINE_STRIP,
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
    glDisable,
    glDisableClientState,
    glDrawArrays,
    glEnable,
    glEnableClientState,
    glEnd,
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

MOUSEWHEEL_EVENT = getattr(pygame, "MOUSEWHEEL", None)

# Glow level presets: (bloom_strength_multiplier, enable_dual_pass_line_halo)
GLOW_LEVEL_PRESETS: Dict[str, Tuple[float, bool]] = {
    "OFF": (0.0, False),
    "LOW": (0.20, False),
    "MEDIUM": (0.42, True),
    "HIGH": (0.72, True),
    "ULTRA": (1.10, True),
}

GLOW_THICKNESS_PRESETS: Dict[str, float] = {
    "THIN": 0.40,
    "LOW": 0.45,
    "MEDIUM": 0.68,
    "NORMAL": 0.68,
    "HIGH": 1.10,
    "THICK": 1.35,
    "ULTRA": 1.85,
}


# ============================================================================
# 1. CONFIGURATION, EXACT MOVIE FIERY ORANGE-GOLD PALETTE & 5 VFX TIERS
# ============================================================================

DEFAULT_WINDOW_SCALE = 0.85
MIN_WINDOW_WIDTH = 320
MIN_WINDOW_HEIGHT = 240
TARGET_FPS = 60
STATE_FILE = "jarvis_state.json"
CATALOG_FILE = "jarvis_events_catalog.json"
UDP_HOST = "127.0.0.1"
UDP_PORT = 50555

MIN_ZOOM_DIST = 0.06
MAX_ZOOM_DIST = 38.0
DEFAULT_ZOOM_DIST = 7.6

# Exact 4K *Age of Ultron* J.A.R.V.I.S. palette sampled from lab & Ultron-awakening frames:
# Rich fiery Stark orange dominant, crisp solar-gold highlights, tiny white-gold hot-spots
GOLD_PALETTE = {
    "white_gold": np.array([1.00, 0.96, 0.78], dtype=np.float32),
    "solar_gold": np.array([1.00, 0.74, 0.16], dtype=np.float32),
    "stark_orange": np.array([1.00, 0.44, 0.02], dtype=np.float32),
    "deep_amber": np.array([0.88, 0.25, 0.008], dtype=np.float32),
    "copper_glow": np.array([0.52, 0.12, 0.004], dtype=np.float32),
}

THERMAL_TONES: Dict[str, Tuple[float, float, float]] = {
    "stark_orange": (1.00, 0.94, 0.85),
    "fiery_amber": (1.00, 0.80, 0.58),
    "solar_gold": (1.00, 1.06, 1.12),
    "white_gold": (1.00, 1.12, 1.32),
    "deep_copper": (0.98, 0.70, 0.42),
}
TONE_NAMES = list(THERMAL_TONES.keys())


@dataclass(frozen=True)
class QualityProfile:
    name: str
    density: float
    dual_pass_glow: bool
    ring_segments: int
    core_blocks: int
    matrix_bars: int
    hairline_rings: int
    crest_arcs: int
    barcode_rings: int
    streak_count: int
    spark_points: int
    glint_nodes: int
    pulse_count: int
    surge_count: int
    eq_bars: int


QUALITY_PROFILES: Dict[str, QualityProfile] = {
    "LOW": QualityProfile(
        name="LOW",
        density=0.55,
        dual_pass_glow=False,
        ring_segments=64,
        core_blocks=42,
        matrix_bars=680,
        hairline_rings=24,
        crest_arcs=10,
        barcode_rings=10,
        streak_count=160,
        spark_points=3200,
        glint_nodes=56,
        pulse_count=72,
        surge_count=12,
        eq_bars=72,
    ),
    "MEDIUM": QualityProfile(
        name="MEDIUM",
        density=0.85,
        dual_pass_glow=True,
        ring_segments=96,
        core_blocks=68,
        matrix_bars=1250,
        hairline_rings=38,
        crest_arcs=16,
        barcode_rings=16,
        streak_count=280,
        spark_points=6500,
        glint_nodes=96,
        pulse_count=120,
        surge_count=20,
        eq_bars=108,
    ),
    "HIGH": QualityProfile(
        name="HIGH",
        density=1.15,
        dual_pass_glow=True,
        ring_segments=120,
        core_blocks=96,
        matrix_bars=1950,
        hairline_rings=54,
        crest_arcs=22,
        barcode_rings=22,
        streak_count=420,
        spark_points=10800,
        glint_nodes=144,
        pulse_count=176,
        surge_count=28,
        eq_bars=144,
    ),
    "ULTRA": QualityProfile(
        name="ULTRA",
        density=1.45,
        dual_pass_glow=True,
        ring_segments=144,
        core_blocks=128,
        matrix_bars=2800,
        hairline_rings=72,
        crest_arcs=30,
        barcode_rings=28,
        streak_count=580,
        spark_points=16000,
        glint_nodes=196,
        pulse_count=240,
        surge_count=38,
        eq_bars=180,
    ),
    "CINEMA": QualityProfile(
        name="CINEMA",
        density=1.80,
        dual_pass_glow=True,
        ring_segments=168,
        core_blocks=168,
        matrix_bars=3900,
        hairline_rings=92,
        crest_arcs=38,
        barcode_rings=34,
        streak_count=780,
        spark_points=23000,
        glint_nodes=260,
        pulse_count=320,
        surge_count=50,
        eq_bars=216,
    ),
}
QUALITY_ORDER = ["LOW", "MEDIUM", "HIGH", "ULTRA", "CINEMA"]


# ============================================================================
# 2. MATH, FIERY STARK ORANGE GRADIENT & MOVIE GEOMETRY PRIMITIVES
# ============================================================================


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def next_pow2(n: int) -> int:
    p = 1
    while p < n:
        p <<= 1
    return p


def lerp_rgb(c0: np.ndarray, c1: np.ndarray, t: np.ndarray) -> np.ndarray:
    tc = np.clip(t, 0.0, 1.0).astype(np.float32)[:, np.newaxis]
    return (c0[np.newaxis, :] * (1.0 - tc) + c1[np.newaxis, :] * tc).astype(np.float32)


def jarvis_gold_gradient(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0.0, 1.0).astype(np.float32)
    out = np.empty((len(t), 3), dtype=np.float32)
    m1 = t < 0.25
    m2 = (t >= 0.25) & (t < 0.60)
    m3 = (t >= 0.60) & (t < 0.88)
    m4 = t >= 0.88
    if np.any(m1):
        out[m1] = lerp_rgb(GOLD_PALETTE["copper_glow"], GOLD_PALETTE["deep_amber"], t[m1] / 0.25)
    if np.any(m2):
        out[m2] = lerp_rgb(GOLD_PALETTE["deep_amber"], GOLD_PALETTE["stark_orange"], (t[m2] - 0.25) / 0.35)
    if np.any(m3):
        out[m3] = lerp_rgb(GOLD_PALETTE["stark_orange"], GOLD_PALETTE["solar_gold"], (t[m3] - 0.60) / 0.28)
    if np.any(m4):
        out[m4] = lerp_rgb(GOLD_PALETTE["solar_gold"], GOLD_PALETTE["white_gold"], (t[m4] - 0.88) / 0.12)
    return out


def make_rgba(rgb: np.ndarray, alpha: np.ndarray | float) -> np.ndarray:
    n = len(rgb)
    if np.isscalar(alpha):
        a = np.full((n, 1), float(alpha), dtype=np.float32)
    else:
        a = np.asarray(alpha, dtype=np.float32).reshape(n, 1)
    return np.hstack((rgb.astype(np.float32), np.clip(a, 0.0, 1.0))).astype(np.float32)


def rot_matrix_xyz(rx_deg: float, ry_deg: float, rz_deg: float) -> np.ndarray:
    rx, ry, rz = map(math.radians, (rx_deg, ry_deg, rz_deg))
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float32)
    return (mz @ my @ mx).astype(np.float32)


_CUBE_CORNERS = np.array(
    [
        [-0.5, -0.5, -0.5], [+0.5, -0.5, -0.5], [+0.5, +0.5, -0.5], [-0.5, +0.5, -0.5],
        [-0.5, -0.5, +0.5], [+0.5, -0.5, +0.5], [+0.5, +0.5, +0.5], [-0.5, +0.5, +0.5],
    ],
    dtype=np.float32,
)
_CUBE_TRI_IDX = np.array(
    [
        0, 1, 2, 0, 2, 3,  4, 5, 6, 4, 6, 7,
        0, 4, 7, 0, 7, 3,  1, 5, 6, 1, 6, 2,
        3, 2, 6, 3, 6, 7,  0, 1, 5, 0, 5, 4,
    ],
    dtype=np.int32,
)
_CUBE_EDGE_IDX = np.array(
    [0, 1, 1, 2, 2, 3, 3, 0,  4, 5, 5, 6, 6, 7, 7, 4,  0, 4, 1, 5, 2, 6, 3, 7],
    dtype=np.int32,
)


def make_core_data_box(
    center: np.ndarray,
    size: np.ndarray,
    temp: float,
    face_alpha: float,
    edge_alpha: float,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    corners = _CUBE_CORNERS * size[np.newaxis, :] + center[np.newaxis, :]
    tv = corners[_CUBE_TRI_IDX].astype(np.float32)
    lv = corners[_CUBE_EDGE_IDX].astype(np.float32)
    tc = make_rgba(jarvis_gold_gradient(np.full(36, temp, dtype=np.float32)), face_alpha)
    lc = make_rgba(jarvis_gold_gradient(np.full(24, clamp(temp + 0.16, 0.2, 1.0), dtype=np.float32)), edge_alpha)
    return tv, tc, lv, lc


def _quad_strip_to_tris(
    p0: np.ndarray,
    p1: np.ndarray,
    c0: np.ndarray,
    c1: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray]:
    segs = len(p0) - 1
    verts = np.empty((segs * 6, 3), dtype=np.float32)
    cols = np.empty((segs * 6, 4), dtype=np.float32)
    verts[0::6] = p0[:-1]
    verts[1::6] = p1[:-1]
    verts[2::6] = p1[1:]
    verts[3::6] = p0[:-1]
    verts[4::6] = p1[1:]
    verts[5::6] = p0[1:]

    cols[0::6] = c0[:-1]
    cols[1::6] = c1[:-1]
    cols[2::6] = c1[1:]
    cols[3::6] = c0[:-1]
    cols[4::6] = c1[1:]
    cols[5::6] = c0[1:]
    return verts, cols


def tapered_arc_ribbon_tris(
    r_in: float,
    r_out: float,
    a0: float,
    a1: float,
    segments: int,
    temp_in: float,
    temp_out: float,
    alpha_in: float,
    alpha_out: float,
    y_off: float = 0.0,
    vertical_tilt: float = 0.0,
    taper_ends: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    segments = max(2, int(segments))
    ang = np.linspace(a0, a1, segments + 1, dtype=np.float32)
    ca, sa = np.cos(ang), np.sin(ang)

    u = np.linspace(0.0, 1.0, segments + 1, dtype=np.float32)
    env = (np.clip(np.sin(u * np.pi), 0.0, 1.0) ** 0.65) if taper_ends else np.ones_like(u)

    hw_y = (r_out - r_in) * 0.5 * vertical_tilt
    p_in = np.column_stack((ca * r_in, np.full(segments + 1, y_off - hw_y, dtype=np.float32), sa * r_in)).astype(np.float32)
    p_out = np.column_stack((ca * r_out, np.full(segments + 1, y_off + hw_y, dtype=np.float32), sa * r_out)).astype(np.float32)

    c_in = make_rgba(jarvis_gold_gradient(np.full(segments + 1, temp_in, dtype=np.float32)), alpha_in * env)
    c_out = make_rgba(jarvis_gold_gradient(np.full(segments + 1, temp_out, dtype=np.float32)), alpha_out * env)
    return _quad_strip_to_tris(p_in, p_out, c_in, c_out)


def feathered_arc_ribbon_tris(
    r_center: float,
    half_width: float,
    a0: float,
    a1: float,
    segments: int,
    temp_spine: float,
    temp_edge: float,
    alpha_spine: float,
    alpha_edge: float = 0.010,
    y_off: float = 0.0,
    vertical_tilt: float = 0.0,
    taper_ends: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    segments = max(4, int(segments))
    ang = np.linspace(a0, a1, segments + 1, dtype=np.float32)
    ca, sa = np.cos(ang), np.sin(ang)
    u = np.linspace(0.0, 1.0, segments + 1, dtype=np.float32)
    env = (np.clip(np.sin(u * np.pi), 0.0, 1.0) ** 0.60) if taper_ends else np.ones_like(u)

    r_in = max(0.05, r_center - half_width)
    r_out = r_center + half_width
    hw_y = half_width * vertical_tilt

    p_in = np.column_stack((ca * r_in, np.full(segments + 1, y_off - hw_y, dtype=np.float32), sa * r_in)).astype(np.float32)
    p_mid = np.column_stack((ca * r_center, np.full(segments + 1, y_off, dtype=np.float32), sa * r_center)).astype(np.float32)
    p_out = np.column_stack((ca * r_out, np.full(segments + 1, y_off + hw_y, dtype=np.float32), sa * r_out)).astype(np.float32)

    c_edge = make_rgba(jarvis_gold_gradient(np.full(segments + 1, temp_edge, dtype=np.float32)), alpha_edge * env)
    c_mid = make_rgba(jarvis_gold_gradient(np.full(segments + 1, temp_spine, dtype=np.float32)), alpha_spine * env)

    v1, col1 = _quad_strip_to_tris(p_in, p_mid, c_edge, c_mid)
    v2, col2 = _quad_strip_to_tris(p_mid, p_out, c_mid, c_edge)
    return np.vstack((v1, v2)), np.vstack((col1, col2))


def arc_line_strip(radius: float, a0: float, a1: float, segments: int, y_off: float = 0.0) -> np.ndarray:
    segments = max(3, int(segments))
    ang = np.linspace(a0, a1, segments + 1, dtype=np.float32)
    pts = np.column_stack((np.cos(ang) * radius, np.full(segments + 1, y_off, dtype=np.float32), np.sin(ang) * radius)).astype(np.float32)
    out = np.empty((segments * 2, 3), dtype=np.float32)
    out[0::2] = pts[:-1]
    out[1::2] = pts[1:]
    return out


# ============================================================================
# 3. 76,800-STATE TRUE STRUCTURAL MORPHING & CHOREOGRAPHY ENGINE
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

# 10 distinct 3D structural formations — pressing G or P visibly morphs J.A.R.V.I.S.!
CHOREOGRAPHY_PATTERNS: List[str] = [
    "stark_sphere",       # Classic balanced Avengers Tower sphere (frame 01:02)
    "cloud_burst",        # Wide billowing horizontal data-storm (frame 00:56)
    "equatorial_platter", # Flattened spinning hard-drive platter formation
    "vertical_gyro",      # Tall counter-rotating vertical twin-gyro formation
    "core_collapse",      # Tight dense incandescent core compression
    "crest_bloom",        # Expanded outer asymmetric arc-crests flaring wide
    "matrix_curtain",     # Dense horizontal data-bar curtain emphasis (frame 00:16)
    "polar_scanner",      # Sweeping spherical lattice scan formation
    "helix_vortex",       # Fast-twisting multi-axis helical orbital vortex
    "quantum_lock",       # Rigid precision aligned telemetry rings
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
    pattern: str = "stark_sphere"
    intensity: int = 3
    tone: str = "stark_orange"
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
    speed_core: float = 0.45
    speed_matrix: float = 0.34
    speed_rings: float = 0.28
    speed_crest: float = 0.22
    breath_amp: float = 0.022
    breath_freq: float = 1.6
    # True 3D structural morph parameters (visibly reshape J.A.R.V.I.S. per state!)
    core_scale: float = 1.00
    matrix_scale: float = 1.00
    rings_scale: float = 1.00
    crest_scale: float = 1.00
    morph_sx: float = 1.00
    morph_sy: float = 1.00
    morph_sz: float = 1.00
    tilt_x: float = 0.0
    tilt_z: float = 0.0
    shell_twist: float = 0.0
    # Dynamic VFX intensity
    core_brightness: float = 0.92
    pulse_speed: float = 1.05
    pulse_intensity: float = 0.86
    voice_amp: float = 0.14
    scan_amp: float = 0.0
    scan_speed: float = 1.8
    ripple_amp: float = 0.18
    surge_rate: float = 0.36
    streak_stretch: float = 1.00
    tone_r: float = 1.0
    tone_g: float = 0.94
    tone_b: float = 0.85


MODE_PRESETS: Dict[str, Dict[str, float]] = {
    "idle": {"speed_core": 0.42, "speed_matrix": 0.30, "speed_rings": 0.24, "speed_crest": 0.18, "breath_amp": 0.020, "breath_freq": 1.5, "core_brightness": 0.90, "pulse_speed": 0.92, "pulse_intensity": 0.78, "voice_amp": 0.10, "scan_amp": 0.0, "ripple_amp": 0.16, "surge_rate": 0.30, "streak_stretch": 1.00},
    "speaking": {"speed_core": 0.96, "speed_matrix": 0.72, "speed_rings": 0.58, "speed_crest": 0.48, "breath_amp": 0.058, "breath_freq": 4.8, "core_brightness": 1.24, "pulse_speed": 2.10, "pulse_intensity": 1.00, "voice_amp": 0.96, "scan_amp": 0.0, "ripple_amp": 0.48, "surge_rate": 0.92, "streak_stretch": 1.45},
    "listening": {"speed_core": 0.55, "speed_matrix": 0.44, "speed_rings": 0.36, "speed_crest": 0.28, "breath_amp": 0.032, "breath_freq": 2.4, "core_brightness": 0.98, "pulse_speed": 1.38, "pulse_intensity": 0.86, "voice_amp": 0.50, "scan_amp": 0.26, "ripple_amp": 0.26, "surge_rate": 0.52, "streak_stretch": 1.12},
    "thinking": {"speed_core": 1.52, "speed_matrix": 1.02, "speed_rings": 0.74, "speed_crest": 0.56, "breath_amp": 0.036, "breath_freq": 3.8, "core_brightness": 1.14, "pulse_speed": 2.55, "pulse_intensity": 0.98, "voice_amp": 0.20, "scan_amp": 0.32, "ripple_amp": 0.44, "surge_rate": 0.96, "streak_stretch": 1.35},
    "scanning": {"speed_core": 0.74, "speed_matrix": 0.58, "speed_rings": 0.48, "speed_crest": 0.42, "breath_amp": 0.026, "breath_freq": 2.6, "core_brightness": 1.04, "pulse_speed": 1.80, "pulse_intensity": 0.92, "voice_amp": 0.14, "scan_amp": 0.96, "ripple_amp": 0.34, "surge_rate": 0.64, "streak_stretch": 1.18},
    "analyzing": {"speed_core": 1.18, "speed_matrix": 0.82, "speed_rings": 0.60, "speed_crest": 0.46, "breath_amp": 0.028, "breath_freq": 3.2, "core_brightness": 1.08, "pulse_speed": 2.15, "pulse_intensity": 0.94, "voice_amp": 0.18, "scan_amp": 0.64, "ripple_amp": 0.36, "surge_rate": 0.80, "streak_stretch": 1.24},
    "compiling": {"speed_core": 1.58, "speed_matrix": 1.10, "speed_rings": 0.78, "speed_crest": 0.60, "breath_amp": 0.034, "breath_freq": 4.1, "core_brightness": 1.14, "pulse_speed": 2.70, "pulse_intensity": 1.00, "voice_amp": 0.16, "scan_amp": 0.36, "ripple_amp": 0.40, "surge_rate": 0.92, "streak_stretch": 1.32},
    "searching": {"speed_core": 0.96, "speed_matrix": 0.76, "speed_rings": 0.62, "speed_crest": 0.50, "breath_amp": 0.028, "breath_freq": 3.0, "core_brightness": 1.04, "pulse_speed": 2.10, "pulse_intensity": 0.92, "voice_amp": 0.16, "scan_amp": 0.78, "ripple_amp": 0.38, "surge_rate": 0.74, "streak_stretch": 1.26},
    "calculating": {"speed_core": 1.78, "speed_matrix": 1.20, "speed_rings": 0.84, "speed_crest": 0.66, "breath_amp": 0.034, "breath_freq": 4.4, "core_brightness": 1.18, "pulse_speed": 2.90, "pulse_intensity": 1.00, "voice_amp": 0.14, "scan_amp": 0.28, "ripple_amp": 0.40, "surge_rate": 1.00, "streak_stretch": 1.38},
    "encrypting": {"speed_core": 1.32, "speed_matrix": 0.90, "speed_rings": 0.68, "speed_crest": 0.54, "breath_amp": 0.028, "breath_freq": 3.6, "core_brightness": 1.08, "pulse_speed": 2.30, "pulse_intensity": 0.95, "voice_amp": 0.14, "scan_amp": 0.44, "ripple_amp": 0.40, "surge_rate": 0.86, "streak_stretch": 1.22},
    "downloading": {"speed_core": 0.88, "speed_matrix": 0.68, "speed_rings": 0.54, "speed_crest": 0.44, "breath_amp": 0.028, "breath_freq": 2.8, "core_brightness": 1.04, "pulse_speed": 2.55, "pulse_intensity": 0.94, "voice_amp": 0.20, "scan_amp": 0.34, "ripple_amp": 0.36, "surge_rate": 0.76, "streak_stretch": 1.28},
    "uploading": {"speed_core": 0.92, "speed_matrix": 0.72, "speed_rings": 0.58, "speed_crest": 0.48, "breath_amp": 0.030, "breath_freq": 3.0, "core_brightness": 1.06, "pulse_speed": 2.55, "pulse_intensity": 0.94, "voice_amp": 0.20, "scan_amp": 0.34, "ripple_amp": 0.38, "surge_rate": 0.78, "streak_stretch": 1.28},
    "calibrating": {"speed_core": 0.52, "speed_matrix": 0.38, "speed_rings": 0.30, "speed_crest": 0.24, "breath_amp": 0.022, "breath_freq": 1.9, "core_brightness": 0.94, "pulse_speed": 1.22, "pulse_intensity": 0.78, "voice_amp": 0.12, "scan_amp": 0.54, "ripple_amp": 0.26, "surge_rate": 0.44, "streak_stretch": 1.06},
    "diagnostics": {"speed_core": 0.78, "speed_matrix": 0.58, "speed_rings": 0.44, "speed_crest": 0.36, "breath_amp": 0.026, "breath_freq": 2.5, "core_brightness": 0.98, "pulse_speed": 1.62, "pulse_intensity": 0.86, "voice_amp": 0.16, "scan_amp": 0.70, "ripple_amp": 0.34, "surge_rate": 0.60, "streak_stretch": 1.15},
    "defense": {"speed_core": 1.92, "speed_matrix": 1.42, "speed_rings": 1.12, "speed_crest": 0.92, "breath_amp": 0.062, "breath_freq": 5.8, "core_brightness": 1.32, "pulse_speed": 3.20, "pulse_intensity": 1.00, "voice_amp": 0.48, "scan_amp": 0.82, "ripple_amp": 0.60, "surge_rate": 1.00, "streak_stretch": 1.75},
    "hibernating": {"speed_core": 0.12, "speed_matrix": 0.08, "speed_rings": 0.06, "speed_crest": 0.04, "breath_amp": 0.012, "breath_freq": 0.7, "core_brightness": 0.48, "pulse_speed": 0.28, "pulse_intensity": 0.32, "voice_amp": 0.03, "scan_amp": 0.0, "ripple_amp": 0.04, "surge_rate": 0.08, "streak_stretch": 0.75},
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

    energy_scale = 0.65 + (clamp(sig.intensity, 0, INTENSITY_LEVELS - 1) / (INTENSITY_LEVELS - 1)) * 0.78
    phys.speed_core *= energy_scale
    phys.speed_matrix *= energy_scale
    phys.speed_rings *= energy_scale
    phys.speed_crest *= energy_scale
    phys.core_brightness = clamp(phys.core_brightness * (0.76 + 0.38 * energy_scale), 0.36, 1.38)
    phys.pulse_speed *= 0.75 + 0.45 * energy_scale
    phys.pulse_intensity = clamp(phys.pulse_intensity * (0.80 + 0.26 * energy_scale), 0.24, 1.00)
    phys.breath_amp *= 0.72 + 0.45 * energy_scale
    phys.surge_rate = clamp(phys.surge_rate * (0.72 + 0.48 * energy_scale), 0.06, 1.00)

    # Subsystem domain drives noticeable 3D axis inclination & orbital twist
    d_idx = SUBSYSTEM_DOMAINS.index(sig.domain)
    phys.tilt_x = math.sin(d_idx * 1.15) * 26.0
    phys.tilt_z = math.cos(d_idx * 0.88) * 22.0
    phys.shell_twist = math.sin(d_idx * 1.7) * 35.0

    # True spherical concentric choreography: NEVER squash or slim the orb.
    # All state changes happen through concentric shell separation, gimbal tilt,
    # counter-rotating rings, lightning arcs, ripples, and data-stream cadence.
    phys.morph_sx, phys.morph_sy, phys.morph_sz = 1.0, 1.0, 1.0
    p = sig.pattern
    if p == "stark_sphere":
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.00, 1.00, 1.00, 1.02
    elif p == "cloud_burst":
        # Spherical outward holographic bloom with energy ripples
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 0.94, 1.22, 1.18, 1.32
        phys.streak_stretch *= 1.55
        phys.ripple_amp = max(phys.ripple_amp, 0.52)
    elif p == "equatorial_platter":
        # High-speed equatorial ring lock with crisp horizontal data glints
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.04, 0.96, 1.14, 1.18
        phys.speed_rings *= 1.65
        phys.streak_stretch *= 1.40
    elif p == "vertical_gyro":
        # Counter-rotating spherical gimbal shells (zero vertical slimming)
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.04, 0.98, 1.08, 1.14
        phys.speed_crest *= -1.60
        phys.shell_twist += 48.0
    elif p == "core_collapse":
        # Tight, focused inner iris concentration
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.12, 0.82, 0.86, 0.90
        phys.core_brightness = min(1.36, phys.core_brightness * 1.15)
    elif p == "crest_bloom":
        # Outer block-arch gantry flares wide around a steady core
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 0.94, 0.98, 1.12, 1.34
        phys.shell_twist += 36.0
    elif p == "matrix_curtain":
        # Rich concentric data-shell expansion
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 0.96, 1.12, 1.02, 1.08
        phys.streak_stretch *= 1.35
    elif p == "polar_scanner":
        # Active optical perimeter scan ring
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.00, 1.03, 1.10, 1.14
        phys.scan_amp = max(phys.scan_amp, 0.92)
        phys.scan_speed = 2.4
    elif p == "helix_vortex":
        # Rapid counter-rotating nested simulation shells
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.03, 1.08, 1.12, 1.20
        phys.speed_matrix *= 1.65
        phys.speed_rings *= -1.55
        phys.shell_twist -= 52.0
    elif p == "quantum_lock":
        # Steady, aligned high-precision core lock
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.08, 0.92, 1.00, 0.96
        phys.tilt_x *= 0.25
        phys.tilt_z *= 0.25

    if sig.custom_seed:
        s1 = ((sig.custom_seed & 0xFF) / 255.0) - 0.5
        s2 = (((sig.custom_seed >> 8) & 0xFF) / 255.0) - 0.5
        phys.speed_rings *= 1.0 + s1 * 0.35
        phys.shell_twist += s2 * 30.0

    tr, tg, tb = THERMAL_TONES.get(sig.tone, THERMAL_TONES["stark_orange"])
    phys.tone_r, phys.tone_g, phys.tone_b = tr, tg, tb
    return phys


def resolve_event_payload(payload: Dict[str, Any]) -> Tuple[JarvisStateSignature, Optional[str], Optional[float]]:
    raw_event = str(payload.get("event", "")).strip()
    text = payload.get("text")
    text = str(text) if text is not None else None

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
            return sig, text, audio_level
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
                "idle": "stark_sphere",
                "speaking": "matrix_curtain",
                "listening": "equatorial_platter",
                "thinking": "helix_vortex",
                "scanning": "polar_scanner",
                "analyzing": "vertical_gyro",
                "defense": "cloud_burst",
                "diagnostics": "crest_bloom",
                "hibernating": "core_collapse",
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
            intensity = 3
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
            tone = "deep_copper"
        elif mode in ("analyzing", "calculating"):
            tone = "white_gold"
        else:
            tone = "stark_orange"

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
    )


def blend_behavior(current: BehaviorPhysics, target: BehaviorPhysics, dt: float, rate: float = 4.5) -> None:
    k = 1.0 - math.exp(-rate * dt)
    for fname in current.__dataclass_fields__:
        setattr(current, fname, lerp(getattr(current, fname), getattr(target, fname), k))


# ============================================================================
# 4. GPU VBO LAYER, CRISP CINEMA BLOOM & HORIZONTAL STREAK GLINT TEXTURES
# ============================================================================


@dataclass
class HoloLayer:
    name: str
    primitive: int
    vertices: np.ndarray
    colors: np.ndarray
    speed_y: float = 0.25
    speed_x: float = 0.0
    speed_z: float = 0.0
    tilt_x: float = 0.0
    tilt_z: float = 0.0
    line_width: float = 1.25
    point_size: float = 1.45
    glow_pass: bool = False
    glow_width: float = 2.8
    breath_factor: float = 0.04
    shell_norm: float = 0.5
    group: str = "rings"  # "core", "matrix", "rings", "crest"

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
            gc[:, 1] *= 0.72
            gc[:, 2] *= 0.36
            gc[:, 3] = np.clip(gc[:, 3] * 0.17, 0.0, 0.22)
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

    def draw(self, allow_dual_pass: bool = True, glow_thickness: float = 0.68) -> None:
        if self.vertex_count == 0:
            return
        if self.vbo_pos is not None:
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo_pos)
            glVertexPointer(3, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        else:
            glVertexPointer(3, GL_FLOAT, 0, self.vertices)

        if self.primitive == GL_TRIANGLES:
            if self.vbo_col is not None:
                glBindBuffer(GL_ARRAY_BUFFER, self.vbo_col)
                glColorPointer(4, GL_FLOAT, 0, ctypes.c_void_p(0))
                glBindBuffer(GL_ARRAY_BUFFER, 0)
            else:
                glColorPointer(4, GL_FLOAT, 0, self.colors)
            glDrawArrays(GL_TRIANGLES, 0, self.vertex_count)
        elif self.primitive == GL_POINTS:
            if self.vbo_col is not None:
                glBindBuffer(GL_ARRAY_BUFFER, self.vbo_col)
                glColorPointer(4, GL_FLOAT, 0, ctypes.c_void_p(0))
                glBindBuffer(GL_ARRAY_BUFFER, 0)
            else:
                glColorPointer(4, GL_FLOAT, 0, self.colors)
            glPointSize(self.point_size)
            glDrawArrays(GL_POINTS, 0, self.vertex_count)
        else:
            if self.glow_pass and allow_dual_pass and self.glow_colors is not None:
                if self.vbo_glow_col is not None:
                    glBindBuffer(GL_ARRAY_BUFFER, self.vbo_glow_col)
                    glColorPointer(4, GL_FLOAT, 0, ctypes.c_void_p(0))
                    glBindBuffer(GL_ARRAY_BUFFER, 0)
                else:
                    glColorPointer(4, GL_FLOAT, 0, self.glow_colors)
                glLineWidth(max(1.0, self.glow_width * glow_thickness))
                glDrawArrays(GL_LINES, 0, self.vertex_count)

            if self.vbo_col is not None:
                glBindBuffer(GL_ARRAY_BUFFER, self.vbo_col)
                glColorPointer(4, GL_FLOAT, 0, ctypes.c_void_p(0))
                glBindBuffer(GL_ARRAY_BUFFER, 0)
            else:
                glColorPointer(4, GL_FLOAT, 0, self.colors)
            glLineWidth(self.line_width)
            glDrawArrays(GL_LINES, 0, self.vertex_count)


class HardwareOpticalBloomPass:
    """
    Tight, crisp OpenGL 1.1+ compatible screen-space cinema orange-gold optical
    bloom pass (`glCopyTexSubImage2D`) — adds authentic movie halation around
    every glowing data-bar and circular arc without washing out transparency.
    """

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
        self.tex_w = 0
        self.tex_h = 0

    def _ensure_texture(self, win_w: int, win_h: int) -> bool:
        tw = next_pow2(max(64, win_w))
        th = next_pow2(max(64, win_h))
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

    def apply(self, win_w: int, win_h: int, strength: float = 0.42, thickness: float = 0.68) -> None:
        if self.failed or strength <= 0.01:
            return
        if not self._ensure_texture(win_w, win_h) or self.tex_id is None:
            return
        try:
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
            th = clamp(float(thickness), 0.15, 3.0)

            # Controlled cinema orange-gold halation kernel scaled by glow_level & glow_thickness
            taps = (
                (1.5 * th, 0.0, 0.055),
                (-1.5 * th, 0.0, 0.055),
                (0.0, 1.5 * th, 0.055),
                (0.0, -1.5 * th, 0.055),
                (3.8 * th, 0.0, 0.030),
                (-3.8 * th, 0.0, 0.030),
                (2.0 * th, 3.4 * th, 0.025),
                (-2.0 * th, 3.4 * th, 0.025),
                (2.0 * th, -3.4 * th, 0.025),
                (-2.0 * th, -3.4 * th, 0.025),
            )

            glBegin(GL_QUADS)
            for ox, oy, a_base in taps:
                a = clamp(a_base * strength, 0.0, 0.11)
                glColor4f(1.0, 0.72, 0.28, a)
                glTexCoord2f(0.0, 0.0)
                glVertex2f(ox, oy)
                glTexCoord2f(u_max, 0.0)
                glVertex2f(win_w + ox, oy)
                glTexCoord2f(u_max, v_max)
                glVertex2f(win_w + ox, win_h + oy)
                glTexCoord2f(0.0, v_max)
                glVertex2f(ox, win_h + oy)
            glEnd()

            glPopMatrix()
            glMatrixMode(GL_PROJECTION)
            glPopMatrix()
            glMatrixMode(GL_MODELVIEW)

            glBindTexture(GL_TEXTURE_2D, 0)
            glDisable(GL_TEXTURE_2D)
            glEnableClientState(GL_VERTEX_ARRAY)
            glEnableClientState(GL_COLOR_ARRAY)
        except Exception:
            self.failed = True


def _upload_rgba_texture(rgba: np.ndarray, size: int) -> int:
    tex = int(glGenTextures(1))
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, size, size, 0, GL_RGBA, GL_UNSIGNED_BYTE, rgba.tobytes())
    glBindTexture(GL_TEXTURE_2D, 0)
    return tex


def create_compact_nucleus_glow_texture(size: int = 128) -> int:
    """
    Compact, jewel-like transparent fiery-orange nucleus glow (matches frames 00:54 & 01:02:
    small incandescent heart that NEVER washes out the see-through interior of J.A.R.V.I.S.).
    """
    c = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    xx, yy = np.meshgrid(c, c)
    d = np.sqrt(xx * xx + yy * yy)
    pin = np.exp(-d * d * 24.0)
    ring = np.exp(-((d - 0.34) ** 2) * 42.0) * 0.45
    soft = np.exp(-d * d * 4.5) * 0.28
    fade = np.clip(1.0 - d, 0.0, 1.0) ** 1.6
    alpha = np.clip((pin + ring + soft) * fade, 0.0, 1.0)
    heat = np.clip(pin * 1.15 + ring * 0.40, 0.0, 1.0)

    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[:, :, 0] = 255
    rgba[:, :, 1] = np.clip((0.40 + 0.56 * heat) * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip((0.02 + 0.78 * (heat ** 1.9)) * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    return _upload_rgba_texture(rgba, size)


def create_horizontal_streak_glint_texture(size: int = 64) -> int:
    """
    Razor-sharp horizontal golden-white data-streak flare matching frames 00:16, 00:20 & 00:56:
    crisp elongated horizontal light-bar with a bright pinpoint center!
    """
    c = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    xx, yy = np.meshgrid(c, c)
    d = np.sqrt(xx * xx + yy * yy)
    pin = np.exp(-d * d * 32.0)
    h_bar = np.exp(-(yy * yy * 130.0 + xx * xx * 2.4)) * 0.88
    h_halo = np.exp(-(yy * yy * 28.0 + xx * xx * 4.2)) * 0.32
    fade = np.clip(1.0 - np.abs(xx), 0.0, 1.0) * np.clip(1.0 - np.abs(yy), 0.0, 1.0)
    alpha = np.clip((pin + h_bar + h_halo) * fade, 0.0, 1.0)
    heat = np.clip(pin * 1.25 + h_bar * 0.60, 0.0, 1.0)

    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[:, :, 0] = 255
    rgba[:, :, 1] = np.clip((0.52 + 0.45 * heat) * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip((0.05 + 0.82 * (heat ** 1.7)) * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    return _upload_rgba_texture(rgba, size)


# ============================================================================
# 5. 4K MOVIE-MATCHED J.A.R.V.I.S. 3D HOLOGRAM FORGE
# ============================================================================


@dataclass
class JarvisMovieHologram:
    layers: List[HoloLayer]
    orbit_rings: List[Tuple[float, np.ndarray, float]]
    glint_pos: np.ndarray
    glint_sizes: np.ndarray
    glint_phases: np.ndarray


def _build_transparent_nucleus(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[HoloLayer, HoloLayer]:
    """
    Layers 0 & 1: EXACT 4K Lab & Ultron-Awakening Hollow Concentric Iris Core
    (`r = 0.22 .. 0.68`) + SUPER-BRIGHT TWIN-PARALLEL RADIAL LIGHTNING/ENERGY
    SPOKE-BEAMS (`r = 0.24 .. 2.78`)!
    Directly matched to frames 00:55.000, 00:58.000, 01:02.500 & Animal Logic close-up:
      - Dead center is HOLLOW & TRANSPARENT (zero blinding sun-ball)
      - Thick, super-bright golden-white concentric iris rings frame the hollow eye
      - Bold, incandescent straight & twin-parallel radial lightning/spoke beams
        blast outward from the iris ring across the transparent gap to the outer rim!
    """
    tv: List[np.ndarray] = []
    tc: List[np.ndarray] = []
    lv: List[np.ndarray] = []
    lc: List[np.ndarray] = []

    segs = max(56, profile.ring_segments // 2)

    # 1) Bold luminous hollow concentric iris rings (frontal + equatorial + 3D depth)
    iris_specs = [
        # (rad, hw, rx, ry, rz, temp, s_alpha, l_alpha)
        (0.24, 0.036, 90.0, 0.0, 0.0, 0.98, 0.72, 0.98),
        (0.32, 0.032, 90.0, 7.0, 0.0, 0.92, 0.58, 0.92),
        (0.42, 0.038, 90.0, -6.0, 0.0, 0.86, 0.52, 0.88),
        (0.54, 0.044, 90.0, 5.0, 0.0, 0.78, 0.46, 0.84),
        (0.66, 0.040, 88.0, -8.0, 4.0, 0.72, 0.40, 0.78),
        # Equatorial & 3D depth iris rings so orbiting 360° preserves the hollow iris
        (0.28, 0.028, 16.0, 0.0, -7.0, 0.92, 0.46, 0.82),
        (0.46, 0.034, 18.0, 18.0, 8.0, 0.80, 0.38, 0.74),
        (0.58, 0.034, 86.0, 46.0, -10.0, 0.74, 0.34, 0.70),
    ]
    for r_mid, hw, rx, ry, rz, temp, s_alpha, l_alpha in iris_specs:
        rot = rot_matrix_xyz(rx, ry, rz)
        v, c = feathered_arc_ribbon_tris(r_mid, hw, 0.0, 2.0 * math.pi, segs, temp, clamp(temp - 0.28, 0.16, 0.84), s_alpha, 0.010, taper_ends=False)
        tv.append(v @ rot.T)
        tc.append(c)
        rv = arc_line_strip(r_mid, 0.0, 2.0 * math.pi, segs) @ rot.T
        lv.append(rv)
        lc.append(make_rgba(jarvis_gold_gradient(np.full(len(rv), clamp(temp + 0.06, 0.45, 1.0), dtype=np.float32)), l_alpha))

    # 2) BOLD, INCANDESCENT RADIAL LIGHTNING STRIKES & TWIN-PARALLEL SPOKE-BEAMS!
    # Directly matched to frame 00:55.000 & Animal Logic close-up still!
    spoke_angles = [
        # (azimuth_deg, elev_deg, r_end, twin_pair, has_jagged_bolt)
        (108.0, 4.0, 2.86, True, True),
        (68.0, -5.0, 2.82, True, True),
        (158.0, 10.0, 2.74, True, True),
        (18.0, -8.0, 2.76, True, True),
        (216.0, 7.0, 2.80, True, True),
        (272.0, -4.0, 2.84, True, True),
        (322.0, 9.0, 2.76, True, True),
        (190.0, -12.0, 2.70, False, True),
        # 3D depth radial beams angled into/out of Z so orbiting shows full 3D radial lightning!
        (45.0, 46.0, 2.68, True, True),
        (135.0, -44.0, 2.68, True, True),
        (235.0, 50.0, 2.66, True, True),
        (315.0, -48.0, 2.70, True, True),
    ]
    for az_d, el_d, r_end, is_twin, has_bolt in spoke_angles:
        az, el = math.radians(az_d), math.radians(el_d)
        d = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)], dtype=np.float32)
        d /= max(1e-6, float(np.linalg.norm(d)))
        up = np.array([0.0, 0.0, 1.0], dtype=np.float32) if abs(d[2]) < 0.85 else np.array([0.0, 1.0, 0.0], dtype=np.float32)
        perp = np.cross(d, up)
        perp /= max(1e-6, float(np.linalg.norm(perp)))
        perp2 = np.cross(d, perp)

        offsets = (-0.036, 0.036) if is_twin else (0.0,)
        for off in offsets:
            p0 = d * 0.26 + perp * off
            p1 = d * r_end + perp * (off * 2.1)
            n_st = 14
            ts = np.linspace(0.0, 1.0, n_st, dtype=np.float32)
            pts = p0[None, :] * (1.0 - ts[:, None]) + p1[None, :] * ts[:, None]

            # Bright glowing beam core line
            seg_v = np.empty(((n_st - 1) * 2, 3), dtype=np.float32)
            seg_v[0::2] = pts[:-1]
            seg_v[1::2] = pts[1:]
            u_c = np.repeat(ts[:-1], 2)
            lv.append(seg_v)
            lc.append(make_rgba(jarvis_gold_gradient(0.99 - 0.24 * u_c), 0.96 - 0.28 * u_c))

            # Visible luminous energy ribbon along each radial beam (two crossed quads so visible from all 3D angles!)
            for p_axis in (perp, perp2):
                w = (0.018 + 0.022 * ts)[:, None]
                top = pts + p_axis[None, :] * w
                bot = pts - p_axis[None, :] * w
                col_rib = make_rgba(jarvis_gold_gradient(0.92 - 0.30 * ts), 0.56 - 0.26 * ts)
                rv, rc = _quad_strip_to_tris(top, bot, col_rib, col_rib)
                tv.append(rv)
                tc.append(rc)

        # High-voltage crackling golden-white lightning bolt hugging the radial spoke!
        if has_bolt:
            n_j = 16
            ts = np.linspace(0.0, 1.0, n_j, dtype=np.float32)
            jpts = np.empty((n_j, 3), dtype=np.float32)
            for k, t_val in enumerate(ts):
                env = math.sin(float(t_val) * math.pi)
                jpts[k] = (
                    d * lerp(0.28, r_end * 0.98, float(t_val))
                    + perp * float(rng.uniform(-0.095, 0.095)) * env
                    + perp2 * float(rng.uniform(-0.075, 0.075)) * env
                )
            jv = np.empty(((n_j - 1) * 2, 3), dtype=np.float32)
            jv[0::2] = jpts[:-1]
            jv[1::2] = jpts[1:]
            lv.append(jv)
            lc.append(make_rgba(jarvis_gold_gradient(np.full(len(jv), 0.98, dtype=np.float32)), 0.92))

        # Incandescent golden-white node flares where radial spokes cross the concentric ring-walls
        for r_node in (0.44, 0.66, 1.62, 1.88, 2.24, 2.52, 2.74):
            if r_node > r_end:
                continue
            np_pt = d * r_node
            ns = 0.048 if r_node < 1.0 else 0.056
            for ax in (perp, perp2, d):
                seg = np.vstack((np_pt - ax * ns, np_pt + ax * ns))
                lv.append(seg)
                lc.append(make_rgba(jarvis_gold_gradient(np.array([1.0, 1.0], dtype=np.float32)), 0.94))

    return (
        HoloLayer(
            name="nucleus_solid",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(tv),
            colors=np.vstack(tc),
            speed_y=0.20,
            speed_x=0.02,
            breath_factor=0.05,
            shell_norm=0.15,
            group="core",
        ),
        HoloLayer(
            name="nucleus_edges",
            primitive=GL_LINES,
            vertices=np.vstack(lv),
            colors=np.vstack(lc),
            speed_y=0.20,
            speed_x=0.02,
            line_width=2.10,
            glow_pass=True,
            glow_width=4.0,
            breath_factor=0.05,
            shell_norm=0.15,
            group="core",
        ),
    )


def _build_horizontal_data_bar_matrix_curtains(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[HoloLayer, HoloLayer, HoloLayer]:
    """
    Layers 2, 3 & 4: EXACT 2-fps Lab Close-Up Architecture (`00:18.5-00:23.5`, `00:57.5-01:02.5`):
      - `inner_data_matrix`: THE BOLD, WIDE, LUMINOUS MAIN RING-TUNNEL BAND (`r = 1.50 .. 2.08`)
        packed with thick glowing orange-gold rectangular code-blocks & luminous layered ribbons!
      - `mid_data_matrix`: THE PROMINENT TILTED EQUATORIAL HORIZONTAL DATA-BELT (`r = 1.85 .. 2.72`)
        streaming with bright golden-white horizontal light-bars + iconic left data-ray!
      - `outer_data_matrix`: CHUNKY GLOWING OUTER CURVED CODE-BLOCKS & RADIAL SPIKY BARCODE DASHES
        (`r = 2.18 .. 2.92`) matching the lab close-up top-arch & right rim!
    """
    out_layers: List[HoloLayer] = []

    # Layer 2: BOLD LUMINOUS MAIN RING-WALL BAND (`r = 1.48 .. 2.08`) — leaves CLEAN transparent gap at `r = 0.72..1.44`!
    tv1: List[np.ndarray] = []
    tc1: List[np.ndarray] = []
    # Wide glowing fiery-orange main ring-band (frames 00:57.5, 00:58.5, 01:02.0, 01:02.5!)
    for r_wall, hw, rx, ry, rz, temp, alpha in (
        (1.62, 0.145, 90.0, 4.0, 0.0, 0.64, 0.44),
        (1.86, 0.165, 90.0, -5.0, 0.0, 0.72, 0.48),
        (1.74, 0.125, 86.0, 36.0, -6.0, 0.58, 0.36),
        (1.82, 0.125, 94.0, -38.0, 8.0, 0.56, 0.34),
    ):
        rot = rot_matrix_xyz(rx, ry, rz)
        # 2-3 bold broken luminous band segments (with subtle gaps)
        for seg_i in range(3):
            a0 = seg_i * 2.10 + float(rng.uniform(-0.15, 0.15))
            a1 = a0 + float(rng.uniform(1.35, 1.85))
            bv, bc = feathered_arc_ribbon_tris(r_wall, hw, a0, a1, 36, temp, clamp(temp - 0.24, 0.16, 0.80), alpha, 0.010)
            tv1.append(bv @ rot.T)
            tc1.append(bc)

    # Chunky glowing golden-orange rectangular code-bricks packed along the main ring-wall (`r = 1.48 .. 2.08`)
    n1 = max(320, profile.matrix_bars // 3)
    for i in range(n1):
        rad = float(rng.uniform(1.48, 2.08))
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        fam = i % 3
        if fam == 0:
            rot = rot_matrix_xyz(90.0 + float(rng.uniform(-10.0, 10.0)), float(rng.uniform(-16.0, 16.0)), float(rng.uniform(-6.0, 6.0)))
        elif fam == 1:
            rot = rot_matrix_xyz(16.0 + float(rng.uniform(-8.0, 8.0)), float(rng.uniform(0.0, 360.0)), -6.0 + float(rng.uniform(-8.0, 8.0)))
        else:
            sign = 1.0 if (i % 6 < 3) else -1.0
            rot = rot_matrix_xyz(90.0 + float(rng.uniform(-14.0, 14.0)), sign * float(rng.uniform(28.0, 52.0)), float(rng.uniform(-10.0, 10.0)))
        is_hot = rng.random() < 0.24
        span = float(rng.uniform(0.035, 0.12)) if is_hot else float(rng.uniform(0.06, 0.26))
        hw = float(rng.uniform(0.028, 0.072)) if is_hot else float(rng.uniform(0.018, 0.052))
        temp = clamp(0.92 if is_hot else float(rng.uniform(0.46, 0.82)), 0.34, 0.99)
        alpha = 0.86 if is_hot else float(rng.uniform(0.46, 0.74))
        bv, bc = tapered_arc_ribbon_tris(rad - hw, rad + hw, ang, ang + span, 2, temp, clamp(temp - 0.14, 0.20, 0.86), alpha, alpha * 0.72, taper_ends=False)
        tv1.append(bv @ rot.T)
        tc1.append(bc)

    out_layers.append(
        HoloLayer(
            name="inner_data_matrix",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(tv1),
            colors=np.vstack(tc1),
            speed_y=0.30,
            speed_x=0.02,
            breath_factor=0.05,
            shell_norm=0.52,
            group="matrix",
        )
    )

    # Layer 3: PROMINENT TILTED EQUATORIAL HORIZONTAL DATA-BELT + STREAMING GOLDEN LIGHT-BARS (Lab frames 00:19-00:22!)
    tv2: List[np.ndarray] = []
    tc2: List[np.ndarray] = []
    eq_tilt = rot_matrix_xyz(16.0, 0.0, -7.0)
    for r_belt, hw, temp, alpha in (
        (1.94, 0.085, 0.60, 0.44),
        (2.18, 0.105, 0.72, 0.54),
        (2.42, 0.095, 0.80, 0.56),
        (2.64, 0.070, 0.66, 0.44),
    ):
        bv, bc = feathered_arc_ribbon_tris(r_belt, hw, 0.0, 2.0 * math.pi, 64, temp, clamp(temp - 0.24, 0.14, 0.80), alpha, 0.008, taper_ends=False)
        tv2.append(bv @ eq_tilt.T)
        tc2.append(bc)

    n2 = max(360, int(profile.matrix_bars * 0.40))
    for _ in range(n2):
        rad = float(rng.uniform(1.62, 2.72))
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        y_off = float(rng.uniform(-0.26, 0.26))
        is_streak = rng.random() < 0.35
        span = float(rng.uniform(0.14, 0.44)) if is_streak else float(rng.uniform(0.04, 0.16))
        bar_h = float(rng.uniform(0.014, 0.032)) if is_streak else float(rng.uniform(0.026, 0.068))
        angs = np.array([ang, ang + span * 0.5, ang + span], dtype=np.float32)
        ca, sa = np.cos(angs), np.sin(angs)
        p_top = np.column_stack((ca * rad, np.full(3, y_off + bar_h * 0.5, dtype=np.float32), sa * rad)).astype(np.float32) @ eq_tilt.T
        p_bot = np.column_stack((ca * rad, np.full(3, y_off - bar_h * 0.5, dtype=np.float32), sa * rad)).astype(np.float32) @ eq_tilt.T
        is_hot = rng.random() < 0.28
        temp = clamp(0.92 if is_hot else float(rng.uniform(0.46, 0.80)), 0.34, 0.99)
        alpha = 0.88 if is_hot else float(rng.uniform(0.48, 0.74))
        c = make_rgba(jarvis_gold_gradient(np.full(3, temp, dtype=np.float32)), alpha)
        bv, bc = _quad_strip_to_tris(p_top, p_bot, c, c)
        tv2.append(bv)
        tc2.append(bc)

    # Iconic bright horizontal left-side data-ray sticking out of the equatorial rim
    ray_top = np.array([[-3.38, 0.028, 0.0], [-2.10, 0.028, 0.0], [-1.55, 0.022, 0.0]], dtype=np.float32) @ eq_tilt.T
    ray_bot = np.array([[-3.38, -0.028, 0.0], [-2.10, -0.028, 0.0], [-1.55, -0.022, 0.0]], dtype=np.float32) @ eq_tilt.T
    ray_c = make_rgba(jarvis_gold_gradient(np.array([0.86, 0.98, 0.78], dtype=np.float32)), np.array([0.65, 0.96, 0.55], dtype=np.float32))
    rv, rc = _quad_strip_to_tris(ray_top, ray_bot, ray_c, ray_c)
    tv2.append(rv)
    tc2.append(rc)

    out_layers.append(
        HoloLayer(
            name="mid_data_matrix",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(tv2),
            colors=np.vstack(tc2),
            speed_y=-0.24,
            speed_x=0.02,
            breath_factor=0.05,
            shell_norm=0.72,
            group="matrix",
        )
    )

    # Layer 4: CHUNKY OUTER RADIAL BARCODE HASH-MARKS & FLOATING CODE-DASHES (`r = 2.16 .. 2.94`)
    # Exact match to lab frames 00:19-00:23.5 & Animal Logic right rim!
    tv3: List[np.ndarray] = []
    tc3: List[np.ndarray] = []
    n3 = max(460, int(profile.matrix_bars * 0.55))
    for i in range(n3):
        fam = i % 3
        if fam == 0:
            rot = rot_matrix_xyz(90.0 + float(rng.uniform(-10.0, 10.0)), float(rng.uniform(-18.0, 18.0)), float(rng.uniform(-8.0, 8.0)))
        elif fam == 1:
            sign = 1.0 if (i % 6 < 3) else -1.0
            rot = rot_matrix_xyz(90.0 + float(rng.uniform(-16.0, 16.0)), sign * float(rng.uniform(26.0, 56.0)), float(rng.uniform(-12.0, 12.0)))
        else:
            rot = rot_matrix_xyz(float(rng.uniform(-22.0, 22.0)), float(rng.uniform(0.0, 360.0)), float(rng.uniform(-14.0, 14.0)))

        r_in = float(rng.uniform(2.14, 2.66))
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        is_bright = rng.random() < 0.26
        temp = clamp(0.92 if is_bright else float(rng.uniform(0.44, 0.78)), 0.30, 0.99)
        alpha = 0.88 if is_bright else float(rng.uniform(0.46, 0.76))

        if i % 2 == 0:
            # Crisp radial outward-pointing barcode spike-tick
            tick_len = float(rng.uniform(0.10, 0.30))
            ang_w = float(rng.uniform(0.012, 0.032))
            bv, bc = tapered_arc_ribbon_tris(r_in, r_in + tick_len, ang, ang + ang_w, 1, temp, clamp(temp - 0.16, 0.18, 0.84), alpha, alpha * 0.62, taper_ends=False)
        else:
            # Chunky tangential glowing code-block / arch brick (lab frames 00:19-00:22!)
            block_h = float(rng.uniform(0.032, 0.088))
            ang_w = float(rng.uniform(0.045, 0.16))
            bv, bc = tapered_arc_ribbon_tris(r_in, r_in + block_h, ang, ang + ang_w, 2, temp, clamp(temp - 0.12, 0.20, 0.86), alpha, alpha * 0.76, taper_ends=False)
        tv3.append(bv @ rot.T)
        tc3.append(bc)

    out_layers.append(
        HoloLayer(
            name="outer_data_matrix",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(tv3),
            colors=np.vstack(tc3),
            speed_y=0.20,
            speed_x=0.02,
            breath_factor=0.055,
            shell_norm=0.90,
            group="matrix",
        )
    )
    return out_layers[0], out_layers[1], out_layers[2]


def _build_concentric_hairline_rings_and_sweeping_arcs(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[List[HoloLayer], List[Tuple[float, np.ndarray, float]]]:
    """
    Layers 5..10: Crisp luminous concentric ring walls framing the hollow gap
    (`r = 1.48 .. 2.78`) with bold glowing double-arc spines.
    """
    layers: List[HoloLayer] = []
    orbit_rings: List[Tuple[float, np.ndarray, float]] = []

    group_specs = [
        ("inner_orbital_rings", 1.46, 1.88, 0.28, 0.02, -0.02, 0.48, 0.58, 0.86),
        ("mid_orbital_rings", 1.96, 2.38, -0.22, -0.02, 0.02, 0.70, 0.48, 0.76),
        ("outer_orbital_rings", 2.42, 2.80, 0.18, 0.02, 0.02, 0.90, 0.42, 0.70),
    ]
    rings_per_group = max(6, min(14, profile.hairline_rings // 4))
    segs = max(40, profile.ring_segments // 2)

    for g_name, r_lo, r_hi, sy, sx, sz, s_norm, t_lo, t_hi in group_specs:
        tv: List[np.ndarray] = []
        tc: List[np.ndarray] = []
        lv: List[np.ndarray] = []
        lc: List[np.ndarray] = []

        for k in range(rings_per_group):
            u = k / max(1, rings_per_group - 1)
            rad = lerp(r_lo, r_hi, u)
            fam = k % 3
            if fam == 0:
                rx, ry, rz = 90.0 + float(rng.uniform(-7.0, 7.0)), float(rng.uniform(-12.0, 12.0)), float(rng.uniform(-6.0, 6.0))
            elif fam == 1:
                rx, ry, rz = 16.0 + float(rng.uniform(-8.0, 8.0)), float(rng.uniform(0.0, 360.0)), -6.0 + float(rng.uniform(-8.0, 8.0))
            else:
                sign = 1.0 if (k % 6 < 3) else -1.0
                rx, ry, rz = 90.0 + float(rng.uniform(-12.0, 12.0)), sign * float(rng.uniform(32.0, 56.0)), float(rng.uniform(-10.0, 10.0))

            rot = rot_matrix_xyz(rx, ry, rz)
            orbit_rings.append((rad, rot, sy))

            n_arcs = 3
            base_ang = float(rng.uniform(0.0, 2.0 * math.pi))
            for a_i in range(n_arcs):
                span = float(rng.uniform(0.95, 1.80))
                a0 = base_ang + a_i * (2.0 * math.pi / n_arcs) + float(rng.uniform(-0.12, 0.12))
                a1 = a0 + span
                temp = clamp(lerp(t_hi, t_lo, u) + float(rng.uniform(-0.04, 0.08)), 0.34, 0.96)
                alpha = lerp(0.42, 0.28, u)

                rv, rc = feathered_arc_ribbon_tris(rad, float(rng.uniform(0.032, 0.068)), a0, a1, segs, temp, clamp(temp - 0.24, 0.14, 0.80), alpha, 0.008)
                tv.append(rv @ rot.T)
                tc.append(rc)

                ev = arc_line_strip(rad, a0, a1, segs) @ rot.T
                eu = np.linspace(0.0, 1.0, len(ev), dtype=np.float32)
                e_env = np.clip(np.sin(eu * np.pi), 0.0, 1.0) ** 0.30
                lv.append(ev)
                lc.append(make_rgba(jarvis_gold_gradient(np.full(len(ev), clamp(temp + 0.14, 0.42, 0.99), dtype=np.float32)), 0.80 * e_env))

        layers.append(
            HoloLayer(
                name=f"{g_name}_ribbons",
                primitive=GL_TRIANGLES,
                vertices=np.vstack(tv),
                colors=np.vstack(tc),
                speed_y=sy,
                speed_x=sx,
                speed_z=sz,
                breath_factor=0.045,
                shell_norm=s_norm,
                group="rings",
            )
        )
        layers.append(
            HoloLayer(
                name=f"{g_name}_lines",
                primitive=GL_LINES,
                vertices=np.vstack(lv),
                colors=np.vstack(lc),
                speed_y=sy,
                speed_x=sx,
                speed_z=sz,
                line_width=1.55,
                glow_pass=True,
                glow_width=3.2,
                breath_factor=0.045,
                shell_norm=s_norm,
                group="rings",
            )
        )

    return layers, orbit_rings


def _build_asymmetric_outer_crest_and_barcode_rings(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[HoloLayer, HoloLayer, HoloLayer]:
    """
    Layers 11, 12 & 13: THE ICONIC BOLD TOP SEGMENTED BLOCK-ARCH GANTRY &
    LUMINOUS OUTER C-CRESCENTS observed in lab frames 00:18.5-00:22.0 & 01:02.0!
    """
    ctv: List[np.ndarray] = []
    ctc: List[np.ndarray] = []
    clv: List[np.ndarray] = []
    clc: List[np.ndarray] = []

    hero_crests = [
        # (rad, half_w, rx, ry, rz, a0, span, temp, alpha)
        # Signature TOP & LEFT bold fiery-orange C-crescents & segmented block-arch (lab frames 00:19-00:22!)
        (2.48, 0.165, 90.0, 4.0, 0.0, 1.55, 3.35, 0.74, 0.68),
        (2.72, 0.135, 90.0, -5.0, 0.0, 1.95, 2.75, 0.68, 0.62),
        (2.90, 0.100, 90.0, 7.0, 0.0, 2.20, 2.05, 0.80, 0.56),
        (2.58, 0.145, 90.0, -8.0, 0.0, -0.95, 2.30, 0.68, 0.58),
        # Equatorial sweeping platter crests
        (2.54, 0.145, 16.0, 0.0, -7.0, 1.75, 2.95, 0.76, 0.62),
        (2.78, 0.115, 18.0, 22.0, -5.0, -0.80, 2.40, 0.68, 0.54),
        # 3D canted depth crests
        (2.60, 0.135, 86.0, 42.0, -6.0, 1.55, 2.65, 0.66, 0.52),
        (2.66, 0.125, 94.0, -44.0, 8.0, -1.10, 2.35, 0.62, 0.50),
    ]
    for rad, half_w, rx, ry, rz, a0, span, temp, alpha in hero_crests:
        rot = rot_matrix_xyz(rx, ry, rz)
        a1 = a0 + span
        rv, rc = feathered_arc_ribbon_tris(rad, half_w, a0, a1, 44, temp, clamp(temp - 0.24, 0.14, 0.78), alpha, 0.008)
        ctv.append(rv @ rot.T)
        ctc.append(rc)

        r_in = rad - half_w * 0.80
        r_out = rad + half_w * 0.80
        for r_rail in (r_in, r_out):
            ev = arc_line_strip(r_rail, a0, a1, 44) @ rot.T
            eu = np.linspace(0.0, 1.0, len(ev), dtype=np.float32)
            env = np.clip(np.sin(eu * np.pi), 0.0, 1.0) ** 0.35
            clv.append(ev)
            clc.append(make_rgba(jarvis_gold_gradient(np.full(len(ev), clamp(temp + 0.16, 0.44, 0.99), dtype=np.float32)), 0.94 * env))

        # Thick chunky rectangular gantry blocks + radial ladder rungs (lab frames 00:19-00:22!)
        n_rungs = max(20, int(span * 30 * profile.density))
        angs = np.linspace(a0 + 0.05, a1 - 0.05, n_rungs, dtype=np.float32)
        rung_v = np.empty((n_rungs * 2, 3), dtype=np.float32)
        rung_v[0::2, 0] = np.cos(angs) * r_in
        rung_v[0::2, 1] = 0.0
        rung_v[0::2, 2] = np.sin(angs) * r_in
        rung_v[1::2, 0] = np.cos(angs) * r_out
        rung_v[1::2, 1] = 0.0
        rung_v[1::2, 2] = np.sin(angs) * r_out
        clv.append(rung_v @ rot.T)
        clc.append(make_rgba(jarvis_gold_gradient(np.full(len(rung_v), clamp(temp + 0.14, 0.40, 0.98), dtype=np.float32)), 0.78))

        # Chunky glowing segmented brick-cells inside the gantry arch
        step_a = span / max(12, n_rungs // 2)
        for bi in range(max(10, n_rungs // 2)):
            if rng.random() < 0.35:
                continue
            ba0 = a0 + bi * step_a + step_a * 0.12
            ba1 = ba0 + step_a * float(rng.uniform(0.38, 0.74))
            bv, bc = tapered_arc_ribbon_tris(r_in + 0.015, r_out - 0.015, ba0, ba1, 1, clamp(temp + 0.14, 0.45, 0.98), temp, 0.62, 0.46, taper_ends=False)
            ctv.append(bv @ rot.T)
            ctc.append(bc)

    # Crisp segmented barcode platter blocks on the main & outer concentric ring-walls
    btv: List[np.ndarray] = []
    btc: List[np.ndarray] = []
    for r_idx in range(max(10, profile.barcode_rings // 2)):
        u = r_idx / max(1, (profile.barcode_rings // 2) - 1)
        rad = lerp(1.50, 2.70, u)
        fam = r_idx % 3
        if fam == 0:
            rot = rot_matrix_xyz(90.0 + float(rng.uniform(-6.0, 6.0)), float(rng.uniform(-10.0, 10.0)), float(rng.uniform(-5.0, 5.0)))
        elif fam == 1:
            rot = rot_matrix_xyz(16.0 + float(rng.uniform(-6.0, 6.0)), float(rng.uniform(0.0, 360.0)), -6.0 + float(rng.uniform(-6.0, 6.0)))
        else:
            sign = 1.0 if (r_idx % 2 == 0) else -1.0
            rot = rot_matrix_xyz(90.0 + float(rng.uniform(-10.0, 10.0)), sign * float(rng.uniform(30.0, 52.0)), float(rng.uniform(-8.0, 8.0)))

        n_ticks = int(lerp(52, 120, u) * profile.density)
        step = (2.0 * math.pi) / max(18, n_ticks)
        for t_i in range(n_ticks):
            if math.sin(t_i * 0.30 + r_idx * 1.7) < 0.0 and rng.random() < 0.76:
                continue
            a0 = t_i * step + step * 0.14
            a1 = a0 + step * float(rng.uniform(0.32, 0.74))
            tick_w = float(rng.uniform(0.038, 0.098))
            temp = clamp(lerp(0.84, 0.52, u) + float(rng.uniform(-0.06, 0.14)), 0.34, 0.98)
            alpha = lerp(0.66, 0.50, u) * float(rng.uniform(0.78, 1.25))
            bv, bc = tapered_arc_ribbon_tris(rad - tick_w * 0.5, rad + tick_w * 0.5, a0, a1, 2, temp, clamp(temp - 0.12, 0.20, 0.88), alpha, alpha * 0.70, taper_ends=False)
            btv.append(bv @ rot.T)
            btc.append(bc)

    return (
        HoloLayer(
            name="asymmetric_outer_crests_solid",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(ctv),
            colors=np.vstack(ctc),
            speed_y=-0.18,
            speed_x=0.02,
            breath_factor=0.055,
            shell_norm=0.92,
            group="crest",
        ),
        HoloLayer(
            name="asymmetric_outer_crests_lines",
            primitive=GL_LINES,
            vertices=np.vstack(clv),
            colors=np.vstack(clc),
            speed_y=-0.18,
            speed_x=0.02,
            line_width=1.85,
            glow_pass=True,
            glow_width=3.8,
            breath_factor=0.055,
            shell_norm=0.92,
            group="crest",
        ),
        HoloLayer(
            name="platter_barcode_blocks",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(btv),
            colors=np.vstack(btc),
            speed_y=0.26,
            speed_z=-0.02,
            breath_factor=0.05,
            shell_norm=0.68,
            group="rings",
        ),
    )


def _build_orbital_light_streaks_and_sparks(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[HoloLayer, HoloLayer]:
    """
    Layers 14 & 15: Crisp radial lightning-ticks & bright tangential streaks +
    sharp ring-node intersection sparks (ZERO foggy dust cloud!).
    """
    lv: List[np.ndarray] = []
    lc: List[np.ndarray] = []

    for i in range(profile.streak_count):
        if i % 2 == 0:
            rad = float(rng.choice([1.62, 1.92, 2.26, 2.58, 2.80])) + float(rng.uniform(-0.06, 0.06))
            ang = float(rng.uniform(0.0, 2.0 * math.pi))
            tick_len = float(rng.uniform(0.12, 0.34))
            rot = rot_matrix_xyz(90.0 + float(rng.uniform(-18.0, 18.0)), float(rng.uniform(-34.0, 34.0)), float(rng.uniform(-12.0, 12.0)))
            p0 = np.array([math.cos(ang) * rad, 0.0, math.sin(ang) * rad], dtype=np.float32) @ rot.T
            p1 = np.array([math.cos(ang) * (rad + tick_len), 0.0, math.sin(ang) * (rad + tick_len)], dtype=np.float32) @ rot.T
            lv.append(np.vstack((p0, p1)))
            lc.append(make_rgba(jarvis_gold_gradient(np.array([0.96, 0.52], dtype=np.float32)), np.array([0.90, 0.30], dtype=np.float32)))
        else:
            rad = float(rng.choice([1.60, 1.88, 2.22, 2.52]))
            rot = rot_matrix_xyz(16.0 + float(rng.uniform(-10.0, 10.0)), float(rng.uniform(0.0, 360.0)), float(rng.uniform(-10.0, 10.0)))
            a0 = float(rng.uniform(0.0, 2.0 * math.pi))
            sv = arc_line_strip(rad, a0, a0 + float(rng.uniform(0.16, 0.48)), 5) @ rot.T
            u = np.linspace(0.0, 1.0, len(sv), dtype=np.float32)
            lv.append(sv)
            lc.append(make_rgba(jarvis_gold_gradient(0.50 + 0.48 * u), 0.18 + 0.74 * (u ** 1.25)))

    streaks = HoloLayer(
        name="orbital_light_streaks",
        primitive=GL_LINES,
        vertices=np.vstack(lv),
        colors=np.vstack(lc),
        speed_y=0.34,
        speed_x=0.03,
        line_width=1.60,
        glow_pass=True,
        glow_width=3.2,
        breath_factor=0.05,
        shell_norm=0.78,
        group="crest",
    )

    n = max(1400, profile.spark_points // 4)
    shell_choices = np.array([0.46, 1.64, 1.92, 2.28, 2.64, 2.96], dtype=np.float32)
    probs = np.array([0.08, 0.18, 0.20, 0.24, 0.18, 0.12], dtype=np.float32)
    rad = rng.choice(shell_choices, size=n, p=probs) + rng.normal(0.0, 0.04, size=n).astype(np.float32)
    phi = np.arccos(rng.uniform(-1.0, 1.0, n).astype(np.float32))
    theta = rng.uniform(0.0, 2.0 * np.pi, n).astype(np.float32)
    sp_v = np.column_stack((rad * np.sin(phi) * np.cos(theta), rad * np.cos(phi), rad * np.sin(phi) * np.sin(theta))).astype(np.float32)
    t_norm = np.clip(0.94 - (rad - 0.35) / 3.40, 0.36, 0.99)
    sp_c = make_rgba(jarvis_gold_gradient(t_norm), 0.38 + 0.56 * (t_norm ** 1.15))

    sparks = HoloLayer(
        name="solar_micro_sparks",
        primitive=GL_POINTS,
        vertices=sp_v,
        colors=sp_c,
        speed_y=-0.16,
        speed_x=0.02,
        point_size=2.0,
        breath_factor=0.045,
        shell_norm=0.72,
        group="matrix",
    )
    return streaks, sparks


def build_movie_jarvis_hologram(profile: QualityProfile, seed: int = 2015) -> JarvisMovieHologram:
    rng = np.random.default_rng(seed)
    layers: List[HoloLayer] = []

    n_solid, n_edges = _build_transparent_nucleus(profile, rng)
    layers.extend([n_solid, n_edges])

    m_in, m_mid, m_out = _build_horizontal_data_bar_matrix_curtains(profile, rng)
    layers.extend([m_in, m_mid, m_out])

    ring_layers, orbit_rings = _build_concentric_hairline_rings_and_sweeping_arcs(profile, rng)
    layers.extend(ring_layers)

    c_solid, c_lines, bc_layer = _build_asymmetric_outer_crest_and_barcode_rings(profile, rng)
    layers.extend([c_solid, c_lines, bc_layer])

    streaks, sparks = _build_orbital_light_streaks_and_sparks(profile, rng)
    layers.extend([streaks, sparks])

    g_n = profile.glint_nodes
    g_pos = np.zeros((g_n, 3), dtype=np.float32)
    for i in range(g_n):
        rad, rot, _ = orbit_rings[i % len(orbit_rings)]
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        pt = np.array([math.cos(ang) * rad, 0.0, math.sin(ang) * rad], dtype=np.float32) @ rot.T
        g_pos[i] = pt
    g_sizes = rng.uniform(0.16, 0.38, g_n).astype(np.float32)
    g_phases = rng.uniform(0.0, 2.0 * math.pi, g_n).astype(np.float32)

    return JarvisMovieHologram(
        layers=layers,
        orbit_rings=orbit_rings,
        glint_pos=g_pos,
        glint_sizes=g_sizes,
        glint_phases=g_phases,
    )


# ============================================================================
# 6. LIVE VFX: CURVED COMETS, CIRCUITRY SURGES, RIPPLES & 3-PLANE VOICE CROWN
# ============================================================================


class OrbitalDataPulseSystem:
    SEGMENTS = 5

    def __init__(self, orbit_rings: List[Tuple[float, np.ndarray, float]], count: int, seed: int = 303) -> None:
        self.count = max(12, int(count))
        rng = np.random.default_rng(seed)

        r_idx = rng.integers(0, len(orbit_rings), size=self.count)
        self.radii = np.array([orbit_rings[i][0] for i in r_idx], dtype=np.float32)
        self.basis_u = np.array([orbit_rings[i][1][:, 0] for i in r_idx], dtype=np.float32)
        self.basis_v = np.array([orbit_rings[i][1][:, 2] for i in r_idx], dtype=np.float32)

        self.ang = rng.uniform(0.0, 2.0 * math.pi, size=self.count).astype(np.float32)
        self.spd = (
            rng.uniform(0.75, 2.50, size=self.count).astype(np.float32)
            * rng.choice([-1.0, 1.0], size=self.count).astype(np.float32)
        )
        self.arc_len = rng.uniform(0.16, 0.40, size=self.count).astype(np.float32)
        self.dir_sign = np.sign(self.spd).astype(np.float32)

        self._t_steps = np.linspace(0.0, 1.0, self.SEGMENTS + 1, dtype=np.float32)
        self.verts = np.zeros((self.count * self.SEGMENTS * 2, 3), dtype=np.float32)
        self.cols = np.zeros((self.count * self.SEGMENTS * 2, 4), dtype=np.float32)

    def update(self, dt: float, phys: BehaviorPhysics, voice_energy: float) -> None:
        self._last_phys = phys
        tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
        head_rgb = np.clip(GOLD_PALETTE["white_gold"] * tone, 0.0, 1.0)
        tail_rgb = np.clip(GOLD_PALETTE["stark_orange"] * tone, 0.0, 1.0)

        spd_mult = phys.pulse_speed * (1.0 + 0.60 * voice_energy)
        self.ang = (self.ang + self.spd * dt * spd_mult) % (2.0 * math.pi)

        offsets = (1.0 - self._t_steps[np.newaxis, :]) * (self.arc_len * self.dir_sign)[:, np.newaxis]
        ang_grid = self.ang[:, np.newaxis] - offsets
        ca = np.cos(ang_grid) * self.radii[:, np.newaxis]
        sa = np.sin(ang_grid) * self.radii[:, np.newaxis]

        pts = (
            ca[:, :, np.newaxis] * self.basis_u[:, np.newaxis, :]
            + sa[:, :, np.newaxis] * self.basis_v[:, np.newaxis, :]
        ).astype(np.float32)

        seg_v = np.empty((self.count, self.SEGMENTS, 2, 3), dtype=np.float32)
        seg_v[:, :, 0, :] = pts[:, :-1, :]
        seg_v[:, :, 1, :] = pts[:, 1:, :]
        self.verts = seg_v.reshape(-1, 3)

        w0 = self._t_steps[:-1]
        w1 = self._t_steps[1:]
        c0_rgb = tail_rgb[np.newaxis, :] * (1.0 - w0[:, np.newaxis]) + head_rgb[np.newaxis, :] * w0[:, np.newaxis]
        c1_rgb = tail_rgb[np.newaxis, :] * (1.0 - w1[:, np.newaxis]) + head_rgb[np.newaxis, :] * w1[:, np.newaxis]
        a0 = np.clip((0.06 + 0.90 * (w0 ** 1.6)) * phys.pulse_intensity, 0.0, 1.0)
        a1 = np.clip((0.06 + 0.90 * (w1 ** 1.6)) * phys.pulse_intensity, 0.0, 1.0)

        seg_c = np.empty((self.SEGMENTS, 2, 4), dtype=np.float32)
        seg_c[:, 0, :3] = c0_rgb
        seg_c[:, 0, 3] = a0
        seg_c[:, 1, :3] = c1_rgb
        seg_c[:, 1, 3] = a1
        self.cols = np.broadcast_to(seg_c[np.newaxis, :, :, :], (self.count, self.SEGMENTS, 2, 4)).reshape(-1, 4).copy()

    def draw(self) -> None:
        glVertexPointer(3, GL_FLOAT, 0, self.verts)
        glColorPointer(4, GL_FLOAT, 0, self.cols)
        glLineWidth(2.2)
        glDrawArrays(GL_LINES, 0, len(self.verts))


class CoreSurgeFilamentSystem:
    """
    Live Radial Lightning Strikes & High-Voltage Energy Spoke-Beams!
    Directly matched to the Animal Logic *Age of Ultron* J.A.R.V.I.S. close-up:
    crisp straight/slightly-crackling golden-orange radial lightning bolts & twin
    parallel laser-spokes firing from the hollow center iris ring (`r = 0.28`)
    outward through the concentric ring walls to the outer perimeter (`r = 2.86`),
    with ZERO organic neurons!
    """

    def __init__(self, count: int = 28) -> None:
        self.max_surges = count
        self._last_phys: Optional[BehaviorPhysics] = None
        self.rng = np.random.default_rng(7788)
        self.active: List[Dict[str, Any]] = []
        for _ in range(max(6, count // 2)):
            self._spawn(initial=True)

    def _spawn(self, initial: bool = False) -> None:
        # Pick a clean 3D radial direction (biased toward the visible spherical shell)
        theta = float(self.rng.uniform(0.0, 2.0 * math.pi))
        phi = math.acos(float(self.rng.uniform(-0.88, 0.88)))
        d = np.array([math.sin(phi) * math.cos(theta), math.cos(phi), math.sin(phi) * math.sin(theta)], dtype=np.float32)
        d /= max(1e-6, float(np.linalg.norm(d)))

        # Build an orthonormal perpendicular basis for sharp micro-lightning crackle offsets
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32) if abs(d[1]) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        u = np.cross(d, up)
        u /= max(1e-6, float(np.linalg.norm(u)))
        v = np.cross(d, u)

        r0 = float(self.rng.uniform(0.24, 0.42))
        r1 = float(self.rng.uniform(2.25, 2.92))
        n_segs = int(self.rng.integers(10, 16))
        radii = np.linspace(r0, r1, n_segs, dtype=np.float32)

        # Crisp lightning strike: straight radial spine with sharp electric micro-jags!
        is_lightning = self.rng.random() < 0.65
        jag_amp = float(self.rng.uniform(0.035, 0.085)) if is_lightning else 0.008
        pts = np.empty((n_segs, 3), dtype=np.float32)
        for k, rad in enumerate(radii):
            env = math.sin((k / max(1, n_segs - 1)) * math.pi)
            off_u = float(self.rng.uniform(-jag_amp, jag_amp)) * env
            off_v = float(self.rng.uniform(-jag_amp, jag_amp)) * env
            pts[k] = d * rad + u * off_u + v * off_v

        # Optional crisp short twin-rail or lightning fork off the main bolt
        fork_pts = None
        if is_lightning and self.rng.random() < 0.45:
            k_fork = int(self.rng.integers(n_segs // 3, (2 * n_segs) // 3))
            f_len = int(self.rng.integers(4, 7))
            f_dir = d * 0.88 + u * float(self.rng.uniform(-0.38, 0.38)) + v * float(self.rng.uniform(-0.38, 0.38))
            f_dir /= max(1e-6, float(np.linalg.norm(f_dir)))
            fork_pts = np.empty((f_len, 3), dtype=np.float32)
            base_p = pts[k_fork]
            for fk in range(f_len):
                step_d = fk * float(self.rng.uniform(0.14, 0.22))
                fork_pts[fk] = base_p + f_dir * step_d + u * float(self.rng.uniform(-0.04, 0.04))

        life = float(self.rng.uniform(0.32, 0.85))
        self.active.append({
            "pts": pts,
            "fork": fork_pts,
            "age": float(self.rng.uniform(0.0, life)) if initial else 0.0,
            "life": life,
            "temp": float(self.rng.uniform(0.84, 1.00)),
        })

    def update(self, dt: float, phys: BehaviorPhysics, voice_energy: float) -> None:
        keep: List[Dict[str, Any]] = []
        for s in self.active:
            s["age"] += dt
            if s["age"] < s["life"]:
                keep.append(s)
        self.active = keep

        spawn_prob = clamp((0.38 + phys.surge_rate * 0.45 + voice_energy * 0.65) * dt * 24.0, 0.0, 1.0)
        while len(self.active) < self.max_surges and (len(self.active) < 6 or self.rng.random() < spawn_prob):
            self._spawn(initial=False)
            if len(self.active) >= 10:
                break

    def draw(self, phys: Optional[BehaviorPhysics] = None, bloom_boost: float = 1.0) -> None:
        if not self.active:
            return
        p = phys or self._last_phys
        tr, tg, tb = (p.tone_r, p.tone_g, p.tone_b) if p is not None else (1.0, 0.94, 0.85)
        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_COLOR_ARRAY)
        glLineWidth(1.85)
        for s in self.active:
            u_age = s["age"] / max(1e-4, s["life"])
            fade = math.sin(clamp(u_age, 0.0, 1.0) * math.pi) ** 0.55
            alpha = clamp(0.88 * fade * bloom_boost, 0.0, 0.98)
            pts = s["pts"]
            # Hot incandescent white-gold lightning core
            glBegin(GL_LINE_STRIP)
            for k in range(len(pts)):
                u = k / max(1, len(pts) - 1)
                glColor4f(
                    clamp(1.0 * tr, 0.0, 1.0),
                    clamp(lerp(0.95, 0.62, u) * tg, 0.0, 1.0),
                    clamp(lerp(0.68, 0.14, u) * tb, 0.0, 1.0),
                    alpha * (1.0 - 0.25 * u),
                )
                glVertex3f(float(pts[k, 0]), float(pts[k, 1]), float(pts[k, 2]))
            glEnd()
            if s["fork"] is not None:
                fpts = s["fork"]
                glBegin(GL_LINE_STRIP)
                for k in range(len(fpts)):
                    u = k / max(1, len(fpts) - 1)
                    glColor4f(
                        clamp(1.0 * tr, 0.0, 1.0),
                        clamp(lerp(0.86, 0.48, u) * tg, 0.0, 1.0),
                        clamp(lerp(0.45, 0.06, u) * tb, 0.0, 1.0),
                        alpha * 0.72 * (1.0 - 0.35 * u),
                    )
                    glVertex3f(float(fpts[k, 0]), float(fpts[k, 1]), float(fpts[k, 2]))
                glEnd()
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)


def draw_live_energy_ripples(t: float, voice_energy: float, phys: BehaviorPhysics) -> None:
    tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
    rgb = np.clip(GOLD_PALETTE["solar_gold"] * tone, 0.0, 1.0)
    shell_r = 2.62 * phys.rings_scale

    for idx, (rx, rz, speed, phase) in enumerate(
        (
            (0.0, 0.0, 0.56, 0.0),
            (58.0, 22.0, -0.48, 2.1),
            (-44.0, -38.0, 0.42, 4.2),
        )
    ):
        u = ((t * speed * (0.85 + 0.6 * phys.speed_rings) + phase) % 2.0) - 1.0
        y = u * shell_r * 0.92
        r = math.sqrt(max(0.06, shell_r * shell_r - y * y))
        fade = max(0.0, 1.0 - abs(u)) ** 0.75
        alpha = clamp((0.14 + 0.36 * voice_energy + 0.24 * phys.ripple_amp) * fade, 0.0, 0.64)
        if alpha < 0.02:
            continue

        glPushMatrix()
        glRotatef(rx, 1.0, 0.0, 0.0)
        glRotatef(rz, 0.0, 0.0, 1.0)
        verts = arc_line_strip(r, 0.0, 2.0 * math.pi, 64, y_off=y)
        cols = make_rgba(np.tile(rgb, (len(verts), 1)), alpha)
        glVertexPointer(3, GL_FLOAT, 0, verts)
        glColorPointer(4, GL_FLOAT, 0, cols)
        glLineWidth(1.8 if idx == 0 else 1.4)
        glDrawArrays(GL_LINES, 0, len(verts))
        glPopMatrix()


def draw_voice_reactive_crown(t: float, voice_energy: float, bar_count: int, phys: BehaviorPhysics) -> None:
    tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
    c_in = np.clip(GOLD_PALETTE["white_gold"] * tone, 0.0, 1.0)
    c_out = np.clip(GOLD_PALETTE["stark_orange"] * tone, 0.0, 1.0)

    step = (2.0 * math.pi) / max(12, bar_count)
    half_da = step * 0.24

    for r_base, rx, rz, scale_len, shift in (
        (2.48, 12.0, -8.0, 0.58, 0.0),
        (2.74, -24.0, 16.0, 0.46, 2.1),
        (2.94, 36.0, 28.0, 0.36, 4.3),
    ):
        glPushMatrix()
        glRotatef(rx, 1.0, 0.0, 0.0)
        glRotatef(rz, 0.0, 0.0, 1.0)
        glRotatef(t * (14.0 if shift == 0.0 else (-11.0 if shift < 3.0 else 8.5)), 0.0, 1.0, 0.0)

        ang = np.linspace(0.0, 2.0 * math.pi, bar_count, endpoint=False, dtype=np.float32)
        wave = (
            0.46 * np.abs(np.sin(ang * 5.0 + t * 8.8 + shift))
            + 0.34 * np.abs(np.cos(ang * 13.0 - t * 14.5))
            + 0.20 * np.abs(np.sin(ang * 27.0 + t * 22.0))
        )
        bar_lens = (0.042 + (0.08 + scale_len * voice_energy) * wave).astype(np.float32)
        r_in = r_base * phys.crest_scale
        r_out = r_in + bar_lens

        a_l = ang - half_da
        a_r = ang + half_da
        p00 = np.column_stack((np.cos(a_l) * r_in, np.zeros(bar_count, dtype=np.float32), np.sin(a_l) * r_in))
        p01 = np.column_stack((np.cos(a_r) * r_in, np.zeros(bar_count, dtype=np.float32), np.sin(a_r) * r_in))
        p10 = np.column_stack((np.cos(a_l) * r_out, np.zeros(bar_count, dtype=np.float32), np.sin(a_l) * r_out))
        p11 = np.column_stack((np.cos(a_r) * r_out, np.zeros(bar_count, dtype=np.float32), np.sin(a_r) * r_out))

        verts = np.empty((bar_count * 6, 3), dtype=np.float32)
        verts[0::6] = p00
        verts[1::6] = p10
        verts[2::6] = p11
        verts[3::6] = p00
        verts[4::6] = p11
        verts[5::6] = p01

        a_in = clamp(0.24 + 0.64 * voice_energy, 0.0, 0.92)
        a_out = clamp(0.04 + 0.28 * voice_energy, 0.0, 0.52)
        col_in = np.array([c_in[0], c_in[1], c_in[2], a_in], dtype=np.float32)
        col_out = np.array([c_out[0], c_out[1], c_out[2], a_out], dtype=np.float32)

        cols = np.empty((bar_count * 6, 4), dtype=np.float32)
        cols[0::6] = col_in
        cols[1::6] = col_out
        cols[2::6] = col_out
        cols[3::6] = col_in
        cols[4::6] = col_out
        cols[5::6] = col_in

        glVertexPointer(3, GL_FLOAT, 0, verts)
        glColorPointer(4, GL_FLOAT, 0, cols)
        glDrawArrays(GL_TRIANGLES, 0, bar_count * 6)

        ring_v = arc_line_strip(r_in, 0.0, 2.0 * math.pi, bar_count)
        ring_c = make_rgba(np.tile(c_in, (len(ring_v), 1)), clamp(0.20 + 0.42 * voice_energy, 0.0, 0.72))
        glVertexPointer(3, GL_FLOAT, 0, ring_v)
        glColorPointer(4, GL_FLOAT, 0, ring_c)
        glLineWidth(1.3)
        glDrawArrays(GL_LINES, 0, len(ring_v))
        glPopMatrix()

    if voice_energy > 0.25:
        phase = (t * 1.35) % 1.0
        r_shock = (2.40 + phase * 1.15) * phys.crest_scale
        a_shock = (1.0 - phase) ** 1.6 * clamp(voice_energy * 0.52, 0.0, 0.52)
        sv, sc = feathered_arc_ribbon_tris(r_shock, 0.075, 0.0, 2.0 * math.pi, 64, 0.92, 0.48, a_shock, 0.005, taper_ends=False)
        glPushMatrix()
        glRotatef(12.0, 1.0, 0.0, 0.0)
        glRotatef(-8.0, 0.0, 0.0, 1.0)
        glVertexPointer(3, GL_FLOAT, 0, sv)
        glColorPointer(4, GL_FLOAT, 0, sc)
        glDrawArrays(GL_TRIANGLES, 0, len(sv))
        glPopMatrix()


def draw_optical_scan_ring(t: float, phys: BehaviorPhysics) -> None:
    if phys.scan_amp < 0.05:
        return
    y = math.sin(t * phys.scan_speed) * 2.15
    r = math.sqrt(max(0.08, 2.68 * 2.68 - y * y)) * phys.rings_scale
    verts = arc_line_strip(r, 0.0, 2.0 * math.pi, 72, y_off=y)
    tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
    rgb = np.clip(GOLD_PALETTE["solar_gold"] * tone, 0.0, 1.0)
    cols = make_rgba(np.tile(rgb, (len(verts), 1)), clamp(0.74 * phys.scan_amp, 0.0, 0.88))
    glVertexPointer(3, GL_FLOAT, 0, verts)
    glColorPointer(4, GL_FLOAT, 0, cols)
    glLineWidth(2.2)
    glDrawArrays(GL_LINES, 0, len(verts))


# ============================================================================
# 7. 598-EVENT PREDEFINED CATALOG + DUAL-CHANNEL LIVE STATE HUB (JSON + UDP)
# ============================================================================


SHOWCASE_EVENT_IDS = [
    "stt_listening",
    "tts_speaking",
    "light_on",
    "light_off",
    "main_door_locked",
    "weather_thunderstorm",
    "ai_deep_reasoning",
    "media_bass_drop",
    "sensor_smoke_sensor_smoke",
    "dev_build_success",
    "dev_build_failed",
    "scene_stark_showcase",
]


class PredefinedEventCatalog:
    """
    Loads `jarvis_events_catalog.json` (598+ predefined real-world conditions &
    reactions across STT, TTS, AI, Lighting, Security, Climate, Power, System,
    Network, Media, Notifications, Weather, Sensors, Developer, Scenes & UI).
    Provides O(1) lookup by event ID and by any changed JSON key/value pair!
    """

    def __init__(self, catalog_path: str = CATALOG_FILE) -> None:
        self.catalog_path = catalog_path
        self.events: List[Dict[str, Any]] = []
        self.by_id: Dict[str, Dict[str, Any]] = {}
        self.by_kv: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self._load()

    def _resolve_path(self) -> Optional[str]:
        candidates = [
            self.catalog_path,
            os.path.join(os.path.dirname(os.path.abspath(__file__)), self.catalog_path),
        ]
        for p in candidates:
            if os.path.exists(p):
                return p
        return None

    def _load(self) -> None:
        p = self._resolve_path()
        if p is None:
            return
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw = data.get("events", [])
            if isinstance(raw, list):
                for item in raw:
                    if not isinstance(item, dict) or "id" not in item:
                        continue
                    eid = str(item["id"]).lower()
                    self.events.append(item)
                    self.by_id[eid] = item
                    cond = item.get("condition", {})
                    if isinstance(cond, dict):
                        for ck, cv in cond.items():
                            self.by_kv[(str(ck).lower(), str(cv).lower())] = item
        except Exception as exc:
            print(f"[J.A.R.V.I.S. Catalog] Warning: failed to load {p}: {exc}")

    def match_event(self, payload: Dict[str, Any], changed_keys: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        # 1. Explicit event ID match
        ev_name = payload.get("event")
        if isinstance(ev_name, str) and ev_name.lower() in self.by_id:
            return self.by_id[ev_name.lower()]

        # 2. Priority match on keys that JUST CHANGED in jarvis_state.json (e.g. light: off -> on!)
        if changed_keys:
            for ck in changed_keys:
                val = payload.get(ck)
                if val is None:
                    continue
                hit = self.by_kv.get((str(ck).lower(), str(val).lower()))
                if hit is not None:
                    return hit

        # 3. Fallback scan across all condition keys in payload
        for ck, val in payload.items():
            if val is None or isinstance(val, (dict, list)):
                continue
            hit = self.by_kv.get((str(ck).lower(), str(val).lower()))
            if hit is not None:
                return hit
        return None


def _catalog_entry_to_signature(entry: Dict[str, Any]) -> Tuple[JarvisStateSignature, str, Optional[float]]:
    intensity_map = {"calm": 0, "low": 1, "active": 2, "high": 3, "peak": 4, "surge": 5}
    raw_mode = str(entry.get("trigger_mode", "idle")).lower()
    mode = raw_mode if raw_mode in COGNITIVE_MODES else "processing"
    cat = str(entry.get("category", "core")).lower()
    domain = cat if cat in SUBSYSTEM_DOMAINS else "core"
    pat = str(entry.get("pattern", "stark_sphere")).lower()
    if pat not in CHOREOGRAPHY_PATTERNS:
        pat = "stark_sphere"
    inten_raw = entry.get("intensity", 3)
    if isinstance(inten_raw, str):
        inten = intensity_map.get(inten_raw.lower(), 3)
    else:
        inten = int(clamp(float(inten_raw), 0.0, float(INTENSITY_LEVELS - 1)))
    tone = str(entry.get("tone", "stark_orange")).lower()
    if tone not in TONE_NAMES:
        tone = "stark_orange"
    sig = JarvisStateSignature(
        mode=mode,
        domain=domain,
        pattern=pat,
        intensity=inten,
        tone=tone,
        raw_event=str(entry.get("id", mode)),
    )
    desc = str(entry.get("description") or entry.get("id", "")).upper()
    label = f"[{cat.upper()}] {entry.get('id', '').upper()} — {desc}"
    va = entry.get("voice_amp")
    audio = float(va) if isinstance(va, (int, float)) and va > 0.0 else None
    return sig, label, audio


@dataclass
class SystemTelemetrySample:
    cpu_pct: float = 0.0
    ram_pct: float = 0.0
    disk_pct: float = 0.0
    disk_read_mbs: float = 0.0
    disk_write_mbs: float = 0.0
    net_down_mbps: float = 0.0
    net_up_mbps: float = 0.0
    battery_pct: float = 100.0
    battery_plugged: bool = True
    temp_c: float = 0.0
    proc_count: int = 0
    proc_delta: int = 0


class LiveTelemetrySampler:
    """Samples live PC CPU, RAM, Disk I/O, Disk usage, Network I/O, Battery, Temp & Processes via psutil."""

    def __init__(self) -> None:
        self._last_ts: float = time.monotonic()
        self._last_disk_r: int = 0
        self._last_disk_w: int = 0
        self._last_net_rx: int = 0
        self._last_net_tx: int = 0
        self._last_procs: int = 0
        self._initialized: bool = False
        self._last_disk_usage_ts: float = 0.0
        self._cached_disk_pct: float = 0.0

    def sample(self) -> SystemTelemetrySample:
        now = time.monotonic()
        dt = max(0.1, now - self._last_ts)
        self._last_ts = now
        s = SystemTelemetrySample()

        try:
            s.cpu_pct = clamp(float(psutil.cpu_percent(interval=None)), 0.0, 100.0)
        except Exception:
            pass

        try:
            vm = psutil.virtual_memory()
            s.ram_pct = clamp(float(getattr(vm, "percent", 0.0)), 0.0, 100.0)
        except Exception:
            pass

        # Disk space check every 10 seconds to keep overhead near zero
        if now - self._last_disk_usage_ts >= 10.0 or not self._initialized:
            self._last_disk_usage_ts = now
            try:
                root = os.path.abspath(os.sep)
                du = psutil.disk_usage(root)
                self._cached_disk_pct = clamp(float(getattr(du, "percent", 0.0)), 0.0, 100.0)
            except Exception:
                pass
        s.disk_pct = self._cached_disk_pct

        # Live Disk read/write MB/s
        try:
            dio = psutil.disk_io_counters()
            if dio is not None:
                rb = int(getattr(dio, "read_bytes", 0))
                wb = int(getattr(dio, "write_bytes", 0))
                if self._initialized:
                    s.disk_read_mbs = max(0.0, (rb - self._last_disk_r) / (1024.0 * 1024.0 * dt))
                    s.disk_write_mbs = max(0.0, (wb - self._last_disk_w) / (1024.0 * 1024.0 * dt))
                self._last_disk_r, self._last_disk_w = rb, wb
        except Exception:
            pass

        # Live Network download/upload Mbps
        try:
            nio = psutil.net_io_counters()
            if nio is not None:
                rx = int(getattr(nio, "bytes_recv", 0))
                tx = int(getattr(nio, "bytes_sent", 0))
                if self._initialized:
                    s.net_down_mbps = max(0.0, (rx - self._last_net_rx) * 8.0 / (1_000_000.0 * dt))
                    s.net_up_mbps = max(0.0, (tx - self._last_net_tx) * 8.0 / (1_000_000.0 * dt))
                self._last_net_rx, self._last_net_tx = rx, tx
        except Exception:
            pass

        # Battery & AC status
        try:
            bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
            if bat is not None:
                s.battery_pct = clamp(float(getattr(bat, "percent", 100.0)), 0.0, 100.0)
                s.battery_plugged = bool(getattr(bat, "power_plugged", True))
        except Exception:
            pass

        # Thermal sensors (if supported by OS)
        try:
            if hasattr(psutil, "sensors_temperatures"):
                temps = psutil.sensors_temperatures()
                if temps:
                    hi = 0.0
                    for entries in temps.values():
                        for ent in entries:
                            cur = getattr(ent, "current", None)
                            if isinstance(cur, (int, float)) and cur > hi:
                                hi = float(cur)
                    s.temp_c = clamp(hi, 0.0, 120.0)
        except Exception:
            pass

        # Active process count & sudden launch spike
        try:
            pc = len(psutil.pids()) if hasattr(psutil, "pids") else 0
            if self._initialized and pc > 0:
                s.proc_delta = max(0, pc - self._last_procs)
            s.proc_count = pc
            self._last_procs = pc
        except Exception:
            pass

        self._initialized = True
        return s


def evaluate_telemetry_auto_event(s: SystemTelemetrySample) -> Optional[str]:
    """Maps real-time PC hardware spikes to predefined catalog events (priority order)."""
    if s.cpu_pct >= 90.0:
        return "sys_cpu_critical"
    if s.temp_c >= 82.0:
        return "sys_temp_critical"
    if not s.battery_plugged and s.battery_pct <= 15.0:
        return "pwr_battery_critical_live"
    if s.ram_pct >= 90.0:
        return "sys_ram_critical"
    if (s.disk_read_mbs + s.disk_write_mbs) >= 65.0:
        return "sys_disk_io_burst"
    if s.net_down_mbps >= 20.0:
        return "net_download_burst"
    if s.net_up_mbps >= 10.0:
        return "net_upload_burst"
    if s.cpu_pct >= 72.0:
        return "sys_cpu_high"
    if s.ram_pct >= 78.0:
        return "sys_ram_high"
    if s.temp_c >= 72.0:
        return "sys_temp_warm"
    if s.proc_delta >= 15:
        return "sys_process_spike"
    if s.disk_pct >= 92.0:
        return "sys_disk_almost_full"
    if not s.battery_plugged and s.battery_pct <= 25.0:
        return "pwr_battery_low_live"
    return None


def apply_telemetry_to_physics(
    phys: BehaviorPhysics,
    s: SystemTelemetrySample,
    strength: float = 1.0,
) -> Tuple[float, float]:
    """
    Continuously modulates J.A.R.V.I.S. 3D motion, shell expansion, streak stretch,
    ripples, thermal tint, lightning rate, and ring speed from live PC telemetry.
    Returns (telemetry_lightning_mult, telemetry_ring_mult).
    """
    k = clamp(float(strength), 0.0, 2.0)
    if k <= 0.001:
        return 1.0, 1.0

    cpu_n = clamp(s.cpu_pct / 100.0, 0.0, 1.0)
    ram_n = clamp(s.ram_pct / 100.0, 0.0, 1.0)
    disk_n = clamp((s.disk_read_mbs + s.disk_write_mbs) / 80.0, 0.0, 1.0)
    net_n = clamp((s.net_down_mbps + s.net_up_mbps) / 25.0, 0.0, 1.0)
    temp_n = clamp((s.temp_c - 50.0) / 40.0, 0.0, 1.0) if s.temp_c > 0.0 else 0.0
    proc_n = clamp(s.proc_delta / 20.0, 0.0, 1.0)

    # CPU -> faster core/rings, brighter nucleus, sharper lightning & pulse frequency
    phys.speed_core *= 1.0 + 0.95 * cpu_n * k
    phys.breath_freq *= 1.0 + 0.70 * cpu_n * k
    phys.core_brightness = clamp(phys.core_brightness + 0.24 * cpu_n * k, 0.35, 1.55)

    # RAM -> expands matrix data-curtain shells & adds structural shell pressure/twist
    phys.matrix_scale *= 1.0 + 0.14 * max(0.0, ram_n - 0.35) * k
    phys.breath_amp *= 1.0 + 0.55 * ram_n * k
    phys.shell_twist += 10.0 * max(0.0, ram_n - 0.50) * k

    # Disk I/O -> stretches horizontal data streaks & boosts orbital data-ripple bursts
    phys.streak_stretch *= 1.0 + 0.85 * disk_n * k
    phys.ripple_amp = clamp(phys.ripple_amp + 0.45 * disk_n * k + 0.30 * proc_n * k, 0.0, 1.8)

    # Network I/O -> accelerates outer telemetry crest & expands outer scan aura
    phys.speed_crest *= 1.0 + 1.15 * net_n * k
    phys.crest_scale *= 1.0 + 0.10 * net_n * k
    phys.pulse_speed *= 1.0 + 0.85 * (0.5 * disk_n + 0.5 * net_n) * k

    # Temperature / Low Battery -> subtle fiery-amber thermal tint shift & calm battery-save pacing
    if temp_n > 0.1:
        phys.tone_r = clamp(phys.tone_r + 0.08 * temp_n * k, 0.0, 1.15)
        phys.tone_g = clamp(phys.tone_g - 0.14 * temp_n * k, 0.55, 1.0)
        phys.tone_b = clamp(phys.tone_b - 0.20 * temp_n * k, 0.40, 1.0)
    if not s.battery_plugged and s.battery_pct < 25.0:
        bat_save = 0.75 if s.battery_pct > 15.0 else 1.25
        phys.speed_rings *= bat_save

    t_light = 1.0 + (1.15 * cpu_n + 0.55 * disk_n + 0.45 * net_n + 0.60 * temp_n + 0.50 * proc_n) * k
    t_ring = 1.0 + (0.85 * cpu_n + 0.65 * disk_n + 0.75 * net_n) * k
    return clamp(t_light, 0.2, 4.0), clamp(t_ring, 0.2, 4.5)


@dataclass
class JsonEngineControls:
    quality: Optional[str] = None
    bloom: Optional[bool] = None
    glow_level: Optional[str] = None        # OFF / LOW / MEDIUM / HIGH / ULTRA
    glow_thickness: Optional[float] = None  # 0.2 .. 2.5 (or THIN/LOW/MEDIUM/HIGH/ULTRA)
    zoom: Optional[float] = None
    rot_x: Optional[float] = None
    rot_y: Optional[float] = None
    pan_x: Optional[float] = None
    pan_y: Optional[float] = None
    auto_orbit: Optional[bool] = None
    orbit_speed: Optional[float] = None
    fullscreen: Optional[bool] = None
    window_width: Optional[Any] = None   # int or "auto"
    window_height: Optional[Any] = None  # int or "auto"
    window_scale: Optional[float] = None
    paused: Optional[bool] = None
    lightning_rate: Optional[float] = None
    ring_speed: Optional[float] = None
    telemetry_reactive: Optional[bool] = None
    telemetry_auto_events: Optional[bool] = None
    telemetry_strength: Optional[float] = None
    reset_camera: bool = False
    exit_requested: bool = False
    revision: int = 0


_CONTROL_ONLY_KEYS = {
    "quality",
    "bloom",
    "glow",
    "glow_level",
    "glow_thickness",
    "zoom",
    "rot_x",
    "rot_y",
    "pan_x",
    "pan_y",
    "auto_orbit",
    "orbit_speed",
    "fullscreen",
    "window_width",
    "window_height",
    "window_scale",
    "paused",
    "lightning_rate",
    "ring_speed",
    "telemetry_reactive",
    "telemetry_auto_events",
    "telemetry_strength",
    "reset_camera",
    "exit",
    "text",
    "transcript",
}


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


class LiveJarvisStateHub:
    def __init__(self, state_path: str = STATE_FILE, udp_port: int = UDP_PORT, catalog_path: str = CATALOG_FILE) -> None:
        self.state_path = state_path
        self.udp_port = udp_port
        self.catalog = PredefinedEventCatalog(catalog_path)
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._last_json_state: Dict[str, Any] = {}
        self.signature = JarvisStateSignature()
        self.active_event_id: str = "stt_idle"
        self.transcript = f"J.A.R.V.I.S. 3D ONLINE — {len(self.catalog.events)} PREDEFINED EVENTS LOADED."
        self.audio_level: Optional[float] = None
        self.cpu_usage: float = 0.0
        self.telemetry = SystemTelemetrySample()
        self._telemetry_sampler = LiveTelemetrySampler()
        self._last_manual_event_ts: float = 0.0
        self._auto_telemetry_active: bool = False
        self._telemetry_auto_enabled: bool = True
        self.udp_active: bool = False
        self.event_lightning_rate: float = 1.0
        self.event_ring_speed: float = 1.0
        self.controls = JsonEngineControls()

    def _update_controls_locked(self, payload: Dict[str, Any], changed_keys: Optional[List[str]] = None) -> None:
        c = self.controls
        changed = False
        keys_to_check = set(changed_keys) if changed_keys is not None else set(payload.keys())

        if "quality" in keys_to_check and isinstance(payload.get("quality"), str):
            q = payload["quality"].strip().upper()
            if q in QUALITY_PROFILES:
                c.quality = q
                changed = True

        if "bloom" in keys_to_check:
            b = _parse_bool(payload.get("bloom"))
            if b is not None:
                c.bloom = b
                changed = True

        if "glow_level" in keys_to_check or "glow" in keys_to_check:
            gl_raw = payload.get("glow_level", payload.get("glow"))
            if isinstance(gl_raw, str):
                gl_up = gl_raw.strip().upper()
                if gl_up in GLOW_LEVEL_PRESETS:
                    c.glow_level = gl_up
                    c.bloom = (gl_up != "OFF")
                    changed = True
            elif isinstance(gl_raw, bool):
                c.bloom = gl_raw
                c.glow_level = "MEDIUM" if gl_raw else "OFF"
                changed = True

        if "glow_thickness" in keys_to_check:
            gt_raw = payload.get("glow_thickness")
            if isinstance(gt_raw, str) and gt_raw.strip().upper() in GLOW_THICKNESS_PRESETS:
                c.glow_thickness = GLOW_THICKNESS_PRESETS[gt_raw.strip().upper()]
                changed = True
            elif isinstance(gt_raw, (int, float)):
                c.glow_thickness = clamp(float(gt_raw), 0.20, 2.50)
                changed = True

        if "zoom" in keys_to_check:
            zv = payload.get("zoom")
            if isinstance(zv, str) and zv.strip().lower() in ("reset", "default", "auto"):
                c.zoom = DEFAULT_ZOOM_DIST
                changed = True
            elif isinstance(zv, (int, float)):
                c.zoom = clamp(float(zv), MIN_ZOOM_DIST, MAX_ZOOM_DIST)
                changed = True

        if "rot_x" in keys_to_check and isinstance(payload.get("rot_x"), (int, float)):
            c.rot_x = clamp(float(payload["rot_x"]), -85.0, 85.0)
            changed = True

        if "rot_y" in keys_to_check and isinstance(payload.get("rot_y"), (int, float)):
            c.rot_y = float(payload["rot_y"])
            changed = True

        if "pan_x" in keys_to_check and isinstance(payload.get("pan_x"), (int, float)):
            c.pan_x = clamp(float(payload["pan_x"]), -12.0, 12.0)
            changed = True

        if "pan_y" in keys_to_check and isinstance(payload.get("pan_y"), (int, float)):
            c.pan_y = clamp(float(payload["pan_y"]), -12.0, 12.0)
            changed = True

        if "auto_orbit" in keys_to_check:
            b = _parse_bool(payload.get("auto_orbit"))
            if b is not None:
                c.auto_orbit = b
                changed = True

        if "orbit_speed" in keys_to_check and isinstance(payload.get("orbit_speed"), (int, float)):
            c.orbit_speed = clamp(float(payload["orbit_speed"]), -90.0, 90.0)
            changed = True

        if "fullscreen" in keys_to_check:
            b = _parse_bool(payload.get("fullscreen"))
            if b is not None:
                c.fullscreen = b
                changed = True

        if "window_width" in keys_to_check:
            ww = payload.get("window_width")
            if isinstance(ww, str) and ww.strip().lower() == "auto":
                c.window_width = "auto"
                changed = True
            elif isinstance(ww, (int, float)) and int(ww) >= MIN_WINDOW_WIDTH:
                c.window_width = int(ww)
                changed = True

        if "window_height" in keys_to_check:
            wh = payload.get("window_height")
            if isinstance(wh, str) and wh.strip().lower() == "auto":
                c.window_height = "auto"
                changed = True
            elif isinstance(wh, (int, float)) and int(wh) >= MIN_WINDOW_HEIGHT:
                c.window_height = int(wh)
                changed = True

        if "window_scale" in keys_to_check and isinstance(payload.get("window_scale"), (int, float)):
            c.window_scale = clamp(float(payload["window_scale"]), 0.30, 1.0)
            changed = True

        if "paused" in keys_to_check:
            b = _parse_bool(payload.get("paused"))
            if b is not None:
                c.paused = b
                changed = True

        if "lightning_rate" in keys_to_check:
            lr = payload.get("lightning_rate")
            if lr is None:
                c.lightning_rate = None
                changed = True
            elif isinstance(lr, (int, float)):
                c.lightning_rate = clamp(float(lr), 0.0, 4.0)
                changed = True

        if "ring_speed" in keys_to_check:
            rs = payload.get("ring_speed")
            if rs is None:
                c.ring_speed = None
                changed = True
            elif isinstance(rs, (int, float)):
                c.ring_speed = clamp(float(rs), 0.0, 5.0)
                changed = True

        if "telemetry_reactive" in keys_to_check:
            b = _parse_bool(payload.get("telemetry_reactive"))
            if b is not None:
                c.telemetry_reactive = b
                changed = True

        if "telemetry_auto_events" in keys_to_check:
            b = _parse_bool(payload.get("telemetry_auto_events"))
            if b is not None:
                c.telemetry_auto_events = b
                self._telemetry_auto_enabled = b
                changed = True

        if "telemetry_strength" in keys_to_check and isinstance(payload.get("telemetry_strength"), (int, float)):
            c.telemetry_strength = clamp(float(payload["telemetry_strength"]), 0.0, 2.0)
            changed = True

        if "reset_camera" in keys_to_check and _parse_bool(payload.get("reset_camera")) is True:
            c.reset_camera = True
            changed = True

        if "exit" in keys_to_check and _parse_bool(payload.get("exit")) is True:
            c.exit_requested = True
            changed = True

        if changed:
            c.revision += 1

    def apply_payload(self, payload: Dict[str, Any], changed_keys: Optional[List[str]] = None) -> None:
        # 1. Always process JSON engine controls first
        with self._lock:
            self._update_controls_locked(payload, changed_keys=changed_keys)

        # 2. Check if any non-control state/event keys were included or changed
        effective_keys = changed_keys if changed_keys else list(payload.keys())
        has_state_keys = any(k not in _CONTROL_ONLY_KEYS for k in effective_keys)
        if not has_state_keys:
            raw_audio = payload.get("audio_level", payload.get("audio"))
            if isinstance(raw_audio, (int, float)):
                with self._lock:
                    self.audio_level = clamp(float(raw_audio), 0.0, 1.0)
            return

        # 3. Match predefined catalog event (prioritizing keys that just changed, e.g. light: off -> on)
        matched = self.catalog.match_event(payload, changed_keys=changed_keys)
        if matched is not None:
            sig, label, cat_audio = _catalog_entry_to_signature(matched)
            # Allow explicit JSON overrides on top of matched catalog event
            pat_ov = payload.get("pattern")
            if isinstance(pat_ov, str) and pat_ov.lower() in CHOREOGRAPHY_PATTERNS:
                sig = JarvisStateSignature(
                    mode=sig.mode,
                    domain=sig.domain,
                    pattern=pat_ov.lower(),
                    intensity=sig.intensity,
                    tone=sig.tone,
                    raw_event=sig.raw_event,
                )
            tone_ov = payload.get("tone")
            if isinstance(tone_ov, str) and tone_ov.lower() in TONE_NAMES:
                sig = JarvisStateSignature(
                    mode=sig.mode,
                    domain=sig.domain,
                    pattern=sig.pattern,
                    intensity=sig.intensity,
                    tone=tone_ov.lower(),
                    raw_event=sig.raw_event,
                )
            inten_ov = payload.get("intensity")
            if isinstance(inten_ov, (int, float)):
                sig = JarvisStateSignature(
                    mode=sig.mode,
                    domain=sig.domain,
                    pattern=sig.pattern,
                    intensity=int(clamp(float(inten_ov), 0.0, float(INTENSITY_LEVELS - 1))),
                    tone=sig.tone,
                    raw_event=sig.raw_event,
                )
            txt = str(payload.get("text") or payload.get("transcript") or label)
            raw_audio = payload.get("audio_level", payload.get("audio"))
            audio = clamp(float(raw_audio), 0.0, 1.0) if isinstance(raw_audio, (int, float)) else cat_audio
            ev_lr = float(matched.get("lightning_rate", 1.0)) if isinstance(matched.get("lightning_rate"), (int, float)) else 1.0
            ev_rs = float(matched.get("ring_speed", 1.0)) if isinstance(matched.get("ring_speed"), (int, float)) else 1.0
            with self._lock:
                self.signature = sig
                self.active_event_id = str(matched.get("id", sig.raw_event))
                self.transcript = txt
                self.audio_level = audio
                self.event_lightning_rate = clamp(ev_lr, 0.1, 4.0)
                self.event_ring_speed = clamp(ev_rs, 0.1, 5.0)
                self._last_manual_event_ts = time.monotonic()
                self._auto_telemetry_active = False
            return

        # 4. Fallback to compositional 76,800-state resolver
        sig, txt, audio = resolve_event_payload(payload)
        with self._lock:
            self.signature = sig
            self.active_event_id = sig.raw_event
            if txt is not None:
                self.transcript = txt
            self.audio_level = audio
            self.event_lightning_rate = 1.0
            self.event_ring_speed = 1.0
            self._last_manual_event_ts = time.monotonic()
            self._auto_telemetry_active = False

    def trigger_catalog_event(self, event_id: str) -> bool:
        entry = self.catalog.by_id.get(event_id.lower())
        if entry is None:
            return False
        sig, label, audio = _catalog_entry_to_signature(entry)
        ev_lr = float(entry.get("lightning_rate", 1.0)) if isinstance(entry.get("lightning_rate"), (int, float)) else 1.0
        ev_rs = float(entry.get("ring_speed", 1.0)) if isinstance(entry.get("ring_speed"), (int, float)) else 1.0
        with self._lock:
            self.signature = sig
            self.active_event_id = str(entry.get("id", event_id))
            self.transcript = label
            self.audio_level = audio
            self.event_lightning_rate = clamp(ev_lr, 0.1, 4.0)
            self.event_ring_speed = clamp(ev_rs, 0.1, 5.0)
        return True

    def set_signature(self, sig: JarvisStateSignature, transcript: Optional[str] = None) -> None:
        with self._lock:
            self.signature = sig
            self.active_event_id = sig.raw_event
            self.audio_level = None
            if transcript is not None:
                self.transcript = transcript

    def snapshot(self) -> Tuple[JarvisStateSignature, str, Optional[float], SystemTelemetrySample, float, float, JsonEngineControls]:
        with self._lock:
            ctrl_copy = JsonEngineControls(
                quality=self.controls.quality,
                bloom=self.controls.bloom,
                glow_level=self.controls.glow_level,
                glow_thickness=self.controls.glow_thickness,
                zoom=self.controls.zoom,
                rot_x=self.controls.rot_x,
                rot_y=self.controls.rot_y,
                pan_x=self.controls.pan_x,
                pan_y=self.controls.pan_y,
                auto_orbit=self.controls.auto_orbit,
                orbit_speed=self.controls.orbit_speed,
                fullscreen=self.controls.fullscreen,
                window_width=self.controls.window_width,
                window_height=self.controls.window_height,
                window_scale=self.controls.window_scale,
                paused=self.controls.paused,
                lightning_rate=self.controls.lightning_rate,
                ring_speed=self.controls.ring_speed,
                telemetry_reactive=self.controls.telemetry_reactive,
                telemetry_auto_events=self.controls.telemetry_auto_events,
                telemetry_strength=self.controls.telemetry_strength,
                reset_camera=self.controls.reset_camera,
                exit_requested=self.controls.exit_requested,
                revision=self.controls.revision,
            )
            # Consume one-shot camera/position overrides so mouse drag/zoom never snaps back on later JSON updates
            self.controls.zoom = None
            self.controls.rot_x = None
            self.controls.rot_y = None
            self.controls.pan_x = None
            self.controls.pan_y = None
            self.controls.reset_camera = False
            return (
                self.signature,
                self.transcript,
                self.audio_level,
                self.telemetry,
                self.event_lightning_rate,
                self.event_ring_speed,
                ctrl_copy,
            )

    def start(self) -> None:
        if not os.path.exists(self.state_path):
            try:
                with open(self.state_path, "w", encoding="utf-8") as f:
                    json.dump(
                        {
                            "event": "stt_idle",
                            "stt": "idle",
                            "tts": "idle",
                            "ai_state": "idle",
                            "light": "on",
                            "main_door": "locked",
                            "ac": "auto",
                            "wifi": "connected",
                            "weather": "clear_day",
                            "audio_level": 0.0,
                            "quality": "HIGH",
                            "bloom": True,
                            "glow_level": "MEDIUM",
                            "glow_thickness": 0.68,
                            "zoom": DEFAULT_ZOOM_DIST,
                            "pan_x": 0.0,
                            "pan_y": 0.0,
                            "auto_orbit": True,
                            "orbit_speed": 6.2,
                            "fullscreen": False,
                            "window_width": "auto",
                            "window_height": "auto",
                            "window_scale": DEFAULT_WINDOW_SCALE,
                            "telemetry_reactive": True,
                            "telemetry_auto_events": True,
                            "telemetry_strength": 1.0,
                            "paused": False,
                            "exit": False,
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
            if now - last_cpu >= 0.4:
                last_cpu = now
                try:
                    sample = self._telemetry_sampler.sample()
                    auto_ev = evaluate_telemetry_auto_event(sample)
                    with self._lock:
                        self.cpu_usage = sample.cpu_pct
                        self.telemetry = sample
                        allow_auto = self._telemetry_auto_enabled and ((now - self._last_manual_event_ts) >= 12.0)
                    if allow_auto:
                        if auto_ev is not None and auto_ev != self.active_event_id:
                            if self.trigger_catalog_event(auto_ev):
                                with self._lock:
                                    self._auto_telemetry_active = True
                        elif auto_ev is None and self._auto_telemetry_active:
                            self.trigger_catalog_event("stt_idle")
                            with self._lock:
                                self._auto_telemetry_active = False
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
                            changed = [k for k, v in data.items() if self._last_json_state.get(k) != v]
                            self._last_json_state = dict(data)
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
            self.udp_active = True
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
                        changed = [k for k, v in data.items() if self._last_json_state.get(k) != v]
                        self._last_json_state.update(data)
                        self.apply_payload(data, changed_keys=changed)
                except Exception:
                    pass
        except OSError:
            self.udp_active = False
        finally:
            try:
                sock.close()
            except OSError:
                pass


def compute_camera_basis(rot_x_deg: float, rot_y_deg: float) -> Tuple[np.ndarray, np.ndarray]:
    rx = math.radians(-rot_x_deg)
    ry = math.radians(-rot_y_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    right = np.array([cy, 0.0, -sy], dtype=np.float32)
    up = np.array([sy * sx, cx, cy * sx], dtype=np.float32)
    return right, up


def draw_billboard(
    center: Tuple[float, float, float],
    right: np.ndarray,
    up: np.ndarray,
    half_w: float,
    half_h: float,
    rgba: Tuple[float, float, float, float],
) -> None:
    cx, cy, cz = center
    rx, ry, rz = float(right[0]) * half_w, float(right[1]) * half_w, float(right[2]) * half_w
    ux, uy, uz = float(up[0]) * half_h, float(up[1]) * half_h, float(up[2]) * half_h
    glColor4f(*rgba)
    glTexCoord2f(0.0, 0.0)
    glVertex3f(cx - rx - ux, cy - ry - uy, cz - rz - uz)
    glTexCoord2f(1.0, 0.0)
    glVertex3f(cx + rx - ux, cy + ry - uy, cz + rz - uz)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(cx + rx + ux, cy + ry + uy, cz + rz + uz)
    glTexCoord2f(0.0, 1.0)
    glVertex3f(cx - rx + ux, cy - ry + uy, cz - rz + uz)


def detect_screen_window_size(scale: float = DEFAULT_WINDOW_SCALE) -> Tuple[int, int]:
    """Auto-detect the user's PC monitor resolution and compute a clean adaptive window size."""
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
# 9. MAIN 4K MOVIE-MATCHED J.A.R.V.I.S. 3D ENGINE (100% JSON-CONTROLLED)
# ============================================================================


class OrganicLifeEngine:
    """
    Subtle, non-repeating motion dynamics: aperiodic breathing, gentle attention
    micro-glances, natural rotational cadence easing, and speech phrasing.
    """

    def __init__(self) -> None:
        self._rng = random.Random()
        self.gaze_x: float = 0.0
        self.gaze_y: float = 0.0
        self.gaze_z: float = 0.0
        self._target_gx: float = 0.0
        self._target_gy: float = 0.0
        self._target_gz: float = 0.0
        self._next_glance_t: float = 2.4
        self.cadence: float = 1.0
        self._target_cadence: float = 1.0
        self._next_cadence_t: float = 3.1

    def update(self, t: float, dt: float) -> Tuple[float, float, float]:
        if t >= self._next_glance_t:
            self._next_glance_t = t + self._rng.uniform(2.6, 6.2)
            self._target_gx = self._rng.uniform(-5.5, 5.5)
            self._target_gy = self._rng.uniform(-7.0, 7.0)
            self._target_gz = self._rng.uniform(-4.5, 4.5)

        if t >= self._next_cadence_t:
            self._next_cadence_t = t + self._rng.uniform(2.2, 5.4)
            self._target_cadence = self._rng.uniform(0.76, 1.24)

        k_gaze = 1.0 - math.exp(-1.45 * dt)
        self.gaze_x = lerp(self.gaze_x, self._target_gx, k_gaze)
        self.gaze_y = lerp(self.gaze_y, self._target_gy, k_gaze)
        self.gaze_z = lerp(self.gaze_z, self._target_gz, k_gaze)

        k_cad = 1.0 - math.exp(-1.10 * dt)
        self.cadence = lerp(self.cadence, self._target_cadence, k_cad)

        # Aperiodic 3-axis hover (golden-ratio harmonics never visibly loop)
        hx = 0.028 * math.sin(t * 0.53 + 0.4) + 0.014 * math.sin(t * 0.858 + 2.1)
        hy = 0.055 * math.sin(t * 0.89) + 0.026 * math.sin(t * 1.44 + 1.3) + 0.011 * math.sin(t * 0.34 + 2.9)
        hz = 0.022 * math.sin(t * 0.47 + 1.7)
        return hx, hy, hz

    @staticmethod
    def breath(t: float, freq: float, amp: float) -> float:
        w = (
            0.62 * math.sin(t * freq)
            + 0.26 * math.sin(t * freq * 1.61803 + 1.15)
            + 0.12 * math.sin(t * freq * 0.38197 + 2.45)
        )
        return w * amp

    @staticmethod
    def speech_envelope(t: float, base_amp: float) -> float:
        # Natural syllable bursts with brief conversational pauses between phrases
        phrase = 0.5 + 0.5 * math.sin(t * 1.85 + 0.4 * math.sin(t * 0.63))
        syllable = 0.48 + 0.34 * math.sin(t * 9.8 + math.sin(t * 2.7)) + 0.18 * math.sin(t * 19.3)
        u = clamp((phrase - 0.18) / (0.55 - 0.18), 0.0, 1.0)
        gate = u * u * (3.0 - 2.0 * u)
        return clamp(base_amp * syllable * (0.22 + 0.78 * gate), 0.0, 1.0)


class JarvisMovieEngine:
    def __init__(self, initial_quality: str = "HIGH") -> None:
        self.width = 0
        self.height = 0
        self._windowed_size: Tuple[int, int] = (960, 600)
        self._window_scale: float = DEFAULT_WINDOW_SCALE
        self.fullscreen = False
        self.quality_idx = QUALITY_ORDER.index(initial_quality) if initial_quality in QUALITY_ORDER else 2

        self.auto_orbit = True
        self.orbit_speed = 6.2
        self.show_bloom = True
        self.glow_level = "MEDIUM"
        self.glow_thickness = 0.68
        self.telemetry_reactive = True
        self.telemetry_strength = 1.0
        self.paused = False

        self.cam_dist = DEFAULT_ZOOM_DIST
        self.cam_dist_target = DEFAULT_ZOOM_DIST
        self.cam_rot_x = 10.0
        self.cam_rot_y = 0.0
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
        self.life = OrganicLifeEngine()
        self.bloom = HardwareOpticalBloomPass()

        self.holo: Optional[JarvisMovieHologram] = None
        self.pulses: Optional[OrbitalDataPulseSystem] = None
        self.surges: Optional[CoreSurgeFilamentSystem] = None
        self.rot_y: List[float] = []
        self.rot_x: List[float] = []
        self.rot_z: List[float] = []

        self.nucleus_tex: int = 0
        self.glint_tex: int = 0
        self._last_ctrl_rev: int = -1

    def _setup_gl(self) -> None:
        glViewport(0, 0, max(1, self.width), max(1, self.height))
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_LINE_SMOOTH)
        glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)
        glEnable(GL_POINT_SMOOTH)
        glHint(GL_POINT_SMOOTH_HINT, GL_NICEST)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)

    def _build_textures(self) -> None:
        old = [t for t in (self.nucleus_tex, self.glint_tex) if t]
        if old:
            try:
                glDeleteTextures(old)
            except Exception:
                pass
        self.nucleus_tex = create_compact_nucleus_glow_texture(128)
        self.glint_tex = create_horizontal_streak_glint_texture(64)

    def _load_quality(self, quality_name: str) -> None:
        if self.holo is not None:
            for layer in self.holo.layers:
                layer.release_vbo()

        profile = QUALITY_PROFILES[quality_name]
        print(f"[J.A.R.V.I.S. v1.0] Initializing {profile.name} profile...")
        self._build_textures()
        self.holo = build_movie_jarvis_hologram(profile)
        for layer in self.holo.layers:
            layer.upload_vbo()

        self.pulses = OrbitalDataPulseSystem(self.holo.orbit_rings, count=profile.pulse_count)
        self.surges = CoreSurgeFilamentSystem(count=profile.surge_count)
        n = len(self.holo.layers)
        self.rot_y = [0.0] * n
        self.rot_x = [0.0] * n
        self.rot_z = [0.0] * n
        total_v = sum(l.vertex_count for l in self.holo.layers)
        print(
            f"[J.A.R.V.I.S. v1.0] Ready: {n} layers, {total_v:,} vertices, {len(self.hub.catalog.events)} events."
        )

    def _apply_display_mode(self, width: int, height: int, fullscreen: bool) -> None:
        self.fullscreen = fullscreen
        flags = DOUBLEBUF | OPENGL | (FULLSCREEN if fullscreen else RESIZABLE)
        if fullscreen:
            try:
                info = pygame.display.Info()
                fw = int(getattr(info, "current_w", 0) or 0)
                fh = int(getattr(info, "current_h", 0) or 0)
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
        self.nucleus_tex = self.glint_tex = 0
        self.bloom.tex_id = None
        self.bloom.failed = False
        self._build_textures()
        if self.holo is not None:
            for layer in self.holo.layers:
                layer.vbo_pos = None
                layer.vbo_col = None
                layer.vbo_glow_col = None
                layer.upload_vbo()

    def _apply_json_controls(self, ctrl: JsonEngineControls) -> bool:
        """Apply all live JSON engine controls. Returns False if exit was requested."""
        if ctrl.exit_requested:
            return False
        if ctrl.revision == self._last_ctrl_rev:
            return True
        self._last_ctrl_rev = ctrl.revision

        if ctrl.quality is not None and ctrl.quality in QUALITY_ORDER:
            new_idx = QUALITY_ORDER.index(ctrl.quality)
            if new_idx != self.quality_idx:
                self.quality_idx = new_idx
                self._load_quality(ctrl.quality)

        if ctrl.glow_level is not None and ctrl.glow_level in GLOW_LEVEL_PRESETS:
            self.glow_level = ctrl.glow_level
            self.show_bloom = (ctrl.glow_level != "OFF")

        if ctrl.bloom is not None:
            self.show_bloom = ctrl.bloom
            if not ctrl.bloom:
                self.glow_level = "OFF"
            elif self.glow_level == "OFF":
                self.glow_level = "MEDIUM"

        if ctrl.glow_thickness is not None:
            self.glow_thickness = clamp(ctrl.glow_thickness, 0.20, 2.50)

        if ctrl.auto_orbit is not None:
            self.auto_orbit = ctrl.auto_orbit

        if ctrl.orbit_speed is not None:
            self.orbit_speed = ctrl.orbit_speed

        if ctrl.telemetry_reactive is not None:
            self.telemetry_reactive = ctrl.telemetry_reactive

        if ctrl.telemetry_strength is not None:
            self.telemetry_strength = clamp(ctrl.telemetry_strength, 0.0, 2.0)

        if ctrl.paused is not None:
            self.paused = ctrl.paused

        if ctrl.reset_camera:
            self.cam_dist_target = DEFAULT_ZOOM_DIST
            self.cam_rot_x = 10.0
            self.cam_rot_y = 0.0
            self.cam_vel_x = 0.0
            self.cam_vel_y = 0.0
            self.pan_x_target = 0.0
            self.pan_y_target = 0.0

        if ctrl.zoom is not None:
            self.cam_dist_target = clamp(ctrl.zoom, MIN_ZOOM_DIST, MAX_ZOOM_DIST)

        if ctrl.rot_x is not None:
            self.cam_rot_x = clamp(ctrl.rot_x, -85.0, 85.0)
            self.cam_vel_x = 0.0

        if ctrl.rot_y is not None:
            self.cam_rot_y = ctrl.rot_y
            self.cam_vel_y = 0.0

        if ctrl.pan_x is not None:
            self.pan_x_target = clamp(ctrl.pan_x, -12.0, 12.0)

        if ctrl.pan_y is not None:
            self.pan_y_target = clamp(ctrl.pan_y, -12.0, 12.0)

        # Dynamic screen sizing / fullscreen via JSON
        if ctrl.window_scale is not None:
            self._window_scale = ctrl.window_scale

        want_fs = self.fullscreen if ctrl.fullscreen is None else ctrl.fullscreen
        auto_w, auto_h = detect_screen_window_size(self._window_scale)
        target_w = self._windowed_size[0]
        target_h = self._windowed_size[1]
        if ctrl.window_width == "auto":
            target_w = auto_w
        elif isinstance(ctrl.window_width, int):
            target_w = max(MIN_WINDOW_WIDTH, ctrl.window_width)
        if ctrl.window_height == "auto":
            target_h = auto_h
        elif isinstance(ctrl.window_height, int):
            target_h = max(MIN_WINDOW_HEIGHT, ctrl.window_height)

        size_changed = (not want_fs) and (target_w != self.width or target_h != self.height)
        if want_fs != self.fullscreen or size_changed:
            self._apply_display_mode(target_w, target_h, want_fs)

        return True

    def _apply_zoom_step(self, wheel_delta: float) -> None:
        factor = math.pow(0.86, wheel_delta)
        self.cam_dist_target = clamp(self.cam_dist_target * factor, MIN_ZOOM_DIST, MAX_ZOOM_DIST)

    def _handle_events(self) -> bool:
        """OS window events + smooth mouse controls (Left-Drag rotate, Right/Middle-Drag move/pan, Scroll zoom). Zero keyboard controls."""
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
                self._apply_zoom_step(float(ev.y))
            elif ev.type == MOUSEBUTTONDOWN:
                if ev.button == 1:
                    self.left_down = True
                elif ev.button in (2, 3):
                    self.right_down = True
                elif MOUSEWHEEL_EVENT is None and ev.button == 4:
                    self._apply_zoom_step(1.0)
                elif MOUSEWHEEL_EVENT is None and ev.button == 5:
                    self._apply_zoom_step(-1.0)
            elif ev.type == MOUSEBUTTONUP:
                if ev.button == 1:
                    self.left_down = False
                elif ev.button in (2, 3):
                    self.right_down = False
            elif ev.type == MOUSEMOTION:
                if self.left_down:
                    self.cam_vel_x = ev.rel[1] * 0.34
                    self.cam_vel_y = ev.rel[0] * 0.34
                    self.cam_rot_x = clamp(self.cam_rot_x + self.cam_vel_x, -85.0, 85.0)
                    self.cam_rot_y += self.cam_vel_y
                elif self.right_down:
                    pan_scale = max(0.0012, self.cam_dist * 0.00145)
                    self.pan_x_target = clamp(self.pan_x_target + ev.rel[0] * pan_scale, -12.0, 12.0)
                    self.pan_y_target = clamp(self.pan_y_target - ev.rel[1] * pan_scale, -12.0, 12.0)
        return True

    def _group_speed_and_scale(self, group: str) -> Tuple[float, float]:
        if group == "core":
            return self.physics.speed_core, self.physics.core_scale
        if group == "matrix":
            return self.physics.speed_matrix, self.physics.matrix_scale
        if group == "rings":
            return self.physics.speed_rings, self.physics.rings_scale
        return self.physics.speed_crest, self.physics.crest_scale

    def _render_nucleus_and_horizontal_glints(self, t: float, breath: float, voice_energy: float) -> None:
        """
        Hollow concentric iris center + crisp horizontal golden-white data-streak glints
        matching frames 00:16, 00:20, 00:54, 00:56, and 01:02.
        """
        assert self.holo is not None
        right, up = compute_camera_basis(self.cam_rot_x, self.cam_rot_y)
        tr, tg, tb = self.physics.tone_r, self.physics.tone_g, self.physics.tone_b
        br = self.physics.core_brightness

        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_COLOR_ARRAY)
        glEnable(GL_TEXTURE_2D)

        glBindTexture(GL_TEXTURE_2D, self.glint_tex)
        g_pos = self.holo.glint_pos
        g_sizes = self.holo.glint_sizes
        g_phases = self.holo.glint_phases
        orbit_ang = math.radians(t * 14.0 * self.physics.speed_rings)
        co, so = math.cos(orbit_ang), math.sin(orbit_ang)

        sx_m = self.physics.morph_sx * self.physics.rings_scale
        sy_m = self.physics.morph_sy * self.physics.rings_scale
        sz_m = self.physics.morph_sz * self.physics.rings_scale
        h_stretch = self.physics.streak_stretch * (1.0 + 0.35 * voice_energy)

        glBegin(GL_QUADS)
        for i in range(len(g_pos)):
            ph = float(g_phases[i])
            px, py, pz = float(g_pos[i, 0]), float(g_pos[i, 1]), float(g_pos[i, 2])
            rx = (px * co + pz * so) * sx_m
            ry = py * sy_m
            rz = (-px * so + pz * co) * sz_m
            tw = 0.22 + 0.78 * (0.5 + 0.5 * math.sin(t * 3.8 + ph))
            sz = float(g_sizes[i]) * (0.75 + 0.42 * tw)
            draw_billboard(
                (rx, ry, rz),
                right,
                up,
                sz * 1.65 * h_stretch,
                sz * 0.42,
                (
                    clamp(1.0 * tr, 0.0, 1.0),
                    clamp(0.76 * tg, 0.0, 1.0),
                    clamp(0.24 * tb, 0.0, 1.0),
                    clamp(0.68 * tw * br, 0.0, 0.94),
                ),
            )
        glEnd()

        glBindTexture(GL_TEXTURE_2D, 0)
        glDisable(GL_TEXTURE_2D)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)

    def run(self) -> None:
        pygame.init()
        init_w, init_h = detect_screen_window_size(self._window_scale)
        self.width, self.height = init_w, init_h
        self._windowed_size = (init_w, init_h)
        pygame.display.set_mode((self.width, self.height), DOUBLEBUF | OPENGL | RESIZABLE)
        pygame.display.set_caption("J.A.R.V.I.S. 3D v1.0")

        self._setup_gl()
        self._load_quality(QUALITY_ORDER[self.quality_idx])
        self.hub.start()

        clock = pygame.time.Clock()
        sim_time = 0.0
        print(
            f"[J.A.R.V.I.S. v1.0] Window {self.width}x{self.height} | Watching {STATE_FILE} & UDP :{UDP_PORT}"
        )

        try:
            running = True
            while running:
                dt_raw = min(clock.tick(TARGET_FPS) / 1000.0, 0.05)

                running = self._handle_events()
                if not running:
                    break

                sig, _transcript, ext_audio, telem, ev_lr, ev_rs, ctrl = self.hub.snapshot()
                if not self._apply_json_controls(ctrl):
                    break

                dt = 0.0 if self.paused else dt_raw
                sim_time += dt

                cam_k = 1.0 - math.exp(-9.0 * dt_raw)
                self.cam_dist = math.exp(lerp(math.log(self.cam_dist), math.log(self.cam_dist_target), cam_k))
                self.pan_x = lerp(self.pan_x, self.pan_x_target, cam_k)
                self.pan_y = lerp(self.pan_y, self.pan_y_target, cam_k)

                if not self.left_down:
                    self.cam_rot_x = clamp(self.cam_rot_x + self.cam_vel_x, -85.0, 85.0)
                    self.cam_rot_y += self.cam_vel_y
                    damp = math.exp(-5.5 * dt_raw)
                    self.cam_vel_x *= damp
                    self.cam_vel_y *= damp
                    if self.auto_orbit and not self.paused:
                        self.cam_rot_y += self.orbit_speed * dt

                target_phys = synthesize_behavior_physics(sig)
                t_light, t_ring = (
                    apply_telemetry_to_physics(target_phys, telem, self.telemetry_strength)
                    if self.telemetry_reactive
                    else (1.0, 1.0)
                )
                ring_mult = (ctrl.ring_speed if ctrl.ring_speed is not None else ev_rs) * t_ring
                light_mult = (ctrl.lightning_rate if ctrl.lightning_rate is not None else ev_lr) * t_light
                target_phys.speed_rings *= clamp(ring_mult, 0.05, 5.0)
                target_phys.speed_matrix *= clamp(0.5 + 0.5 * ring_mult, 0.05, 4.0)
                target_phys.pulse_speed *= clamp(light_mult, 0.05, 4.0)
                blend_behavior(self.physics, target_phys, dt_raw)

                hover_x, hover_y, hover_z = self.life.update(sim_time, dt)

                if ext_audio is not None:
                    voice_energy = ext_audio
                elif sig.mode == "speaking":
                    voice_energy = self.life.speech_envelope(sim_time, self.physics.voice_amp)
                else:
                    voice_energy = self.physics.voice_amp * (0.62 + 0.26 * math.sin(sim_time * 3.1) + 0.12 * math.sin(sim_time * 5.02))

                breath = self.life.breath(sim_time, self.physics.breath_freq, self.physics.breath_amp)
                bob_scale = clamp((self.cam_dist - 0.3) / 3.0, 0.15, 1.0)

                glClearColor(0.004, 0.003, 0.006, 1.0)
                glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

                glMatrixMode(GL_PROJECTION)
                glLoadIdentity()
                gluPerspective(46.0, self.width / max(1, self.height), 0.015, 180.0)

                glMatrixMode(GL_MODELVIEW)
                glLoadIdentity()
                glTranslatef(
                    self.pan_x + hover_x * bob_scale,
                    self.pan_y + hover_y * bob_scale,
                    -self.cam_dist + hover_z * bob_scale,
                )
                glRotatef(self.cam_rot_x + self.life.gaze_x * 0.45, 1.0, 0.0, 0.0)
                glRotatef(self.cam_rot_y + self.life.gaze_y * 0.45, 0.0, 1.0, 0.0)
                glRotatef(self.life.gaze_z * 0.35, 0.0, 0.0, 1.0)

                assert self.holo is not None and self.pulses is not None and self.surges is not None
                profile = QUALITY_PROFILES[QUALITY_ORDER[self.quality_idx]]

                # 1. Hollow iris glints
                self._render_nucleus_and_horizontal_glints(sim_time, breath, voice_energy)

                # 2. All 16 transparent movie-matched optical layers with real-time 3D morphing
                for idx, layer in enumerate(self.holo.layers):
                    spd, grp_scale = self._group_speed_and_scale(layer.group)
                    cad = self.life.cadence
                    self.rot_y[idx] += layer.speed_y * spd * cad * dt * 26.0
                    self.rot_x[idx] += layer.speed_x * spd * cad * dt * 26.0
                    self.rot_z[idx] += layer.speed_z * spd * cad * dt * 26.0

                    glPushMatrix()
                    twist = self.physics.shell_twist * (layer.shell_norm - 0.35)
                    glRotatef(self.physics.tilt_x + layer.tilt_x + twist * 0.45, 1.0, 0.0, 0.0)
                    glRotatef(self.physics.tilt_z + layer.tilt_z - twist * 0.35, 0.0, 0.0, 1.0)
                    glRotatef(self.rot_x[idx], 1.0, 0.0, 0.0)
                    glRotatef(self.rot_y[idx], 0.0, 1.0, 0.0)
                    glRotatef(self.rot_z[idx], 0.0, 0.0, 1.0)

                    ripple = math.sin(sim_time * 5.2 - layer.shell_norm * 5.0) * 0.048 * self.physics.ripple_amp
                    s = grp_scale + breath * (1.0 + layer.breath_factor * 8.0) + ripple
                    if layer.group == "core":
                        glScalef(s, s, s)
                    else:
                        glScalef(s * self.physics.morph_sx, s * self.physics.morph_sy, s * self.physics.morph_sz)

                    glow_mult, glow_dual = GLOW_LEVEL_PRESETS.get(self.glow_level, (0.42, True))
                    layer.draw(
                        allow_dual_pass=(profile.dual_pass_glow and self.show_bloom and glow_dual),
                        glow_thickness=self.glow_thickness,
                    )
                    glPopMatrix()

                # 3. Live curved orbital comets, radial lightning strikes, ripples & 3-plane voice crown
                self.pulses.update(dt, self.physics, voice_energy)
                self.surges.update(dt * clamp(light_mult, 0.0, 4.0), self.physics, voice_energy)
                glPushMatrix()
                glRotatef(self.physics.tilt_x, 1.0, 0.0, 0.0)
                glRotatef(self.physics.tilt_z, 0.0, 0.0, 1.0)
                glScalef(self.physics.morph_sx, self.physics.morph_sy, self.physics.morph_sz)
                self.pulses.draw()
                self.surges.draw(self.physics)
                draw_live_energy_ripples(sim_time, voice_energy, self.physics)
                draw_voice_reactive_crown(sim_time, voice_energy, profile.eq_bars, self.physics)
                draw_optical_scan_ring(sim_time, self.physics)
                glPopMatrix()

                # 4. Controlled cinema orange-gold optical bloom (settable OFF/LOW/MEDIUM/HIGH/ULTRA + thickness)
                if self.show_bloom:
                    glow_mult, _ = GLOW_LEVEL_PRESETS.get(self.glow_level, (0.42, True))
                    if glow_mult > 0.01:
                        dyn = clamp(0.85 + 0.20 * self.physics.core_brightness + 0.14 * voice_energy, 0.65, 1.25)
                        self.bloom.apply(
                            self.width,
                            self.height,
                            strength=glow_mult * dyn,
                            thickness=self.glow_thickness,
                        )

                pygame.display.flip()
        finally:
            self.hub.stop()
            self.bloom.release()
            if self.holo is not None:
                for layer in self.holo.layers:
                    layer.release_vbo()
            pygame.quit()


def main() -> None:
    initial_quality = "HIGH"
    if len(sys.argv) > 1 and sys.argv[1].upper() in QUALITY_PROFILES:
        initial_quality = sys.argv[1].upper()
    JarvisMovieEngine(initial_quality=initial_quality).run()


if __name__ == "__main__":
    main()