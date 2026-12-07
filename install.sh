#!/usr/bin/env bash
# Установка конфигов Caelestia Dots
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$HOME/.config-backup-$STAMP"

echo "==> Бэкап текущих конфигов в $BACKUP"
mkdir -p "$BACKUP"
for dir in hypr caelestia foot kitty gtk-3.0 gtk-4.0 opencode; do
    [ -e "$HOME/.config/$dir" ] && cp -a "$HOME/.config/$dir" "$BACKUP/"
done

echo "==> Копирование конфигов"
cp -a "$REPO/configs/." "$HOME/.config/"

echo "==> Скрипты в ~/bin"
mkdir -p "$HOME/bin"
cp -a "$REPO/scripts/." "$HOME/bin/"
chmod +x "$HOME/bin/"* 2>/dev/null || true

echo "==> Перезагрузка Hyprland"
hyprctl reload >/dev/null 2>&1 || true

echo "Готово. Перезапустите caelestia shell: caelestia shell -r -d"
