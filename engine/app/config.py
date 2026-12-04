"""Konfiguracija Engine-a. Sve vrednosti dolaze iz environment promenljivih
(lokalno iz engine/.env, kasnije iz Docker Compose-a)."""

import os


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"Promenljiva {name} nije postavljena. "
            "Kopiraj engine/.env.example u engine/.env i popuni vrednosti."
        )
    return value


class Config:
    """Čita se jednom, pri pozivu create_app()."""

    def __init__(self):
        # Kratak timeout za proveru zavisnosti (sekunde).
        timeout = int(os.environ.get("SERVICE_TIMEOUT_SECONDS", "2"))

        self.SECRET_KEY = _required("SECRET_KEY")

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
