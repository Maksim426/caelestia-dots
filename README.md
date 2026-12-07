# Caelestia Dots

Персональная сборка Arch Linux + Hyprland + Caelestia (Quickshell) для повседневной работы и учёбы.

## Состав

| Компонент | Описание |
| --- | --- |
| `configs/hypr` | Hyprland на Lua-конфигах: бинды, правила окон, decoration, анимации |
| `configs/caelestia` | Настройки шелла Caelestia (`shell.json`, пользовательские Lua-оверрайды) |
| `configs/foot`, `configs/kitty` | Терминалы |
| `configs/gtk-3.0`, `configs/gtk-4.0` | GTK-темы и цвета |
| `configs/opencode` | Конфиг OpenCode (без ключей: секреты читаются из `{env:...}`) |
| `scripts/` | Вспомогательные скрипты (синхронизация темы, утилиты) |
| `agents/` | AI-агенты на Python (локальная Ollama: agent, chat, terminal) |
| `wallpapers/` | Кураторский набор обоев (сжатые, полная коллекция — локально) |
| `pkglist.txt` | Явно установленные пакеты pacman |
| `pkglist-foreign.txt` | Пакеты из AUR/внешних репозиториев |
| `flatpak.txt` | Установленные Flatpak-приложения |

## Требования

- Arch Linux (или производный), Wayland-сессия
- Hyprland, Caelestia Shell (`caelestia-shell-git`), Quickshell
- Опционально: kitty/foot, OpenCode

## Установка

```sh
git clone https://github.com/<your>/caelestia-dots.git
cd caelestia-dots
./install-packages.sh   # пакеты из pkglist/aur/flatpak
./install.sh            # конфиги
```

Скрипт `install.sh` делает бэкап существующих конфигов (`~/.config/*.bak-<date>`) и копирует файлы.

## Секреты

В репозитории **нет** API-ключей, токенов и паролей. В `configs/opencode/opencode.jsonc` ключи заменены на переменные вида `{env:COARENA_API_KEY}`.

## Скриншоты

![Бар Caelestia](docs/bar.png)

## Лицензия

MIT — см. [LICENSE](LICENSE)
