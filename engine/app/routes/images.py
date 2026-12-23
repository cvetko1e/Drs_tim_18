"""Posluživanje slika. Javno je jer <img> ne šalje token; imena su nasumična."""

from flask import Blueprint, current_app, send_from_directory

bp = Blueprint("images", __name__)


@bp.get("/images/<name>")
def get_image(name):
    return send_from_directory(current_app.config["UPLOAD_DIR"], name, max_age=86400)
