"""Die eigentliche Quiz-Seite.

Audio läuft jetzt über flet-audio statt VLC: keine VLC-Installation mehr nötig.
"""
import asyncio
import random

import flet as ft
import flet_audio as fa

from .. import db, ui
from ..config import get_max_length, get_media_size, get_min_quality
from ..i18n import t
from ..species import convert_species_list
from ..state import AppState, QuizSettings
from ..wiki_images import cache_bird_image, cache_bird_images, is_cached, load_bird_image, load_image_metadata
from ..xenocanto import XenoCantoError, download_audio, get_random_recording

BTN_DEFAULT = ui.NEUTRAL_BG   # neutral, bis geantwortet wurde
BTN_RIGHT = ui.RIGHT
BTN_WRONG = ui.WRONG
DIMMED = 0.45                  # nicht beteiligte Antworten nach dem Auflösen

# Tastenkürzel: Flet meldet je nach System "1" oder "Numpad 1", " " oder "Space" usw.
KEYS_REPEAT = {" ", "Space"}
KEYS_NEXT = {"Enter", "Numpad Enter"}
KEYS_PREV = {"Arrow Left", "Arrow Up", "ArrowLeft", "ArrowUp"}
KEYS_FWD = {"Arrow Right", "Arrow Down", "ArrowRight", "ArrowDown"}
# Taste für jede Antwort, in dieser Reihenfolge: 1–9, 0, dann A–Z (also bis zu 36 Arten).
# Bei noch mehr Arten geht der Rest mit den Pfeiltasten + Enter.
ANSWER_KEYS = "1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Größe von Spektrogramm/Vogelbild, einstellbar unter "Neue Einstellungen"
MEDIA_SIZES = {"small": (480, 200), "medium": (720, 280), "large": (960, 380)}

MAX_LIVES = 3              # Spielmodus "lives": so viele Fehler sind erlaubt
GAME_OVER_DELAY = 2.5      # Sekunden, bis nach dem letzten Fehler die Ergebnisse kommen


class GameView:
    def __init__(self, page: ft.Page, state: AppState):
        self.page = page
        self.state = state
        self.settings = QuizSettings.load()
        self.species_mapping, _ = convert_species_list(self.settings.species_list)
        self.selected_species = list(self.species_mapping)

        self.session_id = db.next_session_id()
        state.session_id = self.session_id
        self.answer_submitted = False
        self.answer_locked = True   # erst freigeben, wenn eine Aufnahme da ist
        self.correct_count = 0
        self.answered_count = 0
        self.round = 1
        self.cursor: int | None = None    # per Pfeiltaste markierte Antwort
        self.lives_mode = self.settings.game_mode == "lives"
        self.lives = MAX_LIVES
        self.game_over = False
        self.correct_species = None
        self.current_audio = None
        self.audio: fa.Audio | None = None
        self.prefetch_task: asyncio.Task | None = None
        self._tasks: set[asyncio.Task] = set()

        self._build_controls()

    # ------------------------------------------------------------------ UI
    def _build_controls(self):
        self.round_label = ft.Text(t("game.round", n=self.round), theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ui.TEXT)
        self.score_label = ft.Text(t("game.score", correct=0, total=0), theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                                   color=ui.TEXT_MUTED)
        self.feedback_text = ft.Text("", theme_style=ft.TextThemeStyle.TITLE_MEDIUM)
        media_width, media_height = MEDIA_SIZES[get_media_size()]
        self.media_image = ft.Image(src=ui.TRANSPARENT_PIXEL, width=media_width, height=media_height,
                                    fit=ft.BoxFit.CONTAIN, border_radius=5)
        self.zoom_src = None   # was beim Klick groß gezeigt wird (Spektrogramm in hoher Auflösung bzw. Vogelbild)
        self.media_box = ft.Container(content=self.media_image, on_click=self._zoom, tooltip=t("game.zoom_tooltip"),
                                      ink=False)

        # Audio-Fortschritt: Balken + "0:12 / 0:35"
        self.audio_bar = ft.ProgressBar(value=0, width=media_width - 110, color=ui.ACCENT,
                                        bgcolor=ui.NEUTRAL_BG, border_radius=4)
        self.audio_time = ft.Text("0:00 / 0:00", size=12, color=ui.TEXT_MUTED, width=100,
                                  text_align=ft.TextAlign.RIGHT)
        self.audio_duration_ms = 0
        self.copyright_info = ft.IconButton(icon=ft.Icons.COPYRIGHT_OUTLINED, icon_size=18,
                                            icon_color=ft.Colors.GREY, tooltip=t("game.copyright_tooltip"))

        self.species_buttons: list[ft.Button] = []
        for index, (scientific, display) in enumerate(self.species_mapping.items()):
            # Kleines Zeichen vor dem Namen = Taste auf der Tastatur (1–9, 0, A–Z)
            label = ft.Row(tight=True, spacing=8, controls=[ft.Text(display, size=16)])
            if index < len(ANSWER_KEYS):
                label.controls.insert(0, ft.Text(ANSWER_KEYS[index], size=12, color=ui.TEXT_MUTED))
            self.species_buttons.append(ft.Button(
                content=label,
                data=scientific,
                bgcolor=BTN_DEFAULT,
                color=ui.TEXT,
                height=48,
                style=self._button_style(False),
                on_click=self._answer_handler(scientific),
            ))
        self.buttons_row = ft.Row(controls=self.species_buttons, wrap=True, spacing=10, run_spacing=10,
                                  alignment=ft.MainAxisAlignment.CENTER, width=900)

        # Leben (nur im Modus "3 Leben" sichtbar)
        self.hearts = [ft.Icon(ft.Icons.FAVORITE, size=22, color=ui.WRONG_TEXT) for _ in range(MAX_LIVES)]
        self.lives_row = ft.Row(tight=True, spacing=2, visible=self.lives_mode, tooltip=t("game.lives_left"),
                                controls=self.hearts)

        self.next_button = ui.primary_button(t("game.next"), ft.Icons.ARROW_FORWARD, self.next_round,
                                             width=200, disabled=True)
        self.skip_button = ui.primary_button(t("game.skip"), ft.Icons.SKIP_NEXT, self.skip_round, width=200)

        top_bar = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ui.back_to_menu(self.page),
                ui.outlined_button(t("game.end"), ft.Icons.STOP, self.end_game),
            ],
        )

        main = ft.Column(
            spacing=12,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                top_bar,
                ui.title(t("game.question"), ft.TextThemeStyle.HEADLINE_LARGE),
                ft.Row(tight=True, spacing=8, controls=[
                    self.round_label,
                    ft.Text("·", theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ui.TEXT_MUTED),
                    self.score_label,
                    ft.Container(width=8),
                    self.lives_row]),
                ui.outlined_button(t("game.repeat"), ft.Icons.VOLUME_UP, self.repeat_audio),
                ft.Row(tight=True, spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                       controls=[self.audio_bar, self.audio_time]),
                self.media_box,
                self.copyright_info,
                self.buttons_row,
                self.feedback_text,
                ft.Row(spacing=20, alignment=ft.MainAxisAlignment.CENTER,
                       controls=[self.skip_button, self.next_button]),
                ft.Text(t("game.shortcuts"), size=12, color=ui.TEXT_MUTED),
            ],
        )

        self.splash = ft.Container(
            expand=True,
            visible=False,
            bgcolor=ft.Colors.with_opacity(0.92, ui.BG),
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[ft.ProgressRing(width=80, height=80, color=ui.TEXT),
                          ft.Text(t("game.loading"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL,
                                  color=ui.TEXT)],
            ),
        )

        self.no_answer_dialog = ui.info_dialog(
            self.page, t("game.notice"), t("game.need_answer"))

        self.view = ft.View(route="/game", bgcolor=ui.BG, padding=20,
                            controls=[ft.Stack(expand=True, controls=[main, self.splash])])

    def _background(self, coro):
        # Referenz behalten, sonst kann Python die Hintergrundaufgabe vorzeitig wegräumen
        task = asyncio.create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def _answer_handler(self, scientific: str):
        # Eigene async-Funktion pro Button (ein lambda würde die Coroutine nie ausführen)
        async def handler(e):
            await self.check_answer(scientific)
        return handler

    @staticmethod
    def _button_style(highlight: bool) -> ft.ButtonStyle:
        # Markierte Antwort (Pfeiltasten) bekommt einen dicken grünen Rand
        return ft.ButtonStyle(side=ft.BorderSide(3, ui.ACCENT) if highlight else ft.BorderSide(1, ui.NEUTRAL_BORDER),
                              shape=ft.RoundedRectangleBorder(radius=10),
                              padding=ft.Padding.symmetric(horizontal=18))

    def _set_cursor(self, index: int | None):
        if self.cursor is not None and self.cursor < len(self.species_buttons):
            self.species_buttons[self.cursor].style = self._button_style(False)
        self.cursor = index
        if index is not None:
            self.species_buttons[index].style = self._button_style(True)

    def _answers_open(self) -> bool:
        return bool(self.correct_species) and not self.answer_locked

    async def _on_key(self, e: ft.KeyboardEvent):
        if e.ctrl or e.alt or e.meta or self.splash.visible or self.game_over:
            return
        key = e.key[len("Numpad "):] if e.key.startswith("Numpad ") and e.key[-1].isdigit() else e.key
        key = key.upper() if len(key) == 1 else key
        n = len(self.species_buttons)

        if len(key) == 1 and key in ANSWER_KEYS[:n]:
            if self._answers_open():
                await self.check_answer(self.species_buttons[ANSWER_KEYS.index(key)].data)
        elif key in KEYS_REPEAT:
            await self.repeat_audio()
        elif (key in KEYS_PREV or key in KEYS_FWD) and self._answers_open() and n:
            step = -1 if key in KEYS_PREV else 1
            self._set_cursor(0 if self.cursor is None else (self.cursor + step) % n)
            self.page.update()
        elif key in KEYS_NEXT:
            if self._answers_open() and self.cursor is not None:
                await self.check_answer(self.species_buttons[self.cursor].data)
            elif not self.next_button.disabled:
                await self.next_round()

    def _set_buttons_enabled(self, enabled: bool):
        for btn in self.species_buttons:
            btn.disabled = not enabled

    # ------------------------------------------------------------ Ablauf
    async def start(self):
        """Wird aufgerufen, sobald die Seite sichtbar ist."""
        self.page.on_keyboard_event = self._on_key
        if not self.selected_species:
            self.feedback_text.value = t("game.no_species")
            self.feedback_text.color = ui.SKIPPED_TEXT
            self.skip_button.disabled = True
            self.page.update()
            return
        if self.settings.show_images:
            # Bilder im Hintergrund laden, damit die Oberfläche nicht einfriert
            self._background(asyncio.to_thread(cache_bird_images, self.selected_species))
        await self.start_new_round()

    async def _load_recording(self):
        scientific = random.choice(self.selected_species)
        recording = await get_random_recording(scientific, self.settings.sound_type,
                                               self.settings.Geschlecht, self.settings.Lifestage,
                                               min_quality=get_min_quality(), max_seconds=get_max_length())
        if recording:
            # Ganze Datei vorab laden: gestreamte Audios brachen sonst manchmal nach ~1 s ab
            recording["audio_bytes"] = await download_audio(recording["audio_url"], recording.get("id", ""))
        return recording

    async def start_new_round(self):
        self.answer_locked = True
        self.splash.visible = True
        self._set_buttons_enabled(False)
        self.skip_button.disabled = True
        self.next_button.disabled = True
        self.page.update()

        try:
            if self.prefetch_task is not None:
                recording = await self.prefetch_task   # schon vorgeladen (oder gleich fertig)
                self.prefetch_task = None
            else:
                recording = await self._load_recording()
        except XenoCantoError as err:
            recording, error = None, str(err)
        except Exception as err:  # Netzwerkfehler usw.
            recording, error = None, t("game.load_error", err=err)
        else:
            error = None

        self.splash.visible = False
        if not recording:
            self.feedback_text.value = error or t("game.no_recording")
            self.feedback_text.color = ui.SKIPPED_TEXT
            self.next_button.disabled = False   # "Weiter" probiert es erneut
            self.page.update()
            return

        # Komplett geladene Datei bevorzugen, sonst (Download gescheitert) wie früher streamen
        self.current_audio = recording.get("audio_bytes") or recording["audio_url"]
        self.correct_species = recording["correct_species"]
        self.recording = recording
        self.copyright_info.tooltip = recording["copyright_info"]
        if self.settings.show_spectrogram and recording.get("sonogram_url"):
            self.media_image.src = recording["sonogram_url"]
            self.zoom_src = recording.get("sonogram_large_url") or recording["sonogram_url"]
        else:
            self.media_image.src = ui.TRANSPARENT_PIXEL
            self.zoom_src = None
        self._set_buttons_enabled(True)
        self.answer_locked = False
        self.skip_button.disabled = False
        self.page.update()

        await self.play_audio()
        # Nächste Aufnahme schon im Hintergrund holen
        self.prefetch_task = asyncio.create_task(self._load_recording())

    # -------------------------------------------------------------- Audio
    async def play_audio(self):
        await self._release_audio()
        if not self.current_audio:
            return
        # Referenz in self.audio behalten, sonst räumt Flet den Player weg
        self._reset_audio_bar()
        self.audio = fa.Audio(src=self.current_audio, autoplay=True,
                              on_duration_change=self._on_duration, on_position_change=self._on_position)

    # ------------------------------------------------------ Audio-Anzeige
    @staticmethod
    def _fmt(ms: int) -> str:
        sec = max(0, int(ms // 1000))
        return f"{sec // 60}:{sec % 60:02d}"

    def _reset_audio_bar(self):
        self.audio_duration_ms = 0
        self.audio_bar.value = 0
        self.audio_time.value = "0:00 / 0:00"

    def _on_duration(self, e):
        self.audio_duration_ms = e.duration.in_milliseconds if e.duration else 0
        self.audio_time.value = f"0:00 / {self._fmt(self.audio_duration_ms)}"
        self.audio_time.update()

    def _on_position(self, e):
        if not self.audio_duration_ms:
            return
        self.audio_bar.value = min(1, e.position / self.audio_duration_ms)
        self.audio_time.value = f"{self._fmt(e.position)} / {self._fmt(self.audio_duration_ms)}"
        self.audio_bar.update()
        self.audio_time.update()

    async def repeat_audio(self, e=None):
        self.audio_bar.value = 0
        if self.audio is None:
            await self.play_audio()
            return
        try:
            await self.audio.play()   # startet wieder bei 0
        except Exception:
            await self.play_audio()

    async def _release_audio(self):
        if self.audio is not None:
            try:
                await self.audio.release()
            except Exception:
                pass
            self.audio = None

    async def stop(self):
        """Seite verlassen: Audio aus, Vorladen abbrechen, Tastenkürzel abmelden."""
        if self.page.on_keyboard_event == self._on_key:
            self.page.on_keyboard_event = None
        if self.prefetch_task is not None:
            self.prefetch_task.cancel()
        await self._release_audio()

    # ------------------------------------------------------------ Antworten
    async def check_answer(self, selected: str):
        if not self.correct_species or self.answer_locked:
            return
        self.answer_locked = True   # verhindert doppelte Antwort (Klick + Taste)
        await self._release_audio()
        is_correct = selected == self.correct_species

        for btn in self.species_buttons:
            btn.disabled = True
            self._mark(btn, selected)

        db.save_result(self.session_id, self.correct_species, selected, is_correct)
        self.answer_submitted = True
        self.answered_count += 1
        self.correct_count += int(is_correct)
        self.score_label.value = t("game.score", correct=self.correct_count, total=self.answered_count)
        self._set_cursor(None)

        correct_display = self.species_mapping.get(self.correct_species, self.correct_species)
        if is_correct:
            self.feedback_text.value, self.feedback_text.color = t("game.correct"), ui.RIGHT_TEXT
        else:
            self.feedback_text.value, self.feedback_text.color = t("game.wrong", name=correct_display), ui.WRONG_TEXT

        self._show_bird_image()
        self.skip_button.disabled = True
        self.next_button.disabled = False
        if not is_correct:
            self._lose_life()
        self.page.update()
        if self.game_over:
            await self._finish_after_game_over()

    # ------------------------------------------------------------ 3 Leben
    def _lose_life(self):
        if not self.lives_mode:
            return
        self.lives -= 1
        for i, heart in enumerate(self.hearts):
            alive = i < self.lives
            heart.icon = ft.Icons.FAVORITE if alive else ft.Icons.FAVORITE_BORDER
            heart.color = ui.WRONG_TEXT if alive else ui.TEXT_MUTED
        if self.lives <= 0:
            self.game_over = True
            self.next_button.disabled = True
            self.skip_button.disabled = True
            self.feedback_text.value = f"{self.feedback_text.value}  {t('game.game_over')}"

    async def _finish_after_game_over(self):
        """Kurz die Auflösung zeigen, dann automatisch zu den Ergebnissen."""
        await asyncio.sleep(GAME_OVER_DELAY)
        if self.state.current_game is self:   # Spieler hat die Seite nicht inzwischen verlassen
            await self.page.push_route("/results")

    def _mark(self, btn: ft.Button, selected: str | None):
        """Richtig = grün mit Haken, falsch gewählt = rot mit Kreuz, Rest wird blass."""
        if btn.data == self.correct_species:
            btn.bgcolor, btn.icon, btn.opacity = BTN_RIGHT, ft.Icons.CHECK_CIRCLE, 1
        elif btn.data == selected:
            btn.bgcolor, btn.icon, btn.opacity = BTN_WRONG, ft.Icons.CANCEL, 1
        else:
            btn.opacity = DIMMED
        btn.icon_color = ui.TEXT

    def _zoom(self, e=None):
        if not self.zoom_src or self.media_image.src == ui.TRANSPARENT_PIXEL:
            return
        self.page.show_dialog(ui.info_dialog(self.page, "", ft.Container(
            width=1100, height=560, content=ft.Image(src=self.zoom_src, fit=ft.BoxFit.CONTAIN))))

    def _show_bird_image(self):
        if not self.settings.show_images:
            return
        if not is_cached(self.correct_species):
            # Noch nicht im Cache: diese Art jetzt gezielt laden und danach anzeigen
            self._background(self._load_and_show(self.correct_species))
            return
        self._apply_bird_image(self.correct_species)

    async def _load_and_show(self, species: str):
        if await asyncio.to_thread(cache_bird_image, species) and species == self.correct_species:
            self._apply_bird_image(species)
            self.page.update()

    def _apply_bird_image(self, species: str):
        image = load_bird_image(species)
        if image:
            self.media_image.src = image
            self.zoom_src = image
            meta = load_image_metadata(species)
            # Angaben zur Aufnahme behalten, Bildnachweis darunter
            audio_info = (getattr(self, "recording", None) or {}).get("copyright_info", "")
            picture = t("game.picture_by", author=meta.get("author"), license=meta.get("license"))
            self.copyright_info.tooltip = f"{audio_info}\n\n{picture}" if audio_info else picture

    async def skip_round(self, e=None):
        if self.answer_locked:
            return
        self.answer_locked = True
        await self._release_audio()
        self._set_buttons_enabled(False)
        correct_display = self.species_mapping.get(self.correct_species, self.correct_species)
        self.feedback_text.value = t("game.skipped", name=correct_display)
        self.feedback_text.color = ui.SKIPPED_TEXT
        for btn in self.species_buttons:
            self._mark(btn, None)
        self._set_cursor(None)
        self._show_bird_image()
        self.skip_button.disabled = True
        self.next_button.disabled = False
        self.page.update()   # Überspringen kostet kein Leben und zählt nicht als Runde

    async def next_round(self, e=None):
        if self.game_over:
            return
        await self._release_audio()
        self.media_image.src = ui.TRANSPARENT_PIXEL
        self.zoom_src = None
        self.feedback_text.value = ""
        for btn in self.species_buttons:
            btn.bgcolor, btn.icon, btn.opacity = BTN_DEFAULT, None, 1
        # Runde = beantwortete Runden + 1, übersprungene zählen also nicht mit
        self.round = self.answered_count + 1
        self.round_label.value = t("game.round", n=self.round)
        self.correct_species = None
        await self.start_new_round()

    async def end_game(self, e=None):
        if not self.answer_submitted:
            await self._release_audio()
            self.page.show_dialog(self.no_answer_dialog)
            return
        await self.page.push_route("/results")
