import re
import urllib.parse
import requests


def get_city_image_url(city_name):
    """Отримує фото міста через безкоштовний Wikipedia API."""
    try:
        headers = {"User-Agent": "EasyTravelingApp/1.0"}
        for lang in ["en", "uk"]:
            url = (
                f"https://{lang}.wikipedia.org/w/api.php?"
                f"action=query&titles={urllib.parse.quote(city_name)}&prop=pageimages"
                f"&format=json&pithumbsize=900&redirects=1"
            )
            res = requests.get(url, headers=headers, timeout=4).json()
            pages = res.get("query", {}).get("pages", {})
            for page_data in pages.values():
                thumb = page_data.get("thumbnail", {}).get("source")
                if thumb:
                    return thumb
    except Exception:
        pass
    return "https://images.unsplash.com/photo-1436491865332-7a61a109cc05?w=1000&q=80"


def get_city_weather(city_name):
    """Отримує поточну температуру міста через Open-Meteo API."""
    try:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(city_name)}&count=1&language=uk&format=json"
        geo_res = requests.get(geo_url, timeout=4).json()
        if not geo_res.get("results"):
            return None
        lat = geo_res["results"][0]["latitude"]
        lon = geo_res["results"][0]["longitude"]

        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,weather_code"
        w_res = requests.get(weather_url, timeout=4).json()
        temp = w_res.get("current", {}).get("temperature_2m")
        code = w_res.get("current", {}).get("weather_code", 0)

        if code == 0:
            desc = "☀️ Ясно"
        elif code in [1, 2, 3]:
            desc = "⛅ Хмарно"
        elif code in [45, 48]:
            desc = "🌫 Туман"
        elif code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:
            desc = "🌧 Дощ"
        elif code in [71, 73, 75, 77, 85, 86]:
            desc = "❄️ Сніг"
        else:
            desc = "🌤 Мінливо"

        return f"{desc}, {round(temp)}°C" if temp is not None else None
    except Exception:
        return None


def get_nbu_rates():
    """Отримує актуальний курс EUR та USD від НБУ."""
    rates = {"EUR": 44.5, "USD": 41.2}
    try:
        res = requests.get("https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json", timeout=3).json()
        for item in res:
            if item.get("cc") == "EUR":
                rates["EUR"] = round(float(item["rate"]), 2)
            elif item.get("cc") == "USD":
                rates["USD"] = round(float(item["rate"]), 2)
    except Exception:
        pass
    return rates


def calculate_min_budget(cheap_flights):
    """Рахує суму найдешевших квитків туди й назад."""
    total = 0
    found = 0
    for item in cheap_flights:
        match = re.search(r'(\d+(?:[.,]\d+)?)\s*€', str(item))
        if match:
            total += float(match.group(1).replace(",", "."))
            found += 1
    if found > 0:
        return f"{int(total) if total.is_integer() else round(total, 2)}€"
    return None