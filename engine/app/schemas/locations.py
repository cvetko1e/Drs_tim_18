"""Provera ulaza i JSON prikaz lokacija i komentara."""

from ..extensions import db
from ..models.locations import (
    DIFFICULTIES,
    SEASONS,
    TIMES_OF_DAY,
    WATER_TYPES,
    FishSpecies,
)
from .validator import Validator

TAGS = ("night_fishing", "free_access", "kid_friendly", "permit_required")


def parse_location(data):
    form = Validator(data)
    fields = {
        "name": form.text("name", 120),
        "latitude": form.number("latitude", -90, 90),
        "longitude": form.number("longitude", -180, 180),
        "water_type": form.choice("water_type", WATER_TYPES),
        "season": form.choice("season", SEASONS),
        "time_of_day": form.choice("time_of_day", TIMES_OF_DAY),
        "duration_hours": form.integer("duration_hours", 1, 240),
        "difficulty": form.choice("difficulty", DIFFICULTIES),
        "recommended_people": form.integer("recommended_people", 1, 50),
        "equipment": form.text("equipment", 2000, multiline=True),
        "technique": form.text("technique", 4000, multiline=True),
        "fish": _fish(form),
        **{tag: form.boolean(tag) for tag in TAGS},
    }
    form.check()
    return fields


def _fish(form):
    ids = form.data.get("fish_ids")
    if not isinstance(ids, list) or not ids:
        return form.fail("fish_ids", "Izaberi bar jednu vrstu ribe.")
    # type(i) is int odbija i True/False.
    if not all(type(i) is int and 0 < i < 2**31 for i in ids):
        return form.fail("fish_ids", "Neispravan izbor ribe.")
    species = db.session.scalars(db.select(FishSpecies).where(FishSpecies.id.in_(ids))).all()
    if len(species) != len(set(ids)):
        return form.fail("fish_ids", "Izabrana vrsta ribe ne postoji.")
    return species


def parse_rating(data):
    form = Validator(data)
    value = form.integer("value", 1, 5)
    form.check()
    return value


def parse_comment(data):
    form = Validator(data)
    fields = {
        "title": form.text("title", 120),
        "text": form.text("text", 2000, multiline=True),
    }
    form.check()
    return fields


def location_json(row):
    """`row` je red iz services.locations.location_query()."""
    location = row.Location
    return {
        "id": location.id,
        "name": location.name,
        "latitude": location.latitude,
        "longitude": location.longitude,
        "water_type": location.water_type,
        "season": location.season,
        "time_of_day": location.time_of_day,
        "duration_hours": location.duration_hours,
        "difficulty": location.difficulty,
        "recommended_people": location.recommended_people,
        "equipment": location.equipment,
        "technique": location.technique,
        "image": location.image,
        "fish": [{"id": fish.id, "name": fish.name} for fish in location.fish],
        **{tag: getattr(location, tag) for tag in TAGS},
        "created_at": location.created_at.isoformat(),
        "author": {
            "id": location.author.id,
            "first_name": location.author.first_name,
            "last_name": location.author.last_name,
        },
        "average_rating": round(float(row.average), 2) if row.average is not None else None,
        "rating_count": row.rating_count,
        "favorite_count": row.favorite_count,
        "comment_count": row.comment_count,
        "my_rating": row.my_rating,
        "is_favorite": row.is_favorite,
    }


def comment_json(comment):
    return {
        "id": comment.id,
        "title": comment.title,
        "text": comment.text,
        "created_at": comment.created_at.isoformat(),
        "user": {
            "id": comment.user.id,
            "first_name": comment.user.first_name,
            "last_name": comment.user.last_name,
            "image": comment.user.image,
        },
    }
