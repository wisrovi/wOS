# Escritorio Web en Rust sin Frameworks: 10 Apps en 141 KB y Calc 125,1x más rápido
## Inmersión Arquitectónica: Un escritorio web no necesita 80 MB de React/Electron ni subprocesos Python lentos. wos-desktop embebe 10 apps en 141.816 B de HTML5/JS puro dentro de un binario Rust de 1.888,6 KB y responde 125,1x más rápido que Python.

*Por William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Suite Wisrovi*

### 1. El Dilema Técnico
Meter toolchains SPA dentro de contenedores rompe la reproducibilidad offline e infla la carga inicial, mientras lanzar Python por petición añade >47 ms de latencia fork/exec.

Cero dependencias CDN/SPA externas (0 hits de React/Vue/Angular) con entrega submilisegundo de HTML (0,724 ms p50), notas (0,385-0,445 ms) y aritmética (0,381 ms frente a 47,661 ms en subproceso Python, N=30).

![Aceleración Rust vs Python (125,1x)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/05_rust_125x_calc.png)

### 2. Implementación Interna y Verificación en Vivo
Construido FROM scratch (sin base Ubuntu ni Debian), wos-desktop (1.933.936 B / 1.888,6 KB release; 1.722.872 B stripped en OCI) embebe static/index.html (141.816 B, 10 ventanas) vía include_str! y los iconos SVG/media vía include_bytes!. calc.rs ejecuta un parser científico por descenso recursivo en 0,381 ms p50, y net.rs impone aislamiento literal argv con Command::new('/usr/bin/nmcli').args(...).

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

![Tamaños de Imagen OCI wOS (MB)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/01_lite_footprints.png)

### 3. Logros Clave de Ingeniería (Datos Reales N=30)
1. **10 apps de escritorio en 141.816 B de HTML5/CSS/JS puro (0 React/CDN)**
2. **Parser calc.rs por descenso recursivo: 0,381 ms p50 vs 47,661 ms Python (125,1x)**
3. **Aislamiento literal argv en net.rs rechaza SSIDs maliciosos de forma segura (HTTP 400)**

> **Pregunta Técnica Abierta:** Al construir consolas administrativas o escritorios embebidos, ¿seguís usando React/Vite por defecto o creéis que HTML puro + HTTP en Rust está infravalorado?

---
*Pruébalo en 10s: `docker run --rm -p 8899:8899 wisrovi/wos:v0.1.0-desktop` · Explora [wisrovi/wOS](https://github.com/wisrovi/wOS) · Cita vía https://doi.org/10.5281/zenodo.25716387 · Suite Wisrovi: [wos.wisrovi.dev](https://wos.wisrovi.dev) · [wisrovi.dev](https://wisrovi.dev)*
