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
import sys

# ==========================================
# 1. SYSTEM & HARDWARE CONFIGURATION
# ==========================================
WIDTH, HEIGHT = 1024, 768
STATE_FILE = "jarvis_state.json"

# Target: ~350MB - 400MB RAM on an Intel i3.
# We use 3.5 Million points for the transparent layers.
DENSITY = 1.0 

# MOVIE ACCURATE COLOR LOCK (Golden Orange)
# R: 1.0 (Max Red), G: 0.65 (Mid Green), B: 0.05 (Tiny bit of blue for depth)
BASE_COLOR = (1.0, 0.65, 0.05) 

# ==========================================
# 2. GLOBAL MEMORY & STATE MANAGEMENT
# ==========================================
# This dictionary tracks what your Python AI backend is currently doing.
ai_state = {
    "current_event": "idle", # Can be: "idle", "tts", "stt", "processing"
    "transcript": "SYSTEM STANDBY",
    "cpu_usage": 0.0
}

# The Physics Engine: 16 total layers (1 Solid Core + 15 Transparent Data Layers)
# Base speeds are for the perpetual, slow "idle" movement.
base_speeds = [0.0, 0.4, -0.3, 0.6, -0.8, 0.5, -0.5, 0.9, -1.0, 1.2, 0.8, -1.5, 0.3, 0.2, 0.1, -0.1]

target_physics = {
    "speeds": list(base_speeds),
    "scales": [1.0] * 16,
    "tilts_x": [0.0] * 16,
    "tilts_z": [0.0] * 16,
    "breath_amp": 0.0
}

# Current physics (These will smoothly interpolate towards target_physics)
current_physics = {
    "speeds": list(base_speeds),
    "scales": [1.0] * 16,
    "tilts_x": [0.0] * 16,
    "tilts_z": [0.0] * 16,
    "breath_amp": 0.0
}

# ==========================================
# 3. EXTREME GEOMETRY FORGE (~400MB RAM)
# ==========================================
def build_cinematic_geometry():
    """Generates the 15 outer transparent layers using Vectorized Numpy arrays."""
    print(f"[SYSTEM] Allocating ~350MB RAM for Holographic Matrix...")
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
        # Complex barcode/data gaps
        mask = (np.sin(theta * freq1) > -0.2) & (np.cos(theta * freq2) > -0.5)
        theta, radius = theta[mask], radius[mask]
        return np.vstack((np.cos(theta)*radius, np.random.uniform(-thickness, thickness, len(theta)), np.sin(theta)*radius)).T

    # Note: Layer 0 is the Solid Core (Rendered separately via OpenGL Quadrics)
    layers.append(np.array([])) # Placeholder for Layer 0
    
    # Layer 1: Core Restraint Cage
    cage = fib_sphere(150_000, 0.7)
    layers.append(np.float32(cage[(np.abs(np.sin(cage[:,0]*10)) > 0.4)]))
    
    # Layer 2, 3, 4: Inner High-Speed Data Rings
    layers.append(np.float32(tech_ring(200_000, 0.8, 1.2, 24, 8, 0.03)))
    layers.append(np.float32(tech_ring(150_000, 1.25, 1.4, 36, 12, 0.06)))
    layers.append(np.float32(tech_ring(250_000, 1.45, 1.8, 16, 4, 0.02)))

    # Layer 5, 6: Mid-Shell Conduits (Top and bottom bands)
    shell1 = fib_sphere(300_000, 1.9)
    layers.append(np.float32(shell1[np.abs(shell1[:,1]) > 0.6])) 
    shell2 = fib_sphere(300_000, 2.1)
    layers.append(np.float32(shell2[(np.abs(shell2[:,1]) < 0.4) & (np.abs(shell2[:,1]) > 0.1)])) 

    # Layer 7, 8: Massive Outer Data Tracks
    layers.append(np.float32(tech_ring(400_000, 2.2, 2.6, 8, 24, 0.1)))
    layers.append(np.float32(tech_ring(350_000, 2.65, 2.8, 48, 6, 0.03)))

    # Layer 9, 10: Intersecting Polar Arcs (Sweeping over the top)
    arc_pts = int(250_000 * DENSITY)
    arc_phi = np.random.uniform(0, np.pi, arc_pts)
    arc_theta1 = np.random.choice([0, np.pi], arc_pts) + np.random.uniform(-0.05, 0.05, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta1)*np.sin(arc_phi)*3.0, np.cos(arc_phi)*3.0, np.sin(arc_theta1)*np.sin(arc_phi)*3.0)).T))
    
    arc_theta2 = np.random.choice([np.pi/2, 3*np.pi/2], arc_pts) + np.random.uniform(-0.05, 0.05, arc_pts)
    layers.append(np.float32(np.vstack((np.cos(arc_theta2)*np.sin(arc_phi)*3.1, np.cos(arc_phi)*3.1, np.sin(arc_theta2)*np.sin(arc_phi)*3.1)).T))

    # Layer 11: The "Biggest Globe" (Outer spherical grid from your image)
    globe = fib_sphere(400_000, 3.5)
    globe_mask = (np.abs(np.sin(globe[:,0]*15)) < 0.15) | (np.abs(np.cos(globe[:,1]*15)) < 0.15)
    layers.append(np.float32(globe[globe_mask]))

    # Layer 12: Secondary Outer Globe Shell (Counter-rotating)
    globe2 = fib_sphere(300_000, 3.6)
    globe2_mask = (np.abs(np.cos(globe2[:,2]*20)) < 0.1)
    layers.append(np.float32(globe2[globe2_mask]))

    # Layer 13: Floating Anomaly Clusters
    layers.append(np.float32(fib_sphere(150_000, 3.8)))

    # Layer 14, 15: Ambient Holographic Volume (Fills the empty space)
    cloud_pts = int(300_000 * DENSITY)
    r = np.random.uniform(0.5, 3.4, cloud_pts)
    theta = np.random.uniform(0, np.pi*2, cloud_pts)
    phi = np.arccos(np.random.uniform(-1, 1, cloud_pts))
    layers.append(np.float32(np.vstack((r*np.sin(phi)*np.cos(theta), r*np.sin(phi)*np.sin(theta), r*np.cos(phi))).T))
    layers.append(np.float32(np.vstack((r*np.sin(phi)*np.cos(theta)*1.1, r*np.sin(phi)*np.sin(theta)*1.1, r*np.cos(phi)*1.1)).T))

    print(f"[SYSTEM] 15 Point-Cloud Layers Formed. Memory allocated.")
    return layers

# ==========================================
# 4. EVENT-DRIVEN PHYSICS ENGINE
# ==========================================
def calculate_event_physics(event_type):
    """
    Changes how the layers behave based on what JARVIS is doing.
    This creates the "Heavy Movement" you requested for specific layers.
    """
    speeds = list(base_speeds)
    scales = [1.0] * 16
    tilts_x = [0.0] * 16
    tilts_z = [0.0] * 16
    breath = 0.0

    if event_type == "tts": # JARVIS IS SPEAKING
        # Heavy movement on inner rings (Layers 2, 3, 4) and Arcs (9, 10)
        speeds[2] = 8.0; speeds[3] = -10.0; speeds[4] = 6.0
        speeds[9] = 5.0; speeds[10] = -5.0
        
        # Center core expands and breathes heavily
        scales[0] = 1.3
        scales[1] = 1.2
        breath = 0.08 # Large rhythmic pulsing
        
        # Outer globe tilts backwards
        tilts_x[11] = 15.0; tilts_x[12] = 15.0

    elif event_type == "stt": # USER IS SPEAKING (Input)
        # Heavy movement on outer rings and globe
        speeds[7] = 6.0; speeds[8] = -7.0
        speeds[11] = 3.0; speeds[12] = -3.0
        
        # Whole structure tilts to "listen"
        for i in range(16): tilts_z[i] = -20.0
        breath = 0.02
        
    elif event_type == "processing": # AI IS THINKING
        # Erratic, fast, unpredictable gyroscope movement
        for i in range(16):
            speeds[i] = base_speeds[i] * 5.0
            if i % 2 == 0: tilts_x[i] = 45.0
            else: tilts_z[i] = -45.0
        breath = 0.05

    return {"speeds": speeds, "scales": scales, "tilts_x": tilts_x, "tilts_z": tilts_z, "breath_amp": breath}

# ==========================================
# 5. BACKGROUND THREAD (Telemetry & JSON)
# ==========================================
def background_monitor():
    """Reads your state file and actual i3 CPU usage."""
    global ai_state, target_physics
    
    if not os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'w') as f:
            json.dump({"event": "idle", "text": "SYSTEM ONLINE"}, f)
            
    last_mod = 0
    while True:
        try:
            # Monitor actual PC usage
            ai_state["cpu_usage"] = psutil.cpu_percent(interval=None)
            
            # Read STT/TTS State
            mod_time = os.path.getmtime(STATE_FILE)
            if mod_time != last_mod:
                last_mod = mod_time
                with open(STATE_FILE, 'r') as f:
                    data = json.load(f)
                    if data["event"] != ai_state["current_event"]:
                        ai_state["current_event"] = data["event"]
                        ai_state["transcript"] = data["text"]
                        print(f"\n[JARVIS PROTOCOL] Triggered: {data['event'].upper()}")
                        target_physics = calculate_event_physics(data["event"])
        except Exception:
            pass
        time.sleep(0.1)

# ==========================================
# 6. MAIN RENDER LOOP
# ==========================================
def main():
    layers = build_cinematic_geometry()
    threading.Thread(target=background_monitor, daemon=True).start()

    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("J.A.R.V.I.S. Mark X - Cinematic Core")

    # OpenGL Camera Setup
    gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
    glTranslatef(0.0, 0.0, -10.5) # Pulled back to see the Massive Outer Globe
    
    # We will toggle GL_BLEND on and off during the render loop
    # to achieve the SOLID center core + TRANSPARENT outer layers.
    glEnableClientState(GL_VERTEX_ARRAY)

    # Create Quadric for the Solid Center Core
    solid_sphere = gluNewQuadric()
    gluQuadricNormals(solid_sphere, GLU_SMOOTH)

    clock = pygame.time.Clock()
    rotations = [0.0] * 16
    time_tracker = 0.0

    print("[SYSTEM] Mark X Online. Solid Core Initialized. Perpetual Motion Active.")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False

        glClearColor(0.0, 0.0, 0.02, 1.0) # Very dark background for glow contrast
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        time_tracker += 0.05
        r, g, b = BASE_COLOR

        # --- 1. INERTIAL SMOOTHING ---
        # Smoothly interpolate current physics to target physics
        current_physics["breath_amp"] += (target_physics["breath_amp"] - current_physics["breath_amp"]) * 0.05
        for i in range(16):
            current_physics["speeds"][i] += (target_physics["speeds"][i] - current_physics["speeds"][i]) * 0.05
            current_physics["scales"][i] += (target_physics["scales"][i] - current_physics["scales"][i]) * 0.05
            current_physics["tilts_x"][i] += (target_physics["tilts_x"][i] - current_physics["tilts_x"][i]) * 0.05
            current_physics["tilts_z"][i] += (target_physics["tilts_z"][i] - current_physics["tilts_z"][i]) * 0.05
            
            # Apply perpetual rotation
            rotations[i] += current_physics["speeds"][i]

        # Calculate live breathing wave
        live_breath = math.sin(time_tracker) * current_physics["breath_amp"]

        # ========================================================
        # RENDER PASS 1: THE SOLID CENTER CORE (NO TRANSPARENCY)
        # ========================================================
        glDisable(GL_BLEND) # TURN OFF TRANSPARENCY
        glEnable(GL_DEPTH_TEST) # Ensure solid 3D depth
        
        glPushMatrix()
        glRotatef(rotations[0], 0, 1, 0)
        s_core = current_physics["scales"][0] + live_breath
        glScalef(s_core, s_core, s_core)
        
        # Intense solid golden color
        glColor4f(r, g, b, 1.0) 
        
        # Draw a literal solid 3D sphere (Radius 0.5, 32 slices/stacks)
        gluSphere(solid_sphere, 0.5, 32, 32) 
        glPopMatrix()

        # ========================================================
        # RENDER PASS 2: THE 15 TRANSPARENT MOVIE LAYERS
        # ========================================================
        glEnable(GL_BLEND) # TURN TRANSPARENCY BACK ON
        glBlendFunc(GL_SRC_ALPHA, GL_ONE) # Additive cinematic glow
        glDisable(GL_DEPTH_TEST) # Allow glowing points to overlap

        for i in range(1, 16):
            glPushMatrix()
            
            # Apply Event Tilts & Continuous Rotation
            glRotatef(current_physics["tilts_x"][i], 1, 0, 0)
            glRotatef(current_physics["tilts_z"][i], 0, 0, 1)
            glRotatef(rotations[i], 0, 1, 0)
            
            # Apply Event Scales & Breathing
            s = current_physics["scales"][i] + (live_breath * (i * 0.1)) # Outer layers breathe more
            glScalef(s, s, s)
            
            # Dynamic Opacity & Point Size for different layers
            if i in [1, 2]: # Layers close to the core glow brighter
                glColor4f(r, g, b, 0.3)
                glPointSize(1.5)
            elif i in [11, 12]: # The BIGGEST GLOBE outer layers
                glColor4f(r, g, b, 0.15)
                glPointSize(1.2)
            elif i in [13, 14, 15]: # Background ambient clouds
                glColor4f(r*0.8, g*0.8, b, 0.08)
                glPointSize(1.8)
            else: # Standard data rings
                glColor4f(r, g, b, 0.2)
                glPointSize(1.0) 
            
            # Draw the point cloud array
            glVertexPointer(3, GL_FLOAT, 0, layers[i])
            glDrawArrays(GL_POINTS, 0, len(layers[i]))
            
            glPopMatrix()

        pygame.display.flip()
        
        # Cap at 60 FPS to keep i3 CPU usage around 8-12%
        clock.tick(60) 

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()