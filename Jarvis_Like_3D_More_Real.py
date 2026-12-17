#!/usr/bin/env python3
"""
J.A.R.V.I.S. 3D HOLOGRAM — *Avengers: Age of Ultron* Movie-Matched Edition

Dependencies (exact same 4 packages as base prototype):
    pip install pygame PyOpenGL numpy psutil

Interactive Controls:
    Left-Click + Drag  : Smooth 3D orbit around J.A.R.V.I.S.
    Mouse Wheel / +/-  : Continuous deep zoom in / out (0.06 .. 38.0)
    1 - 9, 0           : Instant J.A.R.V.I.S. modes (Idle, Speaking, Listening, etc.)
    G                  : Jump to a random structurally morphed state (0 .. 76,799)
    N / B              : Next / Previous state
    P                  : Cycle 3D structural choreography (10 distinct formations)
    [ / ]              : Decrease / Increase energy intensity (0 .. 7)
    T                  : Cycle fiery Stark orange / gold thermal tone (5 tones)
    Q                  : Cycle VFX tier (LOW / MEDIUM / HIGH / ULTRA / CINEMA)
    V                  : Toggle real-time cinema optical bloom
    Space              : Toggle auto-orbit
    H                  : Toggle Stark HUD overlay
    R                  : Reset camera
    F / F11            : Toggle fullscreen
    Esc                : Exit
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
    K_EQUALS,
    K_ESCAPE,
    K_F11,
    K_KP_MINUS,
    K_KP_PLUS,
    K_LEFTBRACKET,
    K_MINUS,
    K_RIGHTBRACKET,
    K_SPACE,
    K_b,
    K_f,
    K_g,
    K_h,
    K_n,
    K_p,
    K_q,
    K_r,
    K_t,
    K_v,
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


# ============================================================================
# 1. CONFIGURATION, EXACT MOVIE FIERY ORANGE-GOLD PALETTE & 5 VFX TIERS
# ============================================================================

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 800
TARGET_FPS = 60
STATE_FILE = "jarvis_state.json"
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

    # 10 DRAMATIC 3D STRUCTURAL FORMATIONS (so pressing G / P visibly transforms J.A.R.V.I.S.!)
    p = sig.pattern
    if p == "stark_sphere":
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.00, 1.00, 1.00, 1.04
    elif p == "cloud_burst":
        # Frame 00:56 billowing outward golden horizontal data-cloud expansion!
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 0.92, 1.34, 1.24, 1.42
        phys.morph_sx, phys.morph_sy, phys.morph_sz = 1.26, 0.84, 1.22
        phys.streak_stretch *= 1.85
        phys.ripple_amp = max(phys.ripple_amp, 0.56)
    elif p == "equatorial_platter":
        # Wide spinning hard-drive platter formation
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.10, 1.18, 1.12, 1.22
        phys.morph_sx, phys.morph_sy, phys.morph_sz = 1.28, 0.58, 1.28
        phys.speed_rings *= 1.35
    elif p == "vertical_gyro":
        # Tall vertical counter-rotating twin-gyro formation
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.06, 0.92, 1.08, 1.18
        phys.morph_sx, phys.morph_sy, phys.morph_sz = 0.78, 1.34, 0.78
        phys.speed_crest *= -1.45
    elif p == "core_collapse":
        # Ultra-dense tight glowing golden nucleus
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.22, 0.72, 0.76, 0.80
        phys.core_brightness = min(1.38, phys.core_brightness * 1.18)
    elif p == "crest_bloom":
        # Outer asymmetric arc-crests flare far beyond the inner core
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 0.88, 0.96, 1.18, 1.46
        phys.shell_twist += 42.0
    elif p == "matrix_curtain":
        # Dense horizontal data-matrix curtain (frame 00:16)
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 0.96, 1.16, 0.96, 1.08
        phys.morph_sx, phys.morph_sy, phys.morph_sz = 1.12, 1.04, 1.12
        phys.streak_stretch *= 1.45
    elif p == "polar_scanner":
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.00, 1.04, 1.12, 1.16
        phys.scan_amp = max(phys.scan_amp, 0.92)
        phys.scan_speed = 2.4
    elif p == "helix_vortex":
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.04, 1.10, 1.14, 1.24
        phys.speed_matrix *= 1.55
        phys.speed_rings *= -1.40
        phys.shell_twist -= 55.0
    elif p == "quantum_lock":
        phys.core_scale, phys.matrix_scale, phys.rings_scale, phys.crest_scale = 1.14, 0.88, 1.02, 0.94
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
            gc[:, 3] = np.clip(gc[:, 3] * 0.26, 0.0, 0.34)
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

    def draw(self, allow_dual_pass: bool = True) -> None:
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
                glLineWidth(self.glow_width)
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

    def apply(self, win_w: int, win_h: int, strength: float = 1.0) -> None:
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

            # Tight cinema orange-gold halation kernel (keeps crisp detail + rich glow)
            taps = (
                (1.8, 0.0, 0.075),
                (-1.8, 0.0, 0.075),
                (0.0, 1.8, 0.075),
                (0.0, -1.8, 0.075),
                (4.6, 0.0, 0.042),
                (-4.6, 0.0, 0.042),
                (2.3, 4.0, 0.036),
                (-2.3, 4.0, 0.036),
                (2.3, -4.0, 0.036),
                (-2.3, -4.0, 0.036),
            )

            glBegin(GL_QUADS)
            for ox, oy, a_base in taps:
                a = clamp(a_base * strength, 0.0, 0.12)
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
    Layers 0 & 1: Tight, crisp, transparent golden-orange nucleus (`r = 0.14 .. 0.66`)
    matching the iconic see-through glowing eye/heart in frames 00:54 and 01:02!
    """
    tv: List[np.ndarray] = []
    tc: List[np.ndarray] = []
    lv: List[np.ndarray] = []
    lc: List[np.ndarray] = []

    # Nested precision concentric core rings across 4 tilted planes
    for r_mid, hw, rx, ry, rz, temp, alpha in (
        (0.18, 0.032, 0.0, 0.0, 0.0, 0.98, 0.42),
        (0.30, 0.036, 58.0, 22.0, 14.0, 0.93, 0.34),
        (0.44, 0.042, -52.0, -34.0, 28.0, 0.86, 0.28),
        (0.58, 0.045, 22.0, 72.0, -40.0, 0.80, 0.22),
    ):
        rot = rot_matrix_xyz(rx, ry, rz)
        v, c = feathered_arc_ribbon_tris(r_mid, hw, 0.0, 2.0 * math.pi, 48, temp, temp - 0.20, alpha, 0.012, taper_ends=False)
        tv.append(v @ rot.T)
        tc.append(c)

        rv = arc_line_strip(r_mid, 0.0, 2.0 * math.pi, 48) @ rot.T
        lv.append(rv)
        lc.append(make_rgba(jarvis_gold_gradient(np.full(len(rv), 0.98, dtype=np.float32)), 0.78))

    # Compact orthogonal glowing micro-cube heart (`r = 0.12 .. 0.64`)
    step = 0.13
    coord_set = set()
    placed: List[Tuple[int, int, int]] = []
    attempts = 0
    while len(placed) < profile.core_blocks and attempts < profile.core_blocks * 12:
        attempts += 1
        ix, iy, iz = int(rng.integers(-5, 6)), int(rng.integers(-5, 6)), int(rng.integers(-5, 6))
        if (ix, iy, iz) in coord_set:
            continue
        pos = np.array([ix * step, iy * step, iz * step], dtype=np.float32)
        d = float(np.linalg.norm(pos))
        if d < 0.10 or d > 0.66:
            continue
        coord_set.add((ix, iy, iz))
        placed.append((ix, iy, iz))
        base_s = float(rng.uniform(0.032, 0.068))
        sz = np.array([base_s * float(rng.uniform(0.9, 2.0)), base_s, base_s], dtype=np.float32)
        temp = clamp(0.98 - (d / 0.72) * 0.34, 0.54, 1.00)
        bt, bc, bl, blc = make_core_data_box(pos, sz, temp, face_alpha=0.16, edge_alpha=0.60)
        tv.append(bt)
        tc.append(bc)
        lv.append(bl)
        lc.append(blc)

    # Golden bus-traces connecting adjacent core blocks
    bus_v: List[np.ndarray] = []
    for ix, iy, iz in placed:
        p0 = np.array([ix * step, iy * step, iz * step], dtype=np.float32)
        for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
            if (ix + dx, iy + dy, iz + dz) in coord_set:
                bus_v.append(p0)
                bus_v.append(np.array([(ix + dx) * step, (iy + dy) * step, (iz + dz) * step], dtype=np.float32))
    if bus_v:
        bv = np.vstack(bus_v).astype(np.float32)
        lv.append(bv)
        lc.append(make_rgba(jarvis_gold_gradient(np.full(len(bv), 0.90, dtype=np.float32)), 0.44))

    return (
        HoloLayer(
            name="nucleus_solid",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(tv),
            colors=np.vstack(tc),
            speed_y=0.54,
            speed_x=0.14,
            breath_factor=0.08,
            shell_norm=0.10,
            group="core",
        ),
        HoloLayer(
            name="nucleus_edges",
            primitive=GL_LINES,
            vertices=np.vstack(lv),
            colors=np.vstack(lc),
            speed_y=0.54,
            speed_x=0.14,
            line_width=1.35,
            glow_pass=True,
            glow_width=2.8,
            breath_factor=0.08,
            shell_norm=0.10,
            group="core",
        ),
    )


def _build_horizontal_data_bar_matrix_curtains(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[HoloLayer, HoloLayer, HoloLayer]:
    """
    Layers 2, 3 & 4: THE #1 SIGNATURE VISUAL OF *AGE OF ULTRON* FRAMES 00:16, 00:20, 00:23!
    Thousands of razor-sharp, glowing fiery-orange & bright-gold horizontal/latitudinal
    segmented data-bars, telemetry chips, and micro-dash strips wrapping 3 counter-rotating
    concentric spherical shells (`r = 0.65 .. 2.52`).
    """
    groups = [
        ("inner_data_matrix", 0.65, 1.38, 0.44, 0.06, -0.05, 0.30),
        ("mid_data_matrix", 1.24, 1.98, -0.34, -0.08, 0.06, 0.56),
        ("outer_data_matrix", 1.82, 2.52, 0.24, 0.05, 0.08, 0.80),
    ]
    bars_per_group = max(180, profile.matrix_bars // 3)
    out_layers: List[HoloLayer] = []

    for g_name, r_lo, r_hi, sy, sx, sz, s_norm in groups:
        tv: List[np.ndarray] = []
        tc: List[np.ndarray] = []

        # Create crisp curved horizontal segmented data-bars distributed across spherical shells
        for i in range(bars_per_group):
            # Cluster into subtle latitude bands just like the real movie lab close-up!
            u = rng.random()
            rad = lerp(r_lo, r_hi, u)
            lat = math.asin(clamp(float(rng.uniform(-0.92, 0.92)), -0.98, 0.98))
            lon = float(rng.uniform(0.0, 2.0 * math.pi))

            r_ring = rad * math.cos(lat)
            y_pos = rad * math.sin(lat)
            if r_ring < 0.12:
                continue

            # Crisp rectangular horizontal data-bar arc (short sharp dash or longer telemetry strip)
            is_bright_chip = rng.random() < 0.16
            arc_span = float(rng.uniform(0.04, 0.18)) if is_bright_chip else float(rng.uniform(0.06, 0.32))
            bar_h = float(rng.uniform(0.018, 0.052)) if is_bright_chip else float(rng.uniform(0.010, 0.032))

            # Build curved horizontal strip sitting tangentially on the sphere at (r_ring, y_pos)
            a0, a1 = lon, lon + arc_span
            am = 0.5 * (a0 + a1)
            angs = np.array([a0, am, a1], dtype=np.float32)
            ca, sa = np.cos(angs), np.sin(angs)
            p_top = np.column_stack((ca * r_ring, np.full(3, y_pos + bar_h * 0.5, dtype=np.float32), sa * r_ring)).astype(np.float32)
            p_bot = np.column_stack((ca * r_ring, np.full(3, y_pos - bar_h * 0.5, dtype=np.float32), sa * r_ring)).astype(np.float32)

            temp = clamp((0.88 if is_bright_chip else lerp(0.76, 0.44, u)) + float(rng.uniform(-0.08, 0.14)), 0.30, 1.00)
            alpha = (0.68 if is_bright_chip else lerp(0.46, 0.26, u)) * float(rng.uniform(0.65, 1.25))
            c = make_rgba(jarvis_gold_gradient(np.full(3, temp, dtype=np.float32)), alpha)
            bv, bc = _quad_strip_to_tris(p_top, p_bot, c, c)
            tv.append(bv)
            tc.append(bc)

        out_layers.append(
            HoloLayer(
                name=g_name,
                primitive=GL_TRIANGLES,
                vertices=np.vstack(tv),
                colors=np.vstack(tc),
                speed_y=sy,
                speed_x=sx,
                speed_z=sz,
                breath_factor=0.05,
                shell_norm=s_norm,
                group="matrix",
            )
        )
    return out_layers[0], out_layers[1], out_layers[2]


def _build_concentric_hairline_rings_and_sweeping_arcs(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[List[HoloLayer], List[Tuple[float, np.ndarray, float]]]:
    """
    Layers 5..10: Crisp multi-axis hairline golden circular rings, double-rail
    curved arcs, and tapered light-filaments wrapping the sphere (frames 00:54, 00:58, 01:02).
    """
    layers: List[HoloLayer] = []
    orbit_rings: List[Tuple[float, np.ndarray, float]] = []

    group_specs = [
        ("inner_orbital_rings", 0.78, 1.48, 0.40, 0.08, -0.06, 0.32),
        ("mid_orbital_rings", 1.32, 2.12, -0.32, -0.09, 0.07, 0.58),
        ("outer_orbital_rings", 1.92, 2.66, 0.24, 0.06, 0.08, 0.82),
    ]
    rings_per_group = max(8, profile.hairline_rings // 3)
    segs = max(32, profile.ring_segments // 2)

    for g_name, r_lo, r_hi, sy, sx, sz, s_norm in group_specs:
        tv: List[np.ndarray] = []
        tc: List[np.ndarray] = []
        lv: List[np.ndarray] = []
        lc: List[np.ndarray] = []

        for k in range(rings_per_group):
            u = k / max(1, rings_per_group - 1)
            rad = lerp(r_lo, r_hi, u)
            if k % 3 == 0:
                rx = float(rng.uniform(-22.0, 22.0))
                rz = float(rng.uniform(-18.0, 18.0))
            else:
                rx = float(rng.uniform(-80.0, 80.0))
                rz = float(rng.uniform(-72.0, 72.0))
            ry = float(rng.uniform(0.0, 360.0))
            rot = rot_matrix_xyz(rx, ry, rz)
            orbit_rings.append((rad, rot, sy))

            # Crisp continuous hairline circular track
            full_v = arc_line_strip(rad, 0.0, 2.0 * math.pi, profile.ring_segments) @ rot.T
            lv.append(full_v)
            lc.append(
                make_rgba(
                    jarvis_gold_gradient(np.full(len(full_v), lerp(0.84, 0.44, u), dtype=np.float32)),
                    lerp(0.32, 0.16, u),
                )
            )

            # 2 to 3 bold bright double-rail sweeping arcs + narrow feathered glow spine
            n_arcs = int(rng.integers(2, 4))
            base_ang = float(rng.uniform(0.0, 2.0 * math.pi))
            for a_i in range(n_arcs):
                span = float(rng.uniform(0.45, 1.55))
                a0 = base_ang + a_i * (2.0 * math.pi / n_arcs) + float(rng.uniform(-0.15, 0.15))
                a1 = a0 + span
                temp = clamp(lerp(0.94, 0.50, u) + float(rng.uniform(-0.06, 0.10)), 0.34, 1.00)
                alpha = lerp(0.24, 0.12, u) * float(rng.uniform(0.8, 1.25))

                rv, rc = feathered_arc_ribbon_tris(
                    rad,
                    float(rng.uniform(0.028, 0.072)),
                    a0,
                    a1,
                    segs,
                    temp,
                    clamp(temp - 0.22, 0.18, 0.90),
                    alpha,
                    alpha_edge=0.008,
                )
                tv.append(rv @ rot.T)
                tc.append(rc)

                # Razor-sharp glowing inner & outer rail lines
                ev = arc_line_strip(rad, a0, a1, segs) @ rot.T
                eu = np.linspace(0.0, 1.0, len(ev), dtype=np.float32)
                e_env = np.clip(np.sin(eu * np.pi), 0.0, 1.0) ** 0.45
                lv.append(ev)
                lc.append(
                    make_rgba(
                        jarvis_gold_gradient(np.full(len(ev), clamp(temp + 0.14, 0.4, 1.0), dtype=np.float32)),
                        (0.56 + 0.24 * (1.0 - u)) * e_env,
                    )
                )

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
                line_width=1.25,
                glow_pass=True,
                glow_width=2.8,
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
    Layers 11, 12 & 13:
      - `asymmetric_outer_crests_solid` & `asymmetric_outer_crests_lines`:
        The iconic asymmetric outer curved golden data-arc crests extending
        slightly beyond the sphere at `r = 2.45 .. 3.08` (exact match to the
        prominent top-left curved crest in frames 00:16 & 01:02!)
      - `platter_barcode_blocks`: crisp segmented rectangular barcode rings
    """
    ctv: List[np.ndarray] = []
    ctc: List[np.ndarray] = []
    clv: List[np.ndarray] = []
    clc: List[np.ndarray] = []

    for i in range(profile.crest_arcs):
        u = i / max(1, profile.crest_arcs - 1)
        rad = lerp(2.38, 3.08, u)
        # Cluster prominent crests into bold overlapping outer shell bands
        rx = float(rng.uniform(-70.0, 70.0))
        ry = float(rng.uniform(0.0, 360.0))
        rz = float(rng.uniform(-55.0, 55.0))
        rot = rot_matrix_xyz(rx, ry, rz)

        a0 = float(rng.uniform(0.0, 2.0 * math.pi))
        span = float(rng.uniform(0.85, 2.15))
        a1 = a0 + span
        temp = clamp(lerp(0.86, 0.54, u) + float(rng.uniform(-0.06, 0.08)), 0.36, 0.98)

        # Twin parallel curved outer crest rails with radial tick-ladder between them!
        r_in = rad - 0.055
        r_out = rad + 0.055
        rv, rc = feathered_arc_ribbon_tris(rad, 0.055, a0, a1, 36, temp, temp - 0.20, 0.22, 0.008)
        ctv.append(rv @ rot.T)
        ctc.append(rc)

        for r_rail in (r_in, r_out):
            ev = arc_line_strip(r_rail, a0, a1, 36) @ rot.T
            eu = np.linspace(0.0, 1.0, len(ev), dtype=np.float32)
            env = np.clip(np.sin(eu * np.pi), 0.0, 1.0) ** 0.5
            clv.append(ev)
            clc.append(make_rgba(jarvis_gold_gradient(np.full(len(ev), clamp(temp + 0.14, 0.4, 1.0), dtype=np.float32)), 0.62 * env))

        # Fine radial tick rungs bridging the twin crest rails
        n_rungs = max(12, int(span * 22 * profile.density))
        angs = np.linspace(a0 + 0.05, a1 - 0.05, n_rungs, dtype=np.float32)
        rung_v = np.empty((n_rungs * 2, 3), dtype=np.float32)
        rung_v[0::2, 0] = np.cos(angs) * r_in
        rung_v[0::2, 1] = 0.0
        rung_v[0::2, 2] = np.sin(angs) * r_in
        rung_v[1::2, 0] = np.cos(angs) * r_out
        rung_v[1::2, 1] = 0.0
        rung_v[1::2, 2] = np.sin(angs) * r_out
        clv.append(rung_v @ rot.T)
        clc.append(make_rgba(jarvis_gold_gradient(np.full(len(rung_v), temp, dtype=np.float32)), 0.42))

    # Crisp segmented barcode platter blocks (`r = 1.05 .. 2.74`)
    btv: List[np.ndarray] = []
    btc: List[np.ndarray] = []
    for r_idx in range(profile.barcode_rings):
        u = r_idx / max(1, profile.barcode_rings - 1)
        rad = lerp(1.05, 2.74, u)
        rx = float(rng.uniform(-22.0, 22.0)) if r_idx % 3 == 0 else float(rng.uniform(-76.0, 76.0))
        rz = float(rng.uniform(-18.0, 18.0)) if r_idx % 3 == 0 else float(rng.uniform(-66.0, 66.0))
        rot = rot_matrix_xyz(rx, float(rng.uniform(0.0, 360.0)), rz)

        n_ticks = int(lerp(56, 144, u) * profile.density)
        step = (2.0 * math.pi) / max(18, n_ticks)
        for t_i in range(n_ticks):
            if math.sin(t_i * 0.34 + r_idx * 1.8) < -0.20 and rng.random() < 0.76:
                continue
            a0 = t_i * step + step * 0.10
            a1 = a0 + step * float(rng.uniform(0.30, 0.74))
            tick_w = float(rng.uniform(0.026, 0.088))
            temp = clamp(lerp(0.92, 0.52, u) + float(rng.uniform(-0.08, 0.14)), 0.34, 1.00)
            alpha = lerp(0.48, 0.30, u) * float(rng.uniform(0.65, 1.30))
            bv, bc = tapered_arc_ribbon_tris(rad - tick_w * 0.5, rad + tick_w * 0.5, a0, a1, 2, temp, temp - 0.10, alpha, alpha * 0.65, taper_ends=False)
            btv.append(bv @ rot.T)
            btc.append(bc)

    return (
        HoloLayer(
            name="asymmetric_outer_crests_solid",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(ctv),
            colors=np.vstack(ctc),
            speed_y=-0.26,
            speed_x=0.05,
            breath_factor=0.06,
            shell_norm=0.92,
            group="crest",
        ),
        HoloLayer(
            name="asymmetric_outer_crests_lines",
            primitive=GL_LINES,
            vertices=np.vstack(clv),
            colors=np.vstack(clc),
            speed_y=-0.26,
            speed_x=0.05,
            line_width=1.35,
            glow_pass=True,
            glow_width=3.0,
            breath_factor=0.06,
            shell_norm=0.92,
            group="crest",
        ),
        HoloLayer(
            name="platter_barcode_blocks",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(btv),
            colors=np.vstack(btc),
            speed_y=0.36,
            speed_z=-0.07,
            breath_factor=0.055,
            shell_norm=0.66,
            group="rings",
        ),
    )


def _build_orbital_light_streaks_and_sparks(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[HoloLayer, HoloLayer]:
    """Layers 14 & 15: Crisp fiery-orange orbital comet-streaks & volumetric micro-spark dust."""
    lv: List[np.ndarray] = []
    lc: List[np.ndarray] = []

    for _ in range(profile.streak_count):
        rad = float(rng.uniform(0.68, 2.98))
        rot = rot_matrix_xyz(
            float(rng.uniform(-82.0, 82.0)),
            float(rng.uniform(0.0, 360.0)),
            float(rng.uniform(-82.0, 82.0)),
        )
        a0 = float(rng.uniform(0.0, 2.0 * math.pi))
        span = float(rng.uniform(0.14, 0.52))
        sv = arc_line_strip(rad, a0, a0 + span, 6) @ rot.T
        u = np.linspace(0.0, 1.0, len(sv), dtype=np.float32)
        temp = np.clip(0.42 + 0.56 * (u ** 1.3), 0.34, 1.0)
        alpha = np.clip(0.06 + 0.62 * (u ** 1.55), 0.05, 0.76)
        lv.append(sv)
        lc.append(make_rgba(jarvis_gold_gradient(temp), alpha))

    streaks = HoloLayer(
        name="orbital_light_streaks",
        primitive=GL_LINES,
        vertices=np.vstack(lv),
        colors=np.vstack(lc),
        speed_y=0.56,
        speed_x=0.11,
        line_width=1.40,
        glow_pass=True,
        glow_width=3.0,
        breath_factor=0.055,
        shell_norm=0.74,
        group="crest",
    )

    n = profile.spark_points
    phi = np.arccos(rng.uniform(-1.0, 1.0, n).astype(np.float32))
    theta = rng.uniform(0.0, 2.0 * np.pi, n).astype(np.float32)
    rad = 0.28 + (rng.random(n).astype(np.float32) ** 0.74) * 2.84
    sp_v = np.column_stack(
        (
            rad * np.sin(phi) * np.cos(theta),
            rad * np.cos(phi),
            rad * np.sin(phi) * np.sin(theta),
        )
    ).astype(np.float32)
    t_norm = np.clip(1.0 - (rad - 0.28) / 2.86, 0.22, 0.99)
    sp_c = make_rgba(jarvis_gold_gradient(t_norm), 0.16 + 0.54 * (t_norm ** 1.25))

    sparks = HoloLayer(
        name="solar_micro_sparks",
        primitive=GL_POINTS,
        vertices=sp_v,
        colors=sp_c,
        speed_y=-0.20,
        speed_x=0.05,
        point_size=1.50,
        breath_factor=0.05,
        shell_norm=0.65,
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

    # Crisp horizontal golden light-streak glints seated right on the orbiting rings
    g_n = profile.glint_nodes
    g_pos = np.zeros((g_n, 3), dtype=np.float32)
    for i in range(g_n):
        rad, rot, _ = orbit_rings[i % len(orbit_rings)]
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        pt = np.array([math.cos(ang) * rad, 0.0, math.sin(ang) * rad], dtype=np.float32) @ rot.T
        g_pos[i] = pt
    g_sizes = rng.uniform(0.14, 0.34, g_n).astype(np.float32)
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
    STEPS = 4

    def __init__(self, count: int, seed: int = 808) -> None:
        self.count = max(8, int(count))
        self.rng = np.random.default_rng(seed)
        self.paths = np.zeros((self.count, self.STEPS + 1, 3), dtype=np.float32)
        self.life = self.rng.uniform(0.0, 1.0, size=self.count).astype(np.float32)
        self.speed = self.rng.uniform(0.85, 2.2, size=self.count).astype(np.float32)
        for i in range(self.count):
            self._respawn(i)
        self.verts = np.zeros((self.count * self.STEPS * 2, 3), dtype=np.float32)
        self.cols = np.zeros((self.count * self.STEPS * 2, 4), dtype=np.float32)

    def _respawn(self, i: int) -> None:
        phi = math.acos(float(self.rng.uniform(-1.0, 1.0)))
        theta = float(self.rng.uniform(0.0, 2.0 * math.pi))
        d = np.array([math.sin(phi) * math.cos(theta), math.cos(phi), math.sin(phi) * math.sin(theta)], dtype=np.float32)
        ref = np.array([0.0, 1.0, 0.0], dtype=np.float32) if abs(float(d[1])) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        t1 = np.cross(ref, d)
        t1 /= max(1e-6, float(np.linalg.norm(t1)))
        t2 = np.cross(d, t1)

        r_vals = np.linspace(0.24, float(self.rng.uniform(1.85, 2.75)), self.STEPS + 1, dtype=np.float32)
        jog1 = float(self.rng.uniform(-0.18, 0.18))
        jog2 = float(self.rng.uniform(-0.18, 0.18))
        for s in range(self.STEPS + 1):
            w = 1.0 if s in (2, 3) else 0.0
            self.paths[i, s] = d * r_vals[s] + (t1 * jog1 + t2 * jog2) * w

    def update(self, dt: float, phys: BehaviorPhysics, voice_energy: float) -> None:
        tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
        c_hi = np.clip(GOLD_PALETTE["white_gold"] * tone, 0.0, 1.0)
        c_lo = np.clip(GOLD_PALETTE["stark_orange"] * tone, 0.0, 1.0)
        rate = (0.55 + 1.45 * phys.surge_rate) * (1.0 + 0.6 * voice_energy)

        self.life += self.speed * dt * rate
        for i in range(self.count):
            if self.life[i] >= 1.0:
                self.life[i] %= 1.0
                self._respawn(i)

        seg_v = np.empty((self.count, self.STEPS, 2, 3), dtype=np.float32)
        seg_v[:, :, 0, :] = self.paths[:, :-1, :]
        seg_v[:, :, 1, :] = self.paths[:, 1:, :]
        self.verts = seg_v.reshape(-1, 3)

        seg_pos = (np.arange(self.STEPS, dtype=np.float32) + 0.5) / float(self.STEPS)
        dist = np.abs(self.life[:, np.newaxis] - seg_pos[np.newaxis, :])
        pulse = np.exp(-(dist * dist) * 18.0) * np.sin(np.clip(self.life[:, np.newaxis], 0.0, 1.0) * math.pi)
        alpha = np.clip(pulse * (0.28 + 0.62 * phys.surge_rate + 0.28 * voice_energy), 0.0, 0.92)

        seg_c = np.empty((self.count, self.STEPS, 2, 4), dtype=np.float32)
        w = np.clip(pulse[:, :, np.newaxis], 0.0, 1.0)
        rgb = c_lo[np.newaxis, np.newaxis, :] * (1.0 - w) + c_hi[np.newaxis, np.newaxis, :] * w
        seg_c[:, :, 0, :3] = rgb
        seg_c[:, :, 1, :3] = rgb
        seg_c[:, :, 0, 3] = alpha
        seg_c[:, :, 1, 3] = alpha * 0.72
        self.cols = seg_c.reshape(-1, 4)

    def draw(self) -> None:
        glVertexPointer(3, GL_FLOAT, 0, self.verts)
        glColorPointer(4, GL_FLOAT, 0, self.cols)
        glLineWidth(1.9)
        glDrawArrays(GL_LINES, 0, len(self.verts))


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
# 7. DUAL-CHANNEL LIVE STATE HUB (JSON FILE + LOCAL UDP SOCKET)
# ============================================================================


class LiveJarvisStateHub:
    def __init__(self, state_path: str = STATE_FILE, udp_port: int = UDP_PORT) -> None:
        self.state_path = state_path
        self.udp_port = udp_port
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self.signature = JarvisStateSignature()
        self.transcript = "J.A.R.V.I.S. 3D ONLINE — AT YOUR SERVICE, SIR."
        self.audio_level: Optional[float] = None
        self.cpu_usage: float = 0.0
        self.udp_active: bool = False

    def apply_payload(self, payload: Dict[str, Any]) -> None:
        sig, txt, audio = resolve_event_payload(payload)
        with self._lock:
            self.signature = sig
            if txt is not None:
                self.transcript = txt
            self.audio_level = audio

    def set_signature(self, sig: JarvisStateSignature, transcript: Optional[str] = None) -> None:
        with self._lock:
            self.signature = sig
            self.audio_level = None
            if transcript is not None:
                self.transcript = transcript

    def snapshot(self) -> Tuple[JarvisStateSignature, str, Optional[float], float]:
        with self._lock:
            return self.signature, self.transcript, self.audio_level, self.cpu_usage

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
                            "pattern": "stark_sphere",
                            "intensity": 3,
                            "tone": "stark_orange",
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
# 8. CAMERA BILLBOARDS & STARK HUD OVERLAY
# ============================================================================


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
        bloom: bool,
        zoom_dist: float,
    ) -> None:
        w, h = 724, 146
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        gold_hi = (255, 232, 152, 242)
        gold_mid = (255, 152, 28, 224)
        gold_dim = (204, 108, 18, 178)

        pygame.draw.line(surf, gold_mid, (8, 8), (34, 8), 2)
        pygame.draw.line(surf, gold_mid, (8, 8), (8, 34), 2)
        pygame.draw.line(surf, gold_dim, (18, 38), (w - 18, 38), 1)

        title = f"J.A.R.V.I.S. 3D  //  STATE #{sig.state_id:05d} / {TOTAL_COMPOSITIONAL_STATES:,}"
        surf.blit(self.font_title.render(title, True, gold_hi), (20, 13))

        row1 = f"MODE: {sig.mode.upper():<11} | FORMATION: {sig.pattern.upper():<18} | DOMAIN: {sig.domain.upper()}"
        surf.blit(self.font_body.render(row1, True, gold_mid), (20, 46))

        zone = "CORE" if zoom_dist < 1.1 else ("SHELL" if zoom_dist < 3.2 else "EXTERIOR")
        blm = "ON" if bloom else "OFF"
        row2 = f"ZOOM: {zoom_dist:4.2f} ({zone}) | BLOOM: {blm} | CPU: {cpu:4.1f}% | FPS: {fps:4.1f} | {quality}"
        surf.blit(self.font_body.render(row2, True, gold_mid), (20, 68))

        txt = (transcript[:80] + "...") if len(transcript) > 83 else transcript
        surf.blit(self.font_body.render(f"> {txt}", True, gold_hi), (20, 92))

        hint = f"[Drag/Scroll/+/-] Orbit & Deep Zoom  [G/P] Morph Formation  [1-0] Modes  [V] Bloom  [Q] {quality}"
        surf.blit(self.font_small.render(hint, True, gold_dim), (20, 119))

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
        bloom: bool,
        zoom_dist: float,
    ) -> None:
        key = f"{sig.state_id}|{transcript}|{int(cpu)}|{int(fps)}|{quality}|{bloom}|{zoom_dist:.1f}"
        if key != self._last_key or self._tex_id is None:
            self._last_key = key
            self._rebuild(sig, transcript, cpu, fps, quality, bloom, zoom_dist)
        if self._tex_id is None:
            return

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
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)


# ============================================================================
# 9. MAIN 4K MOVIE-MATCHED J.A.R.V.I.S. 3D ENGINE
# ============================================================================

QUICK_MODE_KEYS: Dict[int, Tuple[str, str, str, int, str]] = {
    K_1: ("idle", "core", "stark_sphere", 3, "J.A.R.V.I.S. 3D ONLINE — AT YOUR SERVICE, SIR."),
    K_2: ("speaking", "audio", "matrix_curtain", 5, "ALL SYSTEMS AT 100%, SIR. READY FOR DEPLOYMENT."),
    K_3: ("listening", "audio", "equatorial_platter", 4, "LISTENING, SIR..."),
    K_4: ("thinking", "quantum", "helix_vortex", 5, "RUNNING QUANTUM MATRIX SIMULATIONS..."),
    K_5: ("scanning", "vision", "polar_scanner", 5, "SCANNING PERIMETER & DIAGNOSTIC ARRAYS..."),
    K_6: ("analyzing", "telemetry", "vertical_gyro", 5, "ANALYZING TELEMETRY & STRUCTURAL HARMONICS..."),
    K_7: ("calculating", "reactor", "quantum_lock", 6, "ARC REACTOR OUTPUT OPTIMAL."),
    K_8: ("diagnostics", "armor", "crest_bloom", 5, "MARK XLIII DIAGNOSTICS COMPLETE."),
    K_9: ("defense", "security", "cloud_burst", 7, "DEFENSE PROTOCOLS ENGAGED — DATA MATRIX EXPANDING."),
    K_0: ("hibernating", "core", "core_collapse", 0, "ENTERING LOW-POWER STANDBY, SIR."),
}


class JarvisMovieEngine:
    def __init__(self, initial_quality: str = "HIGH") -> None:
        self.width = WINDOW_WIDTH
        self.height = WINDOW_HEIGHT
        self.fullscreen = False
        self.quality_idx = QUALITY_ORDER.index(initial_quality) if initial_quality in QUALITY_ORDER else 2

        self.show_hud = True
        self.auto_orbit = True
        self.show_bloom = True

        self.cam_dist = DEFAULT_ZOOM_DIST
        self.cam_dist_target = DEFAULT_ZOOM_DIST
        self.cam_rot_x = 10.0
        self.cam_rot_y = 0.0
        self.cam_vel_x = 0.0
        self.cam_vel_y = 0.0
        self.left_down = False

        self.hub = LiveJarvisStateHub(STATE_FILE, UDP_PORT)
        self.physics = BehaviorPhysics()
        self.bloom = HardwareOpticalBloomPass()

        self.holo: Optional[JarvisMovieHologram] = None
        self.pulses: Optional[OrbitalDataPulseSystem] = None
        self.surges: Optional[CoreSurgeFilamentSystem] = None
        self.rot_y: List[float] = []
        self.rot_x: List[float] = []
        self.rot_z: List[float] = []

        self.nucleus_tex: int = 0
        self.glint_tex: int = 0
        self.hud: Optional[StarkHUDOverlay] = None

    def _apply_zoom_step(self, wheel_delta: float) -> None:
        factor = math.pow(0.86, wheel_delta)
        self.cam_dist_target = clamp(self.cam_dist_target * factor, MIN_ZOOM_DIST, MAX_ZOOM_DIST)

    def _setup_gl(self) -> None:
        glViewport(0, 0, self.width, self.height)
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
        print(f"[J.A.R.V.I.S. 3D] Forging 4K Movie-Matched Hologram ({profile.name})...")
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
            f"[J.A.R.V.I.S. 3D] Online: {n} transparent optical layers + bloom, "
            f"{total_v:,} verts, {TOTAL_COMPOSITIONAL_STATES:,} morphing states."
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
        self.nucleus_tex = self.glint_tex = 0
        self.bloom.tex_id = None
        self.bloom.failed = False
        self._build_textures()
        if self.hud is not None:
            self.hud._tex_id = None
        if self.holo is not None:
            for layer in self.holo.layers:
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
                    cur_sig, _, _, _ = self.hub.snapshot()
                    self.hub.set_signature(
                        JarvisStateSignature(mode=m, domain=d, pattern=p, intensity=inten, tone=cur_sig.tone, raw_event=m),
                        txt,
                    )
                elif ev.key == K_n:
                    cur_sig, _, _, _ = self.hub.snapshot()
                    nxt = JarvisStateSignature.from_state_id(cur_sig.state_id + 1)
                    self.hub.set_signature(nxt, f"STATE #{nxt.state_id:05d}: {nxt.pattern.upper()} / {nxt.mode.upper()}")
                elif ev.key == K_b:
                    cur_sig, _, _, _ = self.hub.snapshot()
                    prv = JarvisStateSignature.from_state_id(cur_sig.state_id - 1)
                    self.hub.set_signature(prv, f"STATE #{prv.state_id:05d}: {prv.pattern.upper()} / {prv.mode.upper()}")
                elif ev.key == K_g:
                    # Pick a random state with a DIFFERENT structural formation so every press visibly morphs!
                    cur_sig, _, _, _ = self.hub.snapshot()
                    for _ in range(8):
                        rid = random.randint(0, TOTAL_COMPOSITIONAL_STATES - 1)
                        rsig = JarvisStateSignature.from_state_id(rid)
                        if rsig.pattern != cur_sig.pattern:
                            break
                    self.hub.set_signature(
                        rsig,
                        f"MORPH #{rsig.state_id:05d}: {rsig.pattern.upper()} ({rsig.mode.upper()} / {rsig.domain.upper()})",
                    )
                elif ev.key == K_p:
                    cur_sig, _, _, _ = self.hub.snapshot()
                    p_idx = (CHOREOGRAPHY_PATTERNS.index(cur_sig.pattern) + 1) % len(CHOREOGRAPHY_PATTERNS)
                    nxt_pat = CHOREOGRAPHY_PATTERNS[p_idx]
                    self.hub.set_signature(
                        JarvisStateSignature(
                            mode=cur_sig.mode,
                            domain=cur_sig.domain,
                            pattern=nxt_pat,
                            intensity=cur_sig.intensity,
                            tone=cur_sig.tone,
                            raw_event=cur_sig.raw_event,
                        ),
                        f"FORMATION: {nxt_pat.upper()}",
                    )
                elif ev.key in (K_LEFTBRACKET, K_RIGHTBRACKET):
                    cur_sig, txt, _, _ = self.hub.snapshot()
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
                    cur_sig, txt, _, _ = self.hub.snapshot()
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
                elif ev.key in (K_EQUALS, K_KP_PLUS):
                    self._apply_zoom_step(1.5)
                elif ev.key in (K_MINUS, K_KP_MINUS):
                    self._apply_zoom_step(-1.5)
                elif ev.key == K_v:
                    self.show_bloom = not self.show_bloom
                elif ev.key == K_SPACE:
                    self.auto_orbit = not self.auto_orbit
                elif ev.key == K_h:
                    self.show_hud = not self.show_hud
                elif ev.key == K_r:
                    self.cam_dist_target = DEFAULT_ZOOM_DIST
                    self.cam_rot_x = 10.0
                    self.cam_rot_y = 0.0
                    self.cam_vel_x = 0.0
                    self.cam_vel_y = 0.0
                elif ev.key == K_q:
                    self.quality_idx = (self.quality_idx + 1) % len(QUALITY_ORDER)
                    self._load_quality(QUALITY_ORDER[self.quality_idx])
                elif ev.key in (K_f, K_F11):
                    self._toggle_fullscreen()
            elif MOUSEWHEEL_EVENT is not None and ev.type == MOUSEWHEEL_EVENT:
                self._apply_zoom_step(float(ev.y))
            elif ev.type == MOUSEBUTTONDOWN:
                if ev.button == 1:
                    self.left_down = True
                elif MOUSEWHEEL_EVENT is None and ev.button == 4:
                    self._apply_zoom_step(1.0)
                elif MOUSEWHEEL_EVENT is None and ev.button == 5:
                    self._apply_zoom_step(-1.0)
            elif ev.type == MOUSEBUTTONUP:
                if ev.button == 1:
                    self.left_down = False
            elif ev.type == MOUSEMOTION:
                if self.left_down:
                    self.cam_vel_x = ev.rel[1] * 0.34
                    self.cam_vel_y = ev.rel[0] * 0.34
                    self.cam_rot_x = clamp(self.cam_rot_x + self.cam_vel_x, -85.0, 85.0)
                    self.cam_rot_y += self.cam_vel_y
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
        Compact jewel-like transparent nucleus glow + crisp horizontal golden-white
        data-streak glints matching frames 00:16, 00:20, 00:54, 00:56, and 01:02.
        """
        assert self.holo is not None
        right, up = compute_camera_basis(self.cam_rot_x, self.cam_rot_y)
        tr, tg, tb = self.physics.tone_r, self.physics.tone_g, self.physics.tone_b
        br = self.physics.core_brightness
        core_fade = clamp((self.cam_dist - 0.30) / 2.20, 0.12, 1.0)

        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_COLOR_ARRAY)
        glEnable(GL_TEXTURE_2D)

        # 1. Compact, crisp jewel-like nucleus glow (leaves the sphere transparent!)
        glBindTexture(GL_TEXTURE_2D, self.nucleus_tex)
        nuc_r = (0.72 + 0.16 * voice_energy + breath * 1.1) * self.physics.core_scale
        glBegin(GL_QUADS)
        draw_billboard(
            (0.0, 0.0, 0.0),
            right,
            up,
            nuc_r * 1.35,
            nuc_r * 1.35,
            (
                clamp(1.0 * tr, 0.0, 1.0),
                clamp(0.54 * tg, 0.0, 1.0),
                clamp(0.04 * tb, 0.0, 1.0),
                clamp(0.40 * br * core_fade, 0.0, 0.65),
            ),
        )
        draw_billboard(
            (0.0, 0.0, 0.0),
            right,
            up,
            nuc_r * 0.56,
            nuc_r * 0.56,
            (
                clamp(1.0 * tr, 0.0, 1.0),
                clamp(0.92 * tg, 0.0, 1.0),
                clamp(0.64 * tb, 0.0, 1.0),
                clamp(0.76 * br * core_fade, 0.0, 0.94),
            ),
        )
        glEnd()

        # 2. Razor-sharp horizontal golden-white data-streak glints orbiting on the rings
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
        pygame.font.init()
        pygame.display.set_mode((self.width, self.height), DOUBLEBUF | OPENGL | RESIZABLE)
        pygame.display.set_caption("J.A.R.V.I.S. 3D — Avengers: Age of Ultron 4K Movie-Matched Edition")

        self._setup_gl()
        self.hud = StarkHUDOverlay()
        self._load_quality(QUALITY_ORDER[self.quality_idx])
        self.hub.start()

        clock = pygame.time.Clock()
        sim_time = 0.0
        print(f"[J.A.R.V.I.S. 3D] Ready ({TOTAL_COMPOSITIONAL_STATES:,} morphing states, deep zoom 0.06..38.0).")

        try:
            running = True
            while running:
                dt = min(clock.tick(TARGET_FPS) / 1000.0, 0.05)
                sim_time += dt

                running = self._handle_events()
                if not running:
                    break

                cam_k = 1.0 - math.exp(-9.0 * dt)
                self.cam_dist = math.exp(lerp(math.log(self.cam_dist), math.log(self.cam_dist_target), cam_k))

                if not self.left_down:
                    self.cam_rot_x = clamp(self.cam_rot_x + self.cam_vel_x, -85.0, 85.0)
                    self.cam_rot_y += self.cam_vel_y
                    damp = math.exp(-5.5 * dt)
                    self.cam_vel_x *= damp
                    self.cam_vel_y *= damp
                    if self.auto_orbit:
                        self.cam_rot_y += 6.2 * dt

                sig, transcript, ext_audio, cpu_pct = self.hub.snapshot()
                target_phys = synthesize_behavior_physics(sig)
                blend_behavior(self.physics, target_phys, dt)

                if ext_audio is not None:
                    voice_energy = ext_audio
                elif sig.mode == "speaking":
                    cadence = 0.50 + 0.34 * math.sin(sim_time * 10.5) + 0.16 * math.sin(sim_time * 24.0)
                    voice_energy = clamp(self.physics.voice_amp * cadence, 0.0, 1.0)
                else:
                    voice_energy = self.physics.voice_amp * (0.65 + 0.35 * math.sin(sim_time * 4.0))

                breath = math.sin(sim_time * self.physics.breath_freq) * self.physics.breath_amp
                bob_scale = clamp((self.cam_dist - 0.3) / 3.0, 0.15, 1.0)
                float_bob = math.sin(sim_time * 1.15) * 0.10 * bob_scale

                glClearColor(0.004, 0.003, 0.006, 1.0)
                glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

                glMatrixMode(GL_PROJECTION)
                glLoadIdentity()
                gluPerspective(46.0, self.width / max(1, self.height), 0.015, 180.0)

                glMatrixMode(GL_MODELVIEW)
                glLoadIdentity()
                glTranslatef(0.0, float_bob, -self.cam_dist)
                glRotatef(self.cam_rot_x, 1.0, 0.0, 0.0)
                glRotatef(self.cam_rot_y, 0.0, 1.0, 0.0)

                assert self.holo is not None and self.pulses is not None and self.surges is not None
                profile = QUALITY_PROFILES[QUALITY_ORDER[self.quality_idx]]

                # 1. Compact transparent jewel-like nucleus + horizontal data-streak glints
                self._render_nucleus_and_horizontal_glints(sim_time, breath, voice_energy)

                # 2. All 16 transparent movie-matched optical layers with real-time 3D morphing
                for idx, layer in enumerate(self.holo.layers):
                    spd, grp_scale = self._group_speed_and_scale(layer.group)
                    self.rot_y[idx] += layer.speed_y * spd * dt * 26.0
                    self.rot_x[idx] += layer.speed_x * spd * dt * 26.0
                    self.rot_z[idx] += layer.speed_z * spd * dt * 26.0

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

                    layer.draw(allow_dual_pass=profile.dual_pass_glow)
                    glPopMatrix()

                # 3. Live curved orbital comets, circuitry surges, ripples & 3-plane voice crown
                self.pulses.update(dt, self.physics, voice_energy)
                self.surges.update(dt, self.physics, voice_energy)
                glPushMatrix()
                glRotatef(self.physics.tilt_x, 1.0, 0.0, 0.0)
                glRotatef(self.physics.tilt_z, 0.0, 0.0, 1.0)
                glScalef(self.physics.morph_sx, self.physics.morph_sy, self.physics.morph_sz)
                self.pulses.draw()
                self.surges.draw()
                draw_live_energy_ripples(sim_time, voice_energy, self.physics)
                draw_voice_reactive_crown(sim_time, voice_energy, profile.eq_bars, self.physics)
                draw_optical_scan_ring(sim_time, self.physics)
                glPopMatrix()

                # 4. Crisp cinema orange-gold screen-space optical bloom (before HUD)
                if self.show_bloom:
                    bloom_str = clamp(0.78 + 0.32 * self.physics.core_brightness + 0.20 * voice_energy, 0.5, 1.30)
                    self.bloom.apply(self.width, self.height, strength=bloom_str)

                if self.show_hud and self.hud is not None:
                    self.hud.draw(
                        self.width,
                        self.height,
                        sig,
                        transcript,
                        cpu_pct,
                        clock.get_fps(),
                        profile.name,
                        self.show_bloom and not self.bloom.failed,
                        self.cam_dist,
                    )

                pygame.display.flip()
        finally:
            self.hub.stop()
            self.bloom.release()
            if self.holo is not None:
                for layer in self.holo.layers:
                    layer.release_vbo()
            if self.hud is not None:
                self.hud.release()
            pygame.quit()


def main() -> None:
    initial_quality = "HIGH"
    if len(sys.argv) > 1 and sys.argv[1].upper() in QUALITY_PROFILES:
        initial_quality = sys.argv[1].upper()
    JarvisMovieEngine(initial_quality=initial_quality).run()


if __name__ == "__main__":
    main()