import os
import sys
import json
import requests

if getattr(sys, 'frozen', False):
    ca_path = os.path.join(sys._MEIPASS, 'cacert.pem')
    if os.path.exists(ca_path):
        os.environ['REQUESTS_CA_BUNDLE'] = ca_path

AI_ENDPOINT = "https://gen.pollinations.ai/v1/chat/completions"
AI_MODEL = "openai"

AI_API_KEY = os.environ.get("POLLINATIONS_API_KEY", "").strip()


def _local_advice(tasks):
    high = [t for t in tasks if t.priority == 'high']
    medium = [t for t in tasks if t.priority == 'medium']
    low = [t for t in tasks if t.priority == 'low']

    if high:
        top = high[0]
        return (
            f"AfganistanGPT рекомендует начать с задачи «{top.title}» "
            f"(высокий приоритет). В работе всего {len(tasks)} задач: "
            f"высокий приоритет — {len(high)}, средний — {len(medium)}, низкий — {len(low)}. "
            f"Сначала закройте задачи с приоритетом HIGH, затем переходите к остальным."
        )
    if medium:
        top = medium[0]
        return (
            f"Критических задач нет. Рекомендуется сфокусироваться на «{top.title}» "
            f"(средний приоритет). Всего в работе {len(tasks)} задач, "
            f"из них низкоприоритетных — {len(low)}. Их можно выполнить позже."
        )
    if low:
        top = low[0]
        return (
            f"В работе только задачи с низким приоритетом ({len(low)} шт.), "
            f"например «{top.title}». Критических срочных задач нет — "
            f"можно двигаться в спокойном темпе."
        )
    return "Нет задач в работе. Добавьте задачи в колонку In Progress."


def _ask_llm(prompt):
    try:
        from freeaipi import FreeAIClient
        with FreeAIClient() as client:
            reply = client.chat(prompt)
            content = getattr(reply, 'content', None) or str(reply)
            if content and content.strip():
                return content.strip()
    except Exception:
        pass

    if AI_API_KEY and AI_API_KEY.isascii():
        try:
            payload = {
                "model": AI_MODEL,
                "messages": [
                    {"role": "system", "content": "Ты — AfganistanGPT, краткий и полезный ассистент."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.5
            }
            headers = {
                "Content-Type": "application/json; charset=utf-8",
                "Authorization": f"Bearer {AI_API_KEY}"
            }
            json_data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            response = requests.post(
                AI_ENDPOINT,
                data=json_data,
                headers=headers,
                timeout=20,
                verify=False
            )
            response.raise_for_status()
            response.encoding = 'utf-8'
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()
        except Exception:
            pass

    return None


def get_ai_advice(tasks):
    if not tasks:
        return "Нет задач в работе. Добавьте задачи в колонку In Progress."

    task_lines = []
    for t in tasks:
        desc = t.description or "без описания"
        task_lines.append(f"- {t.title} ({desc}), приоритет: {t.priority}")

    prompt = (
        "Ты — AfganistanGPT, помощник по управлению проектами. "
        "Проанализируй список задач в работе и дай краткий совет, "
        "с какой задачи начать и почему. Ответь на русском, 2–3 предложения.\n\n"
        "Задачи:\n" + "\n".join(task_lines)
    )

    try:
        llm_answer = _ask_llm(prompt)
        if llm_answer:
            return llm_answer
    except Exception:
        pass

    return _local_advice(tasks)