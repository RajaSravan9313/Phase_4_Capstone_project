# NetPulse

**Network device inventory, alert tracking, and analytics**

NetPulse is an incremental capstone project for exploring a network operations workflow. Hands-on 1-7 combine a FastAPI backend, SQLite persistence, and a React dashboard. Hands-on 8 independently rebuilds the inventory with Django; Hands-on 9 continues the FastAPI/React application with authentication and role-based access.

## Features

- Register devices and browse, search, or filter the inventory.
- Track device status and alerts, with persistent SQLite storage.
- Explore device distribution, alert totals, repeated-alert devices, and the latest alerts.
- Trace API requests with correlation IDs and structured logs.
- Inspect the interactive API documentation and run isolated backend tests.

## Tech Stack

| Layer | Technologies |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, Uvicorn; Django in Hands-on 8 |
| Data | SQLite, SQLAlchemy; Django ORM in Hands-on 8 |
| Frontend | React, TypeScript, Vite, Lucide; Django templates and CSS in Hands-on 8 |
| Testing and logging | pytest, HTTPX, structlog |

## Hands-on Projects

Each folder is an independent snapshot. Start with Hands-on 9 for secured FastAPI/React analytics or Hands-on 8 for the separate Django implementation.

| Exercise | Focus |
| --- | --- |
| [Hands-on 1](Handson_1/) | Device API and in-memory storage |
| [Hands-on 2](Handson_2/) | Async device probing and repository contracts |
| [Hands-on 3](Handson_3/) | SQLite persistence with SQLAlchemy |
| [Hands-on 4](Handson_4/) | Structured logging and request tracing |
| [Hands-on 5](Handson_5/) | Device inventory and filters |
| [Hands-on 6](Handson_6/) | React device management dashboard |
| [Hands-on 7](Handson_7/) | Advanced SQLite analytics and alert dashboard |
| [Hands-on 8](Handson_8/) | Independent Django device inventory, Admin, and templates |
| [Hands-on 9](Handson_9/) | JWT login, role-based access, and secure coding |

## Requirements

- Python 3.10 or later, with `pip` and virtual environment support.
- Node.js 20 or later and npm for React in Hands-on 5-7 and 9; not required for Hands-on 8.
- Git to clone the repository. SQLite is included with Python; no separate database server is needed.

## Quick Start

Clone the repository and run the FastAPI/React version:

```bash
git clone https://github.com/RajaSravan9313/Phase_4_Capstone_project.git
cd Phase_4_Capstone_project/Handson_7
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

On Windows PowerShell, create and activate the environment with `python -m venv .venv` and `.\.venv\Scripts\Activate.ps1`, then run the same install and Uvicorn commands. Keep the API running while using the dashboard.

In a second terminal, start the frontend:

```bash
cd Phase_4_Capstone_project/Handson_7/frontend
npm install
npm run dev
```

| Service | Address |
| --- | --- |
| Dashboard | http://localhost:5173/ (or the URL shown by Vite) |
| API documentation | http://127.0.0.1:8000/docs |
| Device analytics | http://127.0.0.1:8000/analytics/devices |

## Demo Data

After the API has started at least once, use an activated terminal in `Handson_7` to add optional demo data:

```bash
python scripts/seed_devices.py
python scripts/seed_demo_alerts.py
```

Both commands are repeatable. The alert script backs up the database before writing and creates clearly marked demo alerts linked to an existing device. Remove only those marked alerts with `python scripts/seed_demo_alerts.py --cleanup`; this also creates a backup. Existing devices and non-demo alerts are preserved.

The local `netpulse.db` and its backups are not included in the repository. SQLite-based exercises use a database in their working directory, so run commands from the intended folder.

For the independent Django application, follow the [Hands-on 8 setup](Handson_8/README.md). It uses its own `db.sqlite3`, Django Admin, and server-rendered dashboard; it does not reuse the earlier database or frontend.

For JWT login and role-based access, follow the [Hands-on 9 setup](Handson_9/README.md). Configure demo passwords locally; never commit secrets or SQLite data.

## Validation

From `Handson_7`, run:

```bash
python -m pytest -q
cd frontend
npm run build
```

See the individual exercise READMEs for their own setup and examples.