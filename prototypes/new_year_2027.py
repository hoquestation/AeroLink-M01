import datetime
import math
import random
import time
import cv2
import numpy as np

# ==================== AEROLINK PROTOTYPE CONTRACT ====================
AEROLINK_PROTO = True
MODE = "cv"
NAME = "New Year 2027 — Fullscreen Ultra"
DESC = "Fullscreen next-level neon fireworks, city skyline, aurora & 2027 countdown."
PREVIEW_IMG = ""
GESTURES = {
    "POINT": "Launch Burst at Finger",
    "OPEN_PALM": "Grand Finale Volley",
    "PINCH": "Golden Sparkle Vortex",
    "PEACE": "Toggle Auto-Show",
    "FIST": "Clear Sky & Reset",
}

W, H = 1280, 720
HORIZON = 528
COLORS = [
    (255, 232, 0),    # Electric Cyan
    (0, 205, 255),    # Solar Gold
    (255, 72, 220),   # Hyper Magenta
    (115, 255, 165),  # Aurora Mint
    (255, 145, 45),   # Plasma Blue
    (255, 255, 255),  # Chrome White
]

_state = {
    "particles": [],   # [x, y, vx, vy, px, py, color, life, max_life, size, crackle]
    "rockets": [],     # [x, y, vx, vy, target_y, color]
    "rings": [],       # [x, y, r, max_r, color, life]
    "auto_show": True,
    "last_burst": 0.0,
    "last_toggle": 0.0,
    "last_auto": 0.0,
    "cursor": None,
    "grid_off": 0.0,
    "fs_set": False,
    "canvas": None,
}

np.random.seed(2027)
_STARS = [
    (
        int(np.random.randint(0, W)),
        int(np.random.randint(0, HORIZON - 24)),
        int(np.random.choice([1, 1, 1, 2])),
        random.uniform(0.0, math.pi * 2.0),
        random.uniform(1.8, 4.8),
    )
    for _ in range(210)
]

# Precomputed city skyline silhouette rectangles: (x1, y1, x2, y2)
_BUILDINGS = []
_bx = 0
while _bx < W:
    bw = random.randint(26, 72)
    bh = random.randint(24, 128)
    _BUILDINGS.append((_bx, HORIZON - bh, min(W, _bx + bw), HORIZON))
    _bx += bw + random.randint(2, 12)

# Precomputed deep-space sky + reflective horizon base
_BG = np.zeros((H, W, 3), dtype=np.uint8)
for y in range(H):
    if y < HORIZON:
        t = y / float(HORIZON)
        _BG[y, :] = (int(16 + 48 * (t ** 2.1)), int(7 + 24 * (t ** 2.6)), int(5 + 18 * (t ** 2.9)))
    else:
        t = (y - HORIZON) / float(H - HORIZON)
        _BG[y, :] = (int(46 * (1.0 - t * 0.72)), int(20 * (1.0 - t * 0.78)), int(14 * (1.0 - t * 0.80)))

# Bake subtle glowing skyline into _BG so it costs 0 CPU per frame
for x1, y1, x2, y2 in _BUILDINGS:
    cv2.rectangle(_BG, (x1, y1), (x2, y2), (10, 14, 24), -1)
    cv2.line(_BG, (x1, y1), (x2, y1), (95, 78, 22), 1)
    for wy in range(y1 + 8, y2 - 6, 12):
        for wx in range(x1 + 6, x2 - 6, 10):
            if random.random() > 0.58:
                cv2.rectangle(_BG, (wx, wy), (wx + 3, wy + 5), (210, 180, 65) if random.random() > 0.35 else (60, 185, 255), -1)


def _spawn_burst(x, y, count=64, color=None, ring=True, crackle=True):
    col = color or random.choice(COLORS)
    if ring:
        _state["rings"].append([float(x), float(y), 8.0, random.uniform(110.0, 185.0), col, 26.0])
    for i in range(count):
        ang = random.uniform(0, 2.0 * math.pi)
        spd = random.uniform(2.2, 11.5)
        _state["particles"].append([
            float(x), float(y),
            math.cos(ang) * spd, math.sin(ang) * spd,
            float(x), float(y),
            col if i % 6 != 0 else (255, 255, 255),
            random.uniform(24, 46),
            46.0,
            random.choice([2, 2, 3]),
            crackle and (i % 7 == 0),
        ])
    if len(_state["particles"]) > 600:
        del _state["particles"][:-600]
    if len(_state["rings"]) > 16:
        del _state["rings"][:-16]


def _spawn_rocket(x=None, y=None):
    rx = float(x if x is not None else random.randint(150, W - 150))
    ty = float(y if y is not None else random.randint(95, H // 2 - 60))
    _state["rockets"].append([
        rx, float(HORIZON - 2),
        random.uniform(-1.5, 1.5),
        random.uniform(-17.5, -13.0),
        ty,
        random.choice(COLORS),
    ])


def _countdown_text():
    now = datetime.datetime.now()
    target = datetime.datetime(2027, 1, 1, 0, 0, 0)
    diff = (target - now).total_seconds()
    if diff <= 0:
        return "WELCOME TO 2027  •  LIVE NOW"
    hrs = int(diff // 3600)
    mins = int((diff % 3600) // 60)
    secs = int(diff % 60)
    return f"T-MINUS TO 2027  •  {hrs:02d}:{mins:02d}:{secs:02d}"


def _draw_glow_text(canvas, text, org, scale, glow_col, core_col, thickness):
    outer = (glow_col[0] // 4, glow_col[1] // 4, glow_col[2] // 4)
    mid = (glow_col[0] // 2, glow_col[1] // 2, glow_col[2] // 2)
    cv2.putText(canvas, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, outer, thickness + 18, cv2.LINE_AA)
    cv2.putText(canvas, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, mid, thickness + 8, cv2.LINE_AA)
    cv2.putText(canvas, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, glow_col, thickness + 3, cv2.LINE_AA)
    cv2.putText(canvas, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, core_col, thickness, cv2.LINE_AA)


def _draw_aurora(canvas, t):
    layer = np.zeros((H, W, 3), dtype=np.uint8)
    for band, (amp, freq, speed, col, base_y) in enumerate([
        (36, 0.0065, 0.9, (105, 78, 0), 145),
        (28, 0.0090, -0.75, (92, 18, 82), 188),
        (22, 0.0110, 0.65, (35, 95, 65), 118),
    ]):
        pts = [[x, int(base_y + math.sin(x * freq + t * speed + band) * amp)] for x in range(0, W + 48, 48)]
        cv2.polylines(layer, [np.array(pts, dtype=np.int32)], False, col, 34, cv2.LINE_AA)
    layer = cv2.GaussianBlur(layer, (35, 35), 0)
    cv2.add(canvas, layer, canvas)


def _draw_cyber_grid(canvas, offset):
    cv2.line(canvas, (0, HORIZON), (W, HORIZON), (255, 225, 45), 2, cv2.LINE_AA)
    cv2.line(canvas, (0, HORIZON + 2), (W, HORIZON + 2), (95, 65, 14), 5, cv2.LINE_AA)

    vp_x = W // 2
    grid_col = (115, 82, 20)
    for i in range(-10, 11):
        bx = int(W // 2 + i * 145)
        cv2.line(canvas, (vp_x, HORIZON), (bx, H), grid_col, 1, cv2.LINE_AA)
    for k in range(1, 10):
        frac = ((k + offset) % 9.0) / 9.0
        y = int(HORIZON + (frac ** 2.2) * (H - HORIZON))
        b = int(38 + 155 * frac)
        cv2.line(canvas, (0, y), (W, y), (b, int(b * 0.72), int(b * 0.18)), 1, cv2.LINE_AA)


def setup(ctx):
    _state["particles"].clear()
    _state["rockets"].clear()
    _state["rings"].clear()
    _state["auto_show"] = True
    _state["last_burst"] = 0.0
    _state["last_toggle"] = 0.0
    _state["last_auto"] = 0.0
    _state["cursor"] = None
    _state["grid_off"] = 0.0
    _state["fs_set"] = False
    _state["canvas"] = _BG.copy()
    _spawn_rocket(W // 2 - 240, 175)
    _spawn_rocket(W // 2 + 240, 165)
    emit = ctx.get("emit")
    if emit:
        emit("New Year 2027 Fullscreen Ultra LIVE — Happy New Year, Aseef!")


def on_hand(landmarks, state, ctx):
    now = time.monotonic()
    g = state["gesture"]
    ix, iy = state["index_tip"]
    sx, sy = int(ix * W), int(iy * H)
    _state["cursor"] = (sx, sy, g)

    if g == "FIST":
        _state["particles"].clear()
        _state["rockets"].clear()
        _state["rings"].clear()
        return
    if g == "PEACE" and (now - _state["last_toggle"]) > 0.9:
        _state["auto_show"] = not _state["auto_show"]
        _state["last_toggle"] = now
        return
    if g == "OPEN_PALM" and (now - _state["last_burst"]) > 0.45:
        for _ in range(4):
            _spawn_rocket()
        _state["last_burst"] = now
        return
    if g == "PINCH":
        _spawn_burst(sx, sy, count=16, color=(0, 210, 255), ring=False, crackle=False)
        return
    if g in ("POINT", "CUSTOM") and (now - _state["last_burst"]) > 0.24:
        _spawn_burst(sx, sy, count=54)
        _state["last_burst"] = now


def render(frame, state, ctx):
    # Automatically switch the AeroLink Prototype window to FULLSCREEN
    if not _state["fs_set"]:
        try:
            win_name = f"AeroLink Prototype — {(ctx.get('entry') or {}).get('name', NAME)}"
            cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
            cv2.setWindowProperty(win_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
            _state["fs_set"] = True
        except Exception:
            pass

    canvas = _state["canvas"]
    if canvas is None:
        canvas = _BG.copy()
        _state["canvas"] = canvas

    cv2.addWeighted(canvas, 0.76, _BG, 0.24, 0, canvas)
    now = time.monotonic()

    _draw_aurora(canvas, now)
    _state["grid_off"] = (_state["grid_off"] + 0.10) % 9.0
    _draw_cyber_grid(canvas, _state["grid_off"])

    for sx, sy, sr, phase, speed in _STARS:
        tw = 0.5 + 0.5 * math.sin(now * speed + phase)
        b = int(75 + 180 * tw)
        cv2.circle(canvas, (sx, sy), sr, (b, b, min(255, b + 15)), -1)

    if _state["auto_show"] and (now - _state["last_auto"]) > 0.68:
        _spawn_rocket()
        _state["last_auto"] = now

    alive_rings = []
    for rg in _state["rings"]:
        rg[2] += (rg[3] - rg[2]) * 0.16
        rg[5] -= 1.0
        if rg[5] > 0:
            fade = rg[5] / 26.0
            col = (int(rg[4][0] * fade), int(rg[4][1] * fade), int(rg[4][2] * fade))
            cv2.circle(canvas, (int(rg[0]), int(rg[1])), int(rg[2]), col, 2, cv2.LINE_AA)
            alive_rings.append(rg)
    _state["rings"] = alive_rings

    alive_rockets = []
    for r in _state["rockets"]:
        px, py = int(r[0]), int(r[1])
        r[0] += r[2]
        r[1] += r[3]
        r[3] += 0.13
        cv2.line(canvas, (px, py), (int(r[0]), int(r[1])), (255, 245, 210), 2, cv2.LINE_AA)
        cv2.circle(canvas, (int(r[0]), int(r[1])), 3, (255, 255, 255), -1, cv2.LINE_AA)
        if r[1] <= r[4] or r[3] >= -1.0:
            _spawn_burst(r[0], r[1], count=68, color=r[5])
        else:
            alive_rockets.append(r)
    _state["rockets"] = alive_rockets

    alive_particles = []
    new_sparks = []
    for p in _state["particles"]:
        p[4], p[5] = p[0], p[1]
        p[0] += p[2]
        p[1] += p[3]
        p[2] *= 0.952
        p[3] = p[3] * 0.952 + 0.16
        p[7] -= 1.0
        if p[7] > 0:
            fade = max(0.0, min(1.0, p[7] / p[8]))
            col = (int(p[6][0] * fade), int(p[6][1] * fade), int(p[6][2] * fade))
            cv2.line(canvas, (int(p[4]), int(p[5])), (int(p[0]), int(p[1])), col, p[9], cv2.LINE_AA)
            cv2.circle(canvas, (int(p[0]), int(p[1])), max(1, p[9] - 1), (255, 255, 255) if fade > 0.65 else col, -1)
            if p[10] and p[7] < 6.0:
                p[10] = False
                for _ in range(3):
                    a = random.uniform(0, math.pi * 2.0)
                    new_sparks.append([p[0], p[1], math.cos(a) * 2.8, math.sin(a) * 2.8, p[0], p[1], (255, 255, 255), 8.0, 8.0, 1, False])
            alive_particles.append(p)
    if new_sparks and len(alive_particles) < 600:
        alive_particles.extend(new_sparks)
    _state["particles"] = alive_particles

    # Dual counter-rotating energy rings behind hero card
    cx, cy = W // 2, 290
    cv2.ellipse(canvas, (cx, cy), (420, 82), -6, 0, 360, (135, 100, 22), 1, cv2.LINE_AA)
    cv2.ellipse(canvas, (cx, cy), (380, 66), 7, 0, 360, (105, 45, 115), 1, cv2.LINE_AA)
    ang1 = now * 1.35
    ox1, oy1 = int(cx + math.cos(ang1) * 420), int(cy + math.sin(ang1) * 82)
    cv2.circle(canvas, (ox1, oy1), 7, (255, 235, 95), -1, cv2.LINE_AA)
    cv2.circle(canvas, (ox1, oy1), 15, (255, 220, 0), 1, cv2.LINE_AA)
    ang2 = -now * 1.75
    ox2, oy2 = int(cx + math.cos(ang2) * 380), int(cy + math.sin(ang2) * 66)
    cv2.circle(canvas, (ox2, oy2), 6, (255, 120, 235), -1, cv2.LINE_AA)

    # Frosted dark-glass hero card
    x1, y1, x2, y2 = W // 2 - 380, 148, W // 2 + 380, 442
    overlay = canvas.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), (7, 11, 20), -1)
    cv2.addWeighted(overlay, 0.44, canvas, 0.56, 0, canvas)
    cv2.rectangle(canvas, (x1, y1), (x2, y2), (200, 230, 250), 1, cv2.LINE_AA)

    # Glowing Neon Titles
    _draw_glow_text(canvas, "HAPPY NEW YEAR", (W // 2 - 282, 224), 1.82, (255, 225, 0), (255, 255, 255), 4)
    _draw_glow_text(canvas, "2027", (W // 2 - 155, 336), 3.45, (0, 205, 255), (255, 255, 255), 6)

    # Countdown & Personalized Signature
    cv2.putText(canvas, _countdown_text(), (W // 2 - 222, 382),
                cv2.FONT_HERSHEY_SIMPLEX, 0.72, (190, 235, 255), 2, cv2.LINE_AA)
    cv2.putText(canvas, "ASEEF-UL-HAQUE  //  HOQUESTATION  //  AEROLINK M01", (W // 2 - 300, 422),
                cv2.FONT_HERSHEY_SIMPLEX, 0.60, (255, 225, 95), 1, cv2.LINE_AA)

    if _state["cursor"] and state:
        hx, hy, g = _state["cursor"]
        ccol = (0, 215, 255) if g == "PINCH" else (255, 232, 0)
        cv2.circle(canvas, (hx, hy), 20, ccol, 2, cv2.LINE_AA)
        cv2.circle(canvas, (hx, hy), 5, (255, 255, 255), -1, cv2.LINE_AA)

    cv2.putText(
        canvas,
        f"AUTO: {'ON' if _state['auto_show'] else 'OFF'}  |  POINT: Burst  |  OPEN PALM: Finale  |  PINCH: Sparkle  |  PEACE: Auto  |  FIST: Clear  |  ESC: Exit",
        (24, H - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (185, 220, 245), 1, cv2.LINE_AA,
    )
    return canvas


def cleanup(ctx):
    _state["particles"].clear()
    _state["rockets"].clear()
    _state["rings"].clear()
    _state["cursor"] = None
    _state["fs_set"] = False
    _state["canvas"] = None
