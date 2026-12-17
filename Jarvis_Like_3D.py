import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np
import time
import threading
import os
import re
import math

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 600
NUM_PARTICLES = 15000  # Pushing the limit while keeping CPU low
FILE_PATH = "input.txt"

# Global AI States
ai_state = {
    "mood": "neutral",      # neutral, processing, alert
    "pulse_speed": 1.0,
    "color": (0.2, 0.8, 1.0), # Jarvis Cyan default
    "last_processed_text": ""
}

# --- LIGHTWEIGHT NLP ENGINE (< 50MB RAM) ---
class LightweightNLP:
    """
    An ultra-low RAM intent parser. Instead of heavy neural networks,
    it uses regex and keyword density to figure out what you want instantly.
    """
    def __init__(self):
        self.intents = {
            "greeting": [r"\bhello\b", r"\bhi\b", r"\bjarvis\b", r"\bfriday\b", r"\bwake up\b"],
            "threat": [r"\bdestroy\b", r"\battack\b", r"\bultron\b", r"\bdanger\b", r"\bvirus\b"],
            "status": [r"\bstatus\b", r"\breport\b", r"\bdiagnostics\b", r"\bpower\b"],
            "calm": [r"\bstand down\b", r"\brelax\b", r"\breset\b", r"\bokay\b"]
        }

    def process_text(self, text):
        text = text.lower().strip()
        if not text: return None

        print(f"\n[NLP] Analyzing Input: '{text}'")
        
        # Match intents
        for intent, patterns in self.intents.items():
            for pattern in patterns:
                if re.search(pattern, text):
                    self._trigger_state(intent)
                    return intent
        
        self._trigger_state("processing") # Default if words are unknown
        return "unknown"

    def _trigger_state(self, intent):
        global ai_state
        if intent == "greeting" or intent == "status":
            print("[CORE] System Nominal. Awaiting commands.")
            ai_state["mood"] = "neutral"
            ai_state["pulse_speed"] = 2.0
            ai_state["color"] = (0.2, 0.8, 1.0) # Cyan
        elif intent == "threat":
            print("[CORE] WARNING: THREAT DETECTED. INITIATING DEFENSIVE PROTOCOLS.")
            ai_state["mood"] = "alert"
            ai_state["pulse_speed"] = 8.0
            ai_state["color"] = (1.0, 0.1, 0.1) # Aggressive Red (Ultron)
        elif intent == "calm":
            print("[CORE] Standing down.")
            ai_state["mood"] = "neutral"
            ai_state["pulse_speed"] = 0.5
            ai_state["color"] = (0.2, 0.8, 1.0)
        elif intent == "processing":
            print("[CORE] Processing data stream...")
            ai_state["mood"] = "processing"
            ai_state["pulse_speed"] = 4.0
            ai_state["color"] = (1.0, 0.6, 0.1) # Thinking Gold

# --- FILE MONITORING THREAD ---
def file_monitor(nlp_engine):
    """Watches input.txt in real-time for TTS/STT outputs."""
    global ai_state
    
    # Create file if it doesn't exist
    if not os.path.exists(FILE_PATH):
        with open(FILE_PATH, 'w') as f:
            f.write("System online.\n")

    last_modified = os.path.getmtime(FILE_PATH)
    
    while True:
        try:
            current_modified = os.path.getmtime(FILE_PATH)
            if current_modified != last_modified:
                last_modified = current_modified
                with open(FILE_PATH, 'r') as f:
                    lines = f.readlines()
                    if lines:
                        latest_text = lines[-1].strip() # Read the last line
                        if latest_text != ai_state["last_processed_text"]:
                            ai_state["last_processed_text"] = latest_text
                            nlp_engine.process_text(latest_text)
        except Exception as e:
            pass # Prevent crashes if file is locked by the writing program
        
        time.sleep(0.5) # Check file twice a second (Low CPU)

# --- HIGH-PERFORMANCE PARTICLE SYSTEM ---
def generate_particles(num):
    """Uses spherical coordinates and NumPy for instant generation."""
    # Random angles
    phi = np.random.uniform(0, 2 * np.pi, num)
    costheta = np.random.uniform(-1, 1, num)
    theta = np.arccos(costheta)
    
    # Base radius + slight random offset for depth
    radius = 2.0 + np.random.uniform(-0.1, 0.1, num)
    
    x = radius * np.sin(theta) * np.cos(phi)
    y = radius * np.sin(theta) * np.sin(phi)
    z = radius * np.cos(theta)
    
    # Stack into a 3D array (NumPy is heavily optimized in C)
    return np.vstack((x, y, z)).T.astype(np.float32)

def draw_particles(base_vertices, time_val):
    """Modifies particle positions via NumPy arrays and renders via Vertex Pointers."""
    global ai_state
    
    # 1. Math calculations using Vectorization (Incredibly fast, low CPU)
    # Create a breathing/pulsing effect based on AI state
    pulse = math.sin(time_val * ai_state["pulse_speed"]) * 0.1
    
    # If alert, make particles vibrate violently
    if ai_state["mood"] == "alert":
        vibration = np.random.uniform(-0.05, 0.05, base_vertices.shape).astype(np.float32)
    else:
        vibration = 0

    # Apply scaling and vibration to all 15,000 vertices instantly
    scale_matrix = (1.0 + pulse)
    transformed_vertices = (base_vertices * scale_matrix) + vibration
    
    # 2. Rendering using Vertex Arrays (Fastest way to draw in PyOpenGL)
    glEnableClientState(GL_VERTEX_ARRAY)
    glVertexPointer(3, GL_FLOAT, 0, transformed_vertices)
    
    # Apply dynamic color
    glColor3f(*ai_state["color"])
    
    # Draw all particles in a single GPU call
    glDrawArrays(GL_POINTS, 0, NUM_PARTICLES)
    
    glDisableClientState(GL_VERTEX_ARRAY)

# --- MAIN LOOP ---
def main():
    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("A.I. Particle Core v2.0")

    gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
    glTranslatef(0.0, 0.0, -8)

    # Enable blending for glowing particle effect
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glPointSize(2.0) # Size of the particles

    # Generate 15,000 particles instantly via NumPy
    particles = generate_particles(NUM_PARTICLES)

    # Boot up NLP and File Monitor
    nlp = LightweightNLP()
    monitor_thread = threading.Thread(target=file_monitor, args=(nlp,))
    monitor_thread.daemon = True
    monitor_thread.start()

    clock = pygame.time.Clock()
    start_time = time.time()

    print("\n[SYSTEM] Holographic Particle Matrix Online.")
    print(f"[SYSTEM] Monitoring '{FILE_PATH}' for TTS/STT input.")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False

        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        current_time = time.time() - start_time

        # Core Rotation
        glRotatef(1, 0.5, 1, 0.2)
        
        # Render
        draw_particles(particles, current_time)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    print("[SYSTEM] Core shutdown.")

if __name__ == "__main__":
    main()