лimport subprocess
import sys
import ollama

def ask_ai(prompt):
    try:
        response = ollama.chat(model='granite4.1:8b', messages=[
            {
                'role': 'system', 
                'content': '''Ты — умный помощник в терминале Linux. 
Если пользователь просит что-то СДЕЛАТЬ в системе (создать файл, посмотреть дату, установить программу) — верни ТОЛЬКО команду bash, без объяснений и markdown.
Если пользователь просто РАЗГОВАРИВАЕТ (здоровается, спрашивает "как дела", просит рассказать шутку) — верни обычный текстовый ответ.'''
            },
            {'role': 'user', 'content': prompt}
        ])
        return response['message']['content'].strip()
    except Exception as e:
        return f"ERROR: {e}"

def main():
    if len(sys.argv) < 2:
        print("Использование: ai 'твой запрос'")
        return
    
    prompt = ' '.join(sys.argv[1:])
    
    # Убираем кавычки, если они попали в аргументы
    if prompt.startswith('"') and prompt.endswith('"'):
        prompt = prompt[1:-1]

    result = ask_ai(prompt)
    
    if result.startswith("ERROR:"):
        print(f"❌ Ошибка: {result}")
        return

    # Простая эвристика: если ответ похож на команду (короткий, без пробелов в начале)
    # или содержит типичные команды, предлагаем выполнить.
    command_keywords = ['ls', 'cd', 'mkdir', 'touch', 'echo', 'cat', 'grep', 'find', 'sudo', 'pacman', 'date', 'pwd', 'df', 'free', 'htop']
    is_command = any(result.startswith(kw) for kw in command_keywords) or (len(result.split()) < 5 and not result.endswith('.'))

    if is_command:
        print(f"💻 Предлагаю выполнить: {result}")
        confirm = input("Выполнить? (y/n): ")
        if confirm.lower() == 'y':
            print("🚀 Выполняю...")
            subprocess.run(result, shell=True)
        else:
            print("❌ Отменено.")
    else:
        # Если это не команда, а просто текст — выводим его
        print(f"🤖 {result}")

if __name__ == "__main__":
    main()
