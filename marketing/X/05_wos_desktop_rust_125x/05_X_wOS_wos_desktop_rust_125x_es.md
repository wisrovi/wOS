🧵 1/3 Un escritorio web no necesita 80 MB React/Electron. FROM scratch (sin base Ubuntu/Debian), wos-desktop embebe 10 apps en 141.816 B HTML5/JS puro (0 React/CDN) vía include_str!/include_bytes! en 1.888,6 KB Rust.

[Adjuntar gráfico: marketing/assets/charts/05_rust_125x_calc.png]

2/3 El parser de descenso recursivo calc.rs tarda 0,381 ms p50 (125,1x vs Python, N=30) y net.rs usa aislamiento literal argv (HTTP 400 en SSIDs maliciosos). ¿React/Vite por defecto? Prueba: docker run --rm wisrovi/wos:v0.1.0-desktop wos hw scan

[Adjuntar gráfico: marketing/assets/charts/01_lite_footprints.png]

3/3 MIT · wOS · Suite Wisrovi (Wisrovi)
📦 docker run --rm wisrovi/wos:v0.1.0-desktop wos -h
⭐ https://github.com/wisrovi/wOS
🌐 https://wos.wisrovi.dev https://wisrovi.dev
📄 https://doi.org/10.5281/zenodo.25716387
🆔 https://orcid.org/0009-0005-0710-1861
#Rust #SinFrameworks #Rendimiento #SuiteWisrovi
