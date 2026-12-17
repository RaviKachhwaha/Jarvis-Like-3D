#!/usr/bin/env python3
"""
J.A.R.V.I.S. Internal 3D — v1.0
Standalone interactive 3D cyberspace renderer with live JSON/UDP control,
non-blocking parallel folder-to-cube streaming, and multi-cube holographic playback.

Controls (mouse only):
  Left-Drag         Look around 360 degrees
  Left-Click        Open a file cube (4-12 joined cubes + audio for videos)
                    Click empty space to close an open screen
  Right/Middle-Drag Pan / strafe
  Mouse Wheel       Fly forward / backward through open space corridors
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import math
import os
import queue
import re
import zipfile
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

# Keep terminal clean and silence OpenCV/FFmpeg stderr noise before imports
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("OPENCV_LOG_LEVEL", "SILENT")
os.environ.setdefault("OPENCV_FFMPEG_LOGLEVEL", "-8")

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
    GL_CULL_FACE,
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
    GL_LINE_LOOP,
    GL_LINE_SMOOTH,
    GL_LINE_SMOOTH_HINT,
    GL_MODELVIEW,
    GL_NICEST,
    GL_ONE,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_POINTS,
    GL_POINT_SMOOTH,
    GL_PROJECTION,
    GL_QUADS,
    GL_REPEAT,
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
    glCopyTexImage2D,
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
    glPointSize,
    glPopMatrix,
    glPushMatrix,
    glRotatef,
    glScalef,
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

try:
    import cv2  # type: ignore

    if hasattr(cv2, "utils") and hasattr(cv2.utils, "logging"):
        cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_SILENT)
    HAS_CV2 = True
except Exception:
    cv2 = None
    HAS_CV2 = False

MOUSEWHEEL_EVENT = getattr(pygame, "MOUSEWHEEL", None)

APP_VERSION = "1.0"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(SCRIPT_DIR, "jarvis_internal_state.json")
UDP_HOST = "127.0.0.1"
UDP_PORT = 50556
TARGET_FPS = 60

MIN_WINDOW_WIDTH = 480
MIN_WINDOW_HEIGHT = 320
DEFAULT_WINDOW_SCALE = 0.78

# Non-blocking parallel streaming budgets
PARALLEL_BATCH_SIZE = 20          # 10-30 files prepared in parallel per wave
LOADER_WORKERS = 4                # Background worker threads for disk/media prep
MAX_GPU_UPLOADS_PER_FRAME = 4     # Fills cubes quickly while keeping frame time smooth
MAX_ACTIVE_VIDEO_DECODERS = 4     # Nearest N video cubes run live preview simultaneously
DEFAULT_MEDIA_CUBE_RATIO = 0.62   # High % of world cubes everywhere display real folder file previews
MAX_MEDIA_DRAW_DIST = 82.0        # Full-range visibility so zooming out never hides files
MAX_MEDIA_DRAW_CUBES = 220        # Frustum-culled forward-view cap (100% on-screen, smooth on i3)
MAX_VIDEO_UPDATES_PER_TICK = 2    # Max video frame uploads per frame to keep UI responsive

VIDEO_EXTS = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".wmv", ".m4v", ".flv", ".mpg", ".mpeg", ".3gp"}
MP4_LIKE_EXTS = {".mp4", ".mov", ".m4v"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif", ".tga", ".ico", ".tif", ".tiff"}
AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".wma"}
PDF_EXTS = {".pdf"}
EXE_EXTS = {".exe", ".msi", ".dll", ".sys", ".com", ".app", ".apk", ".bin"}
OFFICE_EXTS = {".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".ods", ".odp", ".rtf", ".epub"}
ARCHIVE_EXTS = {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso"}
TEXT_EXTS = {
    ".txt", ".py", ".json", ".md", ".csv", ".log", ".html", ".htm", ".css",
    ".js", ".ts", ".xml", ".yaml", ".yml", ".ini", ".cfg", ".toml", ".bat",
    ".sh", ".ps1", ".c", ".cpp", ".h", ".java", ".sql", ".go", ".rs", ".php",
}
SKIP_FILENAMES = {
    "jarvis_internal_state.json",
    "jarvis_state.json",
    "desktop.ini",
    "thumbs.db",
    ".ds_store",
}

# Color themes: (obsidian, primary_cyan, ice_highlight, warm_amber, atmospheric_bg)
COLOR_THEMES: Dict[str, Tuple[Tuple[float, float, float], ...]] = {
    "stark_blue": (
        (0.034, 0.088, 0.165),
        (0.14, 0.72, 1.00),
        (0.82, 0.96, 1.00),
        (1.00, 0.60, 0.12),
        (0.008, 0.024, 0.056),
    ),
    "ultron_ice": (
        (0.065, 0.165, 0.265),
        (0.28, 0.88, 1.00),
        (0.86, 0.99, 1.00),
        (1.00, 0.36, 0.18),
        (0.022, 0.064, 0.120),
    ),
    "jarvis_gold": (
        (0.155, 0.105, 0.045),
        (1.00, 0.66, 0.18),
        (1.00, 0.92, 0.72),
        (0.24, 0.82, 1.00),
        (0.052, 0.034, 0.014),
    ),
    "ultron_crimson": (
        (0.155, 0.048, 0.068),
        (1.00, 0.24, 0.22),
        (1.00, 0.78, 0.74),
        (0.24, 0.84, 1.00),
        (0.054, 0.016, 0.022),
    ),
    "vibranium_violet": (
        (0.115, 0.068, 0.195),
        (0.68, 0.34, 1.00),
        (0.92, 0.80, 1.00),
        (0.24, 0.88, 1.00),
        (0.034, 0.018, 0.070),
    ),
    "emerald_matrix": (
        (0.038, 0.145, 0.105),
        (0.16, 0.96, 0.64),
        (0.76, 1.00, 0.90),
        (1.00, 0.74, 0.22),
        (0.012, 0.052, 0.040),
    ),
}

GLOW_LEVEL_PRESETS: Dict[str, Tuple[float, float]] = {
    "OFF": (0.00, 0.00),
    "LOW": (0.35, 0.45),
    "MEDIUM": (0.72, 0.74),
    "HIGH": (1.10, 1.05),
    "ULTRA": (1.55, 1.45),
}

SMALL_CUBE_TEX = 128              # Fast low-res yet crisp & recognizable small-cube preview
SMALL_CUBE_STRIP_H = 24           # Compact label strip height for 128x128 preview cubes

DISPLAY_CUBE_GRIDS: Dict[int, Tuple[int, int]] = {
    1: (1, 1),
    2: (2, 1),
    4: (2, 2),
    6: (3, 2),
    8: (4, 2),
    9: (3, 3),
    12: (4, 3),
    15: (5, 3),
    16: (4, 4),
    18: (6, 3),
    20: (5, 4),
    24: (6, 4),
}

_UNIT_CUBE_CORNERS = np.array(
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
        4, 5, 6, 4, 6, 7,
        1, 0, 3, 1, 3, 2,
        5, 1, 2, 5, 2, 6,
        0, 4, 7, 0, 7, 3,
        7, 6, 2, 7, 2, 3,
        0, 1, 5, 0, 5, 4,
    ],
    dtype=np.int32,
)

_FACE_UV = np.array(
    [[0.0, 1.0], [1.0, 1.0], [1.0, 0.0], [0.0, 1.0], [1.0, 0.0], [0.0, 0.0]],
    dtype=np.float32,
)
_CUBE_BASE_UV = np.tile(_FACE_UV, (6, 1)).astype(np.float32)
_METALLIC_FACE_SHADE = np.array([1.08, 0.62, 0.90, 0.56, 1.18, 0.42], dtype=np.float32)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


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
    scale = clamp(float(scale), 0.35, 0.96)
    try:
        info = pygame.display.Info()
        sw = int(getattr(info, "current_w", 0) or 0)
        sh = int(getattr(info, "current_h", 0) or 0)
        if sw >= MIN_WINDOW_WIDTH and sh >= MIN_WINDOW_HEIGHT:
            w = max(MIN_WINDOW_WIDTH, int(sw * scale))
            h = max(MIN_WINDOW_HEIGHT, int(sh * scale))
            return (min(w, sw - 24), min(h, sh - 64))
    except Exception:
        pass
    return (1120, 680)


def _format_file_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024.0:.1f} KB"
    if num_bytes < 1024 * 1024 * 1024:
        return f"{num_bytes / (1024.0 * 1024.0):.1f} MB"
    return f"{num_bytes / (1024.0 * 1024.0 * 1024.0):.2f} GB"


def is_readable_video_file(file_path: str) -> bool:
    """Validates ISO BMFF moov atom before OpenCV opens MP4/MOV files."""
    try:
        if not os.path.isfile(file_path):
            return False
        size = os.path.getsize(file_path)
        if size < 512:
            return False
        ext = os.path.splitext(file_path)[1].lower()
        if ext in MP4_LIKE_EXTS:
            with open(file_path, "rb") as f:
                pos = 0
                has_moov = False
                steps = 0
                while pos + 8 <= size and steps < 64:
                    f.seek(pos)
                    hdr = f.read(8)
                    if len(hdr) < 8:
                        break
                    box_size = int.from_bytes(hdr[:4], "big")
                    box_type = hdr[4:8]
                    if box_type == b"moov":
                        has_moov = True
                        break
                    if box_size == 1:
                        ext_hdr = f.read(8)
                        if len(ext_hdr) < 8:
                            break
                        box_size = int.from_bytes(ext_hdr, "big")
                    elif box_size == 0:
                        break
                    if box_size < 8:
                        break
                    pos += box_size
                    steps += 1
                if not has_moov:
                    return False
        return True
    except OSError:
        return False


def create_cube_atlas_texture(theme: str = "stark_blue") -> int:
    """
    Synthesizes a 1024x1024 4x4 atlas of thick optical-crystal & brushed-chrome
    cube tiles with recessed internal glass depth, directional specular bevels,
    chrome corner brackets, frosted luminous cores, and micro-data ledgers.
    """
    obs, teal, ice, amber, _ = COLOR_THEMES.get(theme, COLOR_THEMES["stark_blue"])
    obs_v = np.array(obs, dtype=np.float32)
    teal_v = np.array(teal, dtype=np.float32)
    ice_v = np.array(ice, dtype=np.float32)
    amber_v = np.array(amber, dtype=np.float32)

    sz = 1024
    cell = 256
    atlas = np.zeros((sz, sz, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:cell, 0:cell].astype(np.float32)
    u = xx / float(cell)
    v = yy / float(cell)
    edge_d = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v))

    # Realistic directional metallic bevels + recessed optical glass depth frame
    top_left_bevel = ((u < 0.018) | (v < 0.018)).astype(np.float32)
    bot_right_bevel = ((u > 0.982) | (v > 0.982)).astype(np.float32)
    inner_recess = ((edge_d >= 0.045) & (edge_d < 0.068)).astype(np.float32)
    deep_cavity = (edge_d >= 0.068).astype(np.float32)
    fresnel_rim = np.exp(-((edge_d - 0.025) ** 2) / 0.0012)

    # Subtle brushed chrome corner brackets
    near_u = np.minimum(u, 1.0 - u)
    near_v = np.minimum(v, 1.0 - v)
    corner_l = (((near_u < 0.09) & (near_v < 0.028)) | ((near_v < 0.09) & (near_u < 0.028))).astype(np.float32)

    # Dual anamorphic glass reflection sweeps
    spec_band = np.exp(-((u * 0.78 + v * 0.62 - 0.54) ** 2) / 0.018)
    spec_band2 = np.exp(-((u * 0.65 - v * 0.75 + 0.14) ** 2) / 0.008)
    radial = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    rng = np.random.default_rng(778899)

    def _paint(tx: int, ty: int, idx: int) -> None:
        img = np.zeros((cell, cell, 4), dtype=np.float32)
        base_grad = (0.50 + 0.50 * (1.0 - v * 0.62) + 0.24 * spec_band)[:, :, None]

        if idx in (0, 1, 2, 3):
            # Thick smoked obsidian-chrome optical glass block with recessed inner server core
            img[:, :, :3] = obs_v * (0.68 + 0.62 * base_grad)
            img[:, :, :3] *= (1.0 - 0.24 * deep_cavity[:, :, None])
            img[:, :, :3] += teal_v * (0.18 * spec_band[:, :, None] + 0.08 * spec_band2[:, :, None])
            img[:, :, :3] += teal_v * (0.14 * fresnel_rim[:, :, None])
            bay_x = (np.abs(((u * (3 + idx)) % 1.0) - 0.5) > 0.468).astype(np.float32)
            bay_y = (np.abs(((v * (4 + (idx % 2) * 2)) % 1.0) - 0.5) > 0.468).astype(np.float32)
            seam = np.clip(bay_x + bay_y, 0.0, 1.0) * deep_cavity
            img[:, :, :3] *= (1.0 - 0.44 * seam[:, :, None])
            img[:, :, :3] += teal_v * (0.11 * seam[:, :, None])
            grain = rng.uniform(-0.014, 0.014, size=(cell, 1, 1)).astype(np.float32)
            img[:, :, :3] = np.clip(img[:, :, :3] + grain, 0.0, 1.0)
            img[:, :, :3] *= (1.0 - 0.35 * inner_recess[:, :, None])
            img[:, :, :3] += (ice_v * 0.32 + teal_v * 0.20) * top_left_bevel[:, :, None]
            img[:, :, :3] += ice_v * 0.20 * corner_l[:, :, None]
            img[:, :, :3] *= (1.0 - 0.55 * bot_right_bevel[:, :, None])
            img[:, :, 3] = 1.0

        elif idx in (4, 5, 6, 7):
            # Suspended internal micro-code ledger inside dark optical glass
            img[:, :, :3] = obs_v * (0.58 + 0.42 * base_grad) * (1.0 - 0.22 * deep_cavity[:, :, None])
            img[:, :, :3] += teal_v * (0.14 * spec_band[:, :, None] + 0.12 * fresnel_rim[:, :, None])
            for row in range(24, cell - 24, 6 if idx % 2 == 0 else 8):
                if rng.random() < 0.80:
                    x0 = int(rng.integers(22, 46))
                    x1 = int(rng.integers(x0 + 26, cell - 22))
                    bright = float(rng.uniform(0.32, 0.88))
                    col = ice_v if rng.random() < 0.24 else teal_v
                    img[row : row + 2, x0:x1, :3] = np.clip(img[row : row + 2, x0:x1, :3] + col * bright, 0.0, 1.0)
            img[15:18, 22 : cell - 22, :3] = np.clip(img[15:18, 22 : cell - 22, :3] + teal_v * 0.68, 0.0, 1.0)
            img[:, :, :3] *= (1.0 - 0.32 * inner_recess[:, :, None])
            img[:, :, :3] += (ice_v * 0.34 + teal_v * 0.22) * top_left_bevel[:, :, None]
            img[:, :, :3] += ice_v * 0.18 * corner_l[:, :, None]
            img[:, :, :3] *= (1.0 - 0.52 * bot_right_bevel[:, :, None])
            img[:, :, 3] = 1.0

        elif idx in (8, 9, 10):
            # Luminous frosted ice-white / cyan optical memory cubes (lens-flare drivers)
            core_glow = np.exp(-(radial ** 2) / (0.26 + 0.05 * (idx - 8)))
            img[:, :, :3] = teal_v * 0.46 + ice_v * (0.64 * core_glow[:, :, None])
            img[:, :, :3] += np.array([0.26, 0.30, 0.34], dtype=np.float32) * (core_glow[:, :, None] ** 2)
            sub_grid = ((np.abs(((u * 6.0) % 1.0) - 0.5) > 0.465) | (np.abs(((v * 6.0) % 1.0) - 0.5) > 0.465)).astype(np.float32)
            img[:, :, :3] *= (1.0 - 0.14 * sub_grid[:, :, None])
            img[:, :, :3] += ice_v * 0.22 * top_left_bevel[:, :, None]
            img[:, :, :3] *= (1.0 - 0.28 * bot_right_bevel[:, :, None])
            img[:, :, 3] = 1.0

        elif idx in (11, 12):
            # Holographic radial schematic glass block
            img[:, :, :3] = obs_v * (0.68 + 0.40 * base_grad) + teal_v * (0.16 * spec_band[:, :, None] + 0.12 * fresnel_rim[:, :, None])
            ring1 = np.exp(-((radial - 0.30) ** 2) / 0.00040)
            ring2 = np.exp(-((radial - 0.17) ** 2) / 0.00030)
            cross = ((np.abs(u - 0.5) < 0.005) | (np.abs(v - 0.5) < 0.005)).astype(np.float32) * (radial < 0.36)
            img[:, :, :3] += teal_v * (0.88 * ring1[:, :, None] + 0.72 * ring2[:, :, None] + 0.38 * cross[:, :, None])
            img[:, :, :3] += ice_v * 0.30 * top_left_bevel[:, :, None]
            img[:, :, :3] += ice_v * 0.20 * corner_l[:, :, None]
            img[:, :, :3] *= (1.0 - 0.50 * bot_right_bevel[:, :, None])
            img[:, :, 3] = 1.0

        elif idx in (13, 14):
            # Warm fiery-amber optical memory core
            core_glow = np.exp(-(radial ** 2) / 0.23)
            img[:, :, :3] = amber_v * (0.34 + 0.76 * core_glow[:, :, None])
            img[:, :, :3] += np.array([1.0, 0.92, 0.72], dtype=np.float32) * (0.42 * (core_glow[:, :, None] ** 2))
            for row in range(28, cell - 28, 12):
                if rng.random() < 0.65:
                    x0 = int(rng.integers(24, 58))
                    x1 = int(rng.integers(x0 + 28, cell - 24))
                    img[row : row + 2, x0:x1, :3] = np.clip(img[row : row + 2, x0:x1, :3] + 0.38, 0.0, 1.0)
            img[:, :, :3] += np.array([1.0, 0.85, 0.55], dtype=np.float32) * 0.28 * top_left_bevel[:, :, None]
            img[:, :, :3] *= (1.0 - 0.42 * bot_right_bevel[:, :, None])
            img[:, :, 3] = 1.0

        else:
            # Crimson archive anomaly core
            core_glow = np.exp(-(radial ** 2) / 0.23)
            crim = np.array([1.0, 0.22, 0.16], dtype=np.float32)
            img[:, :, :3] = crim * (0.28 + 0.66 * core_glow[:, :, None])
            img[:, :, :3] += np.array([1.0, 0.62, 0.52], dtype=np.float32) * 0.26 * top_left_bevel[:, :, None]
            img[:, :, :3] *= (1.0 - 0.46 * bot_right_bevel[:, :, None])
            img[:, :, 3] = 1.0

        atlas[ty * cell : (ty + 1) * cell, tx * cell : (tx + 1) * cell, :] = (np.clip(img, 0.0, 1.0) * 255.0).astype(np.uint8)

    for idx in range(16):
        _paint(idx % 4, idx // 4, idx)

    tex_id = int(glGenTextures(1))
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, sz, sz, 0, GL_RGBA, GL_UNSIGNED_BYTE, atlas)
    glBindTexture(GL_TEXTURE_2D, 0)
    return tex_id


class HorizonBackdrop:
    """360-degree atmospheric horizon dome centered on the camera so distant corridors never end in black."""

    def __init__(self, theme: str = "stark_blue") -> None:
        self.theme = theme
        self.tex_id: int = 0
        self.verts, self.uvs = self._build_sphere_mesh(radius=185.0, stacks=18, slices=32)

    @staticmethod
    def _build_sphere_mesh(radius: float, stacks: int, slices: int) -> Tuple[np.ndarray, np.ndarray]:
        vs: List[List[float]] = []
        ts: List[List[float]] = []
        for i in range(stacks):
            v0 = i / float(stacks)
            v1 = (i + 1) / float(stacks)
            phi0 = (v0 - 0.5) * math.pi
            phi1 = (v1 - 0.5) * math.pi
            c0, s0 = math.cos(phi0), math.sin(phi0)
            c1, s1 = math.cos(phi1), math.sin(phi1)
            for j in range(slices):
                u0 = j / float(slices)
                u1 = (j + 1) / float(slices)
                th0 = u0 * 2.0 * math.pi
                th1 = u1 * 2.0 * math.pi
                p00 = [radius * c0 * math.cos(th0), radius * s0, radius * c0 * math.sin(th0)]
                p10 = [radius * c0 * math.cos(th1), radius * s0, radius * c0 * math.sin(th1)]
                p11 = [radius * c1 * math.cos(th1), radius * s1, radius * c1 * math.sin(th1)]
                p01 = [radius * c1 * math.cos(th0), radius * s1, radius * c1 * math.sin(th0)]
                vs.extend([p00, p11, p10, p00, p01, p11])
                ts.extend([[u0, v0], [u1, v1], [u1, v0], [u0, v0], [u0, v1], [u1, v1]])
        return np.ascontiguousarray(vs, dtype=np.float32), np.ascontiguousarray(ts, dtype=np.float32)

    def _build_texture(self) -> int:
        _, teal, ice, amber, bg = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
        teal_v = np.array(teal, dtype=np.float32)
        ice_v = np.array(ice, dtype=np.float32)
        amber_v = np.array(amber, dtype=np.float32)
        bg_v = np.array(bg, dtype=np.float32)

        w, h = 1024, 512
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u = xx / float(w)
        v = yy / float(h)
        horiz = np.exp(-((v - 0.5) ** 2) / 0.068)
        soft_dome = np.exp(-((v - 0.5) ** 2) / 0.26)

        img = np.zeros((h, w, 3), dtype=np.float32)
        img[:, :, :] = bg_v[None, None, :] * (0.72 + 0.58 * soft_dome[:, :, None])
        img += teal_v[None, None, :] * (0.115 * horiz[:, :, None])

        shafts = (
            0.5
            + 0.5 * np.sin(u * 2.0 * math.pi * 12.0 + 0.6)
            * np.sin(u * 2.0 * math.pi * 29.0 + 1.9)
        )
        img += teal_v[None, None, :] * (0.065 * (shafts ** 2)[:, :, None] * horiz[:, :, None])

        # Cinematic volumetric haze & deep atmospheric nebula layers (no blocky squares)
        nebula = (
            0.55
            + 0.25 * np.sin(u * 2.0 * math.pi * 3.0 + np.cos(v * math.pi * 4.0) * 1.4)
            + 0.20 * np.cos(u * 2.0 * math.pi * 7.0 - v * math.pi * 6.0)
        )
        nebula = np.clip(nebula, 0.0, 1.0) ** 2.4
        img += teal_v[None, None, :] * (0.075 * nebula[:, :, None] * horiz[:, :, None])

        # Distant warm amber J.A.R.V.I.S. core glow pockets dissolved in blue mist
        rng = np.random.default_rng(424242)
        for _ in range(18):
            cx = float(rng.uniform(0.0, w))
            cy = float(clamp(rng.normal(h * 0.5, h * 0.16), h * 0.2, h * 0.8))
            rx = float(rng.uniform(28.0, 72.0))
            ry = float(rng.uniform(18.0, 48.0))
            x0, x1 = max(0, int(cx - rx * 2.2)), min(w, int(cx + rx * 2.2))
            y0, y1 = max(0, int(cy - ry * 2.2)), min(h, int(cy + ry * 2.2))
            if x1 <= x0 or y1 <= y0:
                continue
            gx = (xx[y0:y1, x0:x1] - cx) / rx
            gy = (yy[y0:y1, x0:x1] - cy) / ry
            g = np.exp(-(gx * gx + gy * gy))
            col = amber_v * float(rng.uniform(0.09, 0.18)) if rng.random() < 0.35 else ice_v * float(rng.uniform(0.07, 0.14))
            img[y0:y1, x0:x1, :] = np.clip(img[y0:y1, x0:x1, :] + col[None, None, :] * g[:, :, None], 0.0, 1.0)

        # Ultra-fine optical dust & pinpoint distant data stars
        for _ in range(1100):
            px = int(rng.integers(0, w))
            py = int(clamp(rng.normal(h * 0.5, h * 0.23), 2, h - 3))
            roll = rng.random()
            if roll < 0.15:
                col = amber_v * float(rng.uniform(0.28, 0.62))
            elif roll < 0.52:
                col = ice_v * float(rng.uniform(0.24, 0.54))
            else:
                col = teal_v * float(rng.uniform(0.16, 0.38))
            img[py, px, :] = np.clip(img[py, px, :] + col, 0.0, 1.0)
            if roll > 0.72:
                img[py - 1 : py + 2, px - 1 : px + 2, :] = np.clip(
                    img[py - 1 : py + 2, px - 1 : px + 2, :] + (col * 0.30)[None, None, :], 0.0, 1.0
                )

        # Soft anamorphic horizon light-band (no flat sky-sphere grid)
        band = np.exp(-((v - 0.5) ** 2) / 0.010)
        img = np.clip(img + ice_v[None, None, :] * (0.042 * band[:, :, None]), 0.0, 1.0)

        tex = int(glGenTextures(1))
        glBindTexture(GL_TEXTURE_2D, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, w, h, 0, GL_RGB, GL_UNSIGNED_BYTE, (img * 255.0).astype(np.uint8))
        glBindTexture(GL_TEXTURE_2D, 0)
        return tex

    def ensure_texture(self) -> None:
        if not self.tex_id:
            self.tex_id = self._build_texture()

    def set_theme(self, theme: str) -> None:
        if theme in COLOR_THEMES and theme != self.theme:
            self.release()
            self.theme = theme

    def release(self) -> None:
        if self.tex_id:
            try:
                glDeleteTextures([self.tex_id])
            except Exception:
                pass
            self.tex_id = 0

    def draw(self, cam_x: float, cam_y: float, cam_z: float) -> None:
        self.ensure_texture()
        glPushMatrix()
        glTranslatef(cam_x, cam_y, cam_z)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glDisable(GL_FOG)
        glDisable(GL_DEPTH_TEST)
        glDepthMask(False)
        glDisable(GL_BLEND)
        glDisable(GL_CULL_FACE)
        glDisableClientState(GL_COLOR_ARRAY)
        glEnable(GL_TEXTURE_2D)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)
        glBindTexture(GL_TEXTURE_2D, self.tex_id)
        glColor4f(1.0, 1.0, 1.0, 1.0)
        glVertexPointer(3, GL_FLOAT, 0, self.verts)
        glTexCoordPointer(2, GL_FLOAT, 0, self.uvs)
        glDrawArrays(GL_TRIANGLES, 0, len(self.verts))
        glBindTexture(GL_TEXTURE_2D, 0)
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)
        glDisable(GL_TEXTURE_2D)
        glEnableClientState(GL_COLOR_ARRAY)
        glDepthMask(True)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_FOG)
        glPopMatrix()


class CyberspaceSector:
    """Single 3D sector packing dense cube clusters around open fly-through space corridors."""

    def __init__(self, key: Tuple[int, int, int], chunk_size: float, theme: str) -> None:
        self.key = key
        self.solid_v = np.zeros((0, 3), dtype=np.float32)
        self.solid_uv = np.zeros((0, 2), dtype=np.float32)
        self.solid_c = np.zeros((0, 4), dtype=np.float32)
        self.rail_v = np.zeros((0, 3), dtype=np.float32)
        self.rail_c = np.zeros((0, 4), dtype=np.float32)
        self.dust_v = np.zeros((0, 3), dtype=np.float32)
        self.dust_c = np.zeros((0, 4), dtype=np.float32)
        self.pulse_base = np.zeros((0, 3), dtype=np.float32)
        self.pulse_dir = np.zeros((0, 3), dtype=np.float32)
        self.pulse_phase = np.zeros((0,), dtype=np.float32)
        self.pulse_c = np.zeros((0, 4), dtype=np.float32)
        # Architectural cube slots across all 360° walls/ceiling/floor for real file previews
        self.media_slots: List[Tuple[float, float, float, float, float, float, int]] = []

        self.vbo_sv: Optional[int] = None
        self.vbo_suv: Optional[int] = None
        self.vbo_sc: Optional[int] = None
        self.vbo_rv: Optional[int] = None
        self.vbo_rc: Optional[int] = None
        self._build(key, chunk_size, theme)

    def _build(self, key: Tuple[int, int, int], chunk_size: float, theme: str) -> None:
        gx, gy, gz = key
        h = hashlib.blake2b(f"{gx}:{gy}:{gz}:sector_v1".encode("utf-8"), digest_size=8).digest()
        seed = int.from_bytes(h, "little") & 0xFFFFFFFF
        rng = np.random.default_rng(seed)

        _, teal_rgb, ice_rgb, amber_rgb, _ = COLOR_THEMES.get(theme, COLOR_THEMES["stark_blue"])
        teal_arr = np.array(teal_rgb, dtype=np.float32)
        ice_arr = np.array(ice_rgb, dtype=np.float32)
        amber_arr = np.array(amber_rgb, dtype=np.float32)

        ox, oy, oz = gx * chunk_size, gy * chunk_size, gz * chunk_size
        sv_list: List[np.ndarray] = []
        suv_list: List[np.ndarray] = []
        sc_list: List[np.ndarray] = []
        rv_list: List[np.ndarray] = []
        rc_list: List[np.ndarray] = []

        corridor_half = chunk_size * 0.185
        octant_offset = chunk_size * 0.335
        octant_spread = chunk_size * 0.165

        tile_weights = np.array(
            [
                0.13, 0.13, 0.11, 0.10,
                0.10, 0.09, 0.08, 0.07,
                0.045, 0.035, 0.030,
                0.025, 0.020,
                0.018, 0.012,
                0.005,
            ],
            dtype=np.float64,
        )
        tile_weights /= tile_weights.sum()

        media_slots_local: List[Tuple[float, float, float, float, float, float, int]] = []

        def _append_cube(cx: float, cy: float, cz: float, dx: float, dy: float, dz: float, tile_id: int) -> None:
            center = np.array([cx, cy, cz], dtype=np.float32)
            dims = np.array([dx, dy, dz], dtype=np.float32)
            corners = (_UNIT_CUBE_CORNERS * dims[np.newaxis, :] + center[np.newaxis, :]).astype(np.float32)
            tx, ty = tile_id % 4, tile_id // 4
            uv = _CUBE_BASE_UV * 0.244 + np.array([tx * 0.25 + 0.003, ty * 0.25 + 0.003], dtype=np.float32)
            sv_list.append(corners[_CUBE_TRI_IDX])
            suv_list.append(uv)

            fc = np.empty((36, 4), dtype=np.float32)
            is_emissive = tile_id in (8, 9, 10, 13, 14)
            sheen = float(rng.uniform(0.96, 1.24)) if is_emissive else float(rng.uniform(0.76, 1.12))
            for f_i in range(6):
                sh = clamp(float(_METALLIC_FACE_SHADE[f_i]) * sheen, 0.26, 1.28)
                if is_emissive:
                    sh = max(sh, 0.88)
                fc[f_i * 6 : (f_i + 1) * 6, :3] = sh
                fc[f_i * 6 : (f_i + 1) * 6, 3] = 1.0
            sc_list.append(fc)

        for sx_sign in (-1.0, 1.0):
            for sy_sign in (-1.0, 1.0):
                for sz_sign in (-1.0, 1.0):
                    bx = ox + sx_sign * octant_offset
                    by = oy + sy_sign * octant_offset
                    bz = oz + sz_sign * octant_offset

                    for c_i in range(11):
                        lx = round((bx + float(rng.uniform(-octant_spread, octant_spread))) / 0.28) * 0.28
                        ly = round((by + float(rng.uniform(-octant_spread, octant_spread))) / 0.28) * 0.28
                        lz = round((bz + float(rng.uniform(-octant_spread, octant_spread))) / 0.28) * 0.28

                        if c_i <= 1:
                            base = float(rng.uniform(0.84, 1.38))
                        elif c_i <= 5:
                            base = float(rng.uniform(0.42, 0.78))
                        else:
                            base = float(rng.uniform(0.18, 0.36))

                        dx = base * float(rng.choice([1.0, 1.0, 1.0, 1.40]))
                        dy = base * float(rng.choice([1.0, 1.0, 0.72, 1.65]))
                        dz = base * float(rng.choice([1.0, 1.0, 1.0, 1.38]))

                        clear_x = abs(lx - ox) - dx * 0.5
                        clear_y = abs(ly - oy) - dy * 0.5
                        clear_z = abs(lz - oz) - dz * 0.5
                        if clear_x < corridor_half and clear_y < corridor_half:
                            continue
                        if clear_y < corridor_half and clear_z < corridor_half:
                            continue
                        if clear_x < corridor_half and clear_z < corridor_half:
                            continue

                        _append_cube(lx, ly, lz, dx, dy, dz, int(rng.choice(16, p=tile_weights)))

        if (gx + gy + gz) % 2 == 0 and (gx, gy, gz) != (0, 0, 0):
            for _ in range(4):
                sy_s = float(rng.choice([-1.0, 1.0]))
                lx = ox + float(rng.uniform(-chunk_size * 0.36, chunk_size * 0.36))
                ly = oy + sy_s * (corridor_half + float(rng.uniform(0.95, 2.20)))
                lz = oz + float(rng.uniform(-chunk_size * 0.36, chunk_size * 0.36))
                dx = float(rng.uniform(0.55, 1.15))
                dy = float(rng.uniform(0.40, 0.75))
                dz = float(rng.uniform(0.55, 1.15))
                if abs(ly - oy) - dy * 0.5 > corridor_half:
                    _append_cube(lx, ly, lz, dx, dy, dz, int(rng.choice(16, p=tile_weights)))

        p_bases: List[np.ndarray] = []
        p_dirs: List[np.ndarray] = []
        p_phases: List[float] = []
        p_cols: List[np.ndarray] = []

        for _ in range(10):
            axis = int(rng.choice([0, 1, 1, 2]))
            p0 = np.array(
                [
                    ox + float(rng.choice([-1.0, 1.0])) * octant_offset,
                    oy + float(rng.choice([-1.0, 1.0])) * octant_offset,
                    oz + float(rng.choice([-1.0, 1.0])) * octant_offset,
                ],
                dtype=np.float32,
            )
            span = float(rng.uniform(2.8, 8.0)) * float(rng.choice([-1.0, 1.0]))
            p1 = p0.copy()
            p1[axis] += span
            rv_list.append(np.vstack([p0, p1]))
            is_amber = rng.random() < 0.14
            rc = np.empty((2, 4), dtype=np.float32)
            rc[:, :3] = amber_arr if is_amber else teal_arr
            rc[0, 3] = 0.24
            rc[1, 3] = 0.03
            rc_list.append(rc)

            # Traveling optical light packet along this fiber-optic canyon rail
            dvec = np.zeros(3, dtype=np.float32)
            dvec[axis] = span
            p_bases.append(p0)
            p_dirs.append(dvec)
            p_phases.append(float(rng.uniform(0.0, 1.0)))
            pc = np.empty(4, dtype=np.float32)
            pc[:3] = amber_arr if is_amber else ice_arr
            pc[3] = 0.72
            p_cols.append(pc)

        n_dust = 14
        dv = np.empty((n_dust, 3), dtype=np.float32)
        dv[:, 0] = ox + rng.uniform(-chunk_size * 0.48, chunk_size * 0.48, size=n_dust)
        dv[:, 1] = oy + rng.uniform(-chunk_size * 0.48, chunk_size * 0.48, size=n_dust)
        dv[:, 2] = oz + rng.uniform(-chunk_size * 0.48, chunk_size * 0.48, size=n_dust)
        dc = np.empty((n_dust, 4), dtype=np.float32)
        for i in range(n_dust):
            dc[i, :3] = amber_arr if rng.random() < 0.15 else (ice_arr if rng.random() < 0.45 else teal_arr)
            dc[i, 3] = float(rng.uniform(0.18, 0.46))
        self.dust_v = np.ascontiguousarray(dv, dtype=np.float32)
        self.dust_c = np.ascontiguousarray(dc, dtype=np.float32)

        if p_bases:
            self.pulse_base = np.ascontiguousarray(p_bases, dtype=np.float32)
            self.pulse_dir = np.ascontiguousarray(p_dirs, dtype=np.float32)
            self.pulse_phase = np.ascontiguousarray(p_phases, dtype=np.float32)
            self.pulse_c = np.ascontiguousarray(p_cols, dtype=np.float32)

        if sv_list:
            self.solid_v = np.ascontiguousarray(np.vstack(sv_list), dtype=np.float32)
            self.solid_uv = np.ascontiguousarray(np.vstack(suv_list), dtype=np.float32)
            self.solid_c = np.ascontiguousarray(np.vstack(sc_list), dtype=np.float32)
        if rv_list:
            self.rail_v = np.ascontiguousarray(np.vstack(rv_list), dtype=np.float32)
            self.rail_c = np.ascontiguousarray(np.vstack(rc_list), dtype=np.float32)
        self.media_slots = media_slots_local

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
            self.vbo_rv = _up(self.rail_v)
            self.vbo_rc = _up(self.rail_c)
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        except Exception:
            self.release()

    def release(self) -> None:
        bufs = [b for b in (self.vbo_sv, self.vbo_suv, self.vbo_sc, self.vbo_rv, self.vbo_rc) if b is not None]
        if bufs:
            try:
                glDeleteBuffers(len(bufs), bufs)
            except Exception:
                pass
        self.vbo_sv = self.vbo_suv = self.vbo_sc = self.vbo_rv = self.vbo_rc = None

    def draw_solids(self) -> None:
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
            glBindBuffer(GL_ARRAY_BUFFER, 0)
            glVertexPointer(3, GL_FLOAT, 0, self.solid_v)
            glTexCoordPointer(2, GL_FLOAT, 0, self.solid_uv)
            glColorPointer(4, GL_FLOAT, 0, self.solid_c)
        glDrawArrays(GL_TRIANGLES, 0, len(self.solid_v))

    def draw_rails(self) -> None:
        if len(self.rail_v) == 0:
            return
        if self.vbo_rv is not None and self.vbo_rc is not None:
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo_rv)
            glVertexPointer(3, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo_rc)
            glColorPointer(4, GL_FLOAT, 0, ctypes.c_void_p(0))
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        else:
            glBindBuffer(GL_ARRAY_BUFFER, 0)
            glVertexPointer(3, GL_FLOAT, 0, self.rail_v)
            glColorPointer(4, GL_FLOAT, 0, self.rail_c)
        glDrawArrays(GL_LINES, 0, len(self.rail_v))

    def draw_dust_and_pulses(self, now_t: float) -> None:
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        if len(self.dust_v) > 0:
            glVertexPointer(3, GL_FLOAT, 0, self.dust_v)
            glColorPointer(4, GL_FLOAT, 0, self.dust_c)
            glDrawArrays(GL_POINTS, 0, len(self.dust_v))
        if len(self.pulse_base) > 0:
            t = ((self.pulse_phase + now_t * 0.22) % 1.0)[:, np.newaxis]
            pts = np.ascontiguousarray(self.pulse_base + self.pulse_dir * t, dtype=np.float32)
            glVertexPointer(3, GL_FLOAT, 0, pts)
            glColorPointer(4, GL_FLOAT, 0, self.pulse_c)
            glDrawArrays(GL_POINTS, 0, len(pts))


class CyberspaceWorld:
    """Streams a full 360-degree sphere of sectors around the camera with a seamless horizon dome."""

    def __init__(self, chunk_size: float = 8.4, radius_chunks: int = 3, theme: str = "stark_blue") -> None:
        self.chunk_size = chunk_size
        self.radius_chunks = radius_chunks
        self.theme = theme if theme in COLOR_THEMES else "stark_blue"
        self.chunks: Dict[Tuple[int, int, int], CyberspaceSector] = {}
        self._last_center: Optional[Tuple[int, int, int]] = None
        self.atlas_tex: int = 0
        self.skybox = HorizonBackdrop(theme=self.theme)

    def ensure_atlas(self) -> None:
        if not self.atlas_tex:
            self.atlas_tex = create_cube_atlas_texture(self.theme)

    def set_theme(self, theme: str) -> None:
        t = theme.strip().lower()
        if t in COLOR_THEMES and t != self.theme:
            self.release()
            self.theme = t
            self.skybox.set_theme(t)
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
        self.skybox.release()

    def reupload_all(self) -> None:
        self.atlas_tex = 0
        self.skybox.tex_id = 0
        self.ensure_atlas()
        for ch in self.chunks.values():
            ch.vbo_sv = ch.vbo_suv = ch.vbo_sc = ch.vbo_rv = ch.vbo_rc = None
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
        r2_limit = r * r + 3
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dy * dy + dz * dz <= r2_limit:
                        needed.add((cx + dx, cy + dy, cz + dz))

        for old_k in list(self.chunks.keys()):
            if old_k not in needed:
                self.chunks[old_k].release()
                del self.chunks[old_k]

        for k in needed:
            if k not in self.chunks:
                ch = CyberspaceSector(k, self.chunk_size, self.theme)
                ch.upload()
                self.chunks[k] = ch

    def draw(self, cam_x: float = 0.0, cam_y: float = 0.0, cam_z: float = 0.0, now_t: float = 0.0) -> None:
        self.skybox.draw(cam_x, cam_y, cam_z)
        self.ensure_atlas()

        glEnable(GL_DEPTH_TEST)
        glDepthMask(True)
        glEnable(GL_CULL_FACE)
        glDisable(GL_BLEND)
        glEnable(GL_TEXTURE_2D)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)
        glBindTexture(GL_TEXTURE_2D, self.atlas_tex)
        for ch in self.chunks.values():
            ch.draw_solids()
        glBindTexture(GL_TEXTURE_2D, 0)
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_CULL_FACE)

        glEnable(GL_BLEND)
        glDepthMask(False)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glLineWidth(1.0)
        for ch in self.chunks.values():
            ch.draw_rails()
        glEnable(GL_POINT_SMOOTH)
        glPointSize(2.8)
        for ch in self.chunks.values():
            ch.draw_dust_and_pulses(now_t)
        self._draw_energy_streams(cam_x, cam_y, cam_z, now_t)
        glDepthMask(True)

    def _draw_energy_streams(self, cam_x: float, cam_y: float, cam_z: float, now_t: float) -> None:
        """High-speed 3D optical data filaments racing through the metallic canyons around the camera."""
        _, teal, ice, amber, _ = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
        n = 44
        verts = np.empty((n * 2, 3), dtype=np.float32)
        cols = np.empty((n * 2, 4), dtype=np.float32)
        span = 46.0
        for i in range(n):
            axis = i % 3
            s1 = math.sin(i * 12.9898) * 43758.5453
            s2 = math.sin(i * 78.233 + 1.7) * 43758.5453
            s3 = math.sin(i * 39.346 + 4.1) * 43758.5453
            u1 = (s1 - math.floor(s1)) * 2.0 - 1.0
            u2 = (s2 - math.floor(s2)) * 2.0 - 1.0
            u3 = s3 - math.floor(s3)
            # Keep streaks outside the immediate camera eye zone
            off1 = u1 * 18.0 + (2.0 if u1 >= 0.0 else -2.0)
            off2 = u2 * 14.0 + (1.8 if u2 >= 0.0 else -1.8)
            speed = 11.0 + (i % 7) * 3.4
            direction = 1.0 if (i % 2 == 0) else -1.0
            pos_along = (((now_t * speed * direction + u3 * span) % span) - span * 0.5)
            streak_len = 2.4 + (i % 5) * 0.85

            if axis == 0:
                p0 = (cam_x + pos_along, cam_y + off1, cam_z + off2)
                p1 = (cam_x + pos_along - streak_len * direction, cam_y + off1, cam_z + off2)
            elif axis == 1:
                p0 = (cam_x + off1, cam_y + pos_along, cam_z + off2)
                p1 = (cam_x + off1, cam_y + pos_along - streak_len * direction, cam_z + off2)
            else:
                p0 = (cam_x + off1, cam_y + off2, cam_z + pos_along)
                p1 = (cam_x + off1, cam_y + off2, cam_z + pos_along - streak_len * direction)

            verts[i * 2] = p0
            verts[i * 2 + 1] = p1
            if i % 6 == 0:
                c_head = (amber[0], amber[1], amber[2], 0.88)
                c_tail = (amber[0], amber[1], amber[2], 0.0)
            elif i % 3 == 0:
                c_head = (ice[0], ice[1], ice[2], 0.80)
                c_tail = (teal[0], teal[1], teal[2], 0.0)
            else:
                c_head = (teal[0], teal[1], teal[2], 0.72)
                c_tail = (teal[0], teal[1], teal[2], 0.0)
            cols[i * 2] = c_head
            cols[i * 2 + 1] = c_tail

        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glLineWidth(1.6)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, verts)
        glColorPointer(4, GL_FLOAT, 0, cols)
        glDrawArrays(GL_LINES, 0, n * 2)


class AudioTrackPlayer:
    """Plays audio for expanded videos using ffmpeg+pygame.mixer, native Windows MediaPlayer, or ffplay."""

    def __init__(self) -> None:
        self._proc: Optional[subprocess.Popen] = None
        self._temp_wav: Optional[str] = None
        self._using_mixer: bool = False
        self._paused: bool = False

    def play(self, media_path: str, loop: bool = True) -> None:
        self.stop()
        if not media_path or not os.path.isfile(media_path):
            return
        self._paused = False

        ext = os.path.splitext(media_path)[1].lower()
        if ext in (".wav", ".mp3", ".ogg"):
            if self._play_via_mixer(media_path, loop):
                return

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin and self._extract_and_play_mixer(ffmpeg_bin, media_path, loop):
            return

        if os.name == "nt" and self._play_via_win_wpf(media_path, loop):
            return

        ffplay_bin = shutil.which("ffplay")
        if ffplay_bin:
            try:
                cmd = [ffplay_bin, "-nodisp", "-loglevel", "quiet"]
                cmd.extend(["-loop", "0"] if loop else ["-autoexit"])
                cmd.append(media_path)
                creation = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                self._proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=creation,
                )
            except Exception:
                self._proc = None

    def _play_via_mixer(self, audio_path: str, loop: bool) -> bool:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.play(-1 if loop else 0)
            self._using_mixer = True
            return True
        except Exception:
            return False

    def _extract_and_play_mixer(self, ffmpeg_bin: str, media_path: str, loop: bool) -> bool:
        try:
            fd, wav_path = tempfile.mkstemp(prefix="jarvis_audio_", suffix=".wav")
            os.close(fd)
            creation = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            res = subprocess.run(
                [
                    ffmpeg_bin, "-y", "-i", media_path,
                    "-vn", "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2",
                    wav_path,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=12,
                creationflags=creation,
            )
            if res.returncode == 0 and os.path.isfile(wav_path) and os.path.getsize(wav_path) > 100:
                self._temp_wav = wav_path
                if self._play_via_mixer(wav_path, loop):
                    return True
            try:
                os.remove(wav_path)
            except OSError:
                pass
        except Exception:
            pass
        return False

    def _play_via_win_wpf(self, media_path: str, loop: bool) -> bool:
        try:
            abs_p = os.path.abspath(media_path).replace("'", "''")
            loop_flag = "$true" if loop else "$false"
            ps_script = (
                "Add-Type -AssemblyName PresentationCore; "
                "$p = New-Object System.Windows.Media.MediaPlayer; "
                f"$p.Open([Uri]::new('{abs_p}')); "
                "$p.Volume = 0.92; "
                "$p.Play(); "
                f"$doLoop = {loop_flag}; "
                "while ($true) { "
                "  if ([Console]::In.Peek() -ne -1) { "
                "    $cmd = [Console]::In.ReadLine(); "
                "    if ($cmd -eq 'PAUSE') { $p.Pause() } "
                "    elseif ($cmd -eq 'PLAY') { $p.Play() } "
                "    elseif ($cmd -eq 'QUIT') { $p.Stop(); $p.Close(); break } "
                "  } "
                "  if ($doLoop -and $p.NaturalDuration.HasTimeSpan -and "
                "      $p.Position.TotalSeconds -ge ($p.NaturalDuration.TimeSpan.TotalSeconds - 0.12)) { "
                "    $p.Position = [TimeSpan]::Zero; $p.Play(); "
                "  } "
                "  Start-Sleep -Milliseconds 60; "
                "}"
            )
            creation = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            self._proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-STA", "-Command", ps_script],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                text=True,
                creationflags=creation,
            )
            return True
        except Exception:
            self._proc = None
            return False

    def set_paused(self, paused: bool) -> None:
        if paused == self._paused:
            return
        self._paused = paused
        if self._using_mixer:
            try:
                if paused:
                    pygame.mixer.music.pause()
                else:
                    pygame.mixer.music.unpause()
            except Exception:
                pass
        elif self._proc is not None and self._proc.stdin is not None:
            try:
                self._proc.stdin.write("PAUSE\n" if paused else "PLAY\n")
                self._proc.stdin.flush()
            except Exception:
                pass

    def stop(self) -> None:
        if self._using_mixer:
            try:
                pygame.mixer.music.stop()
                if hasattr(pygame.mixer.music, "unload"):
                    pygame.mixer.music.unload()
            except Exception:
                pass
            self._using_mixer = False

        if self._proc is not None:
            try:
                if self._proc.stdin is not None:
                    self._proc.stdin.write("QUIT\n")
                    self._proc.stdin.flush()
            except Exception:
                pass
            try:
                self._proc.terminate()
                self._proc.wait(timeout=0.5)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None

        if self._temp_wav:
            try:
                if os.path.exists(self._temp_wav):
                    os.remove(self._temp_wav)
            except OSError:
                pass
            self._temp_wav = None
        self._paused = False


@dataclass
class PreparedFileCubeData:
    """Off-thread prepared payload for one file cube (zero OpenGL calls in worker threads)."""
    generation: int
    index: int
    file_path: str
    filename: str
    ext: str
    kind: str
    size_str: str
    pos: Tuple[float, float, float]
    yaw: float
    cube_size: float = 1.05
    date_label: str = ""
    video_valid: bool = False
    thumb_rgb: Optional[np.ndarray] = None
    preview_lines: List[str] = field(default_factory=list)


def _prepare_file_cube_worker(
    generation: int,
    idx: int,
    fpath: str,
    pos_override: Optional[Tuple[float, float, float]] = None,
    yaw_override: Optional[float] = None,
    cube_size: float = 1.05,
    date_label: str = "",
    tex_w: int = SMALL_CUBE_TEX,
    tex_h: int = SMALL_CUBE_TEX,
) -> PreparedFileCubeData:
    """Runs inside ThreadPoolExecutor workers (10-30 files in parallel, never touches main thread)."""
    filename = os.path.basename(fpath)
    ext = os.path.splitext(filename)[1].lower()
    if ext in VIDEO_EXTS:
        kind = "video"
    elif ext in IMAGE_EXTS:
        kind = "image"
    elif ext in AUDIO_EXTS:
        kind = "audio"
    elif ext in PDF_EXTS:
        kind = "pdf"
    elif ext in EXE_EXTS:
        kind = "exe"
    elif ext in OFFICE_EXTS:
        kind = "office"
    elif ext in ARCHIVE_EXTS:
        kind = "archive"
    elif ext in TEXT_EXTS:
        kind = "text"
    else:
        kind = "other"

    try:
        size_str = _format_file_size(os.path.getsize(fpath))
    except OSError:
        size_str = ""

    if pos_override is not None:
        x_off, y_off, z_off = pos_override
    else:
        ang = idx * 2.399963229728653
        rad = 3.6 + (idx // 10) * 2.2
        x_off = math.cos(ang) * rad
        y_off = 0.0
        z_off = math.sin(ang) * rad
    yaw = yaw_override if yaw_override is not None else 0.0

    data = PreparedFileCubeData(
        generation=generation,
        index=idx,
        file_path=fpath,
        filename=filename,
        ext=ext,
        kind=kind,
        size_str=size_str,
        pos=(x_off, y_off, z_off),
        yaw=yaw,
        cube_size=cube_size,
        date_label=date_label,
    )

    vh = tex_h - SMALL_CUBE_STRIP_H
    if kind == "video":
        data.video_valid = is_readable_video_file(fpath)
        if data.video_valid and HAS_CV2 and cv2 is not None:
            cap = None
            try:
                cap = cv2.VideoCapture(fpath)
                if cap.isOpened():
                    ok, frame = cap.read()
                    if ok and frame is not None:
                        resized = cv2.resize(frame, (tex_w, vh), interpolation=cv2.INTER_AREA)
                        data.thumb_rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
            except Exception:
                pass
            finally:
                if cap is not None:
                    try:
                        cap.release()
                    except Exception:
                        pass
    elif kind == "image":
        if HAS_CV2 and cv2 is not None:
            try:
                img = cv2.imread(fpath, cv2.IMREAD_COLOR)
                if img is not None:
                    resized = cv2.resize(img, (tex_w, vh), interpolation=cv2.INTER_AREA)
                    data.thumb_rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
            except Exception:
                pass
    elif kind == "text":
        try:
            with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                for _ in range(9):
                    ln = f.readline()
                    if not ln:
                        break
                    data.preview_lines.append(ln.rstrip("\r\n")[:29])
        except Exception:
            data.preview_lines = ["[Click cube to view text]"]
    elif kind == "pdf":
        try:
            with open(fpath, "rb") as f:
                chunk = f.read(524288)
            pages = len(re.findall(rb"/Type\s*/Page\b(?!s)", chunk))
            pg_str = f"Pages: ~{pages}" if pages > 0 else "PDF Document"
            data.preview_lines = [pg_str, f"Size: {size_str}", "", "Click cube to inspect", "PDF metadata"]
        except Exception:
            data.preview_lines = ["PDF Document", f"Size: {size_str}"]
    elif kind == "exe":
        data.preview_lines = ["EXECUTABLE FILE", f"Size: {size_str}", "", "Safe preview only", "(never auto-runs)"]
    elif kind == "audio":
        data.preview_lines = ["AUDIO TRACK", f"Size: {size_str}", "", "Click cube to play", "audio on screen"]
    elif kind == "office":
        snippet = ""
        if ext in (".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp") and zipfile.is_zipfile(fpath):
            try:
                with zipfile.ZipFile(fpath, "r") as zf:
                    names = zf.namelist()
                    snippet = f"Archive entries: {len(names)}"
            except Exception:
                snippet = "Office Document"
        data.preview_lines = [f"{ext[1:].upper()} DOCUMENT", f"Size: {size_str}", snippet, "", "Click cube to inspect"]
    elif kind == "archive":
        info = "Compressed Archive"
        if ext == ".zip" and zipfile.is_zipfile(fpath):
            try:
                with zipfile.ZipFile(fpath, "r") as zf:
                    info = f"Files inside: {len(zf.namelist())}"
            except Exception:
                pass
        data.preview_lines = [info, f"Size: {size_str}", "", "Click cube to inspect"]

    return data


class FolderFileCube:
    """Single clickable 3D cube representing one file from the watched folder."""

    def __init__(self, prep: PreparedFileCubeData, size: float = 0.90) -> None:
        self.index: int = prep.index
        self.file_path = prep.file_path
        self.filename = prep.filename
        self.ext = prep.ext
        self.kind = prep.kind
        self.size_str = prep.size_str
        self.pos = prep.pos
        self.size = prep.cube_size if prep.cube_size > 0 else size
        self.yaw = prep.yaw
        self.date_label = prep.date_label
        self.video_valid = prep.video_valid
        self._preview_lines = prep.preview_lines
        self._thumb_rgb = prep.thumb_rgb

        self.tex_id: Optional[int] = None
        self.tex_w = SMALL_CUBE_TEX
        self.tex_h = SMALL_CUBE_TEX
        self._cap: Any = None
        self._last_vid_ts: float = 0.0
        self._preview_interval: float = 1.0 / 12.0
        self._paused_for_expand: bool = False
        self._static_ready: bool = False
        self._label_strip: Optional[np.ndarray] = None
        self._spawn_t: float = 0.0

    def _build_label_strip(self, tag: str, accent_rgb: Tuple[int, int, int]) -> np.ndarray:
        sh = SMALL_CUBE_STRIP_H
        surf = pygame.Surface((self.tex_w, sh))
        surf.fill((7, 15, 26))
        try:
            pygame.draw.line(surf, accent_rgb, (0, 0), (self.tex_w, 0), 1)
            f_tag = pygame.font.SysFont("consolas", 9, bold=True)
            f_name = pygame.font.SysFont("consolas", 10, bold=True)
            surf.blit(f_tag.render(tag[:18], True, accent_rgb), (4, 2))
            short_name = self.filename if len(self.filename) <= 18 else (self.filename[:15] + "...")
            surf.blit(f_name.render(short_name, True, (226, 246, 255)), (4, 12))
        except Exception:
            pass
        raw = pygame.image.tostring(surf, "RGB", False)
        return np.frombuffer(raw, dtype=np.uint8).reshape((sh, self.tex_w, 3)).copy()

    def _ensure_tex(self) -> None:
        if self.tex_id is None:
            self.tex_id = int(glGenTextures(1))
            glBindTexture(GL_TEXTURE_2D, self.tex_id)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            blank = np.full((self.tex_h, self.tex_w, 3), 18, dtype=np.uint8)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, self.tex_w, self.tex_h, 0, GL_RGB, GL_UNSIGNED_BYTE, blank)
            glBindTexture(GL_TEXTURE_2D, 0)

    def _upload_rgb(self, rgb: np.ndarray) -> None:
        self._ensure_tex()
        glBindTexture(GL_TEXTURE_2D, self.tex_id)
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, self.tex_w, self.tex_h, GL_RGB, GL_UNSIGNED_BYTE, np.ascontiguousarray(rgb))
        glBindTexture(GL_TEXTURE_2D, 0)

    def set_live_decoder(self, active: bool) -> None:
        if self.kind != "video" or not self.video_valid or not HAS_CV2 or cv2 is None:
            return
        if active and not self._paused_for_expand:
            if self._cap is None:
                try:
                    cap = cv2.VideoCapture(self.file_path)
                    if cap.isOpened():
                        self._cap = cap
                    else:
                        cap.release()
                except Exception:
                    self._cap = None
        else:
            if self._cap is not None:
                try:
                    self._cap.release()
                except Exception:
                    pass
                self._cap = None

    def _build_initial_card(self) -> np.ndarray:
        vh = self.tex_h - SMALL_CUBE_STRIP_H
        if self.kind == "video":
            self._label_strip = self._build_label_strip("VIDEO  [CLICK FOR SCREEN]", (72, 224, 255))
            if self._thumb_rgb is not None:
                canvas = np.empty((self.tex_h, self.tex_w, 3), dtype=np.uint8)
                canvas[:vh, :, :] = self._thumb_rgb
                canvas[vh:, :, :] = self._label_strip
                return canvas

        if self.kind == "image":
            strip = self._build_label_strip("IMAGE  [CLICK TO EXPAND]", (110, 240, 255))
            if self._thumb_rgb is not None:
                canvas = np.empty((self.tex_h, self.tex_w, 3), dtype=np.uint8)
                canvas[:vh, :, :] = self._thumb_rgb
                canvas[vh:, :, :] = strip
                return canvas
            try:
                surf = pygame.image.load(self.file_path)
                surf = pygame.transform.smoothscale(surf, (self.tex_w, vh))
                full = pygame.Surface((self.tex_w, self.tex_h))
                full.fill((8, 18, 30))
                full.blit(surf, (0, 0))
                raw = pygame.image.tostring(full, "RGB", False)
                arr = np.frombuffer(raw, dtype=np.uint8).reshape((self.tex_h, self.tex_w, 3)).copy()
                arr[vh:, :, :] = strip
                return arr
            except Exception:
                pass

        surf = pygame.Surface((self.tex_w, self.tex_h))
        surf.fill((10, 22, 38))
        accent_map = {
            "video": (72, 224, 255),
            "image": (110, 240, 255),
            "text": (255, 178, 64),
            "pdf": (255, 92, 92),
            "exe": (255, 118, 48),
            "audio": (98, 255, 188),
            "office": (92, 178, 255),
            "archive": (200, 152, 255),
            "other": (132, 206, 242),
        }
        accent = accent_map.get(self.kind, (140, 210, 255))
        try:
            pygame.draw.rect(surf, accent, (2, 2, self.tex_w - 4, self.tex_h - 4), 1)
            f_hdr = pygame.font.SysFont("consolas", 11, bold=True)
            f_body = pygame.font.SysFont("consolas", 9)
            if self.kind == "other":
                # Unknown format: clean cube showing ONLY the filename
                name = self.filename
                chunks = [name[i : i + 16] for i in range(0, min(len(name), 64), 16)] or ["FILE"]
                y0 = max(16, (self.tex_h - len(chunks) * 15) // 2)
                for ch in chunks:
                    ts = f_hdr.render(ch, True, (226, 246, 255))
                    tw = max(0, (self.tex_w - ts.get_width()) // 2)
                    surf.blit(ts, (tw, y0))
                    y0 += 15
            else:
                ext_label = self.ext[1:].upper() if self.ext else self.kind.upper()
                surf.blit(f_hdr.render(f"{ext_label} {self.size_str}"[:18], True, accent), (6, 6))
                pygame.draw.line(surf, accent, (6, 20), (self.tex_w - 6, 20), 1)
                short_name = self.filename if len(self.filename) <= 17 else (self.filename[:14] + "...")
                surf.blit(f_hdr.render(short_name, True, (236, 248, 255)), (6, 24))

                if self.kind in ("text", "pdf", "exe", "audio", "office", "archive"):
                    lines = self._preview_lines or [f"{ext_label} FILE"]
                elif self.kind == "video":
                    if not self.video_valid:
                        lines = ["VIDEO FILE", "Incomplete MP4"]
                    else:
                        lines = ["VIDEO NODE", "Click to expand", "4-24 cubes"]
                else:
                    lines = [self.filename[:18]]

                y = 40
                for ln in lines[:6]:
                    surf.blit(f_body.render(str(ln)[:20], True, (186, 228, 250)), (6, y))
                    y += 12
        except Exception:
            pass
        raw = pygame.image.tostring(surf, "RGB", False)
        return np.frombuffer(raw, dtype=np.uint8).reshape((self.tex_h, self.tex_w, 3)).copy()

    def upload_initial_texture(self) -> None:
        if not self._static_ready:
            self._upload_rgb(self._build_initial_card())
            self._static_ready = True

    def update(self, now_t: float) -> None:
        self._spawn_t = min(1.0, self._spawn_t + 0.08)
        if not self._static_ready:
            self.upload_initial_texture()
            return
        if self.kind == "video" and self._cap is not None and not self._paused_for_expand:
            if now_t - self._last_vid_ts >= self._preview_interval:
                self._last_vid_ts = now_t
                ok, frame = self._cap.read()
                if not ok:
                    self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, frame = self._cap.read()
                if ok and frame is not None:
                    vh = self.tex_h - SMALL_CUBE_STRIP_H
                    resized = cv2.resize(frame, (self.tex_w, vh), interpolation=cv2.INTER_AREA)
                    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
                    canvas = np.empty((self.tex_h, self.tex_w, 3), dtype=np.uint8)
                    canvas[:vh, :, :] = rgb
                    if self._label_strip is not None:
                        canvas[vh:, :, :] = self._label_strip
                    self._upload_rgb(canvas)

    def draw_at(
        self,
        px: float,
        py: float,
        pz: float,
        dx: float,
        dy: float,
        dz: float,
        hovered: bool = False,
        glow_mul: float = 1.0,
        shade: float = 1.0,
    ) -> None:
        if not self._static_ready or self.tex_id is None:
            return
        ease = 1.0 - (1.0 - self._spawn_t) ** 3
        hx = dx * 0.5 * max(0.08, ease)
        hy = dy * 0.5 * max(0.08, ease)
        hz = dz * 0.5 * max(0.08, ease)

        glPushMatrix()
        glTranslatef(px, py, pz)
        glScalef(hx * 2.0, hy * 2.0, hz * 2.0)
        h = 0.5

        glEnable(GL_DEPTH_TEST)
        glDepthMask(True)
        glDisable(GL_BLEND)
        glDisable(GL_CULL_FACE)
        glDisableClientState(GL_COLOR_ARRAY)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.tex_id)

        tint = (1.20 if hovered else 0.98) * shade
        # Directional cinema key-light shading matching brushed obsidian-chrome architecture
        glBegin(GL_QUADS)
        glColor4f(0.95 * tint, 0.98 * tint, 1.04 * tint, 1.0)
        glTexCoord2f(0.0, 1.0); glVertex3f(-h, -h, +h)
        glTexCoord2f(1.0, 1.0); glVertex3f(+h, -h, +h)
        glTexCoord2f(1.0, 0.0); glVertex3f(+h, +h, +h)
        glTexCoord2f(0.0, 0.0); glVertex3f(-h, +h, +h)

        glColor4f(0.66 * tint, 0.74 * tint, 0.86 * tint, 1.0)
        glTexCoord2f(0.0, 1.0); glVertex3f(+h, -h, -h)
        glTexCoord2f(1.0, 1.0); glVertex3f(-h, -h, -h)
        glTexCoord2f(1.0, 0.0); glVertex3f(-h, +h, -h)
        glTexCoord2f(0.0, 0.0); glVertex3f(+h, +h, -h)

        glColor4f(0.84 * tint, 0.90 * tint, 1.00 * tint, 1.0)
        glTexCoord2f(0.0, 1.0); glVertex3f(+h, -h, +h)
        glTexCoord2f(1.0, 1.0); glVertex3f(+h, -h, -h)
        glTexCoord2f(1.0, 0.0); glVertex3f(+h, +h, -h)
        glTexCoord2f(0.0, 0.0); glVertex3f(+h, +h, +h)

        glColor4f(0.70 * tint, 0.78 * tint, 0.90 * tint, 1.0)
        glTexCoord2f(0.0, 1.0); glVertex3f(-h, -h, -h)
        glTexCoord2f(1.0, 1.0); glVertex3f(-h, -h, +h)
        glTexCoord2f(1.0, 0.0); glVertex3f(-h, +h, +h)
        glTexCoord2f(0.0, 0.0); glVertex3f(-h, +h, -h)

        glColor4f(1.02 * tint, 1.08 * tint, 1.18 * tint, 1.0)
        glTexCoord2f(0.0, 1.0); glVertex3f(-h, +h, +h)
        glTexCoord2f(1.0, 1.0); glVertex3f(+h, +h, +h)
        glTexCoord2f(1.0, 0.0); glVertex3f(+h, +h, -h)
        glTexCoord2f(0.0, 0.0); glVertex3f(-h, +h, -h)

        glColor4f(0.42 * tint, 0.52 * tint, 0.68 * tint, 1.0)
        glTexCoord2f(0.0, 1.0); glVertex3f(-h, -h, -h)
        glTexCoord2f(1.0, 1.0); glVertex3f(+h, -h, -h)
        glTexCoord2f(1.0, 0.0); glVertex3f(+h, -h, +h)
        glTexCoord2f(0.0, 0.0); glVertex3f(-h, -h, +h)
        glEnd()

        glBindTexture(GL_TEXTURE_2D, 0)
        glDisable(GL_TEXTURE_2D)

        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glLineWidth(2.2 if hovered else 1.2)
        if self.kind == "video":
            r, g, b = (0.30, 0.92, 1.00)
        elif self.kind == "image":
            r, g, b = (0.60, 0.96, 1.00)
        else:
            r, g, b = (1.00, 0.68, 0.22)
        alpha = clamp((0.88 if hovered else 0.24) * glow_mul * shade, 0.08, 0.95)
        glColor4f(r, g, b, alpha)
        eh = h * 1.015
        glBegin(GL_LINES)
        for a, b_i in (
            (0, 1), (1, 2), (2, 3), (3, 0),
            (4, 5), (5, 6), (6, 7), (7, 4),
            (0, 4), (1, 5), (2, 6), (3, 7),
        ):
            ca = _UNIT_CUBE_CORNERS[a] * (eh * 2.0)
            cb = _UNIT_CUBE_CORNERS[b_i] * (eh * 2.0)
            glVertex3f(float(ca[0]), float(ca[1]), float(ca[2]))
            glVertex3f(float(cb[0]), float(cb[1]), float(cb[2]))
        glEnd()
        glEnableClientState(GL_COLOR_ARRAY)
        glPopMatrix()

    def draw(self, hovered: bool = False, glow_mul: float = 1.0) -> None:
        px, py, pz = self.pos
        self.draw_at(px, py, pz, self.size, self.size, self.size, hovered=hovered, glow_mul=glow_mul, shade=1.0)

    @staticmethod
    def ray_intersect_box(
        ray_o: np.ndarray,
        ray_d: np.ndarray,
        center: Tuple[float, float, float],
        dims: Tuple[float, float, float],
    ) -> Optional[float]:
        c = np.array(center, dtype=np.float64)
        h = np.array(dims, dtype=np.float64) * 0.54
        bmin = c - h
        bmax = c + h
        tmin = -1e9
        tmax = 1e9
        for axis in range(3):
            if abs(ray_d[axis]) < 1e-8:
                if ray_o[axis] < bmin[axis] or ray_o[axis] > bmax[axis]:
                    return None
            else:
                inv = 1.0 / ray_d[axis]
                t1 = (bmin[axis] - ray_o[axis]) * inv
                t2 = (bmax[axis] - ray_o[axis]) * inv
                if t1 > t2:
                    t1, t2 = t2, t1
                tmin = max(tmin, t1)
                tmax = min(tmax, t2)
                if tmin > tmax:
                    return None
        return tmin if tmin > 0.1 else (tmax if tmax > 0.1 else None)

    def ray_intersect(self, ray_o: np.ndarray, ray_d: np.ndarray) -> Optional[float]:
        center = np.array(self.pos, dtype=np.float64)
        half = self.size * 0.56
        bmin = center - half
        bmax = center + half
        tmin = -1e9
        tmax = 1e9
        for axis in range(3):
            if abs(ray_d[axis]) < 1e-8:
                if ray_o[axis] < bmin[axis] or ray_o[axis] > bmax[axis]:
                    return None
            else:
                inv = 1.0 / ray_d[axis]
                t1 = (bmin[axis] - ray_o[axis]) * inv
                t2 = (bmax[axis] - ray_o[axis]) * inv
                if t1 > t2:
                    t1, t2 = t2, t1
                tmin = max(tmin, t1)
                tmax = min(tmax, t2)
                if tmin > tmax:
                    return None
        return tmin if tmin > 0.1 else (tmax if tmax > 0.1 else None)

    def release(self) -> None:
        self.set_live_decoder(False)
        if self.tex_id is not None:
            try:
                glDeleteTextures([self.tex_id])
            except Exception:
                pass
            self.tex_id = None


class FolderCubeGallery:
    """
    Non-blocking asynchronous folder loader:
      - Window starts immediately (0 ms main-thread block even with 500+ files).
      - Background scanner discovers files and dispatches parallel batches of
        10-30 files into a ThreadPoolExecutor.
      - Main thread uploads up to MAX_GPU_UPLOADS_PER_FRAME cubes per frame
        and keeps live video decoding active on the nearest video cubes.
    """

    def __init__(self, folder_path: str = SCRIPT_DIR, batch_size: int = PARALLEL_BATCH_SIZE) -> None:
        self.folder_path = folder_path
        self.batch_size = int(clamp(batch_size, 1, 30))
        self.cubes: List[FolderFileCube] = []
        self._cubes_by_path: Dict[str, FolderFileCube] = {}
        self._cubes_by_file_idx: Dict[int, FolderFileCube] = {}
        self._date_tiers_y: List[Tuple[str, float]] = []
        self._date_grouping_mode: str = "month" 
        self._ready_queue: "queue.Queue[PreparedFileCubeData]" = queue.Queue()
        self._executor = ThreadPoolExecutor(max_workers=LOADER_WORKERS, thread_name_prefix="jarvis_loader")
        self._stop = threading.Event()
        self._gen_lock = threading.Lock()
        self._generation: int = 0
        self._known_paths: Set[str] = set()
        self._next_slot_idx: int = 0
        self._last_proximity_ts: float = 0.0
        self.hovered_index: int = -1
        self.expanded_file: str = ""
        self._scanner_thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._scanner_thread is None:
            self._scanner_thread = threading.Thread(target=self._background_watch_loop, daemon=True)
            self._scanner_thread.start()

    def set_folder(self, folder_path: str) -> None:
        p = folder_path.strip() if folder_path else SCRIPT_DIR
        if not os.path.isdir(p):
            p = SCRIPT_DIR
        if p != self.folder_path:
            with self._gen_lock:
                self._generation += 1
                self.folder_path = p
                self._known_paths.clear()
                self._next_slot_idx = 0
                self._date_tiers_y.clear()
            self._drain_queue()
            self.release_cubes()

    def _drain_queue(self) -> None:
        while True:
            try:
                self._ready_queue.get_nowait()
            except queue.Empty:
                break

    def _background_watch_loop(self) -> None:
        while not self._stop.is_set():
            with self._gen_lock:
                gen = self._generation
                folder = self.folder_path
            if os.path.isdir(folder):
                try:
                    entries: List[str] = []
                    with os.scandir(folder) as it:
                        for entry in it:
                            name = entry.name
                            if name.lower() in SKIP_FILENAMES or name.startswith("."):
                                continue
                            if entry.is_file():
                                entries.append(entry.path)
                    entries.sort(key=lambda s: os.path.basename(s).lower())

                    # Space-wise 360-degree placement: front (-Z), left (-X), right (+X), back (+Z), and diagonals
                    # Every file gets ONE unique 3D cube (zero duplicates, no date-height stacking)
                    sector_angles = [
                        -math.pi * 0.50,  # Front center-ish
                        -math.pi * 0.36,  # Front-right
                        -math.pi * 0.64,  # Front-left
                        0.0,              # Right
                        math.pi,          # Left
                        math.pi * 0.50,   # Back
                        math.pi * 0.25,   # Back-right
                        math.pi * 0.75,   # Back-left
                        -math.pi * 0.20,  # Wide right-front
                        -math.pi * 0.80,  # Wide left-front
                    ]
                    y_levels = [0.0, 1.35, -1.35, 2.55, -2.55]

                    new_files: List[Tuple[int, str, Tuple[float, float, float], float, str]] = []
                    with self._gen_lock:
                        if gen != self._generation:
                            continue
                        self._date_tiers_y.clear()
                        for fpath in entries:
                            if fpath not in self._known_paths:
                                self._known_paths.add(fpath)
                                idx = self._next_slot_idx
                                self._next_slot_idx += 1
                                ring = idx // len(sector_angles)
                                sec_i = idx % len(sector_angles)
                                base_ang = sector_angles[sec_i]
                                # Slight deterministic angular jitter per ring so cubes sit organically in 3D space
                                jitter_ang = (((idx * 29) % 100) / 100.0 - 0.5) * 0.22 + (ring * 0.17)
                                ang = base_ang + jitter_ang
                                rad = 3.35 + ring * 2.35 + (((idx * 43) % 100) / 100.0) * 0.75
                                px = math.cos(ang) * rad
                                pz = math.sin(ang) * rad
                                py = y_levels[(idx + ring) % len(y_levels)] + (((idx * 17) % 100) / 100.0 - 0.5) * 0.55
                                csize = 0.96 + ((idx * 19) % 10) * 0.032
                                new_files.append((idx, fpath, (px, py, pz), csize, ""))

                    # Prepare newly discovered files in parallel batches of 10-30
                    for i in range(0, len(new_files), self.batch_size):
                        if self._stop.is_set():
                            break
                        with self._gen_lock:
                            if gen != self._generation:
                                break
                        batch = new_files[i : i + self.batch_size]
                        futures = [
                            self._executor.submit(
                                _prepare_file_cube_worker,
                                gen,
                                idx,
                                fp,
                                pos3,
                                0.0,
                                csize,
                                bkey,
                            )
                            for idx, fp, pos3, csize, bkey in batch
                        ]
                        for fut in futures:
                            if self._stop.is_set():
                                break
                            try:
                                prep = fut.result(timeout=15.0)
                                with self._gen_lock:
                                    if prep.generation == self._generation:
                                        self._ready_queue.put(prep)
                            except Exception:
                                pass
                except OSError:
                    pass
            self._stop.wait(2.5)

    def set_expanded_file(self, path: str) -> None:
        self.expanded_file = path
        for c in self.cubes:
            is_exp = bool(path and os.path.abspath(c.file_path) == os.path.abspath(path))
            c._paused_for_expand = is_exp
            if is_exp:
                c.set_live_decoder(False)

    def reupload_all(self) -> None:
        for c in self.cubes:
            c.tex_id = None
            c._static_ready = False

    def _update_video_decoder_proximity(self, cam_x: float, cam_y: float, cam_z: float, world: Optional[CyberspaceWorld] = None) -> None:
        vids = [c for c in self.cubes if c.kind == "video" and c.video_valid and not c._paused_for_expand]
        if not vids:
            return
        vids.sort(key=lambda c: (c.pos[0] - cam_x) ** 2 + (c.pos[1] - cam_y) ** 2 + (c.pos[2] - cam_z) ** 2)
        active_set = set(id(c) for c in vids[:MAX_ACTIVE_VIDEO_DECODERS])
        for c in vids:
            c.set_live_decoder(id(c) in active_set)

    def update(self, now_t: float, cam_x: float = 0.0, cam_y: float = 0.0, cam_z: float = 0.0, world: Optional[CyberspaceWorld] = None) -> None:
        # Consume at most MAX_GPU_UPLOADS_PER_FRAME prepared cubes per frame (non-blocking)
        with self._gen_lock:
            cur_gen = self._generation
        uploaded = 0
        while uploaded < MAX_GPU_UPLOADS_PER_FRAME:
            try:
                prep = self._ready_queue.get_nowait()
            except queue.Empty:
                break
            if prep.generation != cur_gen:
                continue
            if prep.file_path in self._cubes_by_path:
                continue
            cube = FolderFileCube(prep, size=0.90)
            cube.upload_initial_texture()
            self.cubes.append(cube)
            self._cubes_by_path[prep.file_path] = cube
            self._cubes_by_file_idx[prep.index] = cube
            uploaded += 1

        if uploaded > 0 or (now_t - self._last_proximity_ts >= 0.75):
            self._last_proximity_ts = now_t
            self._update_video_decoder_proximity(cam_x, cam_y, cam_z, world=world)

        vid_updates = 0
        for c in self.cubes:
            if c.kind == "video" and c._cap is not None and not c._paused_for_expand:
                if vid_updates >= MAX_VIDEO_UPDATES_PER_TICK:
                    c._spawn_t = min(1.0, c._spawn_t + 0.08)
                    continue
                prev_ts = c._last_vid_ts
                c.update(now_t)
                if c._last_vid_ts != prev_ts:
                    vid_updates += 1
            else:
                c.update(now_t)

    def pick(self, ray_o: np.ndarray, ray_d: np.ndarray, world: Optional[CyberspaceWorld] = None) -> Optional[FolderFileCube]:
        if not self.cubes:
            return None
        best_t = 1e9
        best_cube: Optional[FolderFileCube] = None
        for c in self.cubes:
            t = c.ray_intersect(ray_o, ray_d)
            if t is not None and t < best_t:
                best_t = t
                best_cube = c
        return best_cube

    def update_hover(self, ray_o: np.ndarray, ray_d: np.ndarray, world: Optional[CyberspaceWorld] = None) -> None:
        if not self.cubes:
            self.hovered_index = -1
            return
        best_t = 1e9
        best_idx = -1
        for i, c in enumerate(self.cubes):
            t = c.ray_intersect(ray_o, ray_d)
            if t is not None and t < best_t:
                best_t = t
                best_idx = i
        self.hovered_index = best_idx

    def _draw_date_tier_rings(self, glow_mul: float) -> None:
        if not self._date_tiers_y:
            return
        glEnable(GL_BLEND)
        glDepthMask(False)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glDisable(GL_TEXTURE_2D)
        glDisableClientState(GL_COLOR_ARRAY)
        glLineWidth(1.0)
        segs = 48
        alpha = clamp(0.11 * glow_mul, 0.04, 0.22)
        glColor4f(0.16, 0.78, 1.0, alpha)
        for _, y_tier in self._date_tiers_y:
            glBegin(GL_LINE_LOOP)
            for s in range(segs):
                a = (s / float(segs)) * 2.0 * math.pi
                glVertex3f(math.cos(a) * 3.25, y_tier, math.sin(a) * 3.25)
            glEnd()
        glEnableClientState(GL_COLOR_ARRAY)
        glDepthMask(True)

    def draw(
        self,
        glow_mul: float = 1.0,
        world: Optional[CyberspaceWorld] = None,
        cam_x: float = 0.0,
        cam_y: float = 0.0,
        cam_z: float = 0.0,
        rot_x: float = 0.0,
        rot_y: float = 0.0,
    ) -> None:
        if not self.cubes:
            return

        rx = math.radians(rot_x)
        ry = math.radians(rot_y)
        fx = math.sin(ry) * math.cos(rx)
        fy = -math.sin(rx)
        fz = -math.cos(ry) * math.cos(rx)
        max_d2 = MAX_MEDIA_DRAW_DIST * MAX_MEDIA_DRAW_DIST

        visible: List[Tuple[float, int, FolderFileCube]] = []
        for i, c in enumerate(self.cubes):
            vx = c.pos[0] - cam_x
            vy = c.pos[1] - cam_y
            vz = c.pos[2] - cam_z
            d2 = vx * vx + vy * vy + vz * vz
            if d2 > max_d2:
                continue
            if d2 > 16.0:
                dot = vx * fx + vy * fy + vz * fz
                if dot <= 0.0 or (dot * dot) < (0.05 * d2):
                    continue
            visible.append((d2, i, c))

        if len(visible) > MAX_MEDIA_DRAW_CUBES:
            visible.sort(key=lambda item: item[0])
            visible = visible[:MAX_MEDIA_DRAW_CUBES]

        for d2, i, c in visible:
            shade = clamp(1.08 - (math.sqrt(d2) / MAX_MEDIA_DRAW_DIST) * 0.42, 0.58, 1.08)
            c.draw_at(
                c.pos[0],
                c.pos[1],
                c.pos[2],
                c.size,
                c.size,
                c.size,
                hovered=(i == self.hovered_index),
                glow_mul=glow_mul,
                shade=shade,
            )

    def release_cubes(self) -> None:
        for c in self.cubes:
            c.release()
        self.cubes.clear()
        self._cubes_by_path.clear()
        self._cubes_by_file_idx.clear()
        self._date_tiers_y.clear()
        self.hovered_index = -1

    def release(self) -> None:
        self._stop.set()
        try:
            self._executor.shutdown(wait=False, cancel_futures=True)
        except Exception:
            pass
        self._drain_queue()
        self.release_cubes()


class HoloCubeDisplay:
    """Assembles 1 to 12 joined metallic cubes on demand for video (with audio), image, text, or telemetry."""

    def __init__(self) -> None:
        self.mode: str = "none"
        self.cube_count: int = 8
        self.media_path: str = ""
        self.display_title: str = "STARK DATA ARCHIVE"
        self.display_text: str = ""
        self.loop: bool = True
        self.paused: bool = False
        self.scale: float = 1.0
        self.anchor_pos: Tuple[float, float, float] = (0.0, 0.0, -3.1)
        self.anchor_yaw: float = 0.0
        self.theme: str = "stark_blue"

        self._materialize: float = 0.0
        self._tex_id: Optional[int] = None
        self._tex_w: int = 640
        self._tex_h: int = 360
        self._cap: Any = None
        self._audio = AudioTrackPlayer()
        self._static_frame: Optional[np.ndarray] = None
        self._dirty_static: bool = False
        self._last_frame_ts: float = 0.0
        self._frame_interval: float = 1.0 / 24.0
        self._buf = np.zeros((360, 640, 3), dtype=np.uint8)
        self._yy, self._xx = np.mgrid[0:360, 0:640].astype(np.float32)

    def release(self) -> None:
        self._close_video()
        if self._tex_id is not None:
            try:
                glDeleteTextures([self._tex_id])
            except Exception:
                pass
            self._tex_id = None

    def _close_video(self) -> None:
        self._audio.stop()
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None

    def set_cube_count(self, n: int) -> None:
        ni = int(clamp(n, 1, 24))
        self.cube_count = min(DISPLAY_CUBE_GRIDS.keys(), key=lambda k: abs(k - ni))

    def place_in_front_of(self, cam_x: float, cam_y: float, cam_z: float, rot_x: float, rot_y: float, dist: float = 3.0) -> None:
        rx = math.radians(rot_x)
        ry = math.radians(rot_y)
        fx = math.sin(ry) * math.cos(rx)
        fy = -math.sin(rx)
        fz = -math.cos(ry) * math.cos(rx)
        self.anchor_pos = (cam_x + fx * dist, cam_y + fy * dist, cam_z + fz * dist)
        self.anchor_yaw = -rot_y

    def clear(self) -> None:
        self._close_video()
        self.mode = "none"
        self.media_path = ""
        self._static_frame = None
        self._materialize = 0.0

    def show_video(self, path: str, cubes: Optional[int] = None, with_audio: bool = True) -> None:
        self._close_video()
        self.mode = "video"
        self.media_path = path.strip()
        target_c = int(clamp(cubes if cubes is not None else 12, 4, 24))
        self.set_cube_count(target_c)
        self._materialize = 0.0
        if HAS_CV2 and cv2 is not None and is_readable_video_file(self.media_path):
            try:
                cap = cv2.VideoCapture(self.media_path)
                if cap.isOpened():
                    self._cap = cap
                    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
                    self._frame_interval = 1.0 / clamp(fps, 10.0, 60.0)
                    if with_audio:
                        self._audio.play(self.media_path, loop=self.loop)
                else:
                    cap.release()
            except Exception:
                self._cap = None
        if self._cap is None and self.media_path:
            self._static_frame = self._render_text_surface(
                "VIDEO UNREADABLE",
                f"{os.path.basename(self.media_path)}\n\nFile is incomplete or missing moov atom.",
            )
            self._dirty_static = True

    def show_image(self, path: str, cubes: Optional[int] = None) -> None:
        self._close_video()
        self.mode = "image"
        self.media_path = path.strip()
        self.set_cube_count(cubes if cubes is not None else 4)
        self._materialize = 0.0
        self._static_frame = None
        if self.media_path and os.path.isfile(self.media_path):
            try:
                surf = pygame.image.load(self.media_path)
                surf = pygame.transform.smoothscale(surf, (self._tex_w, self._tex_h))
                raw = pygame.image.tostring(surf, "RGB", False)
                self._static_frame = np.frombuffer(raw, dtype=np.uint8).reshape((self._tex_h, self._tex_w, 3)).copy()
            except Exception:
                self._static_frame = None
        if self._static_frame is None:
            self._static_frame = self._render_text_surface("IMAGE NOT FOUND", self.media_path or "No image_path set")
        self._dirty_static = True

    def show_text(self, text: str, title: Optional[str] = None, cubes: Optional[int] = None) -> None:
        self._close_video()
        self.mode = "text"
        if title is not None:
            self.display_title = title
        self.display_text = text
        self.set_cube_count(cubes if cubes is not None else (6 if len(text) > 120 else 4))
        self._materialize = 0.0
        self._static_frame = self._render_text_surface(self.display_title, self.display_text)
        self._dirty_static = True

    def show_file_text(self, file_path: str, cubes: int = 6) -> None:
        title = os.path.basename(file_path)
        lines: List[str] = []
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                for _ in range(28):
                    ln = f.readline()
                    if not ln:
                        break
                    lines.append(ln.rstrip("\r\n"))
            body = "\n".join(lines) if lines else "[Empty file]"
        except Exception as exc:
            body = f"File: {file_path}\n({exc})"
        self.show_text(body, title=title, cubes=cubes)

    def show_telemetry(self, cubes: Optional[int] = None) -> None:
        self._close_video()
        self.mode = "telemetry"
        self.set_cube_count(cubes if cubes is not None else 6)
        self._materialize = 0.0

    def set_paused(self, paused: bool) -> None:
        self.paused = paused
        self._audio.set_paused(paused)

    def _render_text_surface(self, title: str, text: str) -> np.ndarray:
        surf = pygame.Surface((self._tex_w, self._tex_h))
        surf.fill((8, 18, 32))
        try:
            _, teal, ice, _, _ = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
            t_col = (int(teal[0] * 255), int(teal[1] * 255), int(teal[2] * 255))
            i_col = (int(ice[0] * 255), int(ice[1] * 255), int(ice[2] * 255))
            pygame.draw.rect(surf, t_col, (6, 6, self._tex_w - 12, self._tex_h - 12), 2)
            font_t = pygame.font.SysFont("consolas", 22, bold=True)
            font_b = pygame.font.SysFont("consolas", 15)
            surf.blit(font_t.render(str(title)[:48], True, i_col), (22, 18))
            pygame.draw.line(surf, t_col, (20, 48), (self._tex_w - 20, 48), 2)

            lines: List[str] = []
            for para in str(text).replace("\r\n", "\n").split("\n"):
                words = para.split(" ") if para else [""]
                cur = ""
                for w in words:
                    cand = (cur + " " + w).strip() if cur else w
                    if len(cand) > 64:
                        if cur:
                            lines.append(cur)
                        cur = w[:64]
                    else:
                        cur = cand
                lines.append(cur)

            y = 62
            for ln in lines[:13]:
                surf.blit(font_b.render(ln, True, (226, 246, 255)), (22, y))
                y += 21
        except Exception:
            pass
        raw = pygame.image.tostring(surf, "RGB", False)
        return np.frombuffer(raw, dtype=np.uint8).reshape((self._tex_h, self._tex_w, 3)).copy()

    def _ensure_texture(self) -> None:
        if self._tex_id is None:
            self._tex_id = int(glGenTextures(1))
            glBindTexture(GL_TEXTURE_2D, self._tex_id)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, self._tex_w, self._tex_h, 0, GL_RGB, GL_UNSIGNED_BYTE, self._buf)
            glBindTexture(GL_TEXTURE_2D, 0)

    def _render_live_telemetry(self, now_t: float, cpu_pct: float) -> np.ndarray:
        _, teal, ice, amber, _ = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
        u = self._xx / float(self._tex_w)
        v = self._yy / float(self._tex_h)
        cx, cy = u - 0.5, v - 0.5
        r = np.sqrt(cx * cx + cy * cy)
        a = np.arctan2(cy, cx)

        ring1 = np.exp(-((r - 0.30) ** 2) / 0.00055)
        ring2 = np.exp(-((r - (0.16 + 0.02 * math.sin(now_t * 2.2))) ** 2) / 0.0004)
        sweep = np.exp(-(((a - now_t * 1.45 + math.pi) % (2.0 * math.pi) - math.pi) ** 2) / 0.09) * (r < 0.33)
        wave = np.exp(-((v - (0.76 + 0.045 * np.sin(u * 20.0 + now_t * 4.0) * (0.4 + cpu_pct / 100.0))) ** 2) / 0.0004)

        img = np.zeros((self._tex_h, self._tex_w, 3), dtype=np.float32)
        img[:, :, 0] = 0.03 + 0.42 * teal[0] * (ring1 + 0.55 * sweep) + 0.72 * ice[0] * (ring2 + wave) + 0.25 * amber[0] * wave
        img[:, :, 1] = 0.07 + 0.42 * teal[1] * (ring1 + 0.55 * sweep) + 0.72 * ice[1] * (ring2 + wave) + 0.25 * amber[1] * wave
        img[:, :, 2] = 0.14 + 0.42 * teal[2] * (ring1 + 0.55 * sweep) + 0.72 * ice[2] * (ring2 + wave) + 0.25 * amber[2] * wave
        return (np.clip(img, 0.0, 1.0) * 255.0).astype(np.uint8)

    def _update_texture(self, now_t: float, cpu_pct: float) -> None:
        self._ensure_texture()
        frame_rgb: Optional[np.ndarray] = None

        if self.mode == "video":
            if self._cap is not None and not self.paused:
                if now_t - self._last_frame_ts >= self._frame_interval:
                    self._last_frame_ts = now_t
                    ok, frame = self._cap.read()
                    if not ok and self.loop:
                        self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        ok, frame = self._cap.read()
                    if ok and frame is not None:
                        resized = cv2.resize(frame, (self._tex_w, self._tex_h), interpolation=cv2.INTER_LINEAR)
                        frame_rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
            elif self._dirty_static and self._static_frame is not None:
                frame_rgb = self._static_frame
                self._dirty_static = False
        elif self.mode in ("image", "text"):
            if self._dirty_static and self._static_frame is not None:
                frame_rgb = self._static_frame
                self._dirty_static = False
        elif self.mode == "telemetry":
            if now_t - self._last_frame_ts >= 0.05:
                self._last_frame_ts = now_t
                frame_rgb = self._render_live_telemetry(now_t, cpu_pct)

        if frame_rgb is not None:
            glBindTexture(GL_TEXTURE_2D, self._tex_id)
            glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, self._tex_w, self._tex_h, GL_RGB, GL_UNSIGNED_BYTE, np.ascontiguousarray(frame_rgb))
            glBindTexture(GL_TEXTURE_2D, 0)

    def ray_hits_screen(self, ray_o: np.ndarray, ray_d: np.ndarray) -> bool:
        if self.mode == "none":
            return False
        cols, rows = DISPLAY_CUBE_GRIDS.get(self.cube_count, (4, 3))
        unit = (min(2.85 / max(1, cols), 1.80 / max(1, rows)) if self.cube_count >= 4 else 1.25) * self.scale
        half_w = (cols * unit) * 0.55
        half_h = (rows * unit) * 0.55
        center = np.array(self.anchor_pos, dtype=np.float64)
        rad = math.sqrt(half_w * half_w + half_h * half_h)
        oc = ray_o - center
        b = float(np.dot(oc, ray_d))
        c = float(np.dot(oc, oc) - rad * rad)
        disc = b * b - c
        return disc >= 0.0 and (-b + math.sqrt(max(0.0, disc))) > 0.1

    def draw(self, now_t: float, cpu_pct: float, glow_mul: float, glow_thick: float) -> None:
        if self.mode == "none":
            return

        self._materialize = min(1.0, self._materialize + 0.085)
        self._update_texture(now_t, cpu_pct)

        cols, rows = DISPLAY_CUBE_GRIDS.get(self.cube_count, (4, 3))
        unit = (min(2.85 / max(1, cols), 1.80 / max(1, rows)) if self.cube_count >= 4 else 1.25) * self.scale
        total_w = cols * unit
        total_h = rows * unit
        depth = 0.24 * self.scale
        gap = 0.0045 * self.scale
        ease = 1.0 - (1.0 - self._materialize) ** 3
        spread = (1.0 - ease) * 1.45

        obs, _, ice, _, _ = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
        ax, ay, az = self.anchor_pos

        glPushMatrix()
        glTranslatef(ax, ay, az)
        glRotatef(self.anchor_yaw, 0.0, 1.0, 0.0)
        glDisableClientState(GL_COLOR_ARRAY)

        glEnable(GL_DEPTH_TEST)
        glDepthMask(True)
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_BLEND)
        for r in range(rows):
            for c in range(cols):
                cx = (c - (cols - 1) * 0.5) * (unit + spread * 0.45)
                cy = ((rows - 1) * 0.5 - r) * (unit + spread * 0.45)
                cz = -spread * (0.3 + 0.15 * ((c + r) % 3))
                hw = unit * 0.5 - gap
                hh = unit * 0.5 - gap
                z0, z1 = cz - depth, cz
                glBegin(GL_QUADS)
                glColor4f(obs[0] * 1.35, obs[1] * 1.35, obs[2] * 1.35, 1.0)
                glVertex3f(cx - hw, cy - hh, z0); glVertex3f(cx + hw, cy - hh, z0)
                glVertex3f(cx + hw, cy + hh, z0); glVertex3f(cx - hw, cy + hh, z0)
                glColor4f(obs[0] * 2.1, obs[1] * 2.1, obs[2] * 2.1, 1.0)
                glVertex3f(cx - hw, cy + hh, z1); glVertex3f(cx + hw, cy + hh, z1)
                glVertex3f(cx + hw, cy + hh, z0); glVertex3f(cx - hw, cy + hh, z0)
                glColor4f(obs[0] * 0.9, obs[1] * 0.9, obs[2] * 0.9, 1.0)
                glVertex3f(cx - hw, cy - hh, z0); glVertex3f(cx + hw, cy - hh, z0)
                glVertex3f(cx + hw, cy - hh, z1); glVertex3f(cx - hw, cy - hh, z1)
                glColor4f(obs[0] * 1.6, obs[1] * 1.6, obs[2] * 1.6, 1.0)
                glVertex3f(cx - hw, cy - hh, z0); glVertex3f(cx - hw, cy - hh, z1)
                glVertex3f(cx - hw, cy + hh, z1); glVertex3f(cx - hw, cy + hh, z0)
                glVertex3f(cx + hw, cy - hh, z1); glVertex3f(cx + hw, cy - hh, z0)
                glVertex3f(cx + hw, cy + hh, z0); glVertex3f(cx + hw, cy + hh, z1)
                glEnd()

        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self._tex_id)
        glColor4f(1.0, 1.0, 1.0, 1.0)
        z_front = 0.012
        for r in range(rows):
            for c in range(cols):
                cx = (c - (cols - 1) * 0.5) * (unit + spread * 0.45)
                cy = ((rows - 1) * 0.5 - r) * (unit + spread * 0.45)
                cz = -spread * (0.3 + 0.15 * ((c + r) % 3)) + z_front
                hw = unit * 0.5 - gap
                hh = unit * 0.5 - gap
                u0, u1 = c / float(cols), (c + 1) / float(cols)
                v0, v1 = r / float(rows), (r + 1) / float(rows)
                glBegin(GL_QUADS)
                glTexCoord2f(u0, v1); glVertex3f(cx - hw, cy - hh, cz)
                glTexCoord2f(u1, v1); glVertex3f(cx + hw, cy - hh, cz)
                glTexCoord2f(u1, v0); glVertex3f(cx + hw, cy + hh, cz)
                glTexCoord2f(u0, v0); glVertex3f(cx - hw, cy + hh, cz)
                glEnd()
        glBindTexture(GL_TEXTURE_2D, 0)
        glDisable(GL_TEXTURE_2D)

        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glLineWidth(clamp(1.25 * glow_thick, 0.8, 3.0))
        glColor4f(ice[0], ice[1], ice[2], clamp(0.45 * glow_mul, 0.12, 0.88))
        hw_all, hh_all = total_w * 0.5 + 0.04, total_h * 0.5 + 0.04
        glBegin(GL_LINES)
        for a, b in (
            ((-hw_all, -hh_all, z_front + 0.01), (hw_all, -hh_all, z_front + 0.01)),
            ((hw_all, -hh_all, z_front + 0.01), (hw_all, hh_all, z_front + 0.01)),
            ((hw_all, hh_all, z_front + 0.01), (-hw_all, hh_all, z_front + 0.01)),
            ((-hw_all, hh_all, z_front + 0.01), (-hw_all, -hh_all, z_front + 0.01)),
        ):
            glVertex3f(*a)
            glVertex3f(*b)
        glEnd()

        glEnableClientState(GL_COLOR_ARRAY)
        glPopMatrix()


class AnamorphicBloom:
    """Filmic horizontal anamorphic lens streak + subtle cinema edge framing."""

    def __init__(self) -> None:
        self.tex_id: Optional[int] = None
        self.tex_w = 0
        self.tex_h = 0
        self.failed = False

    def apply(self, width: int, height: int, intensity: float, thickness: float) -> None:
        if self.failed or width < 64 or height < 64 or intensity <= 0.01:
            return
        try:
            if self.tex_id is None or self.tex_w != width or self.tex_h != height:
                if self.tex_id is not None:
                    glDeleteTextures([self.tex_id])
                self.tex_id = int(glGenTextures(1))
                self.tex_w, self.tex_h = width, height
                glBindTexture(GL_TEXTURE_2D, self.tex_id)
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
                glCopyTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, 0, 0, width, height, 0)
            else:
                glBindTexture(GL_TEXTURE_2D, self.tex_id)
                glCopyTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 0, 0, width, height)

            glMatrixMode(GL_PROJECTION)
            glPushMatrix()
            glLoadIdentity()
            glOrtho(0, width, 0, height, -1, 1)
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glLoadIdentity()

            glDisable(GL_FOG)
            glDisable(GL_DEPTH_TEST)
            glDepthMask(False)
            glEnable(GL_TEXTURE_2D)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            glDisableClientState(GL_COLOR_ARRAY)

            t = clamp(thickness, 0.2, 2.0)
            a_base = clamp(0.082 * intensity, 0.0, 0.22)
            # Wide horizontal anamorphic cinema streaks + soft vertical halo
            offsets = [
                (-6.0 * t, 0.0, a_base * 0.68, (0.72, 0.92, 1.0)),
                (6.0 * t, 0.0, a_base * 0.68, (0.72, 0.92, 1.0)),
                (-16.0 * t, 0.0, a_base * 0.40, (0.48, 0.84, 1.0)),
                (16.0 * t, 0.0, a_base * 0.40, (0.48, 0.84, 1.0)),
                (-30.0 * t, 0.0, a_base * 0.24, (0.32, 0.78, 1.0)),
                (30.0 * t, 0.0, a_base * 0.24, (0.32, 0.78, 1.0)),
                (-52.0 * t, 0.0, a_base * 0.14, (0.18, 0.66, 1.0)),
                (52.0 * t, 0.0, a_base * 0.14, (0.18, 0.66, 1.0)),
                (0.0, 4.0 * t, a_base * 0.32, (0.80, 0.94, 1.0)),
                (0.0, -4.0 * t, a_base * 0.32, (0.80, 0.94, 1.0)),
            ]
            for ox, oy, al, tint in offsets:
                glColor4f(tint[0], tint[1], tint[2], al)
                glBegin(GL_QUADS)
                glTexCoord2f(0.0, 0.0); glVertex2f(ox, oy)
                glTexCoord2f(1.0, 0.0); glVertex2f(width + ox, oy)
                glTexCoord2f(1.0, 1.0); glVertex2f(width + ox, height + oy)
                glTexCoord2f(0.0, 1.0); glVertex2f(ox, height + oy)
                glEnd()

            # Subtle IMAX anamorphic cinema edge vignette for high-contrast metallic depth
            glDisable(GL_TEXTURE_2D)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            vw = width * 0.16
            vh = height * 0.16
            va = 0.36
            glBegin(GL_QUADS)
            # Bottom edge
            glColor4f(0.0, 0.008, 0.02, va); glVertex2f(0, 0); glVertex2f(width, 0)
            glColor4f(0.0, 0.008, 0.02, 0.0); glVertex2f(width, vh); glVertex2f(0, vh)
            # Top edge
            glColor4f(0.0, 0.008, 0.02, 0.0); glVertex2f(0, height - vh); glVertex2f(width, height - vh)
            glColor4f(0.0, 0.008, 0.02, va); glVertex2f(width, height); glVertex2f(0, height)
            # Left edge
            glColor4f(0.0, 0.008, 0.02, va); glVertex2f(0, 0); glVertex2f(0, height)
            glColor4f(0.0, 0.008, 0.02, 0.0); glVertex2f(vw, height); glVertex2f(vw, 0)
            # Right edge
            glColor4f(0.0, 0.008, 0.02, 0.0); glVertex2f(width - vw, 0); glVertex2f(width - vw, height)
            glColor4f(0.0, 0.008, 0.02, va); glVertex2f(width, height); glVertex2f(width, 0)
            glEnd()

            glEnableClientState(GL_COLOR_ARRAY)
            glDisable(GL_TEXTURE_2D)
            glDepthMask(True)
            glEnable(GL_DEPTH_TEST)
            glEnable(GL_FOG)

            glPopMatrix()
            glMatrixMode(GL_PROJECTION)
            glPopMatrix()
            glMatrixMode(GL_MODELVIEW)
        except Exception:
            self.failed = True


@dataclass
class InternalJsonControls:
    internal_color: Optional[str] = None
    glow_level: Optional[str] = None
    glow_thickness: Optional[float] = None
    internal_glow: Optional[float] = None
    bloom: Optional[bool] = None

    folder_path: Optional[str] = None
    show_folder_cubes: Optional[bool] = None
    load_batch_size: Optional[int] = None

    display_mode: Optional[str] = None
    display_cubes: Optional[int] = None
    video_path: Optional[str] = None
    image_path: Optional[str] = None
    display_title: Optional[str] = None
    display_text: Optional[str] = None
    display_scale: Optional[float] = None
    video_paused: Optional[bool] = None
    video_loop: Optional[bool] = None
    clear_display: bool = False

    auto_orbit: Optional[bool] = None
    cam_x: Optional[float] = None
    cam_y: Optional[float] = None
    cam_z: Optional[float] = None
    rot_x: Optional[float] = None
    rot_y: Optional[float] = None
    reset_camera: bool = False

    fullscreen: Optional[bool] = None
    window_width: Any = None
    window_height: Any = None
    window_scale: Optional[float] = None
    exit_requested: bool = False
    revision: int = 0


class StateHub:
    """Watches jarvis_internal_state.json and UDP :50556 for live runtime updates."""

    def __init__(self, state_path: str = STATE_FILE, udp_port: int = UDP_PORT) -> None:
        self.state_path = state_path
        self.udp_port = udp_port
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self.controls = InternalJsonControls()
        self._last_json: Dict[str, Any] = {}
        self.cpu_pct: float = 15.0

    def apply_payload(self, payload: Dict[str, Any], changed_keys: Optional[List[str]] = None) -> None:
        if not isinstance(payload, dict):
            return
        keys = set(changed_keys) if changed_keys is not None else set(payload.keys())
        if not keys:
            return

        with self._lock:
            c = self.controls
            changed = False

            if "internal_color" in keys and isinstance(payload.get("internal_color"), str):
                col = payload["internal_color"].strip().lower()
                if col in COLOR_THEMES:
                    c.internal_color = col
                    changed = True

            if "glow_level" in keys and isinstance(payload.get("glow_level"), str):
                glv = payload["glow_level"].strip().upper()
                if glv in GLOW_LEVEL_PRESETS:
                    c.glow_level = glv
                    changed = True

            if "glow_thickness" in keys and isinstance(payload.get("glow_thickness"), (int, float)):
                c.glow_thickness = clamp(float(payload["glow_thickness"]), 0.20, 2.00)
                changed = True

            if "internal_glow" in keys and isinstance(payload.get("internal_glow"), (int, float)):
                c.internal_glow = clamp(float(payload["internal_glow"]), 0.0, 2.5)
                changed = True

            if "bloom" in keys:
                b = _parse_bool(payload.get("bloom"))
                if b is not None:
                    c.bloom = b
                    changed = True

            if "folder_path" in keys and isinstance(payload.get("folder_path"), str):
                c.folder_path = payload["folder_path"].strip()
                changed = True

            if "show_folder_cubes" in keys:
                b = _parse_bool(payload.get("show_folder_cubes"))
                if b is not None:
                    c.show_folder_cubes = b
                    changed = True

            if "load_batch_size" in keys and isinstance(payload.get("load_batch_size"), (int, float)):
                c.load_batch_size = int(clamp(int(payload["load_batch_size"]), 1, 30))
                changed = True

            for cube_key in ("display_cubes", "screen_cubes"):
                if cube_key in keys and isinstance(payload.get(cube_key), (int, float)):
                    c.display_cubes = int(clamp(int(payload[cube_key]), 1, 24))
                    changed = True

            if "display_scale" in keys and isinstance(payload.get("display_scale"), (int, float)):
                c.display_scale = clamp(float(payload["display_scale"]), 0.4, 2.5)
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

            if "clear_display" in keys and _parse_bool(payload.get("clear_display")) is True:
                c.clear_display = True
                c.display_mode = "none"
                changed = True

            if "display_mode" in keys and isinstance(payload.get("display_mode"), str):
                dm = payload["display_mode"].strip().lower()
                if dm in ("none", "off", "hide", "hidden", ""):
                    c.display_mode = "none"
                    c.clear_display = True
                    changed = True
                elif dm in ("video", "image", "text", "telemetry"):
                    c.display_mode = dm
                    changed = True

            if "video_path" in keys and isinstance(payload.get("video_path"), str):
                vp = payload["video_path"].strip()
                c.video_path = vp
                if vp:
                    c.display_mode = "video"
                    changed = True

            if "image_path" in keys and isinstance(payload.get("image_path"), str):
                ip = payload["image_path"].strip()
                c.image_path = ip
                if ip:
                    c.display_mode = "image"
                    changed = True

            if "display_title" in keys and isinstance(payload.get("display_title"), str):
                c.display_title = payload["display_title"]
                changed = True

            if "display_text" in keys and isinstance(payload.get("display_text"), str):
                dt = payload["display_text"]
                c.display_text = dt
                if dt.strip():
                    c.display_mode = "text"
                    changed = True

            if "auto_orbit" in keys:
                b = _parse_bool(payload.get("auto_orbit"))
                if b is not None:
                    c.auto_orbit = b
                    changed = True

            for fld in ("cam_x", "cam_y", "cam_z", "rot_x", "rot_y"):
                if fld in keys and isinstance(payload.get(fld), (int, float)):
                    setattr(c, fld, float(payload[fld]))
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
            self.controls.cam_x = None
            self.controls.cam_y = None
            self.controls.cam_z = None
            self.controls.rot_x = None
            self.controls.rot_y = None
            self.controls.reset_camera = False
            self.controls.clear_display = False
            return cp, self.cpu_pct

    def start(self) -> None:
        if not os.path.exists(self.state_path):
            try:
                with open(self.state_path, "w", encoding="utf-8") as f:
                    json.dump(
                        {
                            "version": APP_VERSION,
                            "internal_color": "stark_blue",
                            "glow_level": "HIGH",
                            "glow_thickness": 0.78,
                            "internal_glow": 1.45,
                            "bloom": True,
                            "folder_path": "",
                            "show_folder_cubes": True,
                            "load_batch_size": PARALLEL_BATCH_SIZE,
                            "display_mode": "none",
                            "display_cubes": 8,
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
                            raw_txt = f.read().strip()
                        if not raw_txt:
                            data: Dict[str, Any] = {"display_mode": "none", "clear_display": True, "show_folder_cubes": True}
                        else:
                            data = json.loads(raw_txt)
                        if isinstance(data, dict):
                            if len(data) == 0:
                                data = {"display_mode": "none", "clear_display": True, "show_folder_cubes": True}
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


class JarvisInternalApp:
    """Main standalone application loop."""

    def __init__(self) -> None:
        self.width = 0
        self.height = 0
        self._windowed_size: Tuple[int, int] = (1120, 680)
        self._window_scale: float = DEFAULT_WINDOW_SCALE
        self.fullscreen = False
        self.fov_deg = 58.0

        self.theme = "stark_blue"
        self.glow_level = "HIGH"
        self.glow_thickness = 0.78
        self.internal_glow = 1.45
        self.show_bloom = True
        self.auto_orbit = False
        self.show_folder_cubes = True
        self.preferred_video_cubes = 12

        self.cam_x = 0.0
        self.cam_y = 0.0
        self.cam_z = 0.0
        self.cam_x_target = 0.0
        self.cam_y_target = 0.0
        self.cam_z_target = 0.0
        self.rot_x = 2.0
        self.rot_y = 0.0
        self.vel_x = 0.0
        self.vel_y = 0.0

        self.left_down = False
        self.right_down = False
        self._left_drag_dist: float = 0.0

        self.hub = StateHub(STATE_FILE, UDP_PORT)
        self.world = CyberspaceWorld(chunk_size=8.4, radius_chunks=3, theme=self.theme)
        self.gallery = FolderCubeGallery(folder_path=SCRIPT_DIR, batch_size=PARALLEL_BATCH_SIZE)
        self.display = HoloCubeDisplay()
        self.bloom = AnamorphicBloom()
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
        glFogf(GL_FOG_DENSITY, 0.032)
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
        self.gallery.reupload_all()

    def _screen_ray_world(self, mx: int, my: int) -> Tuple[np.ndarray, np.ndarray]:
        w = max(1, self.width)
        h = max(1, self.height)
        aspect = w / float(h)
        tan_half = math.tan(math.radians(self.fov_deg * 0.5))
        ndc_x = (2.0 * mx / float(w)) - 1.0
        ndc_y = 1.0 - (2.0 * my / float(h))

        v_cam = np.array([ndc_x * aspect * tan_half, ndc_y * tan_half, -1.0], dtype=np.float64)
        v_cam /= np.linalg.norm(v_cam)

        rx = math.radians(-self.rot_x)
        ry = math.radians(-self.rot_y)
        cx, sx = math.cos(rx), math.sin(rx)
        cy, sy = math.cos(ry), math.sin(ry)

        x1 = v_cam[0]
        y1 = v_cam[1] * cx - v_cam[2] * sx
        z1 = v_cam[1] * sx + v_cam[2] * cx
        wx = x1 * cy + z1 * sy
        wy = y1
        wz = -x1 * sy + z1 * cy

        ray_d = np.array([wx, wy, wz], dtype=np.float64)
        ray_d /= np.linalg.norm(ray_d)
        ray_o = np.array([self.cam_x, self.cam_y, self.cam_z], dtype=np.float64)
        return ray_o, ray_d

    def _on_left_click(self, mx: int, my: int) -> None:
        ray_o, ray_d = self._screen_ray_world(mx, my)

        if self.show_folder_cubes:
            hit_cube = self.gallery.pick(ray_o, ray_d, world=self.world)
            if hit_cube is not None:
                self.display.place_in_front_of(self.cam_x, self.cam_y, self.cam_z, self.rot_x, self.rot_y, dist=3.0)
                if hit_cube.kind == "video":
                    cubes_n = int(clamp(self.preferred_video_cubes, 4, 24))
                    self.gallery.set_expanded_file(hit_cube.file_path)
                    self.display.show_video(hit_cube.file_path, cubes=cubes_n, with_audio=True)
                elif hit_cube.kind == "image":
                    cubes_n = int(clamp(self.preferred_video_cubes, 4, 24))
                    self.gallery.set_expanded_file(hit_cube.file_path)
                    self.display.show_image(hit_cube.file_path, cubes=cubes_n)
                elif hit_cube.kind == "audio":
                    self.gallery.set_expanded_file(hit_cube.file_path)
                    self.display.show_text(
                        f"Playing audio:\n{hit_cube.filename}\n\nSize: {hit_cube.size_str}\n\nClick empty space to stop.",
                        title="AUDIO PLAYBACK",
                        cubes=4,
                    )
                    self.display._audio.play(hit_cube.file_path, loop=self.display.loop)
                elif hit_cube.kind == "other":
                    self.gallery.set_expanded_file(hit_cube.file_path)
                    self.display.show_text(hit_cube.filename, title="FILE", cubes=4)
                else:
                    self.gallery.set_expanded_file(hit_cube.file_path)
                    self.display.show_file_text(hit_cube.file_path, cubes=6)
                return

        if self.display.mode != "none" and not self.display.ray_hits_screen(ray_o, ray_d):
            self.display.clear()
            self.gallery.set_expanded_file("")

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

        if ctrl.folder_path is not None:
            self.gallery.set_folder(ctrl.folder_path)
        if ctrl.show_folder_cubes is not None:
            self.show_folder_cubes = ctrl.show_folder_cubes
        if ctrl.load_batch_size is not None:
            self.gallery.batch_size = int(clamp(ctrl.load_batch_size, 1, 30))

        if ctrl.video_paused is not None:
            self.display.set_paused(ctrl.video_paused)
        if ctrl.video_loop is not None:
            self.display.loop = ctrl.video_loop
        if ctrl.display_scale is not None:
            self.display.scale = ctrl.display_scale
        if ctrl.display_cubes is not None:
            self.preferred_video_cubes = int(clamp(ctrl.display_cubes, 4, 24))
            self.display.set_cube_count(ctrl.display_cubes)

        if ctrl.clear_display or ctrl.display_mode == "none":
            self.display.clear()
            self.gallery.set_expanded_file("")
        elif ctrl.display_mode in ("video", "image", "text", "telemetry"):
            self.display.place_in_front_of(self.cam_x, self.cam_y, self.cam_z, self.rot_x, self.rot_y, dist=3.0)
            if ctrl.display_mode == "video":
                self.gallery.set_expanded_file(ctrl.video_path or "")
                self.display.show_video(ctrl.video_path or "", cubes=ctrl.display_cubes, with_audio=True)
            elif ctrl.display_mode == "image":
                self.gallery.set_expanded_file(ctrl.image_path or "")
                self.display.show_image(ctrl.image_path or "", cubes=ctrl.display_cubes)
            elif ctrl.display_mode == "text":
                self.gallery.set_expanded_file("")
                self.display.show_text(ctrl.display_text or "", title=ctrl.display_title, cubes=ctrl.display_cubes)
            elif ctrl.display_mode == "telemetry":
                self.gallery.set_expanded_file("")
                self.display.show_telemetry(cubes=ctrl.display_cubes)

        if ctrl.auto_orbit is not None:
            self.auto_orbit = ctrl.auto_orbit

        if ctrl.reset_camera:
            self.cam_x_target = self.cam_y_target = self.cam_z_target = 0.0
            self.rot_x = 2.0
            self.rot_y = 0.0
            self.vel_x = self.vel_y = 0.0

        if ctrl.cam_x is not None:
            self.cam_x_target = ctrl.cam_x
        if ctrl.cam_y is not None:
            self.cam_y_target = ctrl.cam_y
        if ctrl.cam_z is not None:
            self.cam_z_target = ctrl.cam_z
        if ctrl.rot_x is not None:
            self.rot_x = ctrl.rot_x
            self.vel_x = 0.0
        if ctrl.rot_y is not None:
            self.rot_y = ctrl.rot_y
            self.vel_y = 0.0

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

    def _fly_forward(self, delta: float) -> None:
        rx = math.radians(self.rot_x)
        ry = math.radians(self.rot_y)
        fx = math.sin(ry) * math.cos(rx)
        fy = -math.sin(rx)
        fz = -math.cos(ry) * math.cos(rx)
        step = delta * 1.15
        self.cam_x_target += fx * step
        self.cam_y_target += fy * step
        self.cam_z_target += fz * step

    def _strafe_pan(self, dx_px: float, dy_px: float) -> None:
        ry = math.radians(self.rot_y)
        right_x, right_z = math.cos(ry), math.sin(ry)
        scale = 0.012
        self.cam_x_target -= right_x * dx_px * scale
        self.cam_z_target -= right_z * dx_px * scale
        self.cam_y_target += dy_px * scale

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
                self._fly_forward(float(ev.y))
            elif ev.type == MOUSEBUTTONDOWN:
                if ev.button == 1:
                    self.left_down = True
                    self._left_drag_dist = 0.0
                elif ev.button in (2, 3):
                    self.right_down = True
                elif MOUSEWHEEL_EVENT is None and ev.button == 4:
                    self._fly_forward(1.0)
                elif MOUSEWHEEL_EVENT is None and ev.button == 5:
                    self._fly_forward(-1.0)
            elif ev.type == MOUSEBUTTONUP:
                if ev.button == 1:
                    self.left_down = False
                    if self._left_drag_dist < 6.0:
                        self._on_left_click(ev.pos[0], ev.pos[1])
                elif ev.button in (2, 3):
                    self.right_down = False
            elif ev.type == MOUSEMOTION:
                dx, dy = ev.rel
                if self.left_down:
                    self._left_drag_dist += math.hypot(dx, dy)
                    self.rot_y += dx * 0.30
                    self.rot_x = clamp(self.rot_x + dy * 0.28, -86.0, 86.0)
                    self.vel_y = dx * 0.07
                    self.vel_x = dy * 0.06
                elif self.right_down:
                    self._strafe_pan(float(dx), float(dy))
                elif self.show_folder_cubes:
                    now_h = time.monotonic()
                    if now_h - getattr(self, "_last_hover_ts", 0.0) >= 0.06:
                        self._last_hover_ts = now_h
                        ray_o, ray_d = self._screen_ray_world(ev.pos[0], ev.pos[1])
                        self.gallery.update_hover(ray_o, ray_d, world=self.world)
        return True

    def run(self) -> None:
        pygame.init()
        pygame.display.set_caption(f"J.A.R.V.I.S. Internal 3D v{APP_VERSION}")
        pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
        pygame.display.gl_set_attribute(pygame.GL_DOUBLEBUFFER, 1)

        init_w, init_h = detect_screen_window_size(self._window_scale)
        self._apply_display_mode(init_w, init_h, False)

        # Start both watchers off-thread so the window renders immediately on frame 1
        self.hub.start()
        self.gallery.start()

        clock = pygame.time.Clock()
        try:
            while True:
                dt = min(clock.tick(TARGET_FPS) / 1000.0, 0.05)
                now_t = time.monotonic()

                if not self._handle_events():
                    break

                ctrl, cpu_pct = self.hub.snapshot()
                if not self._apply_controls(ctrl):
                    break

                if not self.left_down:
                    self.rot_y += self.vel_y
                    self.rot_x = clamp(self.rot_x + self.vel_x, -86.0, 86.0)
                    self.vel_x *= 0.86
                    self.vel_y *= 0.86
                    if abs(self.vel_x) < 0.002:
                        self.vel_x = 0.0
                    if abs(self.vel_y) < 0.002:
                        self.vel_y = 0.0
                    if self.auto_orbit:
                        self.rot_y += 6.0 * dt

                lerp = min(1.0, dt * 8.5)
                self.cam_x += (self.cam_x_target - self.cam_x) * lerp
                self.cam_y += (self.cam_y_target - self.cam_y) * lerp
                self.cam_z += (self.cam_z_target - self.cam_z) * lerp

                self.world.update_around(self.cam_x, self.cam_y, self.cam_z)
                if self.show_folder_cubes:
                    self.gallery.update(now_t, self.cam_x, self.cam_y, self.cam_z, world=self.world)

                _, _, _, _, bg = COLOR_THEMES.get(self.theme, COLOR_THEMES["stark_blue"])
                glClearColor(bg[0], bg[1], bg[2], 1.0)
                glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

                glMatrixMode(GL_PROJECTION)
                glLoadIdentity()
                gluPerspective(self.fov_deg, max(1, self.width) / float(max(1, self.height)), 0.10, 280.0)

                glMatrixMode(GL_MODELVIEW)
                glLoadIdentity()
                glRotatef(self.rot_x, 1.0, 0.0, 0.0)
                glRotatef(self.rot_y, 0.0, 1.0, 0.0)
                glTranslatef(-self.cam_x, -self.cam_y, -self.cam_z)

                self.world.draw(self.cam_x, self.cam_y, self.cam_z, now_t)

                glow_mul, bloom_preset = GLOW_LEVEL_PRESETS.get(self.glow_level, (1.10, 1.05))
                eff_glow = glow_mul * self.internal_glow
                if self.show_folder_cubes:
                    self.gallery.draw(
                        glow_mul=eff_glow,
                        world=self.world,
                        cam_x=self.cam_x,
                        cam_y=self.cam_y,
                        cam_z=self.cam_z,
                        rot_x=self.rot_x,
                        rot_y=self.rot_y,
                    )

                self.display.draw(now_t, cpu_pct, eff_glow, self.glow_thickness)

                if self.show_bloom and bloom_preset > 0.01:
                    self.bloom.apply(self.width, self.height, bloom_preset * self.internal_glow, self.glow_thickness)

                pygame.display.flip()
        finally:
            self.hub.stop()
            self.display.release()
            self.gallery.release()
            self.world.release()
            pygame.quit()


def main() -> None:
    app = JarvisInternalApp()
    app.run()


if __name__ == "__main__":
    main()