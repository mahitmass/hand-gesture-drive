# CICE - Touchless AI Driving Simulator & Media Controller v2.3

Gesture-driven controller for DirectX/Mac games (**Forza Horizon**, **Asphalt 9**, **NFS Payback**) and media playback.
Cross-platform: **Windows** + **macOS**.

---

## Game Profiles (Switch with 'G' key)

Press **G** anytime to cycle profiles:
1. **FORZA HORIZON** (Default) - Pure WASD controls with analog-style multi-level steering.
2. **ASPHALT 9** - Arrow keys, head tilt drift, auto-burst nitro.
3. **NFS PAYBACK** - Arrow keys, Spacebar drift, Shift nitro, fists for gas.

---

## Controls

### Forza Horizon Mode (WASD Only)

| Gesture | Action | In-Game Effect |
|---------|--------|----------------|
| **Two Hands Tilt (< 5°)** | Neutral / Center | Driving straight (deadzone) |
| **Two Hands Tilt (5° - 32°)** | Multi-Steering (A / D) | Proportional turn (small tilt = gentle turn, hard tilt = full lock) |
| **Both hands Fists** | Gas / Accelerate | **W** key |
| **Both hands Open Palms** | Brake / Reverse | **S** key |
| **Hands in Neutral Wheel Grip** | Coasting | No gas, no brake |
| **Two Hands Not Visible** | Safety Release | **DO NOTHING** (all keys released instantly) |

### Asphalt 9 & NFS Payback Modes

| Gesture | Asphalt 9 Key | NFS Payback Key |
|---------|---------------|-----------------|
| **Steer Left / Right** | Left / Right Arrow | Left / Right Arrow |
| **Both Fists (Gas)** | W (optional) | Up Arrow |
| **Head Tilt Left / Right** | Down Arrow (Drift) | Spacebar (Drift) |
| **Head Pitch Down** | Space (Nitro 4s) | Shift (Nitro 4s) |

### Mouse & Media Control (1 Hand - Asphalt / Casual modes)

| Gesture | Action |
|---------|--------|
| **Open palm** | Move mouse cursor |
| **Fist** | Mouse Left Click |
| **Point Index Right / Left** | Next / Previous Media Track |

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Test gestures

```bash
python test_gestures.py
```
## Updating 

### 3. Run controller

```bash
python main.py
```

- **Q** -> Quit
- **G** -> Cycle Game Profile (Forza Horizon -> Asphalt 9 -> NFS Payback)
- **C** -> Recalibrate neutral head position
