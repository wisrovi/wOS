# IEEE Peer Review Verdict — Paper D4 (`paper_d4_baremetal_iso_qemu_pipeline`)

**Verdict:** `REVISION REQUIRED` (`STATUS: IN_REVIEW`)  
**Reviewer:** Independent 3-Lens IEEE Reviewer  
**Commit Audited:** `03489b3`  

---

## Lens A — Reproducibility, Zero-Fabrication & Anti-AI Voice
- **Numeric Parity (`evidencias/bench_paper_d4.json` & `evidencias/environment.json`):** PASS (with one arithmetic phrasing issue in Abstract).
  - All file sizes/lines (`5,273` bytes across `147` lines), `docker export` (`174.08 MB`, `182,533,120` bytes, `754.503 ms`), 22-file core stage (`160.422 MB`, `168,214,324` bytes), and $N=30$ `cpio+gzip` metrics (`gzip -1/-6/-9` sizes, ratios, min, mean, std, p50, p95, p99, max) match `bench_paper_d4.json` verbatim.
  - **Minor Fix (Abstract EN & ES):** The Abstract states `17,996.474 ms median (6.34x slower for 0.41% additional savings over gzip -6)`. Here `6.34x` is `17,996.474 / 2,837.634` (vs. `gzip -1`), whereas vs. `gzip -6` it is `2.43x` slower (as correctly stated in Section V-B). Clarify `2.43x slower than gzip -6` (or `6.34x slower than gzip -1`).
- **Anti-AI Voice & EN/ES Parity:** PASS. Zero LLM buzzwords, zero `eCaptureDtech`, 1:1 structural and numeric parity across `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md`.

## Lens B — IEEEtran Quality & Bibliography
- **Page Count:** PASS (`en/main.pdf`: 4 pages; `es/main.pdf`: 4 pages via `pdfinfo`).
- **LaTeX Logs:** PASS (`0` `Overfull \hbox`, `0` undefined references/citations/warnings in both `en/main.log` and `es/main.log`).
- **Figures & Localization:** PASS. Single-column `\begin{figure}[htbp]` only; all three PDF figures in `en/figures/` and `es/figures/` are crisp and legible, with Spanish decimal commas in `es/main.tex`, `es/main.md`, and `es/figures/*.pdf`.
- **Bibliography & Authorship:** PASS. Author is `William Steve Rodriguez Villamizar` (`wisrovi-suit`, Badajoz, Extremadura, Spain). All 5 entries in `references.bib` are cited.

## Lens C — Track Justification & `wOS/baremetal/*` Accuracy
- **Track Justification (D):** PASS. Explicitly justified in Section I-A (`Track Justification: Development (D)` / `Justificación de la Línea: Desarrollo (D)`).
- **Host Tooling Honesty:** PASS. Transparently documents `grub-mkrescue=true`, `cpio=true`, `gzip=true`, `xorriso=false`, and `qemu-system-x86_64=false`, without fabricating ISO mastering or QEMU boot timings.
- **CRITICAL DEFECT — Inaccurate `grub.cfg` Listing and Prose (`wOS/baremetal/grub.cfg`):** FAIL.
  - `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md` (Section III-C / 3.3, Listing 3 `lst:grub`) show:
    - `set timeout=1`, `menuentry "wOS Bare-Metal"`, `linux /boot/vmlinuz console=ttyS0 quiet`, `initrd /boot/initramfs.cpio.gz`
    - and describe a `1 s` timeout and `ttyS0` console routing.
  - Actual `wOS/baremetal/grub.cfg` (292 bytes, 12 lines) contains:
    - `set timeout=3`, `set default=0`
    - `menuentry "wOS 0.1.0 (Rust PID 1 + Python 3.15.3)"` with `linux /boot/vmlinuz quiet loglevel=3 init=/init` and `initrd /boot/initrd.img`
    - `menuentry "wOS 0.1.0 (Verbose Driver Discovery)"` with `linux /boot/vmlinuz loglevel=7 init=/init` and `initrd /boot/initrd.img`
  - **Required Action:** Update Listing 3 (`lst:grub`) and its surrounding prose in `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md` to match the exact contents of `wOS/baremetal/grub.cfg`, then recompile `en/main.pdf` and `es/main.pdf`.

---

## Summary of Required Fixes
1. **Must Fix (Blocking):** Replace `lst:grub` and Section III-C/3.3 description of `grub.cfg` in `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md` with the exact `wOS/baremetal/grub.cfg` (`timeout=3`, two menu entries, `init=/init`, `initrd /boot/initrd.img`), and recompile both PDFs.
2. **Should Fix (Clarity):** In the EN and ES Abstracts, fix `6.34x slower for 0.41% additional savings over gzip -6` to `2.43x slower than gzip -6` (or `6.34x slower than gzip -1`).

---

## Round 2 Re-Audit (`STATUS: APPROVED`)
- **Lens A (Reproducibility & Phrasing):** Verified `6.34x slower than gzip -1 and 2.43x slower than gzip -6 at 7,392.372 ms for only 0.45% additional reduction` in both EN and ES Abstracts (`en/main.tex`, `en/main.md`, `es/main.tex`, `es/main.md`). PASS.
- **Lens B (IEEEtran Quality):** Recompiled `en/main.pdf` (4 pages) and `es/main.pdf` (4 pages) via `pdfinfo`, with `0` `Overfull \hbox` and `0` warnings/undefined refs in `en/main.log` and `es/main.log`. PASS.
- **Lens C (`wOS/baremetal/grub.cfg` Accuracy):** Verified Listing 3 (`lst:grub`) and Section III-C/3.3 prose in `en/main.tex`, `en/main.md`, `es/main.tex`, and `es/main.md` match `/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS/baremetal/grub.cfg` verbatim (`set timeout=3`, both `wOS 0.1.0` boot entries, `init=/init`, `initrd /boot/initrd.img`, and `ttyS0` clarified as `test_qemu.sh` runtime configuration). PASS.

**Final Verdict:** `APPROVED`
