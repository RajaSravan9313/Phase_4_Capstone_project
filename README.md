# Device API

A small FastAPI modular monolith with in-memory device storage.

Install dependencies and start the development server:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API documentation is available at `/docs`.

The device summary is available at `GET /devices/summary`, and the simulated asynchronous probe is available at `GET /devices/{device_id}/probe`. Device and alert data are stored in memory and reset when the application restarts.

Run the sequential-versus-concurrent probe demonstration from this directory with:

```bash
python -m examples.async_probe_demo
```

# Phase_4_Capstone_project