#!/usr/bin/env bash
# Установка пакетов из списков репозитория
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"

if [ -s "$REPO/pkglist.txt" ]; then
    echo "==> Официальные пакеты pacman"
    sudo pacman -S --needed --noconfirm - < "$REPO/pkglist.txt"
fi

if [ -s "$REPO/pkglist-foreign.txt" ] && command -v yay >/dev/null; then
    echo "==> Пакеты AUR (yay)"
    yay -S --needed --noconfirm - < "$REPO/pkglist-foreign.txt"
fi

if [ -s "$REPO/flatpak.txt" ] && command -v flatpak >/dev/null; then
    echo "==> Flatpak"
    cut -d$'\t' -f1 "$REPO/flatpak.txt" | xargs -r -n1 flatpak install -y flathub
fi

echo "Готово."
