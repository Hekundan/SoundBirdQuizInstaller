"""Behebt einen Fehler in flet-cli 1.1.2 (flet pack unter Windows).

flet pack bricht dort ab mit
    ValueError: binary mode doesn't take an encoding argument
weil eine Datei binär UND mit encoding geöffnet wird. Dieses Skript entfernt
das überflüssige encoding in der Build-Umgebung. Mehrfach ausführen schadet nicht.
"""
from pathlib import Path

import flet_cli

# flet_cli ist ein Namespace-Paket (ohne __init__.py), daher __path__ statt __file__
path = Path(list(flet_cli.__path__)[0]) / "__pyinstaller" / "win_utils.py"
text = path.read_text(encoding="utf-8")
broken = 'open(exe_path, "ab", encoding="utf-8")'
if broken in text:
    path.write_text(text.replace(broken, 'open(exe_path, "ab")'), encoding="utf-8")
    print("flet-cli repariert:", path)
else:
    print("flet-cli ist bereits in Ordnung.")
