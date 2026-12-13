"""Gemeinsame Farben und Bausteine, damit alle Seiten gleich aussehen.

Farben hier ändern -> ändert sich überall.
"""
import flet as ft

from .i18n import t

BG = ft.Colors.BLUE_GREY_900
BG_LIGHT = ft.Colors.BLUE_GREY_800
ACCENT = "#3F8F5A"            # gedecktes Waldgrün: die EINZIGE Akzentfarbe
TEXT = ft.Colors.WHITE
TEXT_MUTED = ft.Colors.BLUE_GREY_200

# Neutrale Knöpfe (Antworten im Quiz, Menü): ruhig, Farbe kommt erst durch das Ergebnis
NEUTRAL_BG = "#37474F"
NEUTRAL_BORDER = ft.Colors.BLUE_GREY_400
# Ergebnisfarben: dunkel genug, dass weiße Schrift gut lesbar ist (Kontrast > 4.5:1)
RIGHT = "#2E7D32"
WRONG = "#C62828"
RIGHT_TEXT = ft.Colors.GREEN_300   # für Text auf dunklem Hintergrund
WRONG_TEXT = ft.Colors.RED_300
SKIPPED_TEXT = ft.Colors.AMBER_300
DANGER = ft.Colors.RED_300
DIVIDER = ft.Colors.BLUE_GREY_600

TRANSPARENT_PIXEL = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADElEQVR42mP8/5+hHgAHggJ/PFC2GAAAAABJRU5ErkJggg=="
)


def nav(page: ft.Page, route: str):
    """Event-Handler, der zu einer anderen Seite wechselt (page.go gibt es nicht mehr)."""
    async def handler(e=None):
        await page.push_route(route)
    return handler


def outlined_button(text, icon, on_click, **kwargs) -> ft.OutlinedButton:
    return ft.OutlinedButton(
        content=text,
        icon=icon,
        icon_color=TEXT,
        style=ft.ButtonStyle(color={ft.ControlState.DEFAULT: TEXT, ft.ControlState.DISABLED: ft.Colors.GREY}),
        on_click=on_click,
        **kwargs,
    )


def primary_button(text, icon, on_click, **kwargs) -> ft.Button:
    return ft.Button(
        content=text,
        icon=icon,
        style=ft.ButtonStyle(
            bgcolor={ft.ControlState.DEFAULT: ACCENT, ft.ControlState.DISABLED: ft.Colors.GREY_700},
            color={ft.ControlState.DEFAULT: TEXT, ft.ControlState.DISABLED: ft.Colors.GREY_400},
            icon_color={ft.ControlState.DEFAULT: TEXT, ft.ControlState.DISABLED: ft.Colors.GREY_400},
        ),
        on_click=on_click,
        **kwargs,
    )


def secondary_button(text, icon, on_click, **kwargs) -> ft.Button:
    """Ruhiger Knopf (dunkelgrau mit Rand), z.B. im Startmenü."""
    return ft.Button(
        content=text,
        icon=icon,
        style=ft.ButtonStyle(
            bgcolor={ft.ControlState.DEFAULT: NEUTRAL_BG, ft.ControlState.HOVERED: ft.Colors.BLUE_GREY_700},
            color=TEXT,
            icon_color=TEXT,
            side=ft.BorderSide(1, NEUTRAL_BORDER),
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
        on_click=on_click,
        **kwargs,
    )


def danger_button(text, icon, on_click, **kwargs) -> ft.OutlinedButton:
    """Für Aktionen, die etwas löschen: rot statt grün."""
    return ft.OutlinedButton(
        content=text,
        icon=icon,
        icon_color=DANGER,
        style=ft.ButtonStyle(color=DANGER, side=ft.BorderSide(1, DANGER)),
        on_click=on_click,
        **kwargs,
    )


def divider() -> ft.Divider:
    return ft.Divider(height=24, thickness=1, color=DIVIDER)


def title(text, style=ft.TextThemeStyle.HEADLINE_MEDIUM) -> ft.Text:
    return ft.Text(text, theme_style=style, color=TEXT, weight=ft.FontWeight.BOLD)


def back_to_menu(page: ft.Page, on_click=None) -> ft.OutlinedButton:
    return outlined_button(t("back_to_menu"), ft.Icons.MENU, on_click or nav(page, "/"))


def info_dialog(page: ft.Page, heading: str, content) -> ft.AlertDialog:
    if isinstance(content, str):
        content = ft.Text(content)
    return ft.AlertDialog(
        title=ft.Text(heading),
        content=content,
        actions=[ft.TextButton(t("close"), on_click=lambda e: page.pop_dialog())],
        actions_alignment=ft.MainAxisAlignment.END,
    )


def snack(page: ft.Page, text: str) -> None:
    page.show_dialog(ft.SnackBar(ft.Text(text)))
