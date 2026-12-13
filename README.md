# Sound-BirdQuiz 🐦

Ein Quiz für Vogelstimmen: Das Programm spielt Aufnahmen von [xeno-canto.org](https://xeno-canto.org)
ab, und du rätst, welche Art singt oder ruft. Es gibt eigene Artenlisten, vorgefertigte Listen nach
Lebensraum und Artengruppe, einen Spielmodus mit 3 Leben, Rekordlisten, Statistiken und
sechs Sprachen (Deutsch, Englisch, Italienisch, Spanisch, Französisch, Portugiesisch).

Ein Spaß-Projekt von L. Griem und J. Pieper.

---

## Was du brauchst

| | |
|---|---|
| **Windows 10/11** oder **Linux** | Linux getestet mit Ubuntu 24.04 (22.04, Debian 12, Mint gehen auch) |
| **Python 3.12** | 3.10 bis 3.14 gehen auch |
| **Internet** | für die Installation und für die Aufnahmen |
| **Xeno-Canto API-Key** | kostenlos, siehe Installation Schritt 4 |

Alle Python-Pakete stehen in `requirements.txt` und werden bei der Einrichtung automatisch installiert:
`flet 1.1.2`, `flet-desktop`, `flet-audio`, `flet-charts` (Oberfläche, Ton, Diagramme),
`pandas`, `numpy`, `matplotlib`, `seaborn` (Auswertung), `requests`, `aiohttp`, `beautifulsoup4` (Internet).

**Herunterladen:** Oben auf GitHub auf den grünen Knopf **Code → Download ZIP** klicken und entpacken
(oder `git clone`, wer Git kennt).

| Datei | Wofür |
|---|---|
| `Einrichten.bat`, `Vogelquiz_starten.bat`, `build_exe.bat` | Windows |
| `einrichten.sh`, `starten.sh` | Linux |
| `main.py`, `vogelquiz/`, `data/`, `assets/` | das Quiz selbst (für alle Systeme gleich) |

---

## Installation unter Windows (einmalig)

### Schritt 1: Python installieren
1. Python 3.12 von <https://www.python.org/downloads/windows/> herunterladen („Windows installer (64-bit)“).
2. Beim Installieren **ganz unten den Haken setzen: „Add python.exe to PATH“**, dann „Install Now“.

### Schritt 2: Quiz einrichten
**Einfach:** Im Quiz-Ordner doppelt auf **`Einrichten.bat`** klicken und warten, bis
„Fertig“ erscheint (ein paar Minuten).

**Oder von Hand** (Eingabeaufforderung im Ordner öffnen: im Explorer oben in die Adresszeile
`cmd` tippen, Enter):
```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Schritt 3: Quiz starten
Doppelklick auf **`Vogelquiz_starten.bat`**
(oder von Hand: `.venv\Scripts\activate` und dann `python main.py`).

Tipp: Rechtsklick auf `Vogelquiz_starten.bat` → „Senden an“ → „Desktop (Verknüpfung erstellen)“.

### Schritt 4: Xeno-Canto API-Key eintragen
Ohne Key gibt es keine Aufnahmen.
1. Auf <https://xeno-canto.org> kostenlos registrieren und einloggen.
2. Oben auf deinen Namen bzw. „Account“ klicken, dort steht der **API-Key**. Kopieren.
3. Im Quiz: Startmenü → **Zahnrad unten links** → „Xeno-Canto“ → Key einfügen → **Speichern**.

Fertig! 🎉

---

## Installation unter Linux / Ubuntu (einmalig)

Alle Befehle kommen ins **Terminal** (Strg + Alt + T). Den Ordner `Sound-BirdQuiz` zuerst
irgendwo hin kopieren, z. B. in den Persönlichen Ordner, und im Terminal hineinwechseln:
```bash
cd ~/Sound-BirdQuiz
```

### Schritt 1: Systempakete installieren
**Ubuntu 24.04 / Debian 12 / Linux Mint 22:**
```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip libmpv2 libgstreamer-plugins-base1.0-0 gstreamer1.0-plugins-good libsecret-1-0
```
**Ubuntu 22.04 / Linux Mint 21:** genauso, nur `libmpv1` statt `libmpv2`.

Wozu: `python3-venv` und `python3-pip` für die Python-Umgebung, `libmpv` und GStreamer für den Ton,
`libsecret` braucht das Programmfenster.

### Schritt 2: Quiz einrichten
```bash
bash einrichten.sh
```
Das dauert ein paar Minuten, bis „Fertig“ erscheint.

**Oder von Hand:**
```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

### Schritt 3: Quiz starten
```bash
bash starten.sh
```
Beim **allerersten Start** lädt Flet einmalig sein Programmfenster aus dem Internet (ca. 100 MB),
deshalb dauert der erste Start etwas länger.

### Schritt 4: Xeno-Canto API-Key eintragen
Ohne Key gibt es keine Aufnahmen.
1. Auf <https://xeno-canto.org> kostenlos registrieren und einloggen.
2. Oben auf deinen Namen bzw. „Account“ klicken, dort steht der **API-Key**. Kopieren.
3. Im Quiz: Startmenü → **Zahnrad unten links** → „Xeno-Canto“ → Key einfügen → **Speichern**.

Fertig! 🎉

---

## Kurze Bedienung

- **Quiz mit neuen Einstellungen:** Arten eintippen (Komma getrennt, in jeder Sprache oder
  wissenschaftlich) oder unter „Liste auswählen“ eine fertige Liste nehmen. Dort gibt es auch
  „Meine Fehlerarten“ (die Arten, die du am häufigsten verwechselst).
- **Spielmodus:** „Freies Üben“ oder „3 Leben“ (nach dem 3. Fehler ist Schluss, mit Rekordliste).
- **Im Quiz:** Tasten **1–9, 0, A–Z** wählen eine Antwort, **Pfeile + Enter** gehen auch,
  **Leertaste** spielt die Aufnahme nochmal, **Enter** geht weiter. Maus über das **©** zeigt,
  wo und wann die Aufnahme gemacht wurde.
- **Zahnrad (Grundeinstellungen):** Sprache, Mindestqualität und maximale Länge der Aufnahmen,
  Größe des Spektrogramms, Statistik und Rekorde löschen.

## Eigene Bilder (optional)

- **Startmenü-Bilder:** `.jpg`/`.png` nach `assets/images/menu/` legen.
- **GIFs auf der Ergebnisseite:** nach `assets/images/results/level_1/` (unter 30 % richtig) bis
  `level_5/` (ab 90 %) legen. Mehrere pro Ordner werden zufällig gezeigt.

## Wo liegen meine Daten?

Das Programm legt beim ersten Start selbst an:
- `data/user/` mit deinen Ergebnissen, Rekorden, Einstellungen und dem API-Key,
- `cache/` mit geladenen Bildern und Aufnahmen (darf jederzeit gelöscht werden).

Diese Ordner gehören nur dir. Gibst du das Quiz weiter, lass sie weg (bei GitHub passiert das
automatisch über `.gitignore`).

---

## Wenn etwas nicht klappt

### Windows

| Problem | Lösung |
|---|---|
| `py` bzw. „Python wurde nicht gefunden“ | Python ist nicht installiert oder der Haken „Add python.exe to PATH“ fehlte. Installer nochmal starten → „Modify“ oder neu installieren. |
| Meldung zu „Ausführungsrichtlinien“ beim `activate` | Du bist in der PowerShell. Einfach `cmd` tippen, Enter, und nochmal. |
| `No module named ...` | Die Umgebung ist nicht aktiv (vorne muss `(.venv)` stehen) oder Schritt 2 ist nicht durchgelaufen. `Einrichten.bat` nochmal starten. |
| Fenster öffnet sich nicht | `Einrichten.bat` nochmal starten. Hilft das nicht: Ordner nicht aus dem ZIP heraus starten, sondern vorher entpacken („Alle extrahieren“). |
| Beim ersten Start: `PermissionError: [WinError 5] Zugriff verweigert: …\.flet\client\flet-desktop-…` | Beim ersten Start lädt Flet sein Programmfenster herunter und entpackt es. Der Virenscanner sperrt die neuen Dateien manchmal kurz. Das Quiz versucht es jetzt selbst bis zu 4-mal. Klappt es trotzdem nicht: alle Quiz-Fenster schließen, den Ordner `%USERPROFILE%\.flet\client` löschen (in die Explorer-Adresszeile eintippen) und `Vogelquiz_starten.bat` nochmal starten. Nicht mehrmals gleichzeitig doppelklicken. |
| Welche Python-Version? | Am besten 3.12. 3.10 bis 3.14 funktionieren auch (mit 3.14 getestet). Sind mehrere installiert, nimmt `Einrichten.bat` automatisch 3.12. Wer die Version wechseln will: Ordner `.venv` löschen und `Einrichten.bat` nochmal starten. |
| Keine Aufnahmen / Fehler von Xeno-Canto | API-Key fehlt oder ist falsch (Schritt 4). Internet prüfen. Xeno-Canto ist manchmal überlastet, dann kurz warten. |
| Kein Ton | Ausgabegerät in Windows prüfen. Bei „Windows N“: Einstellungen → Apps → Optionale Features → „Media Feature Pack“ installieren. |
| Viele Fehler beim Laden von Vogelbildern | Wikipedia bremst zu viele Anfragen. Kurz warten, geladene Bilder werden gespeichert. |
| Ordner liegt in OneDrive und es hakt | Den Ordner z.B. nach `C:\Sound-BirdQuiz` verschieben. |

### Linux

| Problem | Lösung |
|---|---|
| `error while loading shared libraries: libmpv.so…` oder `libsecret…` | Schritt 1 fehlt oder war unvollständig. Den `sudo apt install …`-Befehl nochmal ausführen. |
| `PermissionError: [Errno 13] Permission denied: …/data/user` | Der Ordner gehört nicht dir oder hat keine Schreibrechte (passiert nach Kopieren mit `sudo` oder vom USB-Stick). Einmal `sudo chown -R $USER:$USER ~/Sound-BirdQuiz` und `chmod -R u+rwX ~/Sound-BirdQuiz` ausführen (Pfad anpassen). Liegt der Ordner auf einem Stick oder einer Windows-Partition: erst in den Persönlichen Ordner kopieren. `einrichten.sh` und `starten.sh` prüfen das jetzt selbst und sagen, was zu tun ist. |
| Im Terminal steht vorne `(base)` (Conda/Miniconda/Anaconda ist aktiv) | Das stört meist nicht, weil das Quiz sein eigenes Python in `.venv` benutzt. `einrichten.sh` nimmt dann automatisch das Python von Ubuntu. Gibt es trotzdem Probleme: `conda deactivate`, den Ordner `.venv` löschen (`rm -rf .venv`) und `bash einrichten.sh` nochmal starten. |
| `ensurepip is not available` bzw. `venv` geht nicht | `sudo apt install python3-venv python3-pip`, dann `bash einrichten.sh` nochmal. |
| `Permission denied` bei `./einrichten.sh` | Mit `bash einrichten.sh` starten, dann braucht die Datei keine Ausführungsrechte. |
| `No module named ...` | Schritt 2 ist nicht durchgelaufen. `bash einrichten.sh` nochmal starten. |
| Fenster öffnet sich, aber kein Ton | `gstreamer1.0-plugins-good` aus Schritt 1 fehlt, oder die Lautstärke/das Ausgabegerät in den Systemeinstellungen prüfen. |
| Keine Aufnahmen / Fehler von Xeno-Canto | API-Key fehlt oder ist falsch (Schritt 4). Internet prüfen. Xeno-Canto ist manchmal überlastet, dann kurz warten. |
| Viele Fehler beim Laden von Vogelbildern | Wikipedia bremst zu viele Anfragen. Kurz warten, geladene Bilder werden gespeichert. |
| Ordner kam per USB-Stick und Skripte laufen nicht | Den Ordner erst vom Stick in den Persönlichen Ordner kopieren und dort starten. |

## Extras

### Linux: Startsymbol (optional)

Wer das Quiz ohne Terminal starten möchte, legt eine Datei `~/.local/share/applications/sound-birdquiz.desktop` an:
```ini
[Desktop Entry]
Type=Application
Name=Sound-BirdQuiz
Exec=bash -c "cd ~/Sound-BirdQuiz && bash starten.sh"
Terminal=false
```
Danach taucht „Sound-BirdQuiz“ im Anwendungsmenü auf (Pfad anpassen, falls der Ordner woanders liegt).

### Windows: als .exe bauen (für Fortgeschrittene)

`build_exe.bat` baut `dist\SoundBirdQuiz.exe`, die ohne Python läuft. Achtung: Die .exe ist nicht
digital signiert. Auf Rechnern mit **Smart App Control** (Windows-Sicherheit → App- &
Browsersteuerung) wird sie blockiert. Dort den normalen Weg oben nehmen. Details stehen in
`ENTWICKLUNG.md`.

## Danke

Aufnahmen: [xeno-canto.org](https://xeno-canto.org) (Lizenz je Aufnahme, siehe © im Quiz).
Vogelbilder: Wikipedia/Wikimedia Commons (Urheber und Lizenz je Bild, siehe ©).
