#!/bin/sh
# =============================================================================
# wOS Bare-Metal Wayland Session (labwc/Hyprland + Alacritty + wOS Desktop)
# =============================================================================
set -eu

export XDG_RUNTIME_DIR="/run/user/0"
mkdir -p "${XDG_RUNTIME_DIR}"
chmod 700 "${XDG_RUNTIME_DIR}"

if command -v labwc >/dev/null 2>&1; then
    exec labwc -s "sh -c 'wos-desktop & sleep 1 && alacritty -e zsh & chromium --kiosk --app=http://127.0.0.1:8899'"
elif command -v cage >/dev/null 2>&1; then
    exec cage -- chromium --kiosk --app=http://127.0.0.1:8899
else
    echo "[wOS-Wayland] Wayland compositor not installed in rootfs; running headless wos-init + SSH (:2222) + Desktop (:8899)."
    exec /usr/local/bin/wos-init serve
fi
