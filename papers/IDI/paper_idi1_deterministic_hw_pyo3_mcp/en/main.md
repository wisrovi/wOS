# Deterministic Hardware Truth for Autonomous AI Agents: Zero-Copy Kernel Sysfs Discovery via Rust, PyO3, and Model Context Protocol

**Author:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
**Affiliation:** AI Leader & Solutions Architect, wisrovi-suit (`https://github.com/wisrovi/w-cli`)  
**Location:** Badajoz, Extremadura, Spain  
**Email:** `wisrovi.rodriguez@gmail.com`

---

## Abstract

Autonomous LLM agents operating on edge and MLOps Linux nodes routinely fail when they rely on brittle shell scraping or mocked container telemetry to infer host capabilities. We present the deterministic hardware discovery stack of **wOS**: a memory-safe Rust scanner (`wos-hw`) reading Linux `/sys` and `/proc` directly, exposed in-process to Python 3.15.3 via `PyO3` (`wos_sys`), and served to agents over JSON-RPC 2.0 (`wos-mcp`). Across $N=30$ real host runs on an 8-core Intel i7-9700F with an NVIDIA GPU, `wos_sys.scan_hardware()` achieves a median latency of $2.929\text{ ms}$ ($p_{95}=10.839\text{ ms}$) and `wos-mcp` responds in $2.939\text{ ms}$ ($p_{95}=3.802\text{ ms}$), cutting median discovery latency by $88.5\%$ compared to spawning standard OS utilities via Python `subprocess` ($25.625\text{ ms}$). Under 25 concurrent workers, `wos-cli` sustains $221.9\text{ req/s}$ while rejecting path-traversal profile probes cleanly with JSON-RPC error `-32602`.

**Index Terms:** Rust, PyO3, Linux sysfs, Model Context Protocol, Deterministic Telemetry, AI Agents, wOS

---

## I. Introduction

Tool-augmented language models [1], [2] increasingly dispatch GPU training jobs, audio DSP pipelines, and IoT firmware flashes on Linux hosts. In containerized or minimal distributions, agents typically probe hardware by shelling out to `lspci`, `lsusb`, `lsblk`, or `ip` and parsing unstructured text. This pattern fails in two ways: (i) minimal `FROM scratch` images omit legacy user-space tools, and (ii) text parsers break across locales and driver versions, causing agents to hallucinate CUDA or serial readiness.

To eliminate this gap in **wOS**, we replace ad-hoc shell scraping with a typed, zero-mock pipeline built from the kernel up. A single Rust crate (`wos-hw`) inspects `/sys` [3] and `/proc` [4], [5] across eight subsystems, compiles into a native `PyO3` extension (`wos_sys`) for Python 3.15.3, and feeds a JSON-RPC 2.0 server (`wos-mcp`) that enforces declarative TOML hardware contracts before workloads execute.

**Track Justification (I+D+i):** This work qualifies as Research, Development, and Innovation (**I+D+i**) because it advances beyond standard systems development by introducing a *formal pre-flight hardware contract layer* directly inside an AI-native operating system's MCP boundary. As shown in Table I, prior tool-use frameworks and container runtimes treat host telemetry as an external, unstructured side-effect rather than a deterministic, memory-safe kernel-to-agent primitive.

We evaluate three research questions on real host hardware:
- **RQ1 (Latency & Determinism):** How much latency and variance does direct Rust `sysfs` scanning via `PyO3`/`wos-mcp` save over standard Python `subprocess` utility orchestration?
- **RQ2 (Concurrent Scalability):** How does `wos-hw` scale under $1$ to $25$ concurrent discovery requests?
- **RQ3 (Contract Safety & Edge Cases):** How does the stack behave when hardware is absent (e.g., no serial UART) or when an agent sends malformed profile names?

---

## II. Related Work

Linux exposes device topology and bound kernel drivers through `sysfs` [3] and `procfs` [4]. Container engines such as Docker [6] mount these virtual filesystems into isolated namespaces, yet user-space tools still rely on C utilities (`pciutils`, `usbutils`) that lack typed schemas.

On the AI side, ReAct [1] and Toolformer [2] established structured tool invocation for LLMs, while Rust [7], [8] provides memory-safe systems bindings without garbage-collection pauses. Table I contrasts our approach against existing baselines.

**TABLE I: Comparison Against State-of-the-Art Telemetry Baselines**

| Approach | Typed Schema | Zero Subproc | MCP Native | Pre-Flight Gate |
| :--- | :---: | :---: | :---: | :---: |
| Shell (`lspci`/`lsusb`) | No | No | No | No |
| Python `psutil`/`os` | Partial | Yes | No | No |
| Generic MCP Wrappers | Yes | No | Yes | No |
| **wOS (`wos-hw`+`mcp`)** | **Yes** | **Yes** | **Yes** | **Yes (TOML)** |

---

## III. Proposed Architecture and Methodology

Fig. 1 illustrates the four-layer pipeline implemented in **wOS**.

![Fig. 1. Four-layer deterministic hardware discovery stack from Linux /sys to wos-mcp.](figures/fig1_architecture.pdf)

### A. Kernel-Direct Rust Scanner (`wos-hw`)

`wos-hw` exposes `scan_sysfs(sys_root: &Path)` across eight modules: `pci`, `usb`, `serial`, `gpu`, `audio`, `net`, `block`, and `sysfs`. It collects unique bound kernel drivers into a `BTreeSet` and computes four boolean readiness flags:

$$R = \langle r_{\text{gpu}}, r_{\text{audio}}, r_{\text{iot}}, r_{\text{net}} \rangle \quad (1)$$

where $r_{\text{gpu}}$ holds iff at least one GPU reports CUDA readiness, $r_{\text{audio}}$ iff ALSA cards exist, $r_{\text{iot}}$ iff USB/UART serial nodes exist, and $r_{\text{net}}$ iff a non-loopback NIC has `operstate == "up"`.

### B. Zero-Copy Python Bridge (`wos_sys`) and `wos-mcp`

`crates/wos-sys` compiles `wos-hw` via `PyO3` and `maturin` into `wos_sys`, exposing `scan_hardware()` and subsystem getters directly to Python 3.15.3. Above it, `wos_runtime/mcp_server.py` implements JSON-RPC 2.0 over `stdio` (`protocolVersion: 2024-11-05`) with three tools: `wos_system_status`, `wos_scan_hardware`, and `wos_check_project`. Given a workload profile $P \in \mathcal{P}$ from `profiles/*.toml`, `wos_check_project` enforces the pre-flight contract:

$$\text{Allow}(P, M) \iff P \in \mathcal{P} \;\land\; \forall d \in \text{Req}(P), \; d \in M.\text{drivers} \quad (2)$$

If $P \notin \mathcal{P}$, the server aborts immediately with JSON-RPC error code `-32602` without touching the filesystem.

**Listing 1: Pre-flight contract check in `wos_runtime/mcp_server.py`.**

```python
if name == "wos_check_project":
    profiles = load_profiles()
    prof_name = args.get("profile", "")
    if prof_name not in profiles:
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": -32602,
                          "message": f"Unknown profile: {prof_name}"}}
    payload = validate_profile_hardware(
        profiles[prof_name], wos_sys.scan_hardware())
```

**Listing 2: Deterministic driver aggregation in `crates/wos-hw/src/lib.rs`.**

```rust
let mlops_gpu_ready = gpus.iter().any(|g| g.cuda_ready);
let audio_dsp_ready = !audio_devices.is_empty();
let iot_serial_ready = !serial_devices.is_empty();
let network_ready = network_interfaces
    .iter().any(|n| n.name != "lo" && n.operstate == "up");
```

### C. Declarative Workload Profiles (`profiles/*.toml`)

**wOS** ships five declarative TOML profiles validated by `wos_check_project`: `suite-wisrovi.toml` (23-package Python and FastMCP stack), `neuralforge-mlops.toml` (GPU/CUDA Vision training), `esp32-aura-iot.toml` (UART serial `cdc_acm`/`cp210x` telemetry), `data-fabric.toml` (distributed messaging and ACID persistence), and `process-audio.toml` (ALSA DSP verification). Binding workload admission to (2) guarantees that an LLM agent cannot schedule a CUDA sweep or an ESP32 firmware flash on an unequipped node.

---

## IV. Experimental Setup

All measurements were collected on the real host environment recorded in `evidencias/environment.json`: Linux kernel `7.0.0-42-generic` (`x86_64`), Intel Core i7-9700F (8 cores), `rustc 1.88.0`, and **wOS** commit `075d7b3`. For **RQ1**, we executed $N=30$ sequential runs of: (a) `wos_sys.scan_hardware()` inside `wisrovi/wos:v0.1.0-python3.15` (Python 3.15.3), (b) `wos-mcp` `wos_scan_hardware` and `wos_check_project` (`neuralforge-mlops`), (c) the release Rust binary `wos-cli hw scan --json`, and (d) a Python `subprocess` baseline invoking `lspci`, `lsusb`, `lsblk -J`, `ip -j addr`, and `uname -r`. For **RQ2**, we dispatched $c \in \{1, 5, 10, 25\}$ concurrent threads against `wos-cli`.

---

## V. Results and Discussion

### A. RQ1: Latency and Variance

On the test host, `wos-hw` discovered the full hardware topology summarized in Table III, including $18$ active kernel drivers (`ahci`, `btusb`, `nvidia`, `nvme`, `r8169`, `rtw88_8822be`, `snd_hda_intel`, `xhci_hcd`, among others).

**TABLE III: Real Host Hardware Topology Discovered by `wos-hw`**

| Subsystem | Count | Readiness / Status | Value |
| :--- | ---: | :--- | ---: |
| PCI Devices | 22 | `mlops_gpu_ready` | `true` |
| USB Devices | 6 | `audio_dsp_ready` | `true` |
| Serial UART | 0 | `iot_serial_ready` | `false` |
| ALSA Audio | 2 | `network_ready` | `true` |
| Net Interfaces | 30 | Active Drivers | 18 |
| Block / GPUs | 2 / 1 | Kernel Release | `7.0.0-42` |

Table II and Fig. 2 summarize the $N=30$ latency distributions. Calling `wos_sys.scan_hardware()` in-process reduces median latency from $25.625\text{ ms}$ (subprocess baseline) to $2.929\text{ ms}$ ($88.5\%$ reduction), while `wos-mcp` `wos_scan_hardware` achieves $2.939\text{ ms}$ with a standard deviation of just $0.322\text{ ms}$.

**TABLE II: Hardware Discovery Latency ($N=30$ Real Host Runs, ms)**

| Method | Mean | Std | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | ---: | ---: | ---: | ---: | ---: |
| PyO3 `wos_sys` | 3.977 | 3.106 | 2.929 | 10.839 | 17.880 |
| MCP `wos_scan_hardware` | 2.985 | 0.322 | 2.939 | 3.802 | 3.810 |
| MCP `wos_check_project` | 3.867 | 1.602 | 3.517 | 4.942 | 12.178 |
| Rust CLI `wos-cli` | 19.768 | 1.291 | 19.584 | 22.280 | 22.707 |
| Baseline `subprocess` | 26.839 | 2.777 | 25.625 | 33.441 | 33.803 |

![Fig. 2. Median (p50) and tail (p95) latency across N=30 real discovery runs.](figures/fig2_latency_comparison.pdf)

### B. RQ2: Concurrent Scaling and Ablation

Comparing `wos-cli` ($19.584\text{ ms}$ $p_{50}$) against `wos_sys` ($2.929\text{ ms}$ $p_{50}$) isolates an $85.0\%$ process-spawn and JSON-CLI overhead ($16.655\text{ ms}$), confirming that in-process `PyO3` binding is the primary latency win. Under concurrency (Table IV and Fig. 3), `wos-cli` scales from $46.60\text{ req/s}$ at $c=1$ to $221.90\text{ req/s}$ at $c=25$.

**TABLE IV: Concurrent Scaling of `wos-cli hw scan --json` (ms, req/s)**

| Workers | Wall (ms) | Throughput | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 21.458 | 46.60 req/s | 20.556 | 20.556 | 20.556 |
| 5 | 26.239 | 190.56 req/s | 22.093 | 24.984 | 24.984 |
| 10 | 45.978 | 217.50 req/s | 38.311 | 42.311 | 42.311 |
| 25 | 112.662 | 221.90 req/s | 79.519 | 99.754 | 103.050 |

![Fig. 3. Throughput and tail latency of wos-cli from 1 to 25 concurrent workers.](figures/fig3_concurrency_scaling.pdf)

### C. RQ3: Failure Modes and Edge Cases

We observed two real edge cases during evaluation:
1. **Absent Hardware:** Because the host had $0$ serial UART devices connected, `wos-hw` deterministically reported `serial_devices: []` and `iot_serial_ready: false` without raising exceptions, allowing an agent to abort IoT flashing cleanly.
2. **Path-Traversal Profile Probe:** Passing `"../../etc/passwd"` to `wos_check_project` triggered immediate rejection (`code: -32602`, `"Unknown profile: ../../etc/passwd"`).

### D. Threats to Validity

**Internal Validity:** Host page-cache warmth across $N=30$ runs reduces variance for `sysfs` reads; we report full $p_{95}$/$p_{99}$ tails and standard deviations to expose outliers (e.g., $17.880\text{ ms}$ first-call warm-up in `wos_sys`). **External Validity:** Benchmarks were recorded on `x86_64` Linux with an NVIDIA GPU; ARM64 SBCs with slower eMMC/sysfs buses will exhibit different absolute latencies. **Construct Validity:** The `subprocess` baseline invokes five standard Linux utilities sequentially, matching the minimum command set needed to cover PCI, USB, block, network, and kernel metadata.

---

## VI. Data and Code Availability

All Rust crates, Python modules, TOML profiles, and the 1-command reproducibility harness (`evidencias/run_all.sh`, `bench_paper_idi1.json`, `environment.json`) are open-source under the MIT License at `https://github.com/wisrovi/wOS`.

---

## VII. Broader Impact and Ethics

Deterministic hardware truth prevents autonomous agents from dispatching incompatible GPU or IoT jobs, reducing wasted cluster energy and bricked embedded devices. Exposing only read-only `/sys` metadata and rejecting unwhitelisted profile names minimizes privilege escalation surfaces.

---

## VIII. Conclusion and Future Work

We demonstrated that combining a Rust `sysfs` scanner (`wos-hw`), a `PyO3` zero-copy bridge (`wos_sys`), and a contract-enforcing JSON-RPC server (`wos-mcp`) cuts median hardware discovery latency by $88.5\%$ while maintaining strict determinism and safety. Future work will extend `wos-hw` to bare-metal Wayland DRM/KMS telemetry and ARM64 NPU discovery.

---

## Acknowledgment

This work is part of the **wOS** Binary Universe Operating System research initiative within the `wisrovi-suit` ecosystem.

---

## References

1. S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, and Y. Cao, "ReAct: Synergizing reasoning and acting in language models," in *International Conference on Learning Representations (ICLR)*, 2023.
2. T. Schick, J. Dwivedi-Yu, R. Dessì, R. Raileanu, M. Lomeli, L. Zettlemoyer, N. Cancedda, and T. Scialom, "Toolformer: Language models can teach themselves to use tools," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.
3. P. Mochel, "The sysfs filesystem," in *Proceedings of the Linux Symposium*, vol. 1, pp. 313–326, 2005.
4. R. Love, *Linux Kernel Development*, 3rd ed. Addison-Wesley Professional, 2010.
5. D. P. Bovet and M. Cesati, *Understanding the Linux Kernel*, 3rd ed. O'Reilly Media, 2005.
6. D. Merkel, "Docker: Lightweight Linux containers for consistent development and deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.
7. N. D. Matsakis and F. S. Klock II, "The Rust language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014.
8. S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023.
