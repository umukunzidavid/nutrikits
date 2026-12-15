import os
import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.utils import timezone


def recipe_image_path(instance, filename):
    return f"recipe_images/{uuid.uuid4().hex}{os.path.splitext(filename)[1].lower()}"


def ad_image_path(instance, filename):
    return f"ad_images/{uuid.uuid4().hex}{os.path.splitext(filename)[1].lower()}"


def ad_video_path(instance, filename):
    return f"ad_videos/{uuid.uuid4().hex}{os.path.splitext(filename)[1].lower()}"


def food_image_path(instance, filename):
    return f"food_images/{uuid.uuid4().hex}{os.path.splitext(filename)[1].lower()}"


def recipe_video_path(instance, filename):
    return f"recipe_videos/{uuid.uuid4().hex}{os.path.splitext(filename)[1].lower()}"


KIND_ICONS = {"fruit": "apple", "vegetable": "carrot", "grain": "wheat", "legume": "bean", "protein": "fish", "dairy": "milk", "other": "jar"}


def focus_icon_name(text):
    """Pick an illustrated icon (see _icons.html) from a health focus name."""
    n = (text or "").lower()
    for words, icon in [(("diabet", "sugar"), "drop"), (("pressure", "hyper", "heart", "cardio", "salt"), "heart"),
                        (("weight", "loss"), "scale"), (("muscle", "protein", "athlet"), "muscle"),
                        (("pregnan", "mother", "baby", "child"), "baby"), (("anaem", "anemi", "iron", "blood"), "drop"),
                        (("gluten", "allerg", "vegan", "vegetarian"), "sprout")]:
        if any(w in n for w in words):
            return icon
    return "leaf"


class HealthFocus(models.Model):
    """A clinical dietary focus a recipe can be tagged with (e.g. Diabetes-friendly)."""

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True)
    description = models.CharField(max_length=200, blank=True)
    icon = models.CharField(max_length=8, default="🥗")
    name_rw = models.CharField("Kinyarwanda name", max_length=80, blank=True)
    description_rw = models.CharField("Kinyarwanda description", max_length=240, blank=True)

    class Meta:
        verbose_name_plural = "health focuses"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def icon_name(self):
        return focus_icon_name(f"{self.slug} {self.name}")


class Ingredient(models.Model):
    """Normalised ingredient: one row per ingredient, reused by every recipe and pantry."""

    UNITS = [("g", "grams"), ("ml", "millilitres"), ("pc", "pieces")]
    CATEGORIES = [
        ("veg", "Vegetables"),
        ("fruit", "Fruits"),
        ("grain", "Grains & Tubers"),
        ("legume", "Legumes"),
        ("protein", "Protein"),
        ("dairy", "Dairy"),
        ("pantry", "Oils, Spices & Staples"),
    ]

    name = models.CharField(max_length=80, unique=True)
    kinyarwanda_name = models.CharField(max_length=80, blank=True)
    category = models.CharField(max_length=10, choices=CATEGORIES, default="veg")
    unit = models.CharField(max_length=3, choices=UNITS, default="g")
    price_per_unit_rwf = models.DecimalField(
        max_digits=8, decimal_places=2, help_text="Estimated market price in RWF for ONE unit (1 g, 1 ml or 1 piece). Used only for budget estimates."
    )
    is_local = models.BooleanField(default=True, help_text="Traditionally Rwandan / locally grown")

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return self.name


class Recipe(models.Model):
    MEAL_TYPES = [
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("dinner", "Dinner"),
        ("snack", "Snack"),
    ]

    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    instructions = models.TextField(blank=True, help_text="One step per line.")
    emoji = models.CharField(max_length=8, default="🍲")
    meal_type = models.CharField(max_length=10, choices=MEAL_TYPES, default="lunch")
    prep_minutes = models.PositiveIntegerField(default=30)
    base_servings = models.PositiveIntegerField(default=2)
    calories_per_serving = models.PositiveIntegerField(default=400)
    doctor_note = models.CharField(
        max_length=240, blank=True, help_text="Short clinical rationale shown to users."
    )
    # Optional Kinyarwanda version. Anything left empty is shown in English.
    title_rw = models.CharField("Kinyarwanda title", max_length=140, blank=True)
    description_rw = models.TextField("Kinyarwanda description", blank=True)
    instructions_rw = models.TextField("Kinyarwanda steps", blank=True, help_text="One step per line.")
    doctor_note_rw = models.CharField("Kinyarwanda nutrition note", max_length=300, blank=True)
    health_focuses = models.ManyToManyField(HealthFocus, related_name="recipes", blank=True)
    is_published = models.BooleanField(default=True)
    video_file = models.FileField(upload_to=recipe_video_path, blank=True, null=True, help_text="MP4 or WebM, max 50 MB")
    video_url = models.URLField(blank=True, help_text="YouTube or Vimeo link (used if no video file)")
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="items")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name="recipe_items")
    quantity = models.DecimalField(
        max_digits=8, decimal_places=2, help_text="Amount for the recipe's base servings."
    )

    class Meta:
        unique_together = ("recipe", "ingredient")

    def __str__(self):
        return f"{self.quantity}{self.ingredient.unit} {self.ingredient.name}"


class RecipeImage(models.Model):
    """Gallery photo for a recipe. The first image (lowest position) is the cover."""

    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to=recipe_image_path)
    caption = models.CharField(max_length=120, blank=True)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return f"Image {self.pk} of {self.recipe}"


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    health_focuses = models.ManyToManyField(HealthFocus, blank=True, related_name="profiles")
    allergies = models.CharField(max_length=200, blank=True, help_text="Comma separated ingredient names to avoid")

    def __str__(self):
        return f"Profile of {self.user}"

    def avoided_names(self):
        return {a.strip().lower() for a in self.allergies.split(",") if a.strip()}


class PantryItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pantry")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        unique_together = ("user", "ingredient")

    def __str__(self):
        return f"{self.user}: {self.quantity}{self.ingredient.unit} {self.ingredient.name}"


class Food(models.Model):
    """A fruit, vegetable, grain, protein... with plain-language nutrition facts for the Learn section."""

    KINDS = [
        ("fruit", "Fruits"),
        ("vegetable", "Vegetables"),
        ("grain", "Grains & tubers"),
        ("legume", "Beans & nuts"),
        ("protein", "Meat, fish & eggs"),
        ("dairy", "Dairy"),
        ("other", "Other"),
    ]

    name = models.CharField(max_length=80, unique=True)
    kinyarwanda_name = models.CharField(max_length=80, blank=True)
    kind = models.CharField(max_length=10, choices=KINDS, default="vegetable")
    emoji = models.CharField(max_length=8, default="🥗")
    ingredient = models.OneToOneField(Ingredient, null=True, blank=True, on_delete=models.SET_NULL, related_name="food",
                                      help_text="Link to the pantry ingredient so recipes can point to this page")
    summary = models.CharField(max_length=200)
    nutrients = models.CharField(max_length=240, blank=True, help_text="Key nutrients, comma separated")
    benefits = models.TextField(blank=True, help_text="One benefit per line")
    cautions = models.TextField(blank=True, help_text="One caution or danger per line (allergies, raw/undercooked risks, who should be careful)")
    tips = models.TextField(blank=True, help_text="One tip per line (choosing, storing, cooking)")
    # Optional Kinyarwanda version (name is in kinyarwanda_name). Anything left empty is shown in English.
    summary_rw = models.CharField("Kinyarwanda summary", max_length=240, blank=True)
    nutrients_rw = models.CharField("Kinyarwanda nutrients", max_length=300, blank=True, help_text="Comma separated")
    benefits_rw = models.TextField("Kinyarwanda benefits", blank=True, help_text="One per line")
    cautions_rw = models.TextField("Kinyarwanda cautions", blank=True, help_text="One per line")
    tips_rw = models.TextField("Kinyarwanda tips", blank=True, help_text="One per line")
    photo = models.ImageField(upload_to=food_image_path, blank=True, null=True)
    reviewed_by = models.CharField(max_length=120, blank=True, help_text="Name and title of the nutrition professional who checked this page. Empty = shown as a draft.")
    is_published = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["kind", "name"]

    def __str__(self):
        return self.name


class Article(models.Model):
    """A short guide (balanced plate, food safety, budget eating...)."""

    title = models.CharField(max_length=120)
    emoji = models.CharField(max_length=8, default="📖")
    category = models.CharField(max_length=40, default="Basics")
    summary = models.CharField(max_length=200)
    body = models.TextField(help_text='One paragraph per line. Start a line with "- " for a bullet.')
    title_rw = models.CharField("Kinyarwanda title", max_length=160, blank=True)
    summary_rw = models.CharField("Kinyarwanda summary", max_length=240, blank=True)
    body_rw = models.TextField("Kinyarwanda body", blank=True, help_text='Same format as the English body')
    reviewed_by = models.CharField(max_length=120, blank=True, help_text="Empty = shown as a draft.")
    is_published = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "title"]

    def __str__(self):
        return self.title


class Advertisement(models.Model):
    """A sponsored card. Shown as a labelled, native-looking card; never a popup."""

    PLACEMENTS = [
        ("both", "Everywhere (landing, meals, learn)"),
        ("landing", "Landing page only"),
        ("portal", "Meals list only"),
        ("learn", "Learn pages only"),
    ]

    sponsor = models.CharField(max_length=60, help_text="Business name shown on the card")
    headline = models.CharField(max_length=80)
    text = models.CharField(max_length=160, blank=True)
    image = models.ImageField(upload_to=ad_image_path, blank=True, null=True)
    video = models.FileField(upload_to=ad_video_path, blank=True, null=True,
                             help_text="Optional short MP4/WebM clip (up to 15 MB). It plays silently on a loop; the picture is shown while it loads.")
    link_url = models.URLField(help_text="Where the ad leads (http or https)")
    cta_label = models.CharField(max_length=24, default="Learn more")
    placement = models.CharField(max_length=10, choices=PLACEMENTS, default="both")
    weight = models.PositiveSmallIntegerField(
        default=10, validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text="Share of the rotating banner (1-100). It is relative: 50 and 50 means each ad gets half the time.",
    )
    is_active = models.BooleanField(default=True)
    starts_on = models.DateField(null=True, blank=True)
    ends_on = models.DateField(null=True, blank=True)
    impressions = models.PositiveIntegerField(default=0, editable=False)
    clicks = models.PositiveIntegerField(default=0, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.sponsor}: {self.headline}"

    @property
    def ctr(self):
        """Click-through rate in percent, for the advertiser report."""
        return round(100 * self.clicks / self.impressions, 1) if self.impressions else 0.0

    def is_live(self, today=None):
        today = today or timezone.localdate()
        return (
            self.is_active
            and (not self.starts_on or self.starts_on <= today)
            and (not self.ends_on or self.ends_on >= today)
        )


@receiver(post_delete, sender=Advertisement)
def delete_ad_image(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)


@receiver(post_delete, sender=Food)
def delete_food_photo(sender, instance, **kwargs):
    if instance.photo:
        instance.photo.delete(save=False)


@receiver(post_delete, sender=RecipeImage)
def delete_image_file(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)


@receiver(post_delete, sender=Recipe)
def delete_video_file(sender, instance, **kwargs):
    if instance.video_file:
        instance.video_file.delete(save=False)


class Translation(models.Model):
    """
    Translated text for any language, so a new language needs no database change.
    One row = one field of one object, for example (fr, recipe, 3, title). Missing rows fall back to English.
    """
    lang = models.CharField(max_length=8, db_index=True, help_text="Language code, for example fr")
    model = models.CharField(max_length=30, help_text="recipe, food, article, healthfocus or ingredient")
    object_id = models.PositiveIntegerField()
    field = models.CharField(max_length=30, help_text="title, summary, body ...")
    text = models.TextField(blank=True)

    class Meta:
        unique_together = ("lang", "model", "object_id", "field")
        ordering = ("lang", "model", "object_id", "field")

    def __str__(self):
        return f"[{self.lang}] {self.model} #{self.object_id} {self.field}"


@receiver([post_save, post_delete], sender=Translation)
def _clear_translation_cache(sender, instance, **kwargs):
    cache.delete(f"nk_tr_{instance.lang}")


class Fact(models.Model):
    """A short 'Did you know?' fact shown by the talking mascot. Translate it in Admin > Translations (model "fact", field "text")."""
    CATEGORIES = [("origin", "Where it comes from"), ("science", "Food science"), ("rwanda", "Rwanda"), ("kitchen", "Kitchen tip"), ("body", "Your body")]
    text = models.CharField(max_length=400)
    category = models.CharField(max_length=10, choices=CATEGORIES, default="science")
    reviewed_by = models.CharField(max_length=120, blank=True, help_text="Who checked this fact, for example a nutritionist")
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("id",)

    def __str__(self):
        return self.text[:70]
