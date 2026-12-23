"""Konfiguracija Engine-a. Sve vrednosti dolaze iz environment promenljivih
(lokalno iz engine/.env, kasnije iz Docker Compose-a)."""

import os
from datetime import timedelta
from pathlib import Path


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"Promenljiva {name} nije postavljena. "
            "Kopiraj engine/.env.example u engine/.env i popuni vrednosti."
        )
    return value


ENGINE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Čita se jednom, pri pozivu create_app()."""

    def __init__(self):
        # Kratak timeout za proveru zavisnosti (sekunde).
        timeout = int(os.environ.get("SERVICE_TIMEOUT_SECONDS", "2"))

        self.SECRET_KEY = _required("SECRET_KEY")

        # Kratko trajanje ograničava štetu ako token procuri; 60 minuta je dovoljno
        # za jedan rad sa aplikacijom bez ponovne prijave.
        self.JWT_ACCESS_TOKEN_EXPIRES = timedelta(
            minutes=int(os.environ.get("JWT_EXPIRES_MINUTES", "60"))
        )

        # Relativna putanja se računa od engine/.
        self.UPLOAD_DIR = ENGINE_DIR / os.environ.get("UPLOAD_DIR", "uploads")
        # Slika do 5 MB, uz malo prostora za ostala polja forme.
        self.MAX_CONTENT_LENGTH = 5 * 1024 * 1024 + 64 * 1024

        # Prazan SMTP_HOST isključuje slanje imejla.
        self.SMTP = {
            "host": os.environ.get("SMTP_HOST", ""),
            "port": int(os.environ.get("SMTP_PORT") or "587"),
            "security": os.environ.get("SMTP_SECURITY", "starttls"),
            "user": os.environ.get("SMTP_USER", ""),
            "password": os.environ.get("SMTP_PASSWORD", ""),
            "sender": os.environ.get("SMTP_FROM") or os.environ.get("SMTP_USER", ""),
        }

        self.SQLALCHEMY_DATABASE_URI = _required("DATABASE_URL")
        self.SQLALCHEMY_ENGINE_OPTIONS = {
            "pool_pre_ping": True,
            "connect_args": {"connect_timeout": timeout},
        }

        self.REDIS_URL = _required("REDIS_URL")
        self.REDIS_TIMEOUT_SECONDS = timeout

        # Jedan ili više origin-a klijenta, odvojenih zarezom.
        self.CLIENT_ORIGINS = [
            origin.strip()
            for origin in _required("CLIENT_ORIGIN").split(",")
            if origin.strip()
        ]
