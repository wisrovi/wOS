#!/bin/sh
# =============================================================================
# wOS Bare-Metal Early Initramfs Script (runs before pivoting to Rust PID 1)
# =============================================================================
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mkdir -p /dev/pts /run/wos
mount -t devpts devpts /dev/pts

echo "[wOS-early-init] Loading kernel modules and handing off PID 1 to Rust wos-init..."
if command -v udevd >/dev/null 2>&1; then
    udevd --daemon
    udevadm trigger --action=add
    udevadm settle --timeout=10
fi

exec /usr/local/bin/wos-init serve
