# Single-Binary Embedded Web Desktops in Rust: HTTP/WebSocket PTY Multiplexing, Per-Boot CSRF Tokens, and Path Confinement

**Author:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
*AI Leader & Solutions Architect, wisrovi-suit* (https://github.com/wisrovi/w-cli)  
Badajoz, Extremadura, Spain  
wisrovi.rodriguez@gmail.com

## Abstract
Remote container and appliance operating systems commonly rely on heavyweight X11/VNC stacks or multi-service Node.js/Python web servers that inflate image footprints and expose unguarded filesystem APIs. We present **wos-desktop**, a single $1.84$ MiB ($1{,}933{,}936$-byte) Rust HTTP/1.1 and WebSocket server in **wOS** that embeds its entire HTML/JS/SVG/xterm.js frontend at compile time, multiplexes live `/bin/sh` pseudo-terminals over RFC 6455 WebSockets, enforces per-boot `X-WOS-Token` CSRF validation on all state-mutating endpoints, and confines file operations to whitelisted roots. Across $N=30$ real requests on an 8-core host, pure-Rust endpoints (`/`, `/api/calc`, CSRF rejection, and traversal blocking) respond in $0.305$–$0.357$ ms median latency, scaling to $3{,}040.92$ req/s at $25$ concurrent clients ($1.943$ ms $p_{50}$, $3.612$ ms $p_{99}$), while an explicit Python-bridged endpoint (`/api/status`) exposes a $139\times$ ($42.830$ ms) process-spawn cost.

**Index Terms:** Rust, Embedded Web Server, WebSocket PTY, CSRF Protection, Path Confinement, wOS

## I. Introduction
Headless Linux appliances and container workspaces frequently require an interactive graphical shell without installing an X11 display server, Wayland compositor, or Electron runtime. Serving a browser-based desktop directly from a compiled systems binary eliminates external web-root synchronization bugs and reduces memory overhead, provided that pseudo-terminal (PTY) multiplexing [1], cross-site request forgery (CSRF) defense [2], and filesystem confinement are enforced inside the server itself.

In **wOS**, `crates/wos-desktop` implements this model as a multi-threaded Rust [3], [4] server listening on port `8899`. All frontend assets—including `index.html`, ten custom SVG icons, `xterm.min.js`, and `addon-fit.min.js`—are compiled directly into the executable via `include_str!` and `include_bytes!`, yielding a self-contained $1{,}933{,}936$-byte binary.

**Track Justification (I+D — Investigación y Desarrollo):** This paper qualifies as Research and Development (**I+D**) because it formulates and empirically resolves non-trivial systems-security and concurrency trade-offs: (i) quantifying the exact latency penalty between pure-Rust in-process handlers and Python-bridged status calls, (ii) measuring sub-millisecond CSRF and path-confinement enforcement under concurrent load, and (iii) isolating the architectural requirements for zero-external-asset embedded web desktops.

We investigate three research questions:
- **RQ1 (Pure-Rust vs. Bridged Latency):** How do pure-Rust embedded handlers compare in $N=30$ latency against Python-bridged (`/api/status`) and `sysfs`-scanning (`/api/hardware`) endpoints?
- **RQ2 (Security Enforcement Overhead):** What is the runtime cost and accuracy of per-boot `X-WOS-Token` CSRF checks and `resolve_safe_path` traversal confinement?
- **RQ3 (Concurrent Throughput):** How does `wos-desktop` scale from $1$ to $25$ concurrent HTTP clients?

## II. Related Work
Browser-based terminal multiplexers typically wrap `ttyd` or Node.js servers with external asset directories, increasing container attack surfaces [5]. Full graphical remote access stacks such as noVNC or Apache Guacamole require an X11/VNC server alongside a separate HTTP/WebSocket proxy, duplicating process supervision and inflating image sizes by tens of megabytes. Similarly, Electron-based desktop shells bundle an entire Chromium runtime per application.

RFC 6455 WebSockets [6] enable low-overhead bidirectional streams over TCP, while Linux PTYs [1] provide job-control semantics for interactive shells. Barth et al. [2] established custom-header and secret-token defenses against CSRF attacks. **wos-desktop** unifies these mechanisms inside a single $1.84$ MiB Rust binary without third-party web frameworks or external display servers.

## III. Proposed Architecture and Security Model
Fig. 1 (`fig:arch`) depicts the request pipeline inside `crates/wos-desktop`.

![Internal request, security, and PTY WebSocket architecture of wos-desktop.](figures/fig1_architecture.pdf)  
*Fig. 1 (`fig:arch`): Internal request, security, and PTY WebSocket architecture of `wos-desktop`.*

### A. Compile-Time Asset Embedding and PTY Multiplexing
`main.rs` embeds `index.html`, `logo.svg`, `wallpaper.png`, `splash.gif`, `xterm.min.js`, `xterm.min.css`, `addon-fit.min.js`, and ten `/static/icons/*.svg` assets (`hardware`, `launcher`, `terminal`, `files`, `browser`, `packages`, `calc`, `notes`, `office`, `refresh`) into read-only binary sections, serving all responses with `X-Content-Type-Options: nosniff`. Interactive terminal sessions upgrade `GET /ws/terminal` via `pty::handle_terminal_ws` to a real Linux PTY attached to `/bin/sh`, enabling full job-control semantics inside `xterm.js` without an external SSH hop.

### B. Per-Boot CSRF Tokens and Path Confinement
At startup, `generate_boot_token()` derives a session secret from `WOS_SESSION_TOKEN` or nanosecond timestamp plus PID. Every state-mutating `POST` route (`/api/calc`, `/api/terminal`, `/api/file/*`, `/api/packages/*`, `/api/notes`, `/api/run`) requires matching `X-WOS-Token` headers; missing or mismatched tokens return `403 Forbidden`. Similarly, `files::resolve_safe_path` canonicalizes user paths and enforces confinement:

$$
\text{Permit}(p) \iff \exists r \in \{\texttt{/opt/wos},\; \texttt{/etc/wos},\; \texttt{/run/wos}\},\; \text{canon}(p) \sqsubseteq r \quad (1)
$$

```rust
// Listing 1: Path-traversal confinement in crates/wos-desktop/src/files.rs.
pub fn resolve_safe_path(raw: &str) -> Option<PathBuf> {
    let p = Path::new(raw);
    if !p.is_absolute() { return None; }
    let canon = fs::canonicalize(p).ok()?;
    const ALLOWED: [&str; 3] = ["/opt/wos", "/etc/wos", "/run/wos"];
    if ALLOWED.iter().any(|root| canon.starts_with(root)) {
        Some(canon)
    } else { None }
}
```

Across the full HTTP router, eleven read-only `GET` routes (`/api/hardware`, `/api/status`, `/api/profiles`, `/api/files`, `/api/file`, `/api/file/raw`, `/api/notes`, `/api/packages`, `/api/net/status`, `/api/search`, `/api/browse/raw`) coexist with twelve CSRF-protected `POST` routes (`/api/calc`, `/api/net/wifi/connect`, `/api/browse`, `/api/packages/*`, `/api/notes`, `/api/terminal`, `/api/file/*`, `/api/run`), as categorized in Table I (`tab:guards`).

**Table I (`tab:guards`): Security Guards Applied Across wos-desktop Route Classes**

| Route Class | CSRF Token | Path Guard | Headers |
| :--- | :---: | :---: | :---: |
| Static Assets (`/`, `/static/*`) | No | Compile-time | `nosniff` |
| PTY Shell (`GET /ws/terminal`) | Session | `/bin/sh` | RFC 6455 |
| Read APIs ($11$ `GET` routes) | No | `files.rs` | `nosniff` |
| Mutating APIs ($12$ `POST` routes) | **Yes** | `files.rs` | `nosniff` |

```rust
// Listing 2: Boot token generation in crates/wos-desktop/src/main.rs.
fn generate_boot_token() -> String {
    if let Ok(tok) = env::var("WOS_SESSION_TOKEN") {
        if !tok.is_empty() { return tok; }
    }
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(42);
    format!("wos-{:x}-{}", nanos, std::process::id())
}
```

![Live wOS terminal and hardware discovery interface served by wos-desktop.](figures/fig4_terminal_live.pdf)  
*Fig. 2 (`fig:term_live`): Live **wOS** terminal and hardware discovery interface served by `wos-desktop`.*

As illustrated in Fig. 2 (`fig:term_live`), operator shells inside **wos-desktop** render real host hardware state without external web assets.

## IV. Experimental Setup
We benchmarked the release binary `target/release/wos-desktop` ($1{,}933{,}936$ bytes) on Linux `7.0.0-42-generic` (`x86_64`), Intel Core i7-9700F (8 cores), `rustc 1.88.0`, and **wOS** commit `075d7b3`. The server ran on port `18899` with `WOS_SESSION_TOKEN` and an isolated temporary `WOS_STATE_DIR`. For **RQ1** and **RQ2**, `evidencias/bench_paper_id1.py` issued $N=30$ sequential requests across seven scenarios, including missing-CSRF `POST /api/calc` and `GET /api/files?dir=/etc/passwd`. For **RQ3**, we dispatched $c \in \{1, 5, 10, 25\}$ concurrent threads against `POST /api/calc`.

## V. Results and Discussion
### A. RQ1 & RQ2: Endpoint Latency, Ablation, and Security
Table II (`tab:endpoints`) and Fig. 3 (`fig:endpoints`) report all $N=30$ measurements. Serving the embedded `index.html` takes $0.357$ ms ($p_{50}$), and pure-Rust `POST /api/calc` executes in $0.307$ ms ($p_{50}$). By contrast, `GET /api/hardware` takes $18.533$ ms due to live `/sys` scanning, and `GET /api/status` takes $42.830$ ms because it spawns `python3` to query `wos_runtime`—a $139\times$ ablation penalty over pure-Rust handlers.

Both security controls executed with zero bypasses: omitting `X-WOS-Token` on `POST /api/calc` returned `403` in $0.309$ ms ($p_{50}$), and requesting `/etc/passwd` via `/api/files` returned `403` in $0.305$ ms ($p_{50}$).

**Table II (`tab:endpoints`): wos-desktop Endpoint Latency & Security Verification ($N=30$, ms)**

| Endpoint / Probe | HTTP | Mean | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | :---: | ---: | ---: | ---: | ---: |
| `GET /` (embedded HTML) | 200 | 0.413 | 0.357 | 0.606 | 1.293 |
| `POST /api/calc` (valid CSRF) | 200 | 0.349 | 0.307 | 0.675 | 1.149 |
| `POST /api/calc` (no CSRF) | 403 | 0.326 | 0.309 | 0.489 | 0.607 |
| `GET /api/files?dir=/etc/passwd` | 403 | 0.307 | 0.305 | 0.360 | 0.360 |
| `GET /api/files?dir=/opt/wos` | 403 | 0.383 | 0.334 | 0.477 | 1.243 |
| `GET /api/hardware` (`wos-hw`) | 200 | 18.734 | 18.533 | 20.292 | 22.477 |
| `GET /api/status` (Python bridge) | 200 | 43.426 | 42.830 | 50.660 | 55.838 |

![Median (p50) latency across pure-Rust handlers, security rejections, and the Python bridge.](figures/fig2_endpoints.pdf)  
*Fig. 3 (`fig:endpoints`): Median ($p_{50}$) latency across pure-Rust handlers, security rejections, and the Python bridge.*

### B. RQ3: Concurrent HTTP Scaling
As shown in Table III (`tab:conc`) and Fig. 4 (`fig:conc`), spawning one thread per accepted socket enables `wos-desktop` to scale from $1{,}419.11$ req/s at $c=1$ ($0.381$ ms $p_{50}$) to $3{,}040.92$ req/s at $c=25$ ($1.943$ ms $p_{50}$, $3.612$ ms $p_{99}$) with $0$ failed requests.

**Table III (`tab:conc`): Concurrent Scaling on `POST /api/calc` (ms, req/s)**

| Clients | Wall (ms) | Throughput | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.705 | 1,419.11 req/s | 0.381 | 0.381 | 0.381 |
| 5 | 2.244 | 2,228.00 req/s | 1.412 | 1.554 | 1.554 |
| 10 | 5.399 | 1,852.28 req/s | 1.250 | 2.654 | 2.654 |
| 25 | 8.221 | 3,040.92 req/s | 1.943 | 3.511 | 3.612 |

![Throughput and latency scaling of wos-desktop up to 25 concurrent HTTP clients.](figures/fig3_concurrency.pdf)  
*Fig. 4 (`fig:conc`): Throughput and latency scaling of `wos-desktop` up to $25$ concurrent HTTP clients.*

### C. Failure Modes and Threats to Validity
**Failure Modes:** Running `wos-desktop` on a host without `/opt/wos` mounted caused `GET /api/files?dir=/opt/wos` to return `403` ($0.334$ ms $p_{50}$) because `fs::canonicalize` rejects non-existent roots—confirming fail-closed confinement. **Internal Validity:** Loopback HTTP avoids network RTT, isolating server processing time. **External Validity:** Concurrency was tested up to $25$ clients on 8 cores; higher fan-out would benefit from an async reactor or thread pool cap. **Construct Validity:** `POST /api/calc` exercises JSON parsing, CSRF validation, and Rust expression evaluation without disk I/O.

## VI. Data and Code Availability
All Rust sources (`crates/wos-desktop`), static frontend assets, and `evidencias/run_all.sh` are published under the MIT License at https://github.com/wisrovi/wOS.

## VII. Broader Impact and Ethics
Fail-closed path confinement and per-boot CSRF tokens prevent browser-borne scripts from hijacking local container shells or exfiltrating host files. Furthermore, compiling all HTML, JavaScript, and SVG assets into a single immutable binary eliminates runtime static-file tampering in multi-tenant container deployments, while avoiding heavy display servers lowers energy and memory overhead on edge appliances.

## VIII. Conclusion and Future Work
`wos-desktop` delivers a complete web desktop in a $1.84$ MiB ($1{,}933{,}936$-byte) Rust binary with sub-millisecond pure-Rust handlers ($0.305$–$0.357$ ms $p_{50}$), $3{,}040.92$ req/s concurrent throughput at $25$ clients, and deterministic fail-closed security against CSRF and path traversal. Embedding all frontend assets (`index.html`, `xterm.js`, and ten SVG icons) at compile time eliminates runtime web-root drift across container builds.

Our $139\times$ ablation gap between pure-Rust handlers ($0.307$ ms) and the Python-bridged `/api/status` route ($42.830$ ms) demonstrates why security-critical and interactive control planes should stay in-process. Future work will replace the `python3` subprocess call inside `/api/status` with native Rust or `PyO3` serialization, and benchmark RFC 6455 PTY WebSocket throughput under sustained high-frequency terminal output.

## Acknowledgment
This work is part of the **wOS** Binary Universe Operating System research effort within the `wisrovi-suit` ecosystem.

## References
1. `[kerrisk2010tlpi]` M. Kerrisk, *The Linux Programming Interface: A Linux and UNIX System Programming Handbook*. No Starch Press, 2010, ISBN 978-1593272203.
2. `[barth2011csrf]` A. Barth, C. Jackson, and J. C. Mitchell, "Robust Defenses for Cross-Site Request Forgery," in *Proceedings of the 15th ACM Conference on Computer and Communications Security (CCS)*, 2008, pp. 75–88, doi: 10.1145/1455770.1455782.
3. `[matsakis2014rust]` N. D. Matsakis and F. S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014, doi: 10.1145/2692956.2663188.
4. `[klabnik2023rust]` S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023, ISBN 978-1718503106.
5. `[merkel2014docker]` D. Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.
6. `[fette2011websocket]` I. Fette and A. Melnikov, "The WebSocket Protocol," IETF RFC 6455, 2011, doi: 10.17487/RFC6455.
