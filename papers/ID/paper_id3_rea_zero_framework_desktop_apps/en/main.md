# Zero-Framework Web Desktop Architecture in wOS: Footprint and HTTP Serving Analysis of a 10-App Vanilla Workspace

**Author:** William Steve Rodriguez Villamizar (`wisrovi-suit`, Badajoz, Extremadura, Spain, `wisrovi.rodriguez@gmail.com`)

## Abstract
Browser-accessible container desktops frequently ship multi-megabyte JavaScript framework bundles (React, Vue, Angular, or Electron wrappers) and external CDN dependencies, inflating cold-load payloads and breaking offline reproducibility. This paper evaluates the zero-framework web desktop architecture of `wOS` (`wos-desktop`), which distills ten interactive desktop applications (`win-about`, `win-apps`, `win-browser`, `win-calc`, `win-files`, `win-hw`, `win-notes`, `win-office`, `win-pkg`, and `win-term`) into a single self-contained HTML5/CSS/JS document ($141{,}816\text{ bytes}$, $2{,}192$ lines) embedded inside a $1{,}888.6\text{ KB}$ Rust binary. Static dependency auditing confirms zero references to external UI frameworks or public CDNs, relying solely on local `xterm.min.js` assets for PTY rendering. Across $N=30$ live HTTP requests per resource against `wos-desktop`, `index.html` ($141{,}831\text{ bytes}$) serves in $0.724\text{ ms}$ median ($11.971\text{ ms}$ p95), SVG icons serve in $0.383\text{ ms}$ median, and `/api/notes` responds in $0.474\text{ ms}$ median.

**Keywords:** Zero-Framework Web UI, Embedded Desktop, Rust HTTP Server, Tail Latency, Static Asset Audit, wOS.

## I. Introduction
Modern developer platforms increasingly deliver graphical workspaces over HTTP so users can inspect files, terminals, and telemetry from any browser `[taivalsaari2017web]`. However, conventional web desktops rely on heavy Single-Page Application (SPA) toolchains, megabyte-scale dependency trees, and runtime CDN fetches, which introduce supply-chain fragility and latency spikes in air-gapped or containerised environments `[dean2013tail]`.

In `wOS` `[wos_repo_2026]`, the `wos-desktop` Rust daemon `[matsakis2014rust]` embeds the entire desktop frontend directly into the binary via `include_bytes!` and serves it over standard HTTP `[rfc9110_http]` without Node.js, npm, or external CDNs. This design eliminates build-time transpilation, prevents version drift between backend and frontend artifacts, and guarantees deterministic offline startup inside containerised or bare-metal deployments.

This paper audits the static asset footprint of this 10-window workspace and benchmarks its live HTTP serving performance against a compiled release binary.

### A. Track Justification: Research and Development (I+D)
This study qualifies as **Research and Development (I+D)** rather than pure Development (D) because it systematically audits zero-framework dependency invariants across the full frontend corpus, quantifies payload decomposition across HTML, SVG, raster, and terminal-vendor layers, and empirically evaluates $N=30$ HTTP serving distributions (min, mean, standard deviation, p50, p95, p99, and max) against a live compiled `wos-desktop` instance. It does not claim I+D+i because vanilla DOM manipulation and embedded HTTP static serving are established web systems techniques rather than new rendering algorithms.

## II. Related Work
Taivalsaari and Mikkonen `[taivalsaari2017web]` examined the tension between programmable web runtimes and dependency bloat in resource-constrained environments, highlighting how client-side framework stacks complicate long-term maintainability. Dean and Barroso `[dean2013tail]` demonstrated that tail latency at the 95th and 99th percentiles governs perceived responsiveness in interactive services, making full distribution reporting essential even for lightweight local servers. Matsakis and Klock `[matsakis2014rust]` detailed Rust's ownership model and zero-cost abstractions for low-overhead systems servers, while RFC 9110 `[rfc9110_http]` defines the stateless HTTP semantics leveraged by `wos-desktop` to serve static assets and JSON API routes.

## III. Zero-Framework Workspace Architecture
Static inspection of `wOS/python/wos_runtime/static/index.html` identifies exactly ten distinct window containers (`window_count = 10`): `win-about`, `win-apps`, `win-browser`, `win-calc`, `win-files`, `win-hw`, `win-notes`, `win-office`, `win-pkg`, and `win-term`. Each window is declared as a `<section class="win">` element with explicit initial geometry and visibility state, orchestrated by vanilla DOM event handlers without virtual-DOM diffing or external state stores.

**Table I: Verified Static Asset Breakdown in `wos-desktop`.**

| Asset / Category | Size (Bytes) | Notes |
| --- | ---: | --- |
| `index.html` | 141,816 | 2,192 lines, 10 windows |
| `wallpaper.png` | 126,464 | Desktop background |
| `splash.gif` | 47,745 | Boot splash animation |
| `icons/` (11 files) | 10,759 | 10 SVG icons + README |
| `logo.svg` | 1,070 | Vector brand mark |
| `vendor/` (3 files) | --- | `xterm.min.js`, `css`, `addon-fit` |

Table I summarizes the static asset inventory. Excluding the vendored terminal assets (`xterm.min.js`, `xterm.min.css`, and `addon-fit.min.js`), the audited static payload totals $327{,}854\text{ bytes}$ ($320.2\text{ KB}$), with `index.html` accounting for $43.3\%$ of that footprint and `wallpaper.png` accounting for $38.6\%$. All 11 files in `icons/` (`browser.svg`, `calc.svg`, `files.svg`, `hardware.svg`, `launcher.svg`, `notes.svg`, `office.svg`, `packages.svg`, `refresh.svg`, `terminal.svg`, and `README.md`) together occupy $10{,}759\text{ bytes}$.

**Table II: 10-Window DOM Inventory and Capability Mapping in `index.html`.**

| Window ID | Initial State | Default Geometry (px) | Desktop Application Role |
| --- | --- | --- | --- |
| `win-hw` | Visible | $580 \times 390$ (top 16, left 230) | Hardware & Linux Kernel Drivers (`wos-hw`) |
| `win-apps` | Visible | $500 \times 390$ (top 16, left 820) | Wisrovi Ecosystem Launcher |
| `win-term` | Visible | $690 \times 332$ (top 422, left 220) | wOS Terminator Multi-Panel PTY (`xterm.js`) |
| `win-files` | Hidden | $1080 \times 590$ (top 40, left 110) | wOS Navigator Split-View File Explorer |
| `win-calc` | Hidden | $420 \times 610$ (top 48, left 390) | wOS Calc Desktop Calculator |
| `win-notes` | Hidden | $700 \times 490$ (top 70, left 210) | wOS Notepad++ Multi-Tab Editor |
| `win-about` | Hidden | $600 \times 500$ (top 68, left 320) | System Settings & About wOS |
| `win-browser` | Hidden | $1020 \times 580$ (top 40, left 120) | wOS Brave Private Browser with Shields |
| `win-pkg` | Hidden | $880 \times 540$ (top 52, left 190) | wOS App Center Package Manager (`wos-pkg`) |
| `win-office` | Hidden | $980 \times 560$ (top 44, left 140) | wOS Office Suite (Writer, Calc, Impress) |

Table II maps all ten window containers extracted from `index.html`. Three core workspace panels (`win-hw`, `win-apps`, and `win-term`) render visible on initial load, while seven specialized applications remain hidden until invoked from the launcher or taskbar.

**Table III: Automated Framework and CDN Keyword Audit on `index.html`.**

| Pattern | Category | Regex Hits |
| --- | --- | ---: |
| `react` | SPA Framework | 0 |
| `vuejs` | SPA Framework | 0 |
| `angular` | SPA Framework | 0 |
| `svelte` | SPA Framework | 0 |
| `webpack` | JS Bundler | 0 |
| `cdn.jsdelivr` | Public CDN | 0 |
| `unpkg.com` | Public CDN | 0 |

As documented in Table III, automated case-insensitive regular expression scanning across all $2{,}192$ lines of `index.html` confirms `0` hits for major SPA frameworks, bundlers, and public CDNs.

![Figure 1: Static payload size breakdown (KB) for the zero-framework wOS web desktop.](figures/fig1_static_payload.pdf)

## IV. Experimental Setup
All measurements were performed at git commit `03489b3` against the release binary `wOS/target/release/wos-desktop` compiled with `rustc 1.88.0 (6b00bc388 2025-06-23)` on `Linux-7.0.0-42-generic-x86_64-with-glibc2.39` (kernel `7.0.0-42-generic`, `x86_64`). The daemon was bound to localhost port `18993` with `WOS_STATE_DIR=/tmp/wos_bench_id3`.

A Python instrumentation harness (`evidencias/bench_paper_id3.py`) issued $N=30$ sequential HTTP `GET` requests to five representative endpoints: `/`, `/static/wallpaper.png`, `/static/logo.svg`, `/api/notes`, and `/static/icons/calc.svg`. Each request used `urllib.request.urlopen` with a $3.0\text{ s}$ timeout, verifying HTTP `200` status codes, exact response byte counts, and wall-clock latencies via `time.perf_counter()`. Summary statistics (`min`, `mean`, `std`, `p50`, `p95`, `p99`, and `max`) and environment metadata are persisted in `evidencias/bench_paper_id3.json` and `evidencias/environment.json`.

## V. Empirical Results
Table IV summarizes the measured HTTP serving latencies across all five endpoints ($N=30$ each). Every request returned HTTP `200` with exact byte-length parity across all iterations.

**Table IV: Live `wos-desktop` HTTP Serving Latency Distribution ($N=30$, ms).**

| Endpoint | Bytes | Min | Mean | Std | p50 | p95 | p99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `/static/icons/calc.svg` | 1,021 | 0.305 | 0.498 | 0.462 | 0.383 | 0.979 | 2.853 | 2.853 |
| `/api/notes` | 14 | 0.318 | 0.727 | 0.716 | 0.474 | 2.862 | 3.244 | 3.244 |
| `/static/logo.svg` | 1,070 | 0.405 | 0.939 | 1.043 | 0.558 | 4.078 | 4.992 | 4.992 |
| `/` (`index.html`) | 141,831 | 0.389 | 2.097 | 3.995 | 0.724 | 11.971 | 19.740 | 19.740 |
| `/static/wallpaper.png` | 126,464 | 0.420 | 2.752 | 2.506 | 2.116 | 9.745 | 10.331 | 10.331 |

![Figure 2: Median (p50) and 95th-percentile (p95) HTTP serving latencies across five wos-desktop endpoints (N=30).](figures/fig2_http_latency.pdf)

As shown in Fig. 2 and Fig. 3, small vector assets (`calc.svg` at $1{,}021\text{ bytes}$, `logo.svg` at $1{,}070\text{ bytes}$) and JSON API responses (`/api/notes` at $14\text{ bytes}$) maintain sub-millisecond medians ($0.383\text{--}0.558\text{ ms}$) and low standard deviations ($0.462\text{--}1.043\text{ ms}$). The complete $141{,}831\text{ byte}$ workspace shell (`index.html`) serves in $0.724\text{ ms}$ median ($2.097\text{ ms}$ mean, $11.971\text{ ms}$ p95, $19.740\text{ ms}$ p99), while the $126{,}464\text{ byte}$ `wallpaper.png` exhibits a $2.116\text{ ms}$ median ($9.745\text{ ms}$ p95, $10.331\text{ ms}$ p99).

![Figure 3: 99th-percentile (p99) HTTP tail latency across desktop static assets and API routes (N=30).](figures/fig3_p99_tails.pdf)

## VI. Discussion and Threats to Validity
Delivering ten interactive desktop windows in $141.8\text{ KB}$ of vanilla HTML/CSS/JS avoids build-time transpilation and achieves sub-millisecond median server delivery for four of the five benchmarked routes. Embedding assets directly inside the Rust binary trades granular HTTP cache invalidation for atomic deployment: updating any window requires rebuilding `wos-desktop`, whereas cold-start consistency is guaranteed without external asset servers.

**Internal Validity:** Sequential localhost HTTP requests isolate server serialization and loopback socket overhead without browser DOM layout or JavaScript parse timing. With $N=30$ iterations, the empirical p99 and max values coincide by construction. **External Validity:** Network round-trip times over WAN links will add transport latency proportional to payload size ($141.8\text{ KB}$ HTML plus $126.5\text{ KB}$ wallpaper). **Construct Validity:** Keyword scanning verifies absence of major SPA frameworks and CDNs in `index.html`, while `xterm.min.js`, `xterm.min.css`, and `addon-fit.min.js` remain intentionally vendored locally for ANSI/VT100 terminal emulation.

## VII. Conclusion
This paper audited and benchmarked the zero-framework web desktop of `wOS`. Static analysis confirms 10 interactive application windows in $141{,}816\text{ bytes}$ ($2{,}192$ lines) with zero external framework or CDN dependencies, while live $N=30$ benchmarks verify $0.724\text{ ms}$ median HTML delivery and $0.383\text{--}2.116\text{ ms}$ median asset serving across all tested routes.

## References
- `[wos_repo_2026]` William Steve Rodriguez Villamizar, *wOS: Zero-Base Polyglot Container and Bare-Metal Operating System*, https://github.com/wisrovi/wOS, 2026.
- `[matsakis2014rust]` Nicholas D. Matsakis and Felix S. Klock II, "The Rust Language," *Proc. ACM SIGAda HILT*, pp. 103--104, 2014.
- `[dean2013tail]` Jeffrey Dean and Luiz André Barroso, "The Tail at Scale," *Communications of the ACM*, vol. 56, no. 2, pp. 74--80, 2013.
- `[rfc9110_http]` Roy T. Fielding, Mark Nottingham, and Julian Reschke, *RFC 9110: HTTP Semantics*, IETF, 2022.
- `[taivalsaari2017web]` Antero Taivalsaari and Tommi Mikkonen, "A Roadmap to the Programmable World: Software Challenges in the IoT Era," *IEEE Software*, vol. 34, no. 1, pp. 72--80, 2017.
