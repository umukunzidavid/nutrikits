from django.contrib.auth import views as auth_views
from django.urls import path

from . import staff_content, views

urlpatterns = [
    # pages
    path("", views.landing, name="landing"),
    path("app/", views.portal, name="portal"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("login/", auth_views.LoginView.as_view(template_name="kits/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
    path("advertise/", views.advertise, name="advertise"),
    path("ad/<int:pk>/go/", views.ad_go, name="ad_go"),
    path("ad/<int:pk>/seen/", views.ad_seen, name="ad_seen"),
    # shared JSON API
    path("api/version/", views.api_version),
    path("api/meta/", views.api_meta),
    path("api/ingredients/", views.api_ingredients),
    path("api/recipes/", views.api_recipes),
    path("api/recipes/<int:pk>/", views.api_recipe_detail),
    path("api/pantry/", views.api_pantry),
    path("api/pantry/<int:ingredient_id>/", views.api_pantry_delete),
    path("api/profile/", views.api_profile),
    path("api/foods/", views.api_foods),
    path("api/foods/<int:pk>/", views.api_food_detail),
    path("api/articles/", views.api_articles),
    path("api/articles/<int:pk>/", views.api_article_detail),
    path("api/ads/", views.api_ads),
    path("api/facts/", views.api_facts),
    # admin dashboard API (staff only)
    path("api/admin/recipes/", views.api_admin_recipes),
    path("api/admin/recipes/<int:pk>/", views.api_admin_recipe_detail),
    path("api/admin/recipes/<int:pk>/images/", views.api_admin_recipe_images),
    path("api/admin/recipes/<int:pk>/images/<int:image_id>/", views.api_admin_recipe_image_detail),
    path("api/admin/recipes/<int:pk>/video/", views.api_admin_recipe_video),
    path("api/admin/ingredients/", views.api_admin_ingredients),
    path("api/admin/content/<str:kind>/", staff_content.api_content),
    path("api/admin/content/<str:kind>/<int:pk>/", staff_content.api_content_detail),
    path("api/admin/ads/", views.api_admin_ads),
    path("api/admin/ads/<int:pk>/", views.api_admin_ad_detail),
    path("api/admin/stats/", views.api_admin_stats),
]
