import sys

from django.core.management.base import BaseCommand, CommandError

from kits import languages, translations


class Command(BaseCommand):
    help = "Translate recipes, foods and guides in a spreadsheet: `export fr > fr.csv`, fill the last column, then `import fr fr.csv`."

    def add_arguments(self, parser):
        parser.add_argument("action", choices=["export", "import"])
        parser.add_argument("lang")
        parser.add_argument("file", nargs="?", help="CSV file to import (export writes to the screen, so use > file.csv)")
        parser.add_argument("--missing", action="store_true", help="export only the texts that are not translated yet")

    def handle(self, *args, **o):
        lang = o["lang"]
        if not languages.is_supported(lang) or lang == languages.DEFAULT_LANGUAGE:
            raise CommandError(f"Unknown language '{lang}'. Add it to kits/languages.py first. Known: {', '.join(languages.CODES)}")
        if o["action"] == "export":
            n = translations.export_csv(lang, sys.stdout, only_missing=o["missing"])
            self.stderr.write(f"{n} rows exported for '{lang}'.")
        else:
            if not o["file"]:
                raise CommandError("Give the CSV file to import.")
            with open(o["file"], newline="", encoding="utf-8-sig") as fh:
                saved, skipped = translations.import_csv(lang, fh)
            self.stdout.write(self.style.SUCCESS(f"Imported {saved} translations for '{lang}' ({skipped} rows skipped)."))
