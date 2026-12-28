"""Produce 15 live-recorded, narrated & conversational (>= 5 min each) marketing videos for wOS.

- Videos 01-05: wOS Lite (SSH :2224 live pexpect + pyte ANSI terminal capture)
- Videos 06-10: wOS Python 3.15 (SSH :2223 live pexpect + pyte ANSI terminal capture)
- Videos 11-15: wOS Desktop (Playwright live Google Chrome interaction on :8899)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import pexpect
import pyte
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

SCRIPTS_DIR = Path(__file__).resolve().parent
OUT_DIR = SCRIPTS_DIR.parent / "media" / "marketing"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

VOICES = {
    "M": "es-ES-AlvaroNeural",
    "F": "es-ES-ElviraNeural",
}
SPEAKER_NAMES = {
    "M": "Álvaro · Ing. Sistemas",
    "F": "Elvira · Arquitecta IA",
}

W, H = 1280, 720
FPS = 8

ANSI_COLORS = {
    "default": (226, 232, 240),
    "black": (30, 41, 59),
    "red": (248, 113, 113),
    "green": (52, 211, 153),
    "yellow": (251, 191, 36),
    "blue": (96, 165, 250),
    "magenta": (192, 132, 252),
    "cyan": (34, 211, 238),
    "white": (248, 250, 252),
    "brown": (251, 191, 36),
}


def load_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        ]
        if mono
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


FONT_MONO = load_font(15, mono=True)
FONT_TITLE = load_font(18, mono=False)
FONT_SUB = load_font(20, mono=False)
FONT_BADGE = load_font(15, mono=False)


def get_audio_duration(path: Path) -> float:
    res = subprocess.run(
        [FFMPEG, "-i", str(path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 3.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


async def synth_dialogue(spec: dict, workdir: Path) -> tuple[Path, list[dict]]:
    sem = asyncio.Semaphore(5)
    tasks = []
    meta = []
    idx = 0
    for s_idx, scene in enumerate(spec["scenes"]):
        s_title = scene.get("title") or scene.get("chapter") or f"Escena {s_idx + 1}"
        turns = scene.get("dialogue") or [{"speaker": scene.get("speaker", "M"), "text": scene["narration"]}]
        for turn in turns:
            idx += 1
            clip_path = workdir / f"turn_{idx:03d}.mp3"
            speaker = turn["speaker"]
            text = turn["text"]

            async def _gen(p=clip_path, sp=speaker, tx=text):
                async with sem:
                    comm = edge_tts.Communicate(tx, VOICES[sp], rate="+0%")
                    await comm.save(str(p))

            tasks.append(_gen())
            meta.append({
                "scene_idx": s_idx,
                "scene_title": s_title,
                "speaker": speaker,
                "text": text,
                "clip": clip_path,
            })

    await asyncio.gather(*tasks)

    # Concatenate into single WAV/MP3 with exact timestamps
    concat_txt = workdir / "concat.txt"
    lines = []
    t = 0.0
    timeline = []
    for item in meta:
        dur = get_audio_duration(item["clip"])
        lines.append(f"file '{item['clip']}'\n")
        timeline.append({
            **item,
            "start": t,
            "end": t + dur,
        })
        t += dur
    concat_txt.write_text("".join(lines), encoding="utf-8")
    audio_out = workdir / "audio_full.m4a"
    subprocess.run(
        [
            FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-c:a", "aac", "-b:a", "64k", "-ac", "1", str(audio_out),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return audio_out, timeline


def color_rgb(c: str | int | None, default=(226, 232, 240)) -> tuple[int, int, int]:
    if not c or c == "default":
        return default
    if isinstance(c, str):
        if c in ANSI_COLORS:
            return ANSI_COLORS[c]
        if len(c) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in c):
            return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
    return default


def wrap_caption(text: str, max_chars: int = 86) -> list[str]:
    words = text.split()
    lines, cur = [], []
    for w in words:
        if sum(len(x) + 1 for x in cur) + len(w) > max_chars:
            lines.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(" ".join(cur))
    return lines[:3]


def overlay_hud(img: Image.Image, edition_label: str, scene_title: str, turn: dict | None) -> Image.Image:
    draw = ImageDraw.Draw(img, "RGBA")
    # Top bar
    draw.rectangle([0, 0, W, 42], fill=(10, 15, 30, 235))
    draw.line([0, 42, W, 42], fill=(56, 189, 248, 130), width=2)
    draw.rounded_rectangle([14, 8, 196, 34], radius=6, fill=(249, 115, 22, 230))
    draw.text((24, 13), edition_label, font=FONT_BADGE, fill=(255, 255, 255))
    draw.text((212, 11), scene_title[:78], font=FONT_TITLE, fill=(248, 250, 252))

    # Bottom caption bar
    if turn:
        draw.rectangle([0, H - 108, W, H], fill=(8, 12, 24, 235))
        draw.line([0, H - 108, W, H - 108], fill=(99, 102, 241, 150), width=2)
        sp = turn["speaker"]
        badge_col = (14, 165, 233, 230) if sp == "M" else (168, 85, 247, 230)
        draw.rounded_rectangle([16, H - 98, 236, H - 72], radius=6, fill=badge_col)
        draw.text((24, H - 93), SPEAKER_NAMES[sp], font=FONT_BADGE, fill=(255, 255, 255))
        y = H - 66
        for line in wrap_caption(turn["text"]):
            draw.text((20, y), line, font=FONT_SUB, fill=(241, 245, 249))
            y += 23
    return img


def render_pyte_frame(screen: pyte.Screen, edition_label: str, scene_title: str, turn: dict | None, blink: bool) -> bytes:
    img = Image.new("RGB", (W, H), (11, 16, 28))
    draw = ImageDraw.Draw(img)
    # Terminal panel card
    draw.rounded_rectangle([16, 50, W - 16, H - 116], radius=10, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
    x0, y0 = 28, 60
    cw, ch = 9, 19
    for r in range(min(28, screen.lines)):
        line = screen.buffer[r]
        for c in range(min(134, screen.columns)):
            char = line[c]
            ch_str = char.data or " "
            if ch_str != " ":
                fg = color_rgb(char.fg)
                draw.text((x0 + c * cw, y0 + r * ch), ch_str, font=FONT_MONO, fill=fg)
    if blink:
        cx = min(133, screen.cursor.x)
        cy = min(27, screen.cursor.y)
        draw.rectangle([x0 + cx * cw, y0 + cy * ch, x0 + (cx + 1) * cw, y0 + (cy + 1) * ch], fill=(56, 189, 248))
    img = overlay_hud(img, edition_label, scene_title, turn)
    return img.tobytes()


def capture_ssh_scene_frames(port: int, commands: list[str], num_frames: int) -> list[pyte.Screen]:
    screen = pyte.Screen(134, 28)
    stream = pyte.Stream(screen)
    snapshots: list[pyte.Screen] = []

    def snap():
        s = pyte.Screen(134, 28)
        for r in range(28):
            for c in range(134):
                s.buffer[r][c] = screen.buffer[r][c]
        s.cursor.x = screen.cursor.x
        s.cursor.y = screen.cursor.y
        snapshots.append(s)

    child = pexpect.spawn(
        "ssh",
        ["-tt", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new", "-p", str(port), "root@localhost"],
        encoding="utf-8",
        timeout=12,
        dimensions=(28, 134),
    )
    try:
        time.sleep(1.0)
        for _ in range(10):
            try:
                chunk = child.read_nonblocking(size=4096, timeout=0.15)
                if chunk:
                    stream.feed(chunk)
                    snap()
            except pexpect.TIMEOUT:
                break
        for cmd in commands:
            for ch in cmd:
                child.send(ch)
                time.sleep(0.02)
                try:
                    chunk = child.read_nonblocking(size=1024, timeout=0.03)
                    if chunk:
                        stream.feed(chunk)
                except pexpect.TIMEOUT:
                    pass
                snap()
            child.sendline("")
            t_end = time.time() + 1.6
            while time.time() < t_end:
                try:
                    chunk = child.read_nonblocking(size=4096, timeout=0.12)
                    if chunk:
                        stream.feed(chunk)
                        snap()
                except pexpect.TIMEOUT:
                    snap()
                    time.sleep(0.1)
        child.sendline("exit")
    except Exception:
        pass
    finally:
        try:
            child.close(force=True)
        except Exception:
            pass

    if not snapshots:
        snap()
    # Stretch/distribute snapshots smoothly across num_frames
    out = []
    for i in range(num_frames):
        idx = min(len(snapshots) - 1, int(i * len(snapshots) / max(1, num_frames)))
        out.append(snapshots[idx])
    return out


def produce_terminal_video(spec: dict, workdir: Path) -> Path:
    audio_path, timeline = asyncio.run(synth_dialogue(spec, workdir))
    total_dur = timeline[-1]["end"] if timeline else 300.0
    edition_label = "wOS Lite v0.1.0" if spec["edition"] == "lite" else "wOS Python 3.15 v0.1.0"

    # Group timeline by scene
    scene_ranges: dict[int, tuple[float, float]] = {}
    for item in timeline:
        si = item["scene_idx"]
        if si not in scene_ranges:
            scene_ranges[si] = (item["start"], item["end"])
        else:
            scene_ranges[si] = (scene_ranges[si][0], item["end"])

    # Capture real SSH frames per scene
    scene_screens: dict[int, list[pyte.Screen]] = {}
    for s_idx, scene in enumerate(spec["scenes"]):
        st, en = scene_ranges.get(s_idx, (0.0, 5.0))
        n_frames = max(1, int((en - st) * FPS))
        scene_screens[s_idx] = capture_ssh_scene_frames(spec["ssh_port"], scene.get("commands", ["wos fetch"]), n_frames)

    out_mp4 = OUT_DIR / spec["filename"]
    proc = subprocess.Popen(
        [
            FFMPEG, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(audio_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "28", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    total_frames = int(total_dur * FPS) + 1
    t_idx = 0
    frame_cache: dict[tuple[int, int, bool], bytes] = {}
    for f_i in range(total_frames):
        t = f_i / FPS
        while t_idx + 1 < len(timeline) and t >= timeline[t_idx]["end"]:
            t_idx += 1
        turn = timeline[t_idx] if timeline else None
        si = turn["scene_idx"] if turn else 0
        st, en = scene_ranges.get(si, (0.0, total_dur))
        screens = scene_screens[si]
        rel = (t - st) / max(0.01, en - st)
        sc = screens[min(len(screens) - 1, max(0, int(rel * len(screens))))]
        blink = (f_i // 4) % 2 == 0
        ckey = (id(sc), t_idx, blink)
        frame_bytes = frame_cache.get(ckey)
        if frame_bytes is None:
            if len(frame_cache) > 64:
                frame_cache.clear()
            frame_bytes = render_pyte_frame(sc, edition_label, turn["scene_title"] if turn else spec["title"], turn, blink)
            frame_cache[ckey] = frame_bytes
        assert proc.stdin is not None
        proc.stdin.write(frame_bytes)

    assert proc.stdin is not None
    proc.stdin.close()
    proc.wait()
    return out_mp4


def run_desktop_action(page, action: str):
    try:
        if action == "desktop":
            page.evaluate("() => document.querySelectorAll('.win').forEach(w => w.style.display='none')")
        elif action.startswith("open:"):
            app = action.split(":", 1)[1]
            page.evaluate(f"() => typeof openApp==='function' && openApp('{app}')")
            page.wait_for_timeout(450)
        elif action == "start":
            page.keyboard.press("Meta")
            page.wait_for_timeout(300)
        elif action == "quicksettings":
            page.evaluate("() => { const el=document.getElementById('qs-panel'); if(el) el.style.display='block'; }")
            page.wait_for_timeout(300)
        elif action.startswith("term:"):
            cmd = action.split(":", 1)[1]
            page.evaluate(f"() => {{ if(typeof openApp==='function') openApp('term'); const inp=document.querySelector('#win-term input, #term-input'); if(inp){{ inp.value={json.dumps(cmd)}; inp.dispatchEvent(new KeyboardEvent('keydown', {{key:'Enter', bubbles:true}})); }} }}")
            page.wait_for_timeout(600)
        elif action.startswith("browse:"):
            url = action.split(":", 1)[1]
            page.evaluate(f"() => {{ if(typeof openApp==='function') openApp('browser'); const u=document.querySelector('#win-browser input'); if(u){{ u.value={json.dumps(url)}; }} if(typeof browseUrl==='function') browseUrl(); }}")
            page.wait_for_timeout(800)
        elif action.startswith("pkg:"):
            page.evaluate("() => typeof openApp==='function' && openApp('pkg')")
            page.wait_for_timeout(500)
    except Exception:
        pass


def produce_desktop_video(spec: dict, workdir: Path) -> Path:
    audio_path, timeline = asyncio.run(synth_dialogue(spec, workdir))
    total_dur = timeline[-1]["end"] if timeline else 300.0

    scene_ranges: dict[int, tuple[float, float]] = {}
    for item in timeline:
        si = item["scene_idx"]
        if si not in scene_ranges:
            scene_ranges[si] = (item["start"], item["end"])
        else:
            scene_ranges[si] = (scene_ranges[si][0], item["end"])

    scene_imgs: dict[int, list[Image.Image]] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": W, "height": H})
        page.goto(spec.get("url", "http://localhost:8899/"), wait_until="networkidle")
        page.wait_for_timeout(500)

        for s_idx, scene in enumerate(spec["scenes"]):
            imgs: list[Image.Image] = []
            for act in scene.get("actions", ["desktop"]):
                run_desktop_action(page, act)
                raw = page.screenshot(type="png")
                from io import BytesIO
                imgs.append(Image.open(BytesIO(raw)).convert("RGB"))
            if not imgs:
                raw = page.screenshot(type="png")
                from io import BytesIO
                imgs.append(Image.open(BytesIO(raw)).convert("RGB"))
            scene_imgs[s_idx] = imgs
        browser.close()

    out_mp4 = OUT_DIR / spec["filename"]
    proc = subprocess.Popen(
        [
            FFMPEG, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(audio_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "28", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    total_frames = int(total_dur * FPS) + 1
    t_idx = 0
    for f_i in range(total_frames):
        t = f_i / FPS
        while t_idx + 1 < len(timeline) and t >= timeline[t_idx]["end"]:
            t_idx += 1
        turn = timeline[t_idx] if timeline else None
        si = turn["scene_idx"] if turn else 0
        st, en = scene_ranges.get(si, (0.0, total_dur))
        imgs = scene_imgs[si]
        rel = (t - st) / max(0.01, en - st)
        base = imgs[min(len(imgs) - 1, max(0, int(rel * len(imgs))))].copy()
        framed = overlay_hud(base, "wOS Desktop v0.1.0", turn["scene_title"] if turn else spec["title"], turn)
        assert proc.stdin is not None
        proc.stdin.write(framed.tobytes())

    assert proc.stdin is not None
    proc.stdin.close()
    proc.wait()
    return out_mp4


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack", choices=["lite", "server", "desktop", "all"], default="all")
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    packs = ["lite", "server", "desktop"] if args.pack == "all" else [args.pack]
    for pack in packs:
        raw = json.loads((SCRIPTS_DIR / f"video_specs_{pack}.json").read_text(encoding="utf-8"))
        specs = raw["videos"] if isinstance(raw, dict) else raw
        for spec in specs:
            if isinstance(raw, dict):
                spec.setdefault("edition", raw.get("edition", pack))
                spec.setdefault("ssh_port", raw.get("ssh_port", 2223 if pack == "server" else 2224))
            out_target = OUT_DIR / spec["filename"]
            if args.skip_existing and out_target.exists() and get_audio_duration(out_target) >= 280.0:
                dur = get_audio_duration(out_target)
                mb = out_target.stat().st_size / (1024 * 1024)
                print(f"[SKIP] {out_target.name} | duration={dur:.1f}s ({dur/60:.2f}m) | size={mb:.2f} MB", flush=True)
                continue
            with tempfile.TemporaryDirectory() as td:
                wd = Path(td)
                t0 = time.time()
                if pack in ("lite", "server"):
                    out = produce_terminal_video(spec, wd)
                else:
                    out = produce_desktop_video(spec, wd)
                dur = get_audio_duration(out)
                mb = out.stat().st_size / (1024 * 1024)
                print(f"[OK] {out.name} | duration={dur:.1f}s ({dur/60:.2f}m) | size={mb:.2f} MB | elapsed={time.time()-t0:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
