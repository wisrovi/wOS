🧵 1/3 Descifrar .onnx/.pt en /tmp expone modelos en disco. FROM scratch (sin base Ubuntu/Debian), wOS Python 3.15.3 verifica Ed25519 + AES-256-GCM (WENC\x02) en os.memfd_create(2) RAM (/proc/self/fd): 0B en disco.

[Adjuntar gráfico: marketing/assets/charts/04_memfd_32mb_p99.png]

2/3 Con RLIMIT_CORE=(0,0) y PR_SET_DUMPABLE=0, memfd 32 MB acaba en 94,638 ms p99 vs 124,509 ms en /tmp (11,9x menos jitter, N=30). ¿Cómo evitáis volcados /tmp? Prueba: docker run --rm wisrovi/wos:v0.1.0-python3.15 wos hw scan

[Adjuntar gráfico: marketing/assets/charts/03_mcp_stdio_latency.png]

3/3 MIT · wOS · Suite Wisrovi (Wisrovi)
📦 docker run --rm wisrovi/wos:v0.1.0-python3.15 wos -h
⭐ https://github.com/wisrovi/wOS
🌐 https://wos.wisrovi.dev https://wisrovi.dev
📄 https://doi.org/10.5281/zenodo.25716646
🆔 https://orcid.org/0009-0005-0710-1861
#EdgeAI #Ciberseguridad #Linux #memfd #SuiteWisrovi
