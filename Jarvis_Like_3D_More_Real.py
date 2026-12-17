#!/usr/bin/env python3
"""
J.A.R.V.I.S. 3D HOLOGRAM — *Avengers: Age of Ultron* Movie-Accurate Edition
===========================================================================
Fresh, ground-up 3D recreation of Tony Stark's floating golden-orange
J.A.R.V.I.S. hologram from *Avengers: Age of Ultron* (Animal Logic VFX):

Visual Architecture (3 interlocking optical layers):
  1. INCANDESCENT SOLAR CORE & ARCHITECTURAL DATA HEART (`r = 0.0 .. 0.85`):
     - Blazing white-gold volumetric core aura + precision Stark aperture rings
     - Compact glowing golden cubic/circuitry data-matrix tucked inside the heart
       (matching the warm box-like data core visible inside J.A.R.V.I.S. in the lab)
  2. MULTI-AXIS CURVED SOLID-LIGHT DATA RIBBONS & BARCODE TRACKS (`r = 0.85 .. 2.45`):
     - Overlapping tilted spherical light-ribbons (`GL_TRIANGLES`) with tapered
       luminous tips and optical additive hot-spots where bands cross in 3D
     - High-density concentric segmented data-block rings, double-rail HUD arcs,
       and solid rectangular barcode ticks counter-rotating across 3D axes
  3. OUTER AUDIO-REACTIVE DATA-TAPE CROWN & SPARKLING GLINT HALO (`r = 2.10 .. 2.95`):
     - Sweeping exterior reel-to-reel data-tape ribbons + live voice-reactive
       3D radial barcode equalizer flares
     - Orbital curved light-streaks, golden micro-particle cloud, and twinkling
       anamorphic lens-glint nodes orbiting on the holographic rings

Live State & AI Integration:
  - 76,800 compositional states (16 modes x 12 domains x 10 patterns x 8 energy
    levels x 5 pure-gold tones) + deterministic mapping for any custom event string
  - 100% backward-compatible with `jarvis_state.json` (`event`, `text`) AND
    instant low-latency UDP (`127.0.0.1:50555`)

Dependencies (exact same stack as base prototype):
    pip install pygame PyOpenGL numpy psutil

Interactive Controls:
    Left-Click + Drag  : Smooth 3D orbit around J.A.R.V.I.S.
    Mouse Wheel        : Smooth zoom in / out
    1 - 9, 0           : Instant J.A.R.V.I.S. modes (Idle, Speaking, Listening, etc.)
    N / B / G          : Next / Previous / Random state (0 .. 76,799)
    P                  : Cycle 3D choreography pattern (10 patterns)
    [ / ]              : Decrease / Increase energy intensity (0 .. 7)
    T                  : Cycle pure gold thermal tone (5 tones)
    Q                  : Cycle hardware quality (LOW / MEDIUM / HIGH / ULTRA)
    Space              : Toggle cinematic auto-orbit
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
    K_ESCAPE,
    K_F11,
    K_LEFTBRACKET,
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
# 1. CONFIGURATION, MOVIE BLACKBODY GOLD PALETTE & HARDWARE SCALING PROFILES
# ============================================================================

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 800
TARGET_FPS = 60
STATE_FILE = "jarvis_state.json"
UDP_HOST = "127.0.0.1"
UDP_PORT = 50555

# Exact *Age of Ultron* J.A.R.V.I.S. optical blackbody gold-orange spectrum
# (zero Ultron crimson/red — pure incandescent white-gold -> solar gold -> fiery amber)
GOLD_PALETTE = {
    "white_gold": np.array([1.00, 0.97, 0.84], dtype=np.float32),
    "solar_gold": np.array([1.00, 0.80, 0.24], dtype=np.float32),
    "stark_orange": np.array([1.00, 0.54, 0.05], dtype=np.float32),
    "deep_amber": np.array([0.92, 0.34, 0.02], dtype=np.float32),
    "copper_glow": np.array([0.62, 0.18, 0.008], dtype=np.float32),
}

THERMAL_TONES: Dict[str, Tuple[float, float, float]] = {
    "stark_gold": (1.00, 1.00, 1.00),
    "warm_amber": (1.00, 0.88, 0.72),
    "solar_gold": (1.00, 1.06, 1.18),
    "white_gold": (1.00, 1.10, 1.34),
    "deep_honey": (0.98, 0.80, 0.54),
}
TONE_NAMES = list(THERMAL_TONES.keys())


@dataclass(frozen=True)
class QualityProfile:
    name: str
    density: float
    dual_pass_glow: bool
    ring_segments: int
    core_blocks: int
    arc_ribbon_count: int
    barcode_rings: int
    streak_count: int
    spark_points: int
    glint_nodes: int
    pulse_count: int
    eq_bars: int


QUALITY_PROFILES: Dict[str, QualityProfile] = {
    "LOW": QualityProfile(
        name="LOW",
        density=0.50,
        dual_pass_glow=False,
        ring_segments=64,
        core_blocks=36,
        arc_ribbon_count=16,
        barcode_rings=10,
        streak_count=140,
        spark_points=3200,
        glint_nodes=48,
        pulse_count=75,
        eq_bars=72,
    ),
    "MEDIUM": QualityProfile(
        name="MEDIUM",
        density=0.80,
        dual_pass_glow=True,
        ring_segments=96,
        core_blocks=58,
        arc_ribbon_count=26,
        barcode_rings=15,
        streak_count=240,
        spark_points=6200,
        glint_nodes=84,
        pulse_count=125,
        eq_bars=108,
    ),
    "HIGH": QualityProfile(
        name="HIGH",
        density=1.10,
        dual_pass_glow=True,
        ring_segments=120,
        core_blocks=84,
        arc_ribbon_count=36,
        barcode_rings=20,
        streak_count=360,
        spark_points=9800,
        glint_nodes=124,
        pulse_count=185,
        eq_bars=144,
    ),
    "ULTRA": QualityProfile(
        name="ULTRA",
        density=1.40,
        dual_pass_glow=True,
        ring_segments=144,
        core_blocks=112,
        arc_ribbon_count=46,
        barcode_rings=26,
        streak_count=480,
        spark_points=14000,
        glint_nodes=168,
        pulse_count=250,
        eq_bars=180,
    ),
}
QUALITY_ORDER = ["LOW", "MEDIUM", "HIGH", "ULTRA"]


# ============================================================================
# 2. MATH, OPTICAL GOLD GRADIENT & CURVED HOLOGRAPHIC PRIMITIVES
# ============================================================================


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def lerp_rgb(c0: np.ndarray, c1: np.ndarray, t: np.ndarray) -> np.ndarray:
    tc = np.clip(t, 0.0, 1.0).astype(np.float32)[:, np.newaxis]
    return (c0[np.newaxis, :] * (1.0 - tc) + c1[np.newaxis, :] * tc).astype(np.float32)


def jarvis_gold_gradient(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0.0, 1.0).astype(np.float32)
    out = np.empty((len(t), 3), dtype=np.float32)
    m1 = t < 0.25
    m2 = (t >= 0.25) & (t < 0.56)
    m3 = (t >= 0.56) & (t < 0.84)
    m4 = t >= 0.84
    if np.any(m1):
        out[m1] = lerp_rgb(GOLD_PALETTE["copper_glow"], GOLD_PALETTE["deep_amber"], t[m1] / 0.25)
    if np.any(m2):
        out[m2] = lerp_rgb(GOLD_PALETTE["deep_amber"], GOLD_PALETTE["stark_orange"], (t[m2] - 0.25) / 0.31)
    if np.any(m3):
        out[m3] = lerp_rgb(GOLD_PALETTE["stark_orange"], GOLD_PALETTE["solar_gold"], (t[m3] - 0.56) / 0.28)
    if np.any(m4):
        out[m4] = lerp_rgb(GOLD_PALETTE["solar_gold"], GOLD_PALETTE["white_gold"], (t[m4] - 0.84) / 0.16)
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
    lc = make_rgba(jarvis_gold_gradient(np.full(24, clamp(temp + 0.14, 0.2, 1.0), dtype=np.float32)), edge_alpha)
    return tv, tc, lv, lc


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
    """
    Create a luminous curved solid-light ribbon arc (`GL_TRIANGLES`) with smooth
    tapered glowing ends — the signature optical texture of J.A.R.V.I.S. in *Age of Ultron*.
    """
    segments = max(4, int(segments))
    ang = np.linspace(a0, a1, segments + 1, dtype=np.float32)
    ca, sa = np.cos(ang), np.sin(ang)

    u = np.linspace(0.0, 1.0, segments + 1, dtype=np.float32)
    if taper_ends:
        env = np.clip(np.sin(u * np.pi), 0.0, 1.0) ** 0.65
    else:
        env = np.ones_like(u)

    hw_y = (r_out - r_in) * 0.5 * vertical_tilt
    p_in = np.column_stack((ca * r_in, np.full(segments + 1, y_off - hw_y, dtype=np.float32), sa * r_in)).astype(np.float32)
    p_out = np.column_stack((ca * r_out, np.full(segments + 1, y_off + hw_y, dtype=np.float32), sa * r_out)).astype(np.float32)

    c_in = make_rgba(jarvis_gold_gradient(np.full(segments + 1, temp_in, dtype=np.float32)), alpha_in * env)
    c_out = make_rgba(jarvis_gold_gradient(np.full(segments + 1, temp_out, dtype=np.float32)), alpha_out * env)

    verts = np.empty((segments * 6, 3), dtype=np.float32)
    cols = np.empty((segments * 6, 4), dtype=np.float32)
    verts[0::6] = p_in[:-1]
    verts[1::6] = p_out[:-1]
    verts[2::6] = p_out[1:]
    verts[3::6] = p_in[:-1]
    verts[4::6] = p_out[1:]
    verts[5::6] = p_in[1:]

    cols[0::6] = c_in[:-1]
    cols[1::6] = c_out[:-1]
    cols[2::6] = c_out[1:]
    cols[3::6] = c_in[:-1]
    cols[4::6] = c_out[1:]
    cols[5::6] = c_in[1:]
    return verts, cols


def cylindrical_tape_arc_tris(
    radius: float,
    height: float,
    a0: float,
    a1: float,
    segments: int,
    temp: float,
    alpha: float,
    taper_ends: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    """Curved vertical reel-to-reel data-tape ribbon wrapping around a sphere at `radius`."""
    segments = max(6, int(segments))
    ang = np.linspace(a0, a1, segments + 1, dtype=np.float32)
    ca, sa = np.cos(ang), np.sin(ang)
    u = np.linspace(0.0, 1.0, segments + 1, dtype=np.float32)
    env = (np.clip(np.sin(u * np.pi), 0.0, 1.0) ** 0.55) if taper_ends else np.ones_like(u)
    hh = height * 0.5

    p_top = np.column_stack((ca * radius, np.full(segments + 1, hh, dtype=np.float32), sa * radius)).astype(np.float32)
    p_bot = np.column_stack((ca * radius, np.full(segments + 1, -hh, dtype=np.float32), sa * radius)).astype(np.float32)
    c = make_rgba(jarvis_gold_gradient(np.full(segments + 1, temp, dtype=np.float32)), alpha * env)

    verts = np.empty((segments * 6, 3), dtype=np.float32)
    cols = np.empty((segments * 6, 4), dtype=np.float32)
    verts[0::6] = p_top[:-1]
    verts[1::6] = p_bot[:-1]
    verts[2::6] = p_bot[1:]
    verts[3::6] = p_top[:-1]
    verts[4::6] = p_bot[1:]
    verts[5::6] = p_top[1:]

    cols[0::6] = c[:-1]
    cols[1::6] = c[:-1]
    cols[2::6] = c[1:]
    cols[3::6] = c[:-1]
    cols[4::6] = c[1:]
    cols[5::6] = c[1:]
    return verts, cols


def arc_line_strip(radius: float, a0: float, a1: float, segments: int, y_off: float = 0.0) -> np.ndarray:
    segments = max(4, int(segments))
    ang = np.linspace(a0, a1, segments + 1, dtype=np.float32)
    pts = np.column_stack((np.cos(ang) * radius, np.full(segments + 1, y_off, dtype=np.float32), np.sin(ang) * radius)).astype(np.float32)
    out = np.empty((segments * 2, 3), dtype=np.float32)
    out[0::2] = pts[:-1]
    out[1::2] = pts[1:]
    return out


# ============================================================================
# 3. 76,800+ COMPOSITIONAL J.A.R.V.I.S. BEHAVIOR & STATE ENGINE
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
    speed_core: float = 0.45
    speed_ribbons: float = 0.32
    speed_outer: float = 0.24
    breath_amp: float = 0.022
    breath_freq: float = 1.6
    core_scale: float = 1.00
    shell_expand: float = 1.00
    core_brightness: float = 0.88
    pulse_speed: float = 1.05
    pulse_intensity: float = 0.82
    voice_amp: float = 0.14
    scan_amp: float = 0.0
    scan_speed: float = 1.8
    ripple_amp: float = 0.16
    tilt_x: float = 0.0
    tilt_z: float = 0.0
    tone_r: float = 1.0
    tone_g: float = 1.0
    tone_b: float = 1.0


MODE_PRESETS: Dict[str, Dict[str, float]] = {
    "idle": {"speed_core": 0.42, "speed_ribbons": 0.28, "speed_outer": 0.20, "breath_amp": 0.020, "breath_freq": 1.5, "core_scale": 1.00, "shell_expand": 1.00, "core_brightness": 0.86, "pulse_speed": 0.90, "pulse_intensity": 0.72, "voice_amp": 0.10, "scan_amp": 0.0, "ripple_amp": 0.12},
    "speaking": {"speed_core": 0.90, "speed_ribbons": 0.65, "speed_outer": 0.52, "breath_amp": 0.052, "breath_freq": 4.8, "core_scale": 1.12, "shell_expand": 1.06, "core_brightness": 1.18, "pulse_speed": 1.95, "pulse_intensity": 1.00, "voice_amp": 0.95, "scan_amp": 0.0, "ripple_amp": 0.36},
    "listening": {"speed_core": 0.55, "speed_ribbons": 0.42, "speed_outer": 0.34, "breath_amp": 0.030, "breath_freq": 2.4, "core_scale": 0.96, "shell_expand": 1.04, "core_brightness": 0.98, "pulse_speed": 1.35, "pulse_intensity": 0.86, "voice_amp": 0.48, "scan_amp": 0.24, "ripple_amp": 0.22},
    "thinking": {"speed_core": 1.45, "speed_ribbons": 0.95, "speed_outer": 0.62, "breath_amp": 0.034, "breath_freq": 3.6, "core_scale": 1.04, "shell_expand": 1.02, "core_brightness": 1.10, "pulse_speed": 2.45, "pulse_intensity": 0.98, "voice_amp": 0.18, "scan_amp": 0.30, "ripple_amp": 0.38},
    "scanning": {"speed_core": 0.72, "speed_ribbons": 0.55, "speed_outer": 0.46, "breath_amp": 0.024, "breath_freq": 2.6, "core_scale": 1.00, "shell_expand": 1.07, "core_brightness": 1.02, "pulse_speed": 1.75, "pulse_intensity": 0.92, "voice_amp": 0.14, "scan_amp": 0.95, "ripple_amp": 0.28},
    "analyzing": {"speed_core": 1.15, "speed_ribbons": 0.76, "speed_outer": 0.52, "breath_amp": 0.028, "breath_freq": 3.2, "core_scale": 1.02, "shell_expand": 1.01, "core_brightness": 1.06, "pulse_speed": 2.10, "pulse_intensity": 0.94, "voice_amp": 0.18, "scan_amp": 0.62, "ripple_amp": 0.30},
    "compiling": {"speed_core": 1.55, "speed_ribbons": 1.05, "speed_outer": 0.72, "breath_amp": 0.032, "breath_freq": 4.0, "core_scale": 1.05, "shell_expand": 1.02, "core_brightness": 1.12, "pulse_speed": 2.65, "pulse_intensity": 1.00, "voice_amp": 0.16, "scan_amp": 0.35, "ripple_amp": 0.34},
    "searching": {"speed_core": 0.95, "speed_ribbons": 0.72, "speed_outer": 0.58, "breath_amp": 0.028, "breath_freq": 3.0, "core_scale": 1.01, "shell_expand": 1.06, "core_brightness": 1.02, "pulse_speed": 2.05, "pulse_intensity": 0.92, "voice_amp": 0.16, "scan_amp": 0.76, "ripple_amp": 0.32},
    "calculating": {"speed_core": 1.75, "speed_ribbons": 1.15, "speed_outer": 0.78, "breath_amp": 0.032, "breath_freq": 4.4, "core_scale": 0.98, "shell_expand": 0.99, "core_brightness": 1.16, "pulse_speed": 2.85, "pulse_intensity": 1.00, "voice_amp": 0.14, "scan_amp": 0.25, "ripple_amp": 0.34},
    "encrypting": {"speed_core": 1.30, "speed_ribbons": 0.85, "speed_outer": 0.62, "breath_amp": 0.028, "breath_freq": 3.6, "core_scale": 0.96, "shell_expand": 0.97, "core_brightness": 1.06, "pulse_speed": 2.25, "pulse_intensity": 0.95, "voice_amp": 0.14, "scan_amp": 0.42, "ripple_amp": 0.34},
    "downloading": {"speed_core": 0.88, "speed_ribbons": 0.65, "speed_outer": 0.50, "breath_amp": 0.028, "breath_freq": 2.8, "core_scale": 1.02, "shell_expand": 1.00, "core_brightness": 1.02, "pulse_speed": 2.50, "pulse_intensity": 0.94, "voice_amp": 0.20, "scan_amp": 0.32, "ripple_amp": 0.30},
    "uploading": {"speed_core": 0.92, "speed_ribbons": 0.68, "speed_outer": 0.54, "breath_amp": 0.030, "breath_freq": 3.0, "core_scale": 1.04, "shell_expand": 1.04, "core_brightness": 1.04, "pulse_speed": 2.50, "pulse_intensity": 0.94, "voice_amp": 0.20, "scan_amp": 0.32, "ripple_amp": 0.32},
    "calibrating": {"speed_core": 0.52, "speed_ribbons": 0.36, "speed_outer": 0.28, "breath_amp": 0.022, "breath_freq": 1.9, "core_scale": 1.00, "shell_expand": 1.00, "core_brightness": 0.92, "pulse_speed": 1.20, "pulse_intensity": 0.78, "voice_amp": 0.12, "scan_amp": 0.52, "ripple_amp": 0.22},
    "diagnostics": {"speed_core": 0.76, "speed_ribbons": 0.54, "speed_outer": 0.40, "breath_amp": 0.026, "breath_freq": 2.5, "core_scale": 1.01, "shell_expand": 1.03, "core_brightness": 0.98, "pulse_speed": 1.60, "pulse_intensity": 0.86, "voice_amp": 0.16, "scan_amp": 0.68, "ripple_amp": 0.28},
    "defense": {"speed_core": 1.85, "speed_ribbons": 1.35, "speed_outer": 1.05, "breath_amp": 0.056, "breath_freq": 5.8, "core_scale": 1.14, "shell_expand": 1.08, "core_brightness": 1.26, "pulse_speed": 3.10, "pulse_intensity": 1.00, "voice_amp": 0.42, "scan_amp": 0.78, "ripple_amp": 0.48},
    "hibernating": {"speed_core": 0.12, "speed_ribbons": 0.08, "speed_outer": 0.06, "breath_amp": 0.012, "breath_freq": 0.7, "core_scale": 0.92, "shell_expand": 0.94, "core_brightness": 0.48, "pulse_speed": 0.28, "pulse_intensity": 0.32, "voice_amp": 0.03, "scan_amp": 0.0, "ripple_amp": 0.04},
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

    energy_scale = 0.65 + (clamp(sig.intensity, 0, INTENSITY_LEVELS - 1) / (INTENSITY_LEVELS - 1)) * 0.72
    phys.speed_core *= energy_scale
    phys.speed_ribbons *= energy_scale
    phys.speed_outer *= energy_scale
    phys.core_brightness = clamp(phys.core_brightness * (0.76 + 0.38 * energy_scale), 0.35, 1.38)
    phys.pulse_speed *= 0.75 + 0.45 * energy_scale
    phys.pulse_intensity = clamp(phys.pulse_intensity * (0.80 + 0.26 * energy_scale), 0.24, 1.00)
    phys.breath_amp *= 0.72 + 0.45 * energy_scale

    d_idx = SUBSYSTEM_DOMAINS.index(sig.domain)
    phys.tilt_x = math.sin(d_idx * 0.92) * 11.0
    phys.tilt_z = math.cos(d_idx * 0.74) * 9.0

    if sig.pattern == "gyro_lock":
        phys.speed_outer *= -1.15
    elif sig.pattern == "radial_burst":
        phys.shell_expand *= 1.06
        phys.ripple_amp = max(phys.ripple_amp, 0.40)
    elif sig.pattern == "polar_scan":
        phys.scan_amp = max(phys.scan_amp, 0.85)
        phys.scan_speed = 2.2
    elif sig.pattern == "aperture_pulse":
        phys.core_scale *= 1.05
    elif sig.pattern == "core_focus":
        phys.shell_expand *= 0.95
        phys.core_brightness = min(1.38, phys.core_brightness * 1.12)
    elif sig.pattern == "ripple_wave":
        phys.ripple_amp = max(phys.ripple_amp, 0.42)

    if sig.custom_seed:
        s1 = ((sig.custom_seed & 0xFF) / 255.0) - 0.5
        s2 = (((sig.custom_seed >> 8) & 0xFF) / 255.0) - 0.5
        phys.speed_ribbons *= 1.0 + s1 * 0.24
        phys.tilt_x += s2 * 6.0

    tr, tg, tb = THERMAL_TONES.get(sig.tone, THERMAL_TONES["stark_gold"])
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
    )


def blend_behavior(current: BehaviorPhysics, target: BehaviorPhysics, dt: float, rate: float = 4.8) -> None:
    k = 1.0 - math.exp(-rate * dt)
    for fname in current.__dataclass_fields__:
        setattr(current, fname, lerp(getattr(current, fname), getattr(target, fname), k))


# ============================================================================
# 4. GPU VBO LAYER & PROCEDURAL OPTICAL GLOW / ANAMORPHIC GLINT TEXTURES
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
    glow_width: float = 3.0
    breath_factor: float = 0.04
    shell_norm: float = 0.5
    group: str = "ribbons"  # "core", "ribbons", "outer"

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
            gc[:, 1] *= 0.80
            gc[:, 2] *= 0.50
            gc[:, 3] = np.clip(gc[:, 3] * 0.26, 0.0, 0.36)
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


def create_solar_aura_texture(size: int = 128) -> int:
    """Soft volumetric golden-orange optical core bloom texture."""
    c = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    xx, yy = np.meshgrid(c, c)
    d = np.sqrt(xx * xx + yy * yy)
    core = np.exp(-d * d * 12.0)
    mid = np.exp(-d * d * 3.4) * 0.52
    outer = np.exp(-d * d * 1.3) * 0.22
    fade = np.clip(1.0 - d, 0.0, 1.0) ** 1.4
    alpha = np.clip((core + mid + outer) * fade, 0.0, 1.0)
    heat = np.clip(core * 1.15 + mid * 0.25, 0.0, 1.0)

    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[:, :, 0] = 255
    rgba[:, :, 1] = np.clip((0.46 + 0.50 * heat) * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip((0.05 + 0.80 * (heat ** 1.9)) * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)

    tex = int(glGenTextures(1))
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, size, size, 0, GL_RGBA, GL_UNSIGNED_BYTE, rgba.tobytes())
    glBindTexture(GL_TEXTURE_2D, 0)
    return tex


def create_glint_spark_texture(size: int = 64) -> int:
    """Pinpoint incandescent white-gold star-glint with subtle horizontal anamorphic streak."""
    c = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    xx, yy = np.meshgrid(c, c)
    d = np.sqrt(xx * xx + yy * yy)
    pin = np.exp(-d * d * 24.0)
    streak = np.exp(-(yy * yy * 75.0 + xx * xx * 3.5)) * 0.55
    halo = np.exp(-d * d * 5.0) * 0.30
    fade = np.clip(1.0 - d, 0.0, 1.0) ** 1.2
    alpha = np.clip((pin + streak + halo) * fade, 0.0, 1.0)
    heat = np.clip(pin * 1.2 + streak * 0.4, 0.0, 1.0)

    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[:, :, 0] = 255
    rgba[:, :, 1] = np.clip((0.62 + 0.36 * heat) * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip((0.12 + 0.84 * (heat ** 1.6)) * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)

    tex = int(glGenTextures(1))
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, size, size, 0, GL_RGBA, GL_UNSIGNED_BYTE, rgba.tobytes())
    glBindTexture(GL_TEXTURE_2D, 0)
    return tex


# ============================================================================
# 5. MOVIE-ACCURATE J.A.R.V.I.S. 3D HOLOGRAM FORGE (*AGE OF ULTRON*)
# ============================================================================


@dataclass
class JarvisMovieHologram:
    layers: List[HoloLayer]
    orbit_rings: List[Tuple[float, np.ndarray, float]]  # (radius, rot_matrix, base_speed)
    glint_pos: np.ndarray
    glint_sizes: np.ndarray
    glint_phases: np.ndarray


def _build_incandescent_core_and_matrix(profile: QualityProfile, rng: np.random.Generator) -> Tuple[HoloLayer, HoloLayer]:
    """
    Layers 0 & 1: Blazing incandescent core (`r = 0.0..0.85`) with concentric
    precision Stark aperture rings + warm cubic data-matrix heart visible inside
    the glowing orb (exact match to the Avengers Tower lab shot!).
    """
    tv: List[np.ndarray] = []
    tc: List[np.ndarray] = []
    lv: List[np.ndarray] = []
    lc: List[np.ndarray] = []

    # Tight blazing central aperture rings tilted along 3 orthogonal planes
    for r_in, r_out, rx, ry, rz, temp, alpha in (
        (0.18, 0.28, 0.0, 0.0, 0.0, 0.98, 0.34),
        (0.32, 0.44, 64.0, 20.0, 12.0, 0.94, 0.26),
        (0.46, 0.58, -58.0, -35.0, 28.0, 0.88, 0.22),
        (0.60, 0.72, 22.0, 72.0, -40.0, 0.82, 0.18),
    ):
        rot = rot_matrix_xyz(rx, ry, rz)
        v, c = tapered_arc_ribbon_tris(r_in, r_out, 0.0, 2.0 * math.pi, 48, temp, temp - 0.12, alpha, alpha * 0.45, taper_ends=False)
        tv.append(v @ rot.T)
        tc.append(c)
        rv = arc_line_strip(r_in, 0.0, 2.0 * math.pi, 48) @ rot.T
        lv.append(rv)
        lc.append(make_rgba(jarvis_gold_gradient(np.full(len(rv), 0.98, dtype=np.float32)), 0.72))

    # Compact warm architectural data-cube heart tucked inside the luminous core (r = 0.18..0.82)
    step = 0.18
    placed = 0
    attempts = 0
    while placed < profile.core_blocks and attempts < profile.core_blocks * 8:
        attempts += 1
        pos = np.array(
            [int(rng.integers(-4, 5)) * step, int(rng.integers(-4, 5)) * step, int(rng.integers(-4, 5)) * step],
            dtype=np.float32,
        )
        d = float(np.linalg.norm(pos))
        if d < 0.14 or d > 0.84:
            continue
        sz = np.array(
            [float(rng.uniform(0.06, 0.15)), float(rng.uniform(0.06, 0.15)), float(rng.uniform(0.06, 0.15))],
            dtype=np.float32,
        )
        temp = clamp(0.96 - (d / 0.90) * 0.34, 0.52, 0.99)
        bt, bc, bl, blc = make_core_data_box(pos, sz, temp, face_alpha=0.14, edge_alpha=0.52)
        tv.append(bt)
        tc.append(bc)
        lv.append(bl)
        lc.append(blc)
        placed += 1

    return (
        HoloLayer(
            name="core_incandescent_solid",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(tv),
            colors=np.vstack(tc),
            speed_y=0.52,
            speed_x=0.14,
            breath_factor=0.09,
            shell_norm=0.10,
            group="core",
        ),
        HoloLayer(
            name="core_incandescent_edges",
            primitive=GL_LINES,
            vertices=np.vstack(lv),
            colors=np.vstack(lc),
            speed_y=0.52,
            speed_x=0.14,
            line_width=1.35,
            glow_pass=True,
            glow_width=3.0,
            breath_factor=0.09,
            shell_norm=0.10,
            group="core",
        ),
    )


def _build_multiaxis_luminous_ribbons(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[List[HoloLayer], List[Tuple[float, np.ndarray, float]]]:
    """
    Layers 2..9: THE SIGNATURE *AGE OF ULTRON* J.A.R.V.I.S. SHELL!
    4 independently counter-rotating spherical groups of overlapping curved
    solid-light data ribbons + tapered sweeping arcs + crisp glowing HUD rails
    spanning r = 0.88 .. 2.48 across multi-axis 3D inclinations so J.A.R.V.I.S.
    always forms that unmistakable radiant golden-orange spherical halo!
    """
    layers: List[HoloLayer] = []
    orbit_rings: List[Tuple[float, np.ndarray, float]] = []

    group_specs = [
        ("inner_ribbons_a", 0.88, 1.48, 0.42, 0.08, -0.06, 0.32),
        ("mid_ribbons_b", 1.32, 1.98, -0.34, -0.10, 0.07, 0.56),
        ("outer_ribbons_c", 1.82, 2.48, 0.26, 0.06, 0.09, 0.78),
    ]

    ribbons_per_group = max(5, profile.arc_ribbon_count // 3)
    segs = max(24, profile.ring_segments // 2)

    for g_name, r_lo, r_hi, sy, sx, sz, s_norm in group_specs:
        tv: List[np.ndarray] = []
        tc: List[np.ndarray] = []
        lv: List[np.ndarray] = []
        lc: List[np.ndarray] = []

        for k in range(ribbons_per_group):
            u = k / max(1, ribbons_per_group - 1)
            rad = lerp(r_lo, r_hi, u)
            # Distribute inclinations across the whole 3D sphere for true volumetric depth
            rx = float(rng.uniform(-78.0, 78.0))
            ry = float(rng.uniform(0.0, 360.0))
            rz = float(rng.uniform(-65.0, 65.0))
            rot = rot_matrix_xyz(rx, ry, rz)
            orbit_rings.append((rad, rot, sy))

            # 2 to 3 tapered sweeping solid-light ribbons along this tilted orbital plane
            n_arcs = int(rng.integers(2, 4))
            base_ang = float(rng.uniform(0.0, 2.0 * math.pi))
            for a_i in range(n_arcs):
                span = float(rng.uniform(0.55, 1.75))
                a0 = base_ang + a_i * (2.0 * math.pi / n_arcs) + float(rng.uniform(-0.18, 0.18))
                a1 = a0 + span
                band_w = float(rng.uniform(0.06, 0.18))
                temp = clamp(lerp(0.92, 0.48, u) + float(rng.uniform(-0.08, 0.10)), 0.32, 0.98)
                alpha = lerp(0.20, 0.11, u) * float(rng.uniform(0.75, 1.25))

                if k % 3 == 0:
                    # Cylindrical curved data-tape ribbon (reel-to-reel tape feel)
                    rv, rc = cylindrical_tape_arc_tris(rad, band_w * 1.4, a0, a1, segs, temp, alpha)
                else:
                    # Flat / beveled sweeping holographic light-ribbon
                    rv, rc = tapered_arc_ribbon_tris(
                        rad - band_w * 0.5,
                        rad + band_w * 0.5,
                        a0,
                        a1,
                        segs,
                        temp,
                        clamp(temp - 0.16, 0.22, 0.96),
                        alpha,
                        alpha * 0.32,
                        vertical_tilt=float(rng.uniform(-0.25, 0.25)),
                    )
                tv.append(rv @ rot.T)
                tc.append(rc)

                # Crisp incandescent leading-edge rail on the ribbon
                edge_v = arc_line_strip(rad, a0, a1, segs) @ rot.T
                eu = np.linspace(0.0, 1.0, len(edge_v), dtype=np.float32)
                e_env = np.clip(np.sin(eu * np.pi), 0.0, 1.0) ** 0.5
                lv.append(edge_v)
                lc.append(
                    make_rgba(
                        jarvis_gold_gradient(np.full(len(edge_v), clamp(temp + 0.14, 0.3, 1.0), dtype=np.float32)),
                        (0.46 + 0.22 * (1.0 - u)) * e_env,
                    )
                )

            # Fine continuous full circular guide-track on every 2nd orbital plane
            if k % 2 == 0:
                full_v = arc_line_strip(rad, 0.0, 2.0 * math.pi, profile.ring_segments) @ rot.T
                lv.append(full_v)
                lc.append(
                    make_rgba(
                        jarvis_gold_gradient(np.full(len(full_v), lerp(0.84, 0.44, u), dtype=np.float32)),
                        lerp(0.24, 0.12, u),
                    )
                )

        layers.append(
            HoloLayer(
                name=f"{g_name}_solid",
                primitive=GL_TRIANGLES,
                vertices=np.vstack(tv),
                colors=np.vstack(tc),
                speed_y=sy,
                speed_x=sx,
                speed_z=sz,
                breath_factor=0.045,
                shell_norm=s_norm,
                group="ribbons",
            )
        )
        layers.append(
            HoloLayer(
                name=f"{g_name}_rails",
                primitive=GL_LINES,
                vertices=np.vstack(lv),
                colors=np.vstack(lc),
                speed_y=sy,
                speed_x=sx,
                speed_z=sz,
                line_width=1.25,
                glow_pass=True,
                glow_width=2.9,
                breath_factor=0.045,
                shell_norm=s_norm,
                group="ribbons",
            )
        )

    return layers, orbit_rings


def _build_barcode_data_tick_rings(profile: QualityProfile, rng: np.random.Generator) -> Tuple[HoloLayer, HoloLayer]:
    """
    Layers 8 & 9: High-density rectangular data-block barcode rings & outer
    reel-to-reel data-tape crown (`r = 1.05 .. 2.72`) — creates the crisp
    dotted/segmented mechanical-data texture seen in the close-up movie still!
    """
    tv_in: List[np.ndarray] = []
    tc_in: List[np.ndarray] = []
    tv_out: List[np.ndarray] = []
    tc_out: List[np.ndarray] = []

    for r_idx in range(profile.barcode_rings):
        u = r_idx / max(1, profile.barcode_rings - 1)
        rad = lerp(1.02, 2.74, u)
        # Keep several prominent rings near-equatorial & tilted like the iconic lab silhouette
        if r_idx % 3 == 0:
            rx = float(rng.uniform(-22.0, 22.0))
            rz = float(rng.uniform(-18.0, 18.0))
        else:
            rx = float(rng.uniform(-75.0, 75.0))
            rz = float(rng.uniform(-65.0, 65.0))
        ry = float(rng.uniform(0.0, 360.0))
        rot = rot_matrix_xyz(rx, ry, rz)

        n_ticks = int(lerp(48, 128, u) * profile.density)
        step = (2.0 * math.pi) / max(16, n_ticks)
        is_outer = u >= 0.55

        for t_i in range(n_ticks):
            # Realistic grouped binary barcode clusters (bursts of data blocks + clean gaps)
            if math.sin(t_i * 0.35 + r_idx * 1.7) < -0.25 and rng.random() < 0.72:
                continue
            a0 = t_i * step + step * 0.10
            a1 = a0 + step * float(rng.uniform(0.35, 0.78))
            tick_w = float(rng.uniform(0.035, 0.115)) * (1.15 if is_outer else 0.90)
            temp = clamp(lerp(0.95, 0.56, u) + float(rng.uniform(-0.10, 0.14)), 0.36, 1.00)
            alpha = lerp(0.42, 0.28, u) * float(rng.uniform(0.65, 1.35))

            bv, bc = tapered_arc_ribbon_tris(
                rad - tick_w * 0.5,
                rad + tick_w * 0.5,
                a0,
                a1,
                2,
                temp,
                clamp(temp - 0.10, 0.25, 1.0),
                alpha,
                alpha * 0.68,
                taper_ends=False,
            )
            if is_outer:
                tv_out.append(bv @ rot.T)
                tc_out.append(bc)
            else:
                tv_in.append(bv @ rot.T)
                tc_in.append(bc)

    return (
        HoloLayer(
            name="inner_barcode_data_blocks",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(tv_in),
            colors=np.vstack(tc_in),
            speed_y=-0.46,
            speed_z=0.08,
            breath_factor=0.05,
            shell_norm=0.45,
            group="ribbons",
        ),
        HoloLayer(
            name="outer_crown_barcode_blocks",
            primitive=GL_TRIANGLES,
            vertices=np.vstack(tv_out),
            colors=np.vstack(tc_out),
            speed_y=0.34,
            speed_x=-0.06,
            breath_factor=0.06,
            shell_norm=0.88,
            group="outer",
        ),
    )


def _build_orbital_light_streaks_and_sparks(
    profile: QualityProfile, rng: np.random.Generator
) -> Tuple[HoloLayer, HoloLayer]:
    """
    Layers 10 & 11: Sweeping curved golden light-streaks & dense spherical
    micro-particle cloud wrapping J.A.R.V.I.S. in fiery solar energy!
    """
    lv: List[np.ndarray] = []
    lc: List[np.ndarray] = []

    for _ in range(profile.streak_count):
        rad = float(rng.uniform(0.75, 2.88))
        rot = rot_matrix_xyz(
            float(rng.uniform(-82.0, 82.0)),
            float(rng.uniform(0.0, 360.0)),
            float(rng.uniform(-82.0, 82.0)),
        )
        a0 = float(rng.uniform(0.0, 2.0 * math.pi))
        span = float(rng.uniform(0.14, 0.52))
        sv = arc_line_strip(rad, a0, a0 + span, 6) @ rot.T
        u = np.linspace(0.0, 1.0, len(sv), dtype=np.float32)
        # Bright comet head -> warm fading orange tail
        temp = np.clip(0.45 + 0.55 * (u ** 1.3), 0.35, 1.0)
        alpha = np.clip(0.08 + 0.58 * (u ** 1.6), 0.05, 0.72)
        lv.append(sv)
        lc.append(make_rgba(jarvis_gold_gradient(temp), alpha))

    streaks = HoloLayer(
        name="orbital_light_streaks",
        primitive=GL_LINES,
        vertices=np.vstack(lv),
        colors=np.vstack(lc),
        speed_y=0.58,
        speed_x=0.12,
        line_width=1.45,
        glow_pass=True,
        glow_width=3.2,
        breath_factor=0.055,
        shell_norm=0.72,
        group="outer",
    )

    # Volumetric golden micro-spark cloud concentrated in spherical shells around the core
    n = profile.spark_points
    phi = np.arccos(rng.uniform(-1.0, 1.0, n).astype(np.float32))
    theta = rng.uniform(0.0, 2.0 * np.pi, n).astype(np.float32)
    # Bias density toward core + mid/outer halo shells for authentic volumetric depth
    rad = (0.45 + (rng.random(n).astype(np.float32) ** 0.75) * 2.55)
    sp_v = np.column_stack(
        (
            rad * np.sin(phi) * np.cos(theta),
            rad * np.cos(phi),
            rad * np.sin(phi) * np.sin(theta),
        )
    ).astype(np.float32)
    t_norm = np.clip(1.0 - (rad - 0.45) / 2.65, 0.25, 0.99)
    sp_c = make_rgba(jarvis_gold_gradient(t_norm), 0.18 + 0.48 * (t_norm ** 1.2))

    sparks = HoloLayer(
        name="solar_micro_sparks",
        primitive=GL_POINTS,
        vertices=sp_v,
        colors=sp_c,
        speed_y=-0.22,
        speed_x=0.05,
        point_size=1.55,
        breath_factor=0.05,
        shell_norm=0.65,
        group="outer",
    )
    return streaks, sparks


def build_movie_jarvis_hologram(profile: QualityProfile, seed: int = 2015) -> JarvisMovieHologram:
    rng = np.random.default_rng(seed)
    layers: List[HoloLayer] = []

    c_solid, c_edges = _build_incandescent_core_and_matrix(profile, rng)
    layers.extend([c_solid, c_edges])

    rib_layers, orbit_rings = _build_multiaxis_luminous_ribbons(profile, rng)
    layers.extend(rib_layers)

    bc_in, bc_out = _build_barcode_data_tick_rings(profile, rng)
    layers.extend([bc_in, bc_out])

    streaks, sparks = _build_orbital_light_streaks_and_sparks(profile, rng)
    layers.extend([streaks, sparks])

    # Sparkling pinpoint anamorphic lens-glint anchors seated right on the orbiting rings
    g_n = profile.glint_nodes
    g_pos = np.zeros((g_n, 3), dtype=np.float32)
    for i in range(g_n):
        rad, rot, _ = orbit_rings[i % len(orbit_rings)]
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        pt = np.array([math.cos(ang) * rad, 0.0, math.sin(ang) * rad], dtype=np.float32) @ rot.T
        g_pos[i] = pt
    g_sizes = rng.uniform(0.11, 0.26, g_n).astype(np.float32)
    g_phases = rng.uniform(0.0, 2.0 * math.pi, g_n).astype(np.float32)

    return JarvisMovieHologram(
        layers=layers,
        orbit_rings=orbit_rings,
        glint_pos=g_pos,
        glint_sizes=g_sizes,
        glint_phases=g_phases,
    )


# ============================================================================
# 6. LIVE ORBITAL DATA-PACKET STREAMS & VOICE-REACTIVE 3D EQUALIZER CROWN
# ============================================================================


class OrbitalDataPulseSystem:
    """High-energy white-gold data-packets racing along J.A.R.V.I.S.'s tilted 3D orbital rings."""

    def __init__(self, orbit_rings: List[Tuple[float, np.ndarray, float]], count: int, seed: int = 303) -> None:
        self.rings = orbit_rings
        self.count = max(12, int(count))
        self.rng = np.random.default_rng(seed)

        self.r_idx = self.rng.integers(0, len(orbit_rings), size=self.count)
        self.ang = self.rng.uniform(0.0, 2.0 * math.pi, size=self.count).astype(np.float32)
        self.spd = self.rng.uniform(0.75, 2.35, size=self.count).astype(np.float32) * self.rng.choice([-1.0, 1.0], size=self.count).astype(np.float32)
        self.arc_len = self.rng.uniform(0.10, 0.28, size=self.count).astype(np.float32)

        self.verts = np.zeros((self.count * 2, 3), dtype=np.float32)
        self.cols = np.zeros((self.count * 2, 4), dtype=np.float32)

    def update(self, dt: float, phys: BehaviorPhysics, voice_energy: float) -> None:
        tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
        head_rgb = np.clip(GOLD_PALETTE["white_gold"] * tone, 0.0, 1.0)
        tail_rgb = np.clip(GOLD_PALETTE["stark_orange"] * tone, 0.0, 1.0)

        spd_mult = phys.pulse_speed * (1.0 + 0.55 * voice_energy)
        self.ang = (self.ang + self.spd * dt * spd_mult) % (2.0 * math.pi)

        for i in range(self.count):
            rad, rot, _ = self.rings[int(self.r_idx[i])]
            a_h = float(self.ang[i])
            a_t = a_h - math.copysign(float(self.arc_len[i]), float(self.spd[i]))
            p_h = np.array([math.cos(a_h) * rad, 0.0, math.sin(a_h) * rad], dtype=np.float32) @ rot.T
            p_t = np.array([math.cos(a_t) * rad, 0.0, math.sin(a_t) * rad], dtype=np.float32) @ rot.T
            self.verts[i * 2] = p_h
            self.verts[i * 2 + 1] = p_t

        self.cols[0::2, :3] = head_rgb
        self.cols[0::2, 3] = clamp(0.96 * phys.pulse_intensity, 0.0, 1.0)
        self.cols[1::2, :3] = tail_rgb
        self.cols[1::2, 3] = clamp(0.16 * phys.pulse_intensity, 0.0, 0.55)

    def draw(self) -> None:
        glVertexPointer(3, GL_FLOAT, 0, self.verts)
        glColorPointer(4, GL_FLOAT, 0, self.cols)
        glLineWidth(2.4)
        glDrawArrays(GL_LINES, 0, self.count * 2)


def draw_voice_reactive_crown(t: float, voice_energy: float, bar_count: int, phys: BehaviorPhysics) -> None:
    """
    Signature *Age of Ultron* audio-reactive exterior data-ring equalizer:
    2 tilted concentric golden barcode-burst rings that flare outward when J.A.R.V.I.S. speaks!
    """
    tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
    c_in = np.clip(GOLD_PALETTE["white_gold"] * tone, 0.0, 1.0)
    c_out = np.clip(GOLD_PALETTE["stark_orange"] * tone, 0.0, 1.0)

    for r_base, rx, rz, scale_len, shift in (
        (2.48, 12.0, -8.0, 0.52, 0.0),
        (2.68, -24.0, 16.0, 0.42, 2.1),
    ):
        glPushMatrix()
        glRotatef(rx, 1.0, 0.0, 0.0)
        glRotatef(rz, 0.0, 0.0, 1.0)
        glRotatef(t * (14.0 if shift == 0.0 else -11.0), 0.0, 1.0, 0.0)

        ang = np.linspace(0.0, 2.0 * math.pi, bar_count, endpoint=False, dtype=np.float32)
        wave = (
            0.46 * np.abs(np.sin(ang * 5.0 + t * 8.5 + shift))
            + 0.34 * np.abs(np.cos(ang * 13.0 - t * 14.0))
            + 0.20 * np.abs(np.sin(ang * 27.0 + t * 21.0))
        )
        bar_lens = (0.04 + (0.08 + scale_len * voice_energy) * wave).astype(np.float32)
        r_in = r_base * phys.shell_expand
        r_out = r_in + bar_lens

        verts = np.empty((bar_count * 2, 3), dtype=np.float32)
        verts[0::2, 0] = np.cos(ang) * r_in
        verts[0::2, 1] = 0.0
        verts[0::2, 2] = np.sin(ang) * r_in
        verts[1::2, 0] = np.cos(ang) * r_out
        verts[1::2, 1] = 0.0
        verts[1::2, 2] = np.sin(ang) * r_out

        cols = np.empty((bar_count * 2, 4), dtype=np.float32)
        cols[0::2, :3] = c_in
        cols[0::2, 3] = clamp(0.32 + 0.64 * voice_energy, 0.0, 0.96)
        cols[1::2, :3] = c_out
        cols[1::2, 3] = clamp(0.10 + 0.38 * voice_energy, 0.0, 0.68)

        glVertexPointer(3, GL_FLOAT, 0, verts)
        glColorPointer(4, GL_FLOAT, 0, cols)
        glLineWidth(2.1)
        glDrawArrays(GL_LINES, 0, bar_count * 2)
        glPopMatrix()


def draw_optical_scan_ring(t: float, phys: BehaviorPhysics) -> None:
    if phys.scan_amp < 0.05:
        return
    y = math.sin(t * phys.scan_speed) * 2.15
    r = math.sqrt(max(0.08, 2.65 * 2.65 - y * y)) * phys.shell_expand
    verts = arc_line_strip(r, 0.0, 2.0 * math.pi, 72, y_off=y)
    tone = np.array([phys.tone_r, phys.tone_g, phys.tone_b], dtype=np.float32)
    rgb = np.clip(GOLD_PALETTE["solar_gold"] * tone, 0.0, 1.0)
    cols = make_rgba(np.tile(rgb, (len(verts), 1)), clamp(0.70 * phys.scan_amp, 0.0, 0.85))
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
                            "pattern": "harmonic",
                            "intensity": 2,
                            "tone": "stark_gold",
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
    half_size: float,
    rgba: Tuple[float, float, float, float],
) -> None:
    cx, cy, cz = center
    rx, ry, rz = float(right[0]) * half_size, float(right[1]) * half_size, float(right[2]) * half_size
    ux, uy, uz = float(up[0]) * half_size, float(up[1]) * half_size, float(up[2]) * half_size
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
        auto_orbit: bool,
    ) -> None:
        w, h = 650, 144
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        gold_hi = (255, 236, 162, 240)
        gold_mid = (255, 172, 40, 222)
        gold_dim = (204, 124, 26, 175)

        pygame.draw.line(surf, gold_mid, (8, 8), (34, 8), 2)
        pygame.draw.line(surf, gold_mid, (8, 8), (8, 34), 2)
        pygame.draw.line(surf, gold_dim, (18, 38), (w - 18, 38), 1)

        title = f"J.A.R.V.I.S. 3D  //  STATE #{sig.state_id:05d} / {TOTAL_COMPOSITIONAL_STATES:,}"
        surf.blit(self.font_title.render(title, True, gold_hi), (20, 13))

        row1 = f"MODE: {sig.mode.upper():<11} | DOMAIN: {sig.domain.upper():<10} | PATTERN: {sig.pattern.upper()}"
        surf.blit(self.font_body.render(row1, True, gold_mid), (20, 46))

        row2 = f"ENERGY: {sig.intensity}/7 | TONE: {sig.tone.upper():<10} | CPU: {cpu:4.1f}% | FPS: {fps:4.1f} | {quality}"
        surf.blit(self.font_body.render(row2, True, gold_mid), (20, 68))

        txt = (transcript[:72] + "...") if len(transcript) > 75 else transcript
        surf.blit(self.font_body.render(f"> {txt}", True, gold_hi), (20, 92))

        orb = "ON" if auto_orbit else "OFF"
        hint = f"[Drag/Scroll] Orbit & Zoom  [1-0] Modes  [N/B/G] 76.8K States  [Q] {quality}  [Space] Orbit:{orb}"
        surf.blit(self.font_small.render(hint, True, gold_dim), (20, 118))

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
    ) -> None:
        key = f"{sig.state_id}|{transcript}|{int(cpu)}|{int(fps)}|{quality}|{auto_orbit}"
        if key != self._last_key or self._tex_id is None:
            self._last_key = key
            self._rebuild(sig, transcript, cpu, fps, quality, auto_orbit)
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
# 9. MAIN *AGE OF ULTRON* J.A.R.V.I.S. 3D ENGINE
# ============================================================================

QUICK_MODE_KEYS: Dict[int, Tuple[str, str, str, int, str]] = {
    K_1: ("idle", "core", "harmonic", 2, "J.A.R.V.I.S. 3D ONLINE — AT YOUR SERVICE, SIR."),
    K_2: ("speaking", "audio", "aperture_pulse", 5, "ALL SYSTEMS AT 100%, SIR. READY FOR DEPLOYMENT."),
    K_3: ("listening", "audio", "equatorial_sweep", 4, "LISTENING, SIR..."),
    K_4: ("thinking", "quantum", "helix_cascade", 5, "RUNNING QUANTUM MATRIX SIMULATIONS..."),
    K_5: ("scanning", "vision", "polar_scan", 5, "SCANNING PERIMETER & DIAGNOSTIC ARRAYS..."),
    K_6: ("analyzing", "telemetry", "gyro_lock", 5, "ANALYZING TELEMETRY & STRUCTURAL HARMONICS..."),
    K_7: ("calculating", "reactor", "core_focus", 6, "ARC REACTOR OUTPUT OPTIMAL."),
    K_8: ("diagnostics", "armor", "ripple_wave", 5, "MARK XLIII DIAGNOSTICS COMPLETE."),
    K_9: ("defense", "security", "radial_burst", 7, "DEFENSE PROTOCOLS ENGAGED — SOLAR MATRIX ACTIVE."),
    K_0: ("hibernating", "core", "core_focus", 0, "ENTERING LOW-POWER STANDBY, SIR."),
}


class JarvisMovieEngine:
    def __init__(self, initial_quality: str = "MEDIUM") -> None:
        self.width = WINDOW_WIDTH
        self.height = WINDOW_HEIGHT
        self.fullscreen = False
        self.quality_idx = QUALITY_ORDER.index(initial_quality) if initial_quality in QUALITY_ORDER else 1

        self.show_hud = True
        self.auto_orbit = True

        self.cam_zoom = -8.2
        self.cam_zoom_target = -8.2
        self.cam_rot_x = 12.0
        self.cam_rot_y = 0.0
        self.cam_vel_x = 0.0
        self.cam_vel_y = 0.0
        self.left_down = False

        self.hub = LiveJarvisStateHub(STATE_FILE, UDP_PORT)
        self.physics = BehaviorPhysics()

        self.holo: Optional[JarvisMovieHologram] = None
        self.pulses: Optional[OrbitalDataPulseSystem] = None
        self.rot_y: List[float] = []
        self.rot_x: List[float] = []
        self.rot_z: List[float] = []

        self.aura_tex: int = 0
        self.glint_tex: int = 0
        self.hud: Optional[StarkHUDOverlay] = None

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

    def _load_quality(self, quality_name: str) -> None:
        if self.holo is not None:
            for layer in self.holo.layers:
                layer.release_vbo()

        profile = QUALITY_PROFILES[quality_name]
        print(f"[J.A.R.V.I.S. 3D] Forging *Age of Ultron* Hologram ({profile.name})...")
        self.holo = build_movie_jarvis_hologram(profile)
        for layer in self.holo.layers:
            layer.upload_vbo()

        self.pulses = OrbitalDataPulseSystem(self.holo.orbit_rings, count=profile.pulse_count)
        n = len(self.holo.layers)
        self.rot_y = [0.0] * n
        self.rot_x = [0.0] * n
        self.rot_z = [0.0] * n
        total_v = sum(l.vertex_count for l in self.holo.layers)
        print(f"[J.A.R.V.I.S. 3D] Online: {n} optical layers, {total_v:,} GPU vertices, {TOTAL_COMPOSITIONAL_STATES:,} states.")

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
        self.aura_tex = create_solar_aura_texture(128)
        self.glint_tex = create_glint_spark_texture(64)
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
                    self.hub.set_signature(nxt, f"STATE #{nxt.state_id:05d}: {nxt.mode.upper()} / {nxt.domain.upper()}")
                elif ev.key == K_b:
                    cur_sig, _, _, _ = self.hub.snapshot()
                    prv = JarvisStateSignature.from_state_id(cur_sig.state_id - 1)
                    self.hub.set_signature(prv, f"STATE #{prv.state_id:05d}: {prv.mode.upper()} / {prv.domain.upper()}")
                elif ev.key == K_g:
                    rid = random.randint(0, TOTAL_COMPOSITIONAL_STATES - 1)
                    rsig = JarvisStateSignature.from_state_id(rid)
                    self.hub.set_signature(rsig, f"STATE #{rsig.state_id:05d}: {rsig.mode.upper()} / {rsig.domain.upper()}")
                elif ev.key == K_p:
                    cur_sig, txt, _, _ = self.hub.snapshot()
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
                elif ev.key == K_SPACE:
                    self.auto_orbit = not self.auto_orbit
                elif ev.key == K_h:
                    self.show_hud = not self.show_hud
                elif ev.key == K_r:
                    self.cam_zoom_target = -8.2
                    self.cam_rot_x = 12.0
                    self.cam_rot_y = 0.0
                    self.cam_vel_x = 0.0
                    self.cam_vel_y = 0.0
                elif ev.key == K_q:
                    self.quality_idx = (self.quality_idx + 1) % len(QUALITY_ORDER)
                    self._load_quality(QUALITY_ORDER[self.quality_idx])
                elif ev.key in (K_f, K_F11):
                    self._toggle_fullscreen()
            elif MOUSEWHEEL_EVENT is not None and ev.type == MOUSEWHEEL_EVENT:
                self.cam_zoom_target = clamp(self.cam_zoom_target + float(ev.y) * 0.65, -20.0, -3.2)
            elif ev.type == MOUSEBUTTONDOWN:
                if ev.button == 1:
                    self.left_down = True
                elif MOUSEWHEEL_EVENT is None and ev.button == 4:
                    self.cam_zoom_target = clamp(self.cam_zoom_target + 0.65, -20.0, -3.2)
                elif MOUSEWHEEL_EVENT is None and ev.button == 5:
                    self.cam_zoom_target = clamp(self.cam_zoom_target - 0.65, -20.0, -3.2)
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

    def _group_speed(self, group: str) -> float:
        if group == "core":
            return self.physics.speed_core
        if group == "ribbons":
            return self.physics.speed_ribbons
        return self.physics.speed_outer

    def _render_solar_aura_and_glints(self, t: float, breath: float, voice_energy: float) -> None:
        assert self.holo is not None
        right, up = compute_camera_basis(self.cam_rot_x, self.cam_rot_y)
        tr, tg, tb = self.physics.tone_r, self.physics.tone_g, self.physics.tone_b
        br = self.physics.core_brightness

        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_COLOR_ARRAY)
        glEnable(GL_TEXTURE_2D)

        # 1. Volumetric multi-shell golden-orange optical core bloom
        glBindTexture(GL_TEXTURE_2D, self.aura_tex)
        core_r = (1.35 + 0.25 * voice_energy + breath * 1.4) * self.physics.core_scale
        glBegin(GL_QUADS)
        # Wide warm ambient orange room-halo
        draw_billboard(
            (0.0, 0.0, 0.0),
            right,
            up,
            core_r * 2.85,
            (clamp(1.0 * tr, 0.0, 1.0), clamp(0.48 * tg, 0.0, 1.0), clamp(0.04 * tb, 0.0, 1.0), clamp(0.24 * br, 0.0, 0.52)),
        )
        # Mid solar-gold radiance
        draw_billboard(
            (0.0, 0.0, 0.0),
            right,
            up,
            core_r * 1.45,
            (clamp(1.0 * tr, 0.0, 1.0), clamp(0.74 * tg, 0.0, 1.0), clamp(0.18 * tb, 0.0, 1.0), clamp(0.42 * br, 0.0, 0.72)),
        )
        # Blazing incandescent white-gold heart
        draw_billboard(
            (0.0, 0.0, 0.0),
            right,
            up,
            core_r * 0.62,
            (clamp(1.0 * tr, 0.0, 1.0), clamp(0.96 * tg, 0.0, 1.0), clamp(0.76 * tb, 0.0, 1.0), clamp(0.78 * br, 0.0, 0.96)),
        )
        glEnd()

        # 2. Twinkling pinpoint anamorphic golden lens-glints orbiting on J.A.R.V.I.S.'s rings
        glBindTexture(GL_TEXTURE_2D, self.glint_tex)
        g_pos = self.holo.glint_pos
        g_sizes = self.holo.glint_sizes
        g_phases = self.holo.glint_phases
        orbit_ang = math.radians(t * 14.0 * self.physics.speed_ribbons)
        co, so = math.cos(orbit_ang), math.sin(orbit_ang)

        glBegin(GL_QUADS)
        for i in range(len(g_pos)):
            ph = float(g_phases[i])
            px, py, pz = float(g_pos[i, 0]), float(g_pos[i, 1]), float(g_pos[i, 2])
            rx = px * co + pz * so
            rz = -px * so + pz * co
            tw = 0.28 + 0.72 * (0.5 + 0.5 * math.sin(t * 3.2 + ph))
            sz = float(g_sizes[i]) * (0.85 + 0.35 * voice_energy) * (0.75 + 0.40 * tw)
            draw_billboard(
                (rx, py, rz),
                right,
                up,
                sz,
                (clamp(1.0 * tr, 0.0, 1.0), clamp(0.82 * tg, 0.0, 1.0), clamp(0.32 * tb, 0.0, 1.0), clamp(0.58 * tw * br, 0.0, 0.88)),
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
        pygame.display.set_caption("J.A.R.V.I.S. 3D — Avengers: Age of Ultron Hologram")

        self._setup_gl()
        self.aura_tex = create_solar_aura_texture(128)
        self.glint_tex = create_glint_spark_texture(64)
        self.hud = StarkHUDOverlay()

        self._load_quality(QUALITY_ORDER[self.quality_idx])
        self.hub.start()

        clock = pygame.time.Clock()
        sim_time = 0.0
        print(f"[J.A.R.V.I.S. 3D] Ready ({TOTAL_COMPOSITIONAL_STATES:,} live states).")

        try:
            running = True
            while running:
                dt = min(clock.tick(TARGET_FPS) / 1000.0, 0.05)
                sim_time += dt

                running = self._handle_events()
                if not running:
                    break

                cam_k = 1.0 - math.exp(-8.5 * dt)
                self.cam_zoom = lerp(self.cam_zoom, self.cam_zoom_target, cam_k)

                if not self.left_down:
                    self.cam_rot_x = clamp(self.cam_rot_x + self.cam_vel_x, -85.0, 85.0)
                    self.cam_rot_y += self.cam_vel_y
                    damp = math.exp(-5.5 * dt)
                    self.cam_vel_x *= damp
                    self.cam_vel_y *= damp
                    if self.auto_orbit:
                        self.cam_rot_y += 6.5 * dt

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
                float_bob = math.sin(sim_time * 1.15) * 0.11

                glClearColor(0.008, 0.006, 0.010, 1.0)
                glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

                glMatrixMode(GL_PROJECTION)
                glLoadIdentity()
                gluPerspective(46.0, self.width / max(1, self.height), 0.1, 100.0)

                glMatrixMode(GL_MODELVIEW)
                glLoadIdentity()
                glTranslatef(0.0, float_bob, self.cam_zoom)
                glRotatef(self.cam_rot_x, 1.0, 0.0, 0.0)
                glRotatef(self.cam_rot_y, 0.0, 1.0, 0.0)

                assert self.holo is not None and self.pulses is not None
                profile = QUALITY_PROFILES[QUALITY_ORDER[self.quality_idx]]

                # 1. Volumetric golden core aura + sparkling anamorphic ring glints
                self._render_solar_aura_and_glints(sim_time, breath, voice_energy)

                # 2. All interlocking movie-accurate optical hologram layers
                for idx, layer in enumerate(self.holo.layers):
                    spd = self._group_speed(layer.group)
                    self.rot_y[idx] += layer.speed_y * spd * dt * 26.0
                    self.rot_x[idx] += layer.speed_x * spd * dt * 26.0
                    self.rot_z[idx] += layer.speed_z * spd * dt * 26.0

                    glPushMatrix()
                    glRotatef(self.physics.tilt_x + layer.tilt_x, 1.0, 0.0, 0.0)
                    glRotatef(self.physics.tilt_z + layer.tilt_z, 0.0, 0.0, 1.0)
                    glRotatef(self.rot_x[idx], 1.0, 0.0, 0.0)
                    glRotatef(self.rot_y[idx], 0.0, 1.0, 0.0)
                    glRotatef(self.rot_z[idx], 0.0, 0.0, 1.0)

                    ripple = math.sin(sim_time * 5.2 - layer.shell_norm * 5.0) * 0.045 * self.physics.ripple_amp
                    base_s = self.physics.core_scale if layer.group == "core" else self.physics.shell_expand
                    s = base_s + breath * (1.0 + layer.breath_factor * 8.0) + ripple
                    glScalef(s, s, s)

                    layer.draw(allow_dual_pass=profile.dual_pass_glow)
                    glPopMatrix()

                # 3. High-energy orbital data-packets & audio-reactive exterior crown
                self.pulses.update(dt, self.physics, voice_energy)
                glPushMatrix()
                glRotatef(self.physics.tilt_x, 1.0, 0.0, 0.0)
                glRotatef(self.physics.tilt_z, 0.0, 0.0, 1.0)
                self.pulses.draw()
                draw_voice_reactive_crown(sim_time, voice_energy, profile.eq_bars, self.physics)
                draw_optical_scan_ring(sim_time, self.physics)
                glPopMatrix()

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
                    )

                pygame.display.flip()
        finally:
            self.hub.stop()
            if self.holo is not None:
                for layer in self.holo.layers:
                    layer.release_vbo()
            if self.hud is not None:
                self.hud.release()
            pygame.quit()


def main() -> None:
    initial_quality = "MEDIUM"
    if len(sys.argv) > 1 and sys.argv[1].upper() in QUALITY_PROFILES:
        initial_quality = sys.argv[1].upper()
    JarvisMovieEngine(initial_quality=initial_quality).run()


if __name__ == "__main__":
    main()