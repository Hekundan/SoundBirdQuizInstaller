"""Einstiegspunkt der Oberfläche: Routing zwischen den Seiten."""
import flet as ft

from . import db, ui
from .state import AppState
from .views.game import GameView
from .views.menu import build_menu
from .views.overall import build_overall
from .views.results import build_results
from .views.settings import build_settings


def main(page: ft.Page):
    page.title = "Sound-BirdQuiz"
    page.bgcolor = ui.BG
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = ft.Theme(color_scheme_seed=ui.ACCENT)
    page.dark_theme = ft.Theme(color_scheme_seed=ui.ACCENT)
    # Mindestgröße: kleiner lässt sich das Fenster nicht ziehen, damit nichts verschwindet
    page.window.min_width = 1000
    page.window.min_height = 680
    if (page.window.width or 0) < 1000 or (page.window.height or 0) < 680:
        page.window.width, page.window.height = 1280, 800

    db.init_db()
    state = AppState()

    def route_change(e=None):
        # Laufendes Spiel verlassen -> Audio stoppen
        if state.current_game is not None and page.route != "/game":
            page.run_task(state.current_game.stop)
            state.current_game = None

        page.views.clear()
        if page.route == "/settings":
            page.views.append(build_settings(page))
        elif page.route == "/game":
            game = GameView(page, state)
            state.current_game = game
            page.views.append(game.view)
        elif page.route == "/results":
            page.views.append(build_results(page, state))
        elif page.route == "/overall_setting":
            page.views.append(build_overall(page, refresh=route_change))
        else:
            page.views.append(build_menu(page))
        page.update()

        if page.route == "/game":
            page.run_task(state.current_game.start)

    page.on_route_change = route_change
    route_change()
