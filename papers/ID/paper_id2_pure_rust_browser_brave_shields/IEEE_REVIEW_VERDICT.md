# IEEE Peer Review Verdict — `paper_id2_pure_rust_browser_brave_shields`

**Verdict:** `IN_REVIEW` (Minor/Major Revisions Required in Lens C)  
**Track:** `ID` (I+D — Investigación y Desarrollo)  
**Date:** 2026-12-28  

---

## Summary of 3-Lens Audit

### Lens A — Anti-AI Voice & EN/ES Parity: **PASS**
- **Style & Voice:** Active, direct engineering prose with high sentence-length burstiness and concrete measurements ($8.605$\,ms, $564{,}784$\,bytes, $13.0\times$).
- **Zero LLM Buzzwords:** `grep` across `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md` returned zero occurrences of `delve`, `tapestry`, `realm`, `paramount`, `transformative`, or `furthermore`.
- **1:1 EN/ES Parity:** Structure, sections, tables (`tab:sota_browser`, `tab:api`, `tab:latency`, `tab:schemes`), figures (`fig:arch`, `fig:live`, `fig:latency`), equations, code listings, and numeric values match 1:1 across all four files (`en/main.tex`, `en/main.md`, `es/main.tex`, `es/main.md`).

### Lens B — Bibliography & Authorship: **PASS (with minor note)**
- **Authorship:** `William Steve Rodriguez Villamizar (wisrovi rodriguez)` (`wisrovi-suit`, Badajoz, Extremadura, Spain) is present in all four documents.
- **Zero `eCaptureDtech`:** `grep` across the entire paper directory returned `NONE`.
- **Bibliography:** All 5 entries in `en/references.bib` and `es/references.bib` (`klabnik2023rust`, `matsakis2014rust`, `felker2015musl`, `gross2012csp`, `fielding2014http`) are identical across EN/ES, represent real publications, and are cited in both `main.tex` and `main.md`.
  - *Minor note:* `felker2015musl` (*Linux Journal*, 2015) has no DOI/ISBN/URL field in `references.bib` (unlike the other 4 entries). Adding a verified URL or issue metadata is recommended if available.

### Lens C — Zero-Fabrication, Artifact Rigor & IEEE Layout: **FAIL (3 Evidence Mismatches)**
- **Passed Checks:**
  - Latency metrics (`wos_browser_local_fetch`: min `7.369`, mean `9.520`, std `2.725`, p50 `8.605`, p95 `14.787`, p99 `20.113`; `baseline_python_htmlparser`: min `102.670`, mean `115.955`, std `14.667`, p50 `111.506`, p95 `142.673`, p99 `180.890`; `n=30`) and `binary_size_bytes` (`564784` / `551.5 KiB`) match `evidencias/bench_paper_id2.json` and `evidencias/environment.json`.
  - Scheme rejection edge cases (`javascript:alert(1)`, `file:///etc/passwd`, `data:text/html,hi` -> exit code `1`, `Disallowed URL scheme`) match `evidencias/bench_paper_id2.json`.
  - `evidencias/run_all.sh` and `evidencias/environment.json` exist.
  - Single-column figures only (`\begin{figure}[htbp]`, zero `figure*`) in `en/figures/*.pdf` and `es/figures/*.pdf`.
  - `pdfinfo` confirms `4` pages for both `en/main.pdf` and `es/main.pdf` (within 4–6 pages).
  - `0` `Overfull \hbox` warnings in both `en/main.log` and `es/main.log`.
  - Explicit Track Justification for `ID` (I+D) is present in all four files.
- **Required Fixes (Blocking Approval):**
  1. **HTML Payload Byte Size Mismatch:** `evidencias/bench_paper_id2.json` records `"local_html_bytes": 121855`, whereas `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md` report `$122{,}244$-byte` (in Abstract, Experimental Setup, and Threats to Validity). Update all occurrences to `121,855` bytes (or re-run `evidencias/run_all.sh` if `docs/index.html` changed and update figures/prose accordingly).
  2. **Git Commit SHA Mismatch:** `evidencias/environment.json` and `evidencias/bench_paper_id2.json` record `"wos_git_sha": "fb149d2"`, whereas Section IV (Experimental Setup) in all four files cites commit `075d7b3`. Update prose to `fb149d2`.
  3. **`cargo test -p wos-browser` Claim Mismatch:** `evidencias/bench_paper_id2.json` records `"cargo_test_output_tail": ["running 0 tests", "", "test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s"]`. However, Sections IV and V.B claim the paper "executed the full `cargo test -p wos-browser` unit suite to verify parsing, HTTPS upgrading, and shield stripping" and "`cargo test -p wos-browser` passes all unit tests cleanly in $0.00$\,s." Either add/run real unit tests in `crates/wos-browser` so `bench_paper_id2.json` records `N passed`, or remove/correct the inaccurate unit-test verification claim in the paper.

---

## Round 2 Audit — 2026-12-28

**Verdict:** `APPROVED`

All 3 blocking Lens C mismatches from Round 1 are resolved and verified across `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md`:
1. **HTML Payload Size:** Updated to `121,855` bytes (`121{,}855`), matching `local_html_bytes: 121855` in `evidencias/bench_paper_id2.json`.
2. **Git Commit SHA:** Updated to `fb149d2`, matching `wos_git_sha: "fb149d2"` in `evidencias/environment.json`.
3. **`cargo test -p wos-browser` Clarification:** Accurately states that `cargo test -p wos-browser` compiles cleanly with `0` failures and that crate behavior is exercised functionally via the CLI harness rather than internal `#[test]` functions, matching `bench_paper_id2.json`.
4. **Layout & Compilation:** `pdfinfo` confirms `4` pages for both `en/main.pdf` and `es/main.pdf`, with `0` `Overfull \hbox` warnings in both `en/main.log` and `es/main.log`.
