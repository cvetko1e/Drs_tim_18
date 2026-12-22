"""Deljeni objekti ekstenzija. Vezuju se za aplikaciju u create_app()."""

import redis
from flask import current_app
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
socketio = SocketIO()
jwt = JWTManager()


def init_redis(app):
    """Pravi Redis klijent sa kratkim timeout-ima i čuva ga u app.extensions."""
    timeout = app.config["REDIS_TIMEOUT_SECONDS"]
    app.extensions["redis"] = redis.Redis.from_url(
        app.config["REDIS_URL"],
        socket_connect_timeout=timeout,
        socket_timeout=timeout,
        decode_responses=True,
    )


def get_redis():
    """Redis klijent tekuće aplikacije. Koristi se samo unutar Engine-a."""
    return current_app.extensions["redis"]
