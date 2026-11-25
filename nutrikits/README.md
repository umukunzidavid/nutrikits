# NutriKits Rwanda

A free Rwandan website that helps people **choose what to eat for their nutrition needs** and **understand the food they eat**.
It matches a user's pantry with health-focused meals, gives a shopping list of only the missing ingredients (users buy them
themselves, nothing is sold here), and has a food library with the benefits and cautions of fruit, vegetables and staples.
The site is meant to be funded by clearly labelled, non-intrusive ads.

**Stack:** HTML5 · CSS3 · modular vanilla JavaScript (ES modules) · **Django + SQLite** (no Firebase).

## Run it

```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed          # Rwandan ingredients, health focuses, 12 recipes, demo users
python manage.py runserver
```

Open http://127.0.0.1:8000

| Role | Username | Password | Where |
|---|---|---|---|
| Customer | `demo` | `demo12345` | `/app/` (user portal; `/` is the public landing page) |
| Admin | `admin` | `admin12345` | `/dashboard/` (publishing) and `/admin/` (Django admin) |

Change these passwords before any real deployment.

## Features

**One design across every page** (landing, sign in / register, user portal, admin dashboard): green gradient banners, pastel panels, pill buttons, hover lifts, scroll-reveal and count-up animations, an animated modal, expandable accordions, and sliding card rows. On phones the portal and dashboard tabs become a bottom tab bar.

**Landing page (`/`)**: sticky nav with a "Meals for you" dropdown, auto-sliding "how it works" carousel, animated stats, a clickable health-focus meal finder, sliding meal rows by time of day, a budget section, comparison table, safety guide (not medical advice, doctor's advice first, allergies, extra care groups) and an FAQ accordion. Meals, prices and counts come from the database. Sign-up requires ticking a safety acknowledgement, and reminders appear inside the app.

**User portal (`/app/`)**
- Filter meals by clinical focus (diabetes, hypertension, anaemia, maternal, child, weight, heart) and meal-type pills
- Search by meal **or ingredient** (English or Kinyarwanda); filters for budget (RWF still to buy), how much you already have
  (nothing to buy / up to 2 missing / 50%+), prep time, calories, ingredients a meal must include, ingredient type, "has video"
- "Uses my pantry" chip and sorts such as *Biggest pantry savings*, *Lowest cost to buy*, *Quickest*; active filters show as removable chips and are remembered in the browser
- Photo cards: photos are stacked and slide on mouse hover, and a recipe's demo video plays muted on hover (desktop only; skipped with data-saver or reduced-motion). The pop-up has a swipeable photo stack
- Pantry manager: the match % and cost update instantly from what you have at home
- Recipe pop-up: servings stepper, per-ingredient "in pantry / need X" list, estimated cost. Copy the shopping list, send it on WhatsApp or print it. Tap ℹ️ on an ingredient to read its food page
- Health profile: saved focuses, ingredients to avoid (those recipes are hidden), optional contact details

**Admin dashboard (`/dashboard/`, staff only)**
- Publish / edit / unpublish / delete recipes with health tags, doctor's note, and ingredient rows
- Normalised ingredient catalogue (Kinyarwanda names, RWF price per unit)
- Ads manager with views, clicks and click rate; recipe, food, guide and user counts

**Learn (`/app/` → Learn)**
- Food library: fruits, vegetables, grains & tubers, beans & nuts, meat/fish/eggs, dairy. Each page has key nutrients, benefits, cautions (allergies, raw/undercooked risks, who should be careful), tips and the meals that use it. Search in English or Kinyarwanda
- Guides: balanced plate, variety, food safety, water and sugary drinks, reading labels, eating on a budget, using the site with a health condition, feeding young children
- **The starter text is a draft** for a general audience and has NOT been checked by a professional. Each page shows "Draft · pending expert review" until you fill in *Reviewed by* in the Django admin (`/admin/` → Foods / Guides). Have a dietitian or nutritionist review it before you rely on it
- Re-running `seed` never overwrites foods or guides you (or your partners) have edited

**Ads (the planned income) (`/dashboard/` → Ads)**
- Sponsors appear as clearly labelled "Sponsored" cards inside the meal list (after the 4th and 11th meal), in the food library and once on the landing page. No popups. Ads are never targeted using health profiles.
- `/advertise/` is a public page for businesses with the placements and advertising rules (no health claims, no infant-formula ads...). Contact is set in settings
- With no live ad, an "Advertise here, contact us" card shows instead. Set the contact in `config/settings.py` (`ADS_CONTACT_EMAIL`, `ADS_CONTACT_PHONE`).
- Each ad has a link, optional picture, placement, start/end dates, pause switch and view and click counters with click rate (clicks go through `/ad/<id>/go/`), to send advertisers a report.

**Photos & demo videos**
- In the dashboard recipe form: up to 8 photos per recipe (JPG/PNG/WebP, 5 MB each; the first is the cover), and one demo video
- Video can be an uploaded MP4/WebM (max 50 MB) **or** a YouTube/Vimeo link (recommended for long videos and slow connections)
- Users see the cover on meal cards, a clickable gallery in the recipe pop-up, and a "Watch how to cook it" player
- Uploads are validated server-side (real image/video content, size, type, link host) and files are deleted when removed
- Files are stored in `media/`, served by Django only while `DEBUG=True`. For production serve `/media/` with your web server
  or move to object storage (e.g. S3 via `django-storages`). Uploaded `media/` is not included in the zip.

**Live sync (replaces Firestore listeners):** the portal polls `/api/version/` every 8 seconds and reloads the
menu with a toast when an admin publishes or edits a recipe. For true push, add Django Channels (WebSockets).

## Project layout

```
config/                  Django settings & root urls
kits/models.py           HealthFocus, Ingredient, Recipe, RecipeIngredient, RecipeImage, Food, Article, Advertisement, Profile, PantryItem
kits/services.py         pantry-vs-recipe matching + cost engine
kits/views.py            pages + JSON API (user and staff endpoints)
kits/templates/kits/     base, login, register, portal, dashboard
kits/static/kits/        css/{app,landing}.css · js/{api,ui,carousel,landing,portal,dashboard}.js
kits/management/commands/seed.py
kits/tests.py            65 tests (python manage.py test)
```

## Notes
- Upgrading an existing copy: run `python manage.py migrate`. This removes the old delivery zones, orders and payment records.
- Fonts (Fraunces, Inter) load from Google Fonts, so you need internet for the exact look. Offline, the browser uses fallback fonts.
- Tests: `python manage.py test` (65 tests).
- Nothing is sold and there is no payment or delivery. Ingredient prices are rough estimates used only for budget filters.
- Ingredient prices are illustrative seed data; edit them in the dashboard.
- Recipes and health notes are sample content, not medical advice. Have them reviewed by a qualified clinician or dietitian before launch.
- Production: set `DEBUG=False`, provide a private `DJANGO_SECRET_KEY` environment variable, configure `ALLOWED_HOSTS`, and move to PostgreSQL if needed (only `DATABASES` changes).
