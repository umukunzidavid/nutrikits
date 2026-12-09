from django.conf import settings

from . import languages
from .views import lang_of


def prefs(request):
    """Makes the chosen language available to every template (<html lang>, which scripts to load)."""
    lang = lang_of(request)
    return {"lang": lang, "languages": languages.LANGUAGES, "lang_dictionary": languages.has_dictionary(lang), "show_demo_logins": settings.DEBUG}
