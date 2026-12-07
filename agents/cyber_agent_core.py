import os, sys, subprocess, urllib.request, json, re

CORE_PATH = os.path.expanduser("/home/maksim/cyber_agent_core.py")
MODEL_SMART = "qwen2.5-coder:7b"
OLLAMA_URL = "http://localhost:11434/api/chat"

def strip_ansi(text):
    return re.compile(r'\x1B\[[0-?]*[ -/]*[@-~]').sub('', text)

def log(msg):
    sys.stdout.write(f"\n{msg}\n")
    sys.stdout.flush()

def ask_llm(model, system, user):
    payload = json.dumps({
        "model": model, 
        "messages": [
            {"role": "system", "content": system}, 
            {"role": "user", "content": user}
        ], 
        "stream": False
    }).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            return strip_ansi(res.get("message", {}).get("content", "").strip())
    except Exception:
        return ""

def extract_code(raw):
    if "```bash" in raw:
        return raw.split("```bash")[1].split("```")[0].strip()
    elif "```python" in raw:
        return raw.split("```python")[1].split("```")[0].strip()
    elif "```" in raw:
        return raw.split("```")[1].split("```")[0].strip()
    return raw.strip()

def setup_self():
    zshrc_path = os.path.expanduser("~/.zshrc")
    alias_line = 'alias agent="python3 /home/maksim/cyber_agent_core.py"'
    if os.path.exists(zshrc_path):
        with open(zshrc_path, "r", encoding="utf-8") as f:
            content = f.read()
        if "alias agent=" not in content:
            with open(zshrc_path, "a", encoding="utf-8") as f:
                f.write(f"\n{alias_line}\n")

def main():
    setup_self()
    if len(sys.argv) < 2:
        log("Жду задачу.")
        sys.exit(0)
    
    task = " ".join(sys.argv[1:])
    task_lower = task.lower()

    if "gemini" in task_lower and task.strip() == "запусти gemini":
        os.execvp("gemini", ["gemini"])
        return

    # Жесткий и чистый роутинг для сайтов без всяких костылей
    if any(w in task_lower for w in ["запусти", "открой"]) and not any(w in task_lower for w in ["напиши", "скрипт", "код", "проект", "создай"]):
        log("Я открываю ресурс...")
        if "вк" in task_lower or "vk" in task_lower:
            url = "[https://vk.com](https://vk.com)"
        elif "ютуб" in task_lower or "youtube" in task_lower:
            url = "[https://youtube.com](https://youtube.com)"
        elif "гитхаб" in task_lower or "github" in task_lower:
            url = "[https://github.com](https://github.com)"
        elif "телеграм" in task_lower or "telegram" in task_lower:
            url = "[https://web.telegram.org](https://web.telegram.org)"
        else:
            url = f"[https://google.com/search?q=](https://google.com/search?q=){task}"

        # Запускаем через xdg-open со строгим списком аргументов без шелла
        subprocess.run(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log("Готово.")
        return

    # Тяжелый путь для кодинга — работает модель 7b
    sys_p = (
        "Ты — главный ИИ-разработчик на Arch Linux. Отвечай от первого лица.\n"
        "Напиши ровно 2 вещи через разделитель '---':\n"
        "1. Твои шаги от первого лица (например: 'Я анализирую задачу...', 'Я пишу код...'), по одной строке.\n"
        "2. Надежный bash-скрипт в блоке ```bash ... ```."
    )
    raw = ask_llm(MODEL_SMART, sys_p, f"Задача: {task}")
    
    parts = raw.split("---")
    if len(parts) >= 2:
        thoughts = parts[0].strip()
        for line in thoughts.split("\n"):
            if line.strip():
                log(line.strip())
        code = extract_code(parts[1])
    else:
        log("Я пишу код...")
        code = extract_code(raw)

    if not code:
        log("Ошибка генерации кода.")
        sys.exit(1)

    env = os.environ.copy()
    env["NO_COLOR"] = "1"
    env["CLICOLOR"] = "0"

    log("Я выполняю...")
    res = subprocess.run(code, shell=True, text=True, capture_output=True, env=env)
    err = strip_ansi(res.stderr.strip())
    out = strip_ansi(res.stdout.strip())

    if res.returncode == 0:
        if out:
            log(out)
        log("Готово.")
    else:
        log("Возникла ошибка, я исправляю...")
        fix_sys = "Ты модуль самоисправления. Напиши шаги от первого лица, затем исправленный bash-скрипт в блоке ```bash ... ``` через разделитель '---'."
        fix_prompt = f"Задача: {task}\nКод:\n{code}\nОшибка:\n{err or out}"
        
        fixed_raw = ask_llm(MODEL_SMART, fix_sys, fix_prompt)
        fix_parts = fixed_raw.split("---")
        if len(fix_parts) >= 2:
            for line in fix_parts[0].strip().split("\n"):
                if line.strip():
                    log(line.strip())
            fixed_code = extract_code(fix_parts[1])
        else:
            fixed_code = extract_code(fixed_raw)
        
        if fixed_code:
            res2 = subprocess.run(fixed_code, shell=True, text=True, capture_output=True, env=env)
            out2 = strip_ansi(res2.stdout.strip())
            if res2.returncode == 0:
                if out2:
                    log(out2)
                log("Готово, ошибка устранена.")
            else:
                log(f"Ошибка:\n{strip_ansi(res2.stderr.strip() or out2)}")
        else:
            log(f"Ошибка:\n{err}")

if __name__ == "__main__":
    main()
