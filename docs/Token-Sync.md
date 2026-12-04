# Token-Sync: `@guru/tokens` → `themes/openhubguru.yaml`

Karte `c-84655d` (openGuruSuite, GS-12). Das HA-Theme wird nicht mehr von Hand gepflegt, sondern
reproduzierbar aus den Suite-Design-Tokens erzeugt.

## Bausteine

| Datei | Rolle |
| :--- | :--- |
| `tokens/ha-theme.tokens.yaml` | Byte-genaue Kopie von `@guru/tokens/dist/ha-theme.yaml` (vendort, damit Build/CI ohne Registry-Token läuft) |
| `tokens/lock.json` | Version, npm-`integrity` und `sha256` der vendorten Datei, Quell-Theme `OpenGuru.modes.dark` |
| `theme-src/openhubguru.template.yaml` | HA-Overlay: alle 110 HA-/Material-/MDC-Variablen + `card-mod-*` mit Platzhaltern `{{token}}` / `{{rgb:token}}` |
| `scripts/build_theme.py` | Generator + Prüfungen (sha256 ↔ lock, jedes der 29 Tokens genutzt & 1:1 im Generat, WCAG-AA-Kontrast-Gate inkl. Alpha-Tints) |
| `scripts/sync_tokens.sh` | Holt eine Version aus der Gitea-npm-Registry (`GITEA_NPM_TOKEN`), aktualisiert `lock.json`; `--check` vergleicht nur |
| `tests/test_build_theme.py` | stdlib-`unittest` (Sync, Determinismus, Dark-only, Kontrast-Gate, Lock-Prüfung) |

## Ablauf bei neuer Token-Version

```bash
export GITEA_NPM_TOKEN=<read:package-Token>
scripts/sync_tokens.sh 0.2.0                 # tokens/ + lock.json aktualisieren
python3 scripts/build_theme.py --contrast-report
python3 -m unittest discover -s tests
python3 scripts/validate_theme.py && scripts/simulate_hacs_install.sh
git diff themes/openhubguru.yaml             # Diff im PR dokumentieren
```

Neue Token-Schlüssel ohne Platzhalter im Template und Platzhalter ohne Token brechen den Build ab,
sodass das Theme nicht still auseinanderlaufen kann.

## CI (`.gitea/workflows/validate.yaml`)

1. `build_theme.py --check --contrast-report`: Abbruch, wenn `themes/openhubguru.yaml` ≠ Generat oder ein Kontrastpaar < 4.5:1
2. `unittest`, 3. `validate_theme.py`
4. `sync_tokens.sh --check` gegen die Gitea-npm-Registry (verpflichtend; nutzt `NPM_READ_TOKEN` und `npm` auf dem Runner – bricht ab, wenn Token/npm fehlen oder die vendorte Datei von `@guru/tokens` abweicht)

## Bewusste Abweichungen von `dist/ha-theme.yaml`

- **Nur `OpenGuru.modes.dark`** wird verwendet. `modes.light` und das Theme `OpenGuru Dark` (Slate) bleiben
  ungenutzt: Hub/Fin sind laut Suite-Entscheidung oled/dark-only, HACS erwartet genau ein Theme `openhubguru`.
- **`text-light-primary-color`** = `primary-text-color`: `light-primary-color` ist im Token ein
  15-%-Tint (`rgba(56 189 248 / .15)`); mit HAs dunklem Default-Text darauf (Avatar-Initialen) wären es nur ~1.6:1.
- **Inter** wird nur angefragt (`"Inter", system-ui, sans-serif`), nicht über ein CDN nachgeladen (keine externen CDN-Requests erlaubt). Ohne lokal installierte Inter-Schriftart zeigt Home Assistant `system-ui`.
- `codemirror-property` (`#7dd3fc`) und `code-font-family` bleiben Overlay-Literale (keine Suite-Tokens).

## Diff zum bisherigen Theme (Stand `@guru/tokens@0.1.0`)

| Variable | vorher | nachher |
| :--- | :--- | :--- |
| `primary-font-family` | `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` | `"Inter", system-ui, sans-serif` |
| `paper-font-common-base_-_font-family` | `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` | `"Inter", system-ui, sans-serif` |
| `paper-font-body1_-_font-family` | `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` | `"Inter", system-ui, sans-serif` |
| `ha-font-family-body` | `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` | `"Inter", system-ui, sans-serif` |
| `ha-font-family-heading` | `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` | `"Inter", system-ui, sans-serif` |
| `accent-color` | `#38bdf8` | `#0ea5e9` |
| `light-primary-color` | `#7dd3fc` | `rgba(56 189 248 / .15)` |
| `text-light-primary-color` | `—` | `#f1f5f9` |
| `rgb-accent-color` | `56, 189, 248` | `14, 165, 233` |
| `mdc-theme-secondary` | `#38bdf8` | `#0ea5e9` |
| `primary-text-color` | `#f8fafc` | `#f1f5f9` |
| `rgb-primary-text-color` | `248, 250, 252` | `241, 245, 249` |
| `material-body-text-color` | `#f8fafc` | `#f1f5f9` |
| `mdc-theme-text-primary-on-background` | `#f8fafc` | `#f1f5f9` |
| `ha-card-border-radius` | `12px` | `0.75rem` |
| `ha-card-box-shadow` | `0 4px 20px -2px rgba(0, 0, 0, 0.5)` | `0 4px 6px -1px rgb(0 0 0 / .5)` |
| `ha-card-header-color` | `#f8fafc` | `#f1f5f9` |
| `ha-dialog-border-radius` | `12px` | `0.75rem` |
| `app-header-text-color` | `#f8fafc` | `#f1f5f9` |
| `label-badge-text-color` | `#f8fafc` | `#f1f5f9` |
| `input-ink-color` | `#f8fafc` | `#f1f5f9` |

Unverändert: alle übrigen Variablen sowie `card-mod-root/-card/-badge` (wertgleich, jetzt aus Tokens abgeleitet).
Kontraste (WCAG AA ≥ 4.5:1, alle bestanden): `python3 scripts/build_theme.py --contrast-report`. Schlechtestes Textpaar
ist `accent-color` auf `card-background-color` mit 6.27:1. `primary-text-color` auf OLED-Hintergrund liegt jetzt bei
18.39:1 (vorher 19.26:1).
