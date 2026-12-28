---
name: wos-editions-lite-python
description: Paridad de shell y diferencias exactas entre wOS Lite (musl estático sin Python), wOS Python 3.15 (+ Python 3.15.3) y wOS Desktop.
---

# Skill: wOS Editions Parity (`Nano` vs `Server` vs `Desktop`)

Define la frontera exacta entre las 3 ediciones oficiales de **wOS**.

## 1. Matriz de Ediciones
| Edición | Puerto SSH | Web | C Runtime | Python 3.15.3 | Terminal Zsh + Herramientas |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **wOS Lite** | `:2224` | No | `musl` estático | **No** | **Sí** (Zsh `5.9` estático + `nano`/`edit` + Rust `musl`) |
| **wOS Python 3.15** | `:2223` | No | `glibc` | **Sí** (`PyO3`, `pip`, `pytest`) | **Sí** (Zsh + `edit` + Rust TUI/CLI) |
| **wOS Desktop** | `:2222` | `:8899` | `glibc` | **Sí** (`PyO3`, `pip`, `pytest`) | **Sí** (Zsh + `edit` + Rust TUI/CLI + GUI REA) |

## 2. Regla Inquebrantable de Paridad
- **`wos-lite` y `wos-python` deben ofrecer la misma experiencia visual de terminal** (Zsh `jonathan`, plugins, `wos fetch`, `wos-tui`, herramientas Rust).
- La **única diferencia funcional** entre `wos-lite` y `wos-python` es **Python 3.15.3** y sus dependencias (`glibc`, `pip`, `wos_sys`, `wos_runtime`).
