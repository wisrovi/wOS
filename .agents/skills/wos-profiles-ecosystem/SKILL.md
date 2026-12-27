---
name: wos-profiles-ecosystem
description: Perfiles declarativos de ecosistema en profiles/*.toml para Suite Wisrovi, NeuralForgeAI, ESP32-AURA, Data Fabric y ProcessAudio.
---

# Skill: wOS Ecosystem Profiles (`profiles/*.toml`)

Los archivos en `profiles/` definen los entornos y proyectos oficiales cargados por `wos-tui` y `wos-pkg`:

- `suite-wisrovi.toml`: ecosistema base de librerías Python y servidores MCP.
- `neuralforge-mlops.toml`: plataforma distribuida de entrenamiento Vision/YOLO (`NeuralForgeAI`).
- `esp32-aura-iot.toml`: integración con nodos domóticos `ESP32-C6` / `AURA`.
- `data-fabric.toml`: servicios de persistencia y mensajería (`wkafka`, `wredis`, `wpostgresql`, `wsqlite`).
- `process-audio.toml`: pipeline DSP y espectrogramas (`ProcessAudio`).
