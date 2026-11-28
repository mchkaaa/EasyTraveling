import sqlite3
import urllib.parse
import webbrowser
import flet as ft
from services.external_widgets_service import calculate_min_budget, get_nbu_rates


def build_presets_block(on_select_preset):
    """Створює блок карток популярних напрямків із фотографіями."""
    def create_card(img_url, title, route_text, orig, dest, price_hint):
        return ft.Container(
            width=215,
            border_radius=16,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            bgcolor=ft.colors.with_opacity(0.06, ft.colors.WHITE),
            border=ft.border.all(1, ft.colors.with_opacity(0.12, ft.colors.WHITE)),
            ink=True,
            on_click=lambda e: on_select_preset(orig, dest),
            content=ft.Column(
                spacing=0,
                controls=[
                    ft.Stack(
                        height=115,
                        controls=[
                            ft.Image(src=img_url, width=215, height=115, fit=ft.ImageFit.COVER),
                            ft.Container(
                                top=8,
                                right=8,
                                padding=ft.padding.symmetric(horizontal=8, vertical=4),
                                border_radius=8,
                                bgcolor=ft.colors.with_opacity(0.85, ft.colors.GREEN_800),
                                content=ft.Text(price_hint, size=11, color=ft.colors.WHITE, weight=ft.FontWeight.BOLD)
                            )
                        ]
                    ),
                    ft.Container(
                        padding=12,
                        content=ft.Column([
                            ft.Text(title, size=15, weight=ft.FontWeight.BOLD),
                            ft.Text(route_text, size=12, color=ft.colors.GREY_400),
                        ], spacing=4)
                    )
                ]
            )
        )

    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.START,
        spacing=12,
        controls=[
            ft.Text("🌍 Популярні напрямки для вікенду", size=18, weight=ft.FontWeight.BOLD),
            ft.Row(
                wrap=True,
                spacing=15,
                run_spacing=15,
                controls=[
                    create_card(
                        "https://images.unsplash.com/photo-1552832230-c0197dd311b5?w=500&q=80",
                        "Вікенд у Римі", "Краків ➔ Рим", "Краків", "Рим", "від 65€"
                    ),
                    create_card(
                        "https://images.unsplash.com/photo-1516550893923-42d28e5677af?w=500&q=80",
                        "Кава у Відні", "Варшава ➔ Відень", "Варшава", "Відень", "від 50€"
                    ),
                    create_card(
                        "https://images.unsplash.com/photo-1583422409516-2895a77efded?w=500&q=80",
                        "Сонце Барселони", "Краків ➔ Барселона", "Краків", "Барселона", "від 80€"
                    ),
                    create_card(
                        "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=500&q=80",
                        "Романтика Парижа", "Варшава ➔ Париж", "Варшава", "Париж", "від 75€"
                    ),
                ]
            )
        ]
    )


def build_right_sidebar(page: ft.Page, user_id, on_open_trips):
    """Створює праву панель з конвертером валют НБУ та останніми турами."""
    nbu = get_nbu_rates()
    eur_rate = nbu["EUR"]
    usd_rate = nbu["USD"]

    uah_result_text = ft.Text(f"= {round(100 * eur_rate)} ₴", size=16, weight=ft.FontWeight.BOLD, color=ft.colors.GREEN_300)

    def on_eur_change(e):
        try:
            val = float((eur_input.value or "0").replace(",", "."))
            uah_result_text.value = f"= {round(val * eur_rate, 1)} ₴"
        except ValueError:
            uah_result_text.value = "= 0 ₴"
        page.update()

    eur_input = ft.TextField(
        label="Сума в €",
        value="100",
        width=130,
        height=45,
        text_size=14,
        border_radius=10,
        on_change=on_eur_change
    )

    currency_widget = ft.Container(
        padding=18,
        border_radius=16,
        bgcolor=ft.colors.with_opacity(0.05, ft.colors.WHITE),
        border=ft.border.all(1, ft.colors.with_opacity(0.1, ft.colors.WHITE)),
        content=ft.Column(
            spacing=12,
            controls=[
                ft.Row([
                    ft.Icon(ft.icons.CURRENCY_EXCHANGE, color=ft.colors.AMBER_400, size=20),
                    ft.Text("Курс валют (НБУ)", weight=ft.FontWeight.BOLD, size=15)
                ]),
                ft.Row([
                    ft.Container(
                        expand=True,
                        padding=10,
                        border_radius=10,
                        bgcolor=ft.colors.with_opacity(0.06, ft.colors.WHITE),
                        content=ft.Column([
                            ft.Text("🇪🇺 EUR", size=12, color=ft.colors.GREY_400),
                            ft.Text(f"{eur_rate} ₴", size=15, weight=ft.FontWeight.BOLD)
                        ], spacing=2)
                    ),
                    ft.Container(
                        expand=True,
                        padding=10,
                        border_radius=10,
                        bgcolor=ft.colors.with_opacity(0.06, ft.colors.WHITE),
                        content=ft.Column([
                            ft.Text("🇺🇸 USD", size=12, color=ft.colors.GREY_400),
                            ft.Text(f"{usd_rate} ₴", size=15, weight=ft.FontWeight.BOLD)
                        ], spacing=2)
                    ),
                ], spacing=10),
                ft.Divider(height=4, color="transparent"),
                ft.Text("Швидкий конвертер бюджету:", size=12, color=ft.colors.GREY_400),
                ft.Row([eur_input, uah_result_text], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            ]
        )
    )

    recent_trips_col = ft.Column(spacing=8)

    def refresh_recent():
        recent_trips_col.controls.clear()
        try:
            conn = sqlite3.connect("travel.db")
            cursor = conn.cursor()
            cursor.execute(
                "SELECT origin, destination, dates FROM saved_trips WHERE user_id = ? ORDER BY id DESC LIMIT 3",
                (user_id,)
            )
            rows = cursor.fetchall()
            conn.close()

            if not rows:
                recent_trips_col.controls.append(
                    ft.Text("Поки немає збережених турів", size=12, color=ft.colors.GREY_500)
                )
            else:
                for orig, dst, dts in rows:
                    recent_trips_col.controls.append(
                        ft.Container(
                            padding=10,
                            border_radius=10,
                            bgcolor=ft.colors.with_opacity(0.06, ft.colors.WHITE),
                            ink=True,
                            on_click=on_open_trips,
                            content=ft.Row([
                                ft.Icon(ft.icons.FLIGHT, size=16, color=ft.colors.BLUE_300),
                                ft.Column([
                                    ft.Text(f"{orig} ➔ {dst}", size=13, weight=ft.FontWeight.BOLD),
                                    ft.Text(dts, size=11, color=ft.colors.GREY_400)
                                ], spacing=1, expand=True),
                                ft.Icon(ft.icons.CHEVRON_RIGHT, size=16, color=ft.colors.GREY_500)
                            ])
                        )
                    )
        except Exception:
            pass

    refresh_recent()

    recent_widget = ft.Container(
        padding=18,
        border_radius=16,
        bgcolor=ft.colors.with_opacity(0.05, ft.colors.WHITE),
        border=ft.border.all(1, ft.colors.with_opacity(0.1, ft.colors.WHITE)),
        content=ft.Column(
            spacing=12,
            controls=[
                ft.Row([
                    ft.Row([
                        ft.Icon(ft.icons.HISTORY, color=ft.colors.BLUE_300, size=20),
                        ft.Text("Останні подорожі", weight=ft.FontWeight.BOLD, size=15)
                    ]),
                    ft.TextButton("Усі", on_click=on_open_trips, style=ft.ButtonStyle(color=ft.colors.BLUE_300))
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                recent_trips_col
            ]
        )
    )

    sidebar = ft.Column(width=310, spacing=18, controls=[currency_widget, recent_widget])
    return sidebar, refresh_recent


def build_trip_result_controls(origin, destination, ai_plan, weather_info, city_photo):
    """Формує список елементів результату після генерації туру."""
    flights_data = ai_plan.get("flights", {})
    if isinstance(flights_data, list):
        flights_data = {"cheap": flights_data, "medium": [], "expensive": []}

    cheap_list = flights_data.get("cheap", [])
    min_budget = calculate_min_budget(cheap_list)

    badges_row = []
    if weather_info:
        badges_row.append(
            ft.Container(
                padding=ft.padding.symmetric(horizontal=12, vertical=6),
                border_radius=20,
                bgcolor=ft.colors.with_opacity(0.75, ft.colors.BLUE_900),
                content=ft.Text(f"Погода: {weather_info}", size=13, color=ft.colors.WHITE, weight=ft.FontWeight.W_600)
            )
        )
    if min_budget:
        badges_row.append(
            ft.Container(
                padding=ft.padding.symmetric(horizontal=12, vertical=6),
                border_radius=20,
                bgcolor=ft.colors.with_opacity(0.85, ft.colors.GREEN_800),
                content=ft.Text(f"💰 Переліт від {min_budget}", size=13, color=ft.colors.WHITE, weight=ft.FontWeight.BOLD)
            )
        )

    destination_banner = ft.Container(
        height=165,
        border_radius=16,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        content=ft.Stack(
            controls=[
                ft.Image(src=city_photo, width=1000, height=165, fit=ft.ImageFit.COVER),
                ft.Container(
                    gradient=ft.LinearGradient(
                        begin=ft.alignment.top_center,
                        end=ft.alignment.bottom_center,
                        colors=[
                            ft.colors.with_opacity(0.25, ft.colors.BLACK),
                            ft.colors.with_opacity(0.85, ft.colors.BLACK),
                        ]
                    )
                ),
                ft.Container(
                    padding=20,
                    alignment=ft.alignment.bottom_left,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.END,
                        wrap=True,
                        controls=[
                            ft.Column([
                                ft.Text("Ваш персональний маршрут", size=12, color=ft.colors.BLUE_200),
                                ft.Text(f"✈️ {origin} ➔ {destination}", size=24, weight=ft.FontWeight.BOLD, color=ft.colors.WHITE),
                            ], spacing=2),
                            ft.Row(controls=badges_row, spacing=10)
                        ]
                    )
                )
            ]
        )
    )

    def create_flight_column(title, flights_list, color):
        return ft.Column(
            spacing=6,
            controls=[
                ft.Text(title, weight=ft.FontWeight.BOLD, color=color, size=15),
                *[ft.Text(f, size=13) for f in flights_list]
            ],
            expand=1
        )

    flights_row = ft.Row(
        controls=[
            create_flight_column("🟢 Дешеві", cheap_list, ft.colors.GREEN),
            create_flight_column("🟡 Середні", flights_data.get("medium", []), ft.colors.AMBER),
            create_flight_column("🔴 Дорогі", flights_data.get("expensive", []), ft.colors.RED),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.START
    )

    def open_map(place_name):
        query = urllib.parse.quote(f"{place_name}, {destination}")
        webbrowser.open(f"https://www.google.com/maps/search/?api=1&query={query}")

    place_buttons = [
        ft.ElevatedButton(
            text=place,
            icon=ft.icons.MAP_OUTLINED,
            tooltip="Відкрити на Google Картах",
            style=ft.ButtonStyle(
                bgcolor=ft.colors.with_opacity(0.14, ft.colors.BLUE),
                color=ft.colors.BLUE_200,
            ),
            on_click=lambda e, p=place: open_map(p)
        )
        for place in ai_plan.get("places", [])
    ]

    return [
        destination_banner,
        ft.Card(elevation=3, content=ft.Container(padding=18, content=flights_row)),
        ft.Text("📍 Обов'язково відвідати (натисніть, щоб відкрити на карті):", weight=ft.FontWeight.W_600, color=ft.colors.GREY_300),
        ft.Row(controls=place_buttons, wrap=True, spacing=10),
        ft.Container(
            bgcolor=ft.colors.AMBER_100,
            padding=15,
            border_radius=12,
            content=ft.Row([
                ft.Icon(ft.icons.LIGHTBULB, color=ft.colors.AMBER_800),
                ft.Text(ai_plan.get("tip", ""), color=ft.colors.BLACK87, expand=True, weight=ft.FontWeight.W_500)
            ])
        )
    ]