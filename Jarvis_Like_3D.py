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
import psutil
import math

# --- SYSTEM CONFIGURATION ---
WIDTH, HEIGHT = 1024, 768
STATE_FILE = "jarvis_stt_state.json"
DENSITY = 1.0 
BASE_COLOR = (1.0, 0.65, 0.05) # Movie Orange Lock

# Behavioral State
ai_behavior = {
    "cpu_load": 0.0,
    "mouse_x": 0.0,
    "mouse_y": 0.0,
    "breath_cycle": 0.0
}

current_state = {
    "active_feature": "idle",
    "stt_text": ""
}

# Base continuous speeds (IT WILL NEVER STOP MOVING NOW)
base_orbit_speeds = [0.8, -0.5, 0.3, 1.2, -1.0, 1.5, 0.4, -0.6, 0.9, -1.1, 1.0, 2.0, -1.5, 0.2, 0.1]

target_physics = {
    "speed_multipliers": [1.0] * 15, # STT changes how FAST the base orbit is
    "scales": [1.0] * 15,
    "tilts": [0.0] * 15,
    "opacity": 0.20
}

current_physics = target_physics.copy()
current_physics["speed_multipliers"] = list(target_physics["speed_multipliers"])
current_physics["scales"] = list(target_physics["scales"])
current_physics["tilts"] = list(target_physics["tilts"])

# --- GEOMETRY FORGE (15 LAYERS / ~400MB RAM) ---
def build_15_layer_cortex():
    print(f"[SYSTEM] Allocating ~400MB RAM for Behavioral Matrix...")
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
        mask = (np.sin(theta * freq1) > -0.2) & (np.cos(theta * freq2) > -0.5)
        theta, radius = theta[mask], radius[mask]
        return np.vstack((np.cos(theta)*radius, np.random.uniform(-thickness, thickness, len(theta)), np.sin(theta)*radius)).T

    layers.append(np.float32(fib_sphere(100_000, 0.3)))
    cage = fib_sphere(150_000, 0.5)
    layers.append(np.float32(cage[(np.abs(np.sin(cage[:,0]*12)) > 0.4) & (np.abs(np.cos(cage[:,2]*12)) > 0.4)]))
    layers.append(np.float32(fib_sphere(200_000, 0.7)))
    layers.append(np.float32(tech_ring(200_000, 0.8, 1.1, 24, 8, 0.02)))
    layers.append(np.float32(tech_ring(150_000, 1.15, 1.25, 36, 12, 0.05)))
    layers.append(np.float32(tech_ring(250_000, 1.3, 1.7, 16, 4, 0.01)))
    
    shell1 = fib_sphere(300_000, 1.8)
    layers.append(np.float32(shell1[np.abs(shell1[:,1]) > 0.6])) 
    shell2 = fib_sphere(300_000, 1.95)
    layers.append(np.float32(shell2[(np.abs(shell2[:,1]) < 0.4) & (np.abs(shell2[:,1]) > 0.1)])) 

    layers.append(np.float32(tech_ring(400_000, 2.1, 2.4, 6, 18, 0.1)))
    layers.append(np.float32(tech_ring(350_000, 2.45, 2.6, 48, 6, 0.02)))
    layers.append(np.float32(tech_ring(400_000, 2.65, 2.85, 12, 24, 0.15)))

    arc_pts = int(200_000 * DENSITY)
    arc_phi = np.random.uniform(0, np.pi, arc_pts)
    arc_theta1 = np.random.choice([0, np.pi], arc_pts) + np.random.uniform(-0.08, 0.08, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta1)*np.sin(arc_phi)*3.1, np.cos(arc_phi)*3.1, np.sin(arc_theta1)*np.sin(arc_phi)*3.1)).T))
    
    arc_theta2 = np.random.choice([np.pi/2, 3*np.pi/2], arc_pts) + np.random.uniform(-0.04, 0.04, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta2)*np.sin(arc_phi)*3.2, np.cos(arc_phi)*3.2, np.sin(arc_theta2)*np.sin(arc_phi)*3.2)).T))

    grid = fib_sphere(300_000, 3.4)
    layers.append(np.float32(grid[(np.abs(np.sin(grid[:,0]*20)) < 0.1) | (np.abs(np.cos(grid[:,1]*20)) < 0.1)]))

    cloud_pts = int(500_000 * DENSITY)
    r = np.random.uniform(0.0, 3.5, cloud_pts)
    theta = np.random.uniform(0, np.pi*2, cloud_pts)
    phi = np.arccos(np.random.uniform(-1, 1, cloud_pts))
    layers.append(np.float32(np.vstack((r*np.sin(phi)*np.cos(theta), r*np.sin(phi)*np.sin(theta), r*np.cos(phi))).T))

    print(f"[SYSTEM] Geometry Buffered.")
    return layers

# --- BACKGROUND INTELLIGENCE THREAD ---
def system_and_stt_monitor():
    """Runs STT checking AND hardware telemetry simultaneously."""
    global current_state, target_physics, ai_behavior
    
    if not os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'w') as f: json.dump(current_state, f)
            
    last_mod = 0
    while True:
        try:
            # 1. Hardware CPU Tracking
            ai_behavior["cpu_load"] = psutil.cpu_percent(interval=None)
            
            # 2. STT File Tracking
            mod_time = os.path.getmtime(STATE_FILE)
            if mod_time != last_mod:
                last_mod = mod_time
                with open(STATE_FILE, 'r') as f:
                    data = json.load(f)
                    if data["active_feature"] != current_state["active_feature"]:
                        current_state = data
                        
                        # Generate unique physics hash
                        h = int(hashlib.md5(data["active_feature"].encode()).hexdigest(), 16)
                        if data["active_feature"] == "idle":
                            target_physics = {"speed_multipliers": [1.0]*15, "scales": [1.0]*15, "tilts": [0.0]*15, "opacity": 0.15}
                        else:
                            mults, scales, tilts = [], [], []
                            for i in range(15):
                                mults.append(1.0 + ((h >> (i * 2)) & 0xFF) / 50.0) # Up to 6x faster
                                scales.append(0.8 + ((h >> (i * 3)) & 0xFF) / 637.5) 
                                tilts.append(-30.0 + ((h >> (i * 4)) & 0xFF) / 4.25)
                            target_physics = {"speed_multipliers": mults, "scales": scales, "tilts": tilts, "opacity": 0.25}
        except Exception:
            pass
        time.sleep(0.1)

# --- MAIN ENGINE ---
def main():
    layers = build_15_layer_cortex()
    threading.Thread(target=system_and_stt_monitor, daemon=True).start()

    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("J.A.R.V.I.S. Mark IX - Behavioral Cortex")

    gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
    glTranslatef(0.0, 0.0, -9.0)
    
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glEnableClientState(GL_VERTEX_ARRAY)

    clock = pygame.time.Clock()
    rotations = [0.0] * 15

    print("[SYSTEM] Mark IX Online. Perpetual Motion Activated.")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False

        glClearColor(0.0, 0.0, 0.01, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # BEHAVIOR 3: Mouse Parallax Tracking
        mx, my = pygame.mouse.get_pos()
        ai_behavior["mouse_x"] = ((mx / WIDTH) - 0.5) * 40.0  # -20 to 20 degrees
        ai_behavior["mouse_y"] = ((my / HEIGHT) - 0.5) * 40.0

        # BEHAVIOR 2: Harmonic Breathing (Sine wave based on time)
        ai_behavior["breath_cycle"] = math.sin(time.time() * 1.5) * 0.03

        # BEHAVIOR 4: CPU-Reactive Overdrive (If i3 is working hard, spin faster/glow brighter)
        cpu_multiplier = 1.0 + (ai_behavior["cpu_load"] / 100.0)

        # BEHAVIOR 6: Inertial Smoothing
        current_physics["opacity"] += (target_physics["opacity"] - current_physics["opacity"]) * 0.05
        for i in range(15):
            current_physics["speed_multipliers"][i] += (target_physics["speed_multipliers"][i] - current_physics["speed_multipliers"][i]) * 0.05
            current_physics["scales"][i] += (target_physics["scales"][i] - current_physics["scales"][i]) * 0.05
            current_physics["tilts"][i] += (target_physics["tilts"][i] - current_physics["tilts"][i]) * 0.05
            
            # BEHAVIOR 1: Perpetual Momentum (Base speed * STT Multiplier * CPU Multiplier)
            actual_speed = base_orbit_speeds[i] * current_physics["speed_multipliers"][i] * cpu_multiplier
            
            # BEHAVIOR 5: Quantum Glitch Anomalies (1% chance to stutter a layer)
            if current_state["active_feature"] != "idle" and np.random.rand() > 0.99:
                actual_speed *= -2.0 # Sudden jerk
                
            rotations[i] += actual_speed

        # DRAW THE LAYERS
        for i, layer_verts in enumerate(layers):
            glPushMatrix()
            
            # Apply Mouse Parallax (Core looks at your mouse)
            glRotatef(ai_behavior["mouse_y"], 1, 0, 0)
            glRotatef(ai_behavior["mouse_x"], 0, 1, 0)
            
            # Apply STT Tilt and Perpetual Rotation
            glRotatef(current_physics["tilts"][i], 1, 0, 0)
            glRotatef(current_physics["tilts"][i] * 0.5, 0, 0, 1)
            glRotatef(rotations[i], 0, 1, 0)
            
            # Apply STT Scale + Harmonic Breathing
            s = current_physics["scales"][i] + ai_behavior["breath_cycle"]
            glScalef(s, s, s)
            
            r, g, b = BASE_COLOR
            # Apply CPU glow overdrive
            final_opacity = current_physics["opacity"] * cpu_multiplier
            
            if i in [0, 1, 2]: 
                glColor4f(r, g, b, final_opacity * 2.0)
                glPointSize(1.5)
            elif i in [11, 12, 13]: 
                glColor4f(r*0.9, g*0.9, b, final_opacity * 0.6)
                glPointSize(1.8)
            else: 
                glColor4f(r, g, b, final_opacity)
                glPointSize(1.0) 
            
            glVertexPointer(3, GL_FLOAT, 0, layer_verts)
            glDrawArrays(GL_POINTS, 0, len(layer_verts))
            glPopMatrix()

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()