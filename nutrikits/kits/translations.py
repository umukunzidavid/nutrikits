"""Which texts can be translated, and a CSV export/import so partners can translate in a spreadsheet."""
import csv

from .models import Article, Fact, Food, HealthFocus, Ingredient, Recipe, Translation
from .services import tr_has

# model -> translatable fields. To make another field translatable, add it here.
FIELDS = {
    HealthFocus: ["name", "description"],
    Ingredient: ["name"],
    Recipe: ["title", "description", "instructions", "doctor_note"],
    Food: ["name", "summary", "nutrients", "benefits", "cautions", "tips"],
    Article: ["title", "summary", "body"],
    Fact: ["text"],
}
BY_NAME = {m._meta.model_name: (m, f) for m, f in FIELDS.items()}
COLUMNS = ["model", "id", "field", "label", "english", "translation"]


def rows(lang, only_missing=False):
    for model, fields in FIELDS.items():
        for obj in model.objects.all().order_by("pk"):
            for field in fields:
                english = getattr(obj, field)
                if not english:
                    continue
                current = tr_has(obj, field, lang)
                if only_missing and current:
                    continue
                yield [model._meta.model_name, obj.pk, field, str(obj)[:60], english, current]


def export_csv(lang, stream, only_missing=False):
    w = csv.writer(stream)
    w.writerow(COLUMNS)
    n = 0
    for r in rows(lang, only_missing):
        w.writerow(r)
        n += 1
    return n


def import_csv(lang, stream):
    """Save the 'translation' column. Blank cells are ignored. Returns (saved, skipped)."""
    saved = skipped = 0
    for r in csv.DictReader(stream):
        text = (r.get("translation") or "").strip()
        model_field = BY_NAME.get((r.get("model") or "").strip())
        if not text or not model_field:
            skipped += 1
            continue
        model, fields = model_field
        field = (r.get("field") or "").strip()
        try:
            pk = int(r.get("id"))
        except (TypeError, ValueError):
            skipped += 1
            continue
        if field not in fields or not model.objects.filter(pk=pk).exists():
            skipped += 1
            continue
        Translation.objects.update_or_create(lang=lang, model=model._meta.model_name, object_id=pk, field=field, defaults={"text": text})
        saved += 1
    return saved, skipped
