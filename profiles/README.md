# `profiles/` — Manifiestos de Proyectos Wisrovi

Cada archivo `.toml` define los requisitos de hardware, drivers preferidos y paquetes Python para los proyectos históricos de Wisrovi:

- `suite-wisrovi.toml`: Núcleo de 23 paquetes PyPI y orquestador `wpipe`.
- `neuralforge-mlops.toml`: `NeuralForgeAI` / `wyolo` (requiere GPU/CUDA).
- `process-audio.toml`: `ProcessAudio` DSP/FFT (requiere tarjeta ALSA).
- `esp32-aura-iot.toml`: `ESP32-AURA` (requiere puertos USB/UART `cdc_acm`/`cp210x`/`ch341`).
- `data-fabric.toml`: `wkafka`, `wredis`, `wpostgresql`, `wclickhouse`, `wmongo`, `wsqlite`.

```mermaid
flowchart LR
    TOML["profiles/*.toml"] --> VAL["Hardware Gate (Rust wos_sys)"] --> WORK["Workload Wisrovi"]

    style TOML fill:#1e293b,color:#fff,stroke:#eab308,stroke-width:2px
    style VAL fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style WORK fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```
