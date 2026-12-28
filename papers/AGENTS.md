# wOS Papers — Local Rules & Authoring Protocol

All research and engineering papers for **wOS** are governed by `.agents/skills/wos-paper-authoring/SKILL.md`.

## Tracks & Mandatory Track Justification
Every paper MUST explicitly justify in **Introduction** and **Related Work** why it satisfies its assigned track:
- `D/` — **Desarrollo**: Reproducible systems engineering, `FROM scratch` construction, edition parity, and measured footprint/performance.
- `ID/` — **I+D**: Resolves technical/scientific uncertainty via explicit `RQ1–RQ3`, empirical ablation, and external baseline comparison.
- `IDI/` — **I+D+i**: Satisfies `I+D` AND proves **state-of-the-art novelty** (explicit SOTA comparison table in *Related Work*) plus **transferable innovation** (new operational/security paradigm with measured impact).

## Non-Negotiable Constraints
1. **Zero Synthetic Data:** Every number in prose, tables, and `figures/*.pdf` MUST come from reproducible scripts in `evidencias/` executed against real `wOS` binaries/containers (`evidencias/*.json`).
2. **Artifact Reproducibility (`run_all.sh` + `environment.json`):** Each `wOS` paper MUST include `evidencias/run_all.sh` and `evidencias/environment.json` (kernel, CPU, RAM, Docker, `rustc`, `python3`, `wOS` commit SHA) to regenerate raw metrics and `figures/*.pdf`.
3. **External Baselines, Statistics & Concurrency:** Report `N >= 30` runs (`p50`, `p95`, `p99`, mean, std) against real host baselines, covering **Cold Start vs. Warm State**, layer-by-layer **ablation** (e.g., BusyBox/Zsh/crates/Python/assets in `wOS`), and concurrent load curves (`1, 5, 10, 25`) for `wos-desktop`/`wos-mcp`.
4. **Failure Modes & Strict Threats to Validity:** Document real `wOS` edge cases (e.g., missing GPU/serial hardware in `wos-hw`, path-traversal rejection in `resolve_safe_path`) and separate **Internal**, **External**, and **Construct** validity threats without overclaiming.
5. **Cross-Paper Dependency Graph:** `paper_d1` (3-edition `FROM scratch` architecture) and `paper_idi1` (`wos-hw` + `PyO3` + `wos-mcp`) serve as foundational references; subsequent papers cite them concisely instead of repeating background.
6. **IEEE Double-Column Standard:** 4–6 pages (`\documentclass[conference]{IEEEtran}`), 13 canonical sections, single-column `figures/*.pdf`, `0` `Overfull \hbox` warnings in `en/main.log` and `es/main.log`.
7. **Authorship:** `William Steve Rodriguez Villamizar (wisrovi rodriguez)` — `wisrovi-suit (https://github.com/wisrovi/w-cli)`, Badajoz, Extremadura, Spain (`wisrovi.rodriguez@gmail.com`). NEVER mention `eCaptureDtech`.
8. **Bilingual Parity:** `en/` (dot decimals) and `es/` (comma decimals in `es/` prose/tables), 1:1 `.tex` and `.md` parity.
