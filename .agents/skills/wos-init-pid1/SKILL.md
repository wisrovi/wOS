---
name: wos-init-pid1
description: Estándar de wos-init (PID 1 en Rust), montaje de filesystems virtuales, Dropbear SSH y gestión de servicios en wOS.
---

# Skill: wOS Init (PID 1 en Rust)

`crates/wos-init` actúa como proceso `PID 1` dentro de las imágenes `FROM scratch` de wOS (`wos-lite`, `wos-server`, `wos`).

## 1. Responsabilidades de Arranque
1. Montar `/proc`, `/sys`, `/dev`, `/dev/pts`, `/run` y `/tmp` cuando corresponda en entorno baremetal/contenedor.
2. Generar o cargar claves de host para **Dropbear SSH** en `/etc/dropbear` y autorizar claves públicas en `/root/.ssh`.
3. Lanzar **Dropbear** en el puerto asignado (`:2222` Desktop, `:2223` Server, `:2224` Lite).
4. En edición Desktop (`WOS_HEADLESS != "1"`), iniciar `wos-desktop` en `:8899`.
5. Reapear procesos huérfanos (`waitpid`) y manejar señales `SIGTERM`/`SIGINT` sin dejar zombis.

## 2. Verificación
```bash
cargo test -p wos-init
```
