import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import math
import time
import threading
import numpy as np
import pyaudio
import speech_recognition as sr

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 600
SPHERE_RADIUS = 2
RINGS = 30
SECTORS = 30

# Global variables for AI State
current_volume = 0.0
recognized_text = "Awaiting input..."
is_listening = True

# --- AUDIO & SPEECH THREAD ---
def audio_listener():
    """Listens to the microphone, calculates volume for the 3D pulse, and recognizes speech."""
    global current_volume, recognized_text
    
    CHUNK = 1024
    FORMAT = pyaudio.paInt16
    CHANNELS = 1
    RATE = 44100
    
    p = pyaudio.PyAudio()
    
    try:
        stream = p.open(format=FORMAT, channels=CHANNELS, rate=RATE, input=True, frames_per_buffer=CHUNK)
        recognizer = sr.Recognizer()
        mic = sr.Microphone()
        
        with mic as source:
            recognizer.adjust_for_ambient_noise(source)
            
        print("[SYSTEM] Audio Interface Online. Speak to the Core.")
        
        while is_listening:
            # 1. Volume analysis for 3D pulsing
            data = np.frombuffer(stream.read(CHUNK, exception_on_overflow=False), dtype=np.int16)
            peak = np.average(np.abs(data)) * 2
            # Normalize volume to a manageable multiplier (0.0 to ~1.5)
            current_volume = min(peak / 2000.0, 1.5) 
            
    except Exception as e:
        print(f"[ERROR] Audio interface failed: {e}")
        print("Running in simulation mode without audio reactivity.")
    finally:
        p.terminate()

# --- 3D GEOMETRY GENERATION ---
def generate_sphere(radius, rings, sectors):
    """Generates the vertices and indices for a 3D wireframe sphere."""
    vertices = []
    indices = []
    
    R = 1.0 / (rings - 1)
    S = 1.0 / (sectors - 1)
    
    for r in range(rings):
        for s in range(sectors):
            y = math.sin(-math.pi/2 + math.pi * r * R)
            x = math.cos(2*math.pi * s * S) * math.sin(math.pi * r * R)
            z = math.sin(2*math.pi * s * S) * math.sin(math.pi * r * R)
            vertices.append((x * radius, y * radius, z * radius))
            
    for r in range(rings - 1):
        for s in range(sectors - 1):
            indices.append((r * sectors + s, r * sectors + (s + 1), (r + 1) * sectors + (s + 1), (r + 1) * sectors + s))
            
    return vertices, indices

# --- RENDERING ENGINE ---
def draw_core(vertices, indices, time_val):
    """Draws the morphing, audio-reactive 3D AI Core."""
    glBegin(GL_LINES)
    
    # Base sci-fi orange/gold color (Like Jarvis turning into Ultron)
    glColor3f(1.0, 0.6, 0.1) 
    
    for quad in indices:
        for vertex_index in quad:
            x, y, z = vertices[vertex_index]
            
            # THE MATH OF THE MORPHING:
            # We use sine waves based on time, coordinates, and the microphone volume 
            # to displace the vertices, creating that flowing, changing liquid-data look.
            noise = math.sin(time_val * 3.0 + y * 5.0) * 0.1
            noise += math.cos(time_val * 2.0 + x * 4.0) * 0.1
            
            # The louder you speak, the more the core expands and spikes
            reactive_pulse = 1.0 + (current_volume * 0.5)
            
            # Apply transformations
            final_x = x * reactive_pulse + (x * noise)
            final_y = y * reactive_pulse + (y * noise)
            final_z = z * reactive_pulse + (z * noise)
            
            # Dynamic color shifting based on audio intensity
            if current_volume > 0.5:
                glColor3f(0.2, 0.8, 1.0) # Shift to Cyan when talking loud
            else:
                glColor3f(1.0, 0.5 + noise, 0.0) # Normal state
                
            glVertex3f(final_x, final_y, final_z)
            
    glEnd()

# --- MAIN LOOP ---
def main():
    global is_listening
    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("A.I. Core Visualizer Prototype v1.0")

    # Setup OpenGL Camera Perspective
    gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
    glTranslatef(0.0, 0.0, -8)

    # Generate the base geometry
    vertices, indices = generate_sphere(SPHERE_RADIUS, RINGS, SECTORS)

    # Start the audio listening thread in the background
    audio_thread = threading.Thread(target=audio_listener)
    audio_thread.daemon = True
    audio_thread.start()

    clock = pygame.time.Clock()
    start_time = time.time()

    print("\n[SYSTEM] UI Render Engine Online.")
    print("[SYSTEM] Press ESC to shutdown.")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    running = False

        # Clear screen and depth buffer
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # Calculate elapsed time for smooth animations
        current_time = time.time() - start_time

        # Rotate the core constantly
        glRotatef(1, 1, 1, 0.5)
        
        # Draw the 3D object
        draw_core(vertices, indices, current_time)

        # Update display
        pygame.display.flip()
        clock.tick(60) # Lock to 60 FPS

    # Cleanup
    is_listening = False
    pygame.quit()
    print("[SYSTEM] Engine shutdown complete.")

if __name__ == "__main__":
    main()