from sqlalchemy import func

from ..extensions import db
from .users import User

WATER_TYPES = ("reka", "jezero", "kanal", "more", "sljuncara", "drugo")
SEASONS = ("prolece", "leto", "jesen", "zima", "cela_godina")
TIMES_OF_DAY = ("jutro", "dan", "vece", "noc", "ceo_dan")
DIFFICULTIES = ("pocetnik", "srednji", "napredni")

# Brisanje korisnika ili lokacije briše i sve povezano (ON DELETE CASCADE u bazi).
location_fish = db.Table(
    "location_fish",
    db.Column(
        "location_id", db.ForeignKey("locations.id", ondelete="CASCADE"), primary_key=True
    ),
    db.Column(
        "species_id", db.ForeignKey("fish_species.id", ondelete="RESTRICT"), primary_key=True
    ),
)


class FishSpecies(db.Model):
    """Šifarnik vrsta riba. Početne vrste upisuje migracija."""

    __tablename__ = "fish_species"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)


class Location(db.Model):
    __tablename__ = "locations"
    __table_args__ = (
        db.CheckConstraint("latitude BETWEEN -90 AND 90", name="ck_locations_latitude"),
        db.CheckConstraint("longitude BETWEEN -180 AND 180", name="ck_locations_longitude"),
    )

    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = db.Column(db.String(120), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    # Raste pri promeni koordinata; keš prognoze će je koristiti u ključu.
    coordinates_version = db.Column(db.Integer, nullable=False, default=1)
    water_type = db.Column(db.String(20), nullable=False)
    season = db.Column(db.String(20), nullable=False)
    time_of_day = db.Column(db.String(20), nullable=False)
    duration_hours = db.Column(db.Integer, nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    recommended_people = db.Column(db.Integer, nullable=False)
    equipment = db.Column(db.Text, nullable=False)
    technique = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(64), nullable=False)
    night_fishing = db.Column(db.Boolean, nullable=False, default=False)
    free_access = db.Column(db.Boolean, nullable=False, default=False)
    kid_friendly = db.Column(db.Boolean, nullable=False, default=False)
    permit_required = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    author = db.relationship(User)
    fish = db.relationship(FishSpecies, secondary=location_fish, order_by=FishSpecies.name)


class Rating(db.Model):
    """Jedna ocena po paru korisnik-lokacija; ponovna ocena menja postojeću."""

    __tablename__ = "ratings"
    __table_args__ = (db.CheckConstraint("value BETWEEN 1 AND 5", name="ck_ratings_value"),)

    user_id = db.Column(db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    location_id = db.Column(
        db.ForeignKey("locations.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    value = db.Column(db.Integer, nullable=False)


class Favorite(db.Model):
    __tablename__ = "favorites"

    user_id = db.Column(db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    location_id = db.Column(
        db.ForeignKey("locations.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    location_id = db.Column(
        db.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(120), nullable=False)
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    user = db.relationship(User)
