# `wos-browser` — Navegador Web Nativo en Rust para wOS

Motor de navegación web construido desde cero en **Rust** (`wos-browser`):

- **Seguridad:** Solo permite esquemas `http://` y `https://` (bloquea `file://`, `javascript:`, etc.).
- **Parser HTML nativo en Rust:** Extrae título, texto legible y enlaces resueltos (`<a href>`).
- **Doble uso:** Binario CLI `/usr/local/bin/wos-browser <url>` en terminal/SSH y backend gráfico `POST /api/browse` dentro de `wos-desktop` (`🌐 Navegador`).

```mermaid
flowchart LR
    URL["URL (http/https)"] --> FETCH["wos-browser (Rust)"] --> PARSE["Parser HTML + Enlaces"]
    PARSE --> CLI["Terminal / SSH"]
    PARSE --> GUI["wOS Desktop (:8899)"]

    style URL fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style FETCH fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style PARSE fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style CLI fill:#1e293b,color:#fff,stroke:#94a3b8,stroke-width:2px
    style GUI fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```
