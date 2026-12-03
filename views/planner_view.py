import json
import sqlite3
import flet as ft

from services.api_service import check_city_exists, search_flights
from services.external_widgets_service import get_city_image_url, get_city_weather
from views.planner_widgets import (
    build_presets_block,
    build_right_sidebar,
    build_trip_result_controls,
)
from views.profile_dialog import create_profile_controller
from services.trip_manager import generate_trip_plan


def get_planner_view(page: ft.Page):
    user_id = page.client_storage.get("user_id")
    show_profile = create_profile_controller(page, user_id)

    # --- Підтвердження виходу ---
    def close_dialog(e):
        confirm_dialog.open = False
        page.update()

    def do_logout(e):
        confirm_dialog.open = False
        page.client_storage.remove("user_id")
        page.go("/login")

    confirm_dialog = ft.AlertDialog(
        title=ft.Text("Підтвердження"),
        content=ft.Text("Ви дійсно хочете вийти з акаунту?"),
        actions=[
            ft.TextButton("Скасувати", on_click=close_dialog),
            ft.TextButton("Вийти", on_click=do_logout, style=ft.ButtonStyle(color=ft.colors.RED)),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )

    def logout_click(e):
        page.dialog = confirm_dialog
        confirm_dialog.open = True
        page.update()

    def go_to_trips(e):
        page.go("/trips")

    # --- Календар ---
    def change_start_date(e):
        if start_picker.value:
            start_btn.text = f"З: {start_picker.value.strftime('%d.%m.%Y')}"
            page.update()

    def change_end_date(e):
        if end_picker.value:
            end_btn.text = f"По: {end_picker.value.strftime('%d.%m.%Y')}"
            page.update()

    start_picker = ft.DatePicker(on_change=change_start_date)
    end_picker = ft.DatePicker(on_change=change_end_date)
    page.overlay.extend([start_picker, end_picker])

    # --- Поля пошуку ---
    origin_field = ft.TextField(
        label="Звідки",
        width=200,
        border_radius=12,
        bgcolor=ft.colors.with_opacity(0.65, ft.colors.BLACK),
        prefix_icon=ft.icons.FLIGHT_TAKEOFF
    )
    destination_field = ft.TextField(
        label="Куди",
        width=200,
        border_radius=12,
        bgcolor=ft.colors.with_opacity(0.65, ft.colors.BLACK),
        prefix_icon=ft.icons.FLIGHT_LAND
    )

    def swap_cities(e):
        origin_field.value, destination_field.value = destination_field.value, origin_field.value
        page.update()

    swap_btn = ft.IconButton(
        icon=ft.icons.SWAP_HORIZ,
        tooltip="Поміняти міста місцями",
        icon_color=ft.colors.BLUE_300,
        bgcolor=ft.colors.with_opacity(0.5, ft.colors.BLACK),
        on_click=swap_cities
    )

    start_btn = ft.ElevatedButton(
        "Дата вильоту",
        icon=ft.icons.CALENDAR_MONTH,
        width=200,
        height=44,
        style=ft.ButtonStyle(bgcolor=ft.colors.with_opacity(0.75, ft.colors.BLUE_GREY_900)),
        on_click=lambda e: start_picker.pick_date()
    )
    end_btn = ft.ElevatedButton(
        "Дата повернення",
        icon=ft.icons.CALENDAR_MONTH,
        width=200,
        height=44,
        style=ft.ButtonStyle(bgcolor=ft.colors.with_opacity(0.75, ft.colors.BLUE_GREY_900)),
        on_click=lambda e: end_picker.pick_date()
    )

    results_container = ft.Column(spacing=16)

    def select_preset(orig, dest):
        origin_field.value = orig
        destination_field.value = dest
        page.snack_bar = ft.SnackBar(
            ft.Text(f"Обрано маршрут {orig} ➔ {dest}. Тепер оберіть дати!", color=ft.colors.WHITE),
            bgcolor=ft.colors.BLUE_700
        )
        page.snack_bar.open = True
        page.update()

    results_container.controls.append(build_presets_block(select_preset))
    right_sidebar, refresh_recent_sidebar = build_right_sidebar(page, user_id, go_to_trips)

    # --- Генерація туру ---
    def on_generate_click(e):
        btn = e.control

        if not origin_field.value or not destination_field.value or start_btn.text == "Дата вильоту" or end_btn.text == "Дата повернення":
            page.snack_bar = ft.SnackBar(ft.Text("Помилка: Заповніть всі поля та оберіть дати!", color=ft.colors.WHITE), bgcolor=ft.colors.RED)
            page.snack_bar.open = True
            page.update()
            return

        if len(origin_field.value) < 2 or len(destination_field.value) < 2:
            page.snack_bar = ft.SnackBar(ft.Text("Помилка: Назва міста має містити хоча б 2 літери!", color=ft.colors.WHITE), bgcolor=ft.colors.RED)
            page.snack_bar.open = True
            page.update()
            return

        btn.disabled = True
        btn.text = "Перевірка міст..."
        btn.update()

        real_origin = check_city_exists(origin_field.value)
        if not real_origin:
            page.snack_bar = ft.SnackBar(ft.Text(f"Місто '{origin_field.value}' не знайдено!", color=ft.colors.WHITE), bgcolor=ft.colors.RED)
            page.snack_bar.open = True
            btn.disabled = False
            btn.text = "Згенерувати тур"
            btn.update()
            page.update()
            return
        origin_field.value = real_origin

        real_dest = check_city_exists(destination_field.value)
        if not real_dest:
            page.snack_bar = ft.SnackBar(ft.Text(f"Місто '{destination_field.value}' не знайдено!", color=ft.colors.WHITE), bgcolor=ft.colors.RED)
            page.snack_bar.open = True
            btn.disabled = False
            btn.text = "Згенерувати тур"
            btn.update()
            page.update()
            return
        destination_field.value = real_dest
        page.update()

        results_container.controls.clear()
        results_container.controls.append(
            ft.Container(
                padding=30,
                content=ft.Row([
                    ft.ProgressRing(width=22, height=22, stroke_width=2),
                    ft.Text("Шукаємо найкращі авіаквитки, фото міста та погоду...", color=ft.colors.BLUE_300)
                ], alignment=ft.MainAxisAlignment.CENTER)
            )
        )
        page.update()

        flight_data = search_flights(
            origin=origin_field.value,
            destination=destination_field.value,
            date=f"{start_btn.text} — {end_btn.text}"
        )

                # Перевірка помилок під час пошуку авіаквитків
        if flight_data.startswith("ПОМИЛКА:"):
            results_container.controls.clear()
            results_container.controls.append(
                ft.Text(
                    flight_data,
                    color=ft.colors.RED,
                    size=16
                )
            )

            btn.disabled = False
            btn.text = "Згенерувати тур"
            btn.update()
            page.update()
            return
        
        weather_info = get_city_weather(destination_field.value)
        city_photo = get_city_image_url(destination_field.value)

        results_container.controls.clear()
        results_container.controls.append(
            ft.Container(
                padding=30,
                content=ft.Row([
                    ft.ProgressRing(width=22, height=22, stroke_width=2, color=ft.colors.ORANGE),
                    ft.Text("Квитки знайдено! Groq формує персональний план подорожі...", color=ft.colors.ORANGE_300)
                ], alignment=ft.MainAxisAlignment.CENTER)
            )
        )
        btn.text = "AI працює..."
        btn.update()
        page.update()

        ai_plan = generate_trip_plan(
            origin=origin_field.value,
            destination=destination_field.value,
            date=f"{start_btn.text} — {end_btn.text}",
            flight_data=flight_data
        )

        results_container.controls.clear()

        if isinstance(ai_plan, dict):
            results_container.controls.extend(
                build_trip_result_controls(
                    origin=origin_field.value,
                    destination=destination_field.value,
                    ai_plan=ai_plan,
                    weather_info=weather_info,
                    city_photo=city_photo
                )
            )

            # Автоматичне збереження в БД
            try:
                conn = sqlite3.connect("travel.db")
                cursor = conn.cursor()
                cursor.execute('''CREATE TABLE IF NOT EXISTS saved_trips (
                                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                                    user_id INTEGER,
                                    origin TEXT,
                                    destination TEXT,
                                    dates TEXT,
                                    plan_data TEXT
                                )''')
                plan_str = json.dumps(ai_plan, ensure_ascii=False)
                cursor.execute(
                    '''INSERT INTO saved_trips (user_id, origin, destination, dates, plan_data)
                       VALUES (?, ?, ?, ?, ?)''',
                    (user_id, origin_field.value, destination_field.value, f"{start_btn.text} — {end_btn.text}", plan_str)
                )
                conn.commit()
                conn.close()

                refresh_recent_sidebar()
                page.snack_bar = ft.SnackBar(ft.Text("✅ Маршрут успішно збережено в профіль!", color=ft.colors.WHITE), bgcolor=ft.colors.GREEN)
                page.snack_bar.open = True
            except Exception as ex:
                print(f"Помилка збереження в БД: {ex}")
        else:
            results_container.controls.append(ft.Text("Не вдалося згенерувати план.", color=ft.colors.RED))

        btn.disabled = False
        btn.text = "Згенерувати тур"
        btn.update()
        page.update()

    generate_btn = ft.ElevatedButton(
        text="Згенерувати тур",
        icon=ft.icons.AUTO_AWESOME,
        on_click=on_generate_click,
        bgcolor=ft.colors.BLUE,
        color=ft.colors.WHITE,
        height=46,
        width=220
    )

    hero_banner = ft.Container(
        border_radius=20,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        content=ft.Stack(
            controls=[
                ft.Image(
                    src="https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=1400&q=80",
                    width=1600,
                    height=260,
                    fit=ft.ImageFit.COVER
                ),
                ft.Container(
                    height=260,
                    gradient=ft.LinearGradient(
                        begin=ft.alignment.top_center,
                        end=ft.alignment.bottom_center,
                        colors=[
                            ft.colors.with_opacity(0.45, ft.colors.BLACK),
                            ft.colors.with_opacity(0.82, ft.colors.BLACK),
                        ]
                    )
                ),
                ft.Container(
                    height=260,
                    padding=25,
                    alignment=ft.alignment.center,
                    content=ft.Column(
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=12,
                        controls=[
                            ft.Text("Сплануйте нову подорож", size=30, weight=ft.FontWeight.W_800, color=ft.colors.WHITE),
                            ft.Row([origin_field, swap_btn, destination_field], alignment=ft.MainAxisAlignment.CENTER),
                            ft.Row([start_btn, end_btn, generate_btn], alignment=ft.MainAxisAlignment.CENTER, spacing=12),
                        ]
                    )
                )
            ]
        )
    )

    return ft.View(
        "/planner",
        controls=[
            ft.AppBar(
                leading=ft.Icon(ft.icons.EXPLORE, color=ft.colors.WHITE, size=32),
                leading_width=50,
                title=ft.Text("EasyTraveling", size=22, weight=ft.FontWeight.W_800, color=ft.colors.WHITE),
                center_title=False,
                bgcolor=ft.colors.BLUE_900,
                elevation=5,
                shadow_color=ft.colors.BLACK26,
                actions=[
                    ft.Container(
                        margin=ft.margin.only(right=15),
                        content=ft.PopupMenuButton(
                            icon=ft.icons.ACCOUNT_CIRCLE,
                            icon_size=32,
                            icon_color=ft.colors.WHITE,
                            tooltip="Меню користувача",
                            items=[
                                ft.PopupMenuItem(text="Мій профіль", icon=ft.icons.PERSON, on_click=show_profile),
                                ft.PopupMenuItem(text="Мої подорожі", icon=ft.icons.BOOKMARKS, on_click=go_to_trips),
                                ft.PopupMenuItem(),
                                ft.PopupMenuItem(text="Вийти", icon=ft.icons.LOGOUT, on_click=logout_click),
                            ]
                        )
                    )
                ]
            ),
            ft.Container(
                expand=True,
                padding=ft.padding.symmetric(horizontal=35, vertical=20),
                content=ft.Column(
                    scroll=ft.ScrollMode.AUTO,
                    spacing=22,
                    controls=[
                        hero_banner,
                        ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.START,
                            spacing=24,
                            controls=[
                                ft.Container(expand=True, content=results_container),
                                right_sidebar
                            ]
                        )
                    ]
                )
            )
        ]
    )