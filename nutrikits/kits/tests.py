import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from .models import Advertisement, Article, Food, Ingredient, PantryItem, Profile, Recipe
from .services import build_gap, pantry_map

User = get_user_model()


class NutriKitsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    def setUp(self):
        self.demo = User.objects.get(username="demo")
        self.admin = User.objects.get(username="admin")

    def post_json(self, url, data):
        return self.client.post(url, json.dumps(data), content_type="application/json")

    # ---- matching engine
    def test_gap_uses_pantry_and_scales_servings(self):
        recipe = Recipe.objects.get(title="Isombe with Sweet Potato")
        pantry = pantry_map(self.demo)  # demo has 500g sweet potato, onion, salt, oil
        gap = build_gap(recipe, pantry)
        sweet = next(l for l in gap["lines"] if l["name"] == "Sweet potato")
        self.assertTrue(sweet["in_pantry"])
        self.assertGreater(gap["match_percent"], 0)
        self.assertEqual(gap["full_cost_rwf"] - gap["missing_cost_rwf"], gap["savings_rwf"])
        # doubling servings needs 800g sweet potato; only 500g in pantry -> 300g missing
        gap4 = build_gap(recipe, pantry, servings=4)
        sweet4 = next(l for l in gap4["lines"] if l["name"] == "Sweet potato")
        self.assertEqual(sweet4["missing"], 300.0)

    def test_piece_ingredients_round_up(self):
        recipe = Recipe.objects.get(title="Avocado & Egg Breakfast Plate")
        gap = build_gap(recipe, {}, servings=3)  # 1.5 avocado -> buy 2
        avocado = next(l for l in gap["lines"] if l["name"] == "Avocado")
        self.assertEqual(avocado["missing"], 2.0)

    # ---- auth
    def test_api_requires_login(self):
        self.assertEqual(self.client.get("/api/recipes/").status_code, 401)

    def test_portal_redirects_when_anonymous(self):
        self.assertEqual(self.client.get("/app/").status_code, 302)

    def test_landing_is_public_and_has_safety_section(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'id="safety"')
        self.assertContains(r, "not a medical service")

    def test_register_creates_profile(self):
        r = self.client.post("/register/", {"username": "newuser", "password1": "Str0ng-pass-99", "password2": "Str0ng-pass-99", "accept_terms": "on"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Profile.objects.filter(user__username="newuser").exists())

    def test_register_requires_safety_acknowledgement(self):
        r = self.client.post("/register/", {"username": "nocheck", "password1": "Str0ng-pass-99", "password2": "Str0ng-pass-99"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "confirm you have read the safety notice")
        self.assertFalse(Profile.objects.filter(user__username="nocheck").exists())

    # ---- recipes + filters
    def test_focus_filter_and_sorting(self):
        self.client.force_login(self.demo)
        data = self.client.get("/api/recipes/?focus=hypertension&sort=match").json()["recipes"]
        self.assertTrue(data)
        for r in data:
            self.assertIn("hypertension", [f["slug"] for f in r["focuses"]])
        pct = [r["match_percent"] for r in data]
        self.assertEqual(pct, sorted(pct, reverse=True))

    def test_allergy_hides_recipes(self):
        self.client.force_login(self.demo)
        before = len(self.client.get("/api/recipes/").json()["recipes"])
        self.post_json("/api/profile/", {"allergies": "Groundnuts", "focuses": []})
        after = self.client.get("/api/recipes/").json()["recipes"]
        self.assertLess(len(after), before)
        self.assertNotIn("Isombe with Sweet Potato", [r["title"] for r in after])

    # ---- pantry
    def test_pantry_add_update_remove(self):
        self.client.force_login(self.demo)
        rice = Ingredient.objects.get(name="Rice")
        self.post_json("/api/pantry/", {"ingredient_id": rice.id, "quantity": 500})
        self.assertEqual(PantryItem.objects.get(user=self.demo, ingredient=rice).quantity, Decimal("500"))
        self.post_json("/api/pantry/", {"ingredient_id": rice.id, "quantity": 0})  # zero removes
        self.assertFalse(PantryItem.objects.filter(user=self.demo, ingredient=rice).exists())
        bad = self.post_json("/api/pantry/", {"ingredient_id": rice.id, "quantity": -5})
        self.assertEqual(bad.status_code, 400)

    def test_non_staff_blocked_from_admin_api(self):
        self.client.force_login(self.demo)
        self.assertEqual(self.client.get("/api/admin/recipes/").status_code, 403)
        self.assertEqual(self.client.get("/dashboard/").status_code, 302)

    def test_admin_publish_updates_version_for_live_sync(self):
        self.client.force_login(self.demo)
        v1 = self.client.get("/api/version/").json()
        self.client.force_login(self.admin)
        tomato = Ingredient.objects.get(name="Tomato")
        res = self.post_json("/api/admin/recipes/", {
            "title": "Test Kit", "focuses": ["diabetes"], "meal_type": "lunch",
            "items": [{"ingredient_id": tomato.id, "quantity": 100}, {"ingredient_id": tomato.id, "quantity": 250}],
        })
        self.assertEqual(res.status_code, 201)
        recipe = Recipe.objects.get(title="Test Kit")
        self.assertEqual(recipe.items.count(), 1)  # duplicate rows collapse
        self.assertEqual(recipe.items.get().quantity, Decimal("250"))
        self.client.force_login(self.demo)
        v2 = self.client.get("/api/version/").json()
        self.assertNotEqual(v1, v2)
        self.assertIn("Test Kit", [r["title"] for r in self.client.get("/api/recipes/").json()["recipes"]])

    def test_admin_validation_and_unpublish(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.post_json("/api/admin/recipes/", {"title": "", "items": []}).status_code, 400)
        self.assertEqual(self.post_json("/api/admin/recipes/", {"title": "x", "items": []}).status_code, 400)
        recipe = Recipe.objects.first()
        self.client.patch(f"/api/admin/recipes/{recipe.id}/", json.dumps({"is_published": False}), content_type="application/json")
        self.client.force_login(self.demo)
        self.assertNotIn(recipe.title, [r["title"] for r in self.client.get("/api/recipes/").json()["recipes"]])

    def test_pages_render(self):
        self.client.force_login(self.admin)
        for url in ["/", "/app/", "/dashboard/"]:
            self.assertEqual(self.client.get(url).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get("/login/").status_code, 200)
        self.assertEqual(self.client.get("/register/").status_code, 200)


# ======================================================================= media (photos + video)
import io
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image

from .services import video_embed_url

TMP_MEDIA = tempfile.mkdtemp(prefix="nutrikits-test-media-")


def make_png(name="photo.png", size=(40, 30)):
    buf = io.BytesIO()
    Image.new("RGB", size, "green").save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


def fake_mp4(name="demo.mp4", extra=1024):
    return SimpleUploadedFile(name, b"\x00\x00\x00\x18ftypmp42" + b"\x00" * extra, content_type="video/mp4")


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class MediaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.admin = User.objects.get(username="admin")
        self.demo = User.objects.get(username="demo")
        self.recipe = Recipe.objects.get(title="Isombe with Sweet Potato")
        self.client.force_login(self.admin)

    def upload_images(self, *files):
        return self.client.post(f"/api/admin/recipes/{self.recipe.id}/images/", {"images": list(files)})

    def post_video(self, **data):
        return self.client.post(f"/api/admin/recipes/{self.recipe.id}/video/", data)

    # ---- photos
    def test_upload_multiple_photos_and_cover_in_user_api(self):
        res = self.upload_images(make_png("a.png"), make_png("b.png"))
        self.assertEqual(res.status_code, 201)
        self.assertEqual(self.recipe.images.count(), 2)
        self.client.force_login(self.demo)
        data = self.client.get(f"/api/recipes/{self.recipe.id}/").json()
        self.assertEqual(len(data["images"]), 2)
        self.assertEqual(data["cover"], data["images"][0]["url"])
        listed = next(r for r in self.client.get("/api/recipes/").json()["recipes"] if r["id"] == self.recipe.id)
        self.assertTrue(listed["cover"])

    def test_fake_image_rejected(self):
        bad = SimpleUploadedFile("evil.png", b"not really an image", content_type="image/png")
        self.assertEqual(self.upload_images(bad).status_code, 400)
        self.assertEqual(self.recipe.images.count(), 0)

    def test_oversized_image_rejected(self):
        big = SimpleUploadedFile("big.png", make_png().read() + b"\x00" * (5 * 1024 * 1024), content_type="image/png")
        res = self.upload_images(big)
        self.assertEqual(res.status_code, 400)
        self.assertIn("5 MB", res.json()["error"])

    def test_max_eight_photos(self):
        for i in range(8):
            self.assertEqual(self.upload_images(make_png(f"{i}.png")).status_code, 201)
        res = self.upload_images(make_png("9.png"))
        self.assertEqual(res.status_code, 400)
        self.assertIn("at most 8", res.json()["error"])

    def test_delete_photo_removes_file(self):
        self.upload_images(make_png())
        img = self.recipe.images.get()
        path = img.image.path
        import os

        self.assertTrue(os.path.exists(path))
        self.assertEqual(self.client.delete(f"/api/admin/recipes/{self.recipe.id}/images/{img.id}/").status_code, 200)
        self.assertFalse(os.path.exists(path))

    # ---- video
    def test_upload_video_file(self):
        res = self.post_video(video=fake_mp4())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["video"]["type"], "file")
        self.recipe.refresh_from_db()
        self.assertTrue(self.recipe.video_file)

    def test_fake_or_oversized_video_rejected(self):
        bad = SimpleUploadedFile("x.mp4", b"this is not a video", content_type="video/mp4")
        self.assertEqual(self.post_video(video=bad).status_code, 400)
        big = fake_mp4(extra=50 * 1024 * 1024)
        res = self.post_video(video=big)
        self.assertEqual(res.status_code, 400)
        self.assertIn("50 MB", res.json()["error"])
        exe = SimpleUploadedFile("x.exe", b"\x00\x00\x00\x18ftypmp42", content_type="video/mp4")
        self.assertEqual(self.post_video(video=exe).status_code, 400)

    def test_youtube_link_becomes_embed_and_other_sites_rejected(self):
        res = self.post_video(video_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["video"], {"type": "embed", "url": "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"})
        self.assertEqual(self.post_video(video_url="https://evil.example.com/watch?v=dQw4w9WgXcQ").status_code, 400)
        self.assertEqual(self.post_video(video_url="javascript:alert(1)").status_code, 400)

    def test_file_replaces_link_and_clear_removes_all(self):
        self.post_video(video_url="https://youtu.be/dQw4w9WgXcQ")
        self.post_video(video=fake_mp4())
        self.recipe.refresh_from_db()
        self.assertTrue(self.recipe.video_file)
        self.assertEqual(self.recipe.video_url, "")
        self.assertEqual(self.post_video(clear="1").status_code, 200)
        self.recipe.refresh_from_db()
        self.assertFalse(self.recipe.video_file)
        self.client.force_login(self.demo)
        self.assertIsNone(self.client.get(f"/api/recipes/{self.recipe.id}/").json()["video"])

    def test_video_embed_url_parsing(self):
        ok = {
            "https://youtu.be/dQw4w9WgXcQ": "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
            "https://m.youtube.com/watch?v=dQw4w9WgXcQ&t=5": "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
            "https://www.youtube.com/shorts/dQw4w9WgXcQ": "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
            "https://vimeo.com/123456789": "https://player.vimeo.com/video/123456789",
        }
        for src, expected in ok.items():
            self.assertEqual(video_embed_url(src), expected)
        for bad in ["", "ftp://youtu.be/dQw4w9WgXcQ", "https://youtube.com.evil.com/watch?v=dQw4w9WgXcQ", "https://youtube.com/watch?v=short"]:
            self.assertIsNone(video_embed_url(bad))

    # ---- permissions + sync
    def test_non_staff_cannot_upload(self):
        self.client.force_login(self.demo)
        self.assertEqual(self.upload_images(make_png()).status_code, 403)
        self.assertEqual(self.post_video(clear="1").status_code, 403)

    def test_media_change_bumps_live_sync_version(self):
        self.client.force_login(self.demo)
        v1 = self.client.get("/api/version/").json()
        self.client.force_login(self.admin)
        self.upload_images(make_png())
        self.client.force_login(self.demo)
        self.assertNotEqual(v1, self.client.get("/api/version/").json())

    def test_deleting_recipe_removes_video_file(self):
        import os

        self.post_video(video=fake_mp4())
        self.recipe.refresh_from_db()
        path = self.recipe.video_file.path
        self.assertTrue(os.path.exists(path))
        self.client.delete(f"/api/admin/recipes/{self.recipe.id}/")
        self.assertFalse(os.path.exists(path))


# ======================================================================= landing page data + pages
class LandingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    @staticmethod
    def rwf(text):
        return int(text.replace(",", ""))

    def test_landing_uses_database_content(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Isombe with Sweet Potato")
        self.assertEqual(r.context["stats"]["meals"], Recipe.objects.filter(is_published=True).count())
        self.assertEqual(r.context["stats"]["ingredients"], Ingredient.objects.count())
        self.assertTrue(r.context["groups"])
        costs = [c["cost_pp"] for c in r.context["cheapest"]]
        self.assertEqual(costs, sorted(costs))

    def test_budget_example_arithmetic_is_consistent(self):
        ex = self.client.get("/").context["example"]
        full, saved, pay = (self.rwf(ex[k]) for k in ("full", "saved", "pay"))
        self.assertEqual(pay, full - saved)
        self.assertGreater(saved, 0)
        self.assertLess(saved, full)  # a realistic example never claims everything is already owned

    def test_unpublished_recipe_hidden_from_landing(self):
        # (The hero card is a static, labelled "Example", so check the database-driven parts of the page.)
        title = "Isombe with Sweet Potato"
        Recipe.objects.filter(title=title).update(is_published=False)
        r = self.client.get("/")
        shown = [x["title"] for g in r.context["groups"] for x in g["recipes"]]
        shown += [c["title"] for c in r.context["cheapest"]]
        shown += [x["title"] for x in r.context["landing_data"]["recipes"]]
        self.assertNotIn(title, shown)
        self.assertEqual(r.context["stats"]["meals"], Recipe.objects.filter(is_published=True).count())

    def test_landing_survives_empty_database(self):
        Recipe.objects.all().delete()
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.context["example"])
        self.assertEqual(r.context["groups"], [])

    def test_landing_cta_depends_on_login(self):
        self.assertEqual(self.client.get("/").context["cta_url"], "/register/")
        self.client.force_login(User.objects.get(username="demo"))
        self.assertEqual(self.client.get("/").context["cta_url"], "/app/")

    def test_all_pages_render_with_shared_theme(self):
        for url in ["/login/", "/register/"]:
            self.assertContains(self.client.get(url), "auth-split")
        self.client.force_login(User.objects.get(username="admin"))
        self.assertContains(self.client.get("/app/"), 'id="closest"')
        self.assertContains(self.client.get("/dashboard/"), "phero")



# ======================================================================= filters, ads, no delivery
from datetime import timedelta

from django.utils import timezone


class FilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    def setUp(self):
        self.demo = User.objects.get(username="demo")
        self.client.force_login(self.demo)

    def recipes(self, **params):
        res = self.client.get("/api/recipes/", params)
        self.assertEqual(res.status_code, 200)
        return res.json()["recipes"]

    def test_budget_filter_and_sorting(self):
        everything = self.recipes()
        cap = sorted(r["missing_cost_rwf"] for r in everything)[len(everything) // 2]
        cheap = self.recipes(max_cost=cap)
        self.assertTrue(0 < len(cheap) < len(everything))
        self.assertTrue(all(r["missing_cost_rwf"] <= cap for r in cheap))
        costs = [r["missing_cost_rwf"] for r in self.recipes(sort="cost")]
        self.assertEqual(costs, sorted(costs))
        savings = [r["savings_rwf"] for r in self.recipes(sort="savings")]
        self.assertEqual(savings, sorted(savings, reverse=True))
        totals = [r["full_cost_rwf"] for r in self.recipes(sort="total")]
        self.assertEqual(totals, sorted(totals))

    def test_prep_and_calorie_filters(self):
        self.assertTrue(all(r["prep_minutes"] <= 20 for r in self.recipes(max_prep=20)))
        self.assertTrue(all(r["calories_per_serving"] <= 350 for r in self.recipes(max_kcal=350)))
        self.assertEqual(self.recipes(max_prep=0), [])

    def test_pantry_filters_use_what_the_user_owns(self):
        PantryItem.objects.filter(user=self.demo).delete()
        self.assertEqual(self.recipes(pantry=1), [])  # empty pantry: nothing uses it
        sweet = Ingredient.objects.get(name="Sweet potato")
        PantryItem.objects.create(user=self.demo, ingredient=sweet, quantity=500)
        hits = self.recipes(pantry=1)
        self.assertTrue(hits and all(r["pantry_hits"] > 0 for r in hits))
        self.assertTrue(all(r["pantry_hits"] > 0 for r in hits))
        for r in self.recipes(max_missing=2):
            self.assertLessEqual(r["missing_count"], 2)
        for r in self.recipes(min_match=50):
            self.assertGreaterEqual(r["match_percent"], 50)

    def test_ready_to_cook_when_nothing_missing(self):
        for ing in Ingredient.objects.all():
            PantryItem.objects.update_or_create(user=self.demo, ingredient=ing, defaults={"quantity": 100000})
        ready = self.recipes(max_missing=0)
        self.assertEqual(len(ready), len(self.recipes()))

    def test_search_matches_ingredients_and_kinyarwanda_names(self):
        ing = Ingredient.objects.filter(recipe_items__isnull=False).exclude(kinyarwanda_name="").first()
        by_english = self.recipes(q=ing.name)
        by_kiny = self.recipes(q=ing.kinyarwanda_name)
        self.assertTrue(by_english and by_kiny)
        for r in by_english:
            self.assertIn(ing.name, Recipe.objects.get(pk=r["id"]).items.values_list("ingredient__name", flat=True))
        self.assertEqual(self.recipes(q="zzzznotafood"), [])

    def test_must_include_ingredients_and_type(self):
        recipe = Recipe.objects.filter(items__isnull=False).first()
        ids = list(recipe.items.values_list("ingredient_id", flat=True))[:2]
        found = self.recipes(uses=",".join(map(str, ids)))
        self.assertIn(recipe.id, [r["id"] for r in found])
        for r in found:
            have = set(Recipe.objects.get(pk=r["id"]).items.values_list("ingredient_id", flat=True))
            self.assertTrue(set(ids) <= have)
        cat = recipe.items.first().ingredient.category
        self.assertIn(recipe.id, [r["id"] for r in self.recipes(cat=cat)])

    def test_junk_parameters_are_ignored(self):
        self.assertEqual(len(self.recipes(max_cost="abc", max_prep="", uses="x,,1;2", sort="nope")), len(self.recipes()))

    def test_video_filter(self):
        self.assertEqual(self.recipes(video=1), [])
        r = Recipe.objects.first()
        r.video_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        r.save()
        self.assertEqual([x["id"] for x in self.recipes(video=1)], [r.id])


class NoCommerceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    def test_nothing_is_sold_or_delivered(self):
        self.client.force_login(User.objects.get(username="demo"))
        self.assertEqual(self.client.get("/api/orders/").status_code, 404)
        meta = self.client.get("/api/meta/").json()
        self.assertNotIn("zones", meta)
        self.assertNotIn("payments", meta)
        for url in ("/", "/app/"):
            html = self.client.get(url).content.decode().lower()
            for word in ("deliver", "momo", "airtel", "order missing"):
                self.assertNotIn(word, html, f"{word} still on {url}")
        self.client.force_login(User.objects.get(username="admin"))
        self.assertEqual(self.client.get("/api/admin/orders/").status_code, 404)
        stats = self.client.get("/api/admin/stats/").json()
        self.assertNotIn("revenue_rwf", stats)
        self.assertIn("ad_clicks", stats)

    def test_recipe_lines_link_to_food_pages(self):
        self.client.force_login(User.objects.get(username="demo"))
        recipe = Recipe.objects.get(title="Isombe with Sweet Potato")
        lines = self.client.get(f"/api/recipes/{recipe.id}/").json()["lines"]
        by_name = {l["name"]: l for l in lines}
        self.assertTrue(by_name["Sweet potato"]["food_id"])


class LearnTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    def setUp(self):
        self.client.force_login(User.objects.get(username="demo"))

    def test_learn_requires_login(self):
        self.client.logout()
        for url in ("/api/foods/", "/api/foods/1/", "/api/articles/", "/api/articles/1/"):
            self.assertEqual(self.client.get(url).status_code, 401)

    def test_foods_have_benefits_and_cautions(self):
        foods = self.client.get("/api/foods/").json()["foods"]
        self.assertGreaterEqual(len(foods), 25)
        kinds = {f["kind"] for f in foods}
        self.assertTrue({"fruit", "vegetable", "legume", "protein"} <= kinds)
        for f in foods:
            full = self.client.get(f"/api/foods/{f['id']}/").json()["food"]
            self.assertTrue(full["benefits"], f["name"])
            self.assertTrue(full["cautions"], f"{f['name']} needs at least one caution")

    def test_food_search_filter_and_unpublished_hidden(self):
        self.assertTrue(all(f["kind"] == "fruit" for f in self.client.get("/api/foods/?kind=fruit").json()["foods"]))
        names = [f["name"] for f in self.client.get("/api/foods/?q=dodo").json()["foods"]]
        self.assertEqual(names, ["Amaranth leaves"])
        self.assertEqual(self.client.get("/api/foods/?q=zzzz").json()["foods"], [])
        food = Food.objects.get(name="Avocado")
        food.is_published = False
        food.save()
        self.assertNotIn("Avocado", [f["name"] for f in self.client.get("/api/foods/").json()["foods"]])
        self.assertEqual(self.client.get(f"/api/foods/{food.id}/").status_code, 404)

    def test_key_safety_warnings_are_present(self):
        text = lambda name: Food.objects.get(name=name).cautions.lower()
        self.assertIn("allerg", text("Groundnuts"))
        self.assertIn("cyanide", text("Cassava leaves"))
        self.assertIn("thoroughly", text("Red kidney beans"))
        self.assertIn("honey", " ".join(a.body.lower() for a in Article.objects.filter(title__startswith="Feeding")))
        self.assertIn("12 months", text("Honey"))

    def test_food_lists_meals_that_use_it(self):
        food = Food.objects.get(name="Sweet potato")
        full = self.client.get(f"/api/foods/{food.id}/").json()["food"]
        self.assertTrue(full["recipes"])
        self.assertEqual(full["in_recipes"], len(full["recipes"]) if full["in_recipes"] <= 6 else 6)

    def test_review_status_is_exposed_and_seed_does_not_overwrite_edits(self):
        food = Food.objects.get(name="Mango")
        food.reviewed_by = "A. Dietitian, RD"
        food.summary = "Edited by partner"
        food.save()
        call_command("seed", verbosity=0, demo_users=True)
        food.refresh_from_db()
        self.assertEqual(food.summary, "Edited by partner")
        data = self.client.get(f"/api/foods/{food.id}/").json()["food"]
        self.assertEqual(data["reviewed_by"], "A. Dietitian, RD")

    def test_guides(self):
        arts = self.client.get("/api/articles/").json()["articles"]
        self.assertGreaterEqual(len(arts), 6)
        full = self.client.get(f"/api/articles/{arts[0]['id']}/").json()["article"]
        self.assertTrue(full["body"])

    def test_portal_and_landing_show_learn(self):
        self.assertIn('data-tab="learn"', self.client.get("/app/").content.decode())
        html = self.client.get("/").content.decode()
        self.assertIn("food library", html.lower())
        self.assertIn("i-warn", html)
        self.assertNotIn("⚠️", html)


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class AdTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    def setUp(self):
        self.admin = User.objects.get(username="admin")
        self.demo = User.objects.get(username="demo")

    def make_ad(self, **kw):
        data = dict(sponsor="Musanze Farm", headline="Fresh greens", link_url="https://example.com/farm", placement="both")
        data.update(kw)
        return Advertisement.objects.create(**data)

    def test_empty_slot_invites_advertisers(self):
        html = self.client.get("/").content.decode()
        self.assertIn("Advertise here", html)
        self.assertIn("mailto:", html)
        self.client.force_login(self.demo)
        res = self.client.get("/api/ads/?placement=portal").json()
        self.assertEqual(res["ads"], [])
        self.assertTrue(res["contact"]["email"])

    def test_live_ad_replaces_placeholder_and_is_labelled(self):
        self.make_ad()
        html = self.client.get("/").content.decode()
        self.assertIn("Sponsored", html)
        self.assertIn("Fresh greens", html)
        self.assertNotIn("Advertise here", html)
        self.assertIn("rel=\"sponsored", html)
        self.client.force_login(self.demo)
        ads = self.client.get("/api/ads/?placement=portal").json()["ads"]
        self.assertEqual([a["headline"] for a in ads], ["Fresh greens"])
        self.assertNotIn("link_url", ads[0])  # visitors only get the tracked redirect

    def test_schedule_pause_and_placement(self):
        today = timezone.localdate()
        self.make_ad(headline="Ended", ends_on=today - timedelta(days=1))
        self.make_ad(headline="Future", starts_on=today + timedelta(days=2))
        self.make_ad(headline="Paused", is_active=False)
        self.make_ad(headline="Landing only", placement="landing")
        self.client.force_login(self.demo)
        self.assertEqual(self.client.get("/api/ads/?placement=portal").json()["ads"], [])
        self.make_ad(headline="Today", starts_on=today, ends_on=today)
        self.assertEqual([a["headline"] for a in self.client.get("/api/ads/?placement=portal").json()["ads"]], ["Today"])

    def test_click_is_counted_and_redirects(self):
        ad = self.make_ad()
        res = self.client.get(f"/ad/{ad.id}/go/")
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res["Location"], "https://example.com/farm")
        ad.refresh_from_db()
        self.assertEqual(ad.clicks, 1)
        ad.is_active = False
        ad.save()
        self.assertEqual(self.client.get(f"/ad/{ad.id}/go/").status_code, 404)
        self.assertEqual(self.client.get("/ad/9999/go/").status_code, 404)

    def test_only_staff_manage_ads_and_inputs_are_validated(self):
        self.client.force_login(self.demo)
        self.assertEqual(self.client.get("/api/admin/ads/").status_code, 403)
        self.assertEqual(self.client.post("/api/admin/ads/", {"sponsor": "x"}).status_code, 403)
        self.client.force_login(self.admin)
        good = {"sponsor": "Kigali Fish", "headline": "Fresh tilapia", "link_url": "https://example.com"}
        self.assertEqual(self.client.post("/api/admin/ads/", {**good, "link_url": "javascript:alert(1)"}).status_code, 400)
        self.assertEqual(self.client.post("/api/admin/ads/", {**good, "headline": ""}).status_code, 400)
        self.assertEqual(self.client.post("/api/admin/ads/", {**good, "starts_on": "2026-12-31", "ends_on": "2026-01-01"}).status_code, 400)
        self.assertEqual(self.client.post("/api/admin/ads/", {**good, "starts_on": "not-a-date"}).status_code, 400)
        fake = SimpleUploadedFile("a.png", b"not an image", content_type="image/png")
        self.assertEqual(self.client.post("/api/admin/ads/", {**good, "image": fake}).status_code, 400)
        res = self.client.post("/api/admin/ads/", {**good, "image": make_png()})
        self.assertEqual(res.status_code, 201)
        ad = Advertisement.objects.get()
        self.assertTrue(ad.image)

    def test_edit_pause_and_delete_remove_files(self):
        self.client.force_login(self.admin)
        base = {"sponsor": "A", "headline": "B", "link_url": "https://example.com"}
        ad_id = self.client.post("/api/admin/ads/", {**base, "image": make_png()}).json()["ad"]["id"]
        ad = Advertisement.objects.get(pk=ad_id)
        path = ad.image.path
        self.client.post("/api/admin/ads/", {**base, "id": ad_id, "is_active": "0", "headline": "B2"})
        ad.refresh_from_db()
        self.assertFalse(ad.is_active)
        self.assertEqual(ad.headline, "B2")
        self.assertTrue(ad.image)  # editing without a new picture keeps the old one
        self.assertEqual(self.client.delete(f"/api/admin/ads/{ad_id}/").status_code, 200)
        import os
        self.assertFalse(os.path.exists(path))

    def test_dashboard_has_ads_tab(self):
        self.client.force_login(self.admin)
        self.assertIn('data-tab="ads"', self.client.get("/dashboard/").content.decode())


class AdvertiserReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    def test_impressions_and_click_rate(self):
        ad = Advertisement.objects.create(sponsor="S", headline="H", link_url="https://example.com", placement="both")
        from django.core.cache import cache
        for n in range(3):  # three different visitors each see it on screen
            cache.clear()
            self.client.post(f"/ad/{ad.id}/seen/", REMOTE_ADDR=f"10.0.0.{n}")
        self.client.get(f"/ad/{ad.id}/go/")
        ad.refresh_from_db()
        self.assertEqual((ad.impressions, ad.clicks, ad.ctr), (3, 1, 33.3))

    def test_learn_placement_is_separate(self):
        Advertisement.objects.create(sponsor="S", headline="Only learn", link_url="https://example.com", placement="learn")
        self.client.force_login(User.objects.get(username="demo"))
        self.assertEqual(len(self.client.get("/api/ads/?placement=learn").json()["ads"]), 1)
        self.assertEqual(self.client.get("/api/ads/?placement=portal").json()["ads"], [])
        self.assertNotIn("Only learn", self.client.get("/").content.decode())

    def test_advertise_page_is_public_and_states_rules(self):
        html = self.client.get("/advertise/").content.decode()
        self.assertIn("No health or medical claims", html)
        self.assertIn("mailto:", html)
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_admin_ad_list_reports_views(self):
        Advertisement.objects.create(sponsor="S", headline="H", link_url="https://example.com")
        self.client.force_login(User.objects.get(username="admin"))
        ad = self.client.get("/api/admin/ads/").json()["ads"][0]
        self.assertIn("impressions", ad)
        self.assertIn("ctr", ad)


@override_settings(ADS_CONTACT_EMAIL="hello@example.org", ADS_CONTACT_PHONE="+250 788 123 456")
class ContactLinkTests(TestCase):
    def test_address_is_visible_with_copy_and_whatsapp(self):
        html = self.client.get("/advertise/").content.decode()
        self.assertIn("hello@example.org</span>", html)
        self.assertIn('data-copy="hello@example.org"', html)
        self.assertIn("https://wa.me/250788123456", html)
        self.assertIn("tel:+250 788 123 456", html)
        self.assertIn("hello@example.org</span>", self.client.get("/").content.decode())

    @override_settings(ADS_CONTACT_PHONE="")
    def test_phone_links_hidden_when_not_set(self):
        html = self.client.get("/advertise/").content.decode()
        self.assertNotIn("wa.me", html)
        self.assertIn("data-copy", html)

    def test_api_gives_digits_only_whatsapp_number(self):
        call_command("seed", verbosity=0, demo_users=True)
        self.client.force_login(User.objects.get(username="demo"))
        self.assertEqual(self.client.get("/api/ads/?placement=learn").json()["contact"]["whatsapp"], "250788123456")


class LanguageThemeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        call_command("seed", demo_users=True)

    def setUp(self):
        from django.contrib.auth import get_user_model
        self.client.force_login(get_user_model().objects.get(username="demo"))

    def test_cookie_switches_api_language(self):
        en = self.client.get("/api/meta/").json()
        self.client.cookies["nk_lang"] = "rw"
        rw = self.client.get("/api/meta/").json()
        self.assertNotEqual(en["focuses"][0]["name"], rw["focuses"][0]["name"])

    def test_accept_language_default(self):
        r = self.client.get("/api/meta/", HTTP_ACCEPT_LANGUAGE="rw,en;q=0.5").json()
        self.assertIn("Ku bafite diyabete", [f["name"] for f in r["focuses"]])

    def test_untranslated_falls_back_to_english(self):
        self.client.cookies["nk_lang"] = "rw"
        recipes = self.client.get("/api/recipes/").json()
        items = recipes if isinstance(recipes, list) else recipes.get("results", recipes.get("recipes", []))
        self.assertTrue(items)
        self.assertTrue(items[0]["title"])

    def test_food_summary_localised_and_flagged(self):
        from kits.models import Food
        f = Food.objects.get(name="Avocado")
        self.client.cookies["nk_lang"] = "rw"
        d = self.client.get(f"/api/foods/{f.id}/").json()["food"]
        self.assertIn("amavuta", d["summary"])
        self.assertTrue(d["untranslated"])

    def test_pages_have_toggles_and_dark_hook(self):
        for url in ("/", "/login/", "/register/", "/advertise/"):
            html = self.client.get(url).content.decode()
            self.assertIn("data-lang-select", html, url)
            self.assertIn("data-theme-toggle", html, url)
            self.assertIn("dark.css", html, url)
        self.client.cookies["nk_lang"] = "rw"
        self.assertIn("lang/rw.js", self.client.get("/").content.decode())
        self.assertIn('<html lang="rw">', self.client.get("/").content.decode())


class ProductionSafetyTests(TestCase):
    def test_login_page_never_shows_default_passwords_when_not_debug(self):
        from django.test import override_settings
        with override_settings(DEBUG=False):
            html = self.client.get("/login/").content.decode()
        self.assertNotIn("demo12345", html)
        self.assertNotIn("admin12345", html)

    def test_seed_without_flag_creates_no_accounts_in_production(self):
        from django.contrib.auth import get_user_model
        from django.test import override_settings
        with override_settings(DEBUG=False):
            call_command("seed", verbosity=0)
        self.assertFalse(get_user_model().objects.filter(username__in=["admin", "demo"]).exists())


class AdRotationTests(TestCase):
    def setUp(self):
        from kits.models import Advertisement
        self.a = Advertisement.objects.create(sponsor="A", headline="Alpha", link_url="https://a.example", weight=75)
        self.b = Advertisement.objects.create(sponsor="B", headline="Beta", link_url="https://b.example", weight=25)

    def test_public_feed_has_shares_without_login(self):
        d = self.client.get("/api/ads/?placement=landing").json()
        shares = {x["headline"]: x["share"] for x in d["ads"]}
        self.assertEqual(shares, {"Alpha": 75, "Beta": 25})

    def test_serving_does_not_count_but_seen_does_and_is_throttled(self):
        from django.core.cache import cache
        cache.clear()
        self.client.get("/api/ads/?placement=landing")
        self.a.refresh_from_db(); self.assertEqual(self.a.impressions, 0)
        self.assertEqual(self.client.post(f"/ad/{self.a.id}/seen/").status_code, 204)
        self.client.post(f"/ad/{self.a.id}/seen/")  # repeat within seconds: ignored
        self.a.refresh_from_db(); self.assertEqual(self.a.impressions, 1)

    def test_seen_rejects_get(self):
        self.assertEqual(self.client.get(f"/ad/{self.a.id}/seen/").status_code, 405)

    def test_weighted_picker_matches_shares(self):
        # mirrors the JavaScript smooth weighted round-robin
        w = [75, 25]; total = 100; cur = [0, 0]; counts = [0, 0]
        for _ in range(100):
            for i in range(2): cur[i] += w[i]
            best = 0 if cur[0] >= cur[1] else 1
            cur[best] -= total; counts[best] += 1
        self.assertEqual(counts, [75, 25])

    def test_landing_and_portal_have_rotator_hosts(self):
        self.assertIn("data-ad-rotator", self.client.get("/").content.decode())

    def test_uploaded_ad_picture_is_shrunk_and_served(self):
        import io
        from PIL import Image
        from django.contrib.auth import get_user_model
        from django.core.files.uploadedfile import SimpleUploadedFile
        admin = get_user_model().objects.create_superuser("boss", "b@x.rw", "pw12345678")
        self.client.force_login(admin)
        buf = io.BytesIO(); Image.new("RGB", (3000, 2000), (10, 120, 60)).save(buf, "PNG")
        r = self.client.post("/api/admin/ads/", {"sponsor": "P", "headline": "Pic", "link_url": "https://p.example", "weight": "40",
                                                 "image": SimpleUploadedFile("big.png", buf.getvalue(), "image/png")})
        self.assertEqual(r.status_code, 201)
        ad = r.json()["ad"]; self.assertEqual(ad["weight"], 40)
        self.assertTrue(ad["image"].startswith("/media/"))
        from kits.models import Advertisement
        img = Image.open(Advertisement.objects.get(pk=ad["id"]).image.path)
        self.assertLessEqual(max(img.size), 1000)
        self.assertEqual(self.client.get(ad["image"]).status_code, 200)


class MultiLanguageTests(TestCase):
    """The language list, the picker, French content and the tools for adding more languages."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.addCleanup(cache.clear)
        self.client.login(username="demo", password="demo12345")

    def test_detect_prefers_supported_language_by_quality(self):
        from . import languages
        self.assertEqual(languages.detect("fr-FR,fr;q=0.9,en;q=0.8"), "fr")
        self.assertEqual(languages.detect("de,rw;q=0.5"), "rw")
        self.assertEqual(languages.detect("de-DE"), "en")
        self.assertEqual(languages.detect(""), "en")

    def test_cookie_beats_browser_and_unknown_cookie_is_ignored(self):
        r = self.client.get("/", HTTP_ACCEPT_LANGUAGE="fr")
        self.assertContains(r, '<html lang="fr"')
        self.client.cookies["nk_lang"] = "rw"
        self.assertContains(self.client.get("/", HTTP_ACCEPT_LANGUAGE="fr"), '<html lang="rw"')
        self.client.cookies["nk_lang"] = "xx"
        self.assertContains(self.client.get("/"), '<html lang="en"')

    def test_picker_is_a_dropdown_listing_every_language(self):
        html = self.client.get("/").content.decode()
        self.assertIn("data-lang-select", html)
        for label in ("English", "Ikinyarwanda", "Français"):
            self.assertIn(label, html)
        self.assertIn("lang/fr.js", self.client.get("/", HTTP_ACCEPT_LANGUAGE="fr").content.decode())
        self.assertNotIn("lang/", self.client.get("/").content.decode().split("i18n.js")[0].split("prefs.js")[-1])

    def test_french_content_from_api_with_english_fallback(self):
        self.client.cookies["nk_lang"] = "fr"
        foods = self.client.get("/api/foods/").json()["foods"]
        avocat = next(f for f in foods if f["name"] == "Avocat")
        self.assertEqual(avocat["kinyarwanda_name"], "Avoka")
        self.assertIn("onctueux", avocat["summary"])
        detail = self.client.get(f"/api/foods/{avocat['id']}/").json()["food"]
        self.assertTrue(detail["untranslated"])  # cautions have no French yet
        self.assertTrue(detail["cautions"])  # but English text is still shown
        recipes = self.client.get("/api/recipes/").json()["recipes"]
        self.assertTrue(any(r["title"] == "Isombe à la patate douce" for r in recipes))

    def test_translation_edit_shows_immediately_and_french_search_works(self):
        from .models import Translation
        self.client.cookies["nk_lang"] = "fr"
        r = Recipe.objects.get(title="Isombe with Sweet Potato")
        Translation.objects.update_or_create(lang="fr", model="recipe", object_id=r.pk, field="instructions", defaults={"text": "Étape un\nÉtape deux"})
        data = self.client.get(f"/api/recipes/{r.pk}/").json()
        self.assertEqual(data["instructions"], ["Étape un", "Étape deux"])
        self.assertFalse(data["untranslated"])
        hits = self.client.get("/api/recipes/?q=patate").json()["recipes"]
        self.assertTrue(any(x["id"] == r.pk for x in hits))

    def test_csv_export_and_import_round_trip(self):
        import io
        from . import translations
        from .models import Translation
        out = io.StringIO()
        n = translations.export_csv("fr", out, only_missing=True)
        self.assertGreater(n, 0)
        rows = out.getvalue().splitlines()
        self.assertTrue(rows[0].startswith("model,id,field"))
        fish = Food.objects.get(name="Tilapia (Lake Kivu)")
        csv_in = io.StringIO("model,id,field,label,english,translation\n"
                             f"food,{fish.pk},benefits,x,y,Riche en protéines\n"
                             f"food,{fish.pk},bogus,x,y,nope\n"
                             f"nothing,1,name,x,y,nope\n"
                             f"food,{fish.pk},tips,x,y,\n")
        saved, skipped = translations.import_csv("fr", csv_in)
        self.assertEqual((saved, skipped), (1, 3))
        self.assertEqual(Translation.objects.get(lang="fr", model="food", object_id=fish.pk, field="benefits").text, "Riche en protéines")

    def test_seed_does_not_overwrite_reviewed_french(self):
        from .models import Translation
        av = Food.objects.get(name="Avocado")
        Translation.objects.filter(lang="fr", model="food", object_id=av.pk, field="summary").update(text="Relu par un expert")
        call_command("seed", verbosity=0)
        self.assertEqual(Translation.objects.get(lang="fr", model="food", object_id=av.pk, field="summary").text, "Relu par un expert")

    def test_langtool_scaffold_and_check(self):
        import os
        from io import StringIO
        from pathlib import Path
        from unittest import mock
        from . import languages
        from .management.commands import langtool
        out = StringIO()
        call_command("langtool", "check", "fr", stdout=out)
        self.assertIn("interface strings translated", out.getvalue())
        with mock.patch.object(languages, "LANGUAGES", languages.LANGUAGES + [{"code": "sw", "name": "Swahili", "native": "Kiswahili"}]), \
                mock.patch.object(languages, "CODES", languages.CODES + ["sw"]):
            path = Path(langtool.LANG_DIR) / "sw.js"
            try:
                call_command("langtool", "scaffold", "sw", stdout=StringIO())
                text = path.read_text(encoding="utf-8")
                self.assertIn('.sw = {', text)
                self.assertIn('"Meals": ""', text)
            finally:
                if path.exists():
                    os.remove(path)

    def test_dictionaries_are_valid_and_cover_the_same_core_strings(self):
        from .management.commands.langtool import LANG_DIR, load
        fr, rw = load(LANG_DIR / "fr.js"), load(LANG_DIR / "rw.js")
        for key in ("Meals", "Pantry", "Learn", "Profile", "Sign out", "Filters", "Find a meal"):
            self.assertTrue(fr.get(key), key)
            self.assertTrue(rw.get(key), key)


class DidYouKnowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, demo_users=True)

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.addCleanup(cache.clear)

    def test_facts_api_is_public_and_has_no_personal_data(self):
        d = self.client.get("/api/facts/").json()
        self.assertGreaterEqual(len(d["facts"]), 30)
        self.assertEqual(d["interval_ms"], 300000)
        self.assertEqual(set(d["facts"][0]), {"id", "text", "category", "label"})

    def test_unpublished_facts_are_hidden_and_translations_used(self):
        from .models import Fact
        orange = Fact.objects.get(text__startswith="Oranges are a natural cross")
        self.client.cookies["nk_lang"] = "fr"
        texts = [f["text"] for f in self.client.get("/api/facts/").json()["facts"]]
        self.assertTrue(any(t.startswith("L'orange est un croisement") for t in texts))
        orange.is_published = False
        orange.save()
        self.client.cookies["nk_lang"] = "en"
        self.assertFalse(any(f["id"] == orange.pk for f in self.client.get("/api/facts/").json()["facts"]))

    def test_every_fact_has_french_and_kinyarwanda(self):
        from .models import Fact, Translation
        n = Fact.objects.count()
        for lang in ("fr", "rw"):
            self.assertEqual(Translation.objects.filter(lang=lang, model="fact", field="text").count(), n)

    def test_pages_include_the_widget(self):
        self.assertContains(self.client.get("/"), "data-dyk")
        self.client.login(username="demo", password="demo12345")
        self.assertContains(self.client.get("/app/"), "dyk.js")


def _png(name="p.png"):
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (10, 120, 80)).save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


def _mp4(name="clip.mp4", size=2000):
    return SimpleUploadedFile(name, b"\x00\x00\x00\x18ftypmp42" + b"\x00" * size, content_type="video/mp4")


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class VideoAdTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user("ed", password="pw12345678", is_staff=True)
        self.client.force_login(self.staff)
        self.base = {"sponsor": "S", "headline": "H", "link_url": "https://example.com", "placement": "both", "weight": "10", "is_active": "1"}

    def test_ad_can_have_picture_and_video_and_both_reach_visitors(self):
        r = self.client.post("/api/admin/ads/", {**self.base, "image": _png(), "video": _mp4()})
        self.assertEqual(r.status_code, 201)
        ad = r.json()["ad"]
        self.assertTrue(ad["image"] and ad["video"].endswith(".mp4"))
        pub = self.client.get("/api/ads/?placement=portal").json()["ads"][0]
        self.assertEqual(pub["video"], ad["video"])

    def test_bad_or_huge_video_is_rejected(self):
        bad = SimpleUploadedFile("x.mp4", b"not a video at all", content_type="video/mp4")
        self.assertEqual(self.client.post("/api/admin/ads/", {**self.base, "video": bad}).status_code, 400)
        huge = _mp4(size=16 * 1024 * 1024)
        r = self.client.post("/api/admin/ads/", {**self.base, "video": huge})
        self.assertEqual(r.status_code, 400)
        self.assertIn("15 MB", r.json()["error"])

    def test_edit_keeps_media_remove_clears_it_and_delete_cleans_files(self):
        ad = self.client.post("/api/admin/ads/", {**self.base, "image": _png(), "video": _mp4()}).json()["ad"]
        kept = self.client.post("/api/admin/ads/", {**self.base, "id": ad["id"], "headline": "H2"}).json()["ad"]
        self.assertEqual((kept["image"], kept["video"]), (ad["image"], ad["video"]))
        cleared = self.client.post("/api/admin/ads/", {**self.base, "id": ad["id"], "remove_video": "1"}).json()["ad"]
        self.assertIsNone(cleared["video"])
        self.assertTrue(cleared["image"])
        self.assertEqual(self.client.delete(f"/api/admin/ads/{ad['id']}/").status_code, 200)
        self.assertFalse(Advertisement.objects.exists())


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class StaffContentTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user("ed", password="pw12345678", is_staff=True)
        self.user = get_user_model().objects.create_user("vi", password="pw12345678")
        self.client.force_login(self.staff)

    def test_only_staff_can_use_it(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/api/admin/content/foods/").status_code, 403)
        self.assertEqual(self.client.post("/api/admin/content/facts/", {"text": "x", "category": "rwanda"}).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get("/api/admin/content/foods/").status_code, 401)

    def test_unknown_kind(self):
        self.assertEqual(self.client.get("/api/admin/content/nope/").status_code, 404)

    def test_fact_create_translate_hide_delete(self):
        r = self.client.post("/api/admin/content/facts/", {"text": "Honey never spoils.", "category": "science", "is_published": "1",
                                                           "tr__fr__text": "Le miel ne se perd pas.", "tr__rw__text": "Ubuki ntibwangirika."})
        self.assertEqual(r.status_code, 201)
        item = r.json()["item"]
        self.assertEqual(item["translations"]["fr"]["text"], "Le miel ne se perd pas.")
        public = self.client.get("/api/facts/").json()["facts"]
        self.assertEqual(len(public), 1)
        self.client.patch(f"/api/admin/content/facts/{item['id']}/", json.dumps({"is_published": False}), content_type="application/json")
        self.assertEqual(self.client.get("/api/facts/").json()["facts"], [])
        self.assertEqual(self.client.delete(f"/api/admin/content/facts/{item['id']}/").status_code, 200)
        from .models import Fact, Translation
        self.assertFalse(Fact.objects.exists())
        self.assertFalse(Translation.objects.exists())

    def test_food_edit_with_photo_and_kinyarwanda_uses_original_columns(self):
        r = self.client.post("/api/admin/content/foods/", {"name": "Test mango", "kind": "fruit", "summary": "Sweet", "is_published": "1",
                                                           "photo": _png(), "tr__rw__summary": "Biraryoshye", "tr__fr__summary": "Sucré"})
        self.assertEqual(r.status_code, 201)
        food = Food.objects.get(name="Test mango")
        self.assertEqual(food.summary_rw, "Biraryoshye")
        self.assertTrue(food.photo)
        self.assertEqual(r.json()["item"]["translations"]["fr"]["summary"], "Sucré")
        r = self.client.post("/api/admin/content/foods/", {"id": food.pk, "name": "Test mango", "kind": "fruit", "summary": "Sweet", "is_published": "1", "remove_photo": "1"})
        self.assertEqual(r.status_code, 201)
        food.refresh_from_db()
        self.assertFalse(food.photo)

    def test_validation(self):
        self.assertEqual(self.client.post("/api/admin/content/guides/", {"title": "", "category": "x", "summary": "s", "body": "b"}).status_code, 400)
        self.assertEqual(self.client.post("/api/admin/content/facts/", {"text": "x", "category": "bogus"}).status_code, 400)
        self.assertEqual(self.client.post("/api/admin/content/facts/", {"text": "x" * 500, "category": "rwanda"}).status_code, 400)
        Food.objects.create(name="Dup", summary="s")
        self.assertEqual(self.client.post("/api/admin/content/foods/", {"name": "dup", "kind": "fruit", "summary": "s"}).status_code, 400)
