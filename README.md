# Device API

A small FastAPI modular monolith with SQLite-backed device and alert storage.

Install dependencies and start the development server:

```bash
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

The API documentation is available at `/docs`.

The device summary is available at `GET /devices/summary`, and the simulated asynchronous probe is available at `GET /devices/{device_id}/probe`. Device and alert data are stored in `netpulse.db` and persist when the application restarts.

Run the sequential-versus-concurrent probe demonstration from this directory with:

```bash
python -m examples.async_probe_demo
```

Run the SQLite CRUD demonstration with `python -m examples.sqlite_crud_demo`. It uses a temporary database and does not delete production records.

Uvicorn is the ASGI server, and FastAPI is the ASGI application. ASGI supports async endpoints such as the simulated probe. This small lab uses synchronous SQLAlchemy lookups, including in the async probe route, which can briefly block an async event loop; production code should use a synchronous route for blocking database work or move the work to an async database driver. Older WSGI applications use a synchronous request/response interface and do not provide the same native async endpoint model.

# Phase_4_Capstone_project