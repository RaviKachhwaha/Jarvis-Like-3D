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
import sys

# ==========================================
# 1. CONFIGURATION & COLOR
# ==========================================
WIDTH, HEIGHT = 1024, 768
STATE_FILE = "jarvis_state.json"

# Hardware scaling (Adjust if your i3 lags)
DENSITY = 0.8  

# MOVIE ACCURATE GOLDEN-ORANGE
BASE_COLOR = (1.0, 0.65, 0.05) 

# ==========================================
# 2. GLOBAL STATE & PHYSICS
# ==========================================
ai_state = {
    "current_event": "idle", # "idle", "tts", "stt", "processing"
    "transcript": "SYSTEM ONLINE",
    "cpu_usage": 0.0
}

# 16 Total Layers (All Transparent now)
base_speeds = [0.2, 0.4, -0.3, 0.6, -0.8, 0.5, -0.5, 0.9, -1.0, 1.2, 0.8, -1.5, 0.3, 0.2, 0.1, -0.1]

target_physics = {
    "speeds": list(base_speeds),
    "scales": [1.0] * 16,
    "tilts_x": [0.0] * 16,
    "tilts_z": [0.0] * 16,
    "breath_amp": 0.0,
    "core_intensity": 1.0
}

current_physics = {
    "speeds": list(base_speeds),
    "scales": [1.0] * 16,
    "tilts_x": [0.0] * 16,
    "tilts_z": [0.0] * 16,
    "breath_amp": 0.0,
    "core_intensity": 1.0
}

# ==========================================
# 3. 100% TRANSPARENT GEOMETRY FORGE
# ==========================================
def build_cinematic_geometry():
    print(f"[SYSTEM] Forging 100% Transparent Neural Matrix...")
    layers = []
    lines = [] # For the neural core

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

    # LAYER 0: The Neural Core (Replaces the Solid Sphere)
    # A highly dense, glowing cluster of points that looks like a brain firing
    core_pts = fib_sphere(80_000, 0.4)
    layers.append(np.float32(core_pts))
    
    # LAYER 1: Core Restraint Cage
    cage = fib_sphere(120_000, 0.6)
    layers.append(np.float32(cage[(np.abs(np.sin(cage[:,0]*12)) > 0.4)]))
    
    # LAYER 2, 3, 4: Inner High-Speed Data Rings
    layers.append(np.float32(tech_ring(150_000, 0.7, 1.1, 24, 8, 0.02)))
    layers.append(np.float32(tech_ring(120_000, 1.15, 1.3, 36, 12, 0.05)))
    layers.append(np.float32(tech_ring(180_000, 1.35, 1.7, 16, 4, 0.02)))

    # LAYER 5, 6: Mid-Shell Conduits
    shell1 = fib_sphere(200_000, 1.8)
    layers.append(np.float32(shell1[np.abs(shell1[:,1]) > 0.6])) 
    shell2 = fib_sphere(200_000, 2.0)
    layers.append(np.float32(shell2[(np.abs(shell2[:,1]) < 0.4) & (np.abs(shell2[:,1]) > 0.1)])) 

    # LAYER 7, 8: Massive Outer Data Tracks
    layers.append(np.float32(tech_ring(250_000, 2.1, 2.5, 8, 24, 0.1)))
    layers.append(np.float32(tech_ring(200_000, 2.55, 2.7, 48, 6, 0.03)))

    # LAYER 9, 10: Intersecting Polar Arcs
    arc_pts = int(150_000 * DENSITY)
    arc_phi = np.random.uniform(0, np.pi, arc_pts)
    arc_theta1 = np.random.choice([0, np.pi], arc_pts) + np.random.uniform(-0.05, 0.05, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta1)*np.sin(arc_phi)*2.9, np.cos(arc_phi)*2.9, np.sin(arc_theta1)*np.sin(arc_phi)*2.9)).T))
    
    arc_theta2 = np.random.choice([np.pi/2, 3*np.pi/2], arc_pts) + np.random.uniform(-0.05, 0.05, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta2)*np.sin(arc_phi)*3.0, np.cos(arc_phi)*3.0, np.sin(arc_theta2)*np.sin(arc_phi)*3.0)).T))

    # LAYER 11: The "Biggest Globe"
    globe = fib_sphere(300_000, 3.4)
    globe_mask = (np.abs(np.sin(globe[:,0]*15)) < 0.15) | (np.abs(np.cos(globe[:,1]*15)) < 0.15)
    layers.append(np.float32(globe[globe_mask]))

    # LAYER 12: Secondary Outer Globe Shell
    globe2 = fib_sphere(200_000, 3.5)
    layers.append(np.float32(globe2[(np.abs(np.cos(globe2[:,2]*20)) < 0.1)]))

    # LAYER 13, 14, 15: Ambient Holographic Volume
    cloud_pts = int(200_000 * DENSITY)
    r = np.random.uniform(0.5, 3.3, cloud_pts)
    theta = np.random.uniform(0, np.pi*2, cloud_pts)
    phi = np.arccos(np.random.uniform(-1, 1, cloud_pts))
    layers.append(np.float32(np.vstack((r*np.sin(phi)*np.cos(theta), r*np.sin(phi)*np.sin(theta), r*np.cos(phi))).T))
    layers.append(np.float32(np.vstack((r*np.sin(phi)*np.cos(theta)*1.1, r*np.sin(phi)*np.sin(theta)*1.1, r*np.cos(phi)*1.1)).T))
    layers.append(np.float32(np.vstack((r*np.sin(phi)*np.cos(theta)*1.2, r*np.sin(phi)*np.sin(theta)*1.2, r*np.cos(phi)*1.2)).T))

    print(f"[SYSTEM] Neural Geometry Buffered.")
    return layers

# ==========================================
# 4. EVENT-DRIVEN PHYSICS
# ==========================================
def calculate_event_physics(event_type):
    speeds = list(base_speeds)
    scales = [1.0] * 16
    tilts_x = [0.0] * 16
    tilts_z = [0.0] * 16
    breath = 0.0
    core_int = 1.0

    if event_type == "tts": # JARVIS SPEAKING
        speeds[0] = 3.0 # Neural core spins fast
        speeds[2] = 8.0; speeds[3] = -10.0; speeds[4] = 6.0
        speeds[9] = 5.0; speeds[10] = -5.0
        scales[0] = 1.4 # Core expands
        scales[1] = 1.2
        breath = 0.1 # Heavy breathing
        core_int = 3.0 # Core glows much brighter

    elif event_type == "stt": # USER SPEAKING
        speeds[7] = 6.0; speeds[8] = -7.0
        speeds[11] = 4.0; speeds[12] = -4.0
        for i in range(16): tilts_z[i] = -25.0 # Tilts to listen
        breath = 0.02
        core_int = 1.5

    elif event_type == "processing": # AI THINKING
        for i in range(16):
            speeds[i] = base_speeds[i] * 6.0
            if i % 2 == 0: tilts_x[i] = 35.0
            else: tilts_z[i] = -35.0
        breath = 0.05
        core_int = 2.0

    return {"speeds": speeds, "scales": scales, "tilts_x": tilts_x, "tilts_z": tilts_z, "breath_amp": breath, "core_intensity": core_int}

# ==========================================
# 5. BACKGROUND AI MONITOR
# ==========================================
def background_monitor():
    global ai_state, target_physics
    if not os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'w') as f:
            json.dump({"event": "idle", "text": "SYSTEM ONLINE"}, f)
            
    last_mod = 0
    while True:
        try:
            ai_state["cpu_usage"] = psutil.cpu_percent(interval=None)
            mod_time = os.path.getmtime(STATE_FILE)
            if mod_time != last_mod:
                last_mod = mod_time
                with open(STATE_FILE, 'r') as f:
                    data = json.load(f)
                    if data["event"] != ai_state["current_event"]:
                        ai_state["current_event"] = data["event"]
                        ai_state["transcript"] = data["text"]
                        print(f"\n[JARVIS] Event: {data['event'].upper()}")
                        target_physics = calculate_event_physics(data["event"])
        except Exception: pass
        time.sleep(0.1)

# ==========================================
# 6. MAIN RENDER ENGINE (WITH CAMERA CONTROLS)
# ==========================================
def main():
    layers = build_cinematic_geometry()
    threading.Thread(target=background_monitor, daemon=True).start()

    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("J.A.R.V.I.S. Mark XI - Neural Core")

    # CAMERA VARIABLES
    cam_zoom = -9.0
    cam_rot_x = 0.0
    cam_rot_y = 0.0
    mouse_down = False

    glEnableClientState(GL_VERTEX_ARRAY)
    clock = pygame.time.Clock()
    rotations = [0.0] * 16
    time_tracker = 0.0

    print("[SYSTEM] Mark XI Online. Use Mouse to Rotate. Scroll to Zoom.")

    running = True
    while running:
        # --- MOUSE CONTROLS ---
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False
            
            # SCROLL WHEEL FOR ZOOM
            if event.type == MOUSEBUTTONDOWN:
                if event.button == 1: mouse_down = True
                elif event.button == 4: cam_zoom += 0.5 # Scroll Up (Zoom In)
                elif event.button == 5: cam_zoom -= 0.5 # Scroll Down (Zoom Out)
            
            if event.type == MOUSEBUTTONUP:
                if event.button == 1: mouse_down = False
                
            # CLICK AND DRAG TO ROTATE
            if event.type == MOUSEMOTION and mouse_down:
                cam_rot_x += event.rel[1] * 0.5
                cam_rot_y += event.rel[0] * 0.5

        # Limit zoom so you don't go backwards through the camera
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

        # --- PHYSICS INTERPOLATION ---
        current_physics["breath_amp"] += (target_physics["breath_amp"] - current_physics["breath_amp"]) * 0.05
        current_physics["core_intensity"] += (target_physics["core_intensity"] - current_physics["core_intensity"]) * 0.05
        for i in range(16):
            current_physics["speeds"][i] += (target_physics["speeds"][i] - current_physics["speeds"][i]) * 0.05
            current_physics["scales"][i] += (target_physics["scales"][i] - current_physics["scales"][i]) * 0.05
            current_physics["tilts_x"][i] += (target_physics["tilts_x"][i] - current_physics["tilts_x"][i]) * 0.05
            current_physics["tilts_z"][i] += (target_physics["tilts_z"][i] - current_physics["tilts_z"][i]) * 0.05
            rotations[i] += current_physics["speeds"][i]

        live_breath = math.sin(time_tracker) * current_physics["breath_amp"]

        # --- RENDER 100% TRANSPARENT LAYERS ---
        glEnable(GL_BLEND) 
        glBlendFunc(GL_SRC_ALPHA, GL_ONE) 
        glDisable(GL_DEPTH_TEST) # No solid walls. Pure light.

        for i in range(16):
            glPushMatrix()
            
            glRotatef(current_physics["tilts_x"][i], 1, 0, 0)
            glRotatef(current_physics["tilts_z"][i], 0, 0, 1)
            glRotatef(rotations[i], 0, 1, 0)
            
            s = current_physics["scales"][i] + (live_breath * (1.0 if i==0 else (i * 0.1)))
            glScalef(s, s, s)
            
            # DYNAMIC GLOW PROFILES
            if i == 0: # THE NEURAL CORE (Intense, transparent center)
                glColor4f(r, g, b, 0.4 * current_physics["core_intensity"])
                glPointSize(2.0)
            elif i in [1, 2]: # Inner layers
                glColor4f(r, g, b, 0.25)
                glPointSize(1.5)
            elif i == 11: # The Biggest Globe
                glColor4f(r, g, b, 0.12)
                glPointSize(1.2)
            elif i > 12: # Background clouds
                glColor4f(r*0.8, g*0.8, b, 0.06)
                glPointSize(1.8)
            else: # Standard rings
                glColor4f(r, g, b, 0.18)
                glPointSize(1.0) 
            
            glVertexPointer(3, GL_FLOAT, 0, layers[i])
            glDrawArrays(GL_POINTS, 0, len(layers[i]))
            
            glPopMatrix()

        pygame.display.flip()
        clock.tick(60) 

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()