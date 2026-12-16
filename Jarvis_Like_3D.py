import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import math
import time
import json
import os
import threading

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 600
STATE_FILE = "core_state.json"
# Resolution of the 3D sphere (Higher = more detailed, but more CPU heavy)
# 40x40 is the sweet spot for an i3 processor
RINGS = 40
SECTORS = 40

# AI State defaults
current_state = {
    "status": "idle",       # idle, listening, processing, alert
    "intensity": 1.0,       # How much it deforms
    "speed": 1.0            # How fast it spins/morphs
}

def state_monitor():
    """Watches your main JARVIS program for state changes in real-time."""
    global current_state
    if not os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'w') as f:
            json.dump(current_state, f)

    last_modified = 0
    while True:
        try:
            mod_time = os.path.getmtime(STATE_FILE)
            if mod_time != last_modified:
                last_modified = mod_time
                with open(STATE_FILE, 'r') as f:
                    new_state = json.load(f)
                    current_state.update(new_state)
        except Exception:
            pass
        time.sleep(0.05) # Fast sync, zero CPU load

def generate_base_sphere():
    """Generates the base 3D coordinates for the holographic core."""
    vertices = []
    indices = []
    
    R = 1.0 / (RINGS - 1)
    S = 1.0 / (SECTORS - 1)
    
    for r in range(RINGS):
        for s in range(SECTORS):
            y = math.sin(-math.pi/2 + math.pi * r * R)
            x = math.cos(2*math.pi * s * S) * math.sin(math.pi * r * R)
            z = math.sin(2*math.pi * s * S) * math.sin(math.pi * r * R)
            vertices.append((x, y, z))
            
    for r in range(RINGS - 1):
        for s in range(SECTORS - 1):
            indices.append((
                r * SECTORS + s, 
                r * SECTORS + (s + 1), 
                (r + 1) * SECTORS + (s + 1), 
                (r + 1) * SECTORS + s
            ))
            
    return vertices, indices

def draw_hologram(vertices, indices, time_val):
    """Applies complex math to morph the sphere, then draws it with a glowing effect."""
    status = current_state["status"]
    intensity = current_state["intensity"]
    
    # Dynamic Colors based on JARVIS state
    if status == "listening":
        base_color = (0.0, 1.0, 1.0)  # Cyan
    elif status == "processing":
        base_color = (1.0, 0.8, 0.0)  # Gold/Yellow
    elif status == "alert":
        base_color = (1.0, 0.0, 0.0)  # Red (Ultron mode)
    else:
        base_color = (0.1, 0.5, 1.0)  # Deep Blue (Idle)

    # Set color and enable line drawing
    glColor3f(*base_color)
    glBegin(GL_LINES)
    
    for quad in indices:
        for vertex_index in quad:
            x, y, z = vertices[vertex_index]
            
            # --- THE MORPHING ENGINE (CPU Optimized) ---
            # We use sine and cosine waves combined with the current time
            # to make the sphere bubble, pulse, and shift like liquid data.
            
            # Base breathing animation
            breathe = math.sin(time_val * 2.0) * 0.1
            
            # Complex surface distortion (The "Thinking" effect)
            distortion = math.sin(x * 5.0 + time_val * 3.0) * math.cos(y * 5.0 + time_val) * 0.2
            
            # Apply intensity from your JARVIS core
            total_displacement = 1.0 + breathe + (distortion * intensity)
            
            final_x = x * total_displacement
            final_y = y * total_displacement
            final_z = z * total_displacement
            
            glVertex3f(final_x, final_y, final_z)
            
    glEnd()

def main():
    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("Holographic Core Engine")

    # 3D Camera Setup
    gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
    glTranslatef(0.0, 0.0, -4) # Move camera back

    # Enable Additive Blending (This is what makes it look like a glowing hologram!)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glEnable(GL_LINE_SMOOTH)
    glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)

    vertices, indices = generate_base_sphere()

    # Start link to your 40-feature AI
    threading.Thread(target=state_monitor, daemon=True).start()

    clock = pygame.time.Clock()
    start_time = time.time()

    print("[SYSTEM] 3D Holographic Rendering Online.")
    print(f"[SYSTEM] Hardware Profile: Software Transform, OpenGL Blending.")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False

        # Black background for contrast
        glClearColor(0.0, 0.0, 0.05, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        current_time = (time.time() - start_time) * current_state["speed"]

        # Spin the core on multiple axes
        glPushMatrix()
        glRotatef(current_time * 20, 0, 1, 0) # Y-axis spin
        glRotatef(current_time * 10, 1, 0, 1) # Tumbling spin
        
        # Draw it
        draw_hologram(vertices, indices, current_time)
        
        glPopMatrix()

        pygame.display.flip()
        # Cap at 60 FPS so your i3 doesn't overheat and leave CPU for your AI logic
        clock.tick(60) 

    pygame.quit()

if __name__ == "__main__":
    main()