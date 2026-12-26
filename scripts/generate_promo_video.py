"""Generates a narrated Spanish promotional MP4 video for wOS from real screenshots."""

from __future__ import annotations

import asyncio
import subprocess
import tempfile
from pathlib import Path

import edge_tts
import imageio_ffmpeg

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
VOICE = "es-ES-AlvaroNeural"

SCENES = [
    (
        MEDIA_DIR / "01_desktop_overview.png",
        "Presentamos wOS cero punto uno: un sistema operativo construido cien por cien desde cero, "
        "sin Ubuntu ni Windows, impulsado por Rust en su núcleo supervisor y Python tres punto quince punto tres.",
    ),
    (
        MEDIA_DIR / "03_hardware_drivers_full.png",
        "Su motor wos-hw en Rust reconoce al instante todos los drivers reales del equipo: "
        "GPU NVIDIA con CUDA, siete puertos serie ESP32, tarjetas de audio ALSA y red, "
        "expuestos directamente a Python mediante PyO3.",
    ),
    (
        MEDIA_DIR / "02_terminal_zsh_and_checks.png",
        "Incluye escritorio gráfico moderno con ventanas interactivas, lanzador para la Suite Wisrovi, "
        "NeuralForgeAI, ProcessAudio y ESP32-AURA, servidor MCP y terminal Zsh con el tema Jonatan. "
        "wOS: potencia de sistema, inteligencia en Python.",
    ),
]


async def synth_audio(text: str, out_mp3: Path) -> None:
    communicate = edge_tts.Communicate(text, VOICE, rate="+4%")
    await communicate.save(str(out_mp3))


def main() -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out_video = MEDIA_DIR / "wOS_promo_narrado.mp4"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        clips: list[Path] = []
        for idx, (img_path, narration) in enumerate(SCENES, start=1):
            mp3_path = tmp / f"scene_{idx}.mp3"
            clip_path = tmp / f"clip_{idx}.mp4"
            asyncio.run(synth_audio(narration, mp3_path))

            # Combine static 1440x900 screenshot + narration audio into an H.264/AAC clip
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-loop",
                    "1",
                    "-i",
                    str(img_path),
                    "-i",
                    str(mp3_path),
                    "-c:v",
                    "libx264",
                    "-tune",
                    "stillimage",
                    "-pix_fmt",
                    "yuv420p",
                    "-vf",
                    "scale=1440:900,fade=t=in:st=0:d=0.4",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-shortest",
                    str(clip_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            clips.append(clip_path)

        concat_file = tmp / "concat.txt"
        concat_file.write_text(
            "\n".join(f"file '{c}'" for c in clips) + "\n",
            encoding="utf-8",
        )
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-c",
                "copy",
                str(out_video),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    print(f"Promotional narrated video created: {out_video} ({out_video.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
