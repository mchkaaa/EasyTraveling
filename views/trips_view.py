import urllib.parse
import webbrowser
import flet as ft

from services.database import delete_saved_trip, get_user_trips, update_trip_plan_data
from services.trip_manager import (
    calculate_min_budget,
    ensure_default_checklist,
    format_trip_for_export,
    normalize_flights_data,
    parse_plan_data,
    serialize_plan_data,
)


def get_trips_view(page: ft.Page):
    user_id = page.client_storage.get("user_id")
    trips_list = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=22)
    export_buffer = {"text": ""}

    def show_message(text, bgcolor=ft.colors.BLUE_GREY_800):
        page.snack_bar = ft.SnackBar(
            ft.Text(text, color=ft.colors.WHITE),
            bgcolor=bgcolor,
        )
        page.snack_bar.open = True
        page.update()

    def on_save_file_result(e: ft.FilePickerResultEvent):
        if e.path:
            try:
                with open(e.path, "w", encoding="utf-8") as f:
                    f.write(export_buffer["text"])
                show_message("Маршрут збережено у файл.", bgcolor=ft.colors.GREEN_700)
            except Exception as ex:
                show_message(f"Помилка збереження файлу: {ex}", bgcolor=ft.colors.RED)

    save_file_picker = ft.FilePicker(on_result=on_save_file_result)
    page.overlay.append(save_file_picker)

    def render_empty_state(title, subtitle, show_planner_btn=True):
        controls = [
            ft.Icon(ft.icons.LUGGAGE_OUTLINED, size=72, color=ft.colors.BLUE_GREY_400),
            ft.Text(title, size=20, weight=ft.FontWeight.BOLD, color=ft.colors.GREY_300),
            ft.Text(subtitle, size=14, color=ft.colors.GREY_500, text_align=ft.TextAlign.CENTER),
        ]
        if show_planner_btn:
            controls.extend([
                ft.Divider(height=10, color="transparent"),
                ft.ElevatedButton(
                    "Спланувати подорож",
                    icon=ft.icons.EXPLORE,
                    bgcolor=ft.colors.BLUE,
                    color=ft.colors.WHITE,
                    height=45,
                    on_click=lambda e: page.go("/planner"),
                ),
            ])
        trips_list.controls.append(
            ft.Container(
                alignment=ft.alignment.center,
                padding=60,
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=15,
                    controls=controls,
                ),
            )
        )

    def load_trips():
        trips_list.controls.clear()

        if not user_id:
            render_empty_state(
                "Не виконано вхід у профіль",
                "Увійдіть у свій акаунт, щоб переглядати збережені маршрути.",
                show_planner_btn=False,
            )
            page.update()
            return

        try:
            rows = get_user_trips(user_id)
        except Exception as e:
            trips_list.controls.append(ft.Text(f"Помилка завантаження маршрутів: {e}", color=ft.colors.RED))
            page.update()
            return

        if not rows:
            render_empty_state(
                "У вас поки немає збережених маршрутів",
                "Згенеруйте свій перший тур у планувальнику, і він автоматично з'явиться тут.",
            )
            page.update()
            return

        for trip_id, origin, dest, dates, plan_data_str in rows:
            plan_data = parse_plan_data(plan_data_str)
            if not plan_data:
                continue

            flights_data = normalize_flights_data(plan_data.get("flights", {}))
            cheap_list = flights_data["cheap"]
            min_budget = calculate_min_budget(cheap_list)

            if ensure_default_checklist(plan_data):
                update_trip_plan_data(trip_id, serialize_plan_data(plan_data))

            def create_flight_col(title, f_list, color):
                return ft.Column(
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(title, weight=ft.FontWeight.BOLD, color=color, size=15),
                        *[ft.Text(f, size=13, color=ft.colors.GREY_200, text_align=ft.TextAlign.CENTER) for f in f_list],
                    ],
                    expand=1,
                )

            flights_block = ft.Container(
                padding=20,
                border_radius=12,
                bgcolor=ft.colors.with_opacity(0.04, ft.colors.WHITE),
                border=ft.border.all(1, ft.colors.with_opacity(0.08, ft.colors.WHITE)),
                content=ft.Row(
                    controls=[
                        create_flight_col("Дешеві", cheap_list, ft.colors.GREEN),
                        create_flight_col("Середні", flights_data["medium"], ft.colors.AMBER),
                        create_flight_col("Дорогі", flights_data["expensive"], ft.colors.RED),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=20,
                ),
            )

            def make_open_map_handler(place_name, city_dest):
                def open_map(e):
                    query = urllib.parse.quote(f"{place_name}, {city_dest}")
                    webbrowser.open(f"https://www.google.com/maps/search/?api=1&query={query}")
                return open_map

            places_section = ft.Container(
                padding=ft.padding.symmetric(vertical=8),
                content=ft.Column(
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            "Обов'язково відвідати (натисніть, щоб відкрити на карті):",
                            weight=ft.FontWeight.W_600,
                            size=14,
                            color=ft.colors.GREY_300,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=[
                                ft.ElevatedButton(
                                    text=p,
                                    icon=ft.icons.MAP_OUTLINED,
                                    tooltip="Відкрити на Google Картах",
                                    style=ft.ButtonStyle(
                                        padding=ft.padding.symmetric(horizontal=16, vertical=10),
                                        bgcolor=ft.colors.with_opacity(0.14, ft.colors.BLUE),
                                        color=ft.colors.BLUE_200,
                                    ),
                                    on_click=make_open_map_handler(p, dest),
                                )
                                for p in (plan_data.get("places", []) or [])
                            ],
                            wrap=True,
                            spacing=12,
                            run_spacing=12,
                        ),
                    ],
                ),
            )

            def make_checkbox_handler(tid, p_data, idx):
                def on_check(e):
                    p_data["checklist"][idx]["done"] = e.control.value
                    if not update_trip_plan_data(tid, serialize_plan_data(p_data)):
                        show_message("Не вдалося зберегти зміни чек-листа.", bgcolor=ft.colors.RED)
                return on_check

            checklist_controls = [
                ft.Container(
                    width=380,
                    content=ft.Checkbox(
                        label=entry["item"],
                        value=entry["done"],
                        active_color=ft.colors.BLUE,
                        on_change=make_checkbox_handler(trip_id, plan_data, idx),
                    ),
                )
                for idx, entry in enumerate(plan_data["checklist"])
            ]

            checklist_container = ft.Container(
                width=float("inf"),
                padding=20,
                border_radius=12,
                bgcolor=ft.colors.with_opacity(0.04, ft.colors.WHITE),
                border=ft.border.all(1, ft.colors.with_opacity(0.08, ft.colors.WHITE)),
                content=ft.Column(
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            "Чек-лист речей у дорогу:",
                            weight=ft.FontWeight.W_600,
                            size=14,
                            color=ft.colors.BLUE_200,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=checklist_controls,
                            wrap=True,
                            spacing=20,
                            run_spacing=8,
                        ),
                    ],
                ),
            )

            tip_text = plan_data.get("tip", "")
            tip_container = ft.Container(
                bgcolor=ft.colors.AMBER_100,
                padding=18,
                border_radius=12,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=12,
                    controls=[
                        ft.Icon(ft.icons.LIGHTBULB, color=ft.colors.AMBER_800),
                        ft.Text(tip_text, color=ft.colors.BLACK87, expand=True, weight=ft.FontWeight.W_500),
                    ],
                ),
            )

            def make_export_handler(orig, dst, dts, p_data, mb):
                def export_click(e):
                    export_buffer["text"] = format_trip_for_export(orig, dst, dts, p_data, mb)
                    safe_name = f"Trip_{orig}_{dst}.txt".replace(" ", "_")
                    save_file_picker.save_file(
                        dialog_title="Зберегти план подорожі",
                        file_name=safe_name,
                        allowed_extensions=["txt"],
                    )
                return export_click

            export_btn = ft.IconButton(
                icon=ft.icons.DOWNLOAD_OUTLINED,
                icon_color=ft.colors.BLUE_300,
                tooltip="Завантажити маршрут (.txt)",
                on_click=make_export_handler(origin, dest, dates, plan_data, min_budget),
            )

            def make_delete_handler(tid):
                def delete_click(e):
                    def close_dlg(e):
                        if hasattr(page, "close"):
                            page.close(confirm_dialog)
                        else:
                            confirm_dialog.open = False
                            page.update()

                    def confirm_delete(e):
                        delete_saved_trip(tid)
                        close_dlg(e)
                        show_message("Подорож видалено зі списку.")
                        load_trips()

                    confirm_dialog = ft.AlertDialog(
                        modal=True,
                        title=ft.Text("Підтвердження"),
                        content=ft.Text("Ви точно хочете видалити цю подорож?"),
                        actions=[
                            ft.TextButton("Скасувати", on_click=close_dlg),
                            ft.TextButton("Видалити", on_click=confirm_delete, style=ft.ButtonStyle(color=ft.colors.RED)),
                        ],
                        actions_alignment=ft.MainAxisAlignment.END,
                    )

                    if hasattr(page, "open"):
                        page.open(confirm_dialog)
                    else:
                        page.dialog = confirm_dialog
                        confirm_dialog.open = True
                        page.update()

                return delete_click

            delete_btn = ft.IconButton(
                icon=ft.icons.DELETE_OUTLINE,
                icon_color=ft.colors.RED_400,
                tooltip="Видалити подорож",
                on_click=make_delete_handler(trip_id),
            )

            title_controls = [
                ft.Text(f"{origin} -> {dest}", weight=ft.FontWeight.BOLD, size=18),
            ]
            if min_budget:
                title_controls.append(
                    ft.Container(
                        padding=ft.padding.symmetric(horizontal=10, vertical=4),
                        border_radius=12,
                        bgcolor=ft.colors.with_opacity(0.18, ft.colors.GREEN),
                        content=ft.Text(f"від {min_budget}", size=12, color=ft.colors.GREEN_300, weight=ft.FontWeight.BOLD),
                    )
                )

            tile_title = ft.Row(
                controls=[
                    ft.Row(controls=title_controls, spacing=12, expand=True, wrap=True),
                    ft.Row(controls=[export_btn, delete_btn], spacing=4),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )

            trip_card = ft.ExpansionTile(
                title=tile_title,
                subtitle=ft.Text(f"Дати: {dates}", color=ft.colors.BLUE_300),
                leading=ft.Icon(ft.icons.FLIGHT_TAKEOFF, color=ft.colors.BLUE_400),
                tile_padding=ft.padding.symmetric(horizontal=24, vertical=10),
                controls_padding=ft.padding.symmetric(horizontal=28, vertical=24),
                expanded_cross_axis_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        spacing=26,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            flights_block,
                            places_section,
                            checklist_container,
                            tip_container,
                        ],
                    )
                ],
            )

            trips_list.controls.append(ft.Card(content=trip_card, elevation=3))

        page.update()

    load_trips()

    return ft.View(
        "/trips",
        controls=[
            ft.AppBar(
                leading=ft.IconButton(ft.icons.ARROW_BACK, icon_color=ft.colors.WHITE, on_click=lambda e: page.go("/planner")),
                title=ft.Text("Мої збережені подорожі", color=ft.colors.WHITE, weight=ft.FontWeight.BOLD),
                bgcolor=ft.colors.BLUE_900,
                elevation=5,
            ),
            ft.Container(
                expand=True,
                padding=ft.padding.symmetric(horizontal=40, vertical=25),
                content=trips_list,
            ),
        ],
    )