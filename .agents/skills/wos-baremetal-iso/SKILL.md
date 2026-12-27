---
name: wos-baremetal-iso
description: Construcción de kernel Linux, initramfs, GRUB, sesión Wayland y generación/prueba de ISO booteable en QEMU (baremetal/).
---

# Skill: wOS Baremetal & ISO Builder (`baremetal/`)

Cubre los artefactos de arranque directo en hardware real o máquina virtual QEMU.

## 1. Componentes en `baremetal/`
- `kernel.config`: configuración del kernel Linux para wOS.
- `initramfs_init.sh`: script inicial del initramfs.
- `grub.cfg`: menú de arranque GRUB con splash de marca wOS.
- `wayland_session.sh`: sesión gráfica Wayland en baremetal.
- `build_iso.sh`: empaquetado de imagen ISO booteable en `dist-iso/`.
- `test_qemu.sh`: validación automatizada de arranque en QEMU.
