# IEEE 3-Lens Peer Review Verdict — `paper_idi4_automated_qa_and_audiovisual_twin`

**Date:** 2026-12-28  
**Commit Audited:** `03489b3`  
**Verdict:** `IN_REVIEW` (Minor revisions required before `APPROVED`)

---

## Lens A — Reproducibility, Zero-Fabrication, Anti-AI Voice & EN/ES Parity

- **Zero-Fabrication Audit (`bench_paper_idi4.json`, `environment.json`):**
  - Host environment (`Linux 7.0.0-42-generic`, `x86_64`, `glibc 2.39`, `Python 3.13.5`, `Docker 29.1.3`, `n_iterations=30`, commit `03489b3`) matches `evidencias/environment.json` 1:1.
  - All $N=30$ latency statistics (`cargo test`, `test_wos_runtime.py`, `test_desktop_gui.py`, `test_security_and_functional.py`, `pytest` full) match `evidencias/bench_paper_idi4.json` 1:1.
  - Total MP4 corpus (`26` files, `87.11 MB` / `87.107 MB`, `5,784.1 s` / `96.4 min`) and all 26 individual rows in Table V match `ffprobe` records in `evidencias/bench_paper_idi4.json`.
  - **Finding A1 (Minor Classification Error in Table IV):** `06_Server_Lite_Mas_Python315.mp4` (`4.637 MB`, `337.58 s`) is part of the 5-video Server Series (`06_Server_*`–`10_Server_*`), not the 5-video Lite Series (`01_Lite_*`–`05_Lite_*`). Table IV currently lists `Lite Series = 6 files (32.482 MB, 1,952.27 s)` and `Server Series = 4 files (17.350 MB, 1,289.73 s)`. It should be corrected in EN/ES (`main.tex` and `main.md`) to `Lite Series = 5 files (27.845 MB, 5.569 mean MB, 1,614.69 s, 322.94 mean s)` and `Server Series = 5 files (21.987 MB, 4.397 mean MB, 1,627.31 s, 325.46 mean s)`.
  - **Finding A2 (Missing `evidencias/run_all.sh`):** `evidencias/` contains `bench_paper_idi4.py` and `generate_figures_idi4.py`, but lacks `evidencias/run_all.sh` as expected by `revisor.md`.
- **Anti-AI Voice & EN/ES Parity:**
  - Zero forbidden buzzwords (`delve`, `tapestry`, `realm`, `paramount`, `transformative`, `furthermore`) and zero mentions of `eCaptureDtech`.
  - 1:1 structural and numeric parity verified across `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md`.

---

## Lens B — IEEEtran Quality, Layout, Spanish Decimal Commas & Bibliography

- **Page Count & Logs (`pdfinfo`, `main.log`):**
  - `en/main.pdf`: 4 pages (`612 x 792 pts`), `0` `Overfull \hbox`, `0` undefined references/citations.
  - `es/main.pdf`: 4 pages (`612 x 792 pts`), `0` `Overfull \hbox`, `0` undefined references/citations.
- **Layout & Figures:**
  - Single-column `\begin{figure}[htbp]` used exclusively (no `figure*`).
  - Spanish decimal commas (`{,}` in `es/main.tex`, `,` in `es/main.md`, `comma_fmt` in `es/figures/*.pdf`) are consistently applied.
  - **Finding B1 (Figure 1 X-Tick Label Overlap):** In `en/figures/fig1_qa_latency.pdf` and `es/figures/fig1_qa_latency.pdf`, the x-axis labels (`test_wos_runtime`, `test_desktop_gui`, `test_security_functional`, `pytest (full)`) slightly touch/overlap horizontally. Reduce x-tick `fontsize` (e.g., `6.5`–`7.0`) or adjust spacing in `evidencias/generate_figures_idi4.py` and regenerate figures.
- **Authorship & Bibliography:**
  - Author is `William Steve Rodriguez Villamizar` (`wisrovi-suit`, Badajoz, Extremadura, Spain/España, `wisrovi.rodriguez@gmail.com`).
  - All 5 entries in `references.bib` are cited in both `main.tex` and `main.md` (EN & ES).

---

## Lens C — Track Justification (`I+D+i`) & Code/Test/MP4 Verification

- **Track Justification (`I+D+i`):**
  - Section I-A explicitly justifies `I+D+i` via the transferable *Reproducible Audiovisual Twin* methodology coupling deterministic terminal/DOM state-machine capture (`pyte` + headless browser + TTS dialogue) to containerised QA.
  - Section II includes a concrete SOTA comparison table (`tab:sota`) contrasting manual screen capture, standard CI logs, and `wOS` QA + Twin.
- **Repository Artifact Verification:**
  - `wOS/tests/`: Confirmed 3 test modules (`test_wos_runtime.py`: 5 tests, `test_security_and_functional.py`: 8 tests, `test_desktop_gui.py`: 2 tests; total 15 tests).
  - `wOS/scripts/verify_wos.sh`: Confirmed 16 lines, `352` bytes.
  - `wOS/scripts/produce_15_videos.py`: Confirmed 499 lines, `18,583` bytes, using `pyte`, `pexpect`, `edge_tts`, `playwright`, and `imageio_ffmpeg`.
  - `wOS/media/`: Confirmed `26` `.mp4` files matching `bench_paper_idi4.json`.

---

## Required Fixes Before Approval

1. **Fix Table IV (`tab:mp4` / Table 4) in `en/main.tex`, `en/main.md`, `es/main.tex`, `es/main.md`:** Move `06_Server_Lite_Mas_Python315.mp4` from `Lite Series` (6 -> 5 files) to `Server Series` (4 -> 5 files) with exact recomputed totals (`Lite`: 5 files, `27.845 MB`, `5.569 MB` mean, `1,614.69 s`, `322.94 s` mean; `Server`: 5 files, `21.987 MB`, `4.397 MB` mean, `1,627.31 s`, `325.46 s` mean).
2. **Fix Fig. 1 x-tick label overlap in `evidencias/generate_figures_idi4.py`:** Adjust x-tick label font size/layout so labels have clean whitespace, regenerate `en/figures/` and `es/figures/`, and recompile `en/main.pdf` and `es/main.pdf`.
3. **Add `evidencias/run_all.sh`:** Provide a wrapper script invoking `bench_paper_idi4.py` and `generate_figures_idi4.py` for one-command reproducibility.

---

## Round 2 Re-Audit — `APPROVED`

**Date:** 2026-12-28  
**Verdict:** `APPROVED`

All 3 Round 1 items have been verified and resolved:
1. **Table IV (`tab:mp4` / Table 4):** `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md` now accurately classify `Lite Series` (`5` files, `27.845 MB`, `1,614.69 s`) and `Server Series` (`5` files, `21.987 MB`, `1,627.31 s`), matching `evidencias/bench_paper_idi4.json` and `scripts/produce_15_videos.py`.
2. **Figure 1 (`fig1_qa_latency.pdf`):** Regenerated with `fontsize=6.2` in both EN and ES; visual inspection of `en/main.pdf` and `es/main.pdf` confirms zero x-tick label overlap. Both PDFs compile cleanly (`4` pages, `0` `Overfull \hbox`, `0` undefined references/citations).
3. **`evidencias/run_all.sh`:** Added and executable (`-rwxr-xr-x`), chaining `bench_paper_idi4.py` and `generate_figures_idi4.py`.
