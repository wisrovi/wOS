#!/usr/bin/env python3
"""Generate modern animated splash.gif and startup.wav chime for wOS."""
import math
import struct
import wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

STATIC_DIR = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS/python/wos_runtime/static")


def build_startup_chime(out_path: Path) -> None:
    sr = 44100
    dur = 1.45
    n_samples = int(sr * dur)
    # Warm Cmaj9 add6 chord arpeggio (C5, E5, G5, B5, D6)
    notes = [(523.25, 0.00), (659.25, 0.08), (783.99, 0.16), (987.77, 0.24), (1174.66, 0.34)]
    samples = []
    for i in range(n_samples):
        t = i / sr
        val = 0.0
        for freq, start in notes:
            if t >= start:
                dt = t - start
                env = math.exp(-dt * 2.8) * min(1.0, dt / 0.015)
                val += 0.14 * env * (math.sin(2 * math.pi * freq * dt) + 0.25 * math.sin(4 * math.pi * freq * dt))
        val = max(-0.95, min(0.95, val))
        samples.append(int(val * 32767))

    with wave.open(str(out_path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack("<" + "h" * len(samples), *samples))


def build_splash_gif(out_path: Path) -> None:
    W, H = 480, 270
    frames = []
    n_frames = 36
    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 12)
    except Exception:
        font_lg = ImageFont.load_default()
        font_sm = ImageFont.load_default()

    for idx in range(n_frames):
        p = idx / (n_frames - 1)
        img = Image.new("RGB", (W, H), (9, 14, 28))
        draw = ImageDraw.Draw(img)

        # Subtle radial glow ring
        pulse = 0.5 + 0.5 * math.sin(p * 2 * math.pi)
        r_ring = int(42 + 4 * pulse)
        cx, cy = W // 2, 92
        draw.rounded_rectangle([cx - 38, cy - 38, cx + 38, cy + 38], radius=18, fill=(15, 23, 42), outline=(56, 189, 248), width=3)
        draw.ellipse([cx - r_ring, cy - r_ring, cx + r_ring, cy + r_ring], outline=(30, 58, 138), width=1)
        # Geometric W mark
        pts = [(cx - 22, cy - 12), (cx - 11, cy + 14), (cx, cy - 6), (cx + 11, cy + 14), (cx + 22, cy - 12)]
        draw.line(pts, fill=(16, 185, 129), width=5, joint="curve")
        draw.ellipse([cx - 3, cy - 26, cx + 3, cy - 20], fill=(56, 189, 248))

        # Title + Telemetry
        draw.text((W // 2, 152), "wOS v0.1.0", fill=(241, 245, 249), font=font_lg, anchor="mm")
        draw.text((W // 2, 180), "Rust PID 1 · musl/glibc · MCP Ready", fill=(148, 163, 184), font=font_sm, anchor="mm")

        # Smooth progress bar
        bx0, by0, bx1, by1 = 110, 210, 370, 218
        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=4, fill=(30, 41, 59))
        fill_w = max(8, int((bx1 - bx0) * p))
        draw.rounded_rectangle([bx0, by0, bx0 + fill_w, by1], radius=4, fill=(56, 189, 248))

        frames.append(img.convert("P", palette=Image.ADAPTIVE, colors=64))

    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=45,
        loop=0,
        optimize=True,
    )


if __name__ == "__main__":
    build_startup_chime(STATIC_DIR / "startup.wav")
    build_splash_gif(STATIC_DIR / "splash.gif")
    print("Generated splash.gif and startup.wav in", STATIC_DIR)
