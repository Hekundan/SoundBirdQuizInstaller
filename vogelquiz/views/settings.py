"""Seite 'Neue Einstellungen'."""
import flet as ft

from .. import db, ui
from ..i18n import get_language, t
from ..species import convert_species_list, display_list, display_name, load_species_lists, species_df
from ..state import QuizSettings

OTHER_TYPES = ["Alarm call", "Begging call", "Drumming", "Female song", "Flight call", "Imitation", "Subsong"]
CATEGORY_ICONS = {"Habitate": ft.Icons.FOREST, "Artengruppe": ft.Icons.GROUPS,
                  "Leicht verwechselbar": ft.Icons.COMPARE_ARROWS}


def build_settings(page: ft.Page) -> ft.View:
    old = QuizSettings.load()

    species_field = ft.TextField(
        value=display_list(old.species_list),
        helper=t("settings.comma_separated"),
        hint_text=t("settings.species_placeholder"),
        multiline=True, min_lines=1, max_lines=4,
    )

    # Soundtyp: "All" / "Call" / "Song" / "Other" (+ Dropdown für Other)
    if old.sound_type in ("", "Call", "Song"):
        radio_value, other_value = old.sound_type or "All", None
    else:
        radio_value, other_value = "Other", old.sound_type

    other_dropdown = ft.Dropdown(
        width=180, value=other_value, visible=radio_value == "Other",
        options=[ft.DropdownOption(key=o, text=t(f"sound:{o}", default=o)) for o in OTHER_TYPES],
    )

    def sound_type_changed(e):
        other_dropdown.visible = sound_radio.value == "Other"
        page.update()

    sound_radio = ft.RadioGroup(
        value=radio_value,
        on_change=sound_type_changed,
        content=ft.Row(spacing=20, controls=[
            ft.Radio(value="All", label=t("settings.all_sounds")),
            ft.Radio(value="Call", label=t("settings.call")),
            ft.Radio(value="Song", label=t("settings.song")),
            ft.Radio(value="Other", label=t("settings.other")),
        ]),
    )

    sex_dropdown = ft.Dropdown(
        label=t("settings.sex"), value=old.Geschlecht or "All sex", expand=True,
        options=[ft.DropdownOption(key="All sex", text=t("settings.all_sex")),
                 ft.DropdownOption(key="Male", text=t("settings.male")),
                 ft.DropdownOption(key="Female", text=t("settings.female"))],
    )
    stage_dropdown = ft.Dropdown(
        label=t("settings.stage"), value=old.Lifestage or "All lifestage", expand=True,
        options=[ft.DropdownOption(key="All lifestage", text=t("settings.all_stages")),
                 ft.DropdownOption(key="Adult", text=t("settings.adult")),
                 ft.DropdownOption(key="Juvenile", text=t("settings.juvenile")),
                 ft.DropdownOption(key="Nestling", text=t("settings.nestling"))],
    )
    spectrogram_switch = ft.Switch(label=t("settings.show_spectrogram"), value=old.show_spectrogram)
    images_switch = ft.Switch(label=t("settings.show_images"), value=old.show_images)
    mode_radio = ft.RadioGroup(
        value=old.game_mode if old.game_mode in ("free", "lives") else "free",
        content=ft.Column(spacing=4, controls=[
            ft.Radio(value="free", label=t("settings.mode_free")),
            ft.Radio(value="lives", label=t("settings.mode_lives")),
        ]),
    )

    # --- Vordefinierte Listen: Menü wird automatisch aus species_lists.json gebaut ---
    def choose_list(entry: dict):
        def handler(e):
            species_field.value = display_list(entry["arten"])
            mistakes_info.visible = False
            update_records()
            if entry.get("soundtyp"):
                sound_radio.value = entry["soundtyp"]
                other_dropdown.visible = entry["soundtyp"] == "Other"
                if entry.get("other"):
                    other_dropdown.value = entry["other"]
            page.update()
        return handler

    # --- Meine Fehlerarten: Top 5/10 aus der Datenbank, plus die Arten, mit denen sie verwechselt werden ---
    mistakes_info = ft.Column(spacing=2, visible=False)

    def choose_mistakes(n: int):
        def handler(e):
            df = db.worst_species(n)
            if df.empty:
                mistakes_info.visible = False
                ui.snack(page, t("settings.mistakes_none"))
                page.update()
                return
            names, lines = [], []
            for row in df.itertuples():
                names.append(row.correct_species)
                line = t("settings.mistakes_item", name=display_name(row.correct_species),
                         acc=round(row.accuracy), count=row.total_count)
                if isinstance(row.confused_with, str) and row.confused_with:
                    names.append(row.confused_with)
                    line += t("settings.mistakes_confused", other=display_name(row.confused_with))
                lines.append(line)
            species_field.value = display_list(", ".join(dict.fromkeys(names)))
            mistakes_info.controls = [ft.Text(t("settings.mistakes_title"), size=13, weight=ft.FontWeight.BOLD)] + \
                [ft.Text(f"• {line}", size=13, color=ui.TEXT_MUTED) for line in lines]
            mistakes_info.visible = True
            update_records()
            page.update()
        return handler

    # --- Rekorde (Modus 3 Leben) für die gerade eingetragene Artenkombination ---
    records_box = ft.Column(spacing=6)
    current_key = {"key": None}

    def delete_list_records(e):
        db.delete_highscores(current_key["key"])
        page.pop_dialog()
        ui.snack(page, t("records.deleted"))
        update_records()
        page.update()

    delete_dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text(t("records.delete_title")),
        content=ft.Text(t("records.delete_list_text")),
        actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                 ft.TextButton(t("overall.delete"), on_click=delete_list_records,
                               style=ft.ButtonStyle(color=ui.DANGER))],
    )

    def update_records(e=None):
        mapping, _ = convert_species_list(species_field.value)
        current_key["key"] = db.list_key(mapping) if mapping else None
        records_box.controls = [ft.Text(t("settings.records_title"), size=13, weight=ft.FontWeight.BOLD)]
        df = db.top_highscores(current_key["key"]) if mapping else None   # alle Einträge
        if df is None or df.empty:
            records_box.controls.append(ft.Text(t("settings.records_none"), size=13, color=ui.TEXT_MUTED,
                                                italic=True))
        else:
            entries = [ft.Text(t("records.item", rank=i, name=r.name, score=r.score, day=r.day), size=13,
                               color=ui.TEXT if i == 1 else ui.TEXT_MUTED,
                               weight=ft.FontWeight.BOLD if i == 1 else None)
                       for i, r in enumerate(df.itertuples(), start=1)]
            # Lange Listen scrollen in einem eigenen Kasten
            records_box.controls.append(ft.Container(
                height=min(len(entries), 8) * 22,
                content=ft.Column(entries, spacing=4, scroll=ft.ScrollMode.AUTO)))
            records_box.controls.append(ft.Row([ui.danger_button(
                t("settings.records_delete"), ft.Icons.DELETE_OUTLINE, lambda e: page.show_dialog(delete_dialog))]))
        if e is not None:
            records_box.update()

    species_field.on_blur = update_records
    update_records()

    def list_label(name, entry):
        # Listenname in der Spielsprache (name_en, name_it, ...), sonst Englisch, sonst Deutsch
        lang = get_language()
        if lang == "de":
            return name
        return entry.get(f"name_{lang}") or entry.get("name_en") or name

    submenus = []
    for category, lists in load_species_lists().items():
        submenus.append(ft.SubmenuButton(
            content=ft.Text(t(f"cat:{category}", default=category)),
            leading=ft.Icon(CATEGORY_ICONS.get(category, ft.Icons.LIST)),
            controls=[ft.MenuItemButton(content=ft.Text(list_label(name, entry)), on_click=choose_list(entry))
                      for name, entry in lists.items()],
        ))
    submenus.append(ft.SubmenuButton(
        content=ft.Text(t("settings.my_mistakes")),
        leading=ft.Icon(ft.Icons.REPORT_PROBLEM_OUTLINED),
        controls=[ft.MenuItemButton(content=ft.Text(t("settings.mistakes_top", n=n)), on_click=choose_mistakes(n))
                  for n in (5, 10)],
    ))
    list_menu = ft.MenuBar(
        style=ft.MenuStyle(bgcolor=ui.NEUTRAL_BG, side=ft.BorderSide(1, ui.NEUTRAL_BORDER),
                           shape=ft.RoundedRectangleBorder(radius=10), elevation=0),
        controls=[ft.SubmenuButton(
        content=ft.Text(t("settings.choose_list")), leading=ft.Icon(ft.Icons.WYSIWYG), controls=submenus)])

    divider = ui.divider

    form = ft.Container(
        width=820,
        expand=True,
        padding=30,
        bgcolor=ui.BG_LIGHT,
        border_radius=12,
        content=ft.ListView(
            spacing=15,
            controls=[
                ft.Text(t("settings.which_species"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        weight=ft.FontWeight.BOLD),
                ft.Text(t("settings.which_species_hint"), theme_style=ft.TextThemeStyle.BODY_SMALL),
                species_field,
                ft.Row([list_menu]),
                mistakes_info,
                divider(),
                ft.Text(t("settings.sound_type"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        weight=ft.FontWeight.BOLD),
                ft.Row(spacing=20, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                       controls=[sound_radio, other_dropdown]),
                ft.Row(spacing=20, controls=[sex_dropdown, stage_dropdown]),
                divider(),
                spectrogram_switch,
                images_switch,
                divider(),
                ft.Text(t("settings.game_mode"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        weight=ft.FontWeight.BOLD),
                mode_radio,
                records_box,
            ],
        ),
    )

    # --- Speichern ---
    async def save_and_start(e):
        mapping, unknown = convert_species_list(species_field.value)
        if not mapping:
            species_field.error = t("settings.none_found")
            page.update()
            return
        if unknown:
            ui.snack(page, t("settings.ignored", names=", ".join(unknown)))

        sound_type = sound_radio.value
        if sound_type == "Other":
            sound_type = other_dropdown.value or ""
        elif sound_type == "All":
            sound_type = ""

        QuizSettings(
            species_list=species_field.value,
            sound_type=sound_type,
            show_images=images_switch.value,
            show_spectrogram=spectrogram_switch.value,
            game_mode=mode_radio.value or "free",
            Lifestage="" if stage_dropdown.value == "All lifestage" else stage_dropdown.value,
            Geschlecht="" if sex_dropdown.value == "All sex" else sex_dropdown.value,
        ).save()
        await page.push_route("/game")

    # --- Hilfe-Dialog mit Artentabelle ---
    def show_table(e):
        table = ft.DataTable(
            columns=[ft.DataColumn(ft.Text(c)) for c in species_df.columns],
            rows=[ft.DataRow(cells=[ft.DataCell(ft.Text(str(v))) for v in row]) for row in species_df.values],
        )
        page.pop_dialog()
        page.show_dialog(ui.info_dialog(page, t("settings.table_title"), ft.Container(
            width=800, height=500, content=ft.Column([table], scroll=ft.ScrollMode.ADAPTIVE))))

    help_dialog = ft.AlertDialog(
        title=ft.Text(t("settings.help_title")),
        content=ft.Text(t("settings.help_text")),
        actions=[ft.TextButton(t("settings.show_table"), on_click=show_table),
                 ft.TextButton(t("close"), on_click=lambda e: page.pop_dialog())],
    )

    return ft.View(
        route="/settings",
        bgcolor=ui.BG,
        padding=20,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Row([ui.back_to_menu(page),
                    ft.IconButton(icon=ft.Icons.HELP_OUTLINE, icon_color=ui.TEXT,
                                  tooltip=t("settings.help_tooltip"),
                                  on_click=lambda e: page.show_dialog(help_dialog))],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ui.title(t("settings.title")),
            form,
            ui.primary_button(t("settings.save_and_start"), ft.Icons.PLAY_ARROW, save_and_start, height=44),
        ],
    )
