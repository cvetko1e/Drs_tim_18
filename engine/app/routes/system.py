"""Tehničke rute: da li Engine radi i da li su dostupne njegove zavisnosti."""

import logging

from flask import Blueprint, jsonify
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ..extensions import db, get_redis

bp = Blueprint("system", __name__)
log = logging.getLogger(__name__)

OK = "ok"
UNAVAILABLE = "unavailable"


@bp.get("/health")
def health():
    """Engine proces radi. Ne proverava bazu ni Redis."""
    return jsonify({"status": "ok", "service": "engine"})


@bp.get("/ready")
def ready():
    """Engine može da služi zahteve: PostgreSQL i Redis odgovaraju."""
    services = {
        "postgres": check_postgres(),
        "redis": check_redis(),
    }
    is_ready = all(state == OK for state in services.values())
    body = {"status": "ready" if is_ready else "not_ready", "services": services}
    return jsonify(body), 200 if is_ready else 503


def check_postgres():
    try:
        db.session.execute(text("SELECT 1"))
        return OK
    except SQLAlchemyError as exc:
        db.session.rollback()
        # U log ide samo tip greške, ne poruka (može sadržati adresu baze).
        log.warning("PostgreSQL nije dostupan: %s", type(exc).__name__)
        return UNAVAILABLE


def check_redis():
    try:
        get_redis().ping()
        return OK
    except RedisError as exc:
        log.warning("Redis nije dostupan: %s", type(exc).__name__)
        return UNAVAILABLE
