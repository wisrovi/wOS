# Continuous Multi-Edition Verification and Reproducible Audiovisual Twin Generation for From-Scratch Operating Systems

**Author:** William Steve Rodriguez Villamizar (`wisrovi-suit`, Badajoz, Extremadura, Spain, `wisrovi.rodriguez@gmail.com`)

## Abstract
Validating a multi-edition operating system built `FROM scratch` requires verifying both low-level Rust systems invariants and high-level user-facing terminal/desktop workflows, while producing reproducible demonstration evidence without manual screen recording. This paper presents and evaluates the automated quality-assurance and audiovisual twin pipeline of `wOS`, combining Rust workspace unit testing (`cargo test`), container-resident `pytest` verification (`verify_wos.sh`), and deterministic headless video synthesis (`produce_15_videos.py`). Across $N=30$ measured iterations at commit `03489b3`, Rust workspace tests complete in $219.559\,\text{ms}$ median ($244.859\,\text{ms}$ p95), and the in-container 15-test `pytest` suite (`13 passed, 2 skipped` in `v0.1.0-python3.15`) executes in $1{,}818.695\,\text{ms}$ median via `docker exec`. Simultaneously, `ffprobe` auditing of the generated `wOS/media/` corpus verifies 26 real `h264` MP4 artifacts totaling $87.11\,\text{MB}$ and $5{,}784.1\,\text{s}$ ($96.4\,\text{min}$) across `1280x720` and `1440x900` resolutions.

**Keywords:** Continuous Verification, Audiovisual Twin, Pytest, Cargo Test, Headless QA, FFmpeg, wOS.

---

## 1. Introduction
Traditional OS distributions separate unit testing from user-acceptance demonstrations: automated CI checks headless APIs, while release videos are recorded manually in GUI sessions that quickly become stale [fowler2006continuous]. For a rapidly evolving `FROM scratch` operating system like `wOS` [wos_repo_2026], manual demonstration capture is non-reproducible and cannot scale across Lite, Python 3.15, and Desktop editions.

`wOS` unifies functional verification and demonstration synthesis into a single codebase: `cargo test --workspace` validates Rust crates [matsakis2014rust], `scripts/verify_wos.sh` (16 lines) drives `pytest` inside live OCI containers [merkel2014docker], and `scripts/produce_15_videos.py` (499 lines, $18{,}583\,\text{bytes}$) synthesizes deterministic terminal (`pyte`) and browser-desktop audiovisual twins encoded with `h264` [ffmpeg2024].

### 1.1 Track Justification: Research, Development, and Innovation (I+D+i)
This work qualifies as **Research, Development, and Innovation (I+D+i)** because it introduces a transferable *Reproducible Audiovisual Twin* methodology for operating systems: coupling deterministic terminal/DOM state-machine capture (`pyte` + headless browser + TTS dialogue) directly to containerised QA verification. Beyond engineering scripts (D) and $N=30$ test-harness latency characterization (I+D), it bridges the gap between automated CI assertions and verifiable multimedia release artifacts.

---

## 2. Related Work and State-of-the-Art Comparison
Fowler and Foemmel [fowler2006continuous] established automated build-and-test pipelines, and Merkel [merkel2014docker] enabled reproducible containerised testbeds. Standard CI systems output text logs only; `wOS` extends CI into synchronized `h264` video twins (Table 1).

**Table 1: Comparison of OS Verification and Evidence Pipelines.**

| Pipeline | Rust + Pytest | Edition-Aware | Video Twin |
| :--- | :--- | :--- | :--- |
| Manual Screen Capture | External | Manual | Non-reproducible |
| Standard CI Logs | Text only | Single image | None |
| `wOS` QA + Twin | Unified ($N=30$) | `skip` / `pass` | 26 `h264` MP4s |

---

## 3. QA and Audiovisual Twin Architecture
The verification layer spans two complementary test tiers designed to isolate host-level compilation invariants from container-resident runtime behavior:

1. **Host Rust Workspace (`cargo test`):** Validates core Rust crates on the build host without container dispatch overhead.
2. **In-Container Python/PyO3 Suite (`verify_wos.sh`):** Executes 15 tests across three modules: `test_wos_runtime.py` (5 runtime tests), `test_security_and_functional.py` (8 security and functional tests), and `test_desktop_gui.py` (2 GUI tests, cleanly skipped in headless `python3.15`).

Complementarily, `produce_15_videos.py` renders SSH/terminal scenes via `pyte` and desktop scenes via headless browser automation into `h264` MP4 twins archived under `wOS/media/`. To characterize both verification responsiveness and storage efficiency, we measure the execution latency distribution $\{L_1, \dots, L_N\}$ over $N=30$ runs using median ($p_{50}$), tail ($p_{95}, p_{99}$), and dispersion ($\sigma$), while auditing each synthesized artifact $i \in \{1, \dots, 26\}$ by its container size $S_i$ (MB), duration $D_i$ (s), and resolution $(W_i, H_i)$:

$$S_{\text{total}} = \sum_{i=1}^{26} S_i, \qquad D_{\text{total}} = \sum_{i=1}^{26} D_i. \quad (1)$$

---

## 4. Experimental Setup
All QA benchmarks ran at git commit `03489b3` over $N=30$ iterations per suite: `cargo test --workspace --quiet` on the host, and `docker exec pytest -q` inside a running `wisrovi/wos:v0.1.0-python3.15` container. All 26 MP4 artifacts in `wOS/media/` were audited with `ffprobe`. Table 2 summarizes the exact testbed environment recorded in `evidencias/environment.json` and `evidencias/bench_paper_idi4.json`.

**Table 2: Measured Testbed Environment and Script Inventory.**

| Parameter | Measured Value |
| :--- | :--- |
| Host OS / Kernel | Linux `7.0.0-42-generic` (`x86_64`, `glibc 2.39`) |
| Python / Docker | Python `3.13.5` / Docker `29.1.3` |
| Target Image / Commit | `wisrovi/wos:v0.1.0-python3.15` / `03489b3` |
| Iterations / Runner | $N=30$ per suite / `verify_wos.sh` (16 lines) |
| Twin Generator | `produce_15_videos.py` (499 lines, $18{,}583\,\text{B}$) |

---

## 5. Empirical Results

### 5.1 Automated QA Execution Latency ($N=30$)
Table 3 and Fig. 1 report the measured $N=30$ execution distributions across all five benchmarked targets. Host `cargo test` finishes in $219.559\,\text{ms}$ median ($\sigma = 14.917\,\text{ms}$, $248.329\,\text{ms}$ p99), while the full 15-test in-container `pytest` suite (`13 passed, 2 skipped` in `0.75 s` internal test time) finishes in $1{,}818.695\,\text{ms}$ median ($\sigma = 80.063\,\text{ms}$, $2{,}030.728\,\text{ms}$ p99) including `docker exec` dispatch.

**Table 3: Measured QA Suite Latency ($N=30$, ms).**

| Suite | Outcome | Min | Mean | Std | p50 | p95 | p99 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `cargo test` | Pass | 199.998 | 219.687 | 14.917 | 219.559 | 244.859 | 248.329 |
| `test_wos_runtime` | 5 passed | 1,054.593 | 1,144.360 | 88.058 | 1,130.650 | 1,192.235 | 1,572.865 |
| `test_desktop_gui` | 2 skipped | 1,154.267 | 1,209.552 | 38.975 | 1,202.877 | 1,274.712 | 1,286.932 |
| `test_security_func` | 8 passed | 1,615.649 | 1,749.207 | 95.554 | 1,734.500 | 1,956.557 | 2,049.791 |
| `pytest` (full) | 13 pass, 2 skip | 1,733.269 | 1,845.852 | 80.063 | 1,818.695 | 2,004.761 | 2,030.728 |

![Figure 1: Median (p50) and p95 latency across Rust workspace tests and containerised pytest suites (N=30).](figures/fig1_qa_latency.pdf)

Comparing the end-to-end `docker exec` wall-clock latency against the internal `pytest` execution time reported inside the container quantifies the container dispatch overhead. Specifically, `test_wos_runtime.py` reports $0.03\,\text{s}$ internal test execution against $1{,}130.650\,\text{ms}$ median wall time ($\approx 1{,}100.65\,\text{ms}$ dispatch overhead); `test_desktop_gui.py` reports $0.14\,\text{s}$ internal skip time against $1{,}202.877\,\text{ms}$ median wall time ($\approx 1{,}062.88\,\text{ms}$ overhead); `test_security_and_functional.py` reports $0.60\,\text{s}$ internal execution against $1{,}734.500\,\text{ms}$ median wall time ($\approx 1{,}134.50\,\text{ms}$ overhead); and the full 15-test suite reports $0.75\,\text{s}$ internal execution against $1{,}818.695\,\text{ms}$ median wall time ($\approx 1{,}068.70\,\text{ms}$ overhead). Thus, amortizing all 15 tests into a single `docker exec` invocation saves $\approx 2.2\,\text{s}$ per CI cycle compared to invoking the three test modules separately. Across the $N=30$ runs, host `cargo test` exhibits a tight min--max span from $199.998\,\text{ms}$ to $248.329\,\text{ms}$ ($1.24\times$ ratio), whereas the full `pytest` suite spans $1{,}733.269\,\text{ms}$ to $2{,}030.728\,\text{ms}$ ($1.17\times$ ratio), and `test_wos_runtime.py` spans $1{,}054.593\,\text{ms}$ to $1{,}572.865\,\text{ms}$ ($1.49\times$ ratio) due to a single p99 tail outlier.

### 5.2 Audiovisual Twin Corpus Audit (26 Real MP4s)
`ffprobe` inspection confirms 26 valid `h264` MP4 files in `wOS/media/` totaling $87.11\,\text{MB}$ and $5{,}784.1\,\text{s}$ ($96.4\,\text{min}$), split across `1280x720` Lite/Server/Desktop explainers and `1440x900` Manifesto, App Demo, and Narrated Promo walkthroughs (Table 4, Fig. 2, and Fig. 3).

**Table 4: Audited `h264` MP4 Corpus Breakdown by Series (26 Artifacts).**

| Series | Resolution | Files | Total MB | Mean MB | Total s | Mean s |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Lite Series | `1280x720` | 5 | 27.845 | 5.569 | 1,614.69 | 322.94 |
| Server Series | `1280x720` | 5 | 21.987 | 4.397 | 1,627.31 | 325.46 |
| Desktop Series | `1280x720` | 5 | 18.717 | 3.743 | 1,686.24 | 337.25 |
| Manifesto Series | `1440x900` | 5 | 13.958 | 2.792 | 649.74 | 129.95 |
| App Demos | `1440x900` | 5 | 3.269 | 0.654 | 154.92 | 30.98 |
| Narrated Promo | `1440x900` | 1 | 1.331 | 1.331 | 51.20 | 51.20 |
| **Total** | **All (`h264`)** | **26** | **87.107** | **3.350** | **5,784.10** | **222.47** |

To provide complete auditability of the synthesized multimedia twin corpus, Table 5 enumerates every verified `h264` MP4 artifact recorded by `ffprobe` in `evidencias/bench_paper_idi4.json`, ordered by filename.

**Table 5: Complete `ffprobe` Inventory of All 26 Synthesized `wOS` MP4 Artifacts.**

| Artifact Filename | Res. | Size (MB) | Dur. (s) |
| :--- | :--- | ---: | ---: |
| `01_Lite_Arquitectura_Musl_92MB.mp4` | `1280x720` | 6.216 | 337.25 |
| `01_wOS_Manifiesto_Desde_Cero.mp4` | `1440x900` | 3.025 | 138.65 |
| `02_Lite_Ubuntu_Con_Vitaminas.mp4` | `1280x720` | 5.123 | 319.01 |
| `02_wOS_Drivers_Hardware_Real.mp4` | `1440x900` | 2.905 | 131.96 |
| `03_Lite_wos_tui_y_Herramientas.mp4` | `1280x720` | 5.410 | 328.82 |
| `03_wOS_Agentes_MCP_y_Suite_Wisrovi.mp4` | `1440x900` | 2.789 | 129.05 |
| `04_Lite_Dialogo_Sysadmin_vs_Arquitecta.mp4` | `1280x720` | 5.515 | 313.63 |
| `04_wOS_Escritorio_Moderno_y_Zsh.mp4` | `1440x900` | 2.610 | 125.04 |
| `05_Lite_Dialogo_De_Cero_a_Produccion.mp4` | `1280x720` | 5.581 | 315.98 |
| `05_wOS_Futuro_BareMetal_y_Vision.mp4` | `1440x900` | 2.629 | 125.04 |
| `06_App_wOS_Browser_wisrovi_dev.mp4` | `1440x900` | 0.781 | 35.84 |
| `06_Server_Lite_Mas_Python315.mp4` | `1280x720` | 4.637 | 337.58 |
| `07_App_wOS_Pkg_wpokemon_kids.mp4` | `1440x900` | 0.631 | 29.71 |
| `07_Server_PyO3_Hardware_y_MCP.mp4` | `1280x720` | 4.332 | 335.38 |
| `08_App_wOS_Navigator.mp4` | `1440x900` | 0.616 | 30.29 |
| `08_Server_wprotect_IA_Segura.mp4` | `1280x720` | 4.162 | 324.74 |
| `09_App_Terminal_Zsh_Jonatan.mp4` | `1440x900` | 0.663 | 31.04 |
| `09_Server_Dialogo_MLOps_y_Edge.mp4` | `1280x720` | 4.341 | 316.70 |
| `10_App_Calculadora_y_Notas.mp4` | `1440x900` | 0.578 | 28.04 |
| `10_Server_Dialogo_QA_y_Productividad.mp4` | `1280x720` | 4.515 | 312.91 |
| `11_Desktop_Universo_Binario_y_Start.mp4` | `1280x720` | 3.630 | 335.50 |
| `12_Desktop_Dolphin_y_Terminator.mp4` | `1280x720` | 3.712 | 331.63 |
| `13_Desktop_Brave_Store_y_Productividad.mp4` | `1280x720` | 3.661 | 335.74 |
| `14_Desktop_Dialogo_Experiencia_Usuario.mp4` | `1280x720` | 3.696 | 334.27 |
| `15_Desktop_Dialogo_Futuro_Agentes_IA.mp4` | `1280x720` | 4.018 | 349.10 |
| `wOS_promo_narrado.mp4` | `1440x900` | 1.331 | 51.20 |

Across the 26 artifacts, the 15 `1280x720` terminal and desktop-dialogue videos account for $68.549\,\text{MB}$ ($78.7\%$ of corpus storage) and $4{,}928.24\,\text{s}$ ($85.2\%$ of total runtime), averaging $4.570\,\text{MB}$ and $328.55\,\text{s}$ per video. In contrast, the 11 `1440x900` manifesto, application-demo, and promo videos consume $18.558\,\text{MB}$ across $855.86\,\text{s}$ ($1.687\,\text{MB}$ and $77.81\,\text{s}$ on average), with individual application demos such as `10_App_Calculadora_y_Notas.mp4` requiring only $0.578\,\text{MB}$ for $28.04\,\text{s}$ of `h264` video.

![Figure 2: Duration distribution across 1280x720 and 1440x900 h264 audiovisual twin videos (26 MP4s).](figures/fig2_video_durations.pdf)

![Figure 3: File size (MB) versus duration (s) across all 26 generated wOS MP4 artifacts (87.11 MB total).](figures/fig3_video_size_vs_dur.pdf)

---

## 6. Discussion and Threats to Validity
Running the full Rust + Python/PyO3 verification suite in under $2.1\,\text{s}$ enables tight commit-level feedback while the 26-video audiovisual twin documents every OS edition deterministically.

- **Internal Validity:** `docker exec` timings include Docker client-daemon IPC overhead ($\approx 1.07\,\text{s}$ per invocation), as evidenced by `test_desktop_gui.py` taking $1{,}202.877\,\text{ms}$ median wall time despite skipping its 2 tests in $0.14\,\text{s}$ inside the container.
- **External Validity:** In `v0.1.0-python3.15`, the 2 GUI tests skip cleanly because `wos-desktop` ships in `v0.1.0-desktop`; running against the Desktop image exercises those assertions directly.
- **Construct Validity:** `ffprobe` verifies container encoding (`h264`), resolution (`1280x720` and `1440x900`), byte size, and duration of all 26 MP4s, rather than perceptual audio-visual MOS scoring.

### 6.1 Reproducibility and Artifact Provenance
All raw $N=30$ latency samples, `ffprobe` metadata for the 26 MP4 files, and host environment descriptors are preserved in `evidencias/bench_paper_idi4.json` and `evidencias/environment.json` at git commit `03489b3`. The figures in this manuscript are generated directly from those JSON records via `evidencias/generate_figures_idi4.py`, ensuring full numerical traceability between the repository state and every reported statistic.

### 6.2 Future Work
Building on the current `v0.1.0-python3.15` evaluation, three concrete extensions are planned:

1. **Multi-Edition GUI Coverage:** Running the identical $N=30$ harness against `v0.1.0-desktop` to exercise the two `test_desktop_gui.py` assertions directly rather than skipping them.
2. **Perceptual Quality Auditing:** Complementing `ffprobe` structural verification with automated frame-level SSIM/VMAF and audio-sync checks across the 26 synthesized `h264` MP4 twins.
3. **Persistent Container Sessions:** Replacing per-invocation `docker exec` calls with a persistent test-runner socket inside the container to eliminate the $\approx 1.07\,\text{s}$ client--daemon IPC overhead.

---

## 7. Conclusion
This paper evaluated the continuous verification and audiovisual twin pipeline of `wOS`. Live $N=30$ benchmarks confirm $219.559\,\text{ms}$ median Rust testing and $1{,}818.695\,\text{ms}$ median containerised `pytest` execution, alongside 26 verified `h264` MP4 twins ($87.11\,\text{MB}$, $5{,}784.1\,\text{s}$).

---

## References
- **[fowler2006continuous]** Martin Fowler and Matthew Foemmel, "Continuous Integration," *ThoughtWorks*, 2006.
- **[wos_repo_2026]** William Steve Rodriguez Villamizar, "wOS: Zero-Base Polyglot Container and Bare-Metal Operating System," `https://github.com/wisrovi/wOS`, 2026.
- **[matsakis2014rust]** Nicholas D. Matsakis and Felix S. Klock II, "The Rust Language," *Proceedings of the 2014 ACM SIGAda Annual Conference on High Integrity Language Technology (HILT)*, pp. 103--104, 2014, doi: `10.1145/2663171.2663188`.
- **[merkel2014docker]** Dirk Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, 2014.
- **[ffmpeg2024]** FFmpeg Developers, "FFmpeg Multimedia Framework," `https://ffmpeg.org`, 2024.
