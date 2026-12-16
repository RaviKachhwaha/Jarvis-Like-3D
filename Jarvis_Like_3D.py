import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np
import time
import json
import os
import threading
import math

# --- ULTIMATE HARDWARE CONFIGURATION ---
WIDTH, HEIGHT = 1024, 768
STATE_FILE = "core_state.json"

# To hit your ~800MB - 1GB RAM target, we create a massive particle cloud
# and pre-calculate 120 frames of animation.
NUM_PARTICLES = 400_000 
NUM_FRAMES = 120        

# Global AI States
current_state = {
    "status": "idle", 
    "color": (0.1, 0.5, 1.0) # Default Jarvis Blue
}

def state_monitor():
    """Watches your 40-feature JARVIS program for state changes."""
    global current_state
    if not os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'w') as f:
            json.dump({"status": "idle", "color": [0.1, 0.5, 1.0]}, f)

    last_modified = 0
    while True:
        try:
            mod_time = os.path.getmtime(STATE_FILE)
            if mod_time != last_modified:
                last_modified = mod_time
                with open(STATE_FILE, 'r') as f:
                    new_state = json.load(f)
                    current_state["status"] = new_state.get("status", "idle")
                    current_state["color"] = new_state.get("color", [0.1, 0.5, 1.0])
        except Exception:
            pass
        time.sleep(0.05)

def precompute_particle_matrix():
    """
    This is where we eat 800MB of RAM to save your i3 CPU.
    We pre-calculate 120 frames of a 400,000 point 3D fluid animation.
    """
    print(f"\n[SYSTEM] Allocating RAM for {NUM_PARTICLES} particles...")
    print(f"[SYSTEM] Pre-computing {NUM_FRAMES} frames of 3D fluid dynamics...")
    print("[SYSTEM] Please wait. CPU at maximum capacity for next 10-20 seconds...\n")
    
    # 1. Generate base sphere using Fibonacci lattice for perfectly even distribution
    indices = np.arange(0, NUM_PARTICLES, dtype=float) + 0.5
    phi = np.arccos(1 - 2 * indices / NUM_PARTICLES)
    theta = math.pi * (1 + 5**0.5) * indices
    
    base_x = np.cos(theta) * np.sin(phi)
    base_y = np.sin(theta) * np.sin(phi)
    base_z = np.cos(phi)
    
    # Create the massive RAM array: Shape (120, 400000, 3) -> ~576 MB of pure geometry + overhead
    animation_frames = np.zeros((NUM_FRAMES, NUM_PARTICLES, 3), dtype=np.float32)
    
    # 2. Calculate the morphing animation
    for frame in range(NUM_FRAMES):
        time_val = (frame / NUM_FRAMES) * math.pi * 2 # Seamless loop
        
        # Complex mathematical distortion (Sci-Fi Liquid Data Look)
        noise_1 = np.sin(base_x * 5.0 + time_val) * 0.1
        noise_2 = np.cos(base_y * 4.0 - time_val) * 0.1
        pulse = np.sin(time_val * 2.0) * 0.05
        
        displacement = 1.0 + noise_1 + noise_2 + pulse
        
        animation_frames[frame, :, 0] = base_x * displacement
        animation_frames[frame, :, 1] = base_y * displacement
        animation_frames[frame, :, 2] = base_z * displacement
        
        # Loading bar
        if frame % 10 == 0:
            print(f"> Formulating matrix: {int((frame/NUM_FRAMES)*100)}% complete")

    print("> Formulating matrix: 100% complete")
    print("\n[SYSTEM] Volumetric RAM Matrix Loaded successfully.")
    return animation_frames

def main():
    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("J.A.R.V.I.S. Core Matrix - High Density Mode")

    gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
    glTranslatef(0.0, 0.0, -4.5)

    # Enable Holographic Additive Blending
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    
    # Very tiny points to make it look like a solid, glowing cloud
    glPointSize(1.0) 

    # --- ALLOCATE RAM ---
    # This matrix holds the 800MB of data
    frames_matrix = precompute_particle_matrix()

    # Start link to your AI
    threading.Thread(target=state_monitor, daemon=True).start()

    clock = pygame.time.Clock()
    frame_index = 0

    print("[SYSTEM] 3D Engine Online. Handing math processing over to RAM.")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False

        glClearColor(0.0, 0.0, 0.05, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # 1. Get current color from your JARVIS state
        r, g, b = current_state["color"]
        glColor4f(r, g, b, 0.15) # 0.15 transparency makes the 400,000 points glow

        # 2. Rotate the entire core
        glRotatef(0.5, 0, 1, 0)
        glRotatef(0.2, 1, 0, 1)

        # 3. Fetch the current pre-calculated frame directly from RAM
        current_vertices = frames_matrix[frame_index]

        # 4. Render 400,000 points instantly using OpenGL Vertex Arrays
        glEnableClientState(GL_VERTEX_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, current_vertices)
        glDrawArrays(GL_POINTS, 0, NUM_PARTICLES)
        glDisableClientState(GL_VERTEX_ARRAY)

        # 5. Advance the animation loop
        # If Jarvis is 'processing' or 'alert', play animation faster
        if current_state["status"] in ["processing", "alert"]:
            frame_index = (frame_index + 2) % NUM_FRAMES
        else:
            frame_index = (frame_index + 1) % NUM_FRAMES

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()