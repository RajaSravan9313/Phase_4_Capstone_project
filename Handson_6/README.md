# Device API

NetPulse is a FastAPI modular monolith with SQLite-backed device and alert storage, structured JSON application logs, and per-request correlation IDs.

## Hands-on 5: Device inventory

`GET /devices` returns the complete inventory by default, ordered by device ID. Optional `status`, `device_type`, and case-insensitive `search` query parameters filter results. `limit` accepts values from 1 to 100; when `offset` is provided without `limit`, the API uses a page size of 20. Device responses include the stored IP address.

From the project root, install the backend dependencies, run the tests, and seed the 15 demo devices:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python scripts/seed_devices.py
python scripts/seed_devices.py
```

The seed script skips existing devices matching a demo name or IP address and leaves unrelated records unchanged. The second run should report zero inserted records.

Start FastAPI from the project root:

```bash
python -m uvicorn app.main:app --reload
```

The API documentation is available at `/docs`. In a second terminal, start the React dashboard:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Vite proxies `/devices` to `http://127.0.0.1:8000`; the dashboard reads the existing API response and calculates its counts from the returned devices.

The device summary is available at `GET /devices/summary`, and the simulated asynchronous probe is available at `GET /devices/{device_id}/probe`. Device and alert data are stored in `netpulse.db` and persist when the application restarts.

Run the sequential-versus-concurrent probe demonstration from this directory with:

```bash
python -m examples.async_probe_demo
```

Run the SQLite CRUD demonstration with `python -m examples.sqlite_crud_demo`. It uses a temporary database and does not delete production records.

## Request tracing and logs

Each response includes `X-Request-ID`. A caller may supply a 1-64 character value containing only letters, numbers, underscores, or hyphens; unsafe values are replaced with a generated ID. The same `request_id` appears in JSON logs for the request. A `device_id` identifies a stored device and remains the same across different requests, while a `request_id` identifies one HTTP request.

Application log records include `event`, `level`, `timestamp`, and, for HTTP events, `request_id`. INFO records describe registration, status changes, alert creation, and completion. WARNING records describe handled missing/duplicate device errors. ERROR records describe unexpected exceptions and include safe stack-frame metadata without exception text.

Never log request bodies, passwords, tokens, personal data, or nested sensitive structures. A last-resort processor masks top-level fields named `password`, `token`, `api_key`, `authorization`, or `secret`, regardless of case; developers must still avoid logging sensitive data in the first place.

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports async endpoints such as the simulated probe. This small lab uses synchronous SQLAlchemy lookups, including in the async probe route, which can briefly block an async event loop; production code should use a synchronous route for blocking database work or move the work to an async database driver. Older WSGI applications use a synchronous request/response interface and do not provide the same native async endpoint model.

# Phase_4_Capstone_project