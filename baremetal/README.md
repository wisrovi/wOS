# `baremetal/` — Fase 4: Constructor de ISO Booteable

Empaqueta el mismo rootfs validado en Docker (`Rust wos-init` + `Python 3.15.3` + `wos-hw`) dentro de un `initrd.img` con configuración de **GRUB** y fragmento `kernel.config` para arrancar **wOS** directamente en hardware x86_64 (UEFI/BIOS).

```mermaid
flowchart LR
    IMG["Docker wisrovi/wos:0.1.0"] -->|"docker export"| INITRD["initrd.img + /init"]
    INITRD -->|"grub-mkrescue"| ISO["wos-0.1.0-x86_64.iso"]

    style IMG fill:#1e293b,color:#fff,stroke:#2496ed,stroke-width:2px
    style INITRD fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style ISO fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```
