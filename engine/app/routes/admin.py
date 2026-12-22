"""Administracija: korisnici i zahtevi za ulogu autora."""

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from ..auth import roles_required
from ..errors import ApiError
from ..extensions import db
from ..models.locations import Comment, Favorite, Location, Rating
from ..models.users import (
    REQUEST_APPROVED,
    REQUEST_PENDING,
    REQUEST_REJECTED,
    ROLE_ADMIN,
    ROLE_AUTHOR,
    RoleRequest,
    User,
)
from ..schemas.users import parse_rejection, role_request_json, user_json
from ..services.images import delete_images
from ..services.mailer import send_email
from ..sockets import disconnect_room

bp = Blueprint("admin", __name__)


@bp.get("/users")
@roles_required(ROLE_ADMIN)
def list_users():
    users = db.session.scalars(db.select(User).order_by(User.id))
    return jsonify([user_json(user) for user in users])


@bp.get("/users/<int:user_id>/deletion-preview")
@roles_required(ROLE_ADMIN)
def deletion_preview(user_id):
    """Šta sve nestaje sa nalogom, da admin vidi posledicu pre potvrde."""
    get_deletable_user(user_id)

    def count(model, owner):
        return db.session.scalar(db.select(func.count()).select_from(model).where(owner == user_id))

    return jsonify(
        {
            "locations": count(Location, Location.author_id),
            "ratings": count(Rating, Rating.user_id),
            "favorites": count(Favorite, Favorite.user_id),
            "comments": count(Comment, Comment.user_id),
        }
    )


@bp.delete("/users/<int:user_id>")
@roles_required(ROLE_ADMIN)
def delete_user(user_id):
    """Briše nalog i sav njegov sadržaj u jednoj transakciji (ON DELETE CASCADE)."""
    user = get_deletable_user(user_id)
    images = [user.image, *db.session.scalars(
        db.select(Location.image).where(Location.author_id == user_id)
    )]
    db.session.execute(db.delete(User).where(User.id == user_id))
    db.session.commit()
    # Tokeni obrisanog naloga više ne važe jer korisnik ne postoji u bazi.
    disconnect_room(f"user:{user_id}")
    delete_images(images)
    return "", 204


def get_deletable_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        raise ApiError(404, "not_found", "Korisnik ne postoji.")
    if user.role == ROLE_ADMIN:
        raise ApiError(403, "forbidden", "Administratorski nalog ne može da se obriše.")
    return user


@bp.get("/role-requests")
@roles_required(ROLE_ADMIN)
def list_role_requests():
    """Zahtevi koji čekaju odluku, najstariji prvi."""
    requests = db.session.scalars(
        db.select(RoleRequest)
        .where(RoleRequest.status == REQUEST_PENDING)
        .order_by(RoleRequest.id)
    )
    return jsonify([role_request_json(item) for item in requests])


@bp.post("/role-requests/<int:request_id>/approve")
@roles_required(ROLE_ADMIN)
def approve(request_id):
    role_request = lock_pending_request(request_id)
    role_request.user.role = ROLE_AUTHOR
    return decide(
        role_request,
        REQUEST_APPROVED,
        "Zahtev za ulogu autora je odobren",
        "tvoj zahtev je odobren. Sada možeš da objavljuješ ribolovne lokacije.",
    )


@bp.post("/role-requests/<int:request_id>/reject")
@roles_required(ROLE_ADMIN)
def reject(request_id):
    reason = parse_rejection(request.get_json(silent=True))
    role_request = lock_pending_request(request_id)
    role_request.rejection_reason = reason
    return decide(
        role_request,
        REQUEST_REJECTED,
        "Zahtev za ulogu autora je odbijen",
        f"tvoj zahtev je odbijen.\n\nRazlog: {reason}",
    )


def lock_pending_request(request_id):
    """FOR UPDATE: dva admina ne mogu istovremeno da odluče o istom zahtevu."""
    role_request = db.session.scalar(
        db.select(RoleRequest).where(RoleRequest.id == request_id).with_for_update()
    )
    if role_request is None:
        raise ApiError(404, "not_found", "Zahtev ne postoji.")
    if role_request.status != REQUEST_PENDING:
        raise ApiError(409, "already_decided", "O ovom zahtevu je već odlučeno.")
    return role_request


def decide(role_request, status, subject, text):
    role_request.status = status
    role_request.decided_at = func.now()
    db.session.commit()
    user = role_request.user
    # Tek posle commit-a, da imejl ne ode za odluku koja nije sačuvana.
    queued = send_email(user.email, subject, f"Zdravo {user.first_name},\n\n{text}\n")
    return jsonify({**role_request_json(role_request), "email_queued": queued})
