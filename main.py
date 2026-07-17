import cv2
import mediapipe as mp
import numpy as np
import pygame
import pygame.sndarray
import time
import math
import random
import argparse

pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
pygame.init()
SAMPLE_RATE = 44100

def make_kick(duration=0.35, freq=60):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), False)
    env = np.exp(-t * 18)
    pitch_env = np.exp(-t * 40)
    wave = np.sin(2 * np.pi * (freq + pitch_env * 120) * t) * env
    wave += np.random.normal(0, 0.08, len(t)) * np.exp(-t * 60)
    wave = np.clip(wave * 32767, -32767, 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.column_stack([wave, wave]))

def make_snare(duration=0.25):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), False)
    env = np.exp(-t * 22)
    tone = np.sin(2 * np.pi * 200 * t) * env * 0.4
    noise = np.random.normal(0, 1, len(t)) * env * 0.7
    wave = np.clip((tone + noise) * 32767, -32767, 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.column_stack([wave, wave]))

def make_hihat(duration=0.06):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), False)
    env = np.exp(-t * 28)
    noise = np.random.normal(0, 0.45, len(t))
    noise += np.sin(2 * np.pi * 9500  * t) * 0.18
    noise += np.sin(2 * np.pi * 13000 * t) * 0.12
    noise += np.sin(2 * np.pi * 17500 * t) * 0.08
    wave = np.clip(noise * env * 16000, -32767, 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.column_stack([wave, wave]))

def make_crash(duration=0.7):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), False)
    env = np.exp(-t * 4)
    noise = np.random.normal(0, 1, len(t))
    for f in [3200, 5100, 7400, 9800]:
        noise += np.sin(2 * np.pi * f * t) * random.uniform(0.1, 0.3)
    wave = np.clip(noise * env * 28000, -32767, 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.column_stack([wave, wave]))

def make_clap(duration=0.18):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), False)
    env = np.exp(-t * 30)
    noise = np.random.normal(0, 1, len(t)) * env
    wave = np.clip(noise * 30000, -32767, 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.column_stack([wave, wave]))

print("Synthesising drum sounds …")
SOUNDS = {
    "kick":  make_kick(),
    "snare": make_snare(),
    "hihat": make_hihat(),
    "crash": make_crash(),
    "clap":  make_clap(),
}

VOLUME = 0.85
for s in SOUNDS.values():
    s.set_volume(VOLUME)
SOUNDS["kick"].set_volume(1.0)

DRUMS = [
    {
        "name":         "HIHAT",
        "label":        "HI-HAT",
        "sound":        "hihat",
        "vol":          0.7,
        "cx_frac":      0.16,
        "cy_frac":      0.28,
        "r_frac":       0.11,
        "color":        (50, 255, 255), # Yellow/Gold (BGR in cv2: Cyan=Yellow? Wait, cv2 is BGR. So Yellow is (0, 255, 255))
    },
    {
        "name":         "SNARE",
        "label":        "SNARE",
        "sound":        "snare",
        "vol":          0.85,
        "cx_frac":      0.14,
        "cy_frac":      0.65,
        "r_frac":       0.12,
        "color":        (255, 255, 50), # Cyan (BGR)
    },
    {
        "name":         "KICK",
        "label":        "KICK",
        "sound":        "kick",
        "vol":          1.0,
        "cx_frac":      0.50,
        "cy_frac":      0.75,
        "r_frac":       0.15,
        "color":        (255, 50, 255), # Magenta (BGR)
    },
    {
        "name":         "CLAP",
        "label":        "CLAP",
        "sound":        "clap",
        "vol":          0.8,
        "cx_frac":      0.86,
        "cy_frac":      0.65,
        "r_frac":       0.12,
        "color":        (50, 255, 50),  # Green (BGR)
    },
    {
        "name":         "CRASH",
        "label":        "CRASH",
        "sound":        "crash",
        "vol":          0.85,
        "cx_frac":      0.84,
        "cy_frac":      0.28,
        "r_frac":       0.13,
        "color":        (50, 100, 255), # Orange/Red (BGR)
    },
]

class Particle:
    def __init__(self, x, y, color_bgr):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(5, 12)
        self.x, self.y = float(x), float(y)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - 2
        self.life  = 1.0
        self.decay = random.uniform(0.02, 0.05)
        self.r     = random.randint(2, 6)
        self.color = color_bgr

    def update(self):
        self.x  += self.vx
        self.y  += self.vy
        self.vx *= 0.95
        self.vy *= 0.95
        self.vy += 0.2  # Gravity
        self.life -= self.decay
        return self.life > 0

    def draw(self, frame):
        if self.life <= 0:
            return
        col = tuple(int(c * self.life) for c in self.color)
        cv2.circle(frame, (int(self.x), int(self.y)), self.r, col, -1)
        # Glow
        cv2.circle(frame, (int(self.x), int(self.y)), self.r * 2, tuple(int(c * 0.3 * self.life) for c in self.color), -1)

class Ripple:
    def __init__(self, x, y, color_bgr):
        self.x, self.y = x, y
        self.radius = 15
        self.life   = 1.0
        self.color  = color_bgr

    def update(self):
        self.radius += 8
        self.life   -= 0.08
        return self.life > 0

    def draw(self, frame):
        if self.life <= 0:
            return
        col = tuple(int(c * self.life) for c in self.color)
        cv2.circle(frame, (int(self.x), int(self.y)), int(self.radius), col, 3)

mp_hands = mp.solutions.hands
mp_draw  = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.6,
)

FINGERTIPS = [4, 8, 12, 16, 20]

hit_counts = {d["name"]: 0 for d in DRUMS}
cooldowns  = {d["name"]: 0.0 for d in DRUMS}
COOLDOWN   = 0.18

particles     = []
ripples       = []
show_sparkles = True

parser = argparse.ArgumentParser()
parser.add_argument('--camera', type=int, default=0, help='Camera index (e.g., 0, 1, 2)')
parser.add_argument('--dshow', action='store_true', default=True, help='Use DirectShow backend (often helps bypass OBS Virtual Camera)')
args = parser.parse_args()

if args.dshow:
    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
else:
    cap = cv2.VideoCapture(args.camera)
    
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print(f"Camera: {W}x{H}")

for d in DRUMS:
    d["cx"] = int(d["cx_frac"] * W)
    d["cy"] = int(d["cy_frac"] * H)
    d["r"]  = int(d["r_frac"]  * H)

LEFT_PANEL_W  = int(W * 0.28)
RIGHT_PANEL_X = int(W * 0.72)

def draw_drum(frame, drum, hit_flash=0.0, press=0.0):
    cx, cy  = drum["cx"], drum["cy"]
    r       = drum["r"]
    base_color = drum["color"]
    
    # Modern HUD Neon Theme
    depth = max(10, int(r * 0.15))
    ry = int(r * 0.50)
    
    # Base styling
    color_dim = tuple(int(c * 0.25) for c in base_color)
    color_glow = tuple(int(c * min(1.0, 0.4 + hit_flash)) for c in base_color)
    color_bright = tuple(min(255, int(c + hit_flash * 200)) for c in base_color)
    
    # Draw holographic base (cylinder bottom)
    cv2.ellipse(frame, (cx, cy + depth), (r, ry), 0, 0, 360, color_dim, 2, cv2.LINE_AA)
    
    # Draw cylinder connecting lines (wireframe look)
    for ang in [0, math.pi/2, math.pi, 3*math.pi/2]:
        lx = int(cx + r * math.cos(ang))
        ly_top = int(cy + ry * math.sin(ang))
        ly_bot = ly_top + depth
        cv2.line(frame, (lx, ly_top), (lx, ly_bot), color_dim, 1, cv2.LINE_AA)
        
    # Draw top head
    squish = int(press * (ry * 0.15))
    ry_head = ry - squish
    
    overlay = frame.copy()
    # Fill top with translucent glow
    cv2.ellipse(overlay, (cx, cy), (r, ry_head), 0, 0, 360, color_dim, -1)
    cv2.addWeighted(overlay, 0.4, frame, 0.6, 0, frame)
    
    # Outer ring
    cv2.ellipse(frame, (cx, cy), (r, ry_head), 0, 0, 360, color_glow, max(2, int(hit_flash * 5)), cv2.LINE_AA)
    
    # Inner rings
    cv2.ellipse(frame, (cx, cy), (int(r * 0.7), int(ry_head * 0.7)), 0, 0, 360, color_dim, 1, cv2.LINE_AA)
    cv2.ellipse(frame, (cx, cy), (int(r * 0.4), int(ry_head * 0.4)), 0, 0, 360, color_glow, max(1, int(hit_flash * 3)), cv2.LINE_AA)
    
    # Center dot
    cv2.circle(frame, (cx, cy), max(2, int(4 * hit_flash)), color_bright, -1, cv2.LINE_AA)
    
    # Hit shockwave
    if hit_flash > 0.05:
        sr = int(r * (1.0 + hit_flash * 0.5))
        sry = int(ry_head * (1.0 + hit_flash * 0.5))
        scol = tuple(int(c * hit_flash * 0.6) for c in base_color)
        cv2.ellipse(frame, (cx, cy), (sr, sry), 0, 0, 360, scol, max(1, int(hit_flash*4)), cv2.LINE_AA)

    # Label & Hits
    label = drum["label"]
    count = hit_counts[drum["name"]]
    font = cv2.FONT_HERSHEY_TRIPLEX
    label_y = cy + depth + ry + 20
    
    # HUD text background
    (tw, th), _ = cv2.getTextSize(label, font, 0.5, 1)
    cv2.rectangle(frame, (cx - tw//2 - 5, label_y - th - 5), (cx + tw//2 + 5, label_y + 5), (20, 20, 25), -1)
    cv2.rectangle(frame, (cx - tw//2 - 5, label_y - th - 5), (cx + tw//2 + 5, label_y + 5), color_dim, 1)
    
    cv2.putText(frame, label, (cx - tw // 2, label_y), font, 0.5, color_bright, 1, cv2.LINE_AA)
    
    cnt_str = f"[{count}]"
    (cw, ch), _ = cv2.getTextSize(cnt_str, cv2.FONT_HERSHEY_PLAIN, 0.9, 1)
    cv2.putText(frame, cnt_str, (cx - cw // 2, label_y + ch + 10), cv2.FONT_HERSHEY_PLAIN, 0.9, color_glow, 1, cv2.LINE_AA)

def draw_hand_landmarks(frame, hand_landmarks):
    h, w = frame.shape[:2]
    lms  = hand_landmarks.landmark
    for c in mp_hands.HAND_CONNECTIONS:
        p1 = lms[c[0]]; p2 = lms[c[1]]
        cv2.line(frame,
                 (int(p1.x * w), int(p1.y * h)),
                 (int(p2.x * w), int(p2.y * h)),
                 (200, 200, 255), 2, cv2.LINE_AA)
    for i, lm in enumerate(lms):
        x, y = int(lm.x * w), int(lm.y * h)
        r_   = 7 if i in FINGERTIPS else 4
        col  = (80, 255, 200) if i in FINGERTIPS else (255, 255, 255)
        cv2.circle(frame, (x, y), r_,     col,          -1, cv2.LINE_AA)
        cv2.circle(frame, (x, y), r_ + 1, (50, 50, 50),  1, cv2.LINE_AA)

def draw_ui_panel(frame, volume):
    panel_h = 60
    
    # Modern HUD top and bottom bars
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, H - panel_h), (W, H), (10, 15, 20), -1)
    cv2.rectangle(overlay, (0, 0), (W, 40), (10, 15, 20), -1)
    cv2.addWeighted(overlay, 0.85, frame, 0.15, 0, frame)
    
    # Techy borders
    cv2.line(frame, (0, H - panel_h), (W, H - panel_h), (0, 255, 255), 1)
    cv2.line(frame, (0, 40), (W, 40), (0, 255, 255), 1)
    
    font = cv2.FONT_HERSHEY_TRIPLEX
    font2 = cv2.FONT_HERSHEY_PLAIN
    
    # Title
    cv2.putText(frame, "NEON DRUM HUD // SYSTEM ONLINE", (15, 26), font, 0.6, (0, 255, 255), 1, cv2.LINE_AA)
    
    # Stats
    total = sum(hit_counts.values())
    cv2.putText(frame, f"TOTAL HITS: {total:04d}", (W - 200, 26), font, 0.6, (0, 255, 255), 1, cv2.LINE_AA)
    
    # Volume Bar
    vol_bars = int(volume * 20)
    bar_str = "|" * vol_bars + "." * (20 - vol_bars)
    cv2.putText(frame, f"VOL [{bar_str}] {int(volume*100)}%", (15, H - 20), font, 0.5, (0, 255, 150), 1, cv2.LINE_AA)
    
    # Hints
    hint = "CMD: [Q] ABORT | [R] RESET | [+/-] GAIN | [S] FX TOGGLE"
    (hw, hh), _ = cv2.getTextSize(hint, font2, 1.0, 1)
    cv2.putText(frame, hint, (W - hw - 15, H - 20), font2, 1.0, (150, 150, 150), 1, cv2.LINE_AA)

hit_flash = {d["name"]: 0.0 for d in DRUMS}
hit_press = {d["name"]: 0.0 for d in DRUMS}

def check_hits(frame, hand_lms_list, now):
    fh, fw = frame.shape[:2]
    for hand_lms in hand_lms_list:
        for tip_idx in FINGERTIPS:
            lm = hand_lms.landmark[tip_idx]
            px, py = int(lm.x * fw), int(lm.y * fh)
            for drum in DRUMS:
                name = drum["name"]
                if now < cooldowns[name]:
                    continue
                cx, cy = drum["cx"], drum["cy"]
                r      = drum["r"]
                ry     = int(r * 0.50)
                dx     = (px - cx) / max(r,  1)
                dy     = (py - cy) / max(ry, 1)
                if dx * dx + dy * dy <= 1.0:
                    snd = SOUNDS[drum["sound"]]
                    snd.set_volume(drum["vol"])
                    snd.play()
                    cooldowns[name]  = now + COOLDOWN
                    hit_counts[name] += 1
                    hit_flash[name]  = 1.0
                    hit_press[name]  = 1.0
                    if show_sparkles:
                        ac = drum["color"]
                        for _ in range(25):
                            particles.append(Particle(px, py, ac))
                        for _ in range(3):
                            ripples.append(Ripple(px, py, ac))

print("\n🥁  Air Drum Kit ready!  Aim your fingers at the drums.\n")

fps_time    = time.time()
fps         = 0
frame_count = 0

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    now   = time.time()

    frame_count += 1
    if frame_count % 30 == 0:
        fps      = 30 / (now - fps_time + 1e-9)
        fps_time = now

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    rgb.flags.writeable = False
    results = hands.process(rgb)
    rgb.flags.writeable = True

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (LEFT_PANEL_W, H), (10, 10, 16), -1)
    cv2.rectangle(overlay, (RIGHT_PANEL_X, 0), (W, H), (10, 10, 16), -1)
    cv2.addWeighted(overlay, 0.48, frame, 0.52, 0, frame)
    cv2.line(frame, (LEFT_PANEL_W, 0), (LEFT_PANEL_W, H), (60, 90, 150), 2)
    cv2.line(frame, (RIGHT_PANEL_X, 0), (RIGHT_PANEL_X, H), (60, 90, 150), 2)

    yf = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(frame, "LEFT HAND",
                (14, int(H * 0.88)),
                yf, 0.55, (120, 180, 255), 1, cv2.LINE_AA)
    cv2.putText(frame, "RIGHT HAND",
                (RIGHT_PANEL_X + 10, int(H * 0.88)),
                yf, 0.55, (255, 170, 80), 1, cv2.LINE_AA)

    if results.multi_hand_landmarks:
        check_hits(frame, results.multi_hand_landmarks, now)
        for hand_lms in results.multi_hand_landmarks:
            draw_hand_landmarks(frame, hand_lms)

    if show_sparkles:
        particles[:] = [p for p in particles if p.update()]
        for p in particles:
            p.draw(frame)
        ripples[:] = [r for r in ripples if r.update()]
        for r in ripples:
            r.draw(frame)

    for drum in DRUMS:
        name = drum["name"]
        draw_drum(frame, drum,
                  hit_flash=hit_flash[name],
                  press=hit_press[name])
        hit_flash[name] *= 0.86
        hit_press[name] *= 0.78
        if hit_flash[name] < 0.01: hit_flash[name] = 0.0
        if hit_press[name] < 0.01: hit_press[name] = 0.0

    draw_ui_panel(frame, VOLUME)
    cv2.putText(frame, f"FPS {fps:.0f}",
                (W - 90, 28), cv2.FONT_HERSHEY_SIMPLEX,
                0.55, (180, 180, 180), 1, cv2.LINE_AA)

    cv2.imshow("AIR DRUM KIT \U0001f941", frame)

    key = cv2.waitKey(1) & 0xFF
    if key in (ord('q'), 27):
        break
    elif key == ord('r'):
        hit_counts = {d["name"]: 0 for d in DRUMS}
    elif key in (ord('+'), ord('=')):
        VOLUME = min(1.0, VOLUME + 0.05)
        for d in DRUMS:
            SOUNDS[d["sound"]].set_volume(min(1.0, VOLUME * (d["vol"] / 0.85)))
    elif key == ord('-'):
        VOLUME = max(0.0, VOLUME - 0.05)
        for d in DRUMS:
            SOUNDS[d["sound"]].set_volume(min(1.0, VOLUME * (d["vol"] / 0.85)))
    elif key == ord('s'):
        show_sparkles = not show_sparkles

cap.release()
cv2.destroyAllWindows()
pygame.quit()
print("\nThanks for drumming! 🥁")