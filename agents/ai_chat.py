import subprocess
import ollama

def run_command(cmd):
    print(f"\n💻 Выполняю: {cmd}")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        output = result.stdout + result.stderr
        return output if output else "Команда выполнена (вывода нет)."
    except Exception as e:
        return f"Ошибка: {e}"

def main():
    print("🤖 Чат с ИИ (введите 'exit' для выхода).")
    print("Вы можете просто общаться или просить выполнить команды (например: 'создай файл test.txt').")
    print("-" * 50)

    messages = [
        {
            'role': 'system',
            'content': '''Ты — умный ассистент в Linux. 
Если пользователь просит выполнить системную команду (создать файл, посмотреть дату, установить пакет), 
ты ДОЛЖЕН вернуть её в формате JSON: {"tool": "bash", "command": "твоя_команда"}.
Если пользователь просто общается, отвечай обычным текстом.'''
        }
    ]

    while True:
        user_input = input("\nВы: ")
        if user_input.lower() in ['exit', 'quit', 'выход']:
            break

        messages.append({'role': 'user', 'content': user_input})

        try:
            response = ollama.chat(model='granite4.1:8b', messages=messages)
            reply = response['message']['content']
            
            # Проверяем, хочет ли модель выполнить команду
            if '{"tool": "bash"' in reply or '"command":' in reply:
                try:
                    import json
                    # Вытаскиваем JSON из ответа
                    start = reply.find('{')
                    end = reply.rfind('}') + 1
                    data = json.loads(reply[start:end])
                    cmd = data.get('command')
                    
                    if cmd:
                        confirm = input(f"💻 Предлагаю выполнить: {cmd}\nВыполнить? (y/n): ")
                        if confirm.lower() == 'y':
                            output = run_command(cmd)
                            print(f"Результат:\n{output}")
                            # Добавляем результат в историю, чтобы ИИ знал, что произошло
                            messages.append({'role': 'assistant', 'content': reply})
                            messages.append({'role': 'user', 'content': f"Результат выполнения: {output}"})
                        else:
                            print("❌ Отменено.")
                            messages.append({'role': 'assistant', 'content': reply})
                except Exception as e:
                    print(f"🤖 {reply}")
                    messages.append({'role': 'assistant', 'content': reply})
            else:
                print(f"🤖 {reply}")
                messages.append({'role': 'assistant', 'content': reply})

        except Exception as e:
            print(f"❌ Ошибка связи с Ollama: {e}")

if __name__ == "__main__":
    main()
