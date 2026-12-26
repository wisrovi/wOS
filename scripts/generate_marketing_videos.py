"""Generates 5 narrated Spanish marketing videos (>= 2 min each) for wOS.

Inspired by William Steve Rodriguez Villamizar (Wisrovi) & the modern era of AI Agents.
Uses real wOS Desktop screenshots, Pillow-rendered glassmorphic captions,
edge-tts neural Spanish voiceover, and ffmpeg H.264/AAC encoding.
"""

from __future__ import annotations

import asyncio
import re
import subprocess
import tempfile
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
OUT_DIR = MEDIA_DIR / "marketing"
VOICE = "es-ES-AlvaroNeural"

# Each video has 5 scenes (~26-30s narration each => ~130-145s total, strictly >= 120s)
VIDEOS: list[dict] = [
    {
        "filename": "01_wOS_Manifiesto_Desde_Cero.mp4",
        "title": "wOS 0.1.0 — El Manifiesto Desde Cero",
        "subtitle": "Rust PID 1 + Python 3.15.3 para la Era de los Agentes de IA",
        "scenes": [
            (
                "01_desktop_overview.png",
                "CAPÍTULO 1 · CERO HERENCIA LEGACY",
                "En la era moderna de los agentes de inteligencia artificial, los sistemas operativos tradicionales cargan décadas de complejidad innecesaria. "
                "Por eso nace wOS: un sistema operativo diseñado y compilado cien por cien desde cero, sin Ubuntu, sin Debian, sin Alpine y sin Windows. "
                "Inspirado en el Universo Binario de Wisrovi Rodríguez, wOS une dos soles en perfecta órbita: la seguridad determinista de Rust en el núcleo y la agilidad de Python tres punto quince punto tres.",
            ),
            (
                "02_terminal_zsh_and_checks.png",
                "CAPÍTULO 2 · NÚCLEO RUST COMO PID 1",
                "Cuando wOS arranca, el primer proceso del sistema no es un script pesado, sino wos-init: un supervisor escrito en Rust puro que actúa como PID uno. "
                "Desde el primer milisegundo, wos-init escanea la topología real del ordenador, persiste un manifiesto inmutable de estado, gestiona señales del sistema y supervisa la capa de inteligencia en Python. "
                "Si un agente o servicio falla, el supervisor lo recupera de forma autónoma sin intervención humana.",
            ),
            (
                "03_hardware_drivers_full.png",
                "CAPÍTULO 3 · PYTHON 3.15.3 NATIVO",
                "Sobre esa base en Rust vive Python tres punto quince punto tres, compilado directamente desde las fuentes oficiales de python punto org. "
                "No es una capa acoplada a la fuerza: Rust y Python dialogan mediante PyO3 a velocidad nativa, eliminando cuellos de botella y subprocesos innecesarios. "
                "Además, incluye pip, git, curl, nano y BusyBox compilados desde origen para que cualquier desarrollador o agente trabaje sin fricción.",
            ),
            (
                "04_file_explorer.png",
                "CAPÍTULO 4 · DISEÑADO PARA AGENTES AUTÓNOMOS",
                "Un agente de inteligencia artificial necesita un entorno predecible, verificable y seguro. "
                "En wOS, cada proyecto se declara en manifiestos TOML con puertas de hardware estrictas, protección contra escalado de privilegios, validación de rutas y tokens de sesión por arranque. "
                "La era agéntica exige sistemas operativos transparentes donde el código, los drivers y la seguridad hablen el mismo idioma.",
            ),
            (
                "05_calculator_and_notes.png",
                "CAPÍTULO 5 · BIENVENIDO AL UNIVERSO wOS",
                "Desde el escritorio glassmorphic moderno hasta la terminal Zsh con el clásico tema Jonatan, wOS demuestra que un sistema operativo construido desde cero puede ser potente, hermoso y listo para producción. "
                "wOS cero punto uno: arquitectura de sistema en Rust, inteligencia en Python. Descubre el ecosistema completo en wisrovi punto dev.",
            ),
        ],
    },
    {
        "filename": "02_wOS_Drivers_Hardware_Real.mp4",
        "title": "wOS Hardware Engine — Drivers Reales Sin Fricción",
        "subtitle": "GPU NVIDIA CUDA, ESP32-AURA, Audio ALSA y Red en Tiempo Real",
        "scenes": [
            (
                "03_hardware_drivers_full.png",
                "CAPÍTULO 1 · MOTOR RUST wos-hw",
                "¿De qué sirve un agente de inteligencia artificial si está ciego ante el hardware físico de la máquina? "
                "El motor wos-hw, programado íntegramente en Rust, inspecciona en tiempo real los buses PCI Express, USB, puertos serie, tarjetas de sonido, interfaces de red y almacenamiento NVMe directamente desde sysfs y procfs. "
                "En este equipo real, wos-hw identifica veinticuatro drivers activos del kernel Linux al instante.",
            ),
            (
                "01_desktop_overview.png",
                "CAPÍTULO 2 · ACELERACIÓN GPU Y CUDA",
                "Para cargas de visión artificial y entrenamiento distribuido como NeuralForgeAI y wyolo, el sistema detecta automáticamente tanto la controladora gráfica integrada como la GPU dedicada NVIDIA GeForce GTX dieciséis cincuenta Ti con sus cuatro mil noventa y seis megabytes de memoria VRAM y driver propietario activo. "
                "Antes de lanzar un entrenamiento, el propio sistema operativo certifica que CUDA está operativo.",
            ),
            (
                "02_terminal_zsh_and_checks.png",
                "CAPÍTULO 3 · PUENTE DIRECTO CON IOT Y ESP32",
                "El mundo físico también importa. Conectados por USB al ordenador, wOS descubre automáticamente siete puertos serie activos de placas ESP32 del proyecto domótico AURA, reconociendo sus drivers cdc_acm y cp210x junto con sus identificadores de fabricante y producto. "
                "Los agentes pueden validar la disponibilidad del hardware embebido con una sola llamada nativa.",
            ),
            (
                "04_file_explorer.png",
                "CAPÍTULO 4 · AUDIO DSP Y TELEMETRÍA DE RED",
                "Para ProcessAudio, el transformador de espectrogramas y señales digitales, wos-hw verifica las tarjetas ALSA y el driver snd_hda_intel enlazado al silicio. "
                "Al mismo tiempo, monitoriza veintidós interfaces de red físicas y virtuales, diferenciando Ethernet, Wi-Fi y puentes de contenedores, junto con discos NVMe y SSD.",
            ),
            (
                "05_calculator_and_notes.png",
                "CAPÍTULO 5 · CERO DATOS SIMULADOS",
                "Siguiendo la regla de oro de Wisrovi: cero datos simulados en producción. Toda métrica que ves en el escritorio o en la CLI proviene de lectura directa del hardware y del kernel. "
                "Con wos-sys compilado vía PyO3, Python tres punto quince recibe toda esta telemetría en microsegundos.",
            ),
        ],
    },
    {
        "filename": "03_wOS_Agentes_MCP_y_Suite_Wisrovi.mp4",
        "title": "Orquestación Agéntica Nativa — FastMCP & Suite Wisrovi",
        "subtitle": "23 Paquetes PyPI, Perfiles Declarativos y Protocolo MCP",
        "scenes": [
            (
                "01_desktop_overview.png",
                "CAPÍTULO 1 · EL ECOSISTEMA DE 23 LIBRERÍAS",
                "Durante años de ingeniería e investigación doctoral, William Steve Rodríguez Villamizar ha construido la Suite Wisrovi: veintitrés paquetes oficiales en PyPI que abarcan orquestación de pipelines con wpipe, streaming con wkafka, caché con wredis, bases de datos SQL y NoSQL, criptografía con wauth y visión artificial con wyolo. "
                "wOS nace como el hogar nativo unificado para ejecutar todo este universo tecnológico.",
            ),
            (
                "04_file_explorer.png",
                "CAPÍTULO 2 · MANIFIESTOS DECLARATIVOS TOML",
                "Cada gran proyecto cuenta con su perfil declarativo en formato TOML: suite-wisrovi, neuralforge-mlops, process-audio, esp32-aura-iot y data-fabric. "
                "Gracias al soporte estándar de tomllib en Python tres punto quince punto tres, el orquestador valida qué capacidades de hardware requiere cada proyecto antes de arrancar. "
                "Si falta un driver crítico, la puerta de seguridad detiene la ejecución de forma limpia y determinista.",
            ),
            (
                "02_terminal_zsh_and_checks.png",
                "CAPÍTULO 3 · SERVIDOR NATIVO wos-mcp",
                "En la era de los modelos de lenguaje y los agentes autónomos, el sistema operativo debe ser operable por la inteligencia artificial mediante protocolos formales. "
                "Por eso wOS integra wos-mcp: un servidor Model Context Protocol por entrada y salida estándar que expone herramientas estructuradas en JSON-RPC para consultar el estado del OS, escanear drivers y verificar proyectos.",
            ),
            (
                "03_hardware_drivers_full.png",
                "CAPÍTULO 4 · SEGURIDAD ZERO TRUST PARA AGENTES",
                "Permitir que un agente interactúe con un sistema operativo exige límites claros. "
                "wOS valida estrictamente los nombres de perfiles contra inyección de comandos, bloquea cualquier intento de traversal de rutas fuera de los directorios autorizados y protege cada acción mutante de la interfaz web con un token criptográfico por sesión.",
            ),
            (
                "05_calculator_and_notes.png",
                "CAPÍTULO 5 · DE LA INVESTIGACIÓN A LA PRODUCCIÓN",
                "Con verificación formal, trazabilidad de eventos y compatibilidad total con la constelación FastMCP de Wisrovi, wOS convierte tu estación de trabajo en una plataforma lista para la nueva generación de agentes autónomos de ingeniería.",
            ),
        ],
    },
    {
        "filename": "04_wOS_Escritorio_Moderno_y_Zsh.mp4",
        "title": "Experiencia Visual & Productividad — Desktop + Zsh Jonatan",
        "subtitle": "Interfaz Glassmorphic Moderna y Herramientas Esenciales",
        "scenes": [
            (
                "01_desktop_overview.png",
                "CAPÍTULO 1 · ESCRITORIO BINARY UNIVERSE",
                "Un sistema operativo moderno no solo debe ser robusto por dentro; también debe competir visualmente desde el primer vistazo. "
                "El escritorio de wOS combina una estética glassmorphic de alto contraste sobre un campo estelar animado inspirado en el Universo Binario, con barra superior de telemetría en vivo y un dock inferior interactivo.",
            ),
            (
                "05_calculator_and_notes.png",
                "CAPÍTULO 2 · VENTANAS Y UTILIDADES COTIDIANAS",
                "Dentro del escritorio puedes abrir, arrastrar, minimizar y maximizar múltiples ventanas simultáneamente. "
                "Además de los paneles de ingeniería, cuentas con herramientas cotidianas esenciales integradas de serie, como la Calculadora científica de respuesta instantánea y el Bloc de Notas persistente, junto con el Lanzador de Proyectos Wisrovi.",
            ),
            (
                "04_file_explorer.png",
                "CAPÍTULO 3 · EXPLORADOR DE ARCHIVOS Y CÓDIGO",
                "¿Necesitas revisar la configuración de un pipeline o inspeccionar un script del sistema? "
                "El Explorador de Archivos integrado te permite navegar de forma segura por los directorios de wOS y visualizar manifiestos TOML y código fuente Python al instante, sin abandonar el entorno gráfico.",
            ),
            (
                "02_terminal_zsh_and_checks.png",
                "CAPÍTULO 4 · TERMINAL ZSH CON TEMA JONATAN",
                "Para quienes viven en la línea de comandos, wOS incluye Zsh cinco punto nueve compilado desde origen y configurado con Oh My Zsh y el icónico tema Jonatan como shell por defecto. "
                "Tanto desde Docker como desde la ventana Terminal del escritorio, dispones de pip3, git, curl, nano, vi, ip y ping listos para trabajar.",
            ),
            (
                "03_hardware_drivers_full.png",
                "CAPÍTULO 5 · CONTROL TOTAL EN UN SOLO VISTAZO",
                "Cero dependencias externas de CDNs, cero telemetría oculta y respuesta inmediata. Todo el entorno gráfico de wOS se sirve localmente desde el propio sistema operativo para ofrecer fluidez, belleza visual y control absoluto sobre tu hardware.",
            ),
        ],
    },
    {
        "filename": "05_wOS_Futuro_BareMetal_y_Vision.mp4",
        "title": "Del Contenedor al Silicio — Hoja de Ruta Bare-Metal",
        "subtitle": "Kernel LTS, Wayland en Rust, Particiones A/B y Soberanía IA",
        "scenes": [
            (
                "01_desktop_overview.png",
                "CAPÍTULO 1 · ARQUITECTURA DUAL DOCKER Y BARE-METAL",
                "wOS ha sido diseñado con una estrategia pragmática en dos etapas. Primero, domina el entorno Docker con aislamiento limpio y passthrough total de hardware para iterar rápido sobre tu máquina actual. "
                "Segundo, exporta exactamente ese mismo rootfs construido desde cero hacia un arranque nativo directo sobre el silicio del ordenador.",
            ),
            (
                "03_hardware_drivers_full.png",
                "CAPÍTULO 2 · KERNEL LTS Y MÓDULOS PROPIETARIOS",
                "En el directorio baremetal del proyecto ya residen los planos para el siguiente salto: compilación de un Kernel Linux LTS optimizado con soporte NVMe, USB-UART, ALSA y DRM, acompañado de firmware libre y módulos NVIDIA compilados a medida para mantener intacta la aceleración CUDA fuera de Docker.",
            ),
            (
                "04_file_explorer.png",
                "CAPÍTULO 3 · COMPOSITOR WAYLAND Y HOTPLUG",
                "La hoja de ruta hacia la independencia total contempla la integración de eudev para hotplug dinámico de dispositivos y un compositor Wayland escrito en Rust, capaz de dibujar la interfaz glassmorphic de wOS directamente sobre la tarjeta gráfica en pantalla completa nada más encender el PC.",
            ),
            (
                "02_terminal_zsh_and_checks.png",
                "CAPÍTULO 4 · RESILIENCIA A/B Y ROLLBACK SEGURO",
                "Aplicando la misma disciplina de misión crítica que en el firmware domótico ESP32-AURA, la visión bare-metal de wOS apuesta por particiones inmutables A y B con SquashFS y rollback automático desde GRUB. "
                "Si una actualización del sistema o de un agente compromete el arranque, el equipo revierte automáticamente a la versión sana.",
            ),
            (
                "05_calculator_and_notes.png",
                "CAPÍTULO 5 · SOBERANÍA TECNOLÓGICA PARA LA ERA IA",
                "wOS representa la convergencia de la ingeniería electrónica, la inteligencia artificial aplicada y el desarrollo de sistemas modernos. "
                "Un sistema operativo propio, abierto bajo licencia MIT, pensado por y para arquitectos de software y agentes autónomos. Únete a la evolución en github punto com barra wisrovi.",
            ),
        ],
    },
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def draw_cursor(draw: ImageDraw.ImageDraw, x: int, y: int, clicking: bool = False, ripple_r: int = 0) -> None:
    """Draws a crisp modern OS pointer arrow and optional click ripple."""
    if clicking and ripple_r > 0:
        draw.ellipse(
            [(x - ripple_r, y - ripple_r), (x + ripple_r, y + ripple_r)],
            outline=(56, 189, 248, max(40, 230 - ripple_r * 6)),
            width=3,
        )
    poly = [(x, y), (x, y + 22), (x + 6, y + 17), (x + 11, y + 26), (x + 15, y + 24), (x + 10, y + 15), (x + 18, y + 15)]
    draw.polygon(poly, fill=(255, 255, 255, 250), outline=(15, 23, 42, 255))


def render_branded_frame(
    img_path: Path,
    video_title: str,
    chapter_label: str,
    narration_excerpt: str,
    out_png: Path,
    cursor_pos: tuple[int, int] | None = None,
    clicking: bool = False,
    ripple_r: int = 0,
) -> None:
    """Composites a sleek dark glassmorphic header/footer caption bar + optional mouse cursor."""
    base = Image.open(img_path).convert("RGBA").resize((1440, 900), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (1440, 900), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Bottom glassmorphic banner for high-readability marketing context
    draw.rectangle([(0, 770), (1440, 900)], fill=(2, 6, 23, 215))
    draw.line([(0, 770), (1440, 770)], fill=(56, 189, 248, 180), width=3)

    # Chapter pill
    font_pill = load_font(18, bold=True)
    font_title = load_font(26, bold=True)
    font_sub = load_font(18, bold=False)

    draw.rounded_rectangle([(36, 786), (480, 818)], radius=8, fill=(249, 115, 22, 220))
    draw.text((50, 791), chapter_label, font=font_pill, fill=(255, 255, 255, 255))

    draw.text((36, 826), video_title, font=font_title, fill=(248, 250, 252, 255))

    # Truncated tagline
    clean_excerpt = re.sub(r"\s+", " ", narration_excerpt)[:95] + "..."
    draw.text((36, 862), clean_excerpt, font=font_sub, fill=(148, 163, 184, 255))

    # Brand watermark top-right
    draw.rounded_rectangle([(1140, 44), (1414, 82)], radius=10, fill=(15, 23, 42, 210), outline=(56, 189, 248, 150), width=2)
    draw.text((1158, 52), "wisrovi.dev · wOS AI", font=font_pill, fill=(56, 189, 248, 255))

    if cursor_pos is not None:
        draw_cursor(draw, cursor_pos[0], cursor_pos[1], clicking=clicking, ripple_r=ripple_r)

    combined = Image.alpha_composite(base, overlay).convert("RGB")
    combined.save(out_png, quality=92)


async def synth_audio(text: str, out_mp3: Path) -> None:
    communicate = edge_tts.Communicate(text, VOICE, rate="+0%")
    await communicate.save(str(out_mp3))


def get_duration_seconds(ffmpeg_bin: str, media_path: Path) -> float:
    res = subprocess.run(
        [ffmpeg_bin, "-i", str(media_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 0.0
    h, mn, sec = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mn * 60 + sec


# Waypoints (start -> target) for animated mouse cursor per screenshot
CURSOR_PATHS: dict[str, list[tuple[int, int]]] = {
    "01_desktop_overview.png": [(320, 220), (1120, 260), (720, 740), (490, 740)],
    "02_terminal_zsh_and_checks.png": [(260, 680), (610, 730), (420, 560), (720, 740)],
    "03_hardware_drivers_full.png": [(240, 210), (760, 210), (420, 510), (960, 620)],
    "04_file_explorer.png": [(680, 740), (350, 280), (350, 340), (780, 320)],
    "05_calculator_and_notes.png": [(780, 740), (540, 360), (620, 440), (450, 300)],
}


def build_video(ffmpeg: str, spec: dict) -> tuple[Path, float]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_video = OUT_DIR / spec["filename"]
    fps = 12

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        clips: list[Path] = []
        for idx, (img_name, chapter, narration) in enumerate(spec["scenes"], start=1):
            mp3_path = tmp / f"scene_{idx}.mp3"
            clip_path = tmp / f"clip_{idx}.mp4"
            frames_dir = tmp / f"frames_{idx}"
            frames_dir.mkdir()

            asyncio.run(synth_audio(narration, mp3_path))
            audio_dur = max(25.0, get_duration_seconds(ffmpeg, mp3_path) + 0.5)
            total_frames = int(audio_dur * fps) + 2
            waypoints = CURSOR_PATHS.get(img_name, [(300, 300), (900, 400), (600, 700), (400, 250)])

            # Render smooth mouse movement & click ripples across the scene
            for f_i in range(total_frames):
                prog = f_i / max(1, total_frames - 1)
                seg_f = prog * (len(waypoints) - 1)
                seg_idx = min(len(waypoints) - 2, int(seg_f))
                local_t = seg_f - seg_idx
                # Smoothstep easing
                ease = local_t * local_t * (3 - 2 * local_t)
                x0, y0 = waypoints[seg_idx]
                x1, y1 = waypoints[seg_idx + 1]
                cx = int(x0 + (x1 - x0) * ease)
                cy = int(y0 + (y1 - y0) * ease)
                clicking = local_t > 0.85
                ripple = int((local_t - 0.85) / 0.15 * 28) if clicking else 0

                render_branded_frame(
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

    duration = get_duration_seconds(ffmpeg, out_video)
    return out_video, duration


def main() -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    for spec in VIDEOS:
        existing = OUT_DIR / spec["filename"]
        if existing.exists() and get_duration_seconds(ffmpeg, existing) >= 120.0:
            dur = get_duration_seconds(ffmpeg, existing)
            print(f"Skipping existing {existing.name}: {dur:.1f}s", flush=True)
            continue
        path, dur = build_video(ffmpeg, spec)
        print(f"Created {path.name}: {dur:.1f}s ({path.stat().st_size // 1024} KB)", flush=True)
        assert dur >= 120.0, f"Video {path.name} is shorter than 2 minutes ({dur:.1f}s)!"


if __name__ == "__main__":
    main()
