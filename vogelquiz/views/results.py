"""Ergebnis-Seite mit Diagrammen (Diagramme kommen jetzt aus dem Paket flet-charts)."""
import random

import flet as ft
import flet_charts as fch
import numpy as np
import pandas as pd

from .. import db, plots, ui
from ..config import RESULT_GIFS_DIR, get_pref, set_pref
from ..i18n import t
from ..species import convert_species_list, display_name, lookup_species, scientific_key
from ..state import AppState, QuizSettings

WHITE_TEXT = ft.TextStyle(color=ui.TEXT)
AXIS_BORDER = ft.Border.only(bottom=ft.BorderSide(1, ui.TEXT), left=ft.BorderSide(1, ui.TEXT))


def _heading(text):
    return ft.Text(text, size=24, weight=ft.FontWeight.BOLD, color=ui.TEXT)


def _label(value, text):
    return fch.ChartAxisLabel(value=value, label=ft.Text(str(text), style=WHITE_TEXT, size=11))


def _empty(text=None):
    return ft.Text(text or t("results.not_enough"), color=ui.TEXT_MUTED, italic=True)


# ----------------------------------------------------------- Aktuelle Runde
# Ab wie viel % richtig welches Level gilt: (Untergrenze, Level). Level 1 = schlechtestes.
LEVELS = [(90, 5), (70, 4), (50, 3), (30, 2), (0, 1)]
GIF_SUFFIXES = {".gif", ".webp", ".png", ".jpg", ".jpeg"}


def _level(correct_pct: int) -> int:
    return next(level for limit, level in LEVELS if correct_pct >= limit)


def _level_gif(level: int) -> str | None:
    """Zufälliges Bild aus assets/images/results/level_<n>/ (Pfad relativ zu assets, wie bei den Menübildern)."""
    folder = RESULT_GIFS_DIR / f"level_{level}"
    if not folder.is_dir():
        return None
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in GIF_SUFFIXES)
    return f"images/results/level_{level}/{random.choice(files).name}" if files else None


def _feedback_card(correct_pct: int, gif: str | None, survived: int | None):
    level = _level(correct_pct)
    controls = []
    if gif:
        controls.append(ft.Image(src=gif, height=200, fit=ft.BoxFit.CONTAIN, border_radius=8))
    controls += [
        ft.Text(t(f"results.level{level}_title"), size=22, weight=ft.FontWeight.BOLD, color=ui.TEXT,
                text_align=ft.TextAlign.CENTER),
        ft.Text(t(f"results.level{level}_text"), size=15, color=ui.TEXT_MUTED, text_align=ft.TextAlign.CENTER),
    ]
    if survived is not None:
        controls.append(ft.Text(t("results.survived", n=survived), size=15, color=ui.TEXT,
                                weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER))
    return ft.Container(
        width=380, padding=24, bgcolor=ui.BG_LIGHT, border_radius=12,
        content=ft.Column(controls, spacing=12, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
    )


def _records_card(page: ft.Page, key: str, score: int, rounds: int, session_id: int, saved: dict):
    """Rekordliste dieser Artenkombination + Feld zum Eintragen des eigenen Namens."""
    list_col = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO)
    list_box = ft.Container(content=list_col)

    def fill_list():
        df = db.top_highscores(key)   # alle Einträge, die Liste scrollt
        list_col.controls = [
            ft.Text(t("records.item", rank=i, name=r.name, score=r.score, day=r.day), size=14,
                    color=ui.RIGHT_TEXT if r.session_id == session_id else ui.TEXT,
                    weight=ft.FontWeight.BOLD if r.session_id == session_id else None)
            for i, r in enumerate(df.itertuples(), start=1)
        ] or [ft.Text(t("settings.records_none"), size=14, color=ui.TEXT_MUTED, italic=True)]
        list_box.height = 320 if len(df) > 12 else None   # lange Listen scrollen

    rank = db.highscore_rank(key, score) if not saved.get("done") else None
    name_field = ft.TextField(label=t("results.name_label"), value=get_pref("player_name", ""), width=170,
                              dense=True, disabled=bool(saved.get("done")))

    def submit(e):
        name = (name_field.value or "").strip()[:20] or "?"
        db.save_highscore(key, name, score, rounds, session_id)
        set_pref("player_name", name)
        saved["done"] = True
        name_field.disabled = submit_btn.disabled = True
        submit_btn.content = t("results.entered")
        fill_list()
        page.update()

    submit_btn = ui.primary_button(t("results.entered") if saved.get("done") else t("results.enter"),
                                   ft.Icons.EMOJI_EVENTS, submit, disabled=bool(saved.get("done")))
    name_field.on_submit = submit
    fill_list()

    header = [ft.Text(t("results.records_title"), size=18, weight=ft.FontWeight.BOLD, color=ui.TEXT)]
    if rank is not None:
        header.append(ft.Text(t("results.new_record") if rank == 1 else t("results.your_rank", rank=rank, score=score),
                              size=16, weight=ft.FontWeight.BOLD,
                              color=ui.SKIPPED_TEXT if rank == 1 else ui.TEXT))
    return ft.Container(
        width=340, padding=24, bgcolor=ui.BG_LIGHT, border_radius=12,
        content=ft.Column(spacing=12, tight=True, controls=[
            *header,
            ft.Row([name_field, submit_btn], vertical_alignment=ft.CrossAxisAlignment.START, wrap=True),
            list_box,
        ]),
    )


def _overview(correct: int, wrong: int, gif_for_level=None, lives_mode: bool = False, records=None):
    total = correct + wrong
    if total == 0:
        return ft.Column([_heading(t("results.overview")), _empty(t("results.no_rounds"))])
    correct_pct = round(correct / total * 100) if total else 0
    normal_style = ft.TextStyle(size=16, color=ui.TEXT, weight=ft.FontWeight.BOLD)
    hover_style = ft.TextStyle(size=22, color=ui.TEXT, weight=ft.FontWeight.BOLD)

    def on_event(e: fch.PieChartEvent):
        for idx, section in enumerate(chart.sections):
            hovered = idx == e.section_index
            section.radius = 60 if hovered else 50
            section.title_style = hover_style if hovered else normal_style
        chart.update()

    chart = fch.PieChart(
        sections=[
            fch.PieChartSection(correct_pct, title=f"{correct_pct}%", title_style=normal_style,
                                color=ui.RIGHT, radius=50),
            fch.PieChartSection(100 - correct_pct, title=f"{100 - correct_pct}%", title_style=normal_style,
                                color=ui.WRONG, radius=50),
        ],
        sections_space=0, center_space_radius=40, on_event=on_event, width=300, height=320,
    )
    gif = gif_for_level(_level(correct_pct)) if gif_for_level else None
    return ft.Column([
        _heading(t("results.overview")),
        ft.Text(t("results.overview_text", correct=correct, wrong=wrong, total=total),
                color=ui.TEXT),
        ft.Row(wrap=True, spacing=20, run_spacing=20, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
            chart,
            _feedback_card(correct_pct, gif, total if lives_mode else None),
            *([records()] if records else []),
        ]),
    ])


def _species_bar_chart(session_id: int):
    df = db.species_accuracy_for_session(session_id)
    if df.empty:
        return ft.Column([_heading(t("results.per_species")), _empty()])
    names = [display_name(s) for s in df["correct_species"]]
    groups = [
        fch.BarChartGroup(x=i, rods=[fch.BarChartRod(
            from_y=0, to_y=row.accuracy, width=40, color=ui.ACCENT, border_radius=5,
            tooltip=t("results.bar_tooltip", name=names[i], acc=row.accuracy, count=row.total_count))])
        for i, row in enumerate(df.itertuples())
    ]
    chart = fch.BarChart(
        groups=groups,
        border=AXIS_BORDER,
        horizontal_grid_lines=fch.ChartGridLines(interval=10, color=ft.Colors.GREY_700, width=1),
        left_axis=fch.ChartAxis(title=ft.Text(t("results.percent_correct"), style=WHITE_TEXT), title_size=30, label_size=40,
                                labels=[_label(i, i) for i in range(0, 101, 20)]),
        bottom_axis=fch.ChartAxis(label_size=40, labels=[_label(i, n) for i, n in enumerate(names)]),
        max_y=100,
        width=max(800, len(names) * 140),
        height=500,
    )
    return ft.Column([_heading(t("results.per_species")), ft.Row([chart], scroll=ft.ScrollMode.AUTO)])


def _confusion_matrix(page: ft.Page, df: pd.DataFrame, session_species: list[str]):
    matrix = pd.DataFrame(np.zeros((len(session_species),) * 2), index=session_species, columns=session_species)
    if not df.empty:
        cross = pd.crosstab(df["correct_species"], df["selected_species"])
        matrix = matrix.add(cross, fill_value=0)
    png = plots.confusion_matrix_png(matrix, t("results.matrix_x"), t("results.matrix_y"))
    if png is None:
        return ft.Column([_heading(t("results.nav_confusion")), _empty()])

    zoom = ui.info_dialog(page, "Confusion Matrix", ft.Container(
        width=1000, height=800, content=ft.Column([ft.Image(src=png, fit=ft.BoxFit.CONTAIN)],
                                                  scroll=ft.ScrollMode.AUTO)))
    return ft.Column([
        _heading(t("results.confusion_title")),
        ft.Text(t("results.confusion_text"), color=ui.TEXT),
        ft.Row([ft.Image(src=png, width=500, height=500),
                ui.secondary_button(t("results.zoom"), ft.Icons.ZOOM_IN, lambda e: page.show_dialog(zoom))]),
    ])


# ------------------------------------------------------------ Gesamt-Analyse
def _analysis():
    df = db.species_accuracy_all(min_count=10)
    controls = [_heading(t("results.nav_analysis")), ft.Text(t("results.analysis_text"), color=ui.TEXT)]
    if len(df) < 3:
        controls.append(_empty(t("results.top3_missing")))
    else:
        def fmt(rows):
            return ", ".join(t("results.top3_item", name=display_name(r.correct_species), acc=r.accuracy,
                               count=r.total_count) for r in rows.itertuples())
        controls += [
            ft.Text(t("results.best", list=fmt(df.tail(3).iloc[::-1])), color=ui.TEXT),
            ft.Text(t("results.worst", list=fmt(df.head(3))), color=ui.TEXT),
        ]
    png = plots.cumulative_accuracy_png(db.accuracy_per_session(min_count=10), t("results.cum_title"),
                                        t("results.session"), t("results.cum_y"))
    controls.append(ft.Image(src=png, width=700) if png else _empty(t("results.no_session10")))
    return ft.Column(controls)


def _line_chart(xs_labels, ys, y_title, x_title, color, max_y=100):
    return fch.LineChart(
        data_series=[fch.LineChartData(points=[fch.LineChartDataPoint(i, y) for i, y in enumerate(ys)],
                                       stroke_width=3, color=color, point=True)],
        min_y=0, max_y=max_y, min_x=0, max_x=max(len(ys) - 1, 1),
        border=AXIS_BORDER,
        horizontal_grid_lines=fch.ChartGridLines(interval=max(max_y // 5, 1), color=ft.Colors.GREY_700, width=1),
        vertical_grid_lines=fch.ChartGridLines(interval=1, color=ft.Colors.GREY_800, width=1),
        left_axis=fch.ChartAxis(title=ft.Text(y_title, style=WHITE_TEXT), title_size=30, label_size=40,
                                labels=[_label(v, v) for v in range(0, int(max_y) + 1, max(int(max_y) // 5, 1))]),
        bottom_axis=fch.ChartAxis(title=ft.Text(x_title, style=WHITE_TEXT), title_size=30, label_size=40,
                                  labels=[_label(i, x) for i, x in enumerate(xs_labels)]),
        width=800, height=450,
    )


def _species_over_time(page: ft.Page):
    search = ft.TextField(label=t("results.search_label"), width=420)
    holder = ft.Container(width=800, height=480)

    def on_search(e):
        info = lookup_species(search.value or "")
        if not info:
            holder.content = _empty(t("results.not_in_list", name=search.value))
        else:
            df = db.species_accuracy_over_time(scientific_key(info))
            holder.content = (_empty(t("results.no_trend", name=display_name(info))) if df.empty else
                              _line_chart(df["session_id"].tolist(), df["accuracy"].tolist(),
                                          t("results.percent_correct"), t("results.session"), ui.ACCENT))
        holder.update()

    def show_valid(e):
        df = db.species_valid_for_line_chart()
        text = (t("results.valid_none") if df.empty else
                "\n".join(t("results.valid_item", name=display_name(r.correct_species), sessions=r.valid_sessions,
                             audios=r.total_audios) for r in df.itertuples()))
        page.show_dialog(ui.info_dialog(page, t("results.valid_title"),
                                        ft.Column([ft.Text(text)], scroll=ft.ScrollMode.AUTO, height=400)))

    search.on_submit = on_search
    return ft.Column([
        _heading(t("results.trend_title")),
        ft.Row([search, ui.secondary_button(t("results.search"), ft.Icons.SEARCH, on_search),
                ft.IconButton(icon=ft.Icons.INFO_OUTLINE, tooltip=t("results.valid_tooltip"),
                              on_click=show_valid)]),
        holder,
    ])


def _daily():
    df = db.daily_stats()
    if df.empty:
        return ft.Column([_heading(t("results.daily_title")), _empty()])
    holder = ft.Container()
    mode = {"value": "total_audios"}

    def render():
        col = mode["value"]
        max_y = 100 if col == "avg_accuracy" else int(df[col].max() * 1.2) + 1
        holder.content = _line_chart(
            df["day"].tolist(), df[col].tolist(),
            t("results.audio_count") if col == "total_audios" else t("results.percent_correct"), t("results.date"),
            ft.Colors.LIGHT_BLUE_300 if col == "total_audios" else ui.ACCENT, max_y=max_y)

    def toggle(e):
        mode["value"] = "avg_accuracy" if mode["value"] == "total_audios" else "total_audios"
        render()
        holder.update()

    render()
    return ft.Column([_heading(t("results.daily_title")),
                      ui.secondary_button(t("results.daily_toggle"), ft.Icons.SWAP_HORIZ, toggle),
                      holder])


# ------------------------------------------------------------------ Seite
def build_results(page: ft.Page, state: AppState) -> ft.View:
    df = db.session_results(state.session_id)
    df["correct_species"] = df["correct_species"].map(display_name)
    df["selected_species"] = df["selected_species"].map(display_name)
    correct = int(df["is_correct"].sum()) if not df.empty else 0
    wrong = len(df) - correct

    mapping, _ = convert_species_list(QuizSettings.load().species_list)
    session_species = [display_name(s) for s in mapping] or sorted(set(df["correct_species"]))

    # (Label, Icon, Funktion die den Inhalt baut) – Inhalte werden erst beim Anklicken gebaut
    # GIF nur einmal pro Ergebnisseite auslosen, damit es beim Hin- und Herklicken gleich bleibt
    gif_cache: dict[int, str | None] = {}

    def gif_for_level(level: int):
        if level not in gif_cache:
            gif_cache[level] = _level_gif(level)
        return gif_cache[level]

    lives_mode = QuizSettings.load().game_mode == "lives"
    record_state: dict = {}

    def records():
        return _records_card(page, db.list_key(mapping), correct, correct + wrong, state.session_id, record_state)
    pages = [
        (t("results.nav_overview"), ft.Icons.DASHBOARD,
         lambda: _overview(correct, wrong, gif_for_level, lives_mode,
                           records if lives_mode and mapping and correct + wrong > 0 else None)),
        (t("results.nav_species"), ft.Icons.BAR_CHART, lambda: _species_bar_chart(state.session_id)),
        (t("results.nav_confusion"), ft.Icons.GRID_ON, lambda: _confusion_matrix(page, df, session_species)),
        (t("results.nav_analysis"), ft.Icons.INSIGHTS, _analysis),
        (t("results.nav_trend"), ft.Icons.SHOW_CHART, lambda: _species_over_time(page)),
        (t("results.nav_daily"), ft.Icons.CALENDAR_MONTH, _daily),
    ]

    content = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[pages[0][2]()])

    def change_page(e):
        content.controls = [pages[e.control.selected_index][2]()]
        page.update()

    rail = ft.NavigationRail(
        bgcolor=ui.BG_LIGHT,
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        indicator_color=ui.ACCENT,
        on_change=change_page,
        destinations=[ft.NavigationRailDestination(icon=icon, label=label) for label, icon, _ in pages],
    )

    top_bar = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[ui.back_to_menu(page), ui.title(t("results.title")),
                  ui.outlined_button(t("results.play_again"), ft.Icons.REPLAY, ui.nav(page, "/game"))],
    )

    return ft.View(
        route="/results", bgcolor=ui.BG, padding=20,
        controls=[ft.Column(expand=True, controls=[
            top_bar,
            ft.Row(expand=True, vertical_alignment=ft.CrossAxisAlignment.START,
                   controls=[rail, ft.Container(content=content, expand=True, padding=10)]),
        ])],
    )
