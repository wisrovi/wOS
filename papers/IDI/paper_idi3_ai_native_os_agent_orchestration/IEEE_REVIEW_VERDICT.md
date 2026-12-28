# IEEE Peer Review Verdict — `paper_idi3_ai_native_os_agent_orchestration`

- **Review Round:** 1
- **Date:** 2026-12-28
- **Track:** `IDI` (Research, Development, and Innovation / I+D+i)
- **Verdict:** **REJECT / MAJOR REVISION REQUIRED (`STATUS: IN_REVIEW`)**

---

## Lens A — Reproducibility, Zero-Fabrication, Anti-AI Voice & EN/ES Parity

### Strengths
- **Zero-Fabrication Verified:** Every numeric metric in `en/main.tex`, `en/main.md`, `es/main.tex`, `es/main.md`, and `figures/*.pdf` matches `evidencias/bench_paper_idi3.json` and `evidencias/environment.json` (`N=30`, `wos_git_sha: 03489b3`, Docker `29.1.3`, kernel `7.0.0-42-generic`, `x86_64`, 21 skills totaling `31,126` bytes).
- **Anti-AI Voice:** Active voice, concise prose, zero LLM buzzwords ("delve", "tapestry", "realm", "paramount", "transformative").
- **EN/ES Parity:** 1:1 structural and numeric parity across `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md`.

### Issues Found
1. **[Factual Inaccuracy in Threats to Validity]:** Section 8 (`Threats to Validity` / `Amenazas a la Validez`) claims `wos_check_project` *"validates binary/module presence"*. Per `wOS/python/wos_runtime/profiles.py` (`validate_profile_hardware`), `wos_check_project` actually validates `required_capabilities` and `preferred_drivers` from `wos_sys.scan_hardware()["readiness"]`, not Python package/binary presence.

---

## Lens B — Bibliography, Authorship & IEEEtran Quality

### Strengths
- **Authorship:** `William Steve Rodriguez Villamizar`, `wisrovi-suit`, `Badajoz, Extremadura, Spain` / `España`, `wisrovi.rodriguez@gmail.com`. Zero mentions of `eCaptureDtech`.
- **Page Count & Logs:** Both `en/main.pdf` and `es/main.pdf` are 4 pages (within 4–6 pages), with `0` `Overfull \hbox` warnings and `0` undefined references/citations in `en/main.log` and `es/main.log`.
- **Spanish Decimal Commas:** All numeric values in `es/main.tex` and `es/main.md` properly use decimal commas (`0{,}092`, `3{,}189`, etc.).
- **Figures Clarity:** All three vector PDF figures (`fig1_ai_native_arch.pdf`, `fig2_mcp_stdio.pdf`, `fig3_mcp_contracts.pdf`) are clear and legible with no overlapping labels.

### Issues Found
1. **[CRITICAL — `figure*` Forbidden]:** Both `en/main.tex` and `es/main.tex` use `\begin{figure*}[t]` for all three figures (`fig:arch`, `fig:mcp_stdio`, `fig:contracts`). Per `revisor.md`, only single-column `\begin{figure}[htbp]` is allowed (never `figure*`).
2. **[Bibliography Completeness]:** `references.bib` contains only 6 entries, and academic entries (`yao2023react`, `xi2025rise`, `matsakis2014rust`) lack verified DOI/ISBN fields.
3. **[Minor — Spanish Figure Decimals]:** `es/figures/fig2_mcp_stdio.pdf` and `es/figures/fig3_mcp_contracts.pdf` render bar labels with decimal points (`0.09`, `3.74 ms`) instead of Spanish decimal commas (`0,09`, `3,74 ms`).

---

## Lens C — Track Justification (`I+D+i`), Code/API Accuracy & Artifact Rigor

### Strengths
- **Code/API Accuracy:** `wos-mcp` v0.1.0, `protocolVersion: "2024-11-05"`, `initialize`, `tools/list`, `tools/call`, the three tools (`wos_system_status`, `wos_scan_hardware`, `wos_check_project`), the 5 TOML profiles (`suite-wisrovi`, `neuralforge-mlops`, `esp32-aura-iot`, `data-fabric`, `process-audio`), and JSON-RPC error `-32601` all match `wOS/python/wos_runtime/mcp_server.py` and `wOS/profiles/*.toml`.

### Critical Gaps Blocking `IDI` Approval
1. **[CRITICAL — Missing Concrete SOTA Comparison in Related Work]:** Section 2 (`Related Work`) is only 4 sentences long and lacks a concrete SOTA comparison (e.g., a structured comparison table and architectural analysis against existing MCP servers, POSIX shell-scraping agents, and container/OS agent sandboxes) proving novelty and transferable innovation so the paper cannot be downgraded to `I+D`.
2. **[CRITICAL — Missing External Baseline & Layer-by-Layer Ablation]:** The evaluation reports only `wos-mcp` self-measurements. Per `revisor.md`, it must include:
   - Comparison against real external baselines (e.g., conventional POSIX shell scraping via `lscpu`/`lsmod`/`python3` subprocesses vs. `wos-mcp`).
   - Layer-by-layer ablation (e.g., JSON-RPC stdio framing vs. `wos_sys.scan_hardware()` Rust discovery vs. `load_profiles()` + `validate_profile_hardware()`).
   - Systematic Cold vs. Warm / concurrency analysis and real `wOS` failure modes (e.g., `-32602` unknown profile, `-32700` malformed JSON, missing hardware capabilities).
3. **[CRITICAL — Threats to Validity Not Separated]:** Section 8 must be explicitly separated into **Internal**, **External**, and **Construct** Threats to Validity.

---

## Required Fixes for Round 2
1. Replace all `\begin{figure*}[t]` with `\begin{figure}[htbp]` and `\columnwidth` sizing in `en/main.tex` and `es/main.tex`.
2. Expand `Related Work` with a concrete SOTA comparison table and analysis proving `I+D+i` novelty and transferable innovation.
3. Add external baseline comparison, layer-by-layer ablation, Cold vs. Warm / failure-mode (`-32602`, `-32700`) evidence backed by `evidencias/bench_paper_idi3.json`.
4. Fix the factual error in `Threats to Validity` (`wos_check_project` validates hardware capabilities and kernel drivers, not binary/module presence) and separate into **Internal**, **External**, and **Construct** subsections/paragraphs.
5. Add verified DOIs to `references.bib` and use Spanish decimal commas in `es/figures/` if regenerated.
6. Maintain 4–6 pages, `0` `Overfull \hbox` warnings, `0` undefined refs/cites, and 1:1 EN/ES parity across `.tex` and `.md`.

---

## Review Round 2 — Re-Audit (`2026-12-28`)

- **Verdict:** **APPROVED (`STATUS: APPROVED`)**

### Verification of Round 1 Fixes
1. **Lens A (Reproducibility, Zero-Fabrication, Anti-AI Voice & EN/ES Parity):** PASS
   - All metrics in `en/main.tex`, `en/main.md`, `es/main.tex`, `es/main.md`, and `figures/*.pdf` match the updated `evidencias/bench_paper_idi3.json` (`N=30`, `wos_git_sha: 03489b3`, 21 skills / `31,126` bytes).
   - 1:1 structural and numeric parity across all 4 files (`en/main.tex`, `en/main.md`, `es/main.tex`, `es/main.md`), zero LLM buzzwords, active voice.
   - `Construct Validity` accurately describes `validate_profile_hardware` (`required_capabilities` and `preferred_drivers` against `wos_sys.scan_hardware()["readiness"]`).
2. **Lens B (Bibliography, Authorship & IEEEtran Quality):** PASS
   - Authorship: `William Steve Rodriguez Villamizar` (`wisrovi-suit`, Badajoz, Extremadura, Spain / España), zero mentions of `eCaptureDtech`.
   - All figures use single-column `\begin{figure}[htbp]` (`0` occurrences of `figure*`).
   - Both `en/main.pdf` and `es/main.pdf` compile to **4 pages** (`pdfinfo`), with **0** `Overfull \hbox` warnings and **0** undefined references/citations/LaTeX warnings in `en/main.log` and `es/main.log`.
   - Spanish decimal commas are used consistently in `es/main.tex` and `es/main.md`, and `es/figures/` renders clean Spanish labels without dot-decimal conflicts.
   - Verified DOIs added to `references.bib` (`en` and `es`) for `yao2023react`, `xi2025rise`, and `matsakis2014rust`.
3. **Lens C (Track Justification `I+D+i`, Code/API Accuracy & Artifact Rigor):** PASS
   - `Related Work` includes a concrete SOTA comparison table (`tab:sota`) contrasting POSIX shell, external MCP wrappers, and `wOS` AI-Native OS primitives, proving novelty and transferable innovation for `I+D+i`.
   - `Empirical Results` includes $N=30$ POSIX shell baseline (`posix_shell_scrape`), Cold vs. Warm `initialize` ablation (`307.799 ms` p99 cold-start outlier vs. `0.086 ms` warm p50), and verified JSON-RPC 2.0 error contracts (`-32601`, `-32602`, `-32700`) matching `wos_runtime/mcp_server.py` and `profiles/*.toml`.
   - `Threats to Validity` is explicitly separated into Internal, External, and Construct Validity.
