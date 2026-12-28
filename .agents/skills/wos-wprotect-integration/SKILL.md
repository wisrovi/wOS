---
name: wos-wprotect-integration
description: Integración de wisrovi/wprotect en wOS Python 3.15 para compilar lógica Python a .so (Nuitka --module), cifrar modelos AES-256-GCM y cargar en RAM (memfd_create).
---

# Skill: wOS `wprotect` Integration (`wOS Python 3.15`)

Define cómo aprovechar [`wisrovi/wprotect`](https://github.com/wisrovi/wprotect) sobre **wOS Python 3.15** (que incluye Python 3.15.3) sin engordar `wOS Lite`.

## 1. Arquitectura Recomendada
- **En `wOS Python 3.15`:** usar `wprotect` en modo `--module` (`Nuitka`) para compilar la lógica propietaria Python a `.so` nativos compartiendo una única instancia de Python 3.15.3.
- **Modelos IA en RAM pura:** cifrar pesos `.onnx`/`.pt`/`.safetensors` con `AES-256-GCM` (`WENC\x02`) y descifrar vía `os.memfd_create` (`/proc/self/fd/<fd>`) sin tocar disco ni `/tmp`.
- **Hardening:** `RLIMIT_CORE=(0, 0)`, `prctl(PR_SET_DUMPABLE, 0)` y verificación `Ed25519` de manifiestos antes de arrancar workers.

## 2. Regla sobre `wOS Lite`
- No preinstalar binarios `--onefile` de Python en `wOS Lite` para no romper su ligereza `musl`.
