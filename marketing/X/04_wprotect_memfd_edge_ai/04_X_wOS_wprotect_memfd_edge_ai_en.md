🧵 1/3 Decrypting .onnx/.pt into /tmp leaks IP on disk. Built FROM scratch (no Ubuntu/Debian base), wOS Python 3.15.3 verifies Ed25519 + AES-256-GCM (WENC\x02) directly into os.memfd_create(2) RAM (/proc/self/fd): 0B on disk.

[Attach chart: marketing/assets/charts/04_memfd_32mb_p99.png]

2/3 With RLIMIT_CORE=(0,0) & PR_SET_DUMPABLE=0, 32 MB memfd finishes in 94.638 ms p99 vs 124.509 ms /tmp disk (11.9x less jitter, N=30). How do you block /tmp extraction? Try: docker run --rm wisrovi/wos:v0.1.0-python3.15 wos hw scan

[Attach chart: marketing/assets/charts/03_mcp_stdio_latency.png]

3/3 MIT · wOS · Suite Wisrovi (Wisrovi)
📦 docker run --rm wisrovi/wos:v0.1.0-python3.15 wos -h
⭐ https://github.com/wisrovi/wOS
🌐 https://wos.wisrovi.dev https://wisrovi.dev
📄 https://doi.org/10.5281/zenodo.25716646
🆔 https://orcid.org/0009-0005-0710-1861
#EdgeAI #CyberSecurity #Linux #memfd #WisroviSuite
