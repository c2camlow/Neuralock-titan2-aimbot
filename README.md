# Neuralock

AI-powered aimbot and triggerbot built with YOLOv11 object detection, Win32 mouse input, ViGEm virtual controller support, and Titan Two console integration.

## Features

- **YOLOv11 Detection** — Real-time object detection using ONNX/PyTorch models via Ultralytics
- **Win32 Mouse Driver** — Direct `SendInput` relative mouse movement with adjustable sensitivity and smoothing
- **ViGEm Controller** — Virtual Xbox 360 gamepad with right-stick aiming and trigger fire
- **Titan Two Support** — USB serial integration for console play — sends right-stick and R2 inputs through the Titan Two device (GPC script included)
- **Triggerbot** — Auto-fires when a target enters a configurable pixel zone around the crosshair, with adjustable delay and cooldown
- **Customizable Aiming** — FOV capture region, sensitivity, smoothing factor, and head offset sliders
- **Menu Toggle** — Show/hide the window with a hotkey (default: Insert) — engine keeps running while hidden
- **Modern UI** — Dark-themed CustomTkinter interface with real-time FPS, detection count, and status logging

## Requirements

- Python 3.10+
- NVIDIA GPU recommended (CUDA) for fast inference
- ViGEm Bus Driver (optional, for virtual controller)
- Titan Two device (optional, for console use — requires capture card)

## Install

```bash
cd neuralock
pip install -r requirements.txt
python main.py
```

## Controls

| Setting | Default | Description |
|---|---|---|
| Aim Key | Right Click | Hold to activate aiming |
| Menu Toggle | Insert | Show/hide the UI window |
| FOV | 320px | Capture region around crosshair |
| Sensitivity | 0.55 | Mouse/stick movement multiplier |
| Smoothing | 0.42 | Interpolation factor (lower = smoother) |
| Head Offset | 0.30 | Aim point on bounding box (0 = top, 1 = bottom) |

## Titan Two Setup

1. Flash `titan_two_script.gpc` onto your Titan Two via Gtuner IV
2. Connect device port to console, programming port to PC
3. In Neuralock, select Titan Two, scan for the COM port, and connect
4. Route your console video to PC via capture card for screen capture
