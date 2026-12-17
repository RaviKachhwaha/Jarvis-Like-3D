# Jarvis-Like 3D

I make a lightweight Python + OpenGL 3D hologram visualizer built to run smoothly on everyday laptops and PC (tested on Intel i3). I started it as a single point cloud hologram script (`Jarvis_Like_3D.py`) and now grown into two standalone v1.0 engines, first exterior spherical hologram and an internal 3D cyberspace file explorer and both controllable live through JSON or UDP.

| Jarvis Like 3D More Real | Jarvis Internal 3D | 
| --- | --- |
| ![](https://github.com/RaviKachhwaha/Jarvis-Like-3D/blob/main/docs/Jarvis_Like_3D_More_Real.png) | ![](https://github.com/RaviKachhwaha/Jarvis-Like-3D/blob/main/docs/jarvis_internal_3d.png) | 

## What's Inside

### 1. Exterior 3D Hologram (`Jarvis_Like_3D_More_Real.py` v1.0)
- It is a pure spherical orange/amber hologram with layered optical rings, Fresnel glow, and live `psutil` PC telemetry (CPU/RAM response).
- It also supports **606 predefined event states** via `jarvis_events_catalog.json` and live updates through `jarvis_state.json` or UDP (`127.0.0.1:50555`).
- It also have tunable glow presets (`OFF` to `ULTRA`), glow thickness, and resizable mouse-only controls for faster uses.

### 2. Internal 3D Cyberspace (`jarvis_internal_3d.py` v1.0)
- It have standalone 360° obsidian-chrome and frosted-glass cube space with open fly-through corridors and real-time volumetric VFX to make it movie like.
- It will automatically scans its folder (or any custom `folder_path` in `jarvis_internal_state.json`) in background threads without freezing the mian window.
- I also set it to places each file once across 360° space with fast `128×128` preview cubes, supporting videos (live muted preview), images, audio, PDFs, Office docs, archives, text/code, safe `.exe` metadata cards, and filename-only cards for unknown formats.
- If you click on any video or image cube joins **4 to 24** metallic cubes into a tight screen right in front of you with full audio playback.
- It also have live control via `jarvis_internal_state.json` or UDP (`127.0.0.1:50556`).

### 3. Legacy Prototype (`Jarvis_Like_3D.py`)
- My first the original *Mark XI - Neural Core* prototype kept in the repo for reference.
- It uses a 16-layer transparent golden-orange point-cloud sphere (`DENSITY = 0.8`) with smooth physics interpolation driven by 4 basic `jarvis_state.json` events (`idle`, `tts`, `stt`, `processing`), mouse drag rotation, and scroll zoom.

## Setup & Run

Requires Python 3.10+ and four base packages (`opencv-python` is optional for MP4 video playback):

```bash
pip install pygame PyOpenGL numpy psutil
pip install opencv-python  # optional, needed for video cubes
```

Run any version directly:

```bash
python Jarvis_Like_3D_More_Real.py
python jarvis_internal_3d.py
python Jarvis_Like_3D.py  # original prototype
```

## The Controls of v1.0 (Mouse Only)

- **Left-Drag:** Rotate camera 360°
- **Left-Click (Internal 3D):** Expand a file cube into a 4–24 cube screen (click empty space to close)
- **Right-Drag / Middle-Drag:** Pan / strafe
- **Scroll Wheel:** Fly forward or backward

*(In the legacy `Jarvis_Like_3D.py`, left-drag rotates, scroll zooms, and `Esc` closes the window.)*

## AI Usage Statement

AI coding tools were used during development to help draft, debug, and optimize parts of the OpenGL rendering, background threading, and documentation. All visual direction, feature testing, hardware tuning, and final code integration were handled manually by me, and the AI is used for less then 30% of work.

## Disclaimer

This is an independent, non-commercial fan project inspired by sci-fi hologram interfaces. It is not affiliated with, sponsored by, endorsed by, or officially connected to Marvel Studios, The Walt Disney Company, or any movie/series production or producer. All trademarks and copyrights belong to their respective owners.


**!! Thanks to ALL!!**
