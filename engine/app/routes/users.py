"""Sopstveni profil i zahtev za ulogu autora."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, jwt_required
from sqlalchemy.exc import IntegrityError

from ..auth import roles_required
from ..errors import ApiError, validation_error
from ..extensions import db
from ..models.users import ROLE_FISHER, RoleRequest
from ..schemas.users import (
    parse_new_password,
    parse_profile,
    role_request_json,
    user_json,
)
from ..services.images import delete_images, save_image
from ..sockets import notify_new_role_request
from .auth import email_taken

bp = Blueprint("users", __name__)


@bp.get("/me")
@jwt_required()
def get_me():
    return jsonify(user_json(current_user))


@bp.put("/me")
@jwt_required()
def update_me():
    for field, value in parse_profile(request.get_json(silent=True)).items():
        setattr(current_user, field, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise email_taken() from None
    return jsonify(user_json(current_user))


@bp.put("/me/password")
@jwt_required()
def change_password():
    data = request.get_json(silent=True)
    new_password = parse_new_password(data)
    current = data.get("current_password")
    if not isinstance(current, str) or not current_user.check_password(current):
        raise validation_error({"current_password": "Trenutna lozinka nije ispravna."})
    current_user.set_password(new_password)
    db.session.commit()
    return "", 204


@bp.put("/me/image")
@jwt_required()
def update_image():
    old_image = current_user.image
    current_user.image = save_image(request.files.get("image"))
    db.session.commit()
    delete_images([old_image])
    return jsonify(user_json(current_user))


@bp.get("/me/role-requests")
@jwt_required()
def my_role_requests():
    requests = db.session.scalars(
        db.select(RoleRequest)
        .where(RoleRequest.user_id == current_user.id)
        .order_by(RoleRequest.id.desc())
    )
    return jsonify([role_request_json(item) for item in requests])


@bp.post("/me/role-requests")
@roles_required(ROLE_FISHER)
def create_role_request():
    role_request = RoleRequest(user_id=current_user.id)
    db.session.add(role_request)
    try:
        db.session.commit()
    except IntegrityError:
        # Jedinstveni indeks dozvoljava samo jedan otvoren zahtev.
        db.session.rollback()
        raise ApiError(409, "request_pending", "Već imaš zahtev koji čeka odluku.") from None
    data = role_request_json(role_request)
    notify_new_role_request(data)
    return jsonify(data), 201
