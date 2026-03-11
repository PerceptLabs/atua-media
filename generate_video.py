#!/usr/bin/env python3
"""
Atua Manifesto Video Generator
Generates a ~55 second dynamic video with synthesized audio.
Style: kinetic typography, glitch art, CRT scanlines, particle effects.
"""

import os
import struct
import wave
import math
import random
import shutil
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ─── Configuration ───────────────────────────────────────────────────────────

W, H = 1920, 1080
FPS = 30
BG = (10, 10, 15)
CYAN = (0, 212, 255)
AMBER = (255, 149, 0)
WHITE = (240, 240, 245)
DIM = (80, 80, 100)
RED = (255, 40, 80)
GREEN = (0, 255, 120)

FRAMES_DIR = "/home/user/atua-media/_frames"
AUDIO_PATH = "/home/user/atua-media/_audio.wav"
OUTPUT_PATH = "/home/user/atua-media/atua_manifesto.mp4"

SAMPLE_RATE = 44100

# Font setup
try:
    FONT_MONO = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 36)
    FONT_MONO_SM = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 24)
    FONT_MONO_XS = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 18)
    FONT_SANS_XL = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 72)
    FONT_SANS_LG = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 56)
    FONT_SANS_MD = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 40)
    FONT_SANS = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 32)
    FONT_SANS_SM = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 24)
except Exception:
    FONT_MONO = ImageFont.load_default()
    FONT_MONO_SM = FONT_MONO
    FONT_MONO_XS = FONT_MONO
    FONT_SANS_XL = FONT_MONO
    FONT_SANS_LG = FONT_MONO
    FONT_SANS_MD = FONT_MONO
    FONT_SANS = FONT_MONO
    FONT_SANS_SM = FONT_MONO


# ─── Audio Synthesis ─────────────────────────────────────────────────────────

def generate_audio(duration_s):
    """Synthesize a dark electronic soundtrack."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0, duration_s, n, dtype=np.float64)
    out = np.zeros(n, dtype=np.float64)

    # Low drone - fundamental
    drone_freq = 55.0  # A1
    drone = np.sin(2 * np.pi * drone_freq * t) * 0.12
    drone += np.sin(2 * np.pi * drone_freq * 1.5 * t) * 0.06  # fifth
    drone += np.sin(2 * np.pi * drone_freq * 2.0 * t) * 0.04  # octave
    # Slow LFO on drone
    drone *= (1.0 + 0.3 * np.sin(2 * np.pi * 0.15 * t))
    out += drone

    # Rising tension through acts 1-3 (0-42s): slow pitch sweep
    sweep_end = min(42.0, duration_s)
    sweep_mask = (t < sweep_end).astype(np.float64)
    sweep_freq = 110 + 220 * (t / max(sweep_end, 1))
    sweep = np.sin(2 * np.pi * sweep_freq * t) * 0.04 * sweep_mask
    # Fade in the sweep
    sweep *= np.clip(t / 5.0, 0, 1)
    out += sweep

    # Digital percussion hits at act transitions
    hit_times = [0.0, 12.0, 25.0, 42.0, 52.0]
    for ht in hit_times:
        if ht < duration_s:
            # Impact: short noise burst + sub hit
            idx_start = int(ht * SAMPLE_RATE)
            hit_dur = int(0.3 * SAMPLE_RATE)
            idx_end = min(idx_start + hit_dur, n)
            seg_len = idx_end - idx_start
            if seg_len > 0:
                env = np.exp(-np.linspace(0, 8, seg_len))
                noise = np.random.randn(seg_len) * 0.15 * env
                sub_t = np.linspace(0, 0.3, seg_len)
                sub = np.sin(2 * np.pi * 40 * sub_t) * 0.25 * env
                out[idx_start:idx_end] += noise + sub

    # Glitch textures: short bursts of bitcrushed noise
    glitch_times = [11.5, 24.5, 41.5, 51.5]
    for gt in glitch_times:
        if gt < duration_s:
            idx_start = int(gt * SAMPLE_RATE)
            g_dur = int(0.5 * SAMPLE_RATE)
            idx_end = min(idx_start + g_dur, n)
            seg_len = idx_end - idx_start
            if seg_len > 0:
                env = np.exp(-np.linspace(0, 6, seg_len))
                # Bitcrushed square wave
                g_t = np.linspace(0, 0.5, seg_len)
                glitch = np.sign(np.sin(2 * np.pi * 220 * g_t + np.sin(2 * np.pi * 30 * g_t) * 5))
                glitch *= 0.08 * env
                out[idx_start:idx_end] += glitch

    # High ethereal pad in act 5 (52-60s)
    if duration_s > 52:
        pad_mask = (t >= 52.0).astype(np.float64)
        pad_fade = np.clip((t - 52.0) / 3.0, 0, 1) * pad_mask
        pad = np.sin(2 * np.pi * 440 * t) * 0.05 * pad_fade
        pad += np.sin(2 * np.pi * 554 * t) * 0.04 * pad_fade  # major third
        pad += np.sin(2 * np.pi * 660 * t) * 0.035 * pad_fade  # fifth
        out += pad

    # Final swell on last 2 seconds
    if duration_s > 2:
        swell_start = duration_s - 2.0
        swell_mask = (t >= swell_start).astype(np.float64)
        swell_env = np.clip((t - swell_start) / 1.5, 0, 1) * swell_mask
        # Then quick fade out last 0.3s
        fade_start = duration_s - 0.3
        fade_mask = (t >= fade_start).astype(np.float64)
        fade_env = 1.0 - np.clip((t - fade_start) / 0.3, 0, 1) * fade_mask
        swell = np.sin(2 * np.pi * 220 * t) * 0.1 * swell_env * fade_env
        out += swell

    # Master fade out last 0.5s
    fade_samples = int(0.5 * SAMPLE_RATE)
    if n > fade_samples:
        fade = np.linspace(1, 0, fade_samples)
        out[-fade_samples:] *= fade

    # Normalize
    peak = np.max(np.abs(out))
    if peak > 0:
        out = out / peak * 0.85

    # Convert to 16-bit PCM
    pcm = (out * 32767).astype(np.int16)

    with wave.open(AUDIO_PATH, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())

    print(f"Audio written: {AUDIO_PATH} ({duration_s}s)")


# ─── Visual Helpers ──────────────────────────────────────────────────────────

def lerp(a, b, t):
    """Linear interpolation."""
    return a + (b - a) * max(0, min(1, t))

def ease_out(t):
    return 1 - (1 - max(0, min(1, t))) ** 3

def ease_in_out(t):
    t = max(0, min(1, t))
    return 3 * t * t - 2 * t * t * t

def color_lerp(c1, c2, t):
    t = max(0, min(1, t))
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))

def apply_scanlines(img, opacity=0.12):
    """Apply CRT scanline effect."""
    arr = np.array(img, dtype=np.float32)
    for y in range(0, H, 2):
        if y < H:
            arr[y, :, :] *= (1.0 - opacity)
    return Image.fromarray(arr.astype(np.uint8))

def apply_vignette(img, strength=0.4):
    """Apply vignette darkening."""
    arr = np.array(img, dtype=np.float32)
    cy, cx = H / 2, W / 2
    Y, X = np.ogrid[:H, :W]
    dist = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
    max_dist = np.sqrt(cx ** 2 + cy ** 2)
    vignette = 1.0 - strength * (dist / max_dist) ** 2
    vignette = vignette[:, :, np.newaxis]
    arr *= vignette
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def apply_glitch(img, intensity=1.0):
    """Apply horizontal glitch displacement."""
    arr = np.array(img)
    num_slices = int(8 * intensity)
    for _ in range(num_slices):
        y = random.randint(0, H - 1)
        h = random.randint(2, int(20 * intensity) + 2)
        shift = random.randint(-int(40 * intensity), int(40 * intensity))
        y_end = min(y + h, H)
        arr[y:y_end] = np.roll(arr[y:y_end], shift, axis=1)
        # Color channel separation
        if random.random() < 0.5:
            ch = random.randint(0, 2)
            arr[y:y_end, :, ch] = np.roll(arr[y:y_end, :, ch], shift * 2, axis=1)
    return Image.fromarray(arr)

def draw_matrix_rain(draw, frame, density=40, color=CYAN):
    """Draw matrix-rain style falling characters."""
    random.seed(42)  # Consistent columns
    chars = "01アイウエオカキクケコ∞∂∫≈≠√πΩδ"
    cols = []
    for i in range(density):
        x = random.randint(0, W - 1)
        speed = random.uniform(2, 6)
        offset = random.randint(0, 200)
        cols.append((x, speed, offset))

    random.seed(frame)
    for x, speed, offset in cols:
        y_base = ((frame * speed + offset) * 12) % (H + 200) - 100
        for j in range(random.randint(4, 12)):
            y = int(y_base - j * 18)
            if 0 <= y < H:
                alpha = max(0, 1.0 - j * 0.12)
                c = tuple(int(v * alpha) for v in color)
                ch = random.choice(chars)
                draw.text((x, y), ch, fill=c, font=FONT_MONO_XS)

def draw_particles(draw, frame, cx, cy, count=60, radius=200, color=CYAN):
    """Draw expanding particle burst."""
    random.seed(frame // 3)
    for i in range(count):
        angle = random.uniform(0, 2 * math.pi)
        dist = random.uniform(0, radius) * ease_out((frame % 30) / 30.0)
        x = cx + math.cos(angle) * dist
        y = cy + math.sin(angle) * dist
        size = random.randint(1, 3)
        alpha = max(0, 1.0 - dist / max(radius, 1))
        c = tuple(int(v * alpha) for v in color)
        draw.ellipse([x - size, y - size, x + size, y + size], fill=c)

def draw_text_centered(draw, y, text, font, color, shadow=True):
    """Draw centered text with optional shadow."""
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = (W - tw) // 2
    if shadow:
        draw.text((x + 2, y + 2), text, fill=(0, 0, 0), font=font)
    draw.text((x, y), text, fill=color, font=font)
    return tw

def draw_typed_text(draw, x, y, text, font, color, progress):
    """Draw text with typewriter effect."""
    visible = text[:int(len(text) * progress)]
    draw.text((x, y), visible, fill=color, font=font)
    # Cursor blink
    if progress < 1.0:
        bbox = draw.textbbox((0, 0), visible, font=font)
        cursor_x = x + bbox[2] - bbox[0]
        if int(progress * 20) % 2 == 0:
            draw.rectangle([cursor_x + 2, y, cursor_x + 14, y + bbox[3] - bbox[1]], fill=color)

def draw_box(draw, x, y, w, h, color, thickness=2):
    """Draw a rectangular border."""
    for t in range(thickness):
        draw.rectangle([x + t, y + t, x + w - t, y + h - t], outline=color)

def draw_progress_bar(draw, x, y, w, h, progress, color=CYAN):
    """Draw a progress bar."""
    draw.rectangle([x, y, x + w, y + h], outline=DIM)
    filled = int(w * min(1, progress))
    if filled > 0:
        draw.rectangle([x, y, x + filled, y + h], fill=color)


# ─── Act Renderers ───────────────────────────────────────────────────────────

def render_act1(frame, total_frames):
    """Act 1: The Problem (0-12s) — Dead artifacts, static files."""
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f = frame  # frame within act
    t = f / total_frames  # normalized time in act

    # Subtle dark grid background
    grid_color = (18, 18, 25)
    for gx in range(0, W, 60):
        draw.line([(gx, 0), (gx, H)], fill=grid_color, width=1)
    for gy in range(0, H, 60):
        draw.line([(0, gy), (W, gy)], fill=grid_color, width=1)

    # Phase 1 (0-3s): "Every AI code tool..." types in
    if f < 90:
        prog = ease_out(f / 60.0)
        line = "Every AI code tool generates"
        draw_typed_text(draw, 200, 300, line, FONT_SANS_LG, DIM, prog)
        if f > 30:
            prog2 = ease_out((f - 30) / 50.0)
            draw_typed_text(draw, 200, 380, "dead artifacts.", FONT_SANS_XL, RED, prog2)

    # Phase 2 (3-7s): Stack of dead things
    if 90 <= f < 210:
        pf = (f - 90) / 120.0
        dead_items = [
            ("static files", 0.0),
            ("demo apps that don't work", 0.15),
            ("no database", 0.30),
            ("no backend", 0.45),
            ("no deployment", 0.60),
        ]
        for i, (label, delay) in enumerate(dead_items):
            item_prog = ease_out((pf - delay) * 3)
            if item_prog > 0:
                y_pos = 240 + i * 55
                x_off = int((1 - item_prog) * 100)
                # Strike-through red X
                draw.text((180 + x_off, y_pos), "✗", fill=RED, font=FONT_MONO)
                c = color_lerp(BG, DIM, item_prog)
                draw.text((220 + x_off, y_pos), label, fill=c, font=FONT_MONO)

    # Phase 3 (7-12s): The punchline
    if f >= 210:
        pf = ease_out((f - 210) / 40.0)
        # Flicker effect
        show = True
        if f < 230 and (f % 4) < 2:
            show = (f % 6) > 1
        if show:
            line = '"Your app is a corpse'
            line2 = 'with nice CSS."'
            alpha = pf
            c = color_lerp(BG, WHITE, alpha)
            draw_text_centered(draw, 400, line, FONT_SANS_XL, c)
            draw_text_centered(draw, 490, line2, FONT_SANS_XL, c)

    # Glitch transition at end
    if f > total_frames - 15:
        intensity = (f - (total_frames - 15)) / 15.0
        img = apply_glitch(img, intensity * 2)

    return img


def render_act2(frame, total_frames):
    """Act 2: The Kernel (12-25s) — OS booting inside a tab."""
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f = frame
    t = f / total_frames

    # Matrix rain background (fades in)
    rain_alpha = min(1, f / 60.0)
    if rain_alpha > 0:
        rain_color = tuple(int(v * rain_alpha * 0.4) for v in CYAN)
        draw_matrix_rain(draw, f, density=50, color=rain_color)

    # Phase 1 (0-3s): "30KB WASM micro-kernel boots"
    if f < 90:
        prog = ease_out(f / 45.0)
        # Kernel size counter
        kb = int(lerp(0, 30, prog))
        draw_text_centered(draw, 200, f"{kb}KB", FONT_SANS_XL, CYAN)
        if f > 20:
            p2 = ease_out((f - 20) / 40.0)
            draw_text_centered(draw, 290, "WASM micro-kernel", FONT_SANS_LG, color_lerp(BG, WHITE, p2))
            if f > 45:
                draw_text_centered(draw, 360, "booting inside your browser tab", FONT_SANS, color_lerp(BG, DIM, ease_out((f-45)/30.0)))

    # Phase 2 (3-9s): Architecture stack appearing
    if 90 <= f < 270:
        pf = (f - 90) / 180.0

        modules = [
            ("AtuaFS", "OPFS filesystem", CYAN, 0.0),
            ("AtuaProc", "SharedArrayBuffer + Atomics", CYAN, 0.12),
            ("AtuaBuild", "Rolldown-WASM bundler", CYAN, 0.24),
            ("AtuaPkg", "wa-sqlite + FTS5", CYAN, 0.36),
            ("AtuaNet", "ServiceWorker HTTP", CYAN, 0.48),
        ]

        # Draw the stack as a terminal-style boot sequence
        for i, (name, desc, color, delay) in enumerate(modules):
            mp = ease_out((pf - delay) * 3.5)
            if mp > 0:
                y_pos = 200 + i * 80
                # Boot line style
                prefix_c = color_lerp(BG, GREEN, mp)
                draw.text((200, y_pos), "[OK]", fill=prefix_c, font=FONT_MONO_SM)
                name_c = color_lerp(BG, color, mp)
                draw.text((300, y_pos), name, fill=name_c, font=FONT_MONO)
                desc_c = color_lerp(BG, DIM, mp)
                draw.text((560, y_pos), f"// {desc}", fill=desc_c, font=FONT_MONO_SM)

                # Progress bar for each
                bar_prog = min(1, (pf - delay) * 4)
                draw_progress_bar(draw, 200, y_pos + 42, 700, 6, bar_prog, color_lerp(BG, color, mp))

        # Particle burst when stack completes
        if pf > 0.7:
            draw_particles(draw, f, W // 2, H // 2 + 50, count=40, radius=int(300 * (pf - 0.7) / 0.3), color=CYAN)

    # Phase 3 (9-13s): Code snippets
    if f >= 270:
        pf = ease_out((f - 270) / 60.0)
        code_lines = [
            'const kernel = await AtuaKernel.boot();',
            'const fs = kernel.getFilesystem();  // OPFS',
            'const db = kernel.spawn("wa-sqlite");',
            'await db.exec("CREATE TABLE IF NOT EXISTS",',
            '  "agents(id, name, state)");',
            'kernel.net.intercept("/*", honoApp);',
        ]
        for i, line in enumerate(code_lines):
            lp = ease_out((pf - i * 0.1) * 4)
            if lp > 0:
                y_pos = 250 + i * 38
                visible_chars = int(len(line) * lp)
                visible = line[:visible_chars]
                # Syntax coloring (simplified)
                c = CYAN if any(kw in line for kw in ['const', 'await', 'async']) else DIM
                draw.text((250, y_pos), visible, fill=color_lerp(BG, c, lp), font=FONT_MONO_SM)

    # Glitch at transition
    if f > total_frames - 15:
        intensity = (f - (total_frames - 15)) / 15.0
        img = apply_glitch(img, intensity * 2)

    return img


def render_act3(frame, total_frames):
    """Act 3: Apps That Think (25-42s) — Embedded agent runtime."""
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f = frame
    t = f / total_frames

    # Phase 1 (0-4s): "Apps That Think" title
    if f < 120:
        prog = ease_out(f / 40.0)
        # Title with amber glow
        draw_text_centered(draw, 300, "Apps That Think", FONT_SANS_XL, color_lerp(BG, AMBER, prog))
        if f > 50:
            p2 = ease_out((f - 50) / 40.0)
            draw_text_centered(draw, 400, "not just apps that run", FONT_SANS, color_lerp(BG, DIM, p2))

        # Particle burst
        if f > 30:
            draw_particles(draw, f, W // 2, 340, count=50, radius=int(200 * ease_out((f-30)/60.0)), color=AMBER)

    # Phase 2 (4-9s): NanoClaw agent visualization
    if 120 <= f < 270:
        pf = (f - 120) / 150.0

        # Central agent "brain" node
        cx, cy = W // 2, H // 2
        pulse = 0.8 + 0.2 * math.sin(f * 0.15)
        r = int(60 * pulse)
        # Glow
        for gr in range(r + 20, r, -2):
            alpha = max(0, 0.15 * (1 - (gr - r) / 20))
            gc = tuple(int(v * alpha) for v in AMBER)
            draw.ellipse([cx - gr, cy - gr, cx + gr, cy + gr], fill=gc)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=AMBER, width=2)
        draw_text_centered(draw, cy - 14, "NanoClaw", FONT_MONO_SM, AMBER)

        # Observe-Decide-Act loop orbiting
        loop_labels = [
            ("OBSERVE", 0),
            ("DECIDE", 2 * math.pi / 3),
            ("ACT", 4 * math.pi / 3),
        ]
        orbit_r = 200
        for label, base_angle in loop_labels:
            angle = base_angle + f * 0.03
            lx = cx + math.cos(angle) * orbit_r
            ly = cy + math.sin(angle) * orbit_r
            lp = ease_out((pf - 0.1) * 3)
            if lp > 0:
                nc = color_lerp(BG, CYAN, lp)
                # Connection line
                draw.line([(cx, cy), (int(lx), int(ly))], fill=color_lerp(BG, DIM, lp * 0.5), width=1)
                # Node
                draw.ellipse([lx - 30, ly - 20, lx + 30, ly + 20], outline=nc, width=2)
                bbox = draw.textbbox((0, 0), label, font=FONT_MONO_XS)
                tw = bbox[2] - bbox[0]
                draw.text((lx - tw // 2, ly - 8), label, fill=nc, font=FONT_MONO_XS)

        # Description text
        if pf > 0.3:
            tp = ease_out((pf - 0.3) * 3)
            draw.text((100, 780), "~500 LOC TypeScript on txiki.js", fill=color_lerp(BG, DIM, tp), font=FONT_MONO_SM)

        # Agent capabilities appearing
        if pf > 0.5:
            caps = [
                "watches usage patterns",
                "suggests improvements",
                "fixes bugs proactively",
                "multi-agent negotiation",
            ]
            for i, cap in enumerate(caps):
                cp = ease_out((pf - 0.5 - i * 0.08) * 4)
                if cp > 0:
                    y_pos = 180 + i * 40
                    draw.text((1100, y_pos), f"→ {cap}", fill=color_lerp(BG, AMBER, cp), font=FONT_SANS_SM)

    # Phase 3 (9-14s): "Your app doesn't just run. It thinks."
    if f >= 270:
        pf = ease_out((f - 270) / 50.0)
        # Fade previous elements
        if pf > 0.3:
            tp = ease_out((pf - 0.3) * 2)
            draw_text_centered(draw, 380, "Your app doesn't just run.", FONT_SANS_LG, color_lerp(BG, WHITE, tp))
        if pf > 0.6:
            tp = ease_out((pf - 0.6) * 3)
            draw_text_centered(draw, 470, "It thinks.", FONT_SANS_XL, color_lerp(BG, AMBER, tp))
            # Particle emphasis
            draw_particles(draw, f, W // 2, 510, count=30, radius=int(150 * tp), color=AMBER)

    # Glitch at transition
    if f > total_frames - 15:
        intensity = (f - (total_frames - 15)) / 15.0
        img = apply_glitch(img, intensity * 2)

    return img


def render_act4(frame, total_frames):
    """Act 4: The Surfaces (42-52s) — Three doors."""
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f = frame
    t = f / total_frames

    # Subtle grid
    for gx in range(0, W, 80):
        draw.line([(gx, 0), (gx, H)], fill=(15, 15, 22), width=1)
    for gy in range(0, H, 80):
        draw.line([(0, gy), (W, gy)], fill=(15, 15, 22), width=1)

    # Title
    if f < 60:
        tp = ease_out(f / 30.0)
        draw_text_centered(draw, 100, "Three Surfaces. One Kernel.", FONT_SANS_LG, color_lerp(BG, WHITE, tp))

    # Three panels appearing sequentially
    surfaces = [
        {
            "name": "build.atua.dev",
            "subtitle": "Canvas-First Creative IDE",
            "details": ["Floating FAB interface", "Satellite agent bubbles", "Visual-first development"],
            "color": CYAN,
            "delay": 0.0,
            "x": 80,
        },
        {
            "name": "ide.atua.dev",
            "subtitle": "Professional Classic IDE",
            "details": ["CodeMirror 6 editor", "LSP integration", "Full terminal access"],
            "color": GREEN,
            "delay": 0.25,
            "x": 660,
        },
        {
            "name": "agent.atua.dev",
            "subtitle": "Headless MCP Surface",
            "details": ["No human UI", "Pure machine interface", "External agent gateway"],
            "color": AMBER,
            "delay": 0.50,
            "x": 1240,
        },
    ]

    pf = t  # normalized progress through act
    for surf in surfaces:
        sp = ease_out((pf - surf["delay"]) * 3)
        if sp > 0:
            x = surf["x"]
            y_base = int(lerp(H, 220, sp))

            # Panel box
            box_color = color_lerp(BG, surf["color"], sp * 0.6)
            draw_box(draw, x, y_base, 560, 500, box_color, 2)

            # Inner glow line at top
            glow_c = color_lerp(BG, surf["color"], sp)
            draw.rectangle([x + 2, y_base + 2, x + 558, y_base + 6], fill=glow_c)

            # Name
            draw.text((x + 20, y_base + 25), surf["name"], fill=color_lerp(BG, surf["color"], sp), font=FONT_MONO)

            # Subtitle
            draw.text((x + 20, y_base + 75), surf["subtitle"], fill=color_lerp(BG, WHITE, sp * 0.8), font=FONT_SANS_SM)

            # Details
            for i, detail in enumerate(surf["details"]):
                dp = ease_out((sp - 0.3 - i * 0.1) * 4)
                if dp > 0:
                    draw.text((x + 30, y_base + 130 + i * 35), f"› {detail}",
                              fill=color_lerp(BG, DIM, dp), font=FONT_MONO_SM)

            # Simulated UI sketch inside panel
            ui_y = y_base + 260
            ui_alpha = max(0, sp - 0.5) * 2
            if ui_alpha > 0:
                uc = color_lerp(BG, surf["color"], ui_alpha * 0.3)
                # Simple wireframe
                draw.rectangle([x + 20, ui_y, x + 540, ui_y + 180], outline=uc)
                if "Canvas" in surf["subtitle"]:
                    # Floating circles for FAB
                    for ci in range(5):
                        ccx = x + 100 + ci * 90
                        ccy = ui_y + 90 + int(15 * math.sin(f * 0.1 + ci))
                        draw.ellipse([ccx - 15, ccy - 15, ccx + 15, ccy + 15], outline=uc, width=2)
                elif "Classic" in surf["subtitle"]:
                    # Code lines
                    for li in range(6):
                        lw = random.Random(li + 42).randint(80, 350)
                        draw.rectangle([x + 40, ui_y + 20 + li * 25, x + 40 + lw, ui_y + 30 + li * 25], fill=uc)
                else:
                    # Data flow arrows
                    for ai in range(4):
                        ay = ui_y + 30 + ai * 38
                        draw.text((x + 40, ay), f">> pipe_{ai}", fill=uc, font=FONT_MONO_XS)
                        draw.line([(x + 200, ay + 10), (x + 500, ay + 10)], fill=uc, width=1)

    # "Three doors into the same kernel"
    if t > 0.75:
        fp = ease_out((t - 0.75) * 4)
        draw_text_centered(draw, 800, "Three doors into the same kernel.", FONT_SANS, color_lerp(BG, DIM, fp))

    # Glitch at end
    if f > total_frames - 15:
        intensity = (f - (total_frames - 15)) / 15.0
        img = apply_glitch(img, intensity * 1.5)

    return img


def render_act5(frame, total_frames):
    """Act 5: The Line (52-60s) — Final manifesto statement."""
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f = frame
    t = f / total_frames

    # Convergence particles from edges
    if f < 60:
        n_particles = min(f * 3, 150)
        random.seed(0)
        for i in range(n_particles):
            prog = ease_out(f / 60.0)
            sx = random.randint(0, W)
            sy = random.randint(0, H)
            ex, ey = W // 2, H // 2
            px = lerp(sx, ex, prog)
            py = lerp(sy, ey, prog)
            c = CYAN if random.random() > 0.4 else AMBER
            alpha = min(1, prog * 1.5)
            pc = tuple(int(v * alpha * 0.6) for v in c)
            size = random.randint(1, 3)
            draw.ellipse([px - size, py - size, px + size, py + size], fill=pc)

    # Lines appearing one by one
    lines = [
        ("The browser is the computer.", CYAN, 0.05),
        ("The app is alive.", GREEN, 0.25),
        ("The agent is embedded.", AMBER, 0.45),
    ]

    base_y = 300
    for i, (text, color, delay) in enumerate(lines):
        lp = ease_out((t - delay) * 4)
        if lp > 0:
            y = base_y + i * 90
            c = color_lerp(BG, color, lp)
            draw_text_centered(draw, y, text, FONT_SANS_LG, c)

    # "Welcome to Atua." — the big finish
    if t > 0.65:
        wp = ease_out((t - 0.65) * 3)
        # Glow effect
        draw_text_centered(draw, 620, "Welcome to Atua.", FONT_SANS_XL, color_lerp(BG, WHITE, wp))

        # Particle burst from center
        if wp > 0.3:
            draw_particles(draw, f, W // 2, 660, count=80, radius=int(400 * (wp - 0.3) / 0.7), color=CYAN)

    # URL at bottom
    if t > 0.8:
        up = ease_out((t - 0.8) * 5)
        draw_text_centered(draw, 820, "atua.dev", FONT_MONO, color_lerp(BG, CYAN, up))

    # Fade to near-black at very end (last 0.5s)
    if t > 0.93:
        fade = (t - 0.93) / 0.07
        arr = np.array(img, dtype=np.float32)
        arr *= (1 - fade)
        img = Image.fromarray(arr.astype(np.uint8))
        return img  # Skip other post-processing

    return img


# ─── Main Render Pipeline ───────────────────────────────────────────────────

def main():
    # Act timing (in seconds)
    acts = [
        (0, 12, render_act1),     # The Problem
        (12, 25, render_act2),    # The Kernel
        (25, 42, render_act3),    # Apps That Think
        (42, 52, render_act4),    # The Surfaces
        (52, 60, render_act5),    # The Line
    ]

    total_duration = 60  # seconds
    total_frames = total_duration * FPS

    # Setup
    if os.path.exists(FRAMES_DIR):
        shutil.rmtree(FRAMES_DIR)
    os.makedirs(FRAMES_DIR)

    # Generate audio
    print("Generating audio...")
    generate_audio(total_duration)

    # Render frames
    print(f"Rendering {total_frames} frames...")
    for frame_num in range(total_frames):
        # Determine which act we're in
        current_time = frame_num / FPS

        img = None
        for act_start, act_end, renderer in acts:
            if act_start <= current_time < act_end:
                act_frame = int((current_time - act_start) * FPS)
                act_total = int((act_end - act_start) * FPS)
                img = renderer(act_frame, act_total)
                break

        if img is None:
            img = Image.new("RGB", (W, H), BG)

        # Global post-processing
        img = apply_scanlines(img, opacity=0.10)
        img = apply_vignette(img, strength=0.35)

        # Subtle film grain
        arr = np.array(img, dtype=np.float32)
        noise = np.random.randn(H, W, 3) * 3
        arr = np.clip(arr + noise, 0, 255)
        img = Image.fromarray(arr.astype(np.uint8))

        # Save frame
        frame_path = os.path.join(FRAMES_DIR, f"frame_{frame_num:05d}.png")
        img.save(frame_path, optimize=False)

        if frame_num % 30 == 0:
            print(f"  Frame {frame_num}/{total_frames} ({current_time:.1f}s)")

    print("Encoding video with ffmpeg...")

    # Encode with ffmpeg
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", os.path.join(FRAMES_DIR, "frame_%05d.png"),
        "-i", AUDIO_PATH,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        OUTPUT_PATH,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"ffmpeg error:\n{result.stderr}")
        raise RuntimeError("ffmpeg encoding failed")

    print(f"\nVideo written: {OUTPUT_PATH}")

    # Cleanup frames
    shutil.rmtree(FRAMES_DIR)
    os.remove(AUDIO_PATH)
    print("Temp files cleaned up. Done!")


if __name__ == "__main__":
    main()
