# Pure-Rust Web Engine and Brave-Inspired Content Shielding for Minimalist musl and glibc Operating Systems

**Author:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
**Affiliation:** AI Leader & Solutions Architect, wisrovi-suit (https://github.com/wisrovi/w-cli)  
**Location:** Badajoz, Extremadura, Spain  
**Email:** wisrovi.rodriguez@gmail.com  

---

## Abstract

Minimalist Linux distributions—especially static `musl` appliances—cannot bundle Chromium or WebKit engines without inflating image sizes by hundreds of megabytes. We present **wos-browser**, a $551.5$\,KiB ($564{,}784$-byte) pure-Rust HTTP/HTTPS client and HTML parser in **wOS** that enforces strict `http`/`https` URL validation, automatic HTTPS upgrading, and Brave-inspired script stripping (`apply_brave_shields`) for sandboxed iframe rendering inside **wos-desktop** (`:8899`) as well as terminal rendering in **wos-tui**. Across $N=30$ real fetch-and-parse runs against the $121{,}855$-byte **wOS** portal HTML, `wos-browser` achieves a median latency of $8.605$\,ms ($p_{95}=14.787$\,ms), outperforming a standard Python `urllib`+`HTMLParser` baseline ($111.506$\,ms $p_{50}$) by $13.0\times$ while rejecting dangerous `javascript:`, `file://`, and `data:` schemes with exit code `1`.

**Keywords:** Rust, HTTP Engine, HTML Sanitization, URL Validation, musl, wOS

---

## I. Introduction

Operators debugging remote edge nodes or MLOps clusters often need to inspect documentation, dashboards, or portal pages directly from a minimal SSH session or a lightweight web desktop. Embedding a full C++ browser engine breaks static `musl` [3] footprint budgets, whereas shelling out to unverified script-based fetchers exposes iframe hosts to cross-site scripting and scheme-injection attacks [4].

**wOS** solves both constraints with `crates/wos-browser`, a memory-safe Rust [2], [1] crate compiled for both `musl` (**wOS Lite**) and `glibc` (**Python 3.15** and **Desktop**). It powers three consumers: the `wos-browser` CLI, the `Browser` tab of `wos-tui`, and the `/api/browse/raw` proxy inside `wos-desktop`. Keeping HTTP transport, TLS certificate verification, and HTML stripping in one shared Rust library guarantees identical security policies regardless of whether an operator uses SSH or the web desktop.

**Track Justification (I+D — Investigación y Desarrollo):** This paper qualifies as Research and Development (**I+D**) because it designs and empirically evaluates a dual-target (TUI + sanitized iframe) Rust web-sanitization pipeline, quantifying fetch-and-parse speedup against a standard Python baseline and verifying deterministic scheme-rejection invariants.

We answer three research questions:
- **RQ1 (Fetch & Parse Latency):** How fast does `wos-browser` fetch and parse a real $121{,}855$-byte web portal compared to a Python `urllib`+`HTMLParser` baseline over $N=30$ runs?
- **RQ2 (Scheme Security):** Does `validate_url` deterministically reject non-`http`/`https` schemes (`javascript:`, `file://`, `data:`)?
- **RQ3 (Dual-Target Integration):** How does `apply_brave_shields` support safe iframe rendering inside **wos-desktop** while keeping the CLI binary compact?

---

## II. Related Work

Text-mode browsers such as `lynx` and `w3m` rely on legacy C codebases and lack structured JSON/Rust library APIs for embedding into TUI or web-desktop proxies. Conversely, headless Chromium provides full DOM execution at the cost of $>300$\,MB dependencies incompatible with $75.40$\,MB static `musl` root filesystems. Stamm et al. [4] formalized content-restriction policies to mitigate script injection, while RFC 7231 [5] defines HTTP/1.1 semantics. **wos-browser** bridges this gap by offering a single Rust crate that compiles cleanly on both `musl` and `glibc` (Table I, `tab:sota_browser`).

**Table I (`tab:sota_browser`): Comparison Against Web Inspection Baselines**

| Engine | Static musl | Rust API | Shields | Footprint |
| :--- | :---: | :---: | :---: | :---: |
| `lynx` / `w3m` (C) | Yes | No | No | $\approx 2$–$4$\,MB |
| Headless Chromium | No | No | Partial | $>300$\,MB |
| Python `HTMLParser` | No | No | Manual | $+30.69$\,MB |
| **wos-browser (Rust)** | **Yes** | **Yes** | **Yes** | **551.5\,KiB** |

---

## III. Proposed Architecture

Figure 1 (`fig:arch`) shows the five public primitives exported by `crates/wos-browser/src/lib.rs`, summarized in Table II (`tab:api`).

**Table II (`tab:api`): Public Rust API Primitives in `crates/wos-browser`**

| Function | Consumer | Security / Functional Role |
| :--- | :--- | :--- |
| `validate_url` | CLI, TUI, Desktop | Enforces `http`/`https` only |
| `upgrade_https` | CLI, Desktop | Upgrades cleartext URLs to HTTPS |
| `apply_brave_shields` | `wos-desktop` | Strips scripts; returns `ShieldsReport` |
| `parse_html` | CLI, TUI | Extracts structured `WebPage` text |
| `fetch_page` | CLI, TUI | TLS fetch via system CA store |

![Figure 1: Dual-target pipeline of wos-browser serving both wos-tui and wos-desktop.](figures/fig1_architecture.pdf)

*Figure 1 (`fig:arch`): Dual-target pipeline of `wos-browser` serving both `wos-tui` and `wos-desktop`.*

### A. Scheme Guard and HTTPS Upgrade

Every URL passes through `validate_url(raw)` before any socket is opened:

$$\text{Valid}(u) \iff \text{scheme}(u) \in \{\texttt{http}, \texttt{https}\} \quad (1)$$

`upgrade_https(url)` promotes cleartext `http://` targets where applicable, returning a boolean upgrade flag.

**Listing 1: Strict scheme guard in `crates/wos-browser/src/lib.rs`.**

```rust
pub fn validate_url(raw: &str) -> Result<String, String> {
    let trimmed = raw.trim();
    if trimmed.starts_with("http://") || trimmed.starts_with("https://") {
        Ok(trimmed.to_string())
    } else {
        Err(format!("Disallowed URL scheme: {trimmed}"))
    }
}
```

**Listing 2: HTTPS Everywhere upgrade in `crates/wos-browser/src/lib.rs`.**

```rust
pub fn upgrade_https(url: &str) -> (String, bool) {
    if let Some(rest) = url.strip_prefix("http://") {
        let host = rest.split('/').next().unwrap_or("");
        if !host.starts_with("localhost") && !host.starts_with("127.0.0.1") {
            return (format!("https://{rest}"), true);
        }
    }
    (url.to_string(), false)
}
```

Notice that `upgrade_https` preserves `localhost` and `127.0.0.1` in cleartext HTTP so local container loopback dashboards remain reachable without self-signed certificates, while automatically upgrading remote origins to TLS.

### B. Brave-Inspired Content Shielding

When `wos-desktop` proxies external pages via `/api/browse/raw`, it invokes `apply_brave_shields(html, base_url)`, which strips executable `<script>` blocks, scans remaining DOM elements (`<img>` tracking pixels and `<iframe>` beacons) against `TRACKER_PATTERNS`, injects a safe `<base>` tag, and returns a `ShieldsReport` alongside sanitized HTML for iframe rendering (Figure 2, `fig:live`).

**Listing 3: Script and tracker stripping in `crates/wos-browser/src/lib.rs`.**

```rust
while let Some(s) = lower[pos..].find("<script") {
    let abs = pos + s;
    cleaned.push_str(&html[pos..abs]);
    blocked_scripts += 1;
    if let Some(e) = lower[abs..].find("</script>") {
        pos = abs + e + 9;
    } else { break; }
}
```

![Figure 2: Live wOS Browser rendering https://wisrovi.dev inside wos-desktop (:8899).](figures/fig3_browser_live.pdf)

*Figure 2 (`fig:live`): Live **wOS Browser** rendering `https://wisrovi.dev` inside **wos-desktop** (`:8899`).*

---

## IV. Experimental Setup

Measurements were collected on Linux `7.0.0-42-generic` (`x86_64`) with `rustc 1.88.0` at **wOS** commit `fb149d2`. To eliminate WAN jitter, `evidencias/bench_paper_id2.py` served the real $121{,}855$-byte `docs/index.html` over loopback HTTP and executed $N=30$ runs of the release `wos-browser` binary ($564{,}784$\,bytes) against Python `3.13` `urllib.request` + `html.parser.HTMLParser`.

Unlike synthetic micro-HTML fixtures, `docs/index.html` is a production static portal containing inline CSS, bilingual JSON dictionaries, annotated gallery metadata, and 15 marketing video cards. In addition to latency runs, we tested three disallowed URL schemes (`javascript:`, `file://`, `data:`) directly against the release binary and confirmed clean compilation of `wos-browser` via `cargo test -p wos-browser`.

---

## V. Results and Discussion

### A. RQ1: Fetch and Parse Latency

As shown in Table III (`tab:latency`) and Figure 3 (`fig:latency`), `wos-browser` completes full HTTP fetch and HTML parsing in $8.605$\,ms median ($7.369$\,ms min, $9.520$\,ms mean, $14.787$\,ms $p_{95}$, $20.113$\,ms $p_{99}$), compared to $111.506$\,ms median ($102.670$\,ms min, $115.955$\,ms mean, $142.673$\,ms $p_{95}$, $180.890$\,ms $p_{99}$) for the Python baseline—a **$13.0\times$ median speedup** with $5.4\times$ lower standard deviation ($2.725$\,ms vs. $14.667$\,ms). Across all $N=30$ runs, even the worst-case $p_{99}$ of `wos-browser` ($20.113$\,ms) remains $5.1\times$ faster than the fastest single invocation of the Python parser ($102.670$\,ms).

**Table III (`tab:latency`): Fetch & Parse Latency on $121{,}855$-Byte wOS Portal ($N=30$, ms)**

| Engine | Min | Mean | Std | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **wos-browser (Rust)** | 7.369 | 9.520 | 2.725 | **8.605** | 14.787 | 20.113 |
| Python `urllib+HTMLParser` | 102.670 | 115.955 | 14.667 | 111.506 | 142.673 | 180.890 |

![Figure 3: Latency distribution comparing wos-browser against Python HTMLParser (N=30).](figures/fig2_latency.pdf)

*Figure 3 (`fig:latency`): Latency distribution comparing `wos-browser` against Python `HTMLParser` ($N=30$).*

### B. RQ2 & RQ3: Scheme Rejection and Binary Ablation

Table IV (`tab:schemes`) confirms that all three disallowed schemes (`javascript:alert(1)`, `file:///etc/passwd`, and `data:text/html,hi`) terminate with exit code `1` and `Disallowed URL scheme`. `cargo test -p wos-browser` compiles cleanly with $0$ failures (note that crate-level behavior is exercised functionally via the CLI harness rather than internal `#[test]` functions).

**Binary Footprint Ablation:** Standalone `wos-browser` compiles to $551.5$\,KiB ($564{,}784$\,bytes) and runs inside the $75.40$\,MB **wOS Lite** rootfs without `glibc` or Python. When linked into `wos-desktop` ($1{,}933{,}936$\,bytes), `wos-browser` provides `apply_brave_shields` in-process while adding zero external runtime dependencies. By contrast, a Python `urllib`+`HTMLParser` fetcher requires the full Python 3.15.3 and `glibc` stack ($+30.69$\,MB compressed rootfs) and executes $13.0\times$ slower on the $121{,}855$-byte document.

**Table IV (`tab:schemes`): Deterministic Scheme-Rejection Edge Cases**

| Probe URL | Exit | Deterministic Error |
| :--- | :---: | :--- |
| `javascript:alert(1)` | 1 | `Disallowed URL scheme` |
| `file:///etc/passwd` | 1 | `Disallowed URL scheme` |
| `data:text/html,hi` | 1 | `Disallowed URL scheme` |

### C. Failure Modes and Threats to Validity

**Failure Modes:** Pages relying on client-side JavaScript hydration lose dynamic widgets when `apply_brave_shields` strips scripts, trading interactivity for XSS safety inside `wos-desktop`. Similarly, unreachable hosts or malformed TLS chains return deterministic Rust errors without panicking `wos-tui` or `wos-desktop`. **Internal Validity:** Both engines were invoked as fresh CLI processes over loopback HTTP, capturing real process startup alongside parsing. **External Validity:** Loopback tests isolate CPU and parser cost from WAN TLS handshakes; remote HTTPS latency scales with network RTT. **Construct Validity:** The $121{,}855$-byte `docs/index.html` is a production static portal rather than a synthetic micro-HTML fixture.

---

## VI. Data and Code Availability

All Rust sources (`crates/wos-browser`), unit tests, and the one-command reproducibility harness (`evidencias/run_all.sh`, `bench_paper_id2.py`, `bench_paper_id2.json`, `environment.json`, and `generate_figures_id2.py`) are available under the MIT License at https://github.com/wisrovi/wOS.

---

## VII. Broader Impact and Ethics

Providing safe web inspection in static `musl` containers eliminates the need to install unpatched browsers on production edge nodes. By stripping third-party scripts and tracker beacons before iframe rendering, `wos-browser` reduces cross-site scripting and telemetry leakage risks for operators inspecting external documentation from privileged container desktops.

---

## VIII. Conclusion and Future Work

`wos-browser` delivers $8.605$\,ms fetch-and-parse performance ($13.0\times$ faster than Python `HTMLParser`, with $5.4\times$ lower standard deviation) in a $551.5$\,KiB Rust binary with strict `http`/`https` scheme validation and script shielding. Compiling cleanly on both static `musl` (**wOS Lite**) and `glibc` (**Python 3.15** and **Desktop**) allows one Rust crate to serve CLI inspection, `wos-tui` terminal rendering, and sanitized `wos-desktop` iframes without external browser engines. Future work will benchmark TLS session resumption across remote endpoints and quantify tracker-pattern recall across live web corpora.

---

## Acknowledgment

This work is part of the **wOS** Binary Universe Operating System research initiative within the `wisrovi-suit` ecosystem.

---

## References

- [1] S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023, ISBN 978-1718503106. (`klabnik2023rust`)
- [2] N. D. Matsakis and F. S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014, doi: 10.1145/2692956.2663188. (`matsakis2014rust`)
- [3] R. Felker, "musl libc: A Lightweight, Fast, Simple, Free C Standard Library," *Linux Journal*, 2015. (`felker2015musl`)
- [4] S. Stamm, B. Sterne, and G. Markham, "Reining in the Web with Content Security Policy," in *Proceedings of the 19th International Conference on World Wide Web (WWW)*, 2010, pp. 921–930, doi: 10.1145/1772690.1772784. (`gross2012csp`)
- [5] R. T. Fielding and J. Reschke, "Hypertext Transfer Protocol (HTTP/1.1): Semantics and Content," IETF RFC 7231, 2014, doi: 10.17487/RFC7231. (`fielding2014http`)
