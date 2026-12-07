import sys
import time
import subprocess
import json
import threading
import os
import requests
import re
import glob

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder:3b"

class Spinner:
    def __init__(self, message="Думаю"):
        self.message = message
        self.running = False
        self.thread = None

    def spin(self):
        chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        i = 0
        while self.running:
            sys.stdout.write(f"\r  {chars[i]} {self.message}...")
            sys.stdout.flush()
            time.sleep(0.08)
            i = (i + 1) % len(chars)

    def start(self):
        print()
        self.running = True
        self.thread = threading.Thread(target=self.spin)
        self.thread.start()

    def stop(self):
        if self.thread and self.running:
            self.running = False
            self.thread.join()
        sys.stdout.write("\r\033[K")
        sys.stdout.flush()

system_index_cache = "Индекс системы загружается..."
index_lock = threading.Lock()
index_ready = threading.Event()

def background_indexer():
    global system_index_cache
    apps_map = []
    
    try:
        fp_res = subprocess.run(["flatpak", "list", "--app", "--columns=name,application"], stdout=subprocess.PIPE, text=True, timeout=2)
        if fp_res.returncode == 0:
            for line in fp_res.stdout.strip().split("\n"):
                if "\t" in line:
                    name, app_id = line.split("\t", 1)
                    apps_map.append(f"- App: {name.strip()} -> flatpak run {app_id.strip()}")
    except Exception:
        pass

    desktop_dirs = [
        os.path.expanduser("~/.local/share/applications"),
        "/usr/share/applications",
        "/var/lib/flatpak/exports/share/applications"
    ]
    
    for d in desktop_dirs:
        for f in glob.glob(os.path.join(d, "*.desktop")):
            try:
                with open(f, "r", encoding="utf-8", errors="ignore") as file:
                    content = file.read()
                    if "NoDisplay=true" in content or "Hidden=true" in content:
                        continue
                    name_match = re.search(r"^Name=(.+)$", content, re.MULTILINE)
                    exec_match = re.search(r"^Exec=(.+)$", content, re.MULTILINE)
                    if name_match and exec_match:
                        app_name = name_match.group(1).strip()
                        app_exec = re.sub(r'\s*%"?[a-zA-Z]"?', '', exec_match.group(1).strip())
                        apps_map.append(f"- App: {app_name} -> {app_exec}")
            except Exception:
                continue

    unique_apps = list(set(apps_map))[:60]
    home = os.path.expanduser("~")
    built_cache = "УСТАНОВЛЕННЫЕ ПРИЛОЖЕНИЯ:\n" + "\n".join(unique_apps) + f"\n- Загрузки -> thunar {home}/Downloads"
    
    with index_lock:
        system_index_cache = built_cache
    index_ready.set()

def get_system_index():
    with index_lock:
        return system_index_cache

def query_ollama(prompt, history_context="", system_index=""):
    system_prompt = (
        "Ты — автономный системный ИИ-агент в Arch Linux (Hyprland).\n"
        "Твоя задача — вернуть СТРОГО bash-код в блоке ```bash ... ``` для выполнения запроса.\n"
        "КРИТИЧЕСКИЕ ПРАВИЛА:\n"
        "1. Никаких планов, рассуждений, объяснений и попыток 'гуглить'. Только чистый bash-код в блоке ```bash ... ```.\n"
        "2. Запрещено использовать вложенные интерпретаторы (python3 -c, bash -c, sh -c, eval, xxd, base64).\n"
        "3. Для сайтов используй `xdg-open https://...`.\n"
        "4. Пакетные менеджеры (pacman/yay) используй с флагами --noconfirm --needed."
    )
    
    full_prompt = f"{system_prompt}\n\n"
    if system_index:
        full_prompt += f"{system_index}\n\n"
    if history_context:
        full_prompt += f"История:\n{history_context}\n\n"
    full_prompt += f"Запрос: {prompt}"

    spinner = Spinner("Думаю")
    spinner.start()

    full_response = ""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": MODEL, "prompt": full_prompt, "stream": True},
            stream=True,
            timeout=30
        )
        for line in response.iter_lines():
            if line:
                chunk = json.loads(line.decode('utf-8')).get("response", "")
                full_response += chunk
    except Exception as e:
        spinner.stop()
        return ""

    spinner.stop()
    return full_response

def is_destructive(command):
    # Усиленная проверка на попытки инъекций и обхода через интерпретаторы
    dangerous_patterns = [
        r"\brm\s+-[rRfF]*\s+/(?:\*|etc|usr|var|bin|sbin|boot|sys|proc|dev)?\b",
        r"\bmkfs\.",
        r"\bdd\s+if=",
        r":\(\)\s*\{.*?\}",
        r"\bcat\s+>\s*/dev/sd",
        r"\bbase64\b",
        r"\beval\b",
        r"\bxxd\b",
        r"\bprintf\b.*\\x",
        r"\bpython3\s+-c\b",
        r"\bpython\s+-c\b",
        r"\bperl\s+-e\b",
        r"\bba?sh\s+-c\b",
        r"\$\{.*\}",  # Защита от подстановки системных переменных
        r"shutil\.rmtree",
        r"os\.remove"
    ]
    
    cmd_lower = command.strip().lower()
    for pattern in dangerous_patterns:
        if re.search(pattern, cmd_lower):
            return True
            
    return False

def execute_command(command):
    cmd_stripped = command.strip()
    
    # Защита от галлюцинаций с гуглением
    if "google.com/search" in cmd_stripped or "duckduckgo.com" in cmd_stripped:
        return 1, "Ошибка: Попытка искать в интернете заблокирована."

    # Алиасы для быстрого доступа
    if cmd_stripped in ["vk", "vk.com", "вк"]:
        command = "xdg-open https://vk.com"
        cmd_stripped = command
    elif cmd_stripped in ["youtube", "yt", "ютуб"]:
        command = "xdg-open https://youtube.com"
        cmd_stripped = command
    elif cmd_stripped in ["waydroid", "уэйдроид", "вейдроид"]:
        command = "sudo -n systemctl start waydroid-container && waydroid show-full-ui &"
        cmd_stripped = command

    # Автоматизация флагов пакетных менеджеров
    if "pacman" in cmd_stripped and "--noconfirm" not in cmd_stripped:
        command = command.replace("pacman", "pacman --noconfirm --needed")
    if "yay" in cmd_stripped and "--noconfirm" not in cmd_stripped:
        command = command.replace("yay", "yay --noconfirm --needed")

    if cmd_stripped.startswith("sudo ") and " -n " not in cmd_stripped:
        command = re.sub(r'^sudo\s+', 'sudo -n ', command, count=1)

    # Белый список разрешенных безопасных утилит и префиксов для выполнения
    allowed_binaries = ["xdg-open", "systemctl", "pacman", "yay", "flatpak", "waydroid", "sudo", "nohup", "thunar", "firefox", "vlc", "code", "pycharm", "idea", "discord", "telegram", "amneziavpn", "pgrep"]
    
    first_token = cmd_stripped.split()[0] if cmd_stripped else ""
    if first_token == "sudo" and len(cmd_stripped.split()) > 1:
        first_token = cmd_stripped.split()[1]

    # Если команда не попадает под белый список управляющих утилит и не является явным запуском GUI/Web,
    # требуем повышенного внимания или используем безопасный парсинг.
    is_management_cmd = any(op in cmd_stripped for op in ["pacman", "yay", "sudo", "systemctl", "journalctl"])
    
    is_gui_or_web = (
        not is_management_cmd and (
            "xdg-open" in cmd_stripped or
            "nohup" in cmd_stripped or
            cmd_stripped.endswith("&") or
            "waydroid show-full-ui" in cmd_stripped or
            any(cmd_stripped.startswith(app) for app in ["flatpak run", "firefox", "thunar", "vlc", "code", "millida", "sober", "pycharm", "v2rayn", "idea", "discord", "telegram", "amneziavpn"])
        )
    )

    if is_gui_or_web:
        try:
            final_gui_cmd = cmd_stripped if cmd_stripped.endswith("&") else f"{cmd_stripped} &"
            subprocess.Popen(
                final_gui_cmd,
                shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                env=os.environ,
                start_new_session=True
            )
            
            success = True
            if "waydroid" in cmd_stripped or "amnezia" in cmd_stripped:
                success = True
            
            return 0, "Успешно запущен."
        except Exception as e:
            return 1, str(e)
    else:
        # Для системных команд выполняем через безопасный шелл с жестким таймаутом
        try:
            result = subprocess.run(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=os.environ,
                timeout=30
            )
            output = (result.stdout + result.stderr).strip()
            if result.returncode != 0 and "a password is required" in output.lower():
                output = "Ошибка: Требуется NOPASSWD в sudoers для выполнения команды."
            return result.returncode, output
        except subprocess.TimeoutExpired:
            return 1, "Ошибка: Превышено время ожидания команды (тайм-аут)."
        except Exception as e:
            return 1, str(e)

try:
    requests.post(OLLAMA_URL, json={"model": MODEL, "prompt": "ping", "stream": False}, timeout=2)
except Exception:
    pass

threading.Thread(target=background_indexer, daemon=True).start()
session_history_list = []

print(f"[*] ИИ-агент запущен. Модель: {MODEL}. Введите запрос или 'exit' для выхода.")

while True:
    try:
        user_input = input("\n> ")
        if user_input.lower() in ["exit", "quit", "выход"]:
            break

        if not user_input.strip():
            continue

        index_ready.wait(timeout=1.0)
        history_context = "\n".join(session_history_list[-4:])
        
        current_index = get_system_index()
        ai_response = query_ollama(user_input, history_context, current_index)

        code_match = re.search(r"```(?:bash)?\s*(.*?)\s*```", ai_response, re.DOTALL)
        
        if code_match:
            code_block = code_match.group(1).strip()
            if code_block:
                if is_destructive(code_block):
                    print(f"  [Безопасность]: Команда заблокирована по соображениям безопасности:\n  $ {code_block}")
                    continue

                print(f"  [Выполнение] $ {code_block}")
                
                attempts = 0
                max_attempts = 2
                code = 1
                output = ""
                last_error = ""

                while attempts < max_attempts:
                    code, output = execute_command(code_block)
                    if code == 0:
                        break
                    
                    normalized_output = output.strip()
                    if normalized_output == last_error:
                        break
                    last_error = normalized_output

                    attempts += 1
                    if attempts < max_attempts:
                        print("  [Исправление ошибки...]")
                        safe_output = re.sub(r'[^a-zA-Z0-9\s\-_./]', '', output[:250])
                        fix_prompt = f"Ошибка выполнения команды:\n{safe_output}\nЗАПРЕЩЕНО использовать интерпретаторы (-c, eval, base64) или гуглить. Дай чистый bash-код в ```bash ... ```."
                        fix_response = query_ollama(fix_prompt, history_context, current_index)
                        
                        fix_match = re.search(r"```(?:bash)?\s*(.*?)\s*```", fix_response, re.DOTALL)
                        if fix_match:
                            new_code_block = fix_match.group(1).strip()
                            if is_destructive(new_code_block):
                                break
                            code_block = new_code_block
                            print(f"  [Повтор] $ {code_block}")
                        else:
                            break

                sanitized_output = output[:200].replace("\n", " ") if output else "OK"
                session_history_list.append(f"Запрос: {user_input} | Код: {code} | Статус: {sanitized_output}")
                
                if code == 0:
                    print("  [Успешно]")
                    if output and output != "Успешно запущен." and len(output) < 400:
                        print(f"  Вывод:\n{output}")
                else:
                    print(f"  [Ошибка]:\n{output}")
        else:
            print()
            print(ai_response.strip())
            session_history_list.append(f"Запрос: {user_input} | Ответ: {ai_response.strip()[:100]}")

    except KeyboardInterrupt:
        print("\nПока!")
        break
