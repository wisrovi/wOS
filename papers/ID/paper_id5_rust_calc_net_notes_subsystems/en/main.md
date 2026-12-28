# Native Rust Desktop Subsystems in wOS: Empirical Latency Analysis of Arithmetic Parsing, Wireless Telemetry, and Local Persistence

**Author:** William Steve Rodriguez Villamizar  
**Affiliation:** wisrovi-suit, Badajoz, Extremadura, Spain  
**Email:** `wisrovi.rodriguez@gmail.com`

---

## Abstract

Interactive desktop environments embedded within lightweight containerised operating systems often delegate utility operations---such as expression evaluation, wireless interface inspection, and scratchpad persistence---to interpreted scripts or external subprocesses, incurring severe tail-latency penalties. This paper investigates and empirically evaluates the native Rust utility subsystems implemented in `wos-desktop` within the `wOS` operating system: a recursive-descent scientific arithmetic parser with multi-base formatting (`calc.rs`), a Wi-Fi and Bluetooth Low Energy (BLE) telemetry facade using direct `argv` invocation (`net.rs`), and a direct local-file persistence endpoint (`/api/notes`). Across $N=30$ measured iterations per workload on Linux `7.0.0-42-generic` (`rustc 1.88.0`), the native Rust calculator achieves a median latency of $0.381\,\text{ms}$ ($\text{p95} = 0.884\,\text{ms}$, $\text{p99} = 1.647\,\text{ms}$), outperforming an equivalent Python subprocess baseline ($47.661\,\text{ms}$ median) by $125.1\times$. Local notes reads and writes complete in $0.385\,\text{ms}$ and $0.445\,\text{ms}$ median, respectively, while `/api/net/status` completes in $31.846\,\text{ms}$ median under live OS probing. Furthermore, boundary testing confirms deterministic HTTP 400 rejection for division by zero and shell-safe literal `argv` handling for metacharacter SSIDs.

**Keywords:** Rust, Systems Programming, Desktop Subsystems, Recursive Descent, Argv Isolation, Tail Latency, wOS.

---

## I. Introduction

Modern containerised developer workspaces increasingly expose web-accessible desktop shells for rapid inspection, diagnostics, and light productivity. When utility subsystems rely on spawning interpreted runtimes (e.g., Python) per HTTP request, process creation and interpreter startup dominate response times, degrading interactive responsiveness [1]. Conversely, compiling these subsystems directly into a single Rust HTTP daemon eliminates fork/exec overhead for compute and persistence while enforcing memory safety and shell-free argument passing [2].

In `wOS` [3], the `wos-desktop` crate serves both the browser-based desktop shell and a suite of local REST endpoints [4]. Rather than delegating arithmetic evaluation, network status discovery, or note persistence to external scripts, `wos-desktop` implements three dedicated native subsystems: `calc.rs`, `net.rs`, and `/api/notes` in `main.rs`.

### A. Track Justification: Research and Development (I+D)

This study qualifies strictly as **Research and Development (I+D)** rather than pure Development (D) because it formulates and empirically tests quantitative hypotheses comparing in-process Rust execution against subprocess interpreter baselines across $N=30$ runs, characterizes p50/p95/p99 tail-latency distributions under live Linux `7.0.0-42-generic` probing, and verifies shell-free `argv` isolation and error contracts under malformed inputs. It stops short of I+D+i because recursive-descent parsing, subprocess avoidance, and direct `execve`-style argument vectors are established systems techniques applied and benchmarked rigorously within a unified Rust daemon.

---

## II. Related Work

Interpreted helper scripts remain common in embedded Linux web consoles due to rapid prototyping, yet Dean and Barroso [1] demonstrated that even infrequent latency spikes at the 95th and 99th percentiles severely degrade interactive user experience. Matsakis and Klock [2] established Rust's ownership model as a zero-cost abstraction alternative to C/C++ for systems components. Classic recursive-descent parsing [5] provides predictable $O(n)$ evaluation without external parser-generator overhead, while Feldman [6] highlighted the importance of minimal, self-contained build and runtime dependencies in Unix tooling.

---

## III. Subsystem Architecture in wOS

The `wos-desktop` binary integrates three local utility subsystems behind a unified HTTP router in `crates/wos-desktop/src/main.rs`:

1. **Arithmetic & Base-Conversion Engine (`calc.rs`):** Exposes `eval_expr(input: &str) -> Result<f64, String>` and `format_bases(val: f64) -> (String, String, String)` via `POST /api/calc`, returning decimal, binary, hexadecimal, and octal representations.
2. **Wireless Telemetry & Control (`net.rs`):** Exposes `get_quick_status() -> NetQuickStatus` (`GET /api/net/status`) and `connect_wifi(ssid: &str, password: &str)` (`POST /api/net/wifi/connect`) guarded by `is_valid_ssid(ssid: &str)`.
3. **Local Scratchpad Persistence (`main.rs`):** Manages `notes_path()` (`{state_dir}/notes.txt`) through `GET /api/notes` and `POST /api/notes` using direct `fs::read_to_string` and `fs::write` I/O without external database engines.

Table I summarizes the REST endpoints exposed by `wos-desktop` and their backing Rust modules.

**Table I:** Native REST Endpoints Exposed by `wos-desktop`.

| Endpoint | Module | Primary Operation |
| :--- | :--- | :--- |
| `POST /api/calc` | `calc.rs` | Expression eval & base format |
| `GET /api/net/status` | `net.rs` | Wi-Fi/BLE telemetry probing |
| `POST /api/net/wifi/connect` | `net.rs` | Literal `argv` `nmcli` join |
| `GET/POST /api/notes` | `main.rs` | Direct `notes.txt` file I/O |

---

## IV. Methodology and Implementation Details

### A. Recursive-Descent Scientific Calculator

Unlike `eval()`-based scripting calculators that expose arbitrary code execution risks, `calc.rs` implements a bounded recursive-descent parser supporting binary arithmetic (`+`, `-`, `*`, `/`, `%`, `^`), unary signs (`+/-`), parenthesized grouping, radix literals (`0x`, `0b`, `0o`), mathematical constants (`pi`, `e`), and scientific functions (`sin`, `cos`, `tan`, `sqrt`, `abs`, `ln`, `log`, `exp`, `fact`). Division by zero is explicitly trapped and mapped to an HTTP 400 JSON error (`{"ok": false, "error": "Division by zero"}`). Listing 1 shows the public Rust contract evaluated by `wos-desktop`.

**Listing 1:** Public Rust signatures in `calc.rs` and `net.rs`.
```rust
pub fn eval_expr(input: &str) -> Result<f64, String>
pub fn format_bases(val: f64) -> (String, String, String)
pub fn is_valid_ssid(ssid: &str) -> bool
pub fn connect_wifi(ssid: &str, password: &str)
    -> Result<String, String>
```

### B. SSID Validation and Shell-Free Argv Execution

In `net.rs`, `get_quick_status()` reads kernel `sysfs`/`procfs` state and invokes `nmcli` when present. For Wi-Fi association, `is_valid_ssid()` enforces structural bounds (non-empty, length $\le 64$, and no control characters via `!c.is_control()`). Crucially, `connect_wifi()` avoids shell invocation entirely by passing the SSID as a literal `argv` element to `Command::new("/usr/bin/nmcli").args(...)`. Consequently, shell-metacharacter payloads such as `evil;rm -rf /` cannot trigger shell command injection and deterministically yield an HTTP 400 error when no matching SSID exists.

---

## V. Experimental Setup

All benchmarks were executed against the compiled release binary of `wos-desktop` (git commit `03489b3`) on a real Linux host running kernel `7.0.0-42-generic` with `rustc 1.88.0`. Each endpoint and baseline workload was measured over $N=30$ sequential iterations using Python `time.perf_counter()` wall-clock instrumentation against a live `wos-desktop` instance bound to localhost. No synthetic or simulated latency numbers were used; every metric is persisted in `evidencias/bench_paper_id5.json`. Table II summarizes the experimental configuration.

**Table II:** Experimental Environment and Measurement Configuration.

| Parameter | Value |
| :--- | :--- |
| Target Binary | `wos-desktop` (release, `03489b3`) |
| Operating System | Linux `7.0.0-42-generic` |
| Compiler Toolchain | `rustc 1.88.0` |
| Transport | Localhost HTTP REST |
| Sample Size | $N=30$ sequential iterations/workload |
| Instrumentation | Python `time.perf_counter()` |
| Artifact | `evidencias/bench_paper_id5.json` |

---

## VI. Empirical Results

Table III summarizes the observed latency distributions across all five measured workloads ($N=30$ each).

**Table III:** Measured Latency Distributions ($N=30$, ms) in `wos-desktop`.

| Workload | Min | Mean | Std | p50 | p99 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `calc_rust_api` | 0.308 | 0.453 | 0.253 | 0.381 | 1.647 |
| `notes_read_api` | 0.284 | 0.479 | 0.192 | 0.385 | 0.917 |
| `notes_write_api` | 0.314 | 0.601 | 0.365 | 0.445 | 2.219 |
| `net_status_api` | 26.104 | 32.892 | 6.167 | 31.846 | 52.473 |
| `calc_py_subproc` | 40.954 | 48.646 | 5.062 | 47.661 | 61.448 |

### A. Calculator Speedup vs. Python Subprocess

Evaluating `(128*4)+255/5` via `POST /api/calc` returns `result: 563.0` with `bin: "1000110011"`, `hex: "233"`, and `oct: "1063"` in $0.381\,\text{ms}$ median ($0.884\,\text{ms}$ p95). Spawning a fresh Python 3 subprocess to evaluate the same expression requires $47.661\,\text{ms}$ median ($58.171\,\text{ms}$ p95), yielding a $125.1\times$ median speedup for native Rust execution. Fig. 1 illustrates this two-order-of-magnitude gap.

![Median (p50) latency comparison across native Rust subsystems and the Python subprocess baseline (N=30).](figures/fig1_subsystems_p50.pdf)  
*Fig. 1. Median (p50) latency comparison across native Rust subsystems and the Python subprocess baseline ($N=30$).*

### B. Tail Latency and Local Persistence

As shown in Fig. 2, `notes_read_api` ($0.385\,\text{ms}$ p50, $0.876\,\text{ms}$ p95) and `notes_write_api` ($0.445\,\text{ms}$ p50, $1.091\,\text{ms}$ p95) maintain sub-millisecond median performance with tight tail bounds alongside `calc_rust_api` ($0.884\,\text{ms}$ p95). By contrast, `net_status_api` exhibits a $31.846\,\text{ms}$ median ($48.403\,\text{ms}$ p95) because it invokes OS wireless discovery (`nmcli` and `sysfs`/`procfs`) across five telemetry keys (`ble_adapters`, `ble_available`, `wifi_iface`, `wifi_networks`, `wifi_state`).

![Tail-latency distribution (p50, p95, p99) for in-process Rust subsystems (calc.rs, notes read, and notes write, N=30).](figures/fig2_subsystems_tails.pdf)  
*Fig. 2. Tail-latency distribution (p50, p95, p99) for in-process Rust subsystems (`calc.rs`, `notes read`, and `notes write`, $N=30$).*

### C. Edge-Case Validation and Live Desktop UI

Table IV documents the verified HTTP 400 error contracts observed under malformed or adversarial inputs, while Fig. 3 shows the live `wos-desktop` Calculator and Notes windows rendered by the subsystem endpoints.

**Table IV:** Verified Error-Handling Contracts in `wos-desktop`.

| Test Case | HTTP | Observed Payload / Behavior |
| :--- | :--- | :--- |
| `1/0` (`/api/calc`) | 400 | `"Division by zero"` (`ok: false`) |
| `evil;rm -rf /` | 400 | `"Error: No network with SSID 'evil;rm -rf /' found."` |

![Live wos-desktop screenshot showing the Calculator and Notes windows backed by /api/calc and /api/notes.](figures/fig3_calc_notes_live.pdf)  
*Fig. 3. Live `wos-desktop` screenshot showing the Calculator and Notes windows backed by `/api/calc` and `/api/notes`.*

---

## VII. Discussion

The empirical evidence confirms that embedding utility logic in Rust eliminates interpreter startup as the dominant latency source. While `calc.rs` and `/api/notes` remain strictly CPU- and page-cache-bound ($\le 2.219\,\text{ms}$ even at p99), `net.rs` is bounded by external `nmcli` wireless enumeration ($31.846\,\text{ms}$ median). Decoupling `net.rs` probing from synchronous UI renders ensures that wireless scans never stall arithmetic or scratchpad interactions.

---

## VIII. Threats to Validity

**Internal Validity:** Sequential localhost benchmarks avoid multi-client lock contention, and OS page caching warms `notes.txt` after the first iteration. **External Validity:** Wireless telemetry latency (`/api/net/status`) depends on the host's active Wi-Fi/BLE hardware and `nmcli` availability; headless containers without radios return empty adapter lists faster. **Construct Validity:** Comparing in-process HTTP against a fresh Python subprocess isolates interpreter spawn overhead rather than persistent Python daemon throughput.

---

## IX. Future Work

Future iterations of `wos-desktop` can replace external `nmcli` probing in `net.rs` with direct Netlink (`nl80211`) sockets to reduce `/api/net/status` median latency below $5\,\text{ms}$, and add atomic write-then-rename semantics with advisory file locking to `/api/notes`.

---

## X. Conclusion

This paper presented and benchmarked the native Rust utility subsystems of `wOS` (`calc.rs`, `net.rs`, and `/api/notes`). Across $N=30$ real measurements per workload, in-process Rust execution achieves $0.381\,\text{ms}$ median arithmetic evaluation ($125.1\times$ faster than a Python subprocess) and sub-millisecond note persistence, while enforcing deterministic HTTP 400 validation against division by zero and shell-safe literal `argv` handling for metacharacter SSIDs.

---

## References

1. J. Dean and L. A. Barroso, "The Tail at Scale," in *Communications of the ACM*, vol. 56, no. 2, pp. 74–80, 2013. doi: `10.1145/2408776.2408794`.
2. N. D. Matsakis and F. S. Klock II, "The Rust Language," in *Proceedings of the 2014 ACM SIGAda Annual Conference on High Integrity Language Technology (HILT)*, pp. 103–104, 2014. doi: `10.1145/2663171.2663188`.
3. W. S. Rodriguez Villamizar, "wOS: Zero-Base Polyglot Container and Bare-Metal Operating System," 2026. [Online]. Available: `https://github.com/wisrovi/wOS`.
4. R. T. Fielding, M. Nottingham, and J. Reschke, "RFC 9110: HTTP Semantics," IETF, 2022.
5. A. V. Aho, M. S. Lam, R. Sethi, and J. D. Ullman, *Compilers: Principles, Techniques, and Tools*, 2nd ed. Addison-Wesley, 2006.
6. S. I. Feldman, "Make—A Program for Maintaining Computer Programs," in *Software: Practice and Experience*, vol. 9, no. 4, pp. 255–265, 1979. doi: `10.1002/spe.4380090402`.
