"""Baut dist/SoundBirdQuiz.exe mit flet pack (PyInstaller).

Voraussetzung: requirements.txt und requirements-build.txt sind installiert.
build_exe.bat richtet dafür die Umgebung .venv-build ein. Die GitHub-Action
„Windows build“ ruft dieses Skript auf einem Windows-Runner auf.
flet pack kann nicht von macOS oder Linux aus eine Windows-.exe erzeugen.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _quoted(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def project_meta() -> dict[str, str]:
    """version, product, company und copyright aus pyproject.toml."""
    meta = {
        "version": "3.12.0",
        "product": "Sound-BirdQuiz",
        "company": "L. Griem & J. Pieper",
        "copyright": "© 2025 Sound-BirdQuiz",
        "description": "Vogelstimmen-Quiz",
    }
    section = ""
    wanted = {
        ("project", "version"): "version",
        ("project", "description"): "description",
        ("tool.flet", "product"): "product",
        ("tool.flet", "company"): "company",
        ("tool.flet", "copyright"): "copyright",
    }
    for raw in (ROOT / "pyproject.toml").read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            continue
        if "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        dest = wanted.get((section, key))
        if dest:
            meta[dest] = _quoted(value)
    return meta


def species_csv() -> Path:
    """Neueste Artenliste: Europ_Species_4.csv vor Europ_Species_3.csv."""
    data = ROOT / "data"
    for name in ("Europ_Species_4.csv", "Europ_Species_3.csv"):
        path = data / name
        if path.is_file():
            return path
    raise SystemExit(
        "FEHLER: data/Europ_Species_4.csv fehlt. Bitte zuerst dorthin kopieren."
    )


def flet_command() -> str:
    scripts = Path(sys.executable).parent
    for name in ("flet.exe", "flet"):
        candidate = scripts / name
        if candidate.is_file():
            return str(candidate)
    found = shutil.which("flet")
    if found:
        return found
    raise SystemExit(
        "FEHLER: Der Befehl flet wurde nicht gefunden.\n"
        "Bitte requirements-build.txt installieren (darin steht flet-cli)."
    )


def run(cmd: list[str]) -> None:
    try:
        subprocess.run(cmd, cwd=ROOT, check=True)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode) from None


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit(
            "SoundBirdQuiz.exe lässt sich nur unter Windows bauen.\n"
            "flet pack ist kein Cross-Compiler. Auf GitHub: Actions → Windows build."
        )

    lists = ROOT / "data" / "species_lists.json"
    if not lists.is_file():
        raise SystemExit(f"FEHLER: {lists.relative_to(ROOT)} fehlt.")
    csv = species_csv()
    meta = project_meta()

    run([sys.executable, str(ROOT / "tools" / "fix_flet_pack.py")])

    icon = ROOT / "assets" / "icon.ico"
    icon_args = ["--icon", "assets/icon.ico"] if icon.is_file() else []
    cmd = [
        flet_command(),
        "pack",
        "main.py",
        *icon_args,
        "--name",
        "SoundBirdQuiz",
        "--product-name",
        meta["product"],
        "--product-version",
        meta["version"],
        "--file-version",
        meta["version"],
        "--file-description",
        meta["description"],
        "--company-name",
        meta["company"],
        "--copyright",
        meta["copyright"],
        "--add-data",
        "assets:assets",
        "--add-data",
        f"{csv.relative_to(ROOT).as_posix()}:data",
        "--add-data",
        "data/species_lists.json:data",
        "--yes",
    ]

    print("Running:", subprocess.list2cmdline(cmd))
    run(cmd)

    exe = ROOT / "dist" / "SoundBirdQuiz.exe"
    if not exe.is_file():
        raise SystemExit("FEHLER: dist/SoundBirdQuiz.exe wurde nicht erzeugt.")
    print(f"Fertig: {exe} ({exe.stat().st_size / (1024 * 1024):.1f} MB)")


if __name__ == "__main__":
    main()
