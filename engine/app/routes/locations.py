"""Lokacije, ocene, omiljene i komentari."""

import json

from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, jwt_required
from sqlalchemy.dialects.postgresql import insert

from ..auth import roles_required
from ..errors import ApiError
from ..extensions import db
from ..models.locations import Comment, Favorite, FishSpecies, Location, Rating
from ..models.users import ROLE_AUTHOR, ROLE_FISHER
from ..schemas.locations import (
    comment_json,
    location_json,
    parse_comment,
    parse_location,
    parse_rating,
)
from ..services.images import delete_images, save_image
from ..services.locations import get_location, get_own_location, location_query

bp = Blueprint("locations", __name__)


@bp.get("/fish-species")
@jwt_required()
def list_fish_species():
    species = db.session.scalars(db.select(FishSpecies).order_by(FishSpecies.name))
    return jsonify([{"id": fish.id, "name": fish.name} for fish in species])


@bp.get("/locations")
@jwt_required()
def list_locations():
    """?filter=favorites vraća omiljene, ?filter=mine sopstvene lokacije."""
    query = location_query(current_user.id).order_by(Location.id.desc())
    selected = request.args.get("filter")
    if selected == "favorites":
        query = query.join(Favorite, Favorite.location_id == Location.id).where(
            Favorite.user_id == current_user.id
        )
    elif selected == "mine":
        query = query.where(Location.author_id == current_user.id)
    elif selected:
        raise ApiError(400, "bad_request", "Nepoznat filter.")
    return jsonify([location_json(row) for row in db.session.execute(query)])


@bp.get("/locations/<int:location_id>")
@jwt_required()
def location_detail(location_id):
    return jsonify(read_location(location_id))


def read_location(location_id):
    row = db.session.execute(
        location_query(current_user.id).where(Location.id == location_id)
    ).first()
    if row is None:
        raise ApiError(404, "not_found", "Lokacija ne postoji.")
    return location_json(row)


def form_data():
    """Forma stiže kao multipart: polje `data` je JSON, polje `image` je slika."""
    try:
        return json.loads(request.form.get("data", ""))
    except ValueError:
        raise ApiError(400, "bad_request", "Polje data mora biti ispravan JSON.") from None


@bp.post("/locations")
@roles_required(ROLE_AUTHOR)
def create_location():
    fields = parse_location(form_data())
    image = save_image(request.files.get("image"))
    location = Location(author_id=current_user.id, image=image, **fields)
    db.session.add(location)
    commit_or_delete_image(image)
    return jsonify(read_location(location.id)), 201


@bp.put("/locations/<int:location_id>")
@roles_required(ROLE_AUTHOR)
def update_location(location_id):
    location = get_own_location(location_id, current_user)
    fields = parse_location(form_data())
    if (location.latitude, location.longitude) != (fields["latitude"], fields["longitude"]):
        location.coordinates_version += 1
    for field, value in fields.items():
        setattr(location, field, value)

    # Slika se menja samo ako je poslata nova.
    old_image = new_image = None
    if request.files.get("image"):
        old_image, new_image = location.image, save_image(request.files["image"])
        location.image = new_image
    commit_or_delete_image(new_image)
    delete_images([old_image])
    return jsonify(read_location(location_id))


def commit_or_delete_image(new_image):
    """Ako upis ne uspe, nova slika ne sme da ostane na disku."""
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        delete_images([new_image])
        raise


@bp.delete("/locations/<int:location_id>")
@roles_required(ROLE_AUTHOR)
def delete_location(location_id):
    location = get_own_location(location_id, current_user)
    image = location.image
    db.session.delete(location)
    db.session.commit()
    delete_images([image])
    return "", 204


def get_others_location(location_id):
    """Ocenu i omiljene daju ostali korisnici, ne autor lokacije."""
    location = get_location(location_id)
    if location.author_id == current_user.id:
        raise ApiError(403, "own_location", "Ovo nije moguće za sopstvenu lokaciju.")
    return location


@bp.put("/locations/<int:location_id>/rating")
@roles_required(ROLE_FISHER, ROLE_AUTHOR)
def rate_location(location_id):
    value = parse_rating(request.get_json(silent=True))
    get_others_location(location_id)
    # Upis ili izmena u jednoj naredbi, pa dupli klik ne pravi grešku.
    statement = insert(Rating).values(
        user_id=current_user.id, location_id=location_id, value=value
    )
    db.session.execute(
        statement.on_conflict_do_update(
            index_elements=[Rating.user_id, Rating.location_id], set_={"value": value}
        )
    )
    db.session.commit()
    return jsonify(read_location(location_id))


@bp.put("/locations/<int:location_id>/favorite")
@roles_required(ROLE_FISHER, ROLE_AUTHOR)
def add_favorite(location_id):
    get_others_location(location_id)
    statement = insert(Favorite).values(user_id=current_user.id, location_id=location_id)
    db.session.execute(statement.on_conflict_do_nothing())
    db.session.commit()
    return jsonify(read_location(location_id))


@bp.delete("/locations/<int:location_id>/favorite")
@roles_required(ROLE_FISHER, ROLE_AUTHOR)
def remove_favorite(location_id):
    get_location(location_id)
    db.session.execute(
        db.delete(Favorite).where(
            Favorite.user_id == current_user.id, Favorite.location_id == location_id
        )
    )
    db.session.commit()
    return jsonify(read_location(location_id))


@bp.get("/locations/<int:location_id>/comments")
@jwt_required()
def list_comments(location_id):
    get_location(location_id)
    comments = db.session.scalars(
        db.select(Comment).where(Comment.location_id == location_id).order_by(Comment.id.desc())
    )
    return jsonify([comment_json(comment) for comment in comments])


@bp.post("/locations/<int:location_id>/comments")
@roles_required(ROLE_FISHER, ROLE_AUTHOR)
def add_comment(location_id):
    fields = parse_comment(request.get_json(silent=True))
    get_location(location_id)
    comment = Comment(user_id=current_user.id, location_id=location_id, **fields)
    db.session.add(comment)
    db.session.commit()
    return jsonify(comment_json(comment)), 201
