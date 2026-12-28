# SHA-256 Verified Package Management and Declarative TOML Workload Profiles for Modular Linux Distributions

**Author:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
*AI Leader & Solutions Architect, wisrovi-suit* (https://github.com/wisrovi/w-cli)  
Badajoz, Extremadura, Spain  
wisrovi.rodriguez@gmail.com

---

## Abstract

Zero-base `FROM scratch` Linux distributions exclude `apt`, `dpkg`, and `apk` to minimize image size, leaving operators without on-demand software installation or workload-level hardware validation. We present the modular provisioning layer of **wOS**: a $710.2$ KiB ($727,272$-byte) native Rust package manager (`wos-pkg`) that enforces FIPS 180-4 SHA-256 digest verification before committing binaries to `/opt/wos/apps` or `/usr/local/bin`, paired with declarative TOML workload profiles (`profiles/*.toml`) validated against live kernel telemetry. Across $N=30$ real measurements at commit `1159b3f`, `wos-pkg list` executes in $0.952$ ms median latency, SHA-256 verification scales linearly from $1.579$ ms (`wos-pkg`, $710.2$ KiB) to $4.236$ ms (`wos-desktop`, $1.84$ MiB), and TOML hardware gates evaluate all five ecosystem profiles in $1$ $\mu$s median latency inside `wOS Python 3.15`.

**Keywords:** Package Management, SHA-256, Rust, TOML Profiles, Hardware Gating, wOS

---

## I. Introduction

Immutable `FROM scratch` containers [1] strip legacy package managers to eliminate distribution bloat and supply-chain drift. Yet developers and MLOps teams still require on-demand optional tools (such as `wpokemon-kids`, `wagents-toolkit`, `brave-full`, or `libreoffice-full`) and a reproducible mechanism to verify whether a host satisfies the GPU, audio, or IoT serial requirements of a workload before launching it.

In **wOS**, `crates/wos-pkg` and `profiles/*.toml` bridge this gap without reintroducing `apt` or `dpkg`. Written in memory-safe Rust [2], [3], `wos-pkg` tracks installed state in `/var/lib/wos-pkg/installed.json` and requires cryptographic SHA-256 [4] verification on binary payloads [5], while `wos_runtime/profiles.py` validates five TOML profiles against live `wos_sys` telemetry.

**Track Justification (I+D — Investigación y Desarrollo):** This paper qualifies as Research and Development (**I+D**) because it formulates and empirically evaluates a dual-layer integrity and capability-gating model for zero-base Linux distributions, quantifying linear SHA-256 verification scaling on real binaries and microsecond-level hardware contract gating inside isolated containers.

We investigate three research questions:
- **RQ1 (Catalog & Digest Latency):** What is the $N=30$ latency of `wos-pkg list` and SHA-256 verification across real **wOS** release binaries ($710$ KiB to $1.84$ MiB)?
- **RQ2 (Declarative Profile Gating):** How fast and accurately does `validate_profile_hardware` evaluate all five `profiles/*.toml` manifests inside a headless container without GPU/serial passthrough?
- **RQ3 (Footprint & Desktop Integration):** How does `wos-pkg` integrate with **wOS Store** (`:8899`) while maintaining a compact CLI binary?

---

## II. Related Work

Cappos et al. [5] demonstrated that package managers lacking strict cryptographic verification expose hosts to replay and arbitrary-binary attacks. Traditional Linux managers (`apt`, `dnf`) embed large dependency resolvers and Python/C++ runtimes unsuitable for $75.40$ MB static `musl` images. Moreover, SAT-based dependency resolution introduces non-deterministic state drift across edge nodes when upstream mirrors update mid-rollout. FIPS 180-4 [4] standardizes SHA-256 digests for integrity checks. **wos-pkg** pairs a minimal Rust binary with declarative TOML workload contracts rather than full SAT dependency graphs.

---

## III. Proposed Architecture

### A. SHA-256 Package Lifecycle (`wos-pkg`)

Each `PackageSpec` in `crates/wos-pkg` binds a package identifier to its expected SHA-256 digest. Before committing any downloaded artifact to `/opt/wos/apps` or `/usr/local/bin`, `wos-pkg` computes the digest and aborts on mismatch. State is persisted atomically in `/var/lib/wos-pkg/installed.json`, powering both the CLI and the visual **wOS Store** (Fig. 1). Table I summarizes the four built-in on-demand packages.

**Table I: On-Demand Packages Managed by `wos-pkg`**

| Package ID | Install Target | Verification / State |
| :--- | :--- | :--- |
| `wpokemon-kids` | `/opt/wos/apps` | SHA-256 + `installed.json` |
| `wagents-toolkit` | `/usr/local/bin` | SHA-256 + `installed.json` |
| `brave-full` | `/opt/wos/apps` | SHA-256 + `installed.json` |
| `libreoffice-full` | `/opt/wos/apps` | SHA-256 + `installed.json` |

![Visual wOS Store (wos-pkg) frontend inside wOS Desktop (:8899).](figures/fig3_pkg_store_live.pdf)
*Fig. 1: Visual **wOS Store** (`wos-pkg`) frontend inside **wOS Desktop** (`:8899`).*

### B. Declarative Workload Profiles (`profiles/*.toml`)

Table II lists the five official **wOS** TOML profiles evaluated by `wos_runtime/profiles.py`:

$$\text{Ready}(P, H) \iff \text{missing\_drivers}(P, H) = \emptyset \;\land\; \text{hw\_ok}(P, H) \qquad (1)$$

**Table II: Official Declarative Workload Profiles in `profiles/*.toml`**

| Profile | Domain | Hardware / Driver Gate |
| :--- | :--- | :--- |
| `suite-wisrovi` | 23 PyPI + FastMCP | Host network / Python 3.15 |
| `neuralforge-mlops` | Vision / YOLO MLOps | NVIDIA GPU + CUDA driver |
| `esp32-aura-iot` | ESP32-C6 / AURA IoT | USB UART (`cdc_acm`/`cp210x`) |
| `data-fabric` | Kafka/Redis/Postgres | Network interfaces up |
| `process-audio` | Audio DSP / Mel | ALSA sound card driver |

**Listing 1: Real workload manifest `profiles/neuralforge-mlops.toml`.**

```toml
[project]
name = "neuralforge-mlops"
category = "mlops-gpu"
[hardware]
required_capabilities = ["mlops_gpu_ready"]
preferred_drivers = ["nvidia", "nvidia-modeset"]
[runtime]
python_min = "3.15"
packages = ["wyolo", "wcontainer", "wpipe", "wredis", "wpostgresql"]
```

**Listing 2: Hardware capability gate in `python/wos_runtime/profiles.py`.**

```python
def validate_profile_hardware(profile: ProjectProfile, manifest: dict) -> dict:
    readiness = manifest.get("readiness", {})
    active_drivers = set(readiness.get("active_drivers", []))
    missing_caps = [c for c in profile.required_capabilities if not readiness.get(c, False)]
    matched = [d for d in profile.preferred_drivers if d in active_drivers]
    return {"profile": profile.name, "ready": len(missing_caps) == 0,
            "missing_capabilities": missing_caps, "matched_drivers": matched}
```

Operator workflows invoke `wos-pkg` either directly from SSH (`wos-pkg list`, `install`, `remove`) or through CSRF-protected endpoints in `wos-desktop` (`GET /api/packages`, `POST /api/packages/install`, and `POST /api/packages/remove`).

---

## IV. Experimental Setup

All measurements were collected via `evidencias/bench_paper_id4.py` on Linux `7.0.0-42-generic` (`x86_64`), `rustc 1.88.0`, at **wOS** commit `1159b3f`. For **RQ1**, we executed $N=30$ runs of `wos-pkg list` ($727,272$-byte release binary) and $N=30$ SHA-256 verifications across four release executables: `wos-pkg` ($727,272$ B), `wos-cli` ($841,816$ B), `wos-tui` ($1,384,336$ B), and `wos-desktop` ($1,933,936$ B). For **RQ2**, we mounted `profiles/` into `wisrovi/wos:v0.1.0-python3.15` (with `/sys:ro` and without GPU or serial passthrough) and ran $N=30$ evaluations of `validate_profile_hardware` per profile.

---

## V. Results and Discussion

### A. RQ1: Catalog Latency and SHA-256 Scaling

`wos-pkg list` completes in $0.952$ ms median ($0.788$ ms min, $1.107$ ms mean, $0.536$ ms std, $2.607$ ms $p_{95}$, $2.902$ ms $p_{99}$). As shown in Table III and Fig. 2, SHA-256 verification scales linearly with binary size at $\approx 2.2$ ms per MiB: from $1.579$ ms ($p_{50}$) on `wos-pkg` ($710.2$ KiB) to $4.236$ ms ($p_{50}$) on `wos-desktop` ($1.84$ MiB).

**Table III: SHA-256 Verification Latency Across wOS Binaries ($N=30$, ms)**

| Binary | Bytes | Mean | Std | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `wos-pkg` | 727,272 | 1.675 | 0.358 | 1.579 | 2.044 | 3.418 |
| `wos-cli` | 841,816 | 1.898 | 0.262 | 1.838 | 2.144 | 3.218 |
| `wos-tui` | 1,384,336 | 3.296 | 0.643 | 3.112 | 4.170 | 6.304 |
| `wos-desktop` | 1,933,936 | 4.739 | 2.947 | 4.236 | 4.689 | 20.289 |

![Linear SHA-256 digest verification scaling across four wOS binaries (N=30).](figures/fig1_sha256_scaling.pdf)
*Fig. 2: Linear SHA-256 digest verification scaling across four **wOS** binaries ($N=30$).*

### B. RQ2 & RQ3: Profile Hardware Gating and Failure Modes

Fig. 3 reports container-side TOML gate evaluation: all five profiles evaluate in $0.001$ ms ($1$ $\mu$s) median latency ($0.001$–$0.007$ ms $p_{95}$). Crucially, `data-fabric`, `process-audio`, and `suite-wisrovi` reported `ready: true`, whereas `esp32-aura-iot` and `neuralforge-mlops` reported `ready: false` inside the unprivileged CPU-only container because neither a physical ESP32 UART nor an NVIDIA GPU runtime was exposed.

**Two-Stage Ablation:** Separating cryptographic artifact verification (`wos-pkg`, $1.579$–$4.236$ ms across prefixes `552afdaf33007102` through `16f9a3d19c4f6722`) from in-memory TOML hardware gating ($0.001$ ms) ensures that incompatible workloads fail in $1$ $\mu$s before any package installation or container download begins.

![TOML hardware-gate latency and real container readiness across five profiles (N=30).](figures/fig2_profile_gates.pdf)
*Fig. 3: TOML hardware-gate latency and real container readiness across five profiles ($N=30$).*

**Failure Modes and Threats to Validity:** **Failure Modes:** On a host without ESP32 or GPU passthrough, `wos run` deterministically gates workload startup instead of crashing mid-training. **Internal Validity:** All $N=30$ runs share OS page cache; the $20.289$ ms $p_{99}$ outlier on `wos-desktop` reflects cold-read variance. **External Validity:** Measurements reflect `x86_64` SHA-256 hardware throughput; ARMv8 crypto extensions exhibit different slopes. **Construct Validity:** Binary SHA-256 checks measure local digest verification without network download time.

---

## VI. Data and Code Availability

All Rust sources (`crates/wos-pkg`), TOML manifests (`profiles/`), and `evidencias/run_all.sh` are open-source under the MIT License at https://github.com/wisrovi/wOS.

---

## VII. Broader Impact and Ethics

Enforcing SHA-256 verification and pre-flight hardware gates prevents corrupted binaries and misconfigured AI/IoT jobs on minimal edge nodes.

---

## VIII. Conclusion and Future Work

**wos-pkg** and `profiles/*.toml` deliver sub-millisecond catalog listing ($0.952$ ms), linear SHA-256 verification ($1.579$–$4.236$ ms across $710.2$ KiB–$1.84$ MiB binaries), and $1$ $\mu$s hardware gating in a $710.2$ KiB Rust binary. Integrating `wos-pkg` directly with **wOS Store** (`:8899`) and `wos-tui` keeps package provisioning consistent across headless `musl` appliances and full web desktops. Future work will add Ed25519 signature verification alongside SHA-256 digests and benchmark remote HTTPS package fetch under bandwidth-constrained edge links.

---

## Acknowledgment

This work is part of the **wOS** Binary Universe Operating System research initiative within the `wisrovi-suit` ecosystem.

---

## References

[1] D. Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.  
[2] N. D. Matsakis and F. S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014, doi: 10.1145/2692956.2663188.  
[3] S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023, ISBN: 978-1718503106.  
[4] National Institute of Standards and Technology, "Secure Hash Standard (SHS)," FIPS PUB 180-4, 2015, doi: 10.6028/NIST.FIPS.180-4.  
[5] J. Cappos, J. Samuel, S. Baker, and J. H. Hartman, "A Look in the Mirror: Attacks on Package Managers," in *Proceedings of the 15th ACM Conference on Computer and Communications Security (CCS)*, 2008, pp. 565–574, doi: 10.1145/1455770.1455841.
