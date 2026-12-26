# `media/marketing/` — Serie de 10 Vídeos de Marketing Narrados

Vídeos promocionales en español (`1440×900`, H.264/AAC) mostrando el escritorio real de **wOS 0.1.0**, movimiento de ratón, clics animados sobre iconos propios y narración enfocada en el ecosistema **Wisrovi** y la era de los **Agentes de IA**:

### Serie 1 — Visión, Arquitectura y Agentes de IA (>2 min c/u)
| Vídeo | Duración | Enfoque |
| :--- | :--- | :--- |
| [`01_wOS_Manifiesto_Desde_Cero.mp4`](01_wOS_Manifiesto_Desde_Cero.mp4) | 131.8 s | Base `FROM scratch`, Rust PID 1 + Python 3.15.3 |
| [`02_wOS_Drivers_Hardware_Real.mp4`](02_wOS_Drivers_Hardware_Real.mp4) | 122.2 s | `wos-hw`, GPU NVIDIA CUDA (4096 MB), 7× ESP32, ALSA y Red |
| [`03_wOS_Agentes_MCP_y_Suite_Wisrovi.mp4`](03_wOS_Agentes_MCP_y_Suite_Wisrovi.mp4) | 129.1 s | Suite Wisrovi (23 paquetes), perfiles TOML y `wos-mcp` |
| [`04_wOS_Escritorio_Moderno_y_Zsh.mp4`](04_wOS_Escritorio_Moderno_y_Zsh.mp4) | 125.0 s | Escritorio glassmorphic, Archivos, Calculadora, Notas y Zsh (`jonathan`) |
| [`05_wOS_Futuro_BareMetal_y_Vision.mp4`](05_wOS_Futuro_BareMetal_y_Vision.mp4) | 125.0 s | Hoja de ruta bare-metal: Kernel LTS, Wayland en Rust y particiones A/B |

### Serie 2 — Demostración Interactiva por Aplicación (Escritorio Limpio → App en Uso)
| Vídeo | Aplicación |
| :--- | :--- |
| [`06_App_wOS_Browser_wisrovi_dev.mp4`](06_App_wOS_Browser_wisrovi_dev.mp4) | `wOS Browser` en Rust navegando a `https://wisrovi.dev` |
| [`07_App_wOS_Pkg_wpokemon_kids.mp4`](07_App_wOS_Pkg_wpokemon_kids.mp4) | `wOS Store (wos-pkg)` en Rust con `wpokemon-kids` instalable bajo demanda |
| [`08_App_wOS_Navigator.mp4`](08_App_wOS_Navigator.mp4) | `wOS Navigator` en Rust: carpetas, editor y Terminal aquí |
| [`09_App_Terminal_Zsh_Jonatan.mp4`](09_App_Terminal_Zsh_Jonatan.mp4) | Terminal `zsh` (`jonathan`) ejecutando `wos version`, `wos-pkg` y `wos hw check` |
| [`10_App_Calculadora_y_Notas.mp4`](10_App_Calculadora_y_Notas.mp4) | Calculadora (parser Rust) y Bloc de Notas persistente |

```mermaid
flowchart LR
    PNG["Capturas Reales wOS"] -->|"Cursor + Clicks + Captions"| MP4["10 Vídeos Marketing (Serie 1 + Serie 2)"]

    style PNG fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style MP4 fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```
