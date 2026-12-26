# `media/` — Capturas Reales y Vídeo Promocional Narrado de wOS

Contiene los pantallazos reales del escritorio gráfico **wOS 0.1.0** (`http://localhost:8899`) y el vídeo promocional narrado en español (`wOS_promo_narrado.mp4`):

- [`01_desktop_overview.png`](01_desktop_overview.png)
- [`02_terminal_zsh_and_checks.png`](02_terminal_zsh_and_checks.png)
- [`03_hardware_drivers_full.png`](03_hardware_drivers_full.png)
- [`wOS_promo_narrado.mp4`](wOS_promo_narrado.mp4)

```mermaid
flowchart LR
    GUI["wOS Desktop (:8899)"] -->|"Chrome DevTools"| PNG["3 Pantallazos Reales"]
    PNG -->|"edge-tts + ffmpeg"| MP4["wOS_promo_narrado.mp4"]

    style GUI fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style PNG fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style MP4 fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```
