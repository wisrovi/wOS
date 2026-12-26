# `wos-hw` — Motor de Descubrimiento de Hardware y Drivers

Escanea `/sys` y `/proc` en Linux para identificar dispositivos reales y el **driver de kernel enlazado** (`DRIVER=...`) en 6 subsistemas: PCIe (`pci.rs`), USB (`usb.rs`), Serie/IoT (`serial.rs`), GPU/CUDA (`gpu.rs`), Audio ALSA (`audio.rs`), Red (`net.rs`) y Almacenamiento (`block.rs`).

```mermaid
flowchart TD
    SYS["/sys + /proc + nvidia-smi"] --> SCAN["wos_hw::scan_all()"]
    SCAN --> MAN["HardwareManifest + ReadinessSummary"]

    style SYS fill:#1e293b,color:#fff,stroke:#94a3b8,stroke-width:2px
    style SCAN fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style MAN fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```
