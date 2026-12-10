from django.contrib import admin

from .models import (
    Advertisement,
    Fact,
    HealthFocus,
    Ingredient,
    Article,
    Food,
    PantryItem,
    Profile,
    Recipe,
    RecipeImage,
    RecipeIngredient,
    Translation,
)


@admin.register(HealthFocus)
class HealthFocusAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("name", "kinyarwanda_name", "category", "unit", "price_per_unit_rwf", "is_local")
    list_filter = ("category", "is_local")
    search_fields = ("name", "kinyarwanda_name")


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 3


class RecipeImageInline(admin.TabularInline):
    model = RecipeImage
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("title", "meal_type", "calories_per_serving", "is_published", "updated_at")
    list_filter = ("meal_type", "is_published", "health_focuses")
    search_fields = ("title",)
    filter_horizontal = ("health_focuses",)
    inlines = [RecipeIngredientInline, RecipeImageInline]


@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    list_display = ("sponsor", "headline", "placement", "weight", "is_active", "starts_on", "ends_on", "impressions", "clicks")
    list_filter = ("placement", "is_active")


@admin.register(Food)
class FoodAdmin(admin.ModelAdmin):
    list_display = ("name", "kinyarwanda_name", "kind", "reviewed_by", "is_published")
    list_filter = ("kind", "is_published")
    search_fields = ("name", "kinyarwanda_name")


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "reviewed_by", "is_published")
    list_filter = ("category", "is_published")


@admin.register(Translation)
class TranslationAdmin(admin.ModelAdmin):
    """Translated text for any language. Tip: `manage.py translations export xx` lets you translate in a spreadsheet instead."""
    list_display = ("lang", "model", "object_id", "field", "short")
    list_filter = ("lang", "model")
    search_fields = ("text",)

    @admin.display(description="text")
    def short(self, obj):
        return obj.text[:80]


@admin.register(Fact)
class FactAdmin(admin.ModelAdmin):
    list_display = ("short", "category", "reviewed_by", "is_published")
    list_filter = ("category", "is_published")
    search_fields = ("text",)

    @admin.display(description="fact")
    def short(self, obj):
        return obj.text[:90]
