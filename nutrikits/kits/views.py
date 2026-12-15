
import json
import random
from datetime import date
from decimal import Decimal, InvalidOperation
from math import ceil

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.conf import settings
from django.db.models import F, Max
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.core.cache import cache
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from . import languages
from .models import KIND_ICONS
from .models import (
    Fact,
    Advertisement,
    HealthFocus,
    Ingredient,
    Article,
    Food,
    PantryItem,
    Profile,
    Recipe,
    RecipeImage,
    RecipeIngredient,
)
from .services import (
    tr,
    tr_has,
    display_names,
    build_gap,
    media_info,
    pantry_map,
    recipe_to_dict,
    video_embed_url,
    visible_recipes,
)

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_VIDEO_BYTES = 50 * 1024 * 1024
MAX_AD_VIDEO_BYTES = 15 * 1024 * 1024
MAX_IMAGES_PER_RECIPE = 8


# ---------------------------------------------------------------- helpers

def api_login_required(view):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {"error": "Authentication required"},
                status=401
            )
        return view(request, *args, **kwargs)

    wrapper.__name__ = view.__name__
    return wrapper


def api_staff_required(view):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {"error": "Authentication required"},
                status=401
            )

        if not request.user.is_staff:
            return JsonResponse(
                {"error": "Staff only"},
                status=403
            )

        return view(request, *args, **kwargs)

    wrapper.__name__ = view.__name__
    return wrapper


def body(request):
    try:
        return json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}


def to_decimal(value, default=None):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return default


def ingredient_to_dict(i):
    return {
        "id": i.id,
        "name": i.name,
        "kinyarwanda_name": i.kinyarwanda_name,
        "category": i.category,
        "category_label": i.get_category_display(),
        "unit": i.unit,
        "price_per_unit_rwf": float(i.price_per_unit_rwf),
        "is_local": i.is_local,
    }


def lang_of(request):
    """A supported language code: saved choice, browser language, or English."""
    saved = request.COOKIES.get("nk_lang")

    if languages.is_supported(saved):
        return saved

    return languages.detect(
        request.META.get("HTTP_ACCEPT_LANGUAGE", "")
    )


# ---------------------------------------------------------------- learn (foods and guides)

def food_to_dict(f, full=False, lang="en"):
    lines = lambda t: [
        x.strip() for x in t.splitlines() if x.strip()
    ]

    names = display_names(f, lang)

    d = {
        "id": f.id,
        "name": names[0],
        "kinyarwanda_name": names[1],
        "kind": f.kind,
        "emoji": f.emoji,
        "summary": tr(f, "summary", lang),
        "photo": f.photo.url if f.photo else None,
        "reviewed_by": f.reviewed_by,
        "nutrients": [
            x.strip()
            for x in tr(f, "nutrients", lang).split(",")
            if x.strip()
        ],
        "n_benefits": len(lines(tr(f, "benefits", lang))),
        "n_cautions": len(lines(tr(f, "cautions", lang))),
        "in_recipes": (
            f.ingredient.recipe_items.filter(
                recipe__is_published=True
            ).count()
            if f.ingredient_id else 0
        ),
    }

    if full:
        d.update(
            benefits=lines(tr(f, "benefits", lang)),
            cautions=lines(tr(f, "cautions", lang)),
            tips=lines(tr(f, "tips", lang)),
            untranslated=(
                lang != "en"
                and not tr_has(f, "cautions", lang)
            ),
        )

        if f.ingredient_id:
            d["recipes"] = [
                {
                    "id": ri.recipe_id,
                    "title": tr(ri.recipe, "title", lang),
                    "emoji": ri.recipe.emoji,
                }
                for ri in f.ingredient.recipe_items.filter(
                    recipe__is_published=True
                ).select_related("recipe")[:6]
            ]

    return d


def api_facts(request):
    """Public facts in the visitor's language."""
    lang = lang_of(request)
    labels = dict(Fact.CATEGORIES)

    facts = [
        {
            "id": f.id,
            "text": tr(f, "text", lang),
            "category": f.category,
            "label": labels.get(f.category, ""),
        }
        for f in Fact.objects.filter(is_published=True)
    ]

    return JsonResponse({
        "facts": facts,
        "interval_ms": 5 * 60 * 1000,
    })


@api_login_required
def api_foods(request):
    """Return published foods with optional kind and keyword filters."""
    foods = Food.objects.filter(
        is_published=True
    ).select_related("ingredient")

    kind = request.GET.get("kind")

    if kind in dict(Food.KINDS):
        foods = foods.filter(kind=kind)

    q = request.GET.get("q", "").strip().lower()
    lang = lang_of(request)

    out = []

    for f in foods:
        search_text = (
            f"{f.name} "
            f"{tr(f, 'name', lang)} "
            f"{f.kinyarwanda_name} "
            f"{f.summary} "
            f"{tr(f, 'summary', lang)} "
            f"{f.nutrients}"
        ).lower()

        if q and not all(
            word in search_text for word in q.split()
        ):
            continue

        out.append(food_to_dict(f, lang=lang))

    order = [k for k, _ in Food.KINDS]

    out.sort(
        key=lambda d: (
            order.index(d["kind"]),
            d["name"].lower()
        )
    )

    return JsonResponse({"foods": out})


@api_login_required
def api_food_detail(request, pk):
    f = Food.objects.filter(
        pk=pk,
        is_published=True
    ).select_related("ingredient").first()

    if not f:
        return JsonResponse({"error": "Not found"}, status=404)

    return JsonResponse({
        "food": food_to_dict(
            f,
            full=True,
            lang=lang_of(request)
        )
    })


def article_to_dict(a, full=False, lang="en"):
    d = {
        "id": a.id,
        "title": tr(a, "title", lang),
        "emoji": a.emoji,
        "category": a.category,
        "summary": tr(a, "summary", lang),
        "reviewed_by": a.reviewed_by,
    }

    if full:
        d["body"] = tr(a, "body", lang)
        d["untranslated"] = (
            lang != "en"
            and not tr_has(a, "body", lang)
        )

    return d


@api_login_required
def api_articles(request):
    return JsonResponse({
        "articles": [
            article_to_dict(a, lang=lang_of(request))
            for a in Article.objects.filter(is_published=True)
        ]
    })


@api_login_required
def api_article_detail(request, pk):
    a = Article.objects.filter(
        pk=pk,
        is_published=True
    ).first()

    if not a:
        return JsonResponse({"error": "Not found"}, status=404)

    return JsonResponse({
        "article": article_to_dict(
            a,
            full=True,
            lang=lang_of(request)
        )
    })


def advertise(request):
    """Public page for businesses that want to advertise."""
    return render(
        request,
        "kits/advertise.html",
        {"ads_contact": ads_contact()}
    )


# ---------------------------------------------------------------- ads

def live_ads(placement):
    """Active ads for a placement in a random order."""
    ads = [
        a
        for a in Advertisement.objects.filter(
            placement__in=[placement, "both"]
        )
        if a.is_live()
    ]

    random.shuffle(ads)
    return ads


def ad_shares(placement):
    """Calculate the percentage share of each live advertisement."""
    ads = live_ads(placement)
    total = sum(a.weight for a in ads) or 1

    return {
        a.id: round(100 * a.weight / total)
        for a in ads
    }


@csrf_exempt
@require_http_methods(["POST"])
def ad_seen(request, pk):
    """Count an advertisement impression with throttling."""
    ip = request.META.get("REMOTE_ADDR", "")

    key = (
        f"adseen:{pk}:{ip}:"
        f"{hash(request.META.get('HTTP_USER_AGENT', '')) % 100000}"
    )

    if cache.add(key, 1, timeout=20):
        Advertisement.objects.filter(
            pk=pk,
            is_active=True
        ).update(
            impressions=F("impressions") + 1
        )

    return HttpResponse(status=204)


def ads_contact():
    phone = settings.ADS_CONTACT_PHONE.strip()

    return {
        "email": settings.ADS_CONTACT_EMAIL.strip(),
        "phone": phone,
        "whatsapp": "".join(
            c for c in phone if c.isdigit()
        ),
    }


def ad_to_dict(a):
    return {
        "id": a.id,
        "sponsor": a.sponsor,
        "headline": a.headline,
        "text": a.text,
        "image": a.image.url if a.image else None,
        "video": a.video.url if a.video else None,
        "weight": a.weight,
        "cta_label": a.cta_label,
        "go": reverse("ad_go", args=[a.id]),
    }


def ad_go(request, pk):
    """Count the click and redirect to the sponsor's website."""
    ad = Advertisement.objects.filter(pk=pk).first()

    if (
        not ad
        or not ad.is_live()
        or not ad.link_url.lower().startswith(
            ("http://", "https://")
        )
    ):
        raise Http404

    Advertisement.objects.filter(pk=pk).update(
        clicks=F("clicks") + 1
    )

    return HttpResponseRedirect(ad.link_url)


def api_ads(request):
    """Return live advertisements for a selected placement."""
    placement = request.GET.get("placement")

    if placement not in ("landing", "portal", "learn"):
        placement = "portal"

    ads = live_ads(placement)[:8]
    shares = ad_shares(placement)

    out = [
        dict(ad_to_dict(a), share=shares.get(a.id, 0))
        for a in ads
    ]

    return JsonResponse({
        "ads": out,
        "contact": ads_contact()
    })


def ad_admin_dict(a):
    d = ad_to_dict(a)

    d.update(
        link_url=a.link_url,
        placement=a.placement,
        is_active=a.is_active,
        live=a.is_live(),
        clicks=a.clicks,
        impressions=a.impressions,
        ctr=a.ctr,
        shares={
            p: ad_shares(p).get(a.id)
            for p in ("landing", "portal", "learn")
            if a.placement in (p, "both")
        },
        starts_on=(
            a.starts_on.isoformat()
            if a.starts_on else ""
        ),
        ends_on=(
            a.ends_on.isoformat()
            if a.ends_on else ""
        ),
    )

    return d


@api_staff_required
@require_http_methods(["GET", "POST"])
def api_admin_ads(request):
    """List, create, or update advertisements."""
    if request.method == "POST":
        f = request.POST

        ad = (
            Advertisement.objects.filter(
                pk=f.get("id")
            ).first()
            if f.get("id")
            else Advertisement()
        )

        if ad is None:
            return JsonResponse(
                {"error": "Not found"},
                status=404
            )

        link = f.get("link_url", "").strip()
        sponsor = f.get("sponsor", "").strip()
        headline = f.get("headline", "").strip()

        if not sponsor or not headline:
            return JsonResponse(
                {"error": "Sponsor and headline are required"},
                status=400
            )

        if not link.lower().startswith(
            ("http://", "https://")
        ):
            return JsonResponse(
                {
                    "error": (
                        "The link must start with "
                        "http:// or https://"
                    )
                },
                status=400
            )

        upload = request.FILES.get("image")

        if upload:
            error = check_image(upload)

            if error:
                return JsonResponse(
                    {"error": error},
                    status=400
                )

        vupload = request.FILES.get("video")

        if vupload:
            error = check_video(
                vupload,
                MAX_AD_VIDEO_BYTES
            )

            if error:
                return JsonResponse(
                    {"error": error},
                    status=400
                )

        dates = {}

        for key in ("starts_on", "ends_on"):
            raw = f.get(key, "").strip()

            try:
                dates[key] = (
                    date.fromisoformat(raw)
                    if raw else None
                )
            except ValueError:
                return JsonResponse(
                    {
                        "error": (
                            "Dates must look like 2026-12-31"
                        )
                    },
                    status=400
                )

        if (
            dates["starts_on"]
            and dates["ends_on"]
            and dates["ends_on"] < dates["starts_on"]
        ):
            return JsonResponse(
                {
                    "error": (
                        "The end date is before the start date"
                    )
                },
                status=400
            )

        ad.sponsor = sponsor[:60]
        ad.headline = headline[:80]
        ad.link_url = link
        ad.text = f.get("text", "").strip()[:160]
        ad.cta_label = (
            f.get("cta_label", "").strip()
            or "Learn more"
        )[:24]

        ad.placement = (
            f.get("placement")
            if f.get("placement") in dict(
                Advertisement.PLACEMENTS
            )
            else "both"
        )

        ad.is_active = f.get(
            "is_active", "1"
        ) not in ("0", "false", "")

        try:
            ad.weight = min(
                100,
                max(
                    1,
                    int(f.get("weight") or ad.weight or 10)
                )
            )
        except (TypeError, ValueError):
            return JsonResponse(
                {
                    "error": (
                        "Weight must be a number from 1 to 100"
                    )
                },
                status=400
            )

        ad.starts_on = dates["starts_on"]
        ad.ends_on = dates["ends_on"]

        if upload:
            if ad.image:
                ad.image.delete(save=False)

            ad.image = tidy_ad_image(upload)

        elif f.get("remove_image") and ad.image:
            ad.image.delete(save=False)
            ad.image = None

        if vupload:
            if ad.video:
                ad.video.delete(save=False)

            ad.video = vupload

        elif f.get("remove_video") and ad.video:
            ad.video.delete(save=False)
            ad.video = None

        ad.save()

        return JsonResponse(
            {"ad": ad_admin_dict(ad)},
            status=201
        )

    return JsonResponse({
        "ads": [
            ad_admin_dict(a)
            for a in Advertisement.objects.all()
        ],
        "contact": ads_contact()
    })


@api_staff_required
@require_http_methods(["DELETE"])
def api_admin_ad_detail(request, pk):
    ad = Advertisement.objects.filter(pk=pk).first()

    if not ad:
        return JsonResponse(
            {"error": "Not found"},
            status=404
        )

    for field in (ad.image, ad.video):
        if field:
            field.delete(save=False)

    ad.delete()

    return JsonResponse({"ok": True})


# ---------------------------------------------------------------- pages

def learn_foods(limit=10, lang="en"):
    """Foods for the landing teaser."""
    first = lambda t: next(
        (x.strip() for x in t.splitlines() if x.strip()),
        ""
    )

    picked = []
    seen = {}
    order = [k for k, _ in Food.KINDS]

    for f in sorted(
        Food.objects.filter(is_published=True),
        key=lambda x: (order.index(x.kind), x.name)
    ):
        if seen.get(f.kind, 0) >= 2:
            continue

        seen[f.kind] = seen.get(f.kind, 0) + 1

        names = display_names(f, lang)

        picked.append({
            "name": names[0],
            "kiny": names[1],
            "kind": f.kind,
            "emoji": f.emoji,
            "icon": KIND_ICONS.get(f.kind, "jar"),
            "summary": tr(f, "summary", lang),
            "good": first(tr(f, "benefits", lang)),
            "care": first(tr(f, "cautions", lang)),
        })

    return picked[:limit]


def landing(request):
    """Public marketing page with recipes, costs, and counts."""
    lang = lang_of(request)

    recipes = list(
        Recipe.objects.filter(
            is_published=True
        ).prefetch_related(
            "health_focuses",
            "items__ingredient",
            "images"
        )
    )

    cards = []

    for r in recipes:
        items = list(r.items.all())

        total = sum(
            i.quantity * i.ingredient.price_per_unit_rwf
            for i in items
        )

        per_serving = int(
            ceil(total / max(r.base_servings, 1))
        )

        images = list(r.images.all())

        cards.append({
            "id": r.id,
            "title": tr(r, "title", lang),
            "emoji": r.emoji,
            "meal_type": r.meal_type,
            "prep": r.prep_minutes,
            "kcal": r.calories_per_serving,
            "cover": images[0].image.url if images else None,
            "cost_pp": per_serving,
            "cost_label": f"{per_serving:,}",
            "focuses": [
                {
                    "slug": f.slug,
                    "name": tr(f, "name", lang),
                    "icon": f.icon,
                    "icon_name": f.icon_name,
                }
                for f in r.health_focuses.all()
            ],
            "_items": items,
            "_servings": r.base_servings,
            "_total": total,
        })

    group_defs = [
        (
            "breakfast",
            "Breakfasts",
            "Start the day with local grains, fruit and eggs."
        ),
        (
            "lunch",
            "Lunches",
            "Filling plates built on beans, greens and tubers."
        ),
        (
            "dinner",
            "Dinners",
            "Fish, chicken and vegetables for the family table."
        ),
        (
            "snack",
            "Snacks & drinks",
            "Quick bites that fit a healthy day."
        ),
    ]

    groups = [
        {
            "key": k,
            "label": label,
            "blurb": blurb,
            "recipes": [
                c for c in cards
                if c["meal_type"] == k
            ],
        }
        for k, label, blurb in group_defs
    ]

    groups = [
        g for g in groups if g["recipes"]
    ]

    example = None

    pick = max(
        (
            c for c in cards
            if len(c["_items"]) >= 5
        ),
        key=lambda c: len(c["_items"]),
        default=None
    )

    if pick:
        by_cost = sorted(
            pick["_items"],
            key=lambda i: (
                i.quantity
                * i.ingredient.price_per_unit_rwf
            )
        )

        have_items = by_cost[1:4]

        have_cost = int(ceil(sum(
            i.quantity * i.ingredient.price_per_unit_rwf
            for i in have_items
        )))

        full = int(ceil(pick["_total"]))

        example = {
            "title": pick["title"],
            "emoji": pick["emoji"],
            "servings": pick["_servings"],
            "full": f"{full:,}",
            "saved": f"{have_cost:,}",
            "pay": f"{max(full - have_cost, 0):,}",
            "have": [
                display_names(i.ingredient, lang)[0]
                for i in have_items
            ],
            "need": [
                display_names(i.ingredient, lang)[0]
                for i in pick["_items"]
                if i not in have_items
            ][:3],
        }

    cheapest = sorted(
        cards,
        key=lambda c: c["cost_pp"]
    )[:6]

    max_cost = max(
        (c["cost_pp"] for c in cheapest),
        default=1
    ) or 1

    for c in cheapest:
        c["bar"] = max(
            12,
            round(100 * c["cost_pp"] / max_cost)
        )

    local_names = list(
        Ingredient.objects.filter(
            is_local=True
        ).exclude(
            kinyarwanda_name=""
        ).values_list(
            "kinyarwanda_name",
            "name"
        )[:16]
    )

    focuses = list(HealthFocus.objects.all())

    public = [
        {
            k: v
            for k, v in c.items()
            if not k.startswith("_")
        }
        for c in cards
    ]

    cta_url = (
        reverse("portal")
        if request.user.is_authenticated
        else reverse("register")
    )

    shown = live_ads("landing")[:1]

    return render(
        request,
        "kits/landing.html",
        {
            "ads": shown,
            "learn_foods": learn_foods(lang=lang),
            "ads_contact": ads_contact(),
            "groups": groups,
            "cheapest": cheapest,
            "example": example,
            "focuses": focuses,
            "ticker": local_names,
            "cta_url": cta_url,
            "stats": {
                "meals": len(cards),
                "ingredients": Ingredient.objects.count(),
                "focuses": len(focuses),
                "quick": sum(
                    1 for c in cards if c["prep"] <= 30
                ),
            },
            "landing_data": {
                "cta_url": cta_url,
                "recipes": public,
                "focuses": [
                    {
                        "slug": f.slug,
                        "name": tr(f, "name", lang),
                        "icon": f.icon,
                        "icon_name": f.icon_name,
                        "description": tr(
                            f,
                            "description",
                            lang
                        ),
                    }
                    for f in focuses
                ],
            },
        },
    )


def register(request):
    consent_missing = False

    if request.method == "POST":
        form = UserCreationForm(request.POST)
        accepted = request.POST.get("accept_terms") == "on"

        if form.is_valid() and accepted:
            user = form.save()
            Profile.objects.create(user=user)
            login(request, user)

            return redirect("portal")

        consent_missing = not accepted

    else:
        form = UserCreationForm()

    return render(
        request,
        "kits/register.html",
        {
            "form": form,
            "consent_missing": consent_missing
        }
    )


@login_required
@ensure_csrf_cookie
def portal(request):
    Profile.objects.get_or_create(user=request.user)

    return render(
        request,
        "kits/portal.html"
    )


@ensure_csrf_cookie
@user_passes_test(lambda u: u.is_staff, login_url="login")
def dashboard(request):
    return render(
        request,
        "kits/dashboard.html"
    )


# ---------------------------------------------------------------- shared API

@api_login_required
def api_version(request):
    """Return a stamp used by the front end to detect recipe updates."""
    stamp = Recipe.objects.aggregate(
        m=Max("updated_at")
    )["m"]

    return JsonResponse({
        "recipes": stamp.isoformat() if stamp else None,
        "recipe_count": Recipe.objects.filter(
            is_published=True
        ).count(),
    })


@api_login_required
def api_meta(request):
    lang = lang_of(request)

    return JsonResponse({
        "focuses": [
            {
                "id": f.id,
                "slug": f.slug,
                "name": tr(f, "name", lang),
                "icon": f.icon,
                "icon_name": f.icon_name,
                "description": tr(
                    f,
                    "description",
                    lang
                ),
            }
            for f in HealthFocus.objects.all()
        ],
        "meal_types": [
            {"value": v, "label": l}
            for v, l in Recipe.MEAL_TYPES
        ],
        "categories": [
            {"value": v, "label": l}
            for v, l in Ingredient.CATEGORIES
        ],
        "units": [
            {"value": v, "label": l}
            for v, l in Ingredient.UNITS
        ],
        "food_kinds": [
            {"value": v, "label": l}
            for v, l in Food.KINDS
        ],
        "user": {
            "username": request.user.username,
            "is_staff": request.user.is_staff,
        },
    })


@api_login_required
def api_ingredients(request):
    return JsonResponse({
        "ingredients": [
            ingredient_to_dict(i)
            for i in Ingredient.objects.all()
        ]
    })


# ---------------------------------------------------------------- recipes (user)

def num(request, key, cast=float):
    """Read a numeric query parameter safely."""
    try:
        return cast(request.GET.get(key, ""))
    except (TypeError, ValueError):
        return None


SORTS = {
    "match": lambda r: (
        -r["match_percent"],
        r["missing_cost_rwf"]
    ),
    "cost": lambda r: (
        r["missing_cost_rwf"],
        -r["match_percent"]
    ),
    "savings": lambda r: (
        -r["savings_rwf"],
        r["missing_cost_rwf"]
    ),
    "total": lambda r: (
        r["full_cost_rwf"],
        r["title"]
    ),
    "prep": lambda r: (
        r["prep_minutes"],
        r["title"]
    ),
    "calories": lambda r: (
        r["calories_per_serving"],
        r["title"]
    ),
    "newest": lambda r: -r["id"],
    "title": lambda r: r["title"].lower(),
}


@api_login_required
def api_recipes(request):
    """
    Optional recipe filters:
    focus, meal, q, max_cost, max_prep, max_kcal,
    min_match, max_missing, pantry, uses, cat, video.
    """
    focus = [
        s for s in request.GET.get("focus", "").split(",")
        if s
    ]

    meal = request.GET.get("meal") or None
    q = request.GET.get("q", "").strip().lower()

    pantry = pantry_map(request.user)
    lang = lang_of(request)

    recipes = visible_recipes(
        request.user,
        focus,
        meal
    )

    uses = set()

    for part in request.GET.get("uses", "").split(","):
        if part.strip().isdigit():
            uses.add(int(part))

    cat = request.GET.get("cat", "")

    max_cost = num(request, "max_cost")
    max_prep = num(request, "max_prep")
    max_kcal = num(request, "max_kcal")

    min_match = num(request, "min_match")
    max_missing = num(request, "max_missing", int)

    data = []

    for r in recipes:
        ing_ids = {
            i.ingredient_id
            for i in r.items.all()
        }

        if uses and not uses <= ing_ids:
            continue

        if cat and not any(
            i.ingredient.category == cat
            for i in r.items.all()
        ):
            continue

        if q:
            hay = " ".join(
                [r.title, r.description, r.title_rw,
                 tr(r, "title", lang)]
                + [
                    (
                        f"{i.ingredient.name} "
                        f"{i.ingredient.kinyarwanda_name} "
                        f"{tr(i.ingredient, 'name', lang)}"
                    )
                    for i in r.items.all()
                ]
                + [
                    f"{f.name} {tr(f, 'name', lang)}"
                    for f in r.health_focuses.all()
                ]
            ).lower()

            if not all(
                word in hay for word in q.split()
            ):
                continue

        d = recipe_to_dict(
            r,
            pantry,
            lang=lang
        )

        if (
            max_cost is not None
            and d["missing_cost_rwf"] > max_cost
        ):
            continue

        if (
            max_prep is not None
            and d["prep_minutes"] > max_prep
        ):
            continue

        if (
            max_kcal is not None
            and d["calories_per_serving"] > max_kcal
        ):
            continue

        if (
            min_match is not None
            and d["match_percent"] < min_match
        ):
            continue

        if (
            max_missing is not None
            and d["missing_count"] > max_missing
        ):
            continue

        if (
            request.GET.get("pantry") == "1"
            and d["pantry_hits"] == 0
        ):
            continue

        if (
            request.GET.get("video") == "1"
            and not d["video"]
        ):
            continue

        data.append(d)

    data.sort(
        key=SORTS.get(
            request.GET.get("sort", "match"),
            SORTS["match"]
        )
    )

    return JsonResponse({"recipes": data})


@api_login_required
def api_recipe_detail(request, pk):
    """Return one published recipe with a safe serving quantity."""
    try:
        recipe = Recipe.objects.prefetch_related(
            "health_focuses",
            "items__ingredient",
            "images"
        ).get(
            pk=pk,
            is_published=True
        )

    except Recipe.DoesNotExist:
        return JsonResponse(
            {"error": "Not found"},
            status=404
        )

    try:
        servings = int(
            request.GET.get("servings")
            or recipe.base_servings
        )

    except (TypeError, ValueError):
        servings = recipe.base_servings

    servings = max(
        1,
        min(servings, 20)
    )

    return JsonResponse(
        recipe_to_dict(
            recipe,
            pantry_map(request.user),
            servings=servings,
            lang=lang_of(request)
        )
    )


# ---------------------------------------------------------------- pantry

@api_login_required
@require_http_methods(["GET", "POST"])
def api_pantry(request):
    if request.method == "POST":
        data = body(request)

        qty = to_decimal(data.get("quantity"))

        try:
            ing = Ingredient.objects.get(
                pk=data.get("ingredient_id")
            )

        except (
            Ingredient.DoesNotExist,
            ValueError,
            TypeError
        ):
            return JsonResponse(
                {"error": "Unknown ingredient"},
                status=400
            )

        if qty is None or qty < 0:
            return JsonResponse(
                {
                    "error": (
                        "Quantity must be a positive number"
                    )
                },
                status=400
            )

        if qty == 0:
            PantryItem.objects.filter(
                user=request.user,
                ingredient=ing
            ).delete()

        else:
            PantryItem.objects.update_or_create(
                user=request.user,
                ingredient=ing,
                defaults={"quantity": qty}
            )

    items = PantryItem.objects.filter(
        user=request.user
    ).select_related("ingredient")

    return JsonResponse({
        "pantry": [
            {
                "ingredient": ingredient_to_dict(p.ingredient),
                "quantity": float(p.quantity)
            }
            for p in items
        ]
    })


@api_login_required
@require_http_methods(["DELETE"])
def api_pantry_delete(request, ingredient_id):
    PantryItem.objects.filter(
        user=request.user,
        ingredient_id=ingredient_id
    ).delete()

    return JsonResponse({"ok": True})


# ---------------------------------------------------------------- profile

@api_login_required
@require_http_methods(["GET", "POST"])
def api_profile(request):
    profile, _ = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":
        data = body(request)

        profile.allergies = str(
            data.get("allergies", "")
        )[:200]

        profile.save()

        focuses = data.get("focuses", [])

        if not isinstance(focuses, list):
            focuses = []

        profile.health_focuses.set(
            HealthFocus.objects.filter(
                slug__in=focuses
            )
        )

    return JsonResponse({
        "focuses": [
            f.slug
            for f in profile.health_focuses.all()
        ],
        "allergies": profile.allergies,
    })


# ---------------------------------------------------------------- admin dashboard API

def admin_recipe_dict(r):
    return {
        "id": r.id,
        "title": r.title,
        "description": r.description,
        "instructions": r.instructions,
        "emoji": r.emoji,
        "meal_type": r.meal_type,
        "prep_minutes": r.prep_minutes,
        "base_servings": r.base_servings,
        "calories_per_serving": r.calories_per_serving,
        "doctor_note": r.doctor_note,
        "title_rw": r.title_rw,
        "description_rw": r.description_rw,
        "instructions_rw": r.instructions_rw,
        "doctor_note_rw": r.doctor_note_rw,
        "is_published": r.is_published,
        "focuses": [
            f.slug
            for f in r.health_focuses.all()
        ],
        "items": [
            {
                "ingredient_id": i.ingredient_id,
                "name": i.ingredient.name,
                "quantity": float(i.quantity),
            }
            for i in r.items.all()
        ],
        "images": [
            {
                "id": i.id,
                "url": i.image.url
            }
            for i in r.images.all()
        ],
        "video": media_info(r)[1],
        "video_url": r.video_url,
        "has_video_file": bool(r.video_file),
        "updated_at": r.updated_at.isoformat(),
    }


@api_staff_required
@require_http_methods(["GET", "POST"])
def api_admin_recipes(request):
    if request.method == "POST":
        data = body(request)

        title = str(
            data.get("title", "")
        ).strip()

        items = data.get("items") or []

        if not title:
            return JsonResponse(
                {"error": "Title is required"},
                status=400
            )

        if not isinstance(items, list) or not items:
            return JsonResponse(
                {"error": "Add at least one ingredient"},
                status=400
            )

        clean = {}

        for row in items:
            if not isinstance(row, dict):
                return JsonResponse(
                    {
                        "error": (
                            "Every ingredient row needs "
                            "a valid ingredient and quantity"
                        )
                    },
                    status=400
                )

            qty = to_decimal(row.get("quantity"))

            ingredient_id = row.get("ingredient_id")

            if (
                qty is None
                or qty <= 0
                or not Ingredient.objects.filter(
                    pk=ingredient_id
                ).exists()
            ):
                return JsonResponse(
                    {
                        "error": (
                            "Every ingredient row needs "
                            "a valid ingredient and quantity"
                        )
                    },
                    status=400
                )

            clean[int(ingredient_id)] = qty

        def num(key, default):
            try:
                return max(
                    1,
                    int(data.get(key) or default)
                )
            except (TypeError, ValueError):
                return default

        focuses = data.get("focuses", [])

        if not isinstance(focuses, list):
            focuses = []

        with transaction.atomic():
            recipe = (
                Recipe.objects.filter(
                    pk=data.get("id")
                ).first()
                or Recipe()
            )

            recipe.title = title[:120]
            recipe.description = str(
                data.get("description", "")
            )
            recipe.instructions = str(
                data.get("instructions", "")
            )
            recipe.emoji = str(
                data.get("emoji") or "🍲"
            )[:8]

            meal = data.get("meal_type")

            recipe.meal_type = (
                meal
                if meal in dict(Recipe.MEAL_TYPES)
                else "lunch"
            )

            recipe.prep_minutes = num(
                "prep_minutes", 30
            )

            recipe.base_servings = num(
                "base_servings", 2
            )

            recipe.calories_per_serving = num(
                "calories_per_serving", 400
            )

            recipe.doctor_note = str(
                data.get("doctor_note", "")
            )[:240]

            recipe.title_rw = str(
                data.get("title_rw", "")
            ).strip()[:140]

            recipe.description_rw = str(
                data.get("description_rw", "")
            )

            recipe.instructions_rw = str(
                data.get("instructions_rw", "")
            )

            recipe.doctor_note_rw = str(
                data.get("doctor_note_rw", "")
            )[:300]

            recipe.is_published = bool(
                data.get("is_published", True)
            )

            recipe.save()

            recipe.health_focuses.set(
                HealthFocus.objects.filter(
                    slug__in=focuses
                )
            )

            recipe.items.all().delete()

            RecipeIngredient.objects.bulk_create([
                RecipeIngredient(
                    recipe=recipe,
                    ingredient_id=i,
                    quantity=q
                )
                for i, q in clean.items()
            ])

        recipe = Recipe.objects.prefetch_related(
            "health_focuses",
            "items__ingredient",
            "images"
        ).get(pk=recipe.pk)

        return JsonResponse(
            {"recipe": admin_recipe_dict(recipe)},
            status=201
        )

    recipes = Recipe.objects.prefetch_related(
        "health_focuses",
        "items__ingredient",
        "images"
    ).order_by("-updated_at")

    return JsonResponse({
        "recipes": [
            admin_recipe_dict(r)
            for r in recipes
        ]
    })


@api_staff_required
@require_http_methods(["DELETE", "PATCH"])
def api_admin_recipe_detail(request, pk):
    recipe = Recipe.objects.filter(
        pk=pk
    ).first()

    if not recipe:
        return JsonResponse(
            {"error": "Not found"},
            status=404
        )

    if request.method == "DELETE":
        recipe.delete()
        return JsonResponse({"ok": True})

    data = body(request)

    if "is_published" in data:
        recipe.is_published = bool(
            data["is_published"]
        )
        recipe.save()

    return JsonResponse({
        "ok": True,
        "is_published": recipe.is_published
    })


# ---- recipe media (photos + demo video) -------------------------------------

def check_image(f):
    """Return an error message, or None if the photo is acceptable."""
    if f.size > MAX_IMAGE_BYTES:
        return f"'{f.name}' is larger than 5 MB"

    fmt = None

    try:
        from PIL import Image

        img = Image.open(f)
        fmt = img.format
        img.verify()

    except Exception:
        return f"'{f.name}' is not a valid image"

    finally:
        f.seek(0)

    if fmt not in ("JPEG", "PNG", "WEBP"):
        return "Photos must be JPG, PNG or WebP"

    return None


def tidy_ad_image(upload):
    """Resize and optimize advertisement images."""
    from io import BytesIO

    from django.core.files.base import ContentFile
    from PIL import Image, ImageOps

    img = ImageOps.exif_transpose(
        Image.open(upload)
    )

    img.thumbnail((1000, 1000))

    buf = BytesIO()

    if img.mode in ("RGBA", "LA", "P"):
        img.convert("RGBA").save(
            buf,
            "PNG",
            optimize=True
        )
        ext = ".png"

    else:
        img.convert("RGB").save(
            buf,
            "JPEG",
            quality=85,
            optimize=True
        )
        ext = ".jpg"

    return ContentFile(
        buf.getvalue(),
        name="ad" + ext
    )


def check_video(f, limit=MAX_VIDEO_BYTES):
    """Validate the uploaded MP4 or WebM video."""
    if f.size > limit:
        mb = limit // (1024 * 1024)

        return (
            f"Video must be {mb} MB or smaller"
            + (
                ". For longer videos, paste a YouTube "
                "or Vimeo link instead"
                if limit == MAX_VIDEO_BYTES
                else ". Keep ad clips short (10 to 20 seconds)"
            )
        )

    name = f.name.lower()

    head = f.read(12)
    f.seek(0)

    if name.endswith(".mp4") and head[4:8] == b"ftyp":
        return None

    if (
        name.endswith(".webm")
        and head[:4] == b"\x1a\x45\xdf\xa3"
    ):
        return None

    return "Video must be a valid MP4 or WebM file"


@api_staff_required
@require_http_methods(["POST"])
def api_admin_recipe_images(request, pk):
    """Validate and upload recipe photos safely."""
    recipe = Recipe.objects.filter(
        pk=pk
    ).first()

    if not recipe:
        return JsonResponse(
            {"error": "Not found"},
            status=404
        )

    files = request.FILES.getlist("images")

    if not files:
        return JsonResponse(
            {"error": "Choose at least one photo"},
            status=400
        )

    if len(files) > MAX_IMAGES_PER_RECIPE:
        return JsonResponse(
            {
                "error": (
                    f"A recipe can have at most "
                    f"{MAX_IMAGES_PER_RECIPE} photos"
                )
            },
            status=400
        )

    # Validate every photo before saving any photo.
    for f in files:
        error = check_image(f)

        if error:
            return JsonResponse(
                {"error": error},
                status=400
            )

    with transaction.atomic():
        recipe = Recipe.objects.select_for_update().get(
            pk=pk
        )

        current_count = recipe.images.count()

        if (
            current_count + len(files)
            > MAX_IMAGES_PER_RECIPE
        ):
            return JsonResponse(
                {
                    "error": (
                        f"A recipe can have at most "
                        f"{MAX_IMAGES_PER_RECIPE} photos"
                    )
                },
                status=400
            )

        position = recipe.images.aggregate(
            m=Max("position")
        )["m"] or 0

        for f in files:
            position += 1

            RecipeImage.objects.create(
                recipe=recipe,
                image=f,
                position=position
            )

        recipe.save()

    updated_recipe = Recipe.objects.prefetch_related(
        "images"
    ).get(pk=pk)

    return JsonResponse(
        {
            "images": media_info(updated_recipe)[0]
        },
        status=201
    )


@api_staff_required
@require_http_methods(["DELETE"])
def api_admin_recipe_image_detail(request, pk, image_id):
    image = RecipeImage.objects.filter(
        pk=image_id,
        recipe_id=pk
    ).first()

    if not image:
        return JsonResponse(
            {"error": "Not found"},
            status=404
        )

    recipe = image.recipe

    image.delete()
    recipe.save()

    return JsonResponse({"ok": True})


@api_staff_required
@require_http_methods(["POST"])
def api_admin_recipe_video(request, pk):
    """Attach or remove a recipe video."""
    recipe = Recipe.objects.filter(
        pk=pk
    ).first()

    if not recipe:
        return JsonResponse(
            {"error": "Not found"},
            status=404
        )

    upload = request.FILES.get("video")
    url = request.POST.get(
        "video_url", ""
    ).strip()

    if upload:
        error = check_video(upload)

        if error:
            return JsonResponse(
                {"error": error},
                status=400
            )

        if recipe.video_file:
            recipe.video_file.delete(save=False)

        recipe.video_file = upload
        recipe.video_url = ""

    elif url:
        if not video_embed_url(url):
            return JsonResponse(
                {
                    "error": (
                        "Only YouTube or Vimeo links are supported"
                    )
                },
                status=400
            )

        if recipe.video_file:
            recipe.video_file.delete(save=False)
            recipe.video_file = None

        recipe.video_url = url

    elif request.POST.get("clear"):
        if recipe.video_file:
            recipe.video_file.delete(save=False)

        recipe.video_file = None
        recipe.video_url = ""

    else:
        return JsonResponse(
            {
                "error": (
                    "Upload a video file or paste "
                    "a YouTube/Vimeo link"
                )
            },
            status=400
        )

    recipe.save()

    return JsonResponse({
        "video": media_info(recipe)[1]
    })


@api_staff_required
@require_http_methods(["POST"])
def api_admin_ingredients(request):
    data = body(request)

    name = str(
        data.get("name", "")
    ).strip()

    price = to_decimal(
        data.get("price_per_unit_rwf")
    )

    if not name or price is None or price < 0:
        return JsonResponse(
            {
                "error": (
                    "Name and a valid price are required"
                )
            },
            status=400
        )

    ing, _ = Ingredient.objects.update_or_create(
        name__iexact=name,
        defaults={
            "name": name,
            "kinyarwanda_name": str(
                data.get("kinyarwanda_name", "")
            )[:80],
            "category": (
                data.get("category")
                if data.get("category")
                in dict(Ingredient.CATEGORIES)
                else "veg"
            ),
            "unit": (
                data.get("unit")
                if data.get("unit")
                in dict(Ingredient.UNITS)
                else "g"
            ),
            "price_per_unit_rwf": price,
            "is_local": bool(
                data.get("is_local", True)
            ),
        },
    )

    return JsonResponse(
        {"ingredient": ingredient_to_dict(ing)},
        status=201
    )


@api_staff_required
def api_admin_stats(request):
    from django.db.models import Sum

    ads = Advertisement.objects.aggregate(
        i=Sum("impressions"),
        c=Sum("clicks")
    )

    return JsonResponse({
        "recipes": Recipe.objects.count(),
        "published": Recipe.objects.filter(
            is_published=True
        ).count(),
        "ingredients": Ingredient.objects.count(),
        "foods": Food.objects.count(),
        "guides": Article.objects.count(),
        "users": Profile.objects.count(),
        "ad_impressions": ads["i"] or 0,
        "ad_clicks": ads["c"] or 0,
    })
