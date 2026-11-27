from django.conf import settings

from .views import lang_of


def prefs(request):
    """Makes the chosen language available to every template (<html lang>, which scripts to load)."""
    return {"lang": lang_of(request), "show_demo_logins": settings.DEBUG}
