import sys
import time
import json
import threading
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder:7b"

class Spinner:
    def __init__(self, message="Я думаю"):
        self.message = message
        self.running = False
        self.thread = None

    def spin(self):
        chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        i = 0
        while self.running:
            sys.stdout.write(f"\r  {chars[i]} {self.message}")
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

def print_typewriter(text, delay=0.012):
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()

def query_ollama(prompt):
    system_prompt = (
        "Ты — умный и живой ИИ-ассистент для общения в Arch Linux. "
        "Твоя задача — поддерживать диалог, отвечать на вопросы, давать советы и общаться от первого лица. "
        "Не выполняй никаких системных команд и не пиши bash-код, только чистый текст."
    )
    
    spinner = Spinner("Я думаю")
    spinner.start()

    full_response = ""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": f"{system_prompt}\n\nПользователь: {prompt}",
                "stream": True
            },
            stream=True,
            timeout=60
        )
        for line in response.iter_lines():
            if line:
                chunk = json.loads(line.decode('utf-8')).get("response", "")
                full_response += chunk
    except Exception as e:
        spinner.stop()
        print(f"\nОшибка соединения с Ollama: {e}")
        return ""

    spinner.stop()
    return full_response

# Разогрев
try:
    requests.post(OLLAMA_URL, json={"model": MODEL, "prompt": "ping", "stream": False}, timeout=2)
except Exception:
    pass

while True:
    try:
        user_input = input("\n╭─ Caelestia Chat\n╰─❯ ")
        if user_input.lower() in ["exit", "quit", "выход"]:
            break

        if not user_input.strip():
            continue

        ai_response = query_ollama(user_input)
        print()
        print_typewriter(ai_response.strip())

    except KeyboardInterrupt:
        print("\nПока!")
        break
