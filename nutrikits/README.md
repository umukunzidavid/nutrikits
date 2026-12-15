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

These test accounts exist **only in development** (`DEBUG` on). On a real server they are not created and not shown. Create your own admin with `python manage.py createsuperuser`.

## Going live / putting the code on GitHub

* Never commit secrets. Set these environment variables on the server instead: `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY=<long random string>`, `DJANGO_ALLOWED_HOSTS=yourdomain.rw`, and `DJANGO_CSRF_ORIGINS=https://yourdomain.rw`. With `DJANGO_DEBUG=0` the site refuses to start without a secret key, forces HTTPS and uses secure cookies.
* Do not run `seed --demo-users` on a live site, and never upload `db.sqlite3` (it holds users and password hashes). The included `.gitignore` already excludes it.
* Run `python manage.py check --deploy` before launch.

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
kits/tests.py            70 tests (python manage.py test)
```

## Notes
- Upgrading an existing copy: run `python manage.py migrate`. This removes the old delivery zones, orders and payment records.
- Fonts (Fraunces, Inter) load from Google Fonts, so you need internet for the exact look. Offline, the browser uses fallback fonts.
- Tests: `python manage.py test` (70 tests).
- Nothing is sold and there is no payment or delivery. Ingredient prices are rough estimates used only for budget filters.
- Ingredient prices are illustrative seed data; edit them in the dashboard.
- Recipes and health notes are sample content, not medical advice. Have them reviewed by a qualified clinician or dietitian before launch.
- Production: set `DEBUG=False`, a real `SECRET_KEY`, `ALLOWED_HOSTS`, and move to PostgreSQL if needed (only `DATABASES` changes).


## Kinyarwanda and dark mode

* **EN / RW switch** and a **🌙/☀️ theme switch** appear on every page. The choice is remembered (cookie `nk_lang`, localStorage `nk_theme`). First visit follows the browser language (Kinyarwanda if the browser asks for it) and the device dark/light setting.
* **Interface text** is translated by `kits/static/kits/js/lang/rw.js` (a plain dictionary). Anything missing stays in English. Add or fix lines there; nothing else changes.
* **Content** (recipes, foods, guides, health focuses) has optional `*_rw` fields. Staff add them in the Django admin, or in the dashboard recipe form under "Kinyarwanda version". Empty fields fall back to English, and the page shows a small "not translated yet" note.
* Starter Kinyarwanda is included for health-focus names, all food summaries and guide titles. Food benefits, cautions and guide bodies are still English.
* **Important:** all Kinyarwanda here was drafted by an AI and is NOT reviewed. Have a native speaker and a nutrition professional check it before launch, especially health wording.
* Dark mode lives in `kits/static/kits/css/dark.css` (deep green-grey, not pure black). Change the colours at the top of that file.
* After pulling these changes run: `python manage.py migrate` then `python manage.py seed`.


## Rotating sponsor banner

* A calm banner sits right under the landing hero, at the top of the Meals tab and at the top of the Learn tab. Sponsors take turns every 7 seconds with a gentle slide and a thin progress line. It pauses on hover or focus, has a pause button, and respects the device's "reduce motion" setting. There are no popups.
* **Each ad has a "Share of rotation" (1 to 100).** It is relative: weights 60 / 30 / 10 give about 60%, 30% and 10% of the time, spread evenly rather than in blocks. The dashboard shows each ad's resulting percentage per page.
* A view is counted only when the ad is really on screen (reloads and bots are throttled), so the numbers you show advertisers are honest. Clicks are counted when the ad is opened.
* With no sponsors, the banner shows "Advertise here" with your email/WhatsApp buttons.
* Ad pictures are straightened, shrunk to at most 1000px and saved as JPG/PNG, and a broken picture falls back to a megaphone icon. Uploaded pictures are served from `/media/`.
* Run `python manage.py migrate` after updating (adds the weight field).

## Look and feel (illustrated icons)

The interface no longer uses emoji as icons. Icons are an illustrated SVG set (dark outline, soft pastel fills) kept in one file, `kits/templates/kits/_icons.html`. Use one with `<svg class="ic"><use href="#i-bowl"/></svg>`, or `ic("bowl")` in JavaScript (`static/kits/js/ui.js`). Colours come from CSS variables (`--ic1`…`--ic6`) so dark mode works automatically. Styles for this layer are in `static/kits/css/ux.css`.

Food and meal cards now draw an icon by food type or meal type. The old emoji fields still exist in the database but are no longer shown (the dashboard hides the emoji box).

## Languages (English, Kinyarwanda, French) and adding more

Pick a language from the dropdown in the top bar. The choice is remembered. With no choice yet, the browser's language is used when we support it, otherwise English. Anything not translated yet shows in English, so a partly translated language is safe to publish.

A language has two parts:

1. **Interface text** (buttons, headings, help text): one file per language, `kits/static/kits/js/lang/<code>.js`. English is the original, so it has no file.
2. **Content** (recipes, foods, guides, health focuses, ingredient names): stored in the database in the `Translation` table, so adding a language never needs a database change.

### Add a new language, for example Swahili (`sw`)

1. Add one line to `LANGUAGES` in `kits/languages.py`: `{"code": "sw", "name": "Swahili", "native": "Kiswahili"}`. It appears in the dropdown straight away.
2. Run `python manage.py langtool scaffold sw`. It writes `lang/sw.js` listing every interface sentence with an empty value. Fill the values in (a native speaker should review them). Run `python manage.py langtool check sw` any time to see what is still missing.
3. Translate content, either way:
   - **Spreadsheet:** `python manage.py translations export sw > sw.csv`, fill the last column (`translation`), then `python manage.py translations import sw sw.csv`. Use `--missing` to export only what is not translated yet.
   - **Admin:** add rows in Django admin under "Translations" (language, model, object id, field, text).

No other code changes are needed. French is included as a working example: `lang/fr.js`, the starter content in `kits/knowledge_fr.py` (loaded by `seed`, which never overwrites text you have edited), and `fr` rows in the Translation table.

All French and Kinyarwanda text written so far is an AI draft. Have a native speaker, and for health content a dietitian, review it before you rely on it.

## "Did you know?" (Avoka the avocado)

A talking mascot, **Avoka**, tells short, surprising food facts (origins, science, Rwanda, kitchen tips, the body).

- Shown on the **landing page**, and on the **Meals** and **Learn** tabs of the app.
- Visitors can go back/forward (buttons, arrow keys or swipe). A new fact appears automatically every **5 minutes**; the position is remembered between pages.
- Facts live in the `Fact` model: add, edit, hide (`is_published`) or record a checker in `reviewed_by` via Django admin. French and Kinyarwanda versions go in **Translations** (model `Fact`, field `text`).
- 37 starter facts are in `kits/knowledge_facts.py` and loaded with `python manage.py seed`.
- Avatar: inline SVG in `static/kits/js/dyk.js` (standalone copy: `static/kits/avoka.svg`). Colours follow light/dark mode.
- The interval is `interval_ms` in `api_facts` (`kits/views.py`).
- **The facts and their translations are AI-written drafts. Have them checked before launch.**

After updating, run `python manage.py migrate` then `python manage.py seed`.

## Staff pages, video ads and safety prompts

- **Dashboard > Learn tab:** add, edit, hide or delete **Foods**, **Guides** and **Did you know?** facts, including photos, a "Checked by" name and French / Kinyarwanda text. The Django admin is no longer needed for this.
- **Ads can have a video clip** (MP4 or WebM, up to 15 MB) as well as a picture. It plays silently on a loop, only while visible, and never when a visitor prefers reduced motion. The picture is shown while it loads.
- **Editing an ad** shows its current picture and video (a browser cannot pre-fill a file box), with "Remove" checkboxes.
- **"Are you sure?" boxes** appear before anything is deleted or removed (recipes, photos, ads, content, pantry items). The safe button is focused first, so Enter never deletes by accident.
- The rotating ad banner now **carries on where it left off** after you move the mouse away, instead of restarting.
- Run `python manage.py migrate` after updating (adds the ad video field).
