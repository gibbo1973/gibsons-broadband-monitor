"""Offline translations shared by the report form and PDF generator."""
import json
from pathlib import Path

LANGUAGES = {"en": "English", "fr": "Français", "de": "Deutsch", "es": "Español"}
TRANSLATIONS = json.loads(Path(__file__).with_name("report_translations.json").read_text(encoding="utf-8"))


def validate_language(language):
    if language not in LANGUAGES:
        raise ValueError("Choose a supported report language.")
    return language


def translate(message, language="en", **values):
    validate_language(language)
    translated = TRANSLATIONS.get(language, {}).get(message, message)
    return translated.format(**values) if values else translated
