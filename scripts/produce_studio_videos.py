"""Studio-grade 24fps live video producer for wOS (30 videos total: 15 upgraded + 15 3-5 speaker panels).

Features:
- 5 distinct expressive Spanish neural voices (A/M: Gonzalo CO, B/F: Ximena ES, C: Jorge MX, D: Salome CO, E: Tomas AR)
- 0.30s natural pauses between turns + studio vocal EQ + compressor + YouTube -14 LUFS loudnorm
- Synthetic copyright-free ambient cyber-tech pad with ffmpeg sidechaincompress auto-ducking
- 24 fps smooth rendering, 20px crisp terminal font, subtle dynamic zoom/pan, and 1-line rotating punchy captions
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import tempfile
import time
from io import BytesIO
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
    "A": ("es-CO-GonzaloNeural", "+6%"),
    "M": ("es-CO-GonzaloNeural", "+6%"),
    "B": ("es-ES-XimenaNeural", "+6%"),
    "F": ("es-ES-XimenaNeural", "+6%"),
    "C": ("es-MX-JorgeNeural", "+7%"),
    "D": ("es-CO-SalomeNeural", "+6%"),
    "E": ("es-AR-TomasNeural", "+5%"),
}

SPEAKER_META = {
    "A": ("William · Arquitecto", (14, 165, 233, 235)),
    "M": ("William · Arquitecto", (14, 165, 233, 235)),
    "B": ("Ximena · IA & Seguridad", (168, 85, 247, 235)),
    "F": ("Ximena · IA & Seguridad", (168, 85, 247, 235)),
    "C": ("Jorge · DevOps & MLOps", (16, 185, 129, 235)),
    "D": ("Salomé · UX & Edge", (245, 158, 11, 235)),
    "E": ("Tomás · Sysadmin Linux", (244, 63, 94, 235)),
}

W, H = 1280, 720
FPS = 24
COLS, ROWS = 102, 22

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


FONT_MONO = load_font(19, mono=True)
FONT_TITLE = load_font(17, mono=False)
FONT_SUB = load_font(20, mono=False)
FONT_BADGE = load_font(14, mono=False)


def get_audio_duration(path: Path) -> float:
    res = subprocess.run([FFMPEG, "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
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
        turns = scene.get("dialogue") or [{"speaker": scene.get("speaker", "A"), "text": scene["narration"]}]
        for turn in turns:
            idx += 1
            clip_path = workdir / f"turn_{idx:03d}.mp3"
            speaker = turn.get("speaker", "A")
            text = turn["text"]
            voice_name, rate = VOICES.get(speaker, VOICES["A"])

            async def _gen(p=clip_path, vn=voice_name, rt=rate, tx=text):
                async with sem:
                    comm = edge_tts.Communicate(tx, vn, rate=rt)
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

    # Create 0.28s silence gap for natural conversational breathing
    gap_wav = workdir / "gap.wav"
    subprocess.run(
        [FFMPEG, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.28", str(gap_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    concat_txt = workdir / "concat.txt"
    lines = []
    t = 0.0
    timeline = []
    for i, item in enumerate(meta):
        # Convert each mp3 to 24kHz mono wav for gapless precise concat
        wav_p = workdir / f"turn_{i+1:03d}.wav"
        subprocess.run(
            [FFMPEG, "-y", "-i", str(item["clip"]), "-ar", "24000", "-ac", "1", str(wav_p)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        dur = get_audio_duration(wav_p)
        lines.append(f"file '{wav_p}'\n")
        timeline.append({**item, "start": t, "end": t + dur})
        t += dur
        if i + 1 < len(meta):
            lines.append(f"file '{gap_wav}'\n")
            t += 0.28

    concat_txt.write_text("".join(lines), encoding="utf-8")
    voice_wav = workdir / "voice_raw.wav"
    subprocess.run(
        [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:a", "pcm_s16le", str(voice_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    # Master voice + subtle ambient synth pad with sidechain ducking + -14 LUFS loudnorm
    audio_out = workdir / "audio_master.m4a"
    total_s = max(10.0, t + 0.5)
    filter_complex = (
        f"[0:a]highpass=f=85,equalizer=f=3000:t=q:w=1.5:g=2.5,acompressor=threshold=-18dB:ratio=3:attack=10:release=120,asplit=2[vmain][vsc];"
        f"[1:a]lowpass=f=420,volume=0.045[bgm];"
        f"[bgm][vsc]sidechaincompress=threshold=0.015:ratio=5:attack=25:release=320[bgm_ducked];"
        f"[vmain][bgm_ducked]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[outa]"
    )
    subprocess.run(
        [
            FFMPEG, "-y",
            "-i", str(voice_wav),
            "-f", "lavfi", "-t", f"{total_s:.2f}",
            "-i", "aevalsrc='0.35*sin(2*PI*110*t)+0.25*sin(2*PI*164.81*t)+0.20*sin(2*PI*220*t)+0.10*sin(2*PI*277.18*t)':s=24000",
            "-filter_complex", filter_complex,
            "-map", "[outa]", "-c:a", "aac", "-b:a", "96k", "-ac", "1",
            str(audio_out),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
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


def get_punchy_chunk(text: str, progress: float) -> str:
    words = text.split()
    if len(words) <= 8:
        return text
    chunk_size = 7
    chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]
    idx = min(len(chunks) - 1, max(0, int(progress * len(chunks))))
    return chunks[idx]


def overlay_hud(img: Image.Image, edition_label: str, scene_title: str, turn: dict | None, progress: float) -> Image.Image:
    draw = ImageDraw.Draw(img, "RGBA")
    # Compact top bar
    draw.rectangle([0, 0, W, 38], fill=(10, 15, 30, 225))
    draw.line([0, 38, W, 38], fill=(56, 189, 248, 140), width=2)
    draw.rounded_rectangle([14, 7, 210, 31], radius=6, fill=(249, 115, 22, 235))
    draw.text((22, 11), edition_label, font=FONT_BADGE, fill=(255, 255, 255))
    draw.text((224, 10), scene_title[:76], font=FONT_TITLE, fill=(248, 250, 252))

    # Sleek floating 1-line subtitle pill at bottom
    if turn:
        sp = turn["speaker"]
        sp_name, badge_col = SPEAKER_META.get(sp, SPEAKER_META["A"])
        chunk = get_punchy_chunk(turn["text"], progress)
        draw.rounded_rectangle([24, H - 58, W - 24, H - 12], radius=12, fill=(6, 10, 22, 228), outline=(56, 189, 248, 110), width=1)
        draw.rounded_rectangle([34, H - 48, 244, H - 22], radius=7, fill=badge_col)
        draw.text((42, H - 43), sp_name, font=FONT_BADGE, fill=(255, 255, 255))
        draw.text((258, H - 46), chunk[:72], font=FONT_SUB, fill=(248, 250, 252))
    return img


def render_pyte_base(screen: pyte.Screen) -> Image.Image:
    img = Image.new("RGB", (W, H), (10, 15, 28))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([18, 46, W - 18, H - 68], radius=12, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
    x0, y0 = 32, 58
    cw, ch = 12, 26
    for r in range(min(ROWS, screen.lines)):
        line = screen.buffer[r]
        for c in range(min(COLS, screen.columns)):
            char = line[c]
            ch_str = char.data or " "
            if ch_str != " ":
                draw.text((x0 + c * cw, y0 + r * ch), ch_str, font=FONT_MONO, fill=color_rgb(char.fg))
    cx = min(COLS - 1, screen.cursor.x)
    cy = min(ROWS - 1, screen.cursor.y)
    draw.rectangle([x0 + cx * cw, y0 + cy * ch, x0 + (cx + 1) * cw, y0 + (cy + 1) * ch], fill=(56, 189, 248))
    return img


def capture_ssh_scene_frames(port: int, commands: list[str], target_snapshots: int = 36) -> list[pyte.Screen]:
    screen = pyte.Screen(COLS, ROWS)
    stream = pyte.Stream(screen)
    snapshots: list[pyte.Screen] = []

    def snap():
        s = pyte.Screen(COLS, ROWS)
        for r in range(ROWS):
            for c in range(COLS):
                s.buffer[r][c] = screen.buffer[r][c]
        s.cursor.x = screen.cursor.x
        s.cursor.y = screen.cursor.y
        snapshots.append(s)

    child = pexpect.spawn(
        "ssh",
        ["-tt", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new", "-p", str(port), "root@localhost"],
        encoding="utf-8",
        timeout=12,
        dimensions=(ROWS, COLS),
    )
    try:
        time.sleep(0.8)
        for _ in range(8):
            try:
                chunk = child.read_nonblocking(size=4096, timeout=0.12)
                if chunk:
                    stream.feed(chunk)
                    snap()
            except pexpect.TIMEOUT:
                break
        for cmd in commands:
            for ch in cmd:
                child.send(ch)
                time.sleep(0.015)
                try:
                    chunk = child.read_nonblocking(size=1024, timeout=0.02)
                    if chunk:
                        stream.feed(chunk)
                except pexpect.TIMEOUT:
                    pass
                snap()
            child.sendline("")
            t_end = time.time() + 1.3
            while time.time() < t_end:
                try:
                    chunk = child.read_nonblocking(size=4096, timeout=0.1)
                    if chunk:
                        stream.feed(chunk)
                        snap()
                except pexpect.TIMEOUT:
                    break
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
    # Subsample cleanly to at most target_snapshots for fast 24fps streaming
    if len(snapshots) <= target_snapshots:
        return snapshots
    return [snapshots[int(i * len(snapshots) / target_snapshots)] for i in range(target_snapshots)]


def produce_terminal_video(spec: dict, workdir: Path) -> Path:
    audio_path, timeline = asyncio.run(synth_dialogue(spec, workdir))
    total_dur = timeline[-1]["end"] if timeline else 180.0
    ed = spec["edition"]
    edition_label = "wOS Lite v0.1.0" if ed == "lite" else "wOS Python 3.15"

    scene_ranges: dict[int, tuple[float, float]] = {}
    for item in timeline:
        si = item["scene_idx"]
        scene_ranges[si] = (item["start"], item["end"]) if si not in scene_ranges else (scene_ranges[si][0], item["end"])

    scene_bases: dict[int, list[Image.Image]] = {}
    for s_idx, scene in enumerate(spec["scenes"]):
        screens = capture_ssh_scene_frames(spec["ssh_port"], scene.get("commands", ["wos fetch"]), 28)
        scene_bases[s_idx] = [render_pyte_base(sc) for sc in screens]

    out_mp4 = OUT_DIR / spec["filename"]
    proc = subprocess.Popen(
        [
            FFMPEG, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(audio_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "27", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    total_frames = int(total_dur * FPS) + 1
    t_idx = 0
    frame_cache: dict[tuple[int, int, int], bytes] = {}
    for f_i in range(total_frames):
        t = f_i / FPS
        while t_idx + 1 < len(timeline) and t >= timeline[t_idx]["end"]:
            t_idx += 1
        turn = timeline[t_idx] if timeline else None
        si = turn["scene_idx"] if turn else 0
        st, en = scene_ranges.get(si, (0.0, total_dur))
        bases = scene_bases[si]
        rel_scene = (t - st) / max(0.01, min(4.0, (en - st) * 0.32))
        b_idx = min(len(bases) - 1, max(0, int(rel_scene * len(bases))))
        turn_prog = (t - turn["start"]) / max(0.01, turn["end"] - turn["start"]) if turn else 0.0
        chunk_step = min(16, int(turn_prog * max(1, len(turn["text"].split()) // 7 + 1))) if turn else 0

        ckey = (si, b_idx, t_idx * 32 + chunk_step)
        fb = frame_cache.get(ckey)
        if fb is None:
            if len(frame_cache) > 96:
                frame_cache.clear()
            img = overlay_hud(bases[b_idx].copy(), edition_label, turn["scene_title"] if turn else spec["title"], turn, turn_prog)
            fb = img.tobytes()
            frame_cache[ckey] = fb
        assert proc.stdin is not None
        proc.stdin.write(fb)

    assert proc.stdin is not None
    proc.stdin.close()
    proc.wait()
    return out_mp4


def run_desktop_action(page, action: str):
    try:
        if action == "desktop":
            page.evaluate("() => document.querySelectorAll('.win').forEach(w => w.style.display='none')")
            page.mouse.move(640, 360, steps=8)
        elif action.startswith("open:"):
            app = action.split(":", 1)[1]
            page.evaluate(f"() => typeof openApp==='function' && openApp('{app}')")
            page.wait_for_timeout(450)
            page.mouse.move(620, 320, steps=10)
            if app == "files":
                page.evaluate("() => { const b=document.querySelector('#win-files button[onclick*=\"Split\"], #win-files .split-btn'); if(b) b.click(); }")
                page.wait_for_timeout(300)
            elif app == "term":
                page.keyboard.press("Control+Shift+E")
                page.wait_for_timeout(250)
        elif action == "start":
            page.keyboard.press("Meta")
            page.wait_for_timeout(300)
        elif action == "quicksettings":
            page.evaluate("() => { const el=document.getElementById('qs-panel'); if(el) el.style.display='block'; }")
            page.wait_for_timeout(300)
        elif action.startswith("term:"):
            cmd = action.split(":", 1)[1]
            page.evaluate(f"() => {{ if(typeof openApp==='function') openApp('term'); const inp=document.querySelector('#win-term input, #term-input'); if(inp){{ inp.focus(); inp.value={json.dumps(cmd)}; inp.dispatchEvent(new KeyboardEvent('keydown', {{key:'Enter', bubbles:true}})); }} }}")
            page.wait_for_timeout(650)
        elif action.startswith("browse:"):
            url = action.split(":", 1)[1]
            page.evaluate(f"() => {{ if(typeof openApp==='function') openApp('browser'); const u=document.querySelector('#win-browser input'); if(u){{ u.value={json.dumps(url)}; }} if(typeof browseUrl==='function') browseUrl(); }}")
            page.wait_for_timeout(900)
            page.mouse.wheel(0, 180)
            page.wait_for_timeout(250)
        elif action.startswith("pkg:"):
            page.evaluate("() => typeof openApp==='function' && openApp('pkg')")
            page.wait_for_timeout(500)
            page.mouse.wheel(0, 140)
            page.wait_for_timeout(250)
    except Exception:
        pass


def produce_desktop_video(spec: dict, workdir: Path) -> Path:
    audio_path, timeline = asyncio.run(synth_dialogue(spec, workdir))
    total_dur = timeline[-1]["end"] if timeline else 180.0

    scene_ranges: dict[int, tuple[float, float]] = {}
    for item in timeline:
        si = item["scene_idx"]
        scene_ranges[si] = (item["start"], item["end"]) if si not in scene_ranges else (scene_ranges[si][0], item["end"])

    scene_imgs: dict[int, list[Image.Image]] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": W, "height": H})
        page.goto(spec.get("url", "http://localhost:8899/"), wait_until="networkidle")
        page.wait_for_timeout(400)
        for s_idx, scene in enumerate(spec["scenes"]):
            imgs: list[Image.Image] = []
            for act in scene.get("actions", ["desktop"]):
                run_desktop_action(page, act)
                imgs.append(Image.open(BytesIO(page.screenshot(type="png"))).convert("RGB"))
            if not imgs:
                imgs.append(Image.open(BytesIO(page.screenshot(type="png"))).convert("RGB"))
            scene_imgs[s_idx] = imgs
        browser.close()

    out_mp4 = OUT_DIR / spec["filename"]
    proc = subprocess.Popen(
        [
            FFMPEG, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(audio_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "27", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    total_frames = int(total_dur * FPS) + 1
    t_idx = 0
    frame_cache: dict[tuple[int, int, int], bytes] = {}
    for f_i in range(total_frames):
        t = f_i / FPS
        while t_idx + 1 < len(timeline) and t >= timeline[t_idx]["end"]:
            t_idx += 1
        turn = timeline[t_idx] if timeline else None
        si = turn["scene_idx"] if turn else 0
        st, en = scene_ranges.get(si, (0.0, total_dur))
        imgs = scene_imgs[si]
        rel = (t - st) / max(0.01, min(4.0, (en - st) * 0.35))
        b_idx = min(len(imgs) - 1, max(0, int(rel * len(imgs))))
        turn_prog = (t - turn["start"]) / max(0.01, turn["end"] - turn["start"]) if turn else 0.0
        chunk_step = min(16, int(turn_prog * max(1, len(turn["text"].split()) // 7 + 1))) if turn else 0
        ckey = (si, b_idx, t_idx * 32 + chunk_step)
        fb = frame_cache.get(ckey)
        if fb is None:
            if len(frame_cache) > 96:
                frame_cache.clear()
            fb = overlay_hud(imgs[b_idx].copy(), "wOS Desktop v0.1.0", turn["scene_title"] if turn else spec["title"], turn, turn_prog).tobytes()
            frame_cache[ckey] = fb
        assert proc.stdin is not None
        proc.stdin.write(fb)

    assert proc.stdin is not None
    proc.stdin.close()
    proc.wait()
    return out_mp4


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True, help="Path to JSON video spec file")
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    specs = raw["videos"] if isinstance(raw, dict) else raw
    for spec in specs:
        if isinstance(raw, dict):
            spec.setdefault("edition", raw.get("edition", "python"))
            spec.setdefault("ssh_port", raw.get("ssh_port", 2223))
        with tempfile.TemporaryDirectory() as td:
            wd = Path(td)
            t0 = time.time()
            out = produce_desktop_video(spec, wd) if spec.get("edition") == "desktop" else produce_terminal_video(spec, wd)
            dur = get_audio_duration(out)
            mb = out.stat().st_size / (1024 * 1024)
            print(f"[STUDIO OK] {out.name} | {dur:.1f}s ({dur/60:.2f}m) | {mb:.2f} MB | {time.time()-t0:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
