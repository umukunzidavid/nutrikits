"""
The list of languages NutriKits can speak. To add one, see "Adding a language" in the README:
  1. add a line to LANGUAGES below,
  2. run `python manage.py langtool scaffold xx` and fill in static/kits/js/lang/xx.js (interface text),
  3. optionally translate recipes, foods and guides in the Django admin ("Translations") or with
     `python manage.py translations export xx` / `import`.
Anything not translated yet simply shows in English.
"""
import re
from functools import lru_cache

LANGUAGES = [
    {"code": "en", "name": "English", "native": "English"},
    {"code": "rw", "name": "Kinyarwanda", "native": "Ikinyarwanda"},
    {"code": "fr", "name": "French", "native": "Français"},
]
DEFAULT_LANGUAGE = "en"
CODES = [l["code"] for l in LANGUAGES]


def is_supported(code):
    return code in CODES


def detect(accept_language):
    """Best supported language from an Accept-Language header, else the default."""
    ranked = []
    for part in (accept_language or "").lower().split(","):
        m = re.match(r"\s*([a-z]{2,3})(?:-[a-z0-9]+)?\s*(?:;\s*q=([0-9.]+))?\s*$", part)
        if m:
            try:
                q = float(m.group(2) or 1)
            except ValueError:
                q = 0
            ranked.append((q, m.group(1)))
    for _, code in sorted(ranked, key=lambda x: -x[0]):
        if code in CODES:
            return code
    return DEFAULT_LANGUAGE


@lru_cache(maxsize=None)
def has_dictionary(code):
    """True when static/kits/js/lang/<code>.js exists (the interface text for that language)."""
    from django.contrib.staticfiles import finders
    return bool(code != DEFAULT_LANGUAGE and re.fullmatch(r"[a-z]{2,3}", code) and finders.find(f"kits/js/lang/{code}.js"))
