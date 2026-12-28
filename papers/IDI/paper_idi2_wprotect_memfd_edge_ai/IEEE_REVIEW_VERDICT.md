# IEEE Peer Review Verdict — `paper_idi2_wprotect_memfd_edge_ai`

**Verdict:** `APPROVED`  
**Track:** `I+D+i` (Research, Development, and Innovation)  
**Paper Directory:** `/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS/papers/IDI/paper_idi2_wprotect_memfd_edge_ai`

---

## Lens A — Reproducibility, Zero-Fabrication & Anti-AI Voice / EN-ES Parity
- **Artifact Completeness:** `evidencias/run_all.sh`, `evidencias/bench_paper_idi2.py`, `evidencias/generate_figures_idi2.py`, `evidencias/bench_paper_idi2.json`, and `evidencias/environment.json` are present and consistent.
- **Zero-Fabrication Verification:** Every metric reported in prose, Tables I–V, and Figures 1–3 matches `evidencias/bench_paper_idi2.json` (`N=30` runs across 1 MB, 8 MB, and 32 MB payloads; `min`, `mean`, `std`, `p50`, `p95`, `p99`, `max`, `ciphertext_bytes`, `rlimit_core: [0, 0]`, `pr_get_dumpable_after_set0: 0`, `wos_python315_memfd_probe: "3.15.3 3"`) and `evidencias/environment.json` (`Linux-7.0.0-42-generic-x86_64-with-glibc2.39`, `Python 3.13.5`, commit `03489b3`).
- **Derived Metrics Verified:** Throughput values (`372.0`/`171.2`, `344.6`/`275.2`, `358.7`/`338.1` MB/s for `WENC+memfd`; `1356.9`/`289.3`, `985.1`/`276.5`, `523.9`/`257.0` MB/s for `Disk /tmp`), 32 MB std ratio (`11.9x`), 1 MB/8 MB p50 overheads (`1.951` ms, `15.093` ms), and 32 MB min-max spreads (`89.913` ms vs. `7.491` ms) are mathematically exact.
- **EN/ES Parity & Style:** 1:1 structural and numeric parity across `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md`. Active, quantitative prose with zero LLM buzzwords and zero mentions of `eCaptureDtech`.

## Lens B — IEEEtran Quality, Bibliography & Authorship
- **Page Count (`pdfinfo`):** `en/main.pdf` = 4 pages; `es/main.pdf` = 4 pages (within 4–6 page requirement).
- **LaTeX Logs:** `0` `Overfull \hbox` warnings, `0` undefined references, and `0` undefined citations in both `en/main.log` and `es/main.log`.
- **Figures & Formatting:** Single-column `\begin{figure}[htbp]` only (no `figure*`). Visual inspection of all 6 rendered PDFs (`fig1_memfd_vs_disk_p50.pdf`, `fig2_32mb_tails.pdf`, `fig3_throughput_scaling.pdf` in `en/` and `es/`) confirms legible typography and no overlapping labels. Spanish decimal commas are used consistently in `es/main.tex`, `es/main.md`, and `es/figures/*.pdf`.
- **Bibliography & Authorship:** Author is `William Steve Rodriguez Villamizar` (`wisrovi-suit`, Badajoz, Extremadura, Spain). `en/references.bib` and `es/references.bib` are identical, with all 5 entries (`wos_repo_2026`, `nist_gcm_2007`, `bernstein2012ed25519`, `linux_memfd_create`, `wprotect_repo_2026`) cited in `main.tex` and `main.md`.

## Lens C — Track Justification (`I+D+i`) & Technical Accuracy
- **Track Justification:** Section I-A and Table I contrast `Plaintext Layer`, `Decrypt-to-/tmp`, and `wOS WENC+memfd`, establishing novel integration of Ed25519 + AES-256-GCM + `memfd_create` + kernel dump hardening with `11.9x` lower 32 MB tail jitter (`1.576` ms vs. `18.744` ms).
- **Technical Claims:** `WENC\x02` AAD header, `RLIMIT_CORE=(0,0)`, `PR_SET_DUMPABLE=0`, `SYS_memfd_create=319` (`MFD_CLOEXEC=1`), and native `os.memfd_create` in `wisrovi/wos:v0.1.0-python3.15` (`Python 3.15.3`, `fd=3`) are accurately reported from live evidence.
- **Threats to Validity:** Separated into Internal, External, and Construct Validity, including an honest disclosure that Nuitka `--module` compilation was not executed in this benchmark run because `nuitka` is not pre-installed in `wisrovi/wos:v0.1.0-python3.15`.
