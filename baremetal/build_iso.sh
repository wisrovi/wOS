#!/usr/bin/env bash
# =============================================================================
# wOS Phase 4: Export Docker RootFS -> Bootable UEFI/BIOS ISO Builder
# Requires: docker, xorriso, grub-mkrescue, squashfs-tools, host/target vmlinuz
# =============================================================================
set -euo pipefail

IMAGE_TAG="${1:-wisrovi/wos:0.1.0}"
OUT_DIR="$(pwd)/dist-iso"
ROOTFS_DIR="${OUT_DIR}/rootfs"
ISO_DIR="${OUT_DIR}/iso"

echo "[wOS-ISO] Preparing build workspace in ${OUT_DIR}..."
rm -rf "${OUT_DIR}"
mkdir -p "${ROOTFS_DIR}" "${ISO_DIR}/boot/grub"

echo "[wOS-ISO] Exporting wOS Docker image (${IMAGE_TAG})..."
CONTAINER_ID=$(docker create "${IMAGE_TAG}")
docker export "${CONTAINER_ID}" | tar -C "${ROOTFS_DIR}" -xf -
docker rm "${CONTAINER_ID}" >/dev/null

cp baremetal/initramfs_init.sh "${ROOTFS_DIR}/init"
chmod +x "${ROOTFS_DIR}/init"
cp baremetal/grub.cfg "${ISO_DIR}/boot/grub/grub.cfg"

echo "[wOS-ISO] Packing initrd.img..."
(cd "${ROOTFS_DIR}" && find . -print0 | cpio --null -ov --format=newc | gzip -9 > "${ISO_DIR}/boot/initrd.img")

if [ -f "/boot/vmlinuz-$(uname -r)" ]; then
    cp "/boot/vmlinuz-$(uname -r)" "${ISO_DIR}/boot/vmlinuz"
    grub-mkrescue -o "${OUT_DIR}/wos-0.1.0-x86_64.iso" "${ISO_DIR}"
    echo "[wOS-ISO] Bootable ISO created: ${OUT_DIR}/wos-0.1.0-x86_64.iso"
else
    echo "[wOS-ISO] initrd.img packed at ${ISO_DIR}/boot/initrd.img (provide /boot/vmlinuz to finalize ISO with grub-mkrescue)."
fi
