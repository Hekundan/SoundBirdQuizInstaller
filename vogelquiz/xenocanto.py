"""Aufnahmen von xeno-canto.org holen.

Die alte API v2 gibt es nicht mehr. API v3 braucht einen kostenlosen API-Key
(xeno-canto.org -> Account) und Suchbegriffe mit Tags, z.B. sp:"parus major".

Audios werden VOR dem Abspielen komplett heruntergeladen (download_audio). Beim
direkten Streamen der URL hat der Windows-Player manchmal nach ~1 Sekunde
aufgehört, wenn der xeno-canto-Server zu langsam nachgeliefert hat.
"""
import hashlib
import random

import aiohttp

from .config import AUDIO_CACHE, get_xc_api_key
from .i18n import t

XC_API = "https://xeno-canto.org/api/3/recordings"
HEADERS = {"User-Agent": "SoundBirdQuiz/3.12 (private Python bird sound quiz)"}

MAX_AUDIO_BYTES = 40 * 1024 * 1024   # größere Dateien (lange WAVs) werden weiter gestreamt
MAX_CACHED_AUDIOS = 300              # ältere Aufnahmen fliegen aus dem Cache

_cache: dict[tuple, list] = {}


class XenoCantoError(Exception):
    pass


def _https(url: str | None) -> str | None:
    if not url:
        return None
    return "https:" + url if url.startswith("//") else url


async def _fetch_recordings(scientific: str, sound_type: str, sex: str, stage: str) -> list:
    key = (scientific, sound_type, sex, stage)
    if key in _cache:
        return _cache[key]

    api_key = get_xc_api_key()
    if not api_key:
        raise XenoCantoError(t("xc.no_key"))

    parts = [f'sp:"{scientific.replace("+", " ").strip()}"']
    if sound_type:
        parts.append(f'type:"{sound_type.lower()}"')
    if sex:
        parts.append(f'sex:"{sex.lower()}"')
    if stage:
        parts.append(f'stage:"{stage.lower()}"')

    params = {"query": " ".join(parts), "key": api_key}
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(headers=HEADERS, timeout=timeout) as session:
        async with session.get(XC_API, params=params) as resp:
            data = await resp.json(content_type=None)

    if resp.status != 200 or "error" in data:
        msg = data.get("message") or data.get("error") or f"HTTP {resp.status}"
        raise XenoCantoError(t("xc.error", msg=msg))

    recordings = data.get("recordings", [])
    _cache[key] = recordings
    return recordings


QUALITY_ORDER = "ABCDE"         # Xeno-Canto bewertet Aufnahmen von A (sehr gut) bis E (schlecht)


def _pick_quality(recordings: list, min_quality: str) -> list:
    """Nur Aufnahmen mit mindestens dieser Qualität. Gibt es keine, die beste vorhandene Stufe."""
    if min_quality not in QUALITY_ORDER or not min_quality:
        return recordings
    allowed = QUALITY_ORDER[:QUALITY_ORDER.index(min_quality) + 1]
    good = [r for r in recordings if r.get("q") and r["q"] in allowed]
    if good:
        return good
    rated = [r for r in recordings if len(r.get("q") or "") == 1 and r["q"] in QUALITY_ORDER]
    if not rated:
        return recordings
    best = min(QUALITY_ORDER.index(r["q"]) for r in rated)
    return [r for r in rated if QUALITY_ORDER.index(r["q"]) == best]


def _format_date(date: str) -> str:
    """'2021-05-12' -> '12.05.2021' (Xeno-Canto kennt manchmal nur Jahr/Monat: '2021-05-00')."""
    parts = (date or "").split("-")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return date or ""
    y, m, d = parts
    if m == "00":
        return y
    return f"{m}.{y}" if d == "00" else f"{d}.{m}.{y}"


def _seconds(length: str) -> int | None:
    """Xeno-Canto-Länge '1:05' oder '1:02:03' -> Sekunden."""
    try:
        sec = 0
        for part in (length or "").split(":"):
            sec = sec * 60 + int(part)
        return sec
    except ValueError:
        return None


def _pick_length(recordings: list, max_seconds: int) -> list:
    """Nur Aufnahmen bis max_seconds. Gibt es keine, die 3 kürzesten (statt gar keiner)."""
    if not max_seconds:
        return recordings
    timed = [(s, r) for r in recordings if (s := _seconds(r.get("length", ""))) is not None]
    short = [r for s, r in timed if s <= max_seconds]
    if short:
        return short
    return [r for _, r in sorted(timed, key=lambda x: x[0])[:3]] or recordings


async def get_random_recording(scientific: str, sound_type="", sex="", stage="", min_quality="",
                               max_seconds=0) -> dict | None:
    recordings = await _fetch_recordings(scientific, sound_type, sex, stage)
    if not recordings:
        return None
    # Erst Qualität, dann Länge – beides mit Rückfall, damit immer eine Aufnahme kommt
    rec = random.choice(_pick_length(_pick_quality(recordings, min_quality), max_seconds))

    # Herkunft, Datum und Qualität stehen mit im ©-Tooltip (Land/Ort kommen von Xeno-Canto auf Englisch)
    info = []
    place = ", ".join(p for p in (rec.get("cnt"), rec.get("loc")) if p)
    if place:
        info.append(t("game.origin", place=place))
    extra = [p for p in (_format_date(rec.get("date", "")),
                         t("game.quality", q=rec["q"]) if rec.get("q") else "") if p]
    if extra:
        info.append(" · ".join(extra))
    if rec.get("rec"):
        info.append(t("xc.recorded_by", name=rec["rec"]))
    if rec.get("lic"):
        info.append(t("xc.license", url=_https(rec["lic"])))
    if rec.get("id"):
        info.append(f"https://xeno-canto.org/{rec['id']}")

    return {
        "id": str(rec.get("id") or ""),
        "audio_url": _https(rec.get("file")),
        "sonogram_url": _https((rec.get("sono") or {}).get("med")),
        "sonogram_large_url": _https((rec.get("sono") or {}).get("large") or (rec.get("sono") or {}).get("med")),
        "correct_species": scientific,
        "copyright_info": "\n".join(info) or t("game.no_info"),
    }


def _prune_audio_cache() -> None:
    files = sorted(AUDIO_CACHE.glob("*.audio"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in files[MAX_CACHED_AUDIOS:]:
        try:
            old.unlink()
        except OSError:
            pass


async def download_audio(url: str | None, rec_id: str) -> bytes | None:
    """Lädt die komplette Aufnahme (oder nimmt sie aus dem Cache).

    Gibt None zurück, wenn das nicht klappt. Dann wird wie früher die URL gestreamt.
    """
    if not url:
        return None
    path = AUDIO_CACHE / f"{rec_id or hashlib.md5(url.encode()).hexdigest()}.audio"
    if path.exists():
        return path.read_bytes()

    timeout = aiohttp.ClientTimeout(total=90, sock_read=30)
    try:
        async with aiohttp.ClientSession(headers=HEADERS, timeout=timeout) as session:
            async with session.get(url, allow_redirects=True) as resp:
                if resp.status != 200:
                    print(f"[WARN] Audio {rec_id}: HTTP {resp.status}")
                    return None
                if (resp.content_length or 0) > MAX_AUDIO_BYTES:
                    return None
                data = await resp.read()
                expected = resp.content_length
    except Exception as err:   # Timeout, Verbindung abgebrochen ...
        print(f"[WARN] Audio {rec_id} konnte nicht geladen werden: {err}")
        return None

    if expected and len(data) < expected:
        print(f"[WARN] Audio {rec_id} unvollständig ({len(data)} von {expected} Bytes)")
        return None
    head = data[:200].lstrip().lower()
    if len(data) < 2000 or head.startswith((b"<", b"{")):
        # z.B. eine HTML-Seite der Bot-Schutz-Abfrage statt einer Audiodatei
        print(f"[WARN] Audio {rec_id}: keine Audiodatei erhalten")
        return None

    tmp = path.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.replace(path)
    _prune_audio_cache()
    return data
