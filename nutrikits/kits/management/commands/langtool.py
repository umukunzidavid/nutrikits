import json
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from kits import languages

LANG_DIR = Path(__file__).resolve().parents[2] / "static" / "kits" / "js" / "lang"
PAIR = re.compile(r'"((?:[^"\\]|\\.)*)"\s*:\s*"((?:[^"\\]|\\.)*)"')
LEAD = re.compile(r'^[^\w"\']+\s*', re.U)


def load(path):
    """{english: translation} from a dictionary file (only the `words` part)."""
    text = path.read_text(encoding="utf-8")
    block = text.split("patterns:")[0]
    return {json.loads(f'"{k}"'): json.loads(f'"{v}"') for k, v in PAIR.findall(block)}


def master_keys():
    keys = {}
    for p in sorted(LANG_DIR.glob("*.js")):
        for k in load(p):
            if not LEAD.match(k) or k == LEAD.sub("", k):  # skip duplicates that only differ by a leading emoji
                keys.setdefault(k, None)
    return list(keys)


class Command(BaseCommand):
    help = "Helper for interface languages. `scaffold xx` makes an empty dictionary to fill in; `check xx` shows what is still missing."

    def add_arguments(self, parser):
        parser.add_argument("action", choices=["scaffold", "check"])
        parser.add_argument("lang")

    def handle(self, *args, **o):
        lang, path = o["lang"], LANG_DIR / f"{o['lang']}.js"
        if lang not in languages.CODES:
            raise CommandError(f"Add '{lang}' to LANGUAGES in kits/languages.py first.")
        keys = master_keys()
        if o["action"] == "scaffold":
            if path.exists():
                raise CommandError(f"{path} already exists. Use `check {lang}` to see what is missing.")
            name = next(l["name"] for l in languages.LANGUAGES if l["code"] == lang)
            body = ",\n".join(f"  {json.dumps(k, ensure_ascii=False)}: \"\"" for k in keys)
            path.write_text(f'''/* {name} interface dictionary for NutriKits Rwanda.
   DRAFT: must be reviewed by a native speaker. Fill in the empty "" values; anything left empty stays in English.
   `patterns` handles text with numbers or names in it, see rw.js and fr.js for examples. */
(window.NK_LANGS = window.NK_LANGS || {{}}).{lang} = {{
  words: {{
{body}
  }},
  patterns: [
    /* [/^Rich in (.+)$/, "... $1"], */
  ],
  parts: []
}};
''', encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"Created {path} with {len(keys)} empty entries. Fill it in, then pick {lang} from the language menu."))
            return
        if not path.exists():
            raise CommandError(f"{path} does not exist. Run `langtool scaffold {lang}` first.")
        have = {k for k, v in load(path).items() if v}
        missing = [k for k in keys if k not in have and LEAD.sub("", k) not in have]
        self.stdout.write(f"{lang}: {len(keys) - len(missing)} of {len(keys)} interface strings translated.")
        for k in missing[:200]:
            self.stdout.write(f"  - {k}")
        if len(missing) > 200:
            self.stdout.write(f"  … and {len(missing) - 200} more")
