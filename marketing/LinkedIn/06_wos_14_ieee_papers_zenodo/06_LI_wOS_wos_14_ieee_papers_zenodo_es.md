La mayoría de proyectos publican cifras sin pruebas reproducibles. Cada subsistema de wOS cuenta con 14 papers IEEE bilingües (EN/ES) de 4 páginas, benchmarks reales N=30 y 53 DOIs en Zenodo y ORCID.

Separando Desarrollo puro (D=5) de I+D empírica (5) e Innovación original (I+D+i=4), cada uno de los 14 papers en wOS/papers/ incluye su harness evidencias/bench_*.py con cero datos sintéticos, environment.json, mediciones N=30 y PDFs LaTeX IEEEtran de 4 páginas en EN y ES (0 Overfull hbox) auditados antes de emitir su DOI CERN/Zenodo vinculado a ORCID 0009-0005-0710-1861.

Sumar los 14 papers de sistemas wOS a los 13 de IDE/HCI y 26 preprints de IA Causal/XAI consolida un portfolio reproducible de 53 trabajos junto con un PhD Research Statement de 1 página (wisrovi.dev).

▸ 14 papers IEEEtran separando D (5), I+D (5) e I+D+i (4) en EN y ES, 4 pp, 0 Overfull hbox
▸ Cero datos sintéticos: cada métrica sale de N=30 ejecuciones reales (evidencias/bench_*.py)
▸ 53 trabajos indexados con DOIs de CERN/Zenodo y ORCID (0009-0005-0710-1861)

Pruébalo y verifícalo en 10 segundos:
# 1. Clona wOS y verifica los 14/14 papers IEEE bilingües aprobados
gh repo clone wisrovi/wOS && cd wOS
cat papers/PAPERS_STATUS.csv
cat CITATION.cff | head -n 10

# 2. Re-ejecuta el harness real N=30 (p. ej., Paper IDI-3)
bash papers/IDI/paper_idi3_ai_native_os_agent_orchestration/\
evidencias/run_all.sh
# [bench_paper_idi3] Done -> bench_paper_idi3.json (N=30, cero datos sintéticos)
# [generate_figures_idi3] Generated EN and ES PDF figures.

Desliza la guía técnica A6 de 7 diapositivas adjunta (companion_es.pdf) para ver el diagrama de arquitectura, ambos gráficos N=30 y las referencias de Suite Wisrovi.

❓ ¿Deberían los proyectos open-source de infraestructura adoptar benchmarks reproducibles N=30 y papers técnicos como documentación estándar?

Autor: William Steve Rodriguez Villamizar (Wisrovi)
🔗 Repositorio GitHub, DOI Zenodo, portal Suite Wisrovi y ORCID en el primer comentario y en la Diapositiva 7 del PDF adjunto.

#CienciaAbierta #IEEE #Zenodo #ORCID #SuiteWisrovi
