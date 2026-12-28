---
title: "Escritorio Web en Rust sin Frameworks: 10 Apps en 141 KB y Calc 125,1x más rápido"
published: false
tags: rust, webdev, opensource, spanish
---

# Escritorio Web en Rust sin Frameworks: 10 Apps en 141 KB y Calc 125,1x más rápido

Un escritorio web no necesita 80 MB de React/Electron ni subprocesos Python lentos. wos-desktop embebe 10 apps en 141.816 B de HTML5/JS puro dentro de un binario Rust de 1.888,6 KB y responde 125,1x más rápido que Python.

*Por William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Suite Wisrovi*

![Aceleración Rust vs Python (125,1x)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/05_rust_125x_calc.png)

## Arquitectura y Compromiso de Diseño
Construido FROM scratch (sin base Ubuntu ni Debian), wos-desktop (1.933.936 B / 1.888,6 KB release; 1.722.872 B stripped en OCI) embebe static/index.html (141.816 B, 10 ventanas) vía include_str! y los iconos SVG/media vía include_bytes!. calc.rs ejecuta un parser científico por descenso recursivo en 0,381 ms p50, y net.rs impone aislamiento literal argv con Command::new('/usr/bin/nmcli').args(...).

Cero dependencias CDN/SPA externas (0 hits de React/Vue/Angular) con entrega submilisegundo de HTML (0,724 ms p50), notas (0,385-0,445 ms) y aritmética (0,381 ms frente a 47,661 ms en subproceso Python, N=30).

![Tamaños de Imagen OCI wOS (MB)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/01_lite_footprints.png)

```bash
# 1. Inicia wOS Desktop (:8899) con token CSRF y prueba /api/calc
docker run -d --rm -p 8899:8899 --name wos_ui \
  -e WOS_SESSION_TOKEN=wos-demo wisrovi/wos:v0.1.0-desktop
sleep 1 && curl -s -X POST 127.0.0.1:8899/api/calc \
  -H 'X-WOS-Token: wos-demo' \
  -H 'Content-Type: application/json' \
  -d '{"expr":"(128*4)+255/5"}'
# {"bin":"1000110011","hex":"233","oct":"1063","ok":true,"result":563.0}

# 2. Verifica el binario sin frameworks y limpia el contenedor
docker exec wos_ui wc -c /usr/local/bin/wos-desktop
docker rm -f wos_ui
# 1722872 B stripped | calc.rs: 0,381 ms p50 (125,1x frente a Python)
```

## Por qué esta arquitectura marca la diferencia
- **10 apps de escritorio en 141.816 B de HTML5/CSS/JS puro (0 React/CDN)**
- **Parser calc.rs por descenso recursivo: 0,381 ms p50 vs 47,661 ms Python (125,1x)**
- **Aislamiento literal argv en net.rs rechaza SSIDs maliciosos de forma segura (HTTP 400)**
- **Entrega HTTP en vivo: index.html en 0,724 ms p50 e iconos SVG en 0,383 ms p50 (N=30)**

**Pregunta para la comunidad:** Al construir consolas administrativas o escritorios embebidos, ¿seguís usando React/Vite por defecto o creéis que HTML puro + HTTP en Rust está infravalorado?

- GitHub: https://github.com/wisrovi/wOS
- Portal Suite Wisrovi: https://wos.wisrovi.dev y https://wisrovi.dev
- DOI Zenodo: https://doi.org/10.5281/zenodo.25716387
