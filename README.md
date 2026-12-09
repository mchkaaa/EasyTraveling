# ✈️ EasyTraveling

> Кросплатформний сервіс інтелектуального планування подорожей на Python та Flet із пошуком авіарейсів через SerpAPI, генерацією маршрутів за допомогою Groq LLM та локальною базою даних SQLite.

---

## 👤 Автор

- **ПІБ**: Долошецька Соломія Миколаївна
- **Група**: ФЕІ-36
- **Керівник**: Парубочий В. О., асистент
- **Дата виконання**: 09.12.2026

---

## 📌 Загальна інформація

- **Тип проєкту**: Кросплатформний застосунок (Desktop / Web)
- **Мова програмування**: Python (3.10+)
- **Фреймворки / Бібліотеки**: Flet, SQLite (`sqlite3`), Groq SDK, Requests, Werkzeug, python-dotenv

---

## 🧠 Опис функціоналу

- 🔐 Реєстрація та авторизація користувачів із підтвердженням email та хешуванням паролів (Werkzeug)
- 👤 Перегляд і редагування профілю користувача (зміна імені та фотографії профілю)
- ✈️ Пошук і сортування авіаперельотів за напрямком і датами через Travelpayouts Autocomplete та SerpAPI (Google Flights)
- 🤖 Генерація структурованого плану подорожі через Groq (`qwen/qwen3.8-27b`): категорії рейсів (`cheap`, `medium`, `expensive`), рекомендовані локації та практична порада
- 🌤️ Отримання поточної погоди (Open-Meteo), фотографії міста (MediaWiki / резервне джерело) та курсів валют НБУ з конвертером бюджету
- 💾 Збереження маршрутів у локальній базі `travel.db` (`users`, `saved_trips`), інтерактивний чек-лист речей, перехід у Google Maps та експорт маршруту у `.txt`

---

## 🧱 Опис основних класів / файлів

| Клас / Файл | Призначення |
|-------------|-------------|
| `main.py` | Точка входу застосунку (`main`), ініціалізація БД та маршрутизація сторінок (`route_change`) |
| `services/database.py` | Ініціалізація локальної бази `travel.db` та CRUD-операції з користувачами і збереженими поїздками |
| `services/api_service.py` | Перевірка міст (Open-Meteo), пошук кодів аеропортів (Travelpayouts) та авіарейсів (SerpAPI) |
| `services/trip_manager.py` | Генерація структурованого плану подорожі через Groq LLM, чек-лист та форматування експорту в `.txt` |
| `services/external_widgets_service.py` | Отримання поточної погоди, фотографії міста, курсів валют НБУ та розрахунок мінімального бюджету |
| `services/email_service.py` | Генерація та надсилання шестизначного коду підтвердження реєстрації на email через SMTP |
| `views/login_view.py` | Екран авторизації користувача |
| `views/register_view.py` | Екран реєстрації нового користувача з підтвердженням електронної пошти |
| `views/planner_view.py` | Головна сторінка планування подорожей (`on_generate_click`) та бічна панель із курсами валют |
| `views/planner_widgets.py` | UI-компоненти та картки для відображення результатів згенерованого маршруту |
| `views/trips_view.py` | Сторінка перегляду збережених подорожей, чек-листа речей, експорту та видалення маршрутів |
| `views/profile_dialog.py` | Діалогове вікно перегляду й редагування профілю користувача (зміна імені та аватара) |

---

## ▶️ Як запустити проєкт "з нуля"

### 1. Встановлення інструментів

- Python 3.10+ та `pip`
- Доступ до мережі Інтернет та ключі API зовнішніх сервісів

### 2. Клонування репозиторію

    git clone [https://github.com/mchkaaa/EasyTraveling.git](https://github.com/mchkaaa/EasyTraveling.git)
    cd EasyTraveling

### 3. Встановлення залежностей

    python -m venv .venv
    # Windows:
    .venv\Scripts\activate
    # Linux / macOS:
    source .venv/bin/activate

    pip install -r requirements.txt

### 4. Створення `.env` файлу

У кореневій папці проєкту створіть файл `.env` (не додавайте реальні ключі у репозиторій):

    GROQ_API_KEY=your_groq_api_key
    SERPAPI_KEY=your_serpapi_key
    EMAIL_SENDER=your_email@example.com
    EMAIL_PASSWORD=your_email_password

### 5. Запуск

    # Настільний режим
    python main.py

    # Вебрежим
    python -m flet.cli run --web main.py

---

## 🖱️ Інструкція для користувача

1. **Вхід та реєстрація**:
   - Увійдіть за допомогою email та пароля або створіть новий акаунт і підтвердьте його шестизначним кодом з пошти.

2. **Планування подорожі на головній сторінці**:
   - Вкажіть місто відправлення, місто призначення та дати вильоту й повернення.
   - Натисніть **«Згенерувати тур»** — застосунок перевірить міста, знайде квитки, підтягне погоду, фото та сформує маршрут через Groq.
   - Скористайтеся бічною панеллю для перегляду курсів валют НБУ, конвертера бюджету та останніх маршрутів.

3. **Збережені маршрути та профіль**:
   - Відкривайте збережені поїздки, відмічайте пункти в чек-листі речей, переходьте до локацій у Google Maps, експортуйте маршрут у `.txt` або видаляйте непотрібні записи.
   - У меню профілю можна змінити ім’я та аватар.

---

## 📷 Приклади / скриншоти

- **Вхід у систему:**
  ![Екран входу](screenshots/01-login.jpg)

- **Реєстрація нового користувача:**
  ![Екран реєстрації](screenshots/01-register.jpg)

- **Головна сторінка планування:**
  ![Головна сторінка планування з курсами валют НБУ](screenshots/02-planner-main.jpg)

- **Результат генерації маршруту:**
  ![Результат генерації маршруту](screenshots/03-trip-result.jpg)

- **Збережені маршрути та чек-лист:**
  ![Збережена подорож із чек-листом](screenshots/04-saved-trips-checklist.jpg)

- **Редагування профілю:**
  ![Вікно редагування профілю](screenshots/05-profile-edit.jpg)

---

## 🧪 Проблеми і рішення

| Проблема | Рішення |
|----------|---------|
| Помилка при роботі з SQLite (`Cannot operate on a closed database`) | Відкривати та закривати з’єднання коректно всередині блоків `try ... finally` для кожної операції |
| Не знайдено рейси або помилка API | Перевірити наявність інтернету, коректність дат і валідність `SERPAPI_KEY` / `GROQ_API_KEY` у `.env` |
| Місто не розпізнано під час пошуку | Перевірити написання назви міста та коректність відповіді геокодингу Open-Meteo / Travelpayouts |

---

## 🧾 Використані джерела / література

- Документація фреймворку Flet ([https://flet.dev/docs/](https://flet.dev/docs/))
- Документація SQLite та модуля `sqlite3` ([https://www.sqlite.org/about.html](https://www.sqlite.org/about.html), [https://docs.python.org/3/library/sqlite3.html](https://docs.python.org/3/library/sqlite3.html))
- SerpAPI Google Flights API ([https://serpapi.com/google-flights-api](https://serpapi.com/google-flights-api))
- Travelpayouts Autocomplete API ([https://support.travelpayouts.com/hc/en-us/articles/203956153-API-for-mobile-apps](https://support.travelpayouts.com/hc/en-us/articles/203956153-API-for-mobile-apps))
- Groq API та документація моделі Qwen 3.8 27B ([https://console.groq.com/docs/](https://console.groq.com/docs/))
- Open-Meteo Geocoding та Weather Forecast API ([https://open-meteo.com/](https://open-meteo.com/))
- Офіційний API курсів валют НБУ ([https://bank.gov.ua/](https://bank.gov.ua/))