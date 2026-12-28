---
name: wos-paper-authoring
description: Reglas oficiales de creación, benchmarking empírico, revisión IEEE y publicación bilingüe (EN/ES) de papers para wOS en papers/D/, papers/ID/ y papers/IDI/.
---

# Skill: wOS Paper Authoring & IEEE Review Standard

Define el protocolo obligatorio para diseñar, medir, redactar, compilar y auditar papers IEEE sobre **wOS** dentro de `papers/`.

## 1. Taxonomía de Tracks y Estructura de Carpetas
Todos los papers viven en `papers/` clasificados en tres tracks científicos, y **cada paper DEBE demostrar explícitamente en `Introduction` y `Related Work` por qué pertenece a su categoría** (criterio auditable por el revisor):
- `papers/D/` (**Desarrollo**): Demuestra ingeniería de sistemas reproducible, construcción `FROM scratch`, paridad operativa y métricas de rendimiento/huella sobre código real.
- `papers/ID/` (**I+D — Investigación y Desarrollo**): Demuestra resolución de incertidumbre técnica/científica mediante hipótesis (`RQ1–RQ3`), diseño de mecanismos nuevos, metodología reproducible y ablación empírica frente a baselines externos.
- `papers/IDI/` (**I+D+i — Investigación, Desarrollo e Innovación**): Además de los requisitos de `I+D`, demuestra **novedad diferencial frente al estado del arte** (tabla comparativa explícita contra literatura/sistemas existentes en *Related Work*) e **innovación transferible/aplicable** (nuevo paradigma operativo o de seguridad con impacto medible). Un paper `IDI` sin contraste explícito con el estado del arte ni aporte innovador demostrable debe ser rechazado o degradado a `ID`.

Cada carpeta `papers/<TRACK>/<paper_id>/` contiene:
- `WORKFLOW_STATE.md` (`STATUS: PLANNED | DRAFT | IN_REVIEW | APPROVED`)
- `IEEE_REVIEW_VERDICT.md` y `.freebuff_done`
- `evidencias/` (scripts reproducibles + JSON crudos generados en vivo)
- `en/` (`main.tex`, `main.pdf`, `main.md`, `references.bib`, `figures/*.pdf`)
- `es/` (`main.tex`, `main.pdf`, `main.md`, `references.bib`, `figures/*.pdf`)

## 2. Autoría y Regla Cero Datos Sintéticos (Zero-Fabrication)
- **Autor:** `William Steve Rodriguez Villamizar (wisrovi rodriguez)`
- **Afiliación:** `AI Leader & Solutions Architect`, `wisrovi-suit (https://github.com/wisrovi/w-cli)`, Badajoz, Extremadura, Spain (`wisrovi.rodriguez@gmail.com`).
- **Prohibición absoluta:** NUNCA mencionar `eCaptureDtech` en ningún paper, entrada BibTeX o figura.
- **Zero-Fabrication estricta:** Ningún número, latencia, RSS, tamaño ni ablación puede ser estimado, simulado o inventado. Todo dato debe provenir de un script reproducible en `evidencias/` ejecutado sobre los binarios/contenedores reales de `wOS` y persistido en `evidencias/*.json`. Si un experimento aún no es ejecutable en el entorno actual, el paper permanece en `PLANNED` hasta obtener las mediciones reales.
- **Bibliografía verificada:** Toda entrada en `references.bib` debe ser una publicación real (autores, título, venue, año y DOI/ISBN verificados) y **todas** las claves deben citarse en `main.tex` y `main.md`.

## 3. Pautas de Calidad Científica (Top-Venue Standard)
1. **Preguntas de Investigación (RQ1–RQ3) + Baselines Externos Reales:** Cada paper formula 2–3 RQs concretas y se compara contra baselines reales medidos en el mismo host (p. ej., `ubuntu:24.04`, `alpine:3.21`, GNU `ls`/`grep`/`top`, `subprocess` + `lspci`/`nvidia-smi`).
2. **Rigor Estadístico ($N \ge 30$):** Ejecutar múltiples repeticiones reales para reportar `p50` (mediana), `p95`, `p99`, media y desviación estándar en tablas y gráficos.
3. **3 Tipos de Figuras Vectoriales (`figures/*.pdf`, single-column):**
   - Diagramas de arquitectura / flujo de datos limpios.
   - Gráficas empíricas generadas con `matplotlib` directamente desde `evidencias/*.json` (boxplots, barras con error, curvas CDF).
   - Capturas reales de `media/` o terminal/Chrome DevTools convertidas a `.pdf` de alta resolución.
4. **Formalización y Micro-Listings Reales:** En `ID/` e `IDI/`, incluir definiciones formales breves (modelo de amenaza, invariantes de paridad o contratos de precondiciones) y fragmentos cortos reales de Rust/Python.
5. **Artifact Evaluation en 1 Comando (`evidencias/run_all.sh` + `environment.json`):** Cada paper de `wOS` debe incluir `evidencias/run_all.sh` y `evidencias/environment.json` (kernel, CPU, RAM, Docker, `rustc`, `python3`, commit SHA de `wOS`) para regenerar todos los `.json` y `figures/*.pdf` en una sola ejecución.
6. **Ablación por Capas Reales de `wOS`:** Desglosar el aporte real de cada componente (p. ej., en `paper_d1`: BusyBox vs. Zsh `5.9` vs. herramientas `musl` vs. 8 crates Rust vs. Python `3.15.3` vs. assets embebidos; en `paper_id1`: impacto de `X-WOS-Token`, `resolve_safe_path` y `apply_brave_shields`).
7. **Cold Start vs. Warm State y Concurrencia:** Medir arranque en frío de contenedores/binarios `wOS` frente a estado caliente, y en `wos-desktop` (`:8899`) / `wos-mcp` evaluar concurrencia real ($1, 5, 10, 25$ peticiones simultáneas) mostrando `throughput` vs. latencia `p99`.
8. **Grafo de Dependencias Sin Repetición:** `paper_d1` (arquitectura `FROM scratch` y 3 ediciones) y `paper_idi1` (`wos-hw` + `PyO3` + `wos-mcp`) actúan como base; el resto de papers los citan brevemente y dedican su espacio a evaluación profunda y ablación.
9. **Failure Modes & Threats to Validity Estrictos:** Documentar casos límite reales de `wOS` (ausencia de GPU NVIDIA o `/dev/ttyACM*`, degradación limpia de `wos-hw`, bloqueo de `../` y symlinks en `resolve_safe_path`) y separar en *Threats to Validity* la validez interna (ruido Docker/E/S), externa (`x86_64`, host kernel) y de constructo (`rootfs.cpio.gz` vs. ISO con kernel).

## 4. Formato LaTeX, Anti-AI Voice y Separación de Roles
- **Formato:** `\documentclass[conference]{IEEEtran}`, **4–6 páginas** doble columna (`pdfinfo`), `\raggedbottom`, `microtype`, `cleveref`, `booktabs`.
- **13 Secciones Canónicas:** Abstract & Keywords, Author Info, Introduction, Related Work, Proposed Architecture/Methodology, Experimental Setup, Results & Discussion (con **Ablation Study** y **Threats to Validity**), Data & Code Availability (`https://github.com/wisrovi/wOS`), Broader Impact / Ethics, Conclusion & Future Work, Acknowledgment, References (`IEEEtran`).
- **Cero Overfull:** Solo `\begin{figure}[htbp]` (nunca `figure*`), `\includegraphics[width=\linewidth,height=0.28\textheight,keepaspectratio]{...}`, tablas ajustadas con `\setlength{\tabcolsep}{3.5pt}\footnotesize` o `\resizebox{\columnwidth}{!}{...}`, y `grep -n "Overfull" main.log` = `0` en `en/` y `es/`.
- **Anti-AI Voice:** Voz activa, variación de longitud de frases, mediciones crudas por encima de adjetivos y cero muletillas LLM (*delve*, *tapestry*, *realm*, *paramount*, *transformative*, *furthermore* excesivo).
- **Roles:**
  - *Editor Principal:* edita solo `en/main.tex`, `en/references.bib` y `evidencias/`.
  - *Ayudante-Editor:* compila `en/main.pdf` (`pdflatex -> bibtex -> pdflatex -> pdflatex`), genera `en/main.md`, traduce a `es/` (comas decimales en `es/`) y compila `es/main.pdf`.
  - *Revisor Independiente (3 lentes):* audita Anti-AI & paridad 1:1 (`Lens A`), bibliografía & autoría (`Lens B`), y rigor contra `evidencias/*.json` + layout (`Lens C`) hasta `STATUS: APPROVED`.
