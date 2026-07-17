# 🥁 Air Drum Kit — MediaPipe Edition

Play drums in the air using just your webcam and hands. No hardware needed.

---

## Requirements

- Python 3.9+
- A webcam

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## How to Run

```bash
python3 main.py
```

---

## How to Play

| Zone | Hand | Drum |
|------|------|------|
| Left panel | Left hand | Snare |
| Right panel | Right hand | Kick |

1. Stand in front of your webcam so you're visible in the **center** of the frame.
2. Reach your **left hand** into the left panel and tap down to hit the **Snare**.
3. Reach your **right hand** into the right panel and tap down to hit the **Kick**.
4. Both hands are tracked simultaneously.

---

## Controls

| Key | Action |
|-----|--------|
| `Q` / `ESC` | Quit |
| `R` | Reset hit counters |
| `+` / `=` | Volume up |
| `-` | Volume down |
| `S` | Toggle sparkle effects |

---

## Troubleshooting

- **Camera not opening** — Grant camera access to Terminal in *System Settings → Privacy & Security → Camera*, then re-run.
- **Wrong camera** — Change `cv2.VideoCapture(1)` to `cv2.VideoCapture(0)` in `main.py`.
- **No sound** — Make sure your system volume is not muted and press `+` to increase in-app volume.
