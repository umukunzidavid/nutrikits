from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.contrib.staticfiles.management.commands.runserver import Command as BaseCommand


class _FreshStatic(StaticFilesHandler):
    """Make the browser re-check CSS/JS on every load, so updated files show without a manual hard refresh.
    Unchanged files still answer with a tiny 304 response."""

    def serve(self, request):
        response = super().serve(request)
        response["Cache-Control"] = "no-cache"
        return response

    def get_response(self, request):
        response = super().get_response(request)
        response.headers.setdefault("Cache-Control", "no-cache")
        return response


class Command(BaseCommand):
    """`python manage.py runserver` for local development, with fresh static files."""

    def get_handler(self, *args, **options):
        handler = super().get_handler(*args, **options)
        if isinstance(handler, StaticFilesHandler):
            return _FreshStatic(handler.application)
        return handler
