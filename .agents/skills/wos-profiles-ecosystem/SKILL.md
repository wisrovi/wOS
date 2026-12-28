---
name: wos-profiles-ecosystem
description: Perfiles declarativos en profiles/*.toml y servidor FastMCP/JSON-RPC wos-mcp (python/wos_runtime/mcp_server.py) para Suite Wisrovi, NeuralForgeAI, ESP32-AURA, Data Fabric y ProcessAudio.
---

# Skill: wOS Ecosystem Profiles (`profiles/*.toml`) & `wos-mcp`

## 1. Perfiles Declarativos (`profiles/*.toml`)
Cargados por `wos-tui`, `wos run` y `python/wos_runtime/profiles.py` (`load_profiles`, `validate_profile_hardware`):
- `suite-wisrovi.toml`: ecosistema base de librerías Python y servidores MCP.
- `neuralforge-mlops.toml`: plataforma distribuida de entrenamiento Vision/YOLO (`NeuralForgeAI`).
- `esp32-aura-iot.toml`: integración con nodos domóticos `ESP32-C6` / `AURA` (`cdc_acm`, `cp210x`).
- `data-fabric.toml`: servicios de persistencia y mensajería (`wkafka`, `wredis`, `wpostgresql`, `wsqlite`).
- `process-audio.toml`: pipeline DSP y espectrogramas (`ProcessAudio` + ALSA).

## 2. Servidor MCP Nativo (`python/wos_runtime/mcp_server.py`)
`wos-mcp` implementa **Model Context Protocol (JSON-RPC 2.0 sobre `stdio`)** conectado directamente a `wos_sys` (`PyO3`):
- `initialize` (`protocolVersion: "2024-11-05"`) y `tools/list`.
- **Herramientas expuestas (`tools/call`):**
  - `wos_system_status`: estado de `wOS`, Python `3.15.3`, drivers activos y readiness.
  - `wos_scan_hardware`: escaneo en vivo vía `wos_sys.scan_hardware()`.
  - `wos_check_project`: valida si el hardware/drivers del host cumplen un perfil en `profiles/*.toml` (rechazando nombres inválidos con error JSON-RPC `-32602`).
