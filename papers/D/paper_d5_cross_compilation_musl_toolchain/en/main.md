# Reproducible Upstream Source Compilation for Minimalist Linux: Static musl vs. glibc Multi-Stage Pipelines in wOS

**Author:** William Steve Rodriguez Villamizar  
**Affiliation:** wisrovi-suit, Badajoz, Extremadura, Spain  
**Email:** `wisrovi.rodriguez@gmail.com`

---

## Abstract

Standard containerised Linux distributions routinely inherit opaque upstream base layers (`ubuntu`, `debian`, or `alpine`), coupling runtime footprint and supply-chain surface to external distribution maintainers. This paper documents the multi-stage `FROM scratch` build architecture of `wOS` across its three canonical container pipelines: `Dockerfile.lite` (215 lines), `Dockerfile.python` (279 lines), and `Dockerfile` (255 lines). By compiling Rust system daemons and upstream userland utilities from source inside deterministic `rust:1.85-bookworm` builder stages and exporting only stripped artifacts into 2-layer `FROM scratch` runtime images, `wOS` achieves predictable image footprints of `172.32 MB` (`v0.1.0-lite`, 116 binaries), `248.44 MB` (`v0.1.0-python3.15`, Python 3.15.3), and `852.54 MB` (`v0.1.0-desktop`). Measured across $N=30$ cold container launches on Docker, `wos-lite` (`279.366 ms` median) and `wos-python3.15` (`279.548 ms` median) boot within `4.4 ms` of bare `alpine:3.21` (`275.139 ms` median) while executing native Rust PID 1 hardware initialization.

**Keywords:** FROM scratch, musl libc, glibc, Multi-Stage Docker, Cross-Compilation, Rust Systems, wOS.

---

## 1. Introduction

Most containerised applications rely on pre-built distribution images whose package managers, shared libraries, and configuration files accumulate unused attack surface and non-deterministic drift [1]. Building an operating system from `FROM scratch` [2] eliminates inherited distribution layers, yet requires strict toolchain orchestration to reconcile static `musl` [3] userland utilities with dynamically linked `glibc` ecosystems (such as Python 3.15 extensions and desktop toolkits).

In `wOS` [4], all three editions—Lite, Python, and Desktop—are produced from self-contained multi-stage Dockerfiles rooted at `rust:1.85-bookworm` builders and terminating in `FROM scratch` runtime stages. This paper details the engineering design, artifact sizing, and cold-boot behavior of these build pipelines.

### 1.1 Track Justification: Development (D)

This work belongs strictly to the **Development (D)** track because its primary contribution is a reproducible, production-grade systems engineering and build-pipeline implementation (`docker/Dockerfile.lite`, `Dockerfile.python`, and `Dockerfile`) rather than proposing new compiler theory or novel OS kernel abstractions. All reported measurements validate the concrete footprints, ELF linkage characteristics, and cold-start parity of the engineered `FROM scratch` artifacts.

---

## 2. Related Work

Merkel [1] introduced layered Linux containers as lightweight process isolation, while the OCI Image Specification [2] standardized rootfs tar layers without requiring a parent OS image. Unikernels [5] minimize image size by linking applications directly with kernel libraries, whereas `wOS` preserves standard Linux syscall compatibility across `musl` [3] and `glibc` binaries inside 2-layer `FROM scratch` containers. Matsakis and Klock [6] established Rust as a memory-safe systems language well suited for static and low-overhead OS daemons.

---

## 3. Multi-Stage Pipeline Architecture

Each edition in `wOS/docker/` follows a strict two-stage pattern: a builder stage (`FROM rust:1.85-bookworm`) followed by an empty target rootfs (`FROM scratch`), verified in Table 1.

**Table 1: Multi-Stage `FROM scratch` Dockerfile Structure in `wOS`.**

| Dockerfile | Lines | RUNs | Target (`FROM scratch`) | Port |
| --- | ---: | ---: | --- | ---: |
| `Dockerfile.lite` | 215 | 10 | `wos-lite-runtime` | 2224 |
| `Dockerfile.python` | 279 | 15 | `wos-python-runtime` | 2223 |
| `Dockerfile` | 255 | 18 | `wos-runtime` | 8080 |

Listing 1 illustrates the builder-to-scratch boundary shared across all three Dockerfiles (`COPY --from=<builder> /rootfs /`), ensuring zero build-time compilers (`gcc`, `cargo`, headers) leak into the runtime image. In all three runtime stages, the working directory is fixed to `/opt/wos`, `WOS_VERSION` is set to `"0.1.0"`, and container execution enters directly via `ENTRYPOINT ["/usr/local/bin/wos-init"]` with default argument `CMD ["serve"]`.

**Listing 1: Verified builder-to-scratch stage pattern in `wOS/docker/`.**
```dockerfile
FROM rust:1.85-bookworm AS wos-lite-builder
# ... compile workspace binaries & rootfs ...
FROM scratch AS wos-lite-runtime
COPY --from=wos-lite-builder /rootfs /
WORKDIR /opt/wos
ENTRYPOINT ["/usr/local/bin/wos-init"]
CMD ["serve"]
```

### 3.1 Builder-to-Runtime Artifact Segregation

In `Dockerfile.python` and `Dockerfile`, the `rust:1.85-bookworm` builder stage configures `LD_LIBRARY_PATH="/usr/local/lib"` and `PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1` so that Rust crates compiled against `PyO3` resolve the bundled Python 3.15.3 shared runtime cleanly without relying on host distribution packages. By contrast, `Dockerfile.lite` omits the Python 3.15.3 and desktop layers, exporting a self-contained rootfs with 116 binaries while preserving identical `wos-init` PID 1 initialization semantics.

### 3.2 Static `musl` vs. Dynamic `glibc` Toolchain Orchestration

To eliminate dynamic shared-library dependencies in the Lite edition, `Dockerfile.lite` installs `musl-tools` and registers the `x86_64-unknown-linux-musl` Rust target. Upstream C userland components are compiled from source using `CC=musl-gcc` with size optimization (`-Os`) and static linking (`LDFLAGS="-static"`): BusyBox 1.37.0, Dropbear 2024.86 (`dropbearmulti`), `ncursesw` 6.5, Zsh 5.9, and Nano 8.3 (Table 2). The core Rust workspace crates (`wos-hw`, `wos-pkg`, `wos-cli`, `wos-init`, `wos-browser`, and `wos-tui`) are tested and built against `x86_64-unknown-linux-musl`, alongside static `musl` CLI/TUI utilities (`zellij` 0.46.2, `bat` 0.27.0, `ripgrep` 14.1.1, `fd` 10.5.2, `zoxide` 0.11.0, `bottom` 0.16.1, `dust` 1.2.8, `xh` 0.26.3, `eza` 0.23.5, `broot`, `jaq` 3.2.0, and `gping` 1.21.0) before copying `/rootfs` into `FROM scratch`.

**Table 2: Source-Compiled Static `musl` Components in `Dockerfile.lite`.**

| Component | Version | Toolchain / Flags |
| --- | --- | --- |
| BusyBox | 1.37.0 | `CC=musl-gcc`, `EXTRA_CFLAGS="-Os"` |
| Dropbear | 2024.86 | `CC=musl-gcc`, `CFLAGS="-Os"`, `--disable-zlib` |
| `ncursesw` | 6.5 | `CC=musl-gcc`, `CFLAGS="-Os"` |
| Zsh | 5.9 | `CC=musl-gcc`, `LDFLAGS="-static"` |
| Nano | 8.3 | `CC=musl-gcc`, `LDFLAGS="-static"` |
| `wOS` Crates | 0.1.0 | `cargo build --release --target ...musl` |

In contrast, `Dockerfile.python` compiles Python 3.15.3 directly from official `python.org` source (`Python-3.15.3.tar.xz`) using `./configure --prefix=/usr/local --enable-shared --with-ensurepip=install` and `make -j"$(nproc)"` alongside `glibc`-linked BusyBox, Zsh, and Dropbear (`dropbear`, `dbclient`, `dropbearkey`, `scp`). Enabling `--enable-shared` produces `libpython3.15.so` under `/usr/local/lib`, which explains both the `76.12 MB` footprint increase from `v0.1.0-lite` (`172.32 MB`) to `v0.1.0-python3.15` (`248.44 MB`) and the requirement for `LD_LIBRARY_PATH="/usr/local/lib"` in the builder stage.

---

## 4. Experimental Setup

All measurements were collected on an `x86_64` host running Linux kernel `7.0.0-42-generic` (`glibc 2.39`), `rustc 1.88.0`, and `Docker 29.1.3` against locally built OCI images (`wisrovi/wos:v0.1.0-lite`, `v0.1.0-python3.15`, `v0.1.0-desktop`, and `alpine:3.21`) and release Cargo binaries at git commit `03489b3`. Image sizes and layer counts were queried via `docker image inspect`; ELF linkage was verified with `file -b`; and cold container launch latency was measured over $N=30$ sequential `docker run --rm` invocations using `time.perf_counter()`. Raw outputs are archived in `evidencias/bench_paper_d5.json`.

---

## 5. Empirical Results

### 5.1 Container Image Footprints and Layer Density

Table 3 and Fig. 1 summarize the exact byte sizes and layer counts of the three `wOS` editions compared to `alpine:3.21`. Every `wOS` image compiles down to exactly 2 OCI layers on `amd64`.

**Table 3: OCI Image Footprints and Layer Counts (`amd64`).**

| Image Tag | Size (Bytes) | Size (MB) | Layers |
| --- | ---: | ---: | ---: |
| `alpine:3.21` | 7,794,615 | 7.43 | 1 |
| `wisrovi/wos:v0.1.0-lite` | 180,695,562 | 172.32 | 2 |
| `wisrovi/wos:v0.1.0-python3.15` | 260,508,222 | 248.44 | 2 |
| `wisrovi/wos:v0.1.0-desktop` | 893,952,095 | 852.54 | 2 |

![Figure 1: OCI image footprint comparison across alpine:3.21 and the three FROM scratch wOS editions.](figures/fig1_image_footprints.pdf)

### 5.2 Native Rust Release Binary Sizes

Table 4 and Fig. 2 report the exact host release ELF binary sizes across all six Rust executables in `wOS/target/release/`. All host release binaries compile as 64-bit LSB PIE ELF executables (`x86-64`, `SYSV`, dynamically linked via `/lib64/ld-linux-x86-64.so.2` for `GNU/Linux 3.2.0`, unstripped on the host), ranging from `551.5 KB` (`wos-browser`) to `1,888.6 KB` (`wos-desktop`). Inside the `lite` and `python` container probes, `sh: ldd: not found` confirms that no host dynamic-linker inspection utility is shipped in the runtime rootfs.

**Table 4: Host Release ELF Binary Sizes (`wOS/target/release/`).**

| Binary | Size (Bytes) | Size (KB) | BuildID[sha1] (Prefix) |
| --- | ---: | ---: | --- |
| `wos-browser` | 564,784 | 551.5 | `4ab3f904117f` |
| `wos-init` | 724,672 | 707.7 | `1ae2cb900cc3` |
| `wos-pkg` | 727,272 | 710.2 | `6773850bb2a7` |
| `wos-cli` | 841,816 | 822.1 | `1288e9dab9e7` |
| `wos-tui` | 1,384,336 | 1,351.9 | `c6c5215a436c` |
| `wos-desktop` | 1,933,936 | 1,888.6 | `20df8b75126c` |

![Figure 2: Compiled release binary footprints across the six core Rust userland crates in wOS.](figures/fig3_rust_binaries.pdf)

### 5.3 Cold Container Boot Parity ($N=30$)

Table 5 and Fig. 3 compare cold container launch latency across $N=30$ runs. Despite executing `wos-init` PID 1 hardware discovery (`18 active drivers, 1 GPUs, 0 serial, 2 audio`) on every boot, `v0.1.0-lite` (`279.366 ms` p50, `324.999 ms` p95) and `v0.1.0-python3.15` (`279.548 ms` p50, `327.997 ms` p95) match `alpine:3.21` (`275.139 ms` p50, `305.735 ms` p95) within `1.6%` at the median.

**Table 5: Cold Container Boot Latency ($N=30$, ms).**

| Container | Min | Mean | Std | p50 | p99 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `alpine:3.21` | 249.988 | 278.321 | 18.803 | 275.139 | 330.545 |
| `wos-lite` | 248.786 | 285.827 | 21.968 | 279.366 | 328.284 |
| `wos-python3.15` | 252.584 | 286.009 | 31.247 | 279.548 | 418.976 |

![Figure 3: Cold container launch tail latency (p50, p95, p99) across alpine:3.21, wos-lite, and wos-python3.15 (N=30).](figures/fig2_cold_boot_tails.pdf)

### 5.4 Runtime Rootfs and Probe Verification

Listing 2 reproduces the exact container runtime probes captured in `evidencias/bench_paper_d5.json`. On boot, `wos-init` executes as PID 1 on `x86_64`, enumerates 18 active drivers (1 GPU, 0 serial, 2 audio), and writes `/run/wos/hardware.json`. In `v0.1.0-lite`, the rootfs ships 116 userland binaries, while `v0.1.0-python3.15` exposes `Python 3.15.3`; both return `sh: ldd: not found`, verifying that host toolchain utilities are excluded from the `FROM scratch` runtime layers.

**Listing 2: Captured container probe outputs for `lite` and `python` (`evidencias/bench_paper_d5.json`).**
```text
# wisrovi/wos:v0.1.0-lite
[wos-init] booting wOS v0.1.0 (PID=1, arch=x86_64)
[wos-init] hardware snapshot written to /run/wos/hardware.json (18 active drivers, 1 GPUs, 0 serial, 2 audio)
116
sh: ldd: not found
# wisrovi/wos:v0.1.0-python3.15
[wos-init] booting wOS v0.1.0 (PID=1, arch=x86_64)
[wos-init] hardware snapshot written to /run/wos/hardware.json (18 active drivers, 1 GPUs, 0 serial, 2 audio)
Python 3.15.3
sh: ldd: not found
```

---

## 6. Discussion and Threats to Validity

The 2-layer `FROM scratch` strategy proves that shipping 116 binaries in `v0.1.0-lite` or a full Python 3.15.3 stack in `v0.1.0-python3.15` adds negligible container startup overhead ($\approx 4.2\,\text{ms}$ median) relative to a minimal `7.43 MB` Alpine rootfs. Across all $N=30$ cold launches, `wos-lite` even exhibits a slightly lower p99 (`328.284 ms`) than `alpine:3.21` (`330.545 ms`), whereas `wos-python3.15` shows a higher p99/max tail (`418.976 ms`) consistent with its larger `248.44 MB` rootfs and Python shared-library footprint.

**Internal Validity:** Sequential `docker run --rm` measurements include Docker daemon socket dispatch overhead equally across all images. **External Validity:** All tests ran on `amd64` Linux; `arm64` cross-compilation footprints may vary slightly. **Construct Validity:** Cold-boot probes executed `sh -c true` to isolate PID 1 init and rootfs mount overhead rather than full GUI startup.

---

## 7. Conclusion

This paper documented the reproducible multi-stage `FROM scratch` build pipelines of `wOS`. Empirical inspection confirms compact 2-layer OCI images (`172.32 MB` Lite, `248.44 MB` Python 3.15, `852.54 MB` Desktop), compact Rust binaries (`551.5–1,888.6 KB`), and `279.366 ms` median cold boot parity with `alpine:3.21`.

---

## References

1. D. Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, 2014.
2. Open Container Initiative, "OCI Image Format Specification," https://github.com/opencontainers/image-spec, 2024.
3. R. Felker, "musl libc: Lightweight, Fast, Simple, Free C Standard Library," https://musl.libc.org, 2024.
4. W. S. Rodriguez Villamizar, "wOS: Zero-Base Polyglot Container and Bare-Metal Operating System," https://github.com/wisrovi/wOS, 2026.
5. A. Madhavapeddy et al., "Unikernels: Library Operating Systems for the Cloud," *Proc. ASPLOS*, pp. 461–472, 2013.
6. N. D. Matsakis and F. S. Klock II, "The Rust Language," *Proc. ACM SIGAda HILT*, pp. 103–104, 2014.
