# Zero-Framework Web Desktop in Rust: 10 Apps in 141 KB & 125.1x Faster Calc API
## Architectural Deep Dive: Web desktops don't need 80 MB of React/Electron or slow Python subprocesses. wos-desktop embeds 10 interactive apps in 141,816 B of vanilla HTML5/JS inside a 1,888.6 KB Rust binary—serving /api/calc 125.1x faster than Python.

*By William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Wisrovi Suite*

### 1. The Technical Dilemma
Shipping SPA toolchains inside containerised workspaces breaks offline reproducibility and inflates cold load times, while spawning Python per utility call introduces 47+ ms fork/exec latency.

Zero external CDN/SPA dependencies (0 React/Vue/Angular hits) plus sub-millisecond HTML (0.724 ms p50), notes I/O (0.385-0.445 ms), and arithmetic (0.381 ms vs 47.661 ms Python subprocess, N=30).

![Rust vs Python Subsystem Speedup (125.1x)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/05_rust_125x_calc.png)

### 2. Internal Implementation & Live Verification
Built FROM scratch (no Ubuntu/Debian base), wos-desktop (1,933,936 B / 1,888.6 KB unstripped release; 1,722,872 B stripped in OCI) embeds static/index.html (141,816 B, 10 windows: win-term, win-files, win-browser, win-calc, win-notes, win-hw, win-pkg, win-office, win-apps, win-about) via include_str! and SVG/media assets via include_bytes!. calc.rs runs a recursive-descent scientific parser in 0.381 ms p50, and net.rs enforces literal argv isolation via Command::new('/usr/bin/nmcli').args(...).

```bash
# 1. Launch wOS Desktop (:8899) with CSRF token & test /api/calc
docker run -d --rm -p 8899:8899 --name wos_ui \
  -e WOS_SESSION_TOKEN=wos-demo wisrovi/wos:v0.1.0-desktop
sleep 1 && curl -s -X POST 127.0.0.1:8899/api/calc \
  -H 'X-WOS-Token: wos-demo' \
  -H 'Content-Type: application/json' \
  -d '{"expr":"(128*4)+255/5"}'
# {"bin":"1000110011","hex":"233","oct":"1063","ok":true,"result":563.0}

# 2. Verify zero-framework binary size & clean up
docker exec wos_ui wc -c /usr/local/bin/wos-desktop
docker rm -f wos_ui
# 1722872 B stripped | calc.rs: 0.381 ms p50 (125.1x vs Python)
```

![wOS OCI Image Footprints (MB)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/01_lite_footprints.png)

### 3. Key Engineering Achievements (N=30 Real Data)
1. **10 interactive desktop apps in 141,816 B vanilla HTML5/CSS/JS (0 React/CDN)**
2. **calc.rs recursive-descent parser: 0.381 ms p50 vs 47.661 ms Python (125.1x speedup)**
3. **Literal argv isolation in net.rs rejects metacharacter SSIDs safely (HTTP 400)**

> **Open Technical Question:** When building internal or container admin UIs, do you still default to React/Vite, or is zero-framework HTML + Rust HTTP underrated?

---
*Run it in 10s: `docker run --rm -p 8899:8899 wisrovi/wos:v0.1.0-desktop` · Explore [wisrovi/wOS](https://github.com/wisrovi/wOS) · Cite via https://doi.org/10.5281/zenodo.25716387 · Wisrovi Suite: [wos.wisrovi.dev](https://wos.wisrovi.dev) · [wisrovi.dev](https://wisrovi.dev)*
