---
title: "14 Bilingual IEEE Papers & 53 Zenodo DOIs: Zero Synthetic Data in Systems R&D"
published: false
tags: research, openscience, rust, ai
---

# 14 Bilingual IEEE Papers & 53 Zenodo DOIs: Zero Synthetic Data in Systems R&D

Most open-source projects publish claims without reproducible proof. Every subsystem of wOS is backed by 14 bilingual (EN/ES) 4-page IEEE papers, N=30 real benchmarks, and 53 Zenodo DOIs on ORCID.

*By William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Wisrovi Suite*

![14 IEEE Papers & Empirical Benchmarks](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/06_14_papers_metrics.png)

## Architecture & Trade-off
Separating pure Development (D=5) from empirical R&D (I+D=5) and original Innovation (I+D+i=4), each of the 14 papers in wOS/papers/ ships an automated evidencias/bench_*.py harness with zero synthetic data, environment.json, N=30 measurements, and 4-page IEEEtran LaTeX PDFs in EN & ES (0 Overfull hbox) audited before minting CERN/Zenodo DOIs linked to ORCID 0009-0005-0710-1861.

Combining 14 wOS systems papers with 13 IDE/HCI papers and 26 Causal/Explainable AI preprints creates a unified 53-work reproducible portfolio plus a 1-page PhD Research Statement (wisrovi.dev).

![wos-mcp JSON-RPC 2.0 Stdio Latency (ms)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/03_mcp_stdio_latency.png)

```bash
# 1. Clone wOS and verify 14/14 approved bilingual IEEE papers
gh repo clone wisrovi/wOS && cd wOS
cat papers/PAPERS_STATUS.csv
cat CITATION.cff | head -n 10

# 2. Re-run real N=30 evidence harness (e.g., Paper IDI-3)
bash papers/IDI/paper_idi3_ai_native_os_agent_orchestration/\
evidencias/run_all.sh
# [bench_paper_idi3] Done -> bench_paper_idi3.json (N=30, zero synthetic data)
# [generate_figures_idi3] Generated EN and ES PDF figures.
```

## Why This Architecture Matters
- **14 IEEEtran papers separating D (5), I+D (5), and I+D+i (4) in EN & ES, 4 pp, 0 Overfull hbox**
- **Zero synthetic data: every metric comes from N=30 real host/container runs (evidencias/bench_*.py)**
- **All 53 works indexed with CERN/Zenodo DOIs & ORCID (0009-0005-0710-1861)**
- **CITATION.cff in repo + open 1-page PhD Research Statement PDF (wisrovi.dev)**

**Question for the community:** Should open-source infrastructure projects adopt reproducible N=30 paper harnesses as standard engineering documentation?

- GitHub: https://github.com/wisrovi/wOS
- Wisrovi Suite Portal: https://wos.wisrovi.dev & https://wisrovi.dev
- Zenodo DOI: https://doi.org/10.5281/zenodo.25716978
