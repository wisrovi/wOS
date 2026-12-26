#!/bin/sh
# =============================================================================
# wOS Automated QEMU/KVM UEFI Boot Verification Script
# =============================================================================
set -eu

ISO_PATH="${1:-dist-iso/wos-0.1.0-x86_64.iso}"
if [ ! -f "${ISO_PATH}" ]; then
    echo "[wOS-QEMU] ISO not found at ${ISO_PATH}. Run baremetal/build_iso.sh first."
    exit 1
fi

if ! command -v qemu-system-x86_64 >/dev/null 2>&1; then
    echo "[wOS-QEMU] qemu-system-x86_64 not installed on host."
    exit 1
fi

exec qemu-system-x86_64 \
    -enable-kvm \
    -m 4096 \
    -smp 4 \
    -cdrom "${ISO_PATH}" \
    -device virtio-gpu-pci \
    -nic user,model=virtio-net-pci,hostfwd=tcp::8899-:8899,hostfwd=tcp::2222-:2222 \
    -serial stdio
