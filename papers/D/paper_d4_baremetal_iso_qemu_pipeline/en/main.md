# From Scratch RootFS to Bare-Metal Initramfs in wOS: Reproducible Container-to-CPIO Packaging and Boot Pipeline

**Author:** William Steve Rodriguez Villamizar (`wisrovi-suit`, Badajoz, Extremadura, Spain — `wisrovi.rodriguez@gmail.com`)

## Abstract

Bridging containerised `FROM scratch` operating systems to bare-metal or hypervisor boot requires deterministic extraction of the OCI root filesystem into a compressed `newc` `initramfs` paired with bootloader and kernel configuration. This paper documents the bare-metal packaging pipeline of `wOS` (`wOS/baremetal/`), comprising seven modular artifacts (`build_iso.sh`, `grub.cfg`, `initramfs_init.sh`, `kernel.config`, `test_qemu.sh`, `wayland_session.sh`, and `README.md`). Exporting the live `wisrovi/wos:v0.1.0-lite` container yields a $174.08\,\text{MB}$ ($182{,}533{,}120\,\text{bytes}$) rootfs tar in $754.503\,\text{ms}$. Across $N=30$ real `cpio -o -H newc | gzip` packaging runs on the 22-file core binary stage ($160.422\,\text{MB}$ uncompressed), `gzip -1` compresses to $76.775\,\text{MB}$ ($2.09\times$ ratio) in $2{,}837.634\,\text{ms}$ median, whereas `gzip -9` reaches $70.672\,\text{MB}$ ($2.27\times$ ratio) in $17{,}996.474\,\text{ms}$ median ($6.34\times$ slower than `gzip -1` and $2.43\times$ slower than `gzip -6` at $7{,}392.372\,\text{ms}$ for only $0.45\%$ additional reduction). Missing host `xorriso` and `qemu-system-x86_64` binaries are transparently documented as non-executed stages.

**Keywords:** Bare-Metal Linux, Initramfs, CPIO, GRUB2, Docker Export, Reproducible Packaging, wOS.

## 1. Introduction

Containers built with `FROM scratch` [merkel2014docker] run directly on the host kernel, whereas bare-metal and virtualized deployments [bellard2005qemu] require a self-contained bootable image combining a kernel, a compressed `cpio` `initramfs` [linux_initramfs], and a bootloader such as GNU GRUB2 [grub2_manual]. Maintaining separate build scripts for containers and bare-metal images often causes rootfs drift, where binaries, libraries, or configuration diverge between developer containers and bootable images.

In `wOS` [wos_repo_2026], `baremetal/build_iso.sh` reuses the exact container rootfs by exporting a `wOS` Docker image into an `initramfs` archive and binding it to `initramfs_init.sh`, `kernel.config`, and `grub.cfg`. By treating the OCI container image as the single source of truth for user-space binaries, the pipeline eliminates dual-build maintenance while preserving deterministic packaging.

This paper makes three concrete contributions:
1. A complete structural audit of all seven artifacts in `wOS/baremetal/` at git commit `03489b3`, detailing the container export, early userspace PID 1 handoff, kernel configuration fragment, Wayland fallback chain, and QEMU verification script.
2. An empirical benchmark of live `docker export` on `wisrovi/wos:v0.1.0-lite` and $N=30$ repeated `cpio -o -H newc | gzip` packaging runs across compression levels `-1`, `-6`, and `-9`.
3. A transparent host-tooling audit separating executed packaging stages from non-executed ISO generation (`xorriso=false`) and hypervisor boot (`qemu-system-x86_64=false`).

### 1.1 Track Justification: Development (D)

This paper belongs strictly to the **Development (D)** track because it documents and benchmarks a reproducible systems packaging pipeline (`docker export` $\rightarrow$ `cpio` $\rightarrow$ `gzip` $\rightarrow$ GRUB2 layout) using standard Linux tooling rather than proposing new compression algorithms or hypervisor architectures.

## 2. Related Work

Landley [linux_initramfs] documented the Linux `initramfs` `newc` `cpio` format, which the kernel unpacks into a RAM-backed `tmpfs`/`ramfs` root before executing `/init` as PID 1. Unlike legacy block-device `initrd` images, `initramfs` requires no filesystem driver in the kernel to mount the initial root, making it well suited for minimal `FROM scratch` userlands.

GNU GRUB2 [grub2_manual] provides multiboot and hybrid UEFI/BIOS ISO generation via `grub-mkrescue`, which delegates El Torito ISO-9660 mastering to `xorriso`. Bellard [bellard2005qemu] introduced QEMU for dynamic binary translation and KVM-accelerated x86_64 hardware virtualization, enabling headless serial-console boot verification prior to flashing physical media.

## 3. Bare-Metal Pipeline Architecture

Table 1 (`tab:bm_files`) inventories all seven files in `wOS/baremetal/` at git commit `03489b3`, totaling $5{,}273\,\text{bytes}$ across $147\,\text{lines}$.

**Table 1 (`tab:bm_files`): Audited Bare-Metal Pipeline Artifacts in `wOS/baremetal/`.**

| Artifact | Bytes | Lines |
| :--- | ---: | ---: |
| `build_iso.sh` | 1,481 | 35 |
| `wayland_session.sh` | 793 | 18 |
| `test_qemu.sh` | 780 | 25 |
| `README.md` | 690 | 13 |
| `initramfs_init.sh` | 644 | 18 |
| `kernel.config` | 593 | 26 |
| `grub.cfg` | 292 | 12 |

### 3.1 Container-to-Initramfs Extraction (`build_iso.sh`)

Listing 1 (`lst:build_iso`) reproduces the core packaging logic of `build_iso.sh` ($1{,}481\,\text{bytes}$, 35 lines). The script accepts an optional image tag defaulting to `wisrovi/wos:0.1.0`, creates a clean workspace under `dist-iso/rootfs` and `dist-iso/iso/boot/grub`, and instantiates a temporary container with `docker create`. Streaming `docker export` directly into `tar -xf -` extracts the flattened OCI filesystem without running a container daemon, after which the temporary container is removed.

Next, `build_iso.sh` installs `baremetal/initramfs_init.sh` as executable `/init` inside the extracted rootfs, copies `baremetal/grub.cfg` into `iso/boot/grub/`, and packs the entire tree using null-delimited `cpio --null -ov --format=newc` piped into `gzip -9` to produce `initrd.img`. Finally, if `/boot/vmlinuz-$(uname -r)` is present on the build host, it copies the kernel and invokes `grub-mkrescue` to emit `wos-0.1.0-x86_64.iso`.

**Listing 1 (`lst:build_iso`): Verified `build_iso.sh` container-to-ISO pipeline.**

```bash
IMAGE_TAG="${1:-wisrovi/wos:0.1.0}"
OUT_DIR="$(pwd)/dist-iso"
ROOTFS_DIR="${OUT_DIR}/rootfs"
ISO_DIR="${OUT_DIR}/iso"
rm -rf "${OUT_DIR}"
mkdir -p "${ROOTFS_DIR}" "${ISO_DIR}/boot/grub"
CONTAINER_ID=$(docker create "${IMAGE_TAG}")
docker export "${CONTAINER_ID}" | tar -C "${ROOTFS_DIR}" -xf -
docker rm "${CONTAINER_ID}" >/dev/null
cp baremetal/initramfs_init.sh "${ROOTFS_DIR}/init"
chmod +x "${ROOTFS_DIR}/init"
cp baremetal/grub.cfg "${ISO_DIR}/boot/grub/grub.cfg"
(cd "${ROOTFS_DIR}" && find . -print0 | cpio --null -ov --format=newc | gzip -9 > "${ISO_DIR}/boot/initrd.img")
if [ -f "/boot/vmlinuz-$(uname -r)" ]; then
    cp "/boot/vmlinuz-$(uname -r)" "${ISO_DIR}/boot/vmlinuz"
    grub-mkrescue -o "${OUT_DIR}/wos-0.1.0-x86_64.iso" "${ISO_DIR}"
fi
```

### 3.2 Early Userspace Boot Handoff (`initramfs_init.sh`)

Once the Linux kernel decompresses the `initramfs`, it executes `/init` as PID 1. Listing 2 (`lst:init`) shows `initramfs_init.sh` ($644\,\text{bytes}$, 18 lines). The script mounts the four essential pseudo-filesystems (`proc`, `sysfs`, `devtmpfs`, and `devpts` after creating `/dev/pts` and `/run/wos`). If `udevd` is present in the rootfs, it launches the daemon, triggers device add events (`udevadm trigger --action=add`), and waits up to $10\,\text{s}$ (`udevadm settle --timeout=10`) for device nodes to populate. It then replaces itself via `exec /usr/local/bin/wos-init serve`, transferring PID 1 ownership to the Rust `wos-init` supervisor.

**Listing 2 (`lst:init`): Verified `initramfs_init.sh` early boot handoff.**

```sh
#!/bin/sh
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mkdir -p /dev/pts /run/wos
mount -t devpts devpts /dev/pts
if command -v udevd >/dev/null 2>&1; then
    udevd --daemon
    udevadm trigger --action=add
    udevadm settle --timeout=10
fi
exec /usr/local/bin/wos-init serve
```

### 3.3 Bootloader, Kernel Fragment, Wayland, and QEMU

Listing 3 (`lst:grub`) reproduces `grub.cfg` ($292\,\text{bytes}$, 12 lines), which configures a $3\,\text{s}$ timeout and two boot entries (`quiet loglevel=3` and `loglevel=7` verbose driver discovery), both passing `init=/init` and `initrd /boot/initrd.img` (while serial console `ttyS0` is configured at runtime by `test_qemu.sh`).

**Listing 3 (`lst:grub`): Verified `grub.cfg` kernel/initrd boot configuration.**

```text
set timeout=3
set default=0

menuentry "wOS 0.1.0 (Rust PID 1 + Python 3.15.3)" {
    linux /boot/vmlinuz quiet loglevel=3 init=/init
    initrd /boot/initrd.img
}

menuentry "wOS 0.1.0 (Verbose Driver Discovery)" {
    linux /boot/vmlinuz loglevel=7 init=/init
    initrd /boot/initrd.img
}
```

The remaining three configuration and runtime scripts complete the bare-metal stack:
- **`kernel.config`** ($593\,\text{bytes}$, 26 lines): Defines the Linux 6.12+ LTS kernel options required by `wOS`, enabling `DEVTMPFS`, `CGROUPS`, `NAMESPACES`, `SQUASHFS` with XZ compression, `OVERLAY_FS`, `DRM` with fbdev emulation, `INPUT_EVDEV`, USB HID/serial modules (`CP210X`, `CH341`, `FTDI_SIO`), ALSA/USB audio, and NVMe storage (`CONFIG_NVME_CORE`, `CONFIG_BLK_DEV_NVME`).
- **`wayland_session.sh`** ($793\,\text{bytes}$, 18 lines): Configures `XDG_RUNTIME_DIR=/run/user/0` with `0700` permissions and implements a three-tier graphical fallback: `labwc` (launching `wos-desktop`, `alacritty -e zsh`, and `chromium --kiosk` on `http://127.0.0.1:8899`), `cage` kiosk mode, or headless `/usr/local/bin/wos-init serve` exposing SSH (`:2222`) and Desktop (`:8899`).
- **`test_qemu.sh`** ($780\,\text{bytes}$, 25 lines): Verifies both the ISO artifact and `qemu-system-x86_64` binary before invoking KVM-accelerated emulation with $4{,}096\,\text{MB}$ RAM, 4 vCPUs, `virtio-gpu-pci`, user-mode `virtio-net-pci` forwarding ports `8899` and `2222`, and `-serial stdio`.

## 4. Experimental Setup and Host Tooling

All measurements ran on Linux `7.0.0-42-generic` (`x86_64`, `glibc 2.39`), Docker `29.1.3` (build `29.1.3-0ubuntu3~24.04.2`), at git commit `03489b3`. Host tooling checks confirmed `grub-mkrescue=true`, `cpio=true`, and `gzip=true`, while `xorriso=false` and `qemu-system-x86_64=false`.

Accordingly, we executed and benchmarked the real `docker export` of `wisrovi/wos:v0.1.0-lite` and $N=30$ sequential `cpio -o -H newc | gzip` packaging runs across levels `-1`, `-6`, and `-9` on the 22-file core binary stage (`usr/local/bin` plus `initramfs_init.sh`, totaling $168{,}214{,}324\,\text{bytes}$ or $160.422\,\text{MB}$), without fabricating ISO mastering or QEMU boot timings.

## 5. Empirical Results

### 5.1 Container-to-Initramfs Size Reduction

Exporting `wisrovi/wos:v0.1.0-lite` produces a $174.08\,\text{MB}$ ($182{,}533{,}120\,\text{bytes}$) tar archive in $754.503\,\text{ms}$. Isolating the 22-file core stage ($160.422\,\text{MB}$) and compressing with `cpio`/`gzip` reduces the payload to $76.775\,\text{MB}$ ($80{,}504{,}040\,\text{bytes}$) at `gzip -1`, $70.991\,\text{MB}$ ($74{,}439{,}216\,\text{bytes}$) at `gzip -6`, and $70.672\,\text{MB}$ ($74{,}104{,}858\,\text{bytes}$) at `gzip -9`, as shown in Fig. 1 (`fig:funnel`).

![Artifact size reduction from docker export tar to compressed initramfs.cpio.gz archives.](figures/fig1_size_funnel.pdf)

### 5.2 Compression Latency vs. Ratio ($N=30$)

Table 2 (`tab:cpio`), Table 3 (`tab:cpio_tails`), Fig. 2 (`fig:cpio_lat`), and Fig. 3 (`fig:pareto`) quantify the speed-vs-size tradeoff across $N=30$ runs. While `gzip -6` ($7{,}392.372\,\text{ms}$ p50) saves $5.784\,\text{MB}$ over `gzip -1` ($2{,}837.634\,\text{ms}$ p50), `gzip -9` ($17{,}996.474\,\text{ms}$ p50) is $2.43\times$ slower than `gzip -6` for only $0.319\,\text{MB}$ ($0.45\%$) additional reduction.

**Table 2 (`tab:cpio`): Initramfs `cpio+gzip` Size and Central Latency ($N=30$, ms).**

| Level | Size (MB) | Ratio | Min | Mean | Std |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `gzip -1` | 76.775 | 2.09× | 2,789.310 | 2,841.383 | 36.650 |
| `gzip -6` | 70.991 | 2.26× | 7,093.809 | 7,416.084 | 170.880 |
| `gzip -9` | 70.672 | 2.27× | 17,489.850 | 18,188.240 | 556.346 |

**Table 3 (`tab:cpio_tails`): Initramfs `cpio+gzip` Tail Percentiles ($N=30$, ms).**

| Level | p50 | p95 | p99 | Max |
| :--- | ---: | ---: | ---: | ---: |
| `gzip -1` | 2,837.634 | 2,898.911 | 2,966.556 | 2,966.556 |
| `gzip -6` | 7,392.372 | 7,732.364 | 7,794.004 | 7,794.004 |
| `gzip -9` | 17,996.474 | 19,126.108 | 19,272.583 | 19,272.583 |

![Initramfs cpio+gzip packaging latency (p50, p95, p99) across compression levels (N=30).](figures/fig2_cpio_latency.pdf)

![Compression ratio versus median packaging time across gzip -1, -6, and -9.](figures/fig3_pareto_ratio.pdf)

## 6. Discussion and Threats to Validity

For rapid CI bare-metal builds, `gzip -1` ($2.84\,\text{s}$, $2.09\times$) maximizes iteration speed with minimal variance ($\text{std}=36.650\,\text{ms}$), whereas `gzip -6` ($7.39\,\text{s}$, $2.26\times$) captures $94.8\%$ of `gzip -9`'s byte savings in less than half the time. Notably, `build_iso.sh` currently hardcodes `gzip -9`; parameterizing the compression level via an environment variable would let developers select `-1` during local iteration and `-6` for release artifacts.

**Internal Validity:** All 30 iterations ran sequentially on the same host page cache, which keeps I/O warm across runs. **External Validity:** Due to missing `xorriso` and `qemu-system-x86_64` on the host, final ISO image creation and QEMU boot execution remain unverified on this machine. **Construct Validity:** Benchmarks targeted the 22-file core binary stage ($160.422\,\text{MB}$) rather than full `/usr/lib` desktop assets.

## 7. Conclusion

This paper documented and benchmarked the container-to-initramfs packaging pipeline of `wOS`. Live measurements confirm $754.503\,\text{ms}$ container export and a clear `gzip -6` sweet spot ($70.991\,\text{MB}$, $2.26\times$ compression in $7{,}392.372\,\text{ms}$ median), while transparently reporting the unexecuted ISO and QEMU stages.

## References

- `[wos_repo_2026]` William Steve Rodriguez Villamizar, *wOS: Zero-Base Polyglot Container and Bare-Metal Operating System*, https://github.com/wisrovi/wOS, 2026.
- `[merkel2014docker]` Dirk Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, 2014.
- `[grub2_manual]` GNU Project, *GNU GRUB Manual 2.12*, https://www.gnu.org/software/grub/manual/grub/, 2024.
- `[linux_initramfs]` Rob Landley, *ramfs, rootfs and initramfs*, Linux Kernel Documentation, 2024.
- `[bellard2005qemu]` Fabrice Bellard, "QEMU, a Fast and Portable Dynamic Translator," in *Proceedings of the USENIX Annual Technical Conference (ATC), FREENIX Track*, pp. 41–46, 2005.
