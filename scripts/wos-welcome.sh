#!/bin/sh
# wOS Dynamic MOTD & Fastfetch-style Welcome Banner
wos fetch 2>/dev/null || wos hw check 2>/dev/null || true
printf "\033[36mUbuntu -> wOS:\033[0m ls/ll/tree (eza) · cat (bat) · top/htop (btm) · df (duf) · du (dust) · grep (rg) · nano (edit) · Ctrl+R (fzf)\n"
printf "\033[33mNuevo en wOS:\033[0m  files (broot) · panel (wos-tui) · split (zellij) · gitui · xh · jq (jaq) · ping (gping) · help (wos help)\n\n"
