🧵 1/3 Web desktops don't need 80 MB React/Electron. Built FROM scratch (no Ubuntu/Debian base), wos-desktop embeds 10 apps in 141,816 B vanilla HTML5/JS (0 React/CDN) via include_str!/include_bytes! in 1,888.6 KB Rust.

[Attach chart: marketing/assets/charts/05_rust_125x_calc.png]

2/3 calc.rs recursive-descent parser runs in 0.381 ms p50 (125.1x vs Python, N=30) & net.rs uses literal argv isolation (HTTP 400 on malicious SSIDs). Still defaulting to React/Vite? Try: docker run --rm wisrovi/wos:v0.1.0-desktop wos hw scan

[Attach chart: marketing/assets/charts/01_lite_footprints.png]

3/3 MIT · wOS · Suite Wisrovi (Wisrovi)
📦 docker run --rm wisrovi/wos:v0.1.0-desktop wos -h
⭐ https://github.com/wisrovi/wOS
🌐 https://wos.wisrovi.dev https://wisrovi.dev
📄 https://doi.org/10.5281/zenodo.25716387
🆔 https://orcid.org/0009-0005-0710-1861
#Rust #ZeroFramework #Performance #WisroviSuite
