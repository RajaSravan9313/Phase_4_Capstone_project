# NetPulse | Hands-on 8

An independent Django implementation of the NetPulse device inventory. Django Admin provides device CRUD, and server-rendered templates display an ORM-backed dashboard and searchable inventory. This project does not use the FastAPI/React application or its database.

## Requirements

- Python 3.10 or later, `pip`, and virtual environment support.
- Django 5.2, installed from `requirements.txt`.
- SQLite support in Python. No separate database server or Node.js is required.

## Setup

From this directory on Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8085
```

On Windows PowerShell, create and activate the environment using:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8085
```

Keep the server running and visit:

| Page | URL |
| --- | --- |
| Dashboard | http://127.0.0.1:8085/ |
| Inventory and filters | http://127.0.0.1:8085/devices/ |
| Django Admin | http://127.0.0.1:8085/admin/ |

The first migration creates this project's `db.sqlite3` in `Handson_8`. It is independent of every earlier exercise and is ignored by Git.

## Django Admin

Create your own administrator interactively in another activated terminal:

```bash
python manage.py createsuperuser
```

Enter your own username and password when prompted; do not share or commit credentials. Sign in at `/admin/`, open **Devices**, and use the built-in Add, Change, and Delete actions. The list supports searching by ID, name, or IP, and filtering by device type or status. The dashboard's **Add device** button links to the same Admin form and requires an authorized login.

## Demo Devices

After running migrations, seed the independent database:

```bash
python manage.py seed_devices
python manage.py seed_devices
```

On a fresh database, the first run creates 15 devices and the second creates 0. The expected dashboard totals are **15 total, 11 online, 4 offline, and 5 locations**, with five routers, five switches, and five servers. Existing learner records are never overwritten or deleted. If a demo ID already exists, that record is retained and actual totals may differ.

## Django Concepts

The **project** (`netpulse_django`) holds site-wide settings and URL routing; the **app** (`devices`) owns the device model, views, templates, admin, and management command.

The request flow is **browser -> URL -> view -> model/ORM -> SQLite -> template -> browser**. The dashboard aggregates records in the database, and inventory filters are GET parameters applied through ORM queries.

In `python manage.py shell`, try:

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status='Offline')
Device.objects.filter(device_type='Router')
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='core')
print(Device.objects.filter(status='Offline').query)
```

The ORM turns these operations into SQL: `all()` builds a SELECT query, `count()` issues a count, and `filter()` adds WHERE conditions. `icontains` performs a case-insensitive substring search. QuerySets are evaluated when their results are needed.

## Checks and Migrations

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

After intentionally changing the model, use `python manage.py makemigrations devices` and `python manage.py migrate` to create and apply a migration. Tests use an isolated test database and do not modify local learner records.

## Evidence Checklist

- Capture Django Admin's Devices list and its Add/Change controls after signing in.
- Capture the dashboard totals and the inventory's search, status, and type filters.
- Verify **Add device** opens the Admin device form after login.
- Capture the first and second seed outputs and the passing test results.

## Development Security

The default settings are for local learning only: `DEBUG` is enabled and the fallback secret key is deliberately public. Do not deploy these settings. A real deployment must use a private `DJANGO_SECRET_KEY`, disable debug, and follow Django's deployment checklist.