import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np
import time
import os
import json
import threading
import hashlib

# --- OVERRIDE CONFIGURATION ---
WIDTH, HEIGHT = 1024, 768
STATE_FILE = "jarvis_stt_state.json"

# GLOBAL DENSITY MULTIPLIER
# 4 Million Points total to comfortably fill ~350-400MB of RAM.
# If your i3 drops below 30 FPS, change this to 0.5.
DENSITY = 1.0 

# MOVIE ACCURATE COLOR LOCK (Golden Orange / Amber)
BASE_COLOR = (1.0, 0.65, 0.05) 

current_state = {
    "active_feature": "idle",
    "stt_text": ""
}

# The target physics for all 15 layers based on the current STT feature
target_physics = {
    "speeds": [0.0] * 15,
    "scales": [1.0] * 15,
    "tilts": [0.0] * 15,
    "opacity": 0.20
}

current_physics = target_physics.copy()
current_physics["speeds"] = list(target_physics["speeds"])
current_physics["scales"] = list(target_physics["scales"])
current_physics["tilts"] = list(target_physics["tilts"])

# --- EXTREME GEOMETRY FORGE (15 MECHANICAL LAYERS) ---
def build_15_layer_cortex():
    print(f"[SYSTEM] Allocating ~400MB RAM for Ultra-Density Matrix...")
    print(f"[SYSTEM] Forging 15 Cinematic Geometry Layers (4,000,000 Points)...")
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
        # Create complex barcode-like gaps
        mask = (np.sin(theta * freq1) > -0.2) & (np.cos(theta * freq2) > -0.5)
        theta, radius = theta[mask], radius[mask]
        return np.vstack((np.cos(theta)*radius, np.random.uniform(-thickness, thickness, len(theta)), np.sin(theta)*radius)).T

    # 1. Inner Quantum Singularity
    layers.append(np.float32(fib_sphere(100_000, 0.3)))
    
    # 2. Core Restraint Wireframe (Sphere with heavy cutouts)
    cage = fib_sphere(150_000, 0.5)
    mask = (np.abs(np.sin(cage[:,0]*12)) > 0.4) & (np.abs(np.cos(cage[:,2]*12)) > 0.4)
    layers.append(np.float32(cage[mask]))
    
    # 3. Dense Neural Web
    layers.append(np.float32(fib_sphere(200_000, 0.7)))

    # 4, 5, 6. Inner Equatorial Data Rings (Barcode tracked)
    layers.append(np.float32(tech_ring(200_000, 0.8, 1.1, 24, 8, 0.02)))
    layers.append(np.float32(tech_ring(150_000, 1.15, 1.25, 36, 12, 0.05)))
    layers.append(np.float32(tech_ring(250_000, 1.3, 1.7, 16, 4, 0.01)))

    # 7, 8. Mid-Shell Conduits (Spherical bands)
    shell1 = fib_sphere(300_000, 1.8)
    layers.append(np.float32(shell1[np.abs(shell1[:,1]) > 0.6])) # Top/Bottom caps
    shell2 = fib_sphere(300_000, 1.95)
    layers.append(np.float32(shell2[(np.abs(shell2[:,1]) < 0.4) & (np.abs(shell2[:,1]) > 0.1)])) # Banded shells

    # 9, 10, 11. Main Outer Data Tracks (Massive, thick rings)
    layers.append(np.float32(tech_ring(400_000, 2.1, 2.4, 6, 18, 0.1)))
    layers.append(np.float32(tech_ring(350_000, 2.45, 2.6, 48, 6, 0.02)))
    layers.append(np.float32(tech_ring(400_000, 2.65, 2.85, 12, 24, 0.15)))

    # 12, 13. Intersecting Polar Arcs (Sweeping over the top)
    arc_pts = int(200_000 * DENSITY)
    arc_phi = np.random.uniform(0, np.pi, arc_pts)
    arc_theta1 = np.random.choice([0, np.pi], arc_pts) + np.random.uniform(-0.08, 0.08, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta1)*np.sin(arc_phi)*3.1, np.cos(arc_phi)*3.1, np.sin(arc_theta1)*np.sin(arc_phi)*3.1)).T))
    
    arc_theta2 = np.random.choice([np.pi/2, 3*np.pi/2], arc_pts) + np.random.uniform(-0.04, 0.04, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta2)*np.sin(arc_phi)*3.2, np.cos(arc_phi)*3.2, np.sin(arc_theta2)*np.sin(arc_phi)*3.2)).T))

    # 14. Global Coordinate Grid (Faint tracking sphere)
    grid = fib_sphere(300_000, 3.4)
    grid_mask = (np.abs(np.sin(grid[:,0]*20)) < 0.1) | (np.abs(np.cos(grid[:,1]*20)) < 0.1)
    layers.append(np.float32(grid[grid_mask]))

    # 15. Ambient Holographic Noise
    cloud_pts = int(500_000 * DENSITY)
    r = np.random.uniform(0.0, 3.5, cloud_pts)
    theta = np.random.uniform(0, np.pi*2, cloud_pts)
    phi = np.arccos(np.random.uniform(-1, 1, cloud_pts))
    layers.append(np.float32(np.vstack((r*np.sin(phi)*np.cos(theta), r*np.sin(phi)*np.sin(theta), r*np.cos(phi))).T))

    print(f"[SYSTEM] 15 Ultra-Density Layers Formed. Memory allocated.")
    return layers

# --- PROCEDURAL HASH ENGINE (For 40+ Features) ---
def calculate_physics_hash(feature_name):
    """Generates 15 unique speeds, 15 unique scales, and 15 unique tilts."""
    if feature_name == "idle":
        return {
            "speeds": [0.8, -0.6, 0.4, 1.2, -1.0, 1.5, 0.5, -0.5, 0.8, -1.2, 1.0, 2.0, -2.0, 0.2, 0.1],
            "scales": [1.0] * 15,
            "tilts": [0.0, 0.0, 0.0, 10.0, -10.0, 15.0, 0.0, 0.0, 5.0, -5.0, 8.0, 0.0, 0.0, 0.0, 0.0],
            "opacity": 0.12
        }

    h = int(hashlib.md5(feature_name.encode()).hexdigest(), 16)
    
    speeds, scales, tilts = [], [], []
    for i in range(15):
        speeds.append(-3.0 + ((h >> (i * 2)) & 0xFF) / 42.5) 
        scales.append(0.8 + ((h >> (i * 3)) & 0xFF) / 637.5) 
        tilts.append(-20.0 + ((h >> (i * 4)) & 0xFF) / 6.37) # Unique axis tilt per layer

    return {
        "speeds": speeds,
        "scales": scales,
        "tilts": tilts,
        "opacity": 0.18 + ((h % 100) / 1000.0) 
    }

# --- STT MONITORING ---
def stt_monitor():
    global current_state, target_physics
    if not os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'w') as f:
            json.dump(current_state, f)
            
    last_mod = 0
    while True:
        try:
            mod_time = os.path.getmtime(STATE_FILE)
            if mod_time != last_mod:
                last_mod = mod_time
                with open(STATE_FILE, 'r') as f:
                    data = json.load(f)
                    if data["active_feature"] != current_state["active_feature"]:
                        current_state = data
                        print(f"\n[JARVIS STT] Protocol Activated: {data['active_feature'].upper()}")
                        target_physics = calculate_physics_hash(data["active_feature"])
        except Exception:
            pass
        time.sleep(0.1)

# --- ENGINE ---
def main():
    layers = build_15_layer_cortex()
    
    threading.Thread(target=stt_monitor, daemon=True).start()

    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("J.A.R.V.I.S. Mark VIII - Ultra Density Matrix")

    gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
    glTranslatef(0.0, 0.0, -9.0) # Pulled further back to see the massive 15-layer structure
    
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glEnableClientState(GL_VERTEX_ARRAY)

    clock = pygame.time.Clock()
    rotations = [0.0] * 15

    print("[SYSTEM] Mark VIII Online. 4 Million Points Active.")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False

        glClearColor(0.0, 0.0, 0.01, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # Interpolate physics
        current_physics["opacity"] += (target_physics["opacity"] - current_physics["opacity"]) * 0.05
        for i in range(15):
            current_physics["speeds"][i] += (target_physics["speeds"][i] - current_physics["speeds"][i]) * 0.05
            current_physics["scales"][i] += (target_physics["scales"][i] - current_physics["scales"][i]) * 0.05
            current_physics["tilts"][i] += (target_physics["tilts"][i] - current_physics["tilts"][i]) * 0.05
            rotations[i] += current_physics["speeds"][i]

        # Draw the 15 Layers
        for i, layer_verts in enumerate(layers):
            glPushMatrix()
            
            # Apply dynamic layer tilting and rotation based on STT Hash
            glRotatef(current_physics["tilts"][i], 1, 0, 0) # X Tilt
            glRotatef(current_physics["tilts"][i] * 0.5, 0, 0, 1) # Z Tilt
            glRotatef(rotations[i], 0, 1, 0) # Continuous Y Spin
            
            # Apply procedural scale
            s = current_physics["scales"][i]
            glScalef(s, s, s)
            
            # Sub-layer Color and Opacity shifting for cinematic depth
            r, g, b = BASE_COLOR
            if i in [0, 1, 2]: # Inner core glows hotter/brighter
                glColor4f(r, g, b, current_physics["opacity"] * 2.0)
                glPointSize(1.5)
            elif i in [11, 12, 13]: # Arcs and Grid are fainter
                glColor4f(r*0.9, g*0.9, b, current_physics["opacity"] * 0.6)
                glPointSize(1.8)
            else: # Main data tracks
                glColor4f(r, g, b, current_physics["opacity"])
                glPointSize(1.0) 
            
            # Instanced hardware draw call
            glVertexPointer(3, GL_FLOAT, 0, layer_verts)
            glDrawArrays(GL_POINTS, 0, len(layer_verts))
            
            glPopMatrix()

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()