"""Generates 5 additional app-focused narrated marketing videos for wOS (videos 06-10).

Each video starts from the clean wOS Desktop (with the custom icon pack & Binary Universe wallpaper),
moves the mouse cursor to click the target app in the Dock, and showcases the live app in action.
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
import tempfile
from pathlib import Path

import imageio_ffmpeg

# Reuse rendering & TTS helpers from generate_marketing_videos.py
_BASE_PATH = Path(__file__).resolve().parent / "generate_marketing_videos.py"
_SPEC = importlib.util.spec_from_file_location("gen_mkt", _BASE_PATH)
assert _SPEC and _SPEC.loader
gen_mkt = importlib.util.module_from_spec(_SPEC)
sys.modules["gen_mkt"] = gen_mkt
_SPEC.loader.exec_module(gen_mkt)

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
OUT_DIR = MEDIA_DIR / "marketing"

APP_VIDEOS: list[dict] = [
    {
        "filename": "06_App_wOS_Browser_wisrovi_dev.mp4",
        "title": "wOS Browser — Navegador Web Nativo en Rust",
        "scenes": [
            (
                "00_clean_desktop.png",
                "PASO 1 · ESCRITORIO LIMPIO wOS",
                "Arrancamos desde el escritorio limpio de wOS con su fondo Universo Binario y los nueve iconos vectoriales propios en el dock inferior. "
                "Llevamos el ratón directamente hacia el icono de Navegador para abrir wOS Browser.",
                [(720, 440), (720, 845)],
            ),
            (
                "06_browser_wisrovi_dev.png",
                "PASO 2 · NAVEGACIÓN REAL A WISROVI.DEV",
                "Con un solo clic se abre wOS Browser, construido desde cero en Rust. "
                "Introducimos https://wisrovi.dev en la barra de direcciones y el motor nativo descarga y analiza la página por HTTPS, mostrando el título, el contenido y todos los enlaces detectados listos para navegar.",
                [(360, 170), (720, 170), (630, 340), (630, 430)],
            ),
        ],
    },
    {
        "filename": "07_App_wOS_Pkg_wpokemon_kids.mp4",
        "title": "wOS Store (wos-pkg) — Gestor de Paquetes en Rust",
        "scenes": [
            (
                "00_clean_desktop.png",
                "PASO 1 · ABRIR GESTOR DE PAQUETES",
                "Desde el escritorio principal de wOS, movemos el cursor al dock inferior y hacemos clic en el icono de Paquetes para lanzar wOS Store, impulsado por wos-pkg en Rust.",
                [(480, 420), (788, 845)],
            ),
            (
                "07_pkg_store_wpokemon.png",
                "PASO 2 · CATÁLOGO CON WPOKEMON-KIDS",
                "En wOS Store vemos al instante el catálogo oficial: wpokemon-kids aparece disponible bajo demanda sin ocupar espacio previo, junto con suite-wisrovi, neuralforge-mlops, process-audio y data-fabric, listos para instalar o desinstalar en un clic.",
                [(788, 845), (810, 255), (810, 345), (420, 255)],
            ),
        ],
    },
    {
        "filename": "08_App_wOS_Navigator.mp4",
        "title": "wOS Navigator — Sistema de Archivos Nativo en Rust",
        "scenes": [
            (
                "00_clean_desktop.png",
                "PASO 1 · ABRIR WOS NAVIGATOR",
                "Partiendo del escritorio limpio de wOS, desplazamos el ratón hasta el icono de Archivos en el dock para abrir wOS Navigator, diseñado desde cero en Rust.",
                [(640, 420), (652, 845)],
            ),
            (
                "08_navigator_apps.png",
                "PASO 2 · CARPETAS, EDITOR Y TERMINAL AQUÍ",
                "wOS Navigator ofrece panel de ubicaciones, breadcrumbs clicables, creación de archivos y carpetas, botón Terminal aquí y un editor lateral en vivo para modificar y guardar manifiestos como neuralforge-mlops punto toml con seguridad anti traversal.",
                [(360, 290), (600, 155), (710, 155), (830, 260)],
            ),
        ],
    },
    {
        "filename": "09_App_Terminal_Zsh_Jonatan.mp4",
        "title": "wOS Terminal — Zsh (Tema Jonatan) & CLI en Rust",
        "scenes": [
            (
                "00_clean_desktop.png",
                "PASO 1 · ABRIR TERMINAL ZSH",
                "Desde el escritorio wOS, movemos el puntero hacia el icono de Terminal zsh en el dock inferior para abrir la consola nativa conectada a Rust y Zsh.",
                [(760, 440), (584, 845)],
            ),
            (
                "09_terminal_zsh_pro.png",
                "PASO 2 · EJECUCIÓN DE COMANDOS EN VIVO",
                "En la terminal ejecutamos wos version, wos-pkg search pokemon y wos hw check. En milisegundos obtenemos la confirmación del hardware real: GPU NVIDIA con CUDA, Audio ALSA, siete puertos ESP32 y veinticuatro drivers activos.",
                [(584, 845), (360, 650), (685, 650), (360, 520)],
            ),
        ],
    },
    {
        "filename": "10_App_Calculadora_y_Notas.mp4",
        "title": "Calculadora & Bloc de Notas — Apps Nativas en Rust",
        "scenes": [
            (
                "00_clean_desktop.png",
                "PASO 1 · ABRIR UTILIDADES DEL SISTEMA",
                "Comenzamos en el escritorio limpio de wOS y hacemos clic en Calculadora y Notas dentro del dock para abrir las utilidades cotidianas integradas en Rust.",
                [(720, 440), (856, 845), (924, 845)],
            ),
            (
                "10_calc_notes_apps.png",
                "PASO 2 · CÁLCULO EN RUST Y NOTAS PERSISTENTES",
                "La Calculadora evalúa expresiones como cuatro mil noventa y seis por dos mediante un parser recursivo escrito en Rust, mientras el Bloc de Notas guarda automáticamente cada apunte en el almacenamiento persistente del sistema operativo.",
                [(540, 355), (610, 455), (950, 360), (950, 460)],
            ),
        ],
    },
]


def build_app_video(ffmpeg: str, spec: dict) -> tuple[Path, float]:
    import subprocess

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_video = OUT_DIR / spec["filename"]
    fps = 12

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        clips: list[Path] = []
        for idx, (img_name, chapter, narration, waypoints) in enumerate(spec["scenes"], start=1):
            mp3_path = tmp / f"scene_{idx}.mp3"
            clip_path = tmp / f"clip_{idx}.mp4"
            frames_dir = tmp / f"frames_{idx}"
            frames_dir.mkdir()

            asyncio.run(gen_mkt.synth_audio(narration, mp3_path))
            audio_dur = max(14.0, gen_mkt.get_duration_seconds(ffmpeg, mp3_path) + 0.6)
            total_frames = int(audio_dur * fps) + 2

            for f_i in range(total_frames):
                prog = f_i / max(1, total_frames - 1)
                seg_f = prog * (len(waypoints) - 1)
                seg_idx = min(len(waypoints) - 2, int(seg_f))
                local_t = seg_f - seg_idx
                ease = local_t * local_t * (3 - 2 * local_t)
                x0, y0 = waypoints[seg_idx]
                x1, y1 = waypoints[seg_idx + 1]
                cx = int(x0 + (x1 - x0) * ease)
                cy = int(y0 + (y1 - y0) * ease)
                clicking = local_t > 0.84
                ripple = int((local_t - 0.84) / 0.16 * 28) if clicking else 0

                gen_mkt.render_branded_frame(
                    MEDIA_DIR / img_name,
                    spec["title"],
                    chapter,
                    narration,
                    frames_dir / f"f_{f_i:05d}.jpg",
                    cursor_pos=(cx, cy),
                    clicking=clicking,
                    ripple_r=ripple,
                )

            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-framerate",
                    str(fps),
                    "-i",
                    str(frames_dir / "f_%05d.jpg"),
                    "-i",
                    str(mp3_path),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "fast",
                    "-pix_fmt",
                    "yuv420p",
                    "-vf",
                    "fade=t=in:st=0:d=0.4",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-af",
                    "apad",
                    "-t",
                    f"{audio_dur:.2f}",
                    str(clip_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            clips.append(clip_path)

        concat_file = tmp / "concat.txt"
        concat_file.write_text("\n".join(f"file '{c}'" for c in clips) + "\n", encoding="utf-8")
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

    dur = gen_mkt.get_duration_seconds(ffmpeg, out_video)
    return out_video, dur


def main() -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    for spec in APP_VIDEOS:
        path, dur = build_app_video(ffmpeg, spec)
        print(f"Created {path.name}: {dur:.1f}s ({path.stat().st_size // 1024} KB)", flush=True)


if __name__ == "__main__":
    main()
