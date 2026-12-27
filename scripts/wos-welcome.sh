#!/bin/sh
# wOS Dynamic MOTD & Fastfetch-style Welcome Banner
wos fetch 2>/dev/null || wos hw check 2>/dev/null || true
printf "\033[36mHerramientas TUI Rust:\033[0m edit (nano) | bat (cat) | zellij | btm | dust | gitui | xh | rg | fd | zoxide | wos-tui\n\n"
