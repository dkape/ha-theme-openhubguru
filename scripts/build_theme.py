#!/usr/bin/env python3
"""Erzeugt themes/openhubguru.yaml aus @guru/tokens + HA-Overlay-Template (Karte c-84655d / GS-12).

    python3 scripts/build_theme.py           # themes/openhubguru.yaml (neu) schreiben
    python3 scripts/build_theme.py --check   # CI: Abbruch, wenn Datei nicht dem Generat entspricht

Platzhalter im Template:  {{<token>}} = Token-Wert roh,  {{rgb:<token>}} = "r, g, b" eines Hex-Tokens,
{{@version}} = @guru/tokens-Version aus tokens/lock.json. Unbekannte/ungenutzte Tokens brechen ab.
Zusätzlich: sha256 der vendorten Token-Datei == lock.json und WCAG-Kontrast-Gate (AA, 4.5:1).
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TOKENS = ROOT / "tokens" / "ha-theme.tokens.yaml"
LOCK = ROOT / "tokens" / "lock.json"
TEMPLATE = ROOT / "theme-src" / "openhubguru.template.yaml"
OUTPUT = ROOT / "themes" / "openhubguru.yaml"
PLACEHOLDER = re.compile(r"\{\{\s*(?:(rgb):)?([@a-z0-9-]+)\s*\}\}")
HEX = re.compile(r"^#([0-9a-fA-F]{6})$")
RGBA = re.compile(r"^rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)\s*[/,]\s*([\d.]+)\s*\)$")

# (Vordergrund, Hintergrund, Mindestkontrast) – Text-Paarungen, die HA tatsächlich rendert.
CONTRAST_PAIRS = [
    (fg, bg, 4.5)
    for fg in ("primary-text-color", "secondary-text-color")
    for bg in ("primary-background-color", "secondary-background-color", "card-background-color")
] + [
    ("app-header-text-color", "app-header-background-color", 4.5),
    ("sidebar-text-color", "sidebar-background-color", 4.5),
    ("sidebar-selected-text-color", "sidebar-background-color", 4.5),
    ("text-primary-color", "primary-color", 4.5),
    ("text-primary-color", "accent-color", 4.5),
    ("primary-color", "card-background-color", 4.5),
    ("accent-color", "primary-background-color", 4.5),
    ("accent-color", "card-background-color", 4.5),
    ("success-color", "card-background-color", 4.5),
    ("warning-color", "card-background-color", 4.5),
    ("error-color", "card-background-color", 4.5),
    ("info-color", "card-background-color", 4.5),
    # Halbtransparente Flächen: Tint wird auf den Untergrund (zweiter Wert nach "@") komponiert.
    ("text-light-primary-color", "light-primary-color@secondary-background-color", 4.5),
    ("text-light-primary-color", "light-primary-color@card-background-color", 4.5),
]


def load_tokens(lock: dict) -> dict:
    raw = TOKENS.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != lock["sha256"]:
        sys.exit(f"FEHLER: {TOKENS.name} sha256 {digest} != lock.json {lock['sha256']} – scripts/sync_tokens.sh ausführen")
    data = yaml.safe_load(raw)
    return data[lock["source_theme"]]["modes"][lock["source_mode"]]


def rgb(value: str) -> tuple:
    m = HEX.match(value)
    if not m:
        raise ValueError(f"{value!r} ist kein 6-stelliger Hex-Wert")
    h = m.group(1)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def composite(value: str, base: str) -> str:
    """rgba(r g b / a) bzw. rgba(r, g, b, a) über einen Hex-Untergrund legen -> Hex."""
    m = RGBA.match(value)
    if not m:
        return value
    *fg, alpha = (float(x) for x in m.groups())
    bg = rgb(base)
    return "#" + "".join(f"{round(alpha * f + (1 - alpha) * b):02x}" for f, b in zip(fg, bg))


def resolve(palette: dict, key: str) -> str:
    """'key' -> Hex; 'tint@base' -> Tint auf Untergrund komponiert."""
    if "@" in key:
        tint, base = key.split("@")
        return composite(palette[tint], palette[base])
    return palette[key]


def luminance(value: str) -> float:
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def render(tokens: dict, lock: dict) -> str:
    used = set()

    def sub(m):
        kind, key = m.groups()
        if key == "@version":
            return lock["version"]
        if key not in tokens:
            raise KeyError(f"Template nutzt unbekanntes Token {key!r}")
        used.add(key)
        value = str(tokens[key])
        return ", ".join(map(str, rgb(value))) if kind == "rgb" else value

    text = PLACEHOLDER.sub(sub, TEMPLATE.read_text())
    unused = set(tokens) - used
    if unused:
        raise KeyError(f"Tokens im Template nicht verwendet: {sorted(unused)}")
    return text


def verify(text: str, tokens: dict) -> list:
    errors = []
    data = yaml.safe_load(text)
    palette = data["openhubguru"]["modes"]["dark"]
    for key, value in tokens.items():
        if str(palette.get(key)) != str(value):
            errors.append(f"{key}: Generat {palette.get(key)!r} != Token {value!r}")
    for fg, bg, minimum in CONTRAST_PAIRS:
        ratio = contrast(resolve(palette, fg), resolve(palette, bg))
        if ratio < minimum:
            errors.append(f"Kontrast {fg} auf {bg}: {ratio:.2f}:1 < {minimum}:1")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="nur prüfen, nichts schreiben")
    ap.add_argument("--contrast-report", action="store_true", help="Kontrastwerte ausgeben")
    args = ap.parse_args()

    lock = json.loads(LOCK.read_text())
    tokens = load_tokens(lock)
    text = render(tokens, lock)
    errors = verify(text, tokens)
    if args.contrast_report:
        palette = yaml.safe_load(text)["openhubguru"]["modes"]["dark"]
        for fg, bg, minimum in CONTRAST_PAIRS:
            f, b = resolve(palette, fg), resolve(palette, bg)
            print(f"{contrast(f, b):6.2f}:1  {fg} ({f}) auf {bg} ({b})")
    if errors:
        for e in errors:
            print(f"FEHLER: {e}")
        return 1
    if args.check:
        if OUTPUT.read_text() != text:
            print(f"FEHLER: {OUTPUT.relative_to(ROOT)} ist nicht synchron zu @guru/tokens@{lock['version']} + Template.")
            print("        python3 scripts/build_theme.py ausführen und Ergebnis committen.")
            return 1
        print(f"OK: {OUTPUT.relative_to(ROOT)} synchron zu @guru/tokens@{lock['version']}")
        return 0
    OUTPUT.write_text(text)
    print(f"geschrieben: {OUTPUT.relative_to(ROOT)} (@guru/tokens@{lock['version']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
