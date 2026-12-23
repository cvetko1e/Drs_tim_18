"""Upiti nad lokacijama koje koristi više ruta."""

from sqlalchemy import func

from ..errors import ApiError
from ..extensions import db
from ..models.locations import Comment, Favorite, Location, Rating


def location_query(user_id):
    """Lokacije sa prosekom, brojačima i odnosom korisnika `user_id` prema njima.

    `correlate(Location)` vezuje podupite samo za lokaciju, pa upit sme spolja da
    se spoji i sa tabelom omiljenih.
    """

    def count(model):
        return (
            db.select(func.count())
            .select_from(model)
            .where(model.location_id == Location.id)
            .correlate(Location)
            .scalar_subquery()
        )

    average = (
        db.select(func.avg(Rating.value))
        .where(Rating.location_id == Location.id)
        .correlate(Location)
        .scalar_subquery()
    )
    my_rating = (
        db.select(Rating.value)
        .where(Rating.location_id == Location.id, Rating.user_id == user_id)
        .correlate(Location)
        .scalar_subquery()
    )
    is_favorite = (
        db.select(Favorite.user_id)
        .where(Favorite.location_id == Location.id, Favorite.user_id == user_id)
        .correlate(Location)
        .exists()
    )
    return db.select(
        Location,
        average.label("average"),
        count(Rating).label("rating_count"),
        count(Favorite).label("favorite_count"),
        count(Comment).label("comment_count"),
        my_rating.label("my_rating"),
        is_favorite.label("is_favorite"),
    )


def get_location(location_id):
    location = db.session.get(Location, location_id)
    if location is None:
        raise ApiError(404, "not_found", "Lokacija ne postoji.")
    return location


def get_own_location(location_id, user):
    """Lokaciju menja i briše isključivo korisnik koji ju je objavio."""
    location = get_location(location_id)
    if location.author_id != user.id:
        raise ApiError(403, "forbidden", "Samo autor lokacije može da je menja ili obriše.")
    return location
