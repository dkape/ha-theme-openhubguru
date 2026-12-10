"""Tests für scripts/build_theme.py (stdlib unittest: python3 -m unittest discover -s tests)."""
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_theme", ROOT / "scripts" / "build_theme.py")
bt = importlib.util.module_from_spec(spec)
sys.modules["build_theme"] = bt
spec.loader.exec_module(bt)


class BuildThemeTest(unittest.TestCase):
    def setUp(self):
        self.lock = json.loads(bt.LOCK.read_text())
        self.tokens = bt.load_tokens(self.lock)

    def test_committed_theme_is_in_sync(self):
        self.assertEqual(bt.OUTPUT.read_text(), bt.render(self.tokens, self.lock))

    def test_render_is_deterministic(self):
        self.assertEqual(bt.render(self.tokens, self.lock), bt.render(self.tokens, self.lock))

    def test_all_29_tokens_land_in_dark_palette(self):
        self.assertEqual(len(self.tokens), 29)
        self.assertEqual(bt.verify(bt.render(self.tokens, self.lock), self.tokens), [])

    def test_single_dark_only_theme_named_openhubguru(self):
        data = yaml.safe_load(bt.render(self.tokens, self.lock))
        self.assertEqual(list(data), ["openhubguru"])
        modes = data["openhubguru"]["modes"]
        self.assertIs(modes["light"], modes["dark"])  # YAML-Anker: dark-only

    def test_derived_rgb_follows_token(self):
        palette = yaml.safe_load(bt.render(self.tokens, self.lock))["openhubguru"]["modes"]["dark"]
        self.assertEqual(palette["rgb-accent-color"], ", ".join(map(str, bt.rgb(self.tokens["accent-color"]))))

    def test_unknown_token_in_template_fails(self):
        tokens = dict(self.tokens)
        del tokens["accent-color"]
        with self.assertRaises(KeyError):
            bt.render(tokens, self.lock)

    def test_unused_token_fails(self):
        with self.assertRaises(KeyError):
            bt.render({**self.tokens, "new-ha-variable": "#000000"}, self.lock)

    def test_contrast_gate_catches_regression(self):
        tokens = {**self.tokens, "secondary-text-color": "#1e293b"}
        errors = bt.verify(bt.render(tokens, self.lock), tokens)
        self.assertTrue(any("Kontrast secondary-text-color" in e for e in errors), errors)

    def test_tint_text_contrast_gate(self):
        # Ohne Overlay-Fix (dunkler Text auf 15-%-Tint) muss das Gate anschlagen.
        palette = yaml.safe_load(bt.render(self.tokens, self.lock))["openhubguru"]["modes"]["dark"]
        tint = bt.composite(palette["light-primary-color"], palette["secondary-background-color"])
        self.assertEqual(tint, "#132c40")  # Browser rendert #132c3f (Rundung)
        self.assertLess(bt.contrast("#05070c", tint), 4.5)
        self.assertGreaterEqual(bt.contrast(palette["text-light-primary-color"], tint), 4.5)

    def test_contrast_math(self):
        self.assertAlmostEqual(bt.contrast("#ffffff", "#000000"), 21.0, places=2)
        self.assertAlmostEqual(bt.contrast("#f1f5f9", "#05070c"), 18.39, places=2)

    def test_lock_sha_mismatch_aborts(self):
        with self.assertRaises(SystemExit):
            bt.load_tokens({**self.lock, "sha256": "0" * 64})

    def test_public_files_have_no_internal_leaks(self):
        patterns = (
            ("Private IPv4 (192.168.x.x)", re.compile(r"\b192\.168\.\d{1,3}\.\d{1,3}\b")),
            ("Private IPv4 (10.x.x.x)", re.compile(r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")),
            ("Private IPv4 (172.16-31.x.x)", re.compile(r"\b172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}\b")),
            ("Internal domain (kapeplus.de)", re.compile(r"kapeplus\.de", re.IGNORECASE)),
            ("Internal card ID", re.compile(r"\bc-[0-9a-f]{6}\b")),
        )
        targets = (
            ROOT / "README.md",
            ROOT / "hacs.json",
            ROOT / "themes" / "openhubguru.yaml",
            ROOT / "theme-src" / "openhubguru.template.yaml",
            ROOT / "docs" / "Home-Assistant-Theme-Specification.md",
            ROOT / "docs" / "Token-Sync.md",
            ROOT / "scripts" / "build_theme.py",
        )
        findings = []
        for path in targets:
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(ROOT).as_posix()
            for lineno, line in enumerate(text.splitlines(), 1):
                for label, pattern in patterns:
                    if pattern.search(line):
                        findings.append(f"{rel}:{lineno}: {label}")
        self.assertEqual(findings, [], "\n".join(findings))


if __name__ == "__main__":
    unittest.main()
