import json
import os
import re
from dotenv import load_dotenv
from groq import Groq

load_dotenv()


def generate_trip_plan(origin, destination, date, flight_data):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return {
            "flights": {"cheap": [], "medium": [], "expensive": []},
            "places": ["Не налаштовано ключ API мовної моделі"],
            "tip": "Перевірте наявність GROQ_API_KEY у файлі .env.",
        }

    client = Groq(api_key=api_key)

    prompt = f"""
    Ти ШІ-помічник для планування подорожей. Склади маршрут.
    Звідки: {origin}
    Куди: {destination}
    Дати: {date}
    Дані про реальні рейси від API: {flight_data}

    ВАЖЛИВО: Відповідь ТІЛЬКИ у форматі JSON без жодного іншого тексту.

    ПРАВИЛА ДЛЯ РЕЙСІВ (СУВОРО):
    1. РОЗПОДІЛИ отримані рейси між 'cheap', 'medium' та 'expensive' рівномірно.
    2. ОБМЕЖЕННЯ: У кожній категорії має бути РІВНО 2 рядки (один "✈️ Туди:" і один "✈️ Назад:"). НЕ БІЛЬШЕ! Ніколи не роби довгих списків з 5-10 рейсів в одній колонці.
    3. Якщо API повернув мало рейсів, краще залиш 'expensive' порожнім ([]), але не переповнюй 'medium'.
    4. НІКОЛИ не дублюй рейси.

    СТРУКТУРА JSON:
    {{
        "flights": {{
            "cheap": ["✈️ Туди: [Дані API з ціною]", "✈️ Назад: [Дані API з ціною]"],
            "medium": ["✈️ Туди: [Дані API з ціною]", "✈️ Назад: [Дані API з ціною]"],
            "expensive": ["✈️ Туди: [Дані API з ціною]", "✈️ Назад: [Дані API з ціною]"]
        }},
        "places": ["[Локація 1]", "[Локація 2]"],
        "tip": "[Порада]"
    }}
    """

    try:
        chat_completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="qwen/qwen3.8-27b",
            temperature=0.3,
            response_format={"type": "json_object"},
        )
        response_text = chat_completion.choices[0].message.content.strip()
        return json.loads(response_text)
    except Exception as e:
        print(f"Помилка сервера Groq: {e}")
        return {
            "flights": {"cheap": [], "medium": [], "expensive": []},
            "places": ["Помилка генерації"],
            "tip": "Спробуйте ще раз.",
        }


def calculate_min_budget(cheap_flights):
    total = 0.0
    found = 0
    for item in cheap_flights or []:
        match = re.search(r"(\d+(?:[.,]\d+)?)\s*€", str(item))
        if match:
            total += float(match.group(1).replace(",", "."))
            found += 1
    if found > 0:
        return f"{int(total) if total.is_integer() else round(total, 2)}€"
    return None


def normalize_flights_data(flights_data):
    if isinstance(flights_data, dict):
        return {
            "cheap": flights_data.get("cheap", []) or [],
            "medium": flights_data.get("medium", []) or [],
            "expensive": flights_data.get("expensive", []) or [],
        }
    if isinstance(flights_data, list):
        return {"cheap": flights_data, "medium": [], "expensive": []}
    return {"cheap": [], "medium": [], "expensive": []}


def ensure_default_checklist(plan_data):
    if "checklist" not in plan_data or not isinstance(plan_data["checklist"], list):
        plan_data["checklist"] = [
            {"item": "Закордонний паспорт та страховка", "done": False},
            {"item": "Квитки та бронювання житла (офлайн)", "done": False},
            {"item": "Зарядний пристрій та павербанк", "done": False},
            {"item": "Зручне взуття для прогулянок", "done": False},
            {"item": "Базова аптечка та банківська картка", "done": False},
        ]
        return True
    return False


def parse_plan_data(plan_data_str):
    try:
        data = json.loads(plan_data_str)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def serialize_plan_data(plan_data):
    return json.dumps(plan_data, ensure_ascii=False)


def format_trip_for_export(origin, dest, dates, plan_data, min_budget):
    lines = [
        "==========================================",
        f"МАРШРУТ ПОДОРОЖІ: {origin.upper()} -> {dest.upper()}",
        f"Дати: {dates}",
    ]
    if min_budget:
        lines.append(f"Мінімальний бюджет перельоту: від {min_budget}")
    lines.append("==========================================\n")

    flights = normalize_flights_data(plan_data.get("flights", {}))
    lines.append("ВАРІАНТИ АВІАПЕРЕЛЬОТІВ:")
    for label, key in [("Дешеві", "cheap"), ("Середні", "medium"), ("Дорогі", "expensive")]:
        items = flights.get(key, [])
        if items:
            lines.append(f"\n  {label}:")
            for f in items:
                lines.append(f"   - {f}")

    places = plan_data.get("places", []) or []
    if places:
        lines.append("\nОБОВ'ЯЗКОВО ВІДВІДАТИ:")
        for idx, p in enumerate(places, 1):
            lines.append(f"  {idx}. {p}")

    tip = plan_data.get("tip", "")
    if tip:
        lines.append(f"\nКОРИСНА ПОРАДА:\n  {tip}")

    checklist = plan_data.get("checklist", []) or []
    if checklist:
        lines.append("\nЧЕК-ЛИСТ РЕЧЕЙ:")
        for item in checklist:
            mark = "[x]" if item.get("done") else "[ ]"
            lines.append(f"  {mark} {item.get('item')}")

    lines.append("\n------------------------------------------")
    lines.append("Згенеровано у додатку EasyTraveling")
    return "\n".join(lines)