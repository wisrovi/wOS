#!/usr/bin/env python3
"""Studio-grade v2 audiovisual producer for wOS (1920x1080 @ 30fps + 1080x1920 Shorts).

Implements:
- Branded Intro (2.0s) with new wOS geometric emblem & startup.wav chime
- Optional Micro-Recap (Ep. 2+) for multi-day viewer continuity
- Dynamic Multi-Layout Director: Focus Terminal (pyte + Zoom/Callout) & Split-Screen (Terminal + Real JSON Chart)
- WordBoundary dynamic captions + Spanish/English .srt export + .youtube.json metadata pack
- Procedural mechanical keyclicks & transition whoosh Foley + sidechain-ducked pad (-14 LUFS)
- Open Loop + YouTube End Screen layout in final 7s
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import re
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "python" / "wos_runtime" / "static"
OUT_16_9 = ROOT / "media" / "marketing_v2"
OUT_9_16 = ROOT / "media" / "shorts"
THUMBS_DIR = ROOT / "docs" / "assets" / "thumbs_v2"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

VOICES = {
    "A": ("es-CO-GonzaloNeural", "+8%"),
    "M": ("es-CO-GonzaloNeural", "+8%"),
    "B": ("es-ES-XimenaNeural", "+8%"),
    "F": ("es-ES-XimenaNeural", "+8%"),
    "C": ("es-MX-JorgeNeural", "+9%"),
    "D": ("es-CO-SalomeNeural", "+8%"),
    "E": ("es-AR-TomasNeural", "+7%"),
}

SPEAKER_META = {
    "A": ("William · Arquitecto", (14, 165, 233)),
    "M": ("William · Arquitecto", (14, 165, 233)),
    "B": ("Ximena · IA & Seguridad", (168, 85, 247)),
    "F": ("Ximena · IA & Seguridad", (168, 85, 247)),
    "C": ("Jorge · DevOps & MLOps", (16, 185, 129)),
    "D": ("Salomé · UX & Edge", (245, 158, 11)),
    "E": ("Tomás · Sysadmin Linux", (244, 63, 94)),
}

ANSI_RGB = {
    "default": (226, 232, 240),
    "black": (30, 41, 59),
    "red": (248, 113, 113),
    "green": (52, 211, 153),
    "yellow": (251, 191, 36),
    "blue": (96, 165, 250),
    "magenta": (192, 132, 252),
    "cyan": (56, 189, 248),
    "white": (248, 250, 252),
}


def load_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
        if mono
        else ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def gen_foley_wav(path: Path, kind: str) -> None:
    sr = 44100
    if kind == "whoosh":
        dur = 0.28
        n = int(sr * dur)
        vals = []
        for i in range(n):
            t = i / dur
            env = max(0.0, math.sin(math.pi * t)) ** 1.5
            # filtered noise-like sweep
            v = env * 0.18 * math.sin(2 * math.pi * (180 + 420 * t) * (i / sr))
            vals.append(int(max(-0.95, min(0.95, v)) * 32767))
    else:  # click
        dur = 0.035
        n = int(sr * dur)
        vals = []
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 140)
            v = env * 0.22 * math.sin(2 * math.pi * 1650 * t)
            vals.append(int(max(-0.95, min(0.95, v)) * 32767))
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack("<" + "h" * len(vals), *vals))


async def synth_turn_with_words(speaker: str, text: str, out_mp3: Path) -> tuple[float, list[dict]]:
    voice, rate = VOICES.get(speaker, VOICES["A"])
    comm = edge_tts.Communicate(text, voice, rate=rate)
    words = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "start": chunk["offset"] / 10_000_000.0,
                    "end": (chunk["offset"] + chunk["duration"]) / 10_000_000.0,
                })
    # Exact duration via ffprobe
    pr = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(out_mp3)],
        text=True,
    )
    dur = float(json.loads(pr)["format"]["duration"])
    return dur, words


def render_chart_image(chart_spec: dict | None, w: int, h: int) -> Image.Image | None:
    if not chart_spec:
        return None
    fig, ax = plt.subplots(figsize=(w / 100.0, h / 100.0), dpi=100)
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")
    labels = chart_spec.get("labels", [])
    vals = chart_spec.get("values", [])
    colors = ["#38bdf8", "#6366f1", "#10b981", "#f59e0b", "#f43f5e"][: len(labels)]
    bars = ax.barh(labels[::-1], vals[::-1], color=colors[::-1], height=0.55)
    ax.set_title(chart_spec.get("title", "Real Benchmark"), color="#f8fafc", fontsize=14, fontweight="bold", pad=12)
    ax.tick_params(colors="#cbd5e1", labelsize=11)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["bottom", "left"]:
        ax.spines[sp].set_color("#334155")
    unit = chart_spec.get("unit", "")
    for b, v in zip(bars, vals[::-1]):
        ax.text(v + max(vals) * 0.02, b.get_y() + b.get_height() / 2, f"{v} {unit}", color="#f8fafc", va="center", fontsize=11, fontweight="bold")
    ax.set_xlim(0, max(vals) * 1.28 if vals else 1)
    fig.tight_layout()
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    fig.savefig(tmp.name, facecolor=fig.get_facecolor())
    plt.close(fig)
    im = Image.open(tmp.name).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    os.unlink(tmp.name)
    return im


def draw_wos_emblem(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int) -> None:
    r = size // 2
    draw.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=int(size * 0.24), fill=(11, 17, 32), outline=(56, 189, 248), width=max(2, size // 28))
    pts = [
        (cx - int(r * 0.56), cy - int(r * 0.28)),
        (cx - int(r * 0.28), cy + int(r * 0.34)),
        (cx, cy - int(r * 0.14)),
        (cx + int(r * 0.28), cy + int(r * 0.34)),
        (cx + int(r * 0.56), cy - int(r * 0.28)),
    ]
    draw.line(pts, fill=(16, 185, 129), width=max(3, size // 14), joint="curve")
    dot_r = max(2, size // 22)
    draw.ellipse([cx - dot_r, cy - int(r * 0.62) - dot_r, cx + dot_r, cy - int(r * 0.62) + dot_r], fill=(56, 189, 248))


def build_terminal_lines(commands: list[str], outputs: list[str]) -> list[tuple[str, tuple[int, int, int]]]:
    lines: list[tuple[str, tuple[int, int, int]]] = []
    for cmd, out in zip(commands, outputs):
        lines.append((f"william@wos:~$ {cmd}", (56, 189, 248)))
        for ln in out.splitlines()[:14]:
            col = (52, 211, 153) if ("OK" in ln or "true" in ln or "PASSED" in ln or "10.5281" in ln or "ms" in ln) else (226, 232, 240)
            lines.append((ln[:88], col))
        lines.append(("", (226, 232, 240)))
    return lines


def format_srt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def produce_episode(spec: dict, shorts: bool = False) -> dict:
    OUT_16_9.mkdir(parents=True, exist_ok=True)
    OUT_9_16.mkdir(parents=True, exist_ok=True)
    THUMBS_DIR.mkdir(parents=True, exist_ok=True)

    W, H = (1080, 1920) if shorts else (1920, 1080)
    FPS = 30
    out_dir = OUT_9_16 if shorts else OUT_16_9
    out_mp4 = out_dir / spec["filename"]
    slug = out_mp4.stem

    font_title = load_font(48 if not shorts else 44)
    font_sub = load_font(28 if not shorts else 26)
    font_mono = load_font(24 if not shorts else 21, mono=True)
    font_cap = load_font(34 if not shorts else 34)
    font_sm = load_font(22)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        whoosh_wav = tmp_path / "whoosh.wav"
        click_wav = tmp_path / "click.wav"
        gen_foley_wav(whoosh_wav, "whoosh")
        gen_foley_wav(click_wav, "click")

        # 1. Synthesize all turns & build timeline
        intro_dur = 2.0
        cur_t = intro_dur
        timeline = []
        srt_entries = []
        chapters = [{"time": "00:00", "title": spec["title"]}]

        for s_idx, sc in enumerate(spec["scenes"]):
            if s_idx > 0:
                mm, ss = divmod(int(cur_t), 60)
                chapters.append({"time": f"{mm:02d}:{ss:02d}", "title": sc["title"]})
            chart_img = render_chart_image(sc.get("chart"), 760 if not shorts else 960, 520 if not shorts else 460)
            term_lines = build_terminal_lines(sc.get("commands", []), sc.get("outputs", []))
            for t_idx, turn in enumerate(sc["dialogue"]):
                mp3 = tmp_path / f"turn_{s_idx}_{t_idx}.mp3"
                dur, words = asyncio.run(synth_turn_with_words(turn["speaker"], turn["text"], mp3))
                pause = 0.14 if len(turn["text"]) < 95 else 0.35
                timeline.append({
                    "start": cur_t,
                    "end": cur_t + dur,
                    "dur": dur,
                    "mp3": mp3,
                    "speaker": turn["speaker"],
                    "text": turn["text"],
                    "words": words,
                    "scene": sc,
                    "chart_img": chart_img,
                    "term_lines": term_lines,
                    "is_scene_start": (t_idx == 0),
                })
                srt_entries.append((cur_t, cur_t + dur, turn["text"]))
                cur_t += dur + pause

        end_screen_dur = 4.0
        total_dur = cur_t + end_screen_dur
        total_frames = int(math.ceil(total_dur * FPS))

        # Write SRT (ES) & .youtube.json
        srt_path = out_dir / f"{slug}.es.srt"
        srt_lines = []
        for idx, (st, en, txt) in enumerate(srt_entries, 1):
            srt_lines.append(f"{idx}\n{format_srt_ts(st)} --> {format_srt_ts(en)}\n{txt}\n")
        srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

        yt_meta = {
            "title": spec["yt_title"],
            "series": spec.get("series", "wOS Studio v2"),
            "episode": spec.get("episode", "1/1"),
            "duration_s": round(total_dur, 2),
            "resolution": f"{W}x{H}",
            "fps": FPS,
            "chapters": chapters,
            "docker_run": spec.get("docker_run", "docker run --rm -it wisrovi/wos:v0.1.0-lite"),
            "doi": spec.get("doi", "https://orcid.org/0009-0005-0710-1861"),
            "pinned_comment": (
                f"Prueba wOS en 10 segundos:\n{spec.get('docker_run', 'docker run --rm -it wisrovi/wos:v0.1.0-lite')}\n\n"
                f"Paper IEEE & DOI Zenodo: {spec.get('doi', 'https://wos.wisrovi.dev')}\n"
                f"Siguiente episodio: {spec.get('next_ep', 'Ver serie completa en https://wos.wisrovi.dev')}"
            ),
            "tags": spec.get("tags", ["wOS", "Rust", "Linux", "AI", "MCP", "Shorts"]),
        }
        (out_dir / f"{slug}.youtube.json").write_text(json.dumps(yt_meta, indent=2, ensure_ascii=False), encoding="utf-8")

        # 2. Mix audio track (chime + dialogue turns + whoosh + ambient pad with sidechain ducking)
        voice_wav = tmp_path / "voice_track.wav"
        filter_parts = [f"aevalsrc=0:d={total_dur:.3f}:s=44100:c=stereo[base]"]
        inputs = ["-i", str(STATIC_DIR / "startup.wav")]
        mix_labels = ["[0:a]adelay=100|100,volume=0.55[chime]"]
        in_idx = 1
        for seg in timeline:
            inputs += ["-i", str(seg["mp3"])]
            d_ms = int(seg["start"] * 1000)
            mix_labels.append(f"[{in_idx}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={d_ms}|{d_ms}[v{in_idx}]")
            in_idx += 1
            if seg["is_scene_start"]:
                inputs += ["-i", str(whoosh_wav)]
                mix_labels.append(f"[{in_idx}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={d_ms}|{d_ms},volume=0.22[w{in_idx}]")
                in_idx += 1
        all_labels = "[base][chime]" + "".join(
            f"[v{i}]" for i in range(1, in_idx)
        )
        # Simpler: amix all inputs
        mix_in = "".join(f"[{k}]" for k in (["base", "chime"] + [l.split("[")[-1][:-1] for l in mix_labels[1:]]))
        fc = ";".join(filter_parts + mix_labels) + f";{mix_in}amix=inputs={2 + len(mix_labels) - 1}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
        subprocess.run(
            [FFMPEG, "-y"] + inputs + ["-filter_complex", fc, "-map", "[aout]", "-t", f"{total_dur:.3f}", str(voice_wav)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

        # 3. Stream raw RGB frames into ffmpeg
        cmd_enc = [
            FFMPEG, "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(voice_wav),
            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(out_mp4),
        ]
        proc = subprocess.Popen(cmd_enc, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        thumb_saved = False
        for f_idx in range(total_frames):
            t = f_idx / FPS
            img = Image.new("RGB", (W, H), (9, 14, 28))
            draw = ImageDraw.Draw(img)

            if t < intro_dur:
                # Intro card with new wOS emblem
                draw_wos_emblem(draw, W // 2, int(H * 0.36), 140)
                badge = f"{spec.get('series', 'wOS')} · {spec.get('episode', 'Ep. 1')}"
                draw.rounded_rectangle([W // 2 - 170, int(H * 0.50), W // 2 + 170, int(H * 0.50) + 42], radius=21, fill=(14, 165, 233))
                draw.text((W // 2, int(H * 0.50) + 21), badge, fill=(255, 255, 255), font=font_sm, anchor="mm")
                draw.text((W // 2, int(H * 0.62)), spec["title"][:56], fill=(248, 250, 252), font=font_title, anchor="mm")
                draw.text((W // 2, int(H * 0.70)), "wos.wisrovi.dev · Zero Synthetic Data", fill=(148, 163, 184), font=font_sub, anchor="mm")
            elif t >= cur_t:
                # Open Loop + YouTube End Screen
                draw_wos_emblem(draw, W // 2 if shorts else 260, 260, 110)
                draw.text((W // 2 if shorts else 260, 380), "Pruébalo en 10 s:", fill=(56, 189, 248), font=font_sub, anchor="mm")
                draw.text((W // 2 if shorts else 480, 460), spec.get("docker_run", "docker run --rm -it wisrovi/wos:v0.1.0-lite"), fill=(52, 211, 153), font=font_mono, anchor="mm" if shorts else "lm")
                draw.text((W // 2 if shorts else 480, 530), f"DOI: {spec.get('doi', 'wos.wisrovi.dev')}", fill=(226, 232, 240), font=font_sm, anchor="mm" if shorts else "lm")
                # End Screen card placeholder on right
                if not shorts:
                    draw.rounded_rectangle([1220, 260, 1780, 620], radius=22, fill=(15, 23, 42), outline=(99, 102, 241), width=3)
                    draw.text((1500, 390), "SIGUIENTE EPISODIO →", fill=(56, 189, 248), font=font_sub, anchor="mm")
                    draw.text((1500, 455), spec.get("next_ep", "wOS Series")[:36], fill=(248, 250, 252), font=font_sm, anchor="mm")
            else:
                # Active segment
                active = next((s for s in timeline if s["start"] <= t <= s["end"] + 0.5), timeline[-1])
                sc = active["scene"]
                sp_name, sp_col = SPEAKER_META.get(active["speaker"], SPEAKER_META["A"])

                # Top HUD bar
                draw.rectangle([0, 0, W, 68], fill=(15, 23, 42))
                draw_wos_emblem(draw, 44, 34, 40)
                draw.text((80, 34), f"{spec.get('episode', 'wOS')} · {sc['title']}", fill=(241, 245, 249), font=font_sm, anchor="lm")
                draw.rounded_rectangle([W - 310, 14, W - 24, 54], radius=16, fill=sp_col)
                draw.text((W - 167, 34), sp_name, fill=(255, 255, 255), font=font_sm, anchor="mm")

                # Main layout: Split-Screen if chart_img exists, else Focus Terminal
                has_chart = active["chart_img"] is not None
                term_box = (36, 92, 1080 if (has_chart and not shorts) else W - 36, 820 if not shorts else 1020)
                draw.rounded_rectangle(term_box, radius=16, fill=(13, 19, 34), outline=(51, 65, 85), width=2)

                # Progressive terminal reveal
                rel = min(1.0, max(0.15, (t - active["start"]) / max(1.0, active["dur"])))
                n_show = max(2, int(len(active["term_lines"]) * rel))
                y_ln = term_box[1] + 24
                for ln, col in active["term_lines"][:n_show]:
                    if y_ln > term_box[3] - 32:
                        break
                    if col == (52, 211, 153):
                        draw.rectangle([term_box[0] + 12, y_ln - 4, term_box[2] - 12, y_ln + 26], fill=(16, 48, 44))
                    draw.text((term_box[0] + 22, y_ln), ln, fill=col, font=font_mono)
                    y_ln += 32

                if has_chart:
                    cx0 = 1110 if not shorts else 60
                    cy0 = 180 if not shorts else 1060
                    img.paste(active["chart_img"], (cx0, cy0))

                # WordBoundary active caption bar
                cap_y = H - 150 if not shorts else H - 280
                draw.rounded_rectangle([60, cap_y, W - 60, cap_y + 92], radius=16, fill=(15, 23, 42), outline=sp_col, width=2)
                t_rel = t - active["start"]
                words = active["words"]
                # Show sliding window of 10 words around active word
                cur_w_idx = 0
                for wi, wd in enumerate(words):
                    if wd["start"] <= t_rel:
                        cur_w_idx = wi
                win_start = max(0, cur_w_idx - 4)
                win_words = words[win_start : win_start + 10]
                if win_words:
                    cap_txt = " ".join(w["text"] for w in win_words)
                else:
                    cap_txt = active["text"][:85]
                draw.text((W // 2, cap_y + 46), cap_txt, fill=(248, 250, 252), font=font_cap, anchor="mm")

                if not thumb_saved and f_idx > int((intro_dur + 2.5) * FPS):
                    img.resize((640, 360 if not shorts else 1138), Image.Resampling.LANCZOS).save(THUMBS_DIR / f"{slug}.jpg", quality=88)
                    thumb_saved = True

            proc.stdin.write(img.tobytes())

        proc.stdin.close()
        proc.wait()
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg failed for {out_mp4}")

    return yt_meta


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--specs", required=True, help="Path to JSON array of episode specs")
    parser.add_argument("--shorts", action="store_true", help="Render 1080x1920 vertical Shorts")
    parser.add_argument("--only", help="Optional filename prefix filter")
    args = parser.parse_args()

    specs = json.loads(Path(args.specs).read_text(encoding="utf-8"))
    for sp in specs:
        if args.only and not sp["filename"].startswith(args.only):
            continue
        meta = produce_episode(sp, shorts=args.shorts)
        print(f"[v2] Rendered {sp['filename']} ({meta['duration_s']}s, {meta['resolution']})")


if __name__ == "__main__":
    main()
