# IEEE Peer Review Verdict — `paper_idi1_deterministic_hw_pyo3_mcp`

- **Paper ID:** `paper_idi1_deterministic_hw_pyo3_mcp`
- **Track:** `IDI` (`I+D+i`)
- **Round:** 1
- **Verdict:** **APPROVED**
- **Reviewer:** Independent IEEE Reviewer

---

## Lens A — Anti-AI Voice & EN/ES Parity: **PASS**
- **Voice & Style:** Active voice throughout (`We present`, `We evaluate`, `We observed`, `We demonstrated`), high sentence-length burstiness, and raw empirical measurements over adjectives.
- **Zero LLM Buzzwords:** No instances of `"delve"`, `"tapestry"`, `"realm"`, `"paramount"`, `"transformative"`, `"furthermore"`, `"seamless"`, or `"holistic"` in `en/main.tex`, `en/main.md`, `es/main.tex`, or `es/main.md`.
- **1:1 EN/ES Parity:** Full structural, equation, listing, table, figure, and numeric parity verified across `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md`. *(Minor non-blocking note: in `en/main.md` and `es/main.md`, `TABLE III` appears above `TABLE II` in Markdown heading labels, whereas `en/main.tex` and `es/main.tex` auto-number sequentially via `\Cref`.)*

## Lens B — Bibliography & Authorship: **PASS**
- **Author & Affiliation:** `William Steve Rodriguez Villamizar (wisrovi rodriguez)` (`wisrovi-suit`, Badajoz, Extremadura, Spain) is correctly set in all four manuscript files.
- **Zero Forbidden Mentions:** `0` occurrences of `eCaptureDtech` across the entire paper directory.
- **Bibliography Integrity:** All 8 entries in `en/references.bib` and `es/references.bib` (`klabnik2023rust`, `matsakis2014rust`, `mochel2005sysfs`, `merkel2014docker`, `yao2023react`, `schick2023toolformer`, `love2010linux`, `bovet2005understanding`) are real publications with verified ISBN/DOI metadata and 100% citation coverage in both `main.tex` and `main.md` (EN & ES).

## Lens C — Zero-Fabrication, Artifact Rigor & IEEE Layout: **PASS**
- **Zero-Fabrication & Reproducibility:** Every metric in prose, tables, and `figures/*.pdf` matches `evidencias/bench_paper_idi1.json` and `evidencias/environment.json` (`N=30` real host runs on `Intel(R) Core(TM) i7-9700F`, kernel `7.0.0-42-generic`, `rustc 1.88.0`, `wOS` SHA `075d7b3`), backed by `evidencias/run_all.sh` and `generate_figures_idi1.py`.
- **Ablation, Concurrency, Failure Modes & Threats:** Includes layer-by-layer ablation (`wos-cli` $19.584\text{ ms}$ vs. `wos_sys` $2.929\text{ ms}$, isolating $16.655\text{ ms}$ / $85.0\%$ process-spawn + CLI overhead), concurrency scaling ($c \in \{1,5,10,25\}$, up to $221.90\text{ req/s}$), real edge cases ($0$ UART serial devices, `-32602` path-traversal rejection for `"../../etc/passwd"`), and separated Internal/External/Construct Threats to Validity.
- **IEEE Layout:**
  - Single-column `\begin{figure}[htbp]` only (`0` `figure*`).
  - `pdfinfo` confirms **4 pages** for `en/main.pdf` and **4 pages** for `es/main.pdf` (within 4–6 page requirement).
  - **0** `Overfull \hbox` warnings in `en/main.log` and `es/main.log`.
- **Track Justification (`I+D+i`):** Explicit `Track Justification (I+D+i)` in Section I plus SOTA comparison table (`tab:sota` / Table I) in Section II proving novelty and transferable innovation via a formal TOML pre-flight hardware contract layer at the MCP boundary.
