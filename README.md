# ReUseHub: campus reuse and donation network

A Django website where students list items to **donate, exchange or sell**, find what they need, and
coordinate handover on campus. Built from the ReUseHub project proposal.

* Django 5.2, Bootstrap 5.3 (CDN), SQLite, Pillow for image uploads
* Five apps, five models plus Django's `User`
* Full CRUD with **function-based views** (listings, profiles, saved items, reports) and **class-based views** (categories, moderation queue)
* Every model is also managed in the **Django admin**
* No online payments: members arrange handover themselves (as stated in the proposal)

## Quick start

You need Python 3.10 or newer.

```bash
git clone <your-repo-url> reusehub && cd reusehub      # or unzip the folder
python -m venv .venv
.venv\Scripts\activate                                   # Windows
source .venv/bin/activate                                # macOS / Linux
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo                               # optional: sample data with photos
python manage.py runserver
```

Open http://127.0.0.1:8000/

Bootstrap, Bootstrap Icons and the two Google fonts load from a CDN, so the page needs an internet connection
to look right. The site still works without it, just unstyled.

### Demo accounts (created by `seed_demo`, for development only)

| Role | Username | Password |
| --- | --- | --- |
| Administrator (staff and superuser) | `admin` | `admin12345` |
| Students | `nusrat`, `rafi`, `sadia`, `tanvir` | `demo12345` |

Without the demo data, create your own administrator with `python manage.py createsuperuser`, then add
categories at `/listings/categories/` or in the admin.

## Apps and models

| App | Models | What it does |
| --- | --- | --- |
| `core` | none (abstract `TimeStampedModel`) | Home page, how-it-works page, dashboard; shared validators, form styling, staff mixin, image-file cleanup, `seed_demo` command |
| `accounts` | `Profile` | Registration, login/logout, profile (display name, department, phone, contact preference, avatar), password change, delete account |
| `listings` | `Category`, `ItemListing` | Post, browse, search, filter, edit, archive, complete and delete listings; manage categories |
| `wishlist` | `SavedItem` | Personal saved items, each with an optional private note |
| `moderation` | `Report` | Members report listings; administrators review, resolve, dismiss and archive |

Relationships (all `ForeignKey` unless noted):

* `Profile.user` is a `OneToOneField` to `User` (a signal creates the profile when a user is created)
* `ItemListing.owner` to `User`, `ItemListing.category` to `Category` (`PROTECT`, so a category in use cannot be deleted)
* `SavedItem.user` to `User`, `SavedItem.listing` to `ItemListing` (one save per user and listing)
* `Report.reporter` to `User`, `Report.listing` to `ItemListing`, `Report.reviewed_by` to `User` (nullable)

Images (`ImageField`, stored under `media/`): `Profile.avatar`, `ItemListing.image`.

## CRUD map

| Model | Create | Read | Update | Delete | View style |
| --- | --- | --- | --- | --- | --- |
| Profile / User | `accounts:register` | `accounts:my_profile`, `public_profile` | `accounts:profile_edit` | `accounts:account_delete` | function-based |
| ItemListing | `listings:create` | `listings:list`, `detail`, `mine` | `listings:update` (owner only) | `listings:delete` (owner only) | function-based |
| Category | `listings:category_create` | `listings:category_list` | `listings:category_update` | `listings:category_delete` | class-based (`CreateView`, `ListView`, `UpdateView`, `DeleteView`), staff only |
| SavedItem | `wishlist:toggle` | `wishlist:list` | `wishlist:edit` (note) | `wishlist:remove` | function-based |
| Report | `moderation:report_create` | `moderation:my_reports`, `report_list` | `moderation:report_review` | `moderation:report_delete` | function-based for members, class-based for staff |

Each CRUD flow uses a `ModelForm`, a named URL, a template and Django's messages framework for feedback.
State-changing actions (complete, archive, restore, save, remove, logout) accept **POST only** and are
protected by CSRF tokens.

## Django admin (`/admin/`)

Every model is registered with list columns, filters, search and sensible read-only fields:

* **Users** with the profile editable inline
* **Profiles** with avatar thumbnails
* **Categories** with a live listing count and an auto-filled slug
* **Item listings** with thumbnails, filters, date drill-down and bulk actions: mark completed, archive, make active
* **Saved items**
* **Reports** with bulk actions: mark resolved, dismiss

## Media (image uploads)

* `MEDIA_ROOT = media/`, `MEDIA_URL = /media/`; forms use `enctype="multipart/form-data"`
* Rules (in `core/validators.py`): JPG, PNG or WebP only, at most `MAX_IMAGE_UPLOAD_MB` (2 MB), and the file must
  really be an image (Pillow checks the content, not just the extension)
* A live preview and an early size check run in the browser (`static/js/reusehub.js`)
* Replacing or clearing an image, or deleting its listing or profile, **removes the old file** from disk (`core/files.py`)
* Django serves `media/` only while `DEBUG=True`. In production, let Nginx or Apache serve it

## Search and filters

`/listings/` supports keyword search (title, description, category), category, condition, type and sort order.
The default sort is **"Free and swaps first"**: donations, then exchanges, then sales, newest first inside each
group. This is the proposal's "reuse-first discovery". The same idea drives the colours: free items are marigold,
swaps are teal, sales are slate.

## Safeguards from the proposal

| Proposal | Where |
| --- | --- |
| Restrict edit and delete to the listing owner | `listings.views._owned_or_403` (even staff get 403; they moderate through reports and the admin) |
| Validate required fields, image types, upload sizes | `ItemListingForm`, `core.validators` |
| Show only the contact details a user chooses to share | `Profile.contact_preference`, `Profile.contact_details()`, shown only to signed-in members |
| Report suspicious or outdated listings for review | `moderation` app and the staff queue |
| Listing status controls | `ItemListing.status`: active, completed, archived; archived listings 404 for everyone except the owner and staff |

Not included, as in the proposal: payment gateway, courier service, automatic identity verification.

## Where the model differs from the proposal's diagram

The proposal says final fields can be adjusted. Additions: `ItemListing.price`, `pickup_location`, `views_count`;
`SavedItem.note`; `Report.admin_note`, `reviewed_by`, `reviewed_at` and a third status, `dismissed`;
`Profile.department`, `phone`, `bio`, `avatar`. Administrators are users with `is_staff` (the profile `role`
is set to `admin` for them) so the Django admin and the in-site moderation share one definition.

## URLs

| Path | Name | Notes |
| --- | --- | --- |
| `/` | `core:home` | |
| `/dashboard/` | `core:dashboard` | login |
| `/listings/` | `listings:list` | search, filters, pagination |
| `/listings/new/` | `listings:create` | login |
| `/listings/<id>/` | `listings:detail` | |
| `/listings/<id>/edit/`, `/delete/` | `listings:update`, `delete` | owner |
| `/listings/<id>/complete/`, `/archive/`, `/restore/` | status actions | owner, POST |
| `/listings/mine/` | `listings:mine` | login |
| `/listings/categories/...` | `listings:category_*` | staff |
| `/accounts/register/`, `/login/`, `/logout/` | `accounts:*` | |
| `/accounts/profile/`, `/profile/edit/`, `/profile/password/`, `/profile/delete/` | `accounts:*` | login |
| `/accounts/u/<username>/` | `accounts:public_profile` | |
| `/wishlist/` | `wishlist:list` | login |
| `/moderation/report/<listing_id>/`, `/my-reports/` | `moderation:*` | login |
| `/moderation/reports/...` | `moderation:report_*` | staff |
| `/admin/` | Django admin | staff |

## Tests

```bash
python manage.py test
```

64 tests cover registration and login, contact privacy, owner-only editing, create/update/delete for every model,
search and filters, image validation and file cleanup, saved items, the moderation workflow, staff-only pages,
the admin pages and the demo-data command.

## Configuration

Everything has a development default. For a server, set environment variables:

| Variable | Meaning |
| --- | --- |
| `DJANGO_SECRET_KEY` | Secret key (required in production) |
| `DJANGO_DEBUG` | `0` in production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | Use PostgreSQL instead of SQLite (also `pip install "psycopg[binary]"`) |

Then run `python manage.py collectstatic`, serve `staticfiles/` and `media/` from your web server, and check
`python manage.py check --deploy`.

## Project layout

```
reusehub/
├── manage.py
├── requirements.txt
├── config/            settings.py, urls.py, wsgi.py, asgi.py
├── core/              home, about, dashboard, validators, files, mixins, seed_demo
├── accounts/          Profile, registration, login, profile pages
├── listings/          Category, ItemListing, browse/search, CRUD
├── wishlist/          SavedItem
├── moderation/        Report, staff review queue
├── templates/         base.html, 403.html, 404.html, 500.html
├── static/            css/reusehub.css, js/reusehub.js
└── media/             uploaded images (created at runtime)
```
