import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np
import time
import os
import json
import threading
import psutil
import math
import hashlib
import sys

# ==========================================
# 1. ULTIMATE CONFIGURATION & COLOR LOCK
# ==========================================
WIDTH, HEIGHT = 1024, 768
STATE_FILE = "jarvis_state.json"

# Total Particle Count balanced for i3-3220T Intel HD Graphics.
# Roughly ~4 Million points total across 25 layers.
DENSITY = 1.0  

# MOVIE ACCURATE GOLDEN-ORANGE/AMBER COLOR LOCK
BASE_COLOR = (1.0, 0.65, 0.05) 

# ==========================================
# 2. GLOBAL SYSTEM STATE
# ==========================================
ai_state = {
    "current_event": "idle", # Controlled by your 40 features
    "transcript": "SYSTEM ONLINE",
    "cpu_usage": 0.0,
    "ram_usage": 0.0
}

# 25 Total distinct layers (All Transparent, All golden)
# Base rotational speeds for perpetual motion.
base_speeds = [
    0.2, 0.4, -0.3, 0.6, -0.8, 0.5, -0.5, 0.9, -1.0, 1.2, 
    0.8, -1.5, 0.3, 0.2, 0.1, -0.1, 0.6, -0.7, 1.1, -1.3,
    0.9, -1.4, 0.4, 0.3, 0.2
]

# The complex physics engine managing the 25 layers
target_physics = {
    "speeds": list(base_speeds),
    "scales": [1.0] * 25,
    "tilts_x": [0.0] * 25,
    "tilts_z": [0.0] * 25,
    "opacity_multipliers": [1.0] * 25,
    "breath_amp": 0.0
}

current_physics = target_physics.copy()
current_physics["speeds"] = list(target_physics["speeds"])
current_physics["scales"] = list(target_physics["scales"])
current_physics["tilts_x"] = list(target_physics["tilts_x"])
current_physics["tilts_z"] = list(target_physics["tilts_z"])
current_physics["opacity_multipliers"] = list(target_physics["opacity_multipliers"])

# ==========================================
# 3. 25-LAYER GEOMETRY FORGE (RAM ALLOC)
# ==========================================
def build_25_layer_cortex():
    print(f"[SYSTEM] Allocating 25-Layer Volumetric Matrix (Total Points: ~4M)...")
    print(f"[SYSTEM] Target Hardware Profile: i3 / 6GB RAM.")
    layers = []

    def fib_sphere(pts, radius):
        pts = int(pts * DENSITY)
        idx = np.arange(0, pts, dtype=float) + 0.5
        phi = np.arccos(1 - 2 * idx / pts)
        theta = np.pi * (1 + 5**0.5) * idx
        return np.vstack((np.cos(theta)*np.sin(phi)*radius, np.sin(theta)*np.sin(phi)*radius, np.cos(phi)*radius)).T

    def tech_ring(pts, r_min, r_max, freq1, freq2, thickness):
        pts = int(pts * DENSITY)
        theta = np.random.uniform(0, np.pi * 2, pts)
        radius = np.random.uniform(r_min, r_max, pts)
        # Unique barcode/gapped texture matching movie reference
        mask = (np.sin(theta * freq1) > -0.2) & (np.cos(theta * freq2) > -0.5)
        theta, radius = theta[mask], radius[mask]
        return np.vstack((np.cos(theta)*radius, np.random.uniform(-thickness, thickness, len(theta)), np.sin(theta)*radius)).T

    def vertical_pillar(pts, radius, height):
        pts = int(pts * DENSITY)
        z = np.random.uniform(-height, height, pts)
        theta = np.random.uniform(0, np.pi * 2, pts)
        # Create structural supports look
        mask = np.sin(theta * 10) > 0.3
        z, theta = z[mask], theta[mask]
        return np.vstack((np.cos(theta)*radius, np.sin(theta)*radius, z)).T

    # --- THE CORE / NEURAL MATRIX (r: 0.3 - 0.7) ---
    # L0: Deep Neural Hub
    layers.append(np.float32(fib_sphere(100_000, 0.3)))
    # L1: Neural Restraint Cage (Structural)
    cage = fib_sphere(150_000, 0.5)
    layers.append(np.float32(cage[np.abs(np.sin(cage[:,0]*12)) > 0.4]))
    # L2: Dense Web
    layers.append(np.float32(fib_sphere(200_000, 0.7)))

    # --- INNER HIGH-SPEED RINGS (r: 0.8 - 1.7) ---
    layers.append(np.float32(tech_ring(200_000, 0.8, 1.1, 24, 8, 0.02)))
    layers.append(np.float32(tech_ring(150_000, 1.15, 1.3, 36, 12, 0.05)))
    layers.append(np.float32(tech_ring(180_000, 1.35, 1.7, 16, 4, 0.02)))

    # --- THE CONDUITS (Vertical Structures, r: 1.8) ---
    # L6: Equatorial Conduits
    shell1 = fib_sphere(300_000, 1.8)
    layers.append(np.float32(shell1[np.abs(shell1[:,1]) > 0.6])) # Top/Bottom Caps
    # L7: Primary Vertical Pillars (Tech supports look from image)
    layers.append(np.float32(vertical_pillar(250_000, 1.8, 1.5)))

    # --- MID-SHELL BARCODE TRACKS (r: 1.9 - 2.8) ---
    layers.append(np.float32(tech_ring(250_000, 1.9, 2.2, 12, 6, 0.1)))
    layers.append(np.float32(tech_ring(200_000, 2.25, 2.4, 48, 12, 0.03)))
    layers.append(np.float32(tech_ring(250_000, 2.45, 2.8, 8, 24, 0.15)))

    # --- THE ARCS & ORBITAL TRAILS (r: 3.0 - 3.3) ---
    arc_pts = int(150_000 * DENSITY)
    arc_phi = np.random.uniform(0, np.pi, arc_pts)
    # L11 & L12: Dual Intersecting Polar Arcs (Sweeping lines)
    arc_theta1 = np.random.choice([0, np.pi], arc_pts) + np.random.uniform(-0.05, 0.05, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta1)*np.sin(arc_phi)*3.0, np.cos(arc_phi)*3.0, np.sin(arc_theta1)*np.sin(arc_phi)*3.0)).T))
    arc_theta2 = np.random.choice([np.pi/2, 3*np.pi/2], arc_pts) + np.random.uniform(-0.05, 0.05, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta2)*np.sin(arc_phi)*3.1, np.cos(arc_phi)*3.1, np.sin(arc_theta2)*np.sin(arc_phi)*3.1)).T))
    # L13: Elliptical Orbital Trail 1
    layers.append(np.float32(fib_sphere(100_000, 3.3)))

    # --- THE OUTER "BIGGEST GLOBE" SHELLS (r: 3.5 - 4.0) ---
    # L14: Primary Grid Globe (Perfect movie image match)
    globe = fib_sphere(400_000, 3.5)
    globe_mask = (np.abs(np.sin(globe[:,0]*15)) < 0.15) | (np.abs(np.cos(globe[:,1]*15)) < 0.15)
    layers.append(np.float32(globe[globe_mask]))
    # L15: Secondary Outer Shell (Segmented bands)
    globe2 = fib_sphere(300_000, 3.7)
    layers.append(np.float32(globe2[(np.abs(np.cos(globe2[:,2]*20)) < 0.1)]))
    # L16: Outer Status Readout (Text Dots simulation)
    text_shell = fib_sphere(150_000, 3.9)
    layers.append(np.float32(text_shell[(text_shell[:,1] > 3.0) | (text_shell[:,1] < -3.0)]))

    # --- ANOMALIES & VOLUME FIELD (Scattered, L17-L24) ---
    # These layers handle random binary data injection and the "cloud" feel
    for i in range(8):
        pts = int(200_000 / (i+1) * DENSITY)
        radius = np.random.uniform(0.5, 4.0)
        # Create different anomaly shapes (binary clusters vs quantum clouds)
        if i % 2 == 0: layers.append(np.float32(fib_sphere(pts, radius))) # Cloud
        else: # Binary clusters
            r = np.random.uniform(radius-0.1, radius+0.1, pts)
            theta = np.random.uniform(0, np.pi*2, pts)
            phi = np.arccos(np.random.uniform(-1, 1, pts))
            mask = (np.sin(theta*10) > 0.5) & (np.cos(phi*10) > 0.5)
            layers.append(np.float32(np.vstack((r[mask]*np.sin(phi[mask])*np.cos(theta[mask]), r[mask]*np.sin(phi[mask])*np.sin(theta[mask]), r[mask]*np.cos(phi[mask]))).T))

    print(f"[SYSTEM] 25 Volumetric Layers successfully buffered to RAM Drive.")
    return layers

# ==========================================
# 4. 25-CHANNEL PHYSICS ENGINE
# ==========================================
def calculate_prime_physics(event_type):
    """
    Takes your 40 features and generates completely unique shapes/speeds
    WITHOUT changing the MovieAmber color lock.
    """
    speeds = list(base_speeds)
    scales = [1.0] * 25
    tilts_x = [0.0] * 25
    tilts_z = [0.0] * 25
    opacities = [1.0] * 25
    breath = 0.0

    # MD5 hash for infinite unique combinations per feature name
    h = int(hashlib.md5(event_type.encode()).hexdigest(), 16)

    if event_type == "idle":
        speeds = [s*0.5 for s in base_speeds]
        return {"speeds": speeds, "scales": scales, "tilts_x": tilts_x, "tilts_z": tilts_z, "opacity_multipliers": opacities, "breath_amp": 0.05}

    elif event_type in ["alert", "combat"]: # Alert Override (Intense)
        for i in range(25):
            speeds[i] *= (8.0 if i < 10 else 4.0)
            scales[i] = (1.5 if i < 3 else (1.0 + (i%3)*0.1))
            if i % 2 == 0: tilts_x[i] = 45.0
            else: tilts_z[i] = -45.0
        return {"speeds": speeds, "scales": scales, "tilts_x": tilts_x, "tilts_z": tilts_z, "opacity_multipliers": [2.0]*25, "breath_amp": 0.2}

    # Generate unique visual signature based on hash
    for i in range(25):
        # Unique speed multiplier
        speeds[i] *= 1.0 + ((h >> (i * 2)) & 0xFF) / 50.0 
        # Unique core pulse size multiplier
        scales[i] = 0.8 + ((h >> (i * 3)) & 0xFF) / 637.5 
        # Unique axis tilts
        tilts_x[i] = -30.0 + ((h >> (i * 4)) & 0xFF) / 4.25
        # Unique opacity shift
        opacities[i] = 0.8 + ((h >> (i * 5)) & 0xFF) / 1275.0

    breath = 0.05 + ((h % 100) / 1000.0)
    return {"speeds": speeds, "scales": scales, "tilts_x": tilts_x, "tilts_z": tilts_z, "opacity_multipliers": opacities, "breath_amp": breath}

# ==========================================
# 5. TELEMETRY MONITOR (psutil+json)
# ==========================================
def background_monitor():
    global ai_state, target_physics
    if not os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'w') as f: json.dump({"event": "idle", "text": "STANDBY"}, f)
            
    last_mod = 0
    while True:
        try:
            ai_state["cpu_usage"] = psutil.cpu_percent(interval=None)
            ai_state["ram_usage"] = psutil.virtual_memory().percent
            
            mod_time = os.path.getmtime(STATE_FILE)
            if mod_time != last_mod:
                last_mod = mod_time
                with open(STATE_FILE, 'r') as f:
                    data = json.load(f)
                    if data["event"] != ai_state["current_event"]:
                        ai_state["current_event"] = data["event"]
                        print(f"\n[JARVIS] Protocol Activated: {data['event'].upper()}")
                        target_physics = calculate_prime_physics(data["event"])
        except Exception: pass
        time.sleep(0.1)

# ==========================================
# 6. MAIN RENDER LOOP (CORTEX PRIME)
# ==========================================
def main():
    layers = build_25_layer_cortex()
    threading.Thread(target=background_monitor, daemon=True).start()

    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("J.A.R.V.I.S. Mark XII - Cortex Prime")

    # CAMERA VARIABLES
    cam_zoom = -9.0
    cam_rot_x = cam_rot_y = 0.0
    mouse_down = False

    glEnableClientState(GL_VERTEX_ARRAY)
    clock = pygame.time.Clock()
    rotations = [0.0] * 25
    time_tracker = 0.0

    print("[SYSTEM] Mark XII Online. Color Locked. perpetual Motion Active.")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE): running = False
            # MOUSE HANDLING
            if event.type == MOUSEBUTTONDOWN:
                if event.button == 1: mouse_down = True
                elif event.button == 4: cam_zoom += 0.5 
                elif event.button == 5: cam_zoom -= 0.5
            if event.type == MOUSEBUTTONUP and event.button == 1: mouse_down = False
            if event.type == MOUSEMOTION and mouse_down:
                cam_rot_x += event.rel[1] * 0.5
                cam_rot_y += event.rel[0] * 0.5

        cam_zoom = min(cam_zoom, -0.5)
        glClearColor(0.0, 0.0, 0.01, 1.0) 
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # APPLY CAMERA
        glLoadIdentity()
        gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
        glTranslatef(0.0, 0.0, cam_zoom)
        glRotatef(cam_rot_x, 1, 0, 0)
        glRotatef(cam_rot_y, 0, 1, 0)

        time_tracker += 0.05
        r, g, b = BASE_COLOR

        # --- PRIME PHYSICS INTERPOLATION (Smoothing) ---
        current_physics["breath_amp"] += (target_physics["breath_amp"] - current_physics["breath_amp"]) * 0.05
        for i in range(25):
            current_physics["speeds"][i] += (target_physics["speeds"][i] - current_physics["speeds"][i]) * 0.05
            current_physics["scales"][i] += (target_physics["scales"][i] - current_physics["scales"][i]) * 0.05
            current_physics["tilts_x"][i] += (target_physics["tilts_x"][i] - current_physics["tilts_x"][i]) * 0.05
            current_physics["tilts_z"][i] += (target_physics["tilts_z"][i] - current_physics["tilts_z"][i]) * 0.05
            current_physics["opacity_multipliers"][i] += (target_physics["opacity_multipliers"][i] - current_physics["opacity_multipliers"][i]) * 0.05
            rotations[i] += current_physics["speeds"][i]

        live_breath = math.sin(time_tracker) * current_physics["breath_amp"]

        # --- RENDER 25 LAYER VOLUMETRIC HOLOGRAPH (All Transparent) ---
        glEnable(GL_BLEND) 
        glBlendFunc(GL_SRC_ALPHA, GL_ONE) # Additive cinematic bloom
        glDisable(GL_DEPTH_TEST) # Transparent light only

        for i in range(25):
            glPushMatrix()
            
            glRotatef(current_physics["tilts_x"][i], 1, 0, 0)
            glRotatef(current_physics["tilts_z"][i], 0, 0, 1)
            glRotatef(rotations[i], 0, 1, 0)
            
            s = current_physics["scales"][i] + live_breath
            glScalef(s, s, s)
            
            op = current_physics["opacity_multipliers"][i]
            
            # CORTEX DENSITY READOUT (Set point size & opacity per logical layer)
            if i in [0, 1, 2]: # Neural Core (Intense center)
                glColor4f(r, g, b, 0.35 * op)
                glPointSize(2.0)
            elif i in [11, 12]: # Polar Arcs (Sweeping lines, thick)
                glColor4f(r, g, b, 0.20 * op)
                glPointSize(2.2)
            elif i == 14: # "Biggest Globe" Outer tracking shell (Critical movie match)
                glColor4f(r, g, b, 0.12 * op)
                glPointSize(1.2)
            elif i in [16]: # HUD readout shell (Text Dots)
                glColor4f(r, g*0.8, b, 0.08 * op) # Slight color shift for UI
                glPointSize(1.8)
            elif i > 16: # Scattered Anomalies & Clouds
                glColor4f(r*0.8, g*0.8, b, 0.06 * op) # Dimer for volume feel
                glPointSize(1.5)
            else: # Main gapped rings and mid-shells
                glColor4f(r, g, b, 0.18 * op)
                glPointSize(1.0) 
            
            # Hardware-accelerated hardware vertex draw
            glVertexPointer(3, GL_FLOAT, 0, layers[i])
            glDrawArrays(GL_POINTS, 0, len(layers[i]))
            glPopMatrix()

        pygame.display.flip()
        clock.tick(60) 

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()