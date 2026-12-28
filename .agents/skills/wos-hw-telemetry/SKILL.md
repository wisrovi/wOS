---
name: wos-hw-telemetry
description: Escáner nativo de hardware en Rust (crates/wos-hw) y bindings PyO3 (crates/wos-sys) para CPU, RAM, GPU, NICs, ALSA y ESP32.
---

# Skill: wOS Hardware Telemetry (`wos-hw` & `wos-sys`)

Provee detección de hardware real sin datos simulados para CLI, TUI, Desktop y Python.

## 1. Métricas Soportadas (`crates/wos-hw`)
- **CPU:** modelo, núcleos y arquitectura desde `/proc/cpuinfo`.
- **Memoria:** RAM total y usada desde `/proc/meminfo`.
- **GPU:** detección vía `nvidia-smi` o PCIe `/sys/bus/pci/devices` (fallback limpio si no hay driver NVIDIA).
- **Red:** interfaces en `/sys/class/net` con conteo de NICs activas (`UP`).
- **Audio & IoT:** tarjetas ALSA (`/proc/asound`) y dispositivos USB/ESP32 en `/dev/ttyUSB*` / `/dev/ttyACM*`.

## 2. Bindings Python (`crates/wos-sys`)
- Compilado con `maturin build --release -m crates/wos-sys/Cargo.toml` en `wos-python` y `wos` Desktop.
- Prohibido compilar `wos-sys` en `wos-lite` (sin Python).
