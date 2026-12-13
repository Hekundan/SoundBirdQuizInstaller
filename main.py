"""Sound-BirdQuiz – Start mit:  python main.py   (oder: flet run main.py)"""
import flet as ft

from vogelquiz.app import main
from vogelquiz.config import ASSETS_DIR

if __name__ == "__main__":
    from vogelquiz import flet_client
    flet_client.prepare()        # erster Start: Flet-Fenster herunterladen/entpacken, mit Wiederholung
    ft.run(main, assets_dir=str(ASSETS_DIR))
