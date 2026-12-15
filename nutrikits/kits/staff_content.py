"""Staff pages for the Learn content (foods, guides, "Did you know?" facts), so editors never need the Django admin.

One small, generic API serves all three kinds. Each kind is described once in KINDS below; the dashboard builds its
form from that description, so adding a field here adds it to the page.

    GET    /api/admin/content/<kind>/          list + the form description
    POST   /api/admin/content/<kind>/          create, or update when `id` is sent (multipart form)
    PATCH  /api/admin/content/<kind>/<id>/     {"is_published": true/false}
    DELETE /api/admin/content/<kind>/<id>/
"""
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from . import languages
from .models import Article, Fact, Food, Translation
from .services import tr_has
from .translations import FIELDS
from .views import api_staff_required, check_image, body


def _f(name, label, type="text", required=False, help="", choices=None, rows=None):
    return {"name": name, "label": label, "type": type, "required": required, "help": help, "choices": choices, "rows": rows}


KINDS = {
    "foods": {
        "model": Food, "label": "Foods", "one": "food", "title": "name", "sub": "kind",
        "fields": [
            _f("name", "Name (English)", required=True),
            _f("kinyarwanda_name", "Kinyarwanda name"),
            _f("kind", "Kind", "select", required=True, choices=Food.KINDS),
            _f("summary", "One-line summary", required=True),
            _f("nutrients", "Key nutrients", help="Comma separated, e.g. Vitamin A, Fibre"),
            _f("benefits", "Benefits", "textarea", help="One per line", rows=4),
            _f("cautions", "Cautions and dangers", "textarea", help="One per line: allergies, raw or undercooked risks, who should be careful", rows=4),
            _f("tips", "Tips", "textarea", help="One per line: choosing, storing, cooking", rows=3),
            _f("photo", "Photo", "image", help="JPG, PNG or WebP, max 5 MB"),
            _f("reviewed_by", "Checked by", help="Name and title of the nutrition professional who checked this page. Empty = shown as a draft."),
        ],
    },
    "guides": {
        "model": Article, "label": "Guides", "one": "guide", "title": "title", "sub": "category",
        "fields": [
            _f("title", "Title", required=True),
            _f("category", "Group", required=True, help="e.g. Basics, Food safety, Budget"),
            _f("summary", "One-line summary", required=True),
            _f("body", "Text", "textarea", required=True, help='One paragraph per line. Start a line with "- " for a bullet.', rows=10),
            _f("reviewed_by", "Checked by", help="Empty = shown as a draft."),
        ],
    },
    "facts": {
        "model": Fact, "label": "Did you know?", "one": "fact", "title": "text", "sub": "category",
        "fields": [
            _f("text", "The fact", "textarea", required=True, help="One or two short sentences that surprise people.", rows=3),
            _f("category", "Group", "select", required=True, choices=Fact.CATEGORIES),
            _f("reviewed_by", "Checked by", help="Empty = a draft. Please verify every fact before launch."),
        ],
    },
}
for _k in KINDS.values():
    _k["fields"].append(_f("is_published", "Visible to visitors", "bool"))
    _k["translatable"] = FIELDS[_k["model"]]


def _lang_list():
    return [{"code": l["code"], "name": l["name"]} for l in languages.LANGUAGES if l["code"] != languages.DEFAULT_LANGUAGE]


def _label(spec, name):
    return next((f["label"] for f in spec["fields"] if f["name"] == name), name.replace("_", " ").capitalize())


def _item(spec, obj):
    values = {f["name"]: (getattr(obj, f["name"]) if f["type"] != "image" else (obj.photo.url if obj.photo else "")) for f in spec["fields"]}
    return {
        "id": obj.pk,
        "title": str(getattr(obj, spec["title"]))[:90],
        "sub": obj.get_category_display() if spec["sub"] == "category" and hasattr(obj, "get_category_display") else (
            obj.get_kind_display() if spec["sub"] == "kind" else getattr(obj, spec["sub"], "")),
        "is_published": obj.is_published, "reviewed_by": obj.reviewed_by,
        "values": values,
        "translations": {l["code"]: {f: tr_has(obj, f, l["code"]) for f in spec["translatable"]} for l in _lang_list()},
    }


def _set_translation(obj, field, lang, text):
    """Kinyarwanda keeps using its original *_rw columns (they win over the Translation table); other languages use Translation."""
    text = (text or "").strip()
    legacy = f"{field}_rw"
    if lang == "rw" and hasattr(obj, legacy):
        setattr(obj, legacy, text)
        Translation.objects.filter(lang=lang, model=obj._meta.model_name, object_id=obj.pk, field=field).delete()
    elif text:
        Translation.objects.update_or_create(lang=lang, model=obj._meta.model_name, object_id=obj.pk, field=field, defaults={"text": text})
    else:
        Translation.objects.filter(lang=lang, model=obj._meta.model_name, object_id=obj.pk, field=field).delete()


def _spec_or_404(kind):
    return KINDS.get(kind)


@api_staff_required
@require_http_methods(["GET", "POST"])
def api_content(request, kind):
    spec = _spec_or_404(kind)
    if not spec:
        return JsonResponse({"error": "Not found"}, status=404)
    model = spec["model"]
    if request.method == "GET":
        items = [_item(spec, o) for o in model.objects.all()]
        return JsonResponse({
            "kind": kind, "label": spec["label"], "one": spec["one"],
            "fields": spec["fields"], "languages": _lang_list(),
            "translatable": [{"name": f, "label": _label(spec, f), "multiline": any(x["name"] == f and x["type"] == "textarea" for x in spec["fields"])}
                             for f in spec["translatable"]],
            "items": items,
        })

    post = request.POST
    obj = model.objects.filter(pk=post.get("id")).first() if post.get("id") else model()
    if obj is None:
        return JsonResponse({"error": "Not found"}, status=404)
    for f in spec["fields"]:
        name = f["name"]
        if f["type"] == "image":
            continue
        if f["type"] == "bool":
            setattr(obj, name, post.get(name, "1") not in ("0", "false", ""))
            continue
        value = post.get(name, "").strip()
        if f["required"] and not value:
            return JsonResponse({"error": f"{f['label']} is required"}, status=400)
        if f["type"] == "select" and value not in {c[0] for c in f["choices"]}:
            return JsonResponse({"error": f"Choose a valid {f['label'].lower()}"}, status=400)
        limit = model._meta.get_field(name).max_length
        if limit and len(value) > limit:
            return JsonResponse({"error": f"{f['label']} is too long ({len(value)} of {limit} characters)"}, status=400)
        setattr(obj, name, value)
    if spec["model"] is Food and Food.objects.filter(name__iexact=obj.name).exclude(pk=obj.pk).exists():
        return JsonResponse({"error": f"There is already a food called {obj.name}"}, status=400)
    upload = request.FILES.get("photo")
    if upload:
        error = check_image(upload)
        if error:
            return JsonResponse({"error": error}, status=400)
    obj.save()
    if upload and hasattr(obj, "photo"):
        if obj.photo:
            obj.photo.delete(save=False)
        obj.photo = upload
        obj.save()
    elif post.get("remove_photo") and hasattr(obj, "photo") and obj.photo:
        obj.photo.delete(save=False)
        obj.photo = None
        obj.save()
    for l in _lang_list():
        for field in spec["translatable"]:
            key = f"tr__{l['code']}__{field}"
            if key in post:
                _set_translation(obj, field, l["code"], post.get(key))
    obj.save()
    return JsonResponse({"item": _item(spec, model.objects.get(pk=obj.pk))}, status=201)


@api_staff_required
@require_http_methods(["PATCH", "DELETE"])
def api_content_detail(request, kind, pk):
    spec = _spec_or_404(kind)
    obj = spec and spec["model"].objects.filter(pk=pk).first()
    if not obj:
        return JsonResponse({"error": "Not found"}, status=404)
    if request.method == "DELETE":
        if getattr(obj, "photo", None):
            obj.photo.delete(save=False)
        Translation.objects.filter(model=obj._meta.model_name, object_id=obj.pk).delete()
        obj.delete()
        return JsonResponse({"ok": True})
    data = body(request)
    if "is_published" in data:
        obj.is_published = bool(data["is_published"])
        obj.save()
    return JsonResponse({"item": _item(spec, obj)})
