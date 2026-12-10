# OpenHubGuru Theme for Home Assistant

OLED high-tech dark theme with cyan/sky accents — inspired by the OpenHubGuru design language.

| Role | Color |
| :--- | :--- |
| Background (OLED) | `#05070c` |
| Surface / Header / Sidebar | `#0d131f` |
| Cards | `#121a2b` |
| Borders | `#1e293b` |
| Brand / Accent | `#38bdf8` (Hover `#0ea5e9`, Dark `#0369a1`) |
| OK / Info / Warning / Error | `#34d399` / `#38bdf8` / `#fbbf24` / `#fb7185` |

## Installation via HACS

1. Open **HACS → ⋮ → Custom repositories** in Home Assistant.
2. Add repository URL `https://github.com/dkape/ha-theme-openhubguru` with category **Theme**.
3. Install the theme and ensure `configuration.yaml` loads themes:

   ```yaml
   frontend:
     themes: !include_dir_merge_named themes
   ```

4. Run the `frontend.reload_themes` service and select **openhubguru** in your user profile.

This theme is intentionally dark-only: the same palette is used for both `modes.dark` and `modes.light`.

## Optional: card-mod

With [card-mod](https://github.com/thomasloven/lovelace-card-mod) installed, you also get glassmorphism cards (`backdrop-filter: blur(12px)`), a subtle cyan hover glow, and slim scrollbars. Without `card-mod`, those keys are safely ignored.

## Development

`themes/openhubguru.yaml` is **generated**, not edited by hand. Colors, radii, shadows, and typography come from the vendored design tokens in `tokens/ha-theme.tokens.yaml`, while Home Assistant variables and `card-mod` rules come from `theme-src/openhubguru.template.yaml`. Details: [`docs/Token-Sync.md`](docs/Token-Sync.md).

```bash
pip install pyyaml
python3 scripts/build_theme.py      # Build theme from vendored tokens + template (CI: --check)
python3 -m unittest discover -s tests
python3 scripts/validate_theme.py   # Validate structure, hacs.json, color values, card-mod name
scripts/simulate_hacs_install.sh    # HACS install in disposable config + HA check_config (Docker)
```

> **Maintainer-only:** `scripts/sync_tokens.sh` fetches `@guru/tokens` from the maintainer's private npm registry (`GITEA_NPM_TOKEN`). External contributors do not need registry access because `tokens/ha-theme.tokens.yaml` is vendored in the repository.

Design specification: [`docs/Home-Assistant-Theme-Specification.md`](docs/Home-Assistant-Theme-Specification.md).

## License

[MIT](LICENSE)
