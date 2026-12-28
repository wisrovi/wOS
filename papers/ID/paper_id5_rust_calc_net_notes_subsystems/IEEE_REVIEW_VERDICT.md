# IEEE Independent Peer-Review Verdict — `paper_id5_rust_calc_net_notes_subsystems`

- **Paper ID:** `paper_id5_rust_calc_net_notes_subsystems`
- **Track:** `ID` (Research and Development / I+D)
- **Round:** 1
- **Date:** 2026-12-28
- **Verdict:** **MAJOR REVISION REQUIRED (`STATUS: IN_REVIEW`)**

---

## Summary of 3-Lens Audit

### Lens A — Reproducibility, Zero-Fabrication & EN/ES Parity
- **Benchmark Data Parity (PASS):** All numeric metrics in Table I, Table II, prose, `fig1_subsystems_p50.pdf`, and `fig2_subsystems_tails.pdf` match `evidencias/bench_paper_id5.json` and `evidencias/environment.json` (`N=30`, Linux `7.0.0-42-generic`, `rustc 1.88.0`, `wos_git_sha: 03489b3`).
- **EN/ES Parity & Anti-AI Voice (PASS):** `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md` maintain 1:1 structural and numeric parity with active voice and no LLM buzzwords.
- **CRITICAL — Fig. 3 Caption Fabrication/Mismatch (FAIL):** `figures/fig3_calc_notes_live.pdf` is a desktop UI screenshot (`media/05_calculator_and_notes.png`) showing the live wOS Calculator and Notes windows, **not** a *"Live per-iteration latency trace for `calc_rust_api` and `notes_write_api` ($N=30$)"*. The caption in `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md` must be corrected to describe the actual screenshot.
- **MINOR — Fig. 2 Caption/Prose Mismatch:** `figures/fig2_subsystems_tails.pdf` plots only the three sub-millisecond in-process endpoints (`calc.rs`, `notes read`, `notes write`), not `net.rs` wireless probing. Update the Fig. 2 caption and Section VI-B reference accordingly.

### Lens B — IEEEtran Quality, Bibliography & Authorship
- **Page Count & Logs (PASS):** Both `en/main.pdf` and `es/main.pdf` are 4 pages (`pdfinfo`), with `0` `Overfull \hbox` warnings and `0` undefined references/citations in `main.log`.
- **Authorship & Decimal Formatting (PASS):** Author is `William Steve Rodriguez Villamizar` (`wisrovi-suit`, Badajoz, Extremadura, Spain), zero mentions of `eCaptureDtech`, and Spanish decimal commas are used consistently in `es/main.tex` and `es/main.md`.
- **CRITICAL — Two-Column `figure*` Environments (FAIL):** `en/main.tex` and `es/main.tex` use `\begin{figure*}[t]` for Fig. 2 and Fig. 3, violating the mandatory single-column figure rule (`\begin{figure}[htbp]`, never `figure*`).
- **CRITICAL — Incorrect Bibliography Entry (`aho1975efficient`) & BibTeX Types (FAIL):**
  - `aho1975efficient` (Aho & Corasick 1975, *Efficient String Matching*) is cited in Section II for *recursive-descent parsing*, which is incorrect. Replace it with a real parsing reference (e.g., Aho, Lam, Sethi, Ullman *Compilers: Principles, Techniques, and Tools* or Pratt 1973 *Top Down Operator Precedence*, DOI `10.1145/512927.512931`).
  - `dean2013tail` and `feldman1979make` are journal articles (`Communications of the ACM` and `Software: Practice and Experience`) currently typed as `@inproceedings`; change to `@article` and include verified DOIs where available.

### Lens C — Track Justification (I+D) & Code/API Accuracy vs. `wOS/crates/wos-desktop/src/`
- **Track Justification (PASS):** Section I-A clearly justifies `I+D` (empirical $N=30$ hypothesis testing against Python subprocess baseline, tail-latency characterization, and boundary validation) without overclaiming `I+D+i`.
- **CRITICAL — Inaccurate Claim on `is_valid_ssid` & Shell-Metacharacter Injection (FAIL):**
  - The paper claims `is_valid_ssid` rejects shell metacharacters before any OS probe occurs. In `wOS/crates/wos-desktop/src/net.rs` (L124-126), `is_valid_ssid` only checks `!ssid.is_empty() && ssid.len() <= 64 && !ssid.chars().any(|c| c.is_control())`.
  - Consequently, `evil;rm -rf /` **passed** `is_valid_ssid` and was passed as a literal `argv` argument to `/usr/bin/nmcli` via `Command::new`, which returned HTTP 400 `"Error: No network with SSID 'evil;rm -rf /' found."` (not `"Invalid SSID"`). The paper must accurately state that `is_valid_ssid` blocks empty/oversized/control-character SSIDs while `Command::new("/usr/bin/nmcli").args(...)` prevents shell interpretation via direct `execve` argument passing.
- **CRITICAL — Inaccurate Claim on `calc.rs` Scope & Future Work (FAIL):**
  - Section IV-A describes `calc.rs` as supporting only `+`, `-`, `*`, `/`, and parentheses, and Section IX (Future Work) proposes *"add scientific trigonometric functions to `calc.rs`"*.
  - In `wOS/crates/wos-desktop/src/calc.rs`, `%`, `^`, unary `+/-`, radix literals (`0x`, `0b`, `0o`), constants (`pi`, `e`), and scientific functions (`sin`, `cos`, `tan`, `sqrt`, `abs`, `ln`, `log`, `exp`, `fact`) are **already implemented**. Update Section IV-A and Section IX to reflect the actual implementation.
- **MINOR — Inaccurate Implementation Details in Abstract & Section IV-B:**
  - Abstract calls `/api/notes` *"atomic local-file persistence"*, whereas `main.rs` (L399) uses direct `fs::write(&np, content)`. Describe it as *"direct local-file persistence"*.
  - Section IV-B states `net.rs` interfaces with `nmcli`/`iw`/`bluetoothctl`; in `net.rs`, it uses `nmcli`, `/sys/class/net`, `/sys/class/bluetooth`, and `/proc/net/wireless` (no `iw` or `bluetoothctl` calls).
- **MINOR — Threats to Validity Structure:** Section VIII should explicitly separate **Internal**, **External**, and **Construct** Threats to Validity.

---

## Required Fixes for Round 2
1. Fix Fig. 3 caption (live wOS desktop screenshot, not a latency trace) and Fig. 2 caption/prose (sub-millisecond in-process endpoints only) across `en/main.tex`, `en/main.md`, `es/main.tex`, `es/main.md`.
2. Replace `\begin{figure*}[t]` with `\begin{figure}[htbp]` in `en/main.tex` and `es/main.tex`, recompile PDFs, and re-verify 4–6 pages and 0 `Overfull \hbox`.
3. Replace `aho1975efficient` with a valid parsing reference and fix `@article` types/DOIs in `en/references.bib` and `es/references.bib`.
4. Align all code/API descriptions with `calc.rs`, `net.rs`, and `main.rs` (`is_valid_ssid` control-char check + `Command::new` argv safety; `calc.rs` existing scientific/programmer features; `fs::write` direct persistence; `sysfs`/`procfs`/`nmcli` in `net.rs`).
5. Explicitly separate Internal, External, and Construct Threats to Validity in Section VIII.

---

## Round 2 Re-Audit (2026-12-28) — **APPROVED (`STATUS: APPROVED`)**

All Round 1 findings have been verified as resolved across `en/main.tex`, `en/main.md`, `es/main.tex`, `es/main.md`, `en/references.bib`, `es/references.bib`, `en/main.pdf`, and `es/main.pdf`:
- **Lens A (PASS):** All numeric metrics match `evidencias/bench_paper_id5.json` and `evidencias/environment.json`; Fig. 2 and Fig. 3 captions accurately describe the plotted data and live `wos-desktop` UI screenshot; 1:1 EN/ES structural and numeric parity maintained.
- **Lens B (PASS):** Both `en/main.pdf` and `es/main.pdf` compile to 4 pages (`pdfinfo`), single-column `\begin{figure}[htbp]` only (0 `figure*`), 0 `Overfull \hbox`, 0 warnings/undefined refs, Spanish decimal commas applied, and `references.bib` updated (`aho2006compilers`, `@article` + DOIs for `dean2013tail` and `feldman1979make`).
- **Lens C (PASS):** `I+D` track justification verified; all code/API descriptions match `wOS/crates/wos-desktop/src/{calc.rs,net.rs,main.rs}` (`calc.rs` scientific/programmer operators, `is_valid_ssid` + literal `argv` isolation in `net.rs`, direct `fs::read_to_string`/`fs::write` in `main.rs`); Internal, External, and Construct Threats to Validity separated.

**Final Verdict:** **APPROVED**
