# Zero-Base Operating System Engineering: Architectural Parity and Footprint Scaling Across Static musl, Python 3.15, and Embedded Web Desktop Editions

**Author:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
*AI Leader & Solutions Architect, wisrovi-suit* ([https://github.com/wisrovi/w-cli](https://github.com/wisrovi/w-cli))  
Badajoz, Extremadura, Spain  
wisrovi.rodriguez@gmail.com

---

## Abstract

Conventional Linux containers and appliance images inherit distribution layers such as Ubuntu or Alpine, pulling in package managers, dynamic C libraries, and legacy user-space utilities that inflate attack surfaces and obscure build provenance. We present the multi-edition architecture of **wOS**, a Linux operating system compiled 100% `FROM scratch` from upstream sources across three parity-aligned editions: **wOS Lite** (static `musl`, $0$ `glibc`, $0$ Python), **wOS Python 3.15** (`glibc` + Python 3.15.3 + `PyO3`), and **wOS Desktop** (adding a single-binary Rust web desktop on port `8899`). Empirical measurements on an 8-core Intel i7-9700F host show that **wOS Lite** occupies $172.32$ MB uncompressed ($75.40$ MB `gzip -9` rootfs) and achieves a $237.94$ ms median cold start ($N=30$), outperforming both `alpine:3.21` ($340.72$ ms) and `ubuntu:24.04` ($267.05$ ms) while preserving identical `Zsh 5.9` and `wos-tui` terminal ergonomics across all three editions.

**Keywords:** FROM scratch, musl, Rust, Python 3.15.3, Container Footprint, Cold Start, Operating Systems, wOS

---

## 1. Introduction

Modern AI, edge IoT, and MLOps workloads require predictable Linux user spaces that boot rapidly, expose identical operator tooling across headless and GUI deployments, and avoid distribution-specific bloat. Standard container workflows [1] typically start from `ubuntu` or `alpine` base images, inheriting external repositories and divergent shell defaults. Building directly from upstream source code—as pioneered by Linux From Scratch [4]—eliminates hidden base layers, yet manual LFS builds rarely enforce strict feature parity across static `musl` [6], Python, and web-desktop targets.

**wOS** addresses this gap by organizing three `FROM scratch` editions around a single Rust [2, 3] workspace (`wos-init`, `wos-hw`, `wos-cli`, `wos-tui`, `wos-pkg`, `wos-browser`, `wos-desktop`, and `wos-sys`) and a canonical parity rule: **wOS Lite** and **wOS Python 3.15** deliver identical `Zsh 5.9` (`jonathan`), `wos fetch`, and Rust CLI/TUI ergonomics, differing strictly by the inclusion of `Python 3.15.3` and `glibc`.

**Track Justification (D — Desarrollo):** This paper belongs to the **Desarrollo (D)** track because its primary contribution is reproducible systems engineering: compiling a multi-edition Linux distribution from upstream sources, enforcing binary purity constraints (`0` `glibc` in Lite), and quantifying real image footprints, cold-start latency, and directory-level ablations.

We answer three empirical questions:

- **RQ1 (Footprint Scaling):** How do uncompressed Docker image sizes and `gzip -9` rootfs archives scale across `Lite`, `Python 3.15`, and `Desktop` relative to `alpine:3.21` and `ubuntu:24.04`?
- **RQ2 (Cold-Start Latency):** What is the $N=30$ cold-start latency distribution of each **wOS** edition compared to standard base images?
- **RQ3 (Purity & Layer Ablation):** Does **wOS Lite** maintain strict `0` `glibc` / `0` Python purity, and how much storage does each directory layer contribute?

---

## 2. Related Work

Containerization [1] popularized layered root filesystems, while unikernels [5] demonstrated that removing general-purpose OS layers dramatically reduces boot latency. Linux From Scratch [4] documents manual upstream compilation, and `musl libc` [6] enables compact static binaries without `glibc` NSS/locale overhead. Unlike single-target minimal images such as `alpine:3.21`, **wOS** provides a three-tier continuum sharing one Rust codebase and identical terminal UX.

---

## 3. Proposed Architecture and Parity Rules

Every **wOS** edition starts from an empty `scratch` layer and is populated by a dedicated Dockerfile: `docker/Dockerfile.lite` (SSH `:2224`), `docker/Dockerfile.python` (SSH `:2223`), and `docker/Dockerfile` (SSH `:2222` + Web Desktop `:8899`). Table I summarizes the architectural matrix.

**Table I: Official wOS Editions and Parity Matrix** (`tab:editions`)

| Edition | C Runtime | Python 3.15.3 | Zsh + wos-tui | Ports |
| :--- | :---: | :---: | :---: | :---: |
| **wOS Lite** | Static `musl` | No ($0\%$) | Yes | SSH `:2224` |
| **wOS Python 3.15** | `glibc` | Yes (`PyO3`) | Yes | SSH `:2223` |
| **wOS Desktop** | `glibc` | Yes (`PyO3`) | Yes + GUI | SSH `:2222`, `:8899` |

**Listing 1:** Automated purity and directory probe executed per edition.

```bash
GLIBC=$(find / -name 'libc.so*' 2>/dev/null | wc -l)
PY=$(command -v python3 >/dev/null 2>&1 && python3 --version || echo none)
ZSH=$(command -v zsh >/dev/null 2>&1 && zsh --version || echo none)
WOS_BINS=$(ls -1 /usr/local/bin/wos* 2>/dev/null | wc -l)
```

**Listing 2:** Zero-base `FROM scratch` assembly in `docker/Dockerfile.lite`.

```dockerfile
FROM scratch
COPY --from=musl-builder /out/ /
COPY --from=rust-builder /build/target/x86_64-unknown-linux-musl/release/wos-init /usr/local/bin/wos-init
ENTRYPOINT ["/usr/local/bin/wos-init"]
CMD ["serve"]
```

### 3.1 Terminal Parity Rule (`Lite` vs. `Python 3.15`)

Both headless editions share the same `Zsh 5.9` (`jonathan`) shell, `wos-welcome.sh` MOTD banner, `wos-tui` (`ratatui`), and static Rust/Go user-space tools (`eza`, `bat`, `btm`, `duf`, `dust`, `rg`, `jaq`, `gping`, `fzf`, `broot`, `zellij`, `gitui`, `xh`). **wOS Lite** achieves this with `FROM scratch` + static `musl` binaries and `nano` aliased as `edit`, whereas **wOS Python 3.15** adds `glibc`, `Python 3.15.3`, `wos_sys`, and `wos_runtime` without altering operator muscle memory. Across the eight-crate Rust workspace, `wos-init`, `wos-hw`, `wos-cli`, `wos-tui`, `wos-pkg`, and `wos-browser` compile for both `musl` and `glibc`, whereas `wos-sys` (`PyO3`) is added in **Python 3.15** and `wos-desktop` (`:8899`) is exclusive to **Desktop**. Figure 4 (`fig:desktop_live`) shows the full **wOS Desktop** edition running natively on port `8899`.

![Live wOS Desktop (:8899) environment with custom SVG dock and telemetry bar.](figures/fig4_desktop_live.pdf)  
**Figure 4 (`fig:desktop_live`):** Live **wOS Desktop** (`:8899`) environment with custom SVG dock and telemetry bar.

---

## 4. Experimental Setup

All measurements were collected via `evidencias/run_all.sh` on the host recorded in `evidencias/environment.json`: Linux `7.0.0-42-generic` (`x86_64`), Intel Core i7-9700F (8 cores, $32$ GB RAM), Docker `29.1.3`, `rustc 1.88.0`, and **wOS** commit `075d7b3`. For **RQ1**, we inspected `docker image inspect` sizes and measured compressed rootfs archives via `docker export | gzip -9 | wc -c`. For **RQ2**, we executed $N=30$ cold-start `docker run --rm --entrypoint sh <tag> -c true` invocations per image. For **RQ3**, we probed live containers for `libc.so*`, Python, Zsh, `wos*` binaries, and directory disk usage (`du -sk`). Additionally, all editions adhere to the repository's continuous verification suite (`scripts/verify_wos.sh`) validating SSH, shell, and runtime readiness.

---

## 5. Results and Discussion

### 5.1 RQ1: Footprint Scaling Across Editions and Baselines

Table II (`tab:footprint`) and Figure 1 (`fig:footprint`) present exact image and compressed rootfs sizes. **wOS Lite** packages a full Rust CLI/TUI, Zsh 5.9, BusyBox, and Dropbear SSH into $172.32$ MB uncompressed ($75.40$ MB `gzip -9`). Adding Python 3.15.3 and `glibc` in **wOS Python 3.15** increases the compressed rootfs by only $30.69$ MB ($+40.7\%$, to $106.09$ MB), while **wOS Desktop** reaches $398.65$ MB compressed ($852.54$ MB Docker) due to embedded desktop assets and GUI tooling.

**Table II: Measured Image Footprint vs. External Baselines** (`tab:footprint`)

| Image | Docker (MB) | RootFS gz (MB) | GLIBC | Python |
| :--- | ---: | ---: | ---: | ---: |
| `alpine:3.21` | 7.43 | 3.33 | 0 | None |
| `ubuntu:24.04` | 74.59 | 28.45 | 1 | None |
| **wOS Lite** | **172.32** | **75.40** | **0** | **None** |
| **wOS Python 3.15** | **248.44** | **106.09** | 1 | `3.15.3` |
| **wOS Desktop** | **852.54** | **398.65** | 1 | `3.15.3` |

![Uncompressed Docker image size vs. gzip -9 rootfs archive size.](figures/fig1_footprint.pdf)  
**Figure 1 (`fig:footprint`):** Uncompressed Docker image size vs. `gzip -9` rootfs archive size.

### 5.2 RQ2: Cold-Start Latency ($N=30$)

As shown in Table III (`tab:coldstart`) and Figure 2 (`fig:coldstart`), **wOS Lite** achieves a median cold start of $237.94$ ms ($p_{95}=276.67$ ms, $\sigma=17.75$ ms), and **wOS Python 3.15** follows closely at $244.40$ ms ($p_{95}=285.65$ ms). Both headless **wOS** editions start faster and with lower variance than `ubuntu:24.04` ($267.05$ ms, $\sigma=41.94$ ms) and `alpine:3.21` ($340.72$ ms, $\sigma=44.03$ ms) on the same host, while **wOS Desktop** averages $351.64$ ms ($p_{50}=350.33$ ms). This $30.2\%$ cold-start advantage of **wOS Lite** over `alpine:3.21` stems from minimal overlayfs metadata layers (two compact layers) and static `musl` linking that avoids dynamic loader symbol resolution during process startup.

**Table III: Container Cold-Start Latency Distribution ($N=30$, ms)** (`tab:coldstart`)

| Image | Min | Mean | Std | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **wOS Lite** | 218.90 | 241.89 | 17.75 | **237.94** | 276.67 | 286.66 |
| **wOS Python 3.15** | 220.77 | 247.79 | 17.73 | **244.40** | 285.65 | 286.88 |
| `ubuntu:24.04` | 217.77 | 272.67 | 41.94 | 267.05 | 326.99 | 402.27 |
| `alpine:3.21` | 257.80 | 341.88 | 44.03 | 340.72 | 401.95 | 430.20 |
| **wOS Desktop** | 267.26 | 351.64 | 50.18 | 350.33 | 441.05 | 451.13 |

![Cold-start latency boxplots across N=30 docker run invocations.](figures/fig2_coldstart.pdf)  
**Figure 2 (`fig:coldstart`):** Cold-start latency boxplots across $N=30$ `docker run` invocations.

### 5.3 RQ3: Purity Verification and Layer-by-Layer Ablation

**wOS Lite** passed the purity check with `GLIBC=0`, `PY=none`, `ZSH=zsh 5.9`, and `WOS_BINS=4`, while **wOS Python 3.15** and **wOS Desktop** reported `Python 3.15.3` and `GLIBC=1` (with `WOS_BINS=6` on Desktop). Table IV (`tab:ablation`) and Figure 3 (`fig:ablation`) quantify the exact directory-level footprint growth across the three **wOS** editions.

**Table IV: Directory-Level Footprint Ablation Across wOS Editions** (`tab:ablation`)

| Edition | `/usr/local` | `/bin+/usr/bin+/sbin` | `/opt/wos` | `wos*` Bins |
| :--- | ---: | ---: | ---: | ---: |
| **wOS Lite** | 160.48 MB | 4.50 MB | 44 KB | 4 |
| **wOS Python 3.15** | 197.15 MB | 13.04 MB | 424 KB | 4 |
| **wOS Desktop** | 259.59 MB | 23.84 MB | 1,260 KB | 6 |

![Directory-level footprint ablation across the three wOS editions.](figures/fig3_ablation.pdf)  
**Figure 3 (`fig:ablation`):** Directory-level footprint ablation across the three **wOS** editions.

### 5.4 Failure Modes and Threats to Validity

**Failure Modes:** On **wOS Lite**, attempting to invoke `python3` or dynamically linked `glibc` binaries fails deterministically because neither runtime exists, preserving strict static isolation. Similarly, running headless editions (**Lite** or **Python 3.15**) without `wos-desktop` ensures port `8899` remains closed, reducing the network attack surface to Dropbear SSH alone while preserving identical `Zsh 5.9` operator workflows. **Internal Validity:** Host Docker daemon scheduling introduces $\pm 17$–$50$ ms jitter across $N=30$ runs; reporting $p_{50}$, $p_{95}$, and $p_{99}$ prevents outlier masking. **External Validity:** Measurements reflect `x86_64` Linux; ARM64 targets require cross-compiling the Rust workspace. **Construct Validity:** `rootfs_gz_mb` measures the compressed container filesystem via `gzip -9`, excluding the $\approx 17$ MB Linux kernel and GRUB stage required for bare-metal ISO boot.

---

## 6. Data and Code Availability

All Dockerfiles, Rust crates, and the 1-command reproducibility harness (`evidencias/run_all.sh`, `bench_paper_d1.json`, `environment.json`) are available under the MIT License at [https://github.com/wisrovi/wOS](https://github.com/wisrovi/wOS).

---

## 7. Broader Impact and Ethics

Eliminating opaque distribution base layers improves software supply-chain auditability for edge AI and industrial IoT deployments, allowing operators to verify every binary compiled from upstream source.

---

## 8. Conclusion and Future Work

We demonstrated that **wOS** achieves full terminal parity across three `FROM scratch` editions while keeping **wOS Lite** at $75.40$ MB compressed with $0$ `glibc` dependencies and a $237.94$ ms median cold start. Adding `Python 3.15.3` and `PyO3` (`wos_sys`) in **wOS Python 3.15** adds only $30.69$ MB to the compressed rootfs ($106.09$ MB total) while preserving $244.40$ ms median startup, and **wOS Desktop** scales cleanly to a full single-binary web environment on port `8899` without abandoning the underlying `Zsh 5.9` operator workflow.

This three-tier design enables teams to standardize on one Rust codebase and one terminal muscle-memory interface across constrained IoT gateways, headless MLOps GPU workers, and interactive developer workstations. Future work will extend automated multi-arch builds to `aarch64` edge boards, measure full bare-metal ISO boot times under QEMU/UEFI with `baremetal/build_iso.sh`, and evaluate `wprotect` in-memory model decryption overhead on **wOS Python 3.15**.

---

## Acknowledgment

This work is part of the **wOS** Binary Universe Operating System engineering effort within the `wisrovi-suit` ecosystem.

---

## References

- [1] `merkel2014docker`: Dirk Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.
- [2] `klabnik2023rust`: Steve Klabnik and Carol Nichols, *The Rust Programming Language*, 2nd ed., No Starch Press, 2023, ISBN 978-1718503106.
- [3] `matsakis2014rust`: Nicholas D. Matsakis and Felix S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014, doi: 10.1145/2692956.2663188.
- [4] `beekmans2016lfs`: Gerard Beekmans, *Linux From Scratch*, Linux From Scratch Project, 2016.
- [5] `manco2017unikernels`: Filipe Manco, Costin Lupu, Florian Schmidt, Jose Mendes, Simon Kuenzer, Sumit Sati, Kenichi Yasukata, Costin Raiciu, and Felipe Huici, "My VM is Lighter (and Safer) than Your Container," in *Proc. 26th Symposium on Operating Systems Principles (SOSP)*, pp. 218–233, 2017, doi: 10.1145/3132747.3132763.
- [6] `felker2015musl`: Rich Felker, "musl libc: A Lightweight, Fast, Simple, Free C Standard Library," *Linux Journal*, 2015.
