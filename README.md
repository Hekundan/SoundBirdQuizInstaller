# SoundBirdQuiz 

![Python](https://img.shields.io/badge/python-3.10%E2%80%933.14-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-lightgrey)
![Flet](https://img.shields.io/badge/UI-Flet%201.1.2-purple)
![Recordings](https://img.shields.io/badge/recordings-xeno--canto-green)
![License](https://img.shields.io/badge/license-GPL--3.0-blue)

A flexible quiz for training and testing your knowledge of bird sounds, using recordings from the
[xeno-canto.org](https://xeno-canto.org) online library.

**Highlights**
- Your own species lists, or predefined lists by habitat, taxon and sonic similarity
- Extended feedback with a confusion matrix and a learning-progress graph
- Targeted practice of the species you confuse most
- Spectrogram view
- Targeted selection of sound type, recording quality and more
- Support for 6 languages (English, German, Italian, Spanish, French, Portuguese)

A fun project by Julie Pieper and Lukas Griem.

---

## Quick start

You need **Python 3.12** (3.10–3.14 also work), an internet connection and a free
**xeno-canto API key** ([how to get one](#xeno-canto-api-key)).
Download this repository with the green **Code → Download ZIP** button and unzip it.

**Windows**
1. Install Python from [python.org](https://www.python.org/downloads/windows/) and tick
   **“Add python.exe to PATH”** in the installer.
2. Double-click **`Einrichten.bat`** (one-time setup, takes a few minutes).
3. Double-click **`Vogelquiz_starten.bat`** to play.

**Linux (Ubuntu / Debian / Mint)**
```bash
sudo apt install python3-venv python3-pip libmpv2 libgstreamer-plugins-base1.0-0 gstreamer1.0-plugins-good libsecret-1-0
bash einrichten.sh     # one-time setup
bash starten.sh        # play
```
(Ubuntu 22.04 / Mint 21: use `libmpv1` instead of `libmpv2`.)

**First start:** click the **gear icon** at the bottom left. Under **Language**, switch the
**Game language** to English (the quiz starts in German). Under **Xeno-Canto**, paste your API key
and click **Save**. Then pick **Quiz with 10 random species** and have fun!

> The script names are German: *einrichten* = set up, *starten* = start.

---

## Using the quiz

- **Quiz with new settings:** type species names (comma-separated, in any of the six languages or
  scientific) or use **Choose list** for a ready-made list. **My problem species** lives there too.
- **Game mode:** **Free practice**, or **3 lives**, where the game ends after your third mistake.
  Skipping is free, and your score goes into the record list for that species list.
- **During the quiz:** keys **1–9, 0, A–Z** pick an answer (arrow keys + Enter work too),
  **Space** replays the recording and **Enter** moves on. Hover over the **©** to see where and
  when the recording was made.
- **Results:** overview, per-species scores, **Confusions** (who you mixed up with whom),
  species trend and daily stats.
- **Gear icon (General settings):** language, minimum recording quality, maximum recording length,
  size of the spectrogram, statistics, and deleting results or record lists.

---

## Installation in detail

### Requirements

| | |
|---|---|
| **Windows 10/11** or **Linux** | Linux tested on Ubuntu 24.04 (22.04, Debian 12 and Mint work too) |
| **Python 3.12** | 3.10 to 3.14 work too |
| **Internet** | for the setup and for the recordings |
| **xeno-canto API key** | free, see below |

All Python packages are listed in `requirements.txt` and are installed automatically during setup:
`flet 1.1.2`, `flet-desktop`, `flet-audio`, `flet-charts` (interface, sound, charts),
`pandas`, `numpy`, `matplotlib`, `seaborn` (analysis), `requests`, `aiohttp`, `beautifulsoup4` (internet).

| Files | Used for |
|---|---|
| `Einrichten.bat`, `Vogelquiz_starten.bat`, `build_exe.bat` | Windows |
| `einrichten.sh`, `starten.sh` | Linux |
| `main.py`, `vogelquiz/`, `data/`, `assets/` | the quiz itself (the same on every system) |

### Windows

1. Download Python 3.12 from <https://www.python.org/downloads/windows/> (“Windows installer (64-bit)”).
   In the installer, **tick “Add python.exe to PATH”** at the very bottom, then click “Install Now”.
2. Double-click **`Einrichten.bat`** in the quiz folder and wait until it says “Fertig” (done).
   If several Python versions are installed, it picks 3.12 automatically.
3. Start the quiz with **`Vogelquiz_starten.bat`**.
   Tip: right-click it → “Send to” → “Desktop (create shortcut)”.

Setting it up by hand instead (open a command prompt in the folder by typing `cmd` into the
Explorer address bar):
```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

### Linux / Ubuntu

Copy the folder somewhere in your home directory (e.g. `~/Sound-BirdQuiz`) and open a terminal
there (Ctrl + Alt + T, then `cd ~/Sound-BirdQuiz`).

1. Install the system packages. `python3-venv`/`python3-pip` are needed for the Python environment,
   `libmpv` and GStreamer for sound, and `libsecret` for the program window:
   ```bash
   sudo apt update
   sudo apt install python3 python3-venv python3-pip libmpv2 libgstreamer-plugins-base1.0-0 gstreamer1.0-plugins-good libsecret-1-0
   ```
   On Ubuntu 22.04 / Mint 21, use `libmpv1` instead of `libmpv2`.
2. Run `bash einrichten.sh` and wait until it says “Fertig” (done).
3. Start the quiz with `bash starten.sh`.

Setting it up by hand instead:
```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

### First start

On the very first start, Flet (the toolkit the quiz is built with) downloads its program window
once (about 100 MB), so it takes a little longer.

### xeno-canto API key

Without a key there are no recordings.
1. Register for free at <https://xeno-canto.org> and log in.
2. Click your name / “Account” at the top. Your **API key** is shown there. Copy it.
3. In the quiz: **gear icon** at the bottom left → **Xeno-Canto** → paste the key → **Save**.

---

## Where is my data?

On its first start the quiz creates:
- `data/user/` with your results, records, settings and API key,
- `cache/` with downloaded pictures and recordings (safe to delete at any time).

These folders are yours alone. If you pass the quiz on, leave them out
(on GitHub, `.gitignore` takes care of this automatically).

---

## Troubleshooting

### Windows

| Problem | Solution |
|---|---|
| `py` or “Python wurde nicht gefunden” (Python not found) | Python is not installed, or “Add python.exe to PATH” was not ticked. Run the installer again → “Modify”, or reinstall. |
| Message about “execution policies” when running `activate` | You are in PowerShell. Type `cmd`, press Enter and try again. |
| `No module named ...` | The environment is not active (the prompt must start with `(.venv)`), or setup did not finish. Run `Einrichten.bat` again. |
| The window does not open | Run `Einrichten.bat` again. If that does not help, make sure you unzipped the folder (“Extract all”) and are not starting it from inside the ZIP. |
| First start: `PermissionError: [WinError 5] … \.flet\client\flet-desktop-…` | Your virus scanner briefly locks Flet’s freshly unpacked files. The quiz retries up to 4 times by itself. If it still fails, close all quiz windows, delete the folder `%USERPROFILE%\.flet\client` (type it into the Explorer address bar) and start again. Don’t double-click the start file several times in a row. |
| Which Python version? | 3.12 is best. 3.10 to 3.14 work too (tested with 3.14). To switch versions, delete the `.venv` folder and run `Einrichten.bat` again. |
| No recordings / xeno-canto error | The API key is missing or wrong. Check your internet connection. xeno-canto is sometimes overloaded, so wait a moment and try again. |
| No sound | Check the audio output device in Windows. On “Windows N” editions: Settings → Apps → Optional features → install the “Media Feature Pack”. |
| Many errors while loading bird pictures | Wikipedia slows down too many requests. Wait a moment; pictures that have loaded are kept. |
| The folder is in OneDrive and things are slow or fail | Move the folder, e.g. to `C:\Sound-BirdQuiz`. |

### Linux

| Problem | Solution |
|---|---|
| `error while loading shared libraries: libmpv.so…` or `libsecret…` | The system packages are missing. Run the `sudo apt install …` command from step 1 again. |
| `PermissionError: [Errno 13] Permission denied: …/data/user` | The folder does not belong to you or is not writable (happens after copying with `sudo` or from a USB stick). Run `sudo chown -R $USER:$USER ~/Sound-BirdQuiz` and `chmod -R u+rwX ~/Sound-BirdQuiz` once (adjust the path). If the folder is on a USB stick or a Windows partition, copy it to your home directory first. `einrichten.sh` and `starten.sh` check this and tell you what to do. |
| The terminal prompt starts with `(base)` (Conda/Miniconda/Anaconda is active) | Usually no problem, because the quiz uses its own Python in `.venv` and `einrichten.sh` picks Ubuntu’s Python. If something still goes wrong: `conda deactivate`, delete `.venv` (`rm -rf .venv`) and run `bash einrichten.sh` again. |
| `ensurepip is not available` or `venv` fails | `sudo apt install python3-venv python3-pip`, then run `bash einrichten.sh` again. |
| `Permission denied` for `./einrichten.sh` | Start it with `bash einrichten.sh`; then the file does not need to be executable. |
| `No module named ...` | Setup did not finish. Run `bash einrichten.sh` again. |
| The window opens but there is no sound | `gstreamer1.0-plugins-good` from step 1 is missing, or check the volume and output device in your system settings. |
| No recordings / xeno-canto error | The API key is missing or wrong. Check your internet connection. xeno-canto is sometimes overloaded, so wait a moment and try again. |
| Many errors while loading bird pictures | Wikipedia slows down too many requests. Wait a moment; pictures that have loaded are kept. |

---

## Credits

Recordings: [xeno-canto.org](https://xeno-canto.org) (licence per recording, see © in the quiz).
Bird pictures: Wikipedia/Wikimedia Commons (author and licence per picture, see ©) and Lukas Griem.

## License

The code and the bundled images are licensed under the [GNU General Public License v3.0](LICENSE).
Recordings and Wikipedia images are not part of this repository; they are loaded at runtime and keep their own licenses (shown via © in the quiz).
