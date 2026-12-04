import os
from pathlib import Path
import secrets
import tempfile

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30
CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")


def _local_secret() -> str:
    secret_path = PROJECT_ROOT / ".jwt-secret"
    if not secret_path.exists():
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=PROJECT_ROOT, delete=False) as temporary:
                temporary_path = Path(temporary.name)
                temporary.write(secrets.token_urlsafe(48))
                temporary.flush()
                os.fsync(temporary.fileno())
            try:
                os.link(temporary_path, secret_path)
            except FileExistsError:
                pass
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
    return secret_path.read_text(encoding="utf-8").strip()


JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or _local_secret()
if len(JWT_SECRET_KEY) < 32 or JWT_SECRET_KEY.startswith("replace-"):
    raise RuntimeError("JWT_SECRET_KEY must be a long, unique random secret")