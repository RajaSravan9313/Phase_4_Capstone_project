# NetPulse | Hands-on 9

FastAPI, SQLAlchemy, SQLite, and the existing React dashboard with JWT login and administrator/viewer access. This exercise continues Hands-on 7; the Django project in Hands-on 8 is independent.

## Setup

From this directory on Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8001
```

On Windows PowerShell, use `python -m venv .venv` and `.\.venv\Scripts\Activate.ps1`, then run the same install and Uvicorn commands. In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal (normally http://127.0.0.1:5173/). Vite proxies `/auth`, `/devices`, `/alerts`, and `/analytics` to http://127.0.0.1:8001. Swagger is at http://127.0.0.1:8001/docs.

## Local Secrets and Accounts

The first backend or seed command generates a random signing secret in the ignored `.jwt-secret` file when `JWT_SECRET_KEY` is not set. Alternatively, set a long random `JWT_SECRET_KEY` in your environment or ignored `.env`; do not use the example placeholder. Keep the key stable across restarts. Never commit or share the key, passwords, database, or backups.

Create an ignored `.env` locally with two different passwords of 12 to 1024 characters. Use `.env.example` as a reference, replacing or omitting its signing-key placeholder. Do not send passwords in chat.

```dotenv
DEMO_ADMIN_PASSWORD=replace-with-your-own-long-password
DEMO_VIEWER_PASSWORD=replace-with-a-different-long-password
```

After replacing the placeholders, run from this directory:

```bash
python -m scripts.seed_users
python -m scripts.seed_users
```

The command creates `demo_admin` and `demo_viewer` only when absent, prints created/existing counts, and never resets an existing account's password or role. If an account already exists, use its existing password; changing `.env` does not update it. Do not include passwords, hashes, tokens, or signing secrets in screenshots or logs.

## Access Rules

| Route | Anonymous | Viewer | Admin |
| --- | --- | --- | --- |
| `GET /health`, docs, `POST /auth/login` | Allowed | Allowed | Allowed |
| `GET /auth/me`, devices, alerts, analytics, probe | 401 | Allowed | Allowed |
| `POST /devices`, `PATCH /devices/{id}/status` | 401 | 403 | Allowed |

The simulated probe is read-only. Invalid login and bearer tokens receive a generic 401 with `WWW-Authenticate: Bearer`. Account activity and role are checked in the database on every protected request. Device writes validate status and IP address; existing device types remain supported. React escapes rendered text, and SQLAlchemy binds query values.

Argon2 hashes passwords for verification; the server does not store plaintext passwords. HS256 signs access tokens so the server can verify their integrity; signing is not encryption. Tokens expire after 30 minutes and are held in browser memory only, so logout or refreshing the browser requires signing in again. A 401 clears the session; a 403 reports insufficient permissions. The UI hides write controls for viewers, but the backend is the authorization boundary.

## Data and Validation

Before changing the schema of an existing local database, make a SQLite backup. Startup uses SQLAlchemy `create_all()` to add the `users` table without replacing existing device or alert records. A fresh clone does not contain local SQLite data.

```bash
python -m pytest -q
git diff --check
cd frontend
npm run build
```

Tests use isolated databases. See [SECURITY_ASSESSMENT.md](SECURITY_ASSESSMENT.md) for the baseline, verified controls, and limitations.

The role-specific screenshots in `screenshots/` use temporary test accounts and an isolated database, not the learner's device or user records. In the isolated seed check, the first run created two users and the second created zero. Browser checks covered admin and viewer login, write controls, 401/403 handling, logout, refresh, and mobile layouts.

## Limitations

This is a local HTTP learning exercise, not a production authentication system. It has no MFA, refresh tokens, token revocation, password reset, or production login rate limiting. Use HTTPS, appropriate CORS origins, a private deployment-managed secret, stronger operational monitoring, and a production security review before deployment. Logout clears the browser's token but cannot invalidate a copied token before it expires.