"""`flask seed-demo`: početni podaci za probu i kontrolnu tačku."""

import os
import uuid
from datetime import date
from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext
from PIL import Image, ImageDraw

from .extensions import db
from .models.locations import Comment, Favorite, FishSpecies, Location, Rating
from .models.users import ROLE_ADMIN, ROLE_AUTHOR, ROLE_FISHER, User

USERS = [
    ("admin@ribolov.test", "Ana", "Admin", "zenski", ROLE_ADMIN),
    ("autor1@ribolov.test", "Petar", "Petrović", "muski", ROLE_AUTHOR),
    ("autor2@ribolov.test", "Jelena", "Jović", "zenski", ROLE_AUTHOR),
    ("ribolovac1@ribolov.test", "Marko", "Marković", "muski", ROLE_FISHER),
    ("ribolovac2@ribolov.test", "Ivana", "Ilić", "zenski", ROLE_FISHER),
]

LOCATIONS = [
    {
        "author": "autor1@ribolov.test",
        "name": "Dunav kod Banatske Palanke",
        "latitude": 44.8436,
        "longitude": 21.3389,
        "water_type": "reka",
        "season": "jesen",
        "time_of_day": "jutro",
        "duration_hours": 8,
        "difficulty": "srednji",
        "recommended_people": 2,
        "equipment": "Varaličarski štap, silikonci od 10 cm, džig glave od 15 g.",
        "technique": "Zabaciti uz ivicu struje.\nVoditi varalicu polako, uz samo dno.",
        "fish": ["Smuđ", "Som"],
        "permit_required": True,
        "color": (38, 96, 120),
    },
    {
        "author": "autor1@ribolov.test",
        "name": "Belocrkvanska jezera",
        "latitude": 44.9047,
        "longitude": 21.4236,
        "water_type": "sljuncara",
        "season": "leto",
        "time_of_day": "vece",
        "duration_hours": 5,
        "difficulty": "pocetnik",
        "recommended_people": 4,
        "equipment": "Plovak, udice broj 10, kukuruz i crvići.",
        "technique": "Prihraniti jedno mesto.\nSačekati pola sata pa zabaciti na ivicu trske.",
        "fish": ["Šaran", "Babuška"],
        "kid_friendly": True,
        "permit_required": True,
        "color": (52, 128, 110),
    },
    {
        "author": "autor2@ribolov.test",
        "name": "Kanal DTD kod Bečeja",
        "latitude": 45.6167,
        "longitude": 20.0333,
        "water_type": "kanal",
        "season": "prolece",
        "time_of_day": "noc",
        "duration_hours": 10,
        "difficulty": "napredni",
        "recommended_people": 3,
        "equipment": "Dva šaranska štapa, signalizatori, boile od 20 mm.",
        "technique": "Izmeriti dubinu markerom.\nPostaviti sistem na prelaz iz plićaka u dubinu.",
        "fish": ["Šaran", "Amur"],
        "night_fishing": True,
        "free_access": True,
        "color": (70, 84, 104),
    },
]


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Upisuje demo naloge i lokacije. Lozinka svih naloga je SEED_PASSWORD."""
    password = os.environ.get("SEED_PASSWORD")
    if not password:
        raise click.ClickException("Postavi SEED_PASSWORD u engine/.env.")
    if db.session.scalar(db.select(User.id).where(User.email == USERS[0][0])):
        count = restore_images()
        click.echo(f"Demo podaci su upisani ranije. Obnovljeno slika: {count}.")
        return

    users = {}
    for email, first_name, last_name, gender, role in USERS:
        user = User(
            email=email,
            first_name=first_name,
            last_name=last_name,
            gender=gender,
            role=role,
            birth_date=date(1995, 5, 15),
            country="Srbija",
            street="Bulevar oslobođenja",
            street_number="12a",
        )
        user.set_password(password)
        users[email] = user
    db.session.add_all(users.values())

    species = {fish.name: fish for fish in db.session.scalars(db.select(FishSpecies))}
    locations = []
    for item in LOCATIONS:
        fields = dict(item)
        fields["author"] = users[item["author"]]
        fields["fish"] = [species[name] for name in item["fish"]]
        fields["image"] = draw_image(fields.pop("color"))
        locations.append(Location(**fields))
    db.session.add_all(locations)
    db.session.flush()

    fisher1, fisher2 = users["ribolovac1@ribolov.test"], users["ribolovac2@ribolov.test"]
    dunav, jezera, _kanal = locations
    db.session.add_all(
        [
            Rating(user_id=fisher1.id, location_id=dunav.id, value=5),
            Rating(user_id=fisher2.id, location_id=dunav.id, value=4),
            Rating(user_id=fisher1.id, location_id=jezera.id, value=3),
            Favorite(user_id=fisher1.id, location_id=dunav.id),
            Comment(
                user_id=fisher2.id,
                location_id=dunav.id,
                title="Odlično mesto",
                text="Prilaz je dobar, najbolje je doći pre svitanja.",
            ),
        ]
    )
    db.session.commit()
    click.echo(f"Upisano: {len(users)} korisnika i {len(locations)} lokacije.")


def restore_images():
    """Ponovo crta slike demo lokacija čiji fajl ne postoji. Ostalo ne menja.

    Baza i fajlovi su odvojeni, pa slike mogu da nestanu dok upis u bazi ostane.
    """
    folder = Path(current_app.config["UPLOAD_DIR"])
    count = 0
    for item in LOCATIONS:
        location = db.session.scalar(
            db.select(Location)
            .join(Location.author)
            .where(User.email == item["author"], Location.name == item["name"])
            .limit(1)
        )
        if location and not (folder / location.image).is_file():
            location.image = draw_image(item["color"])
            count += 1
    db.session.commit()
    return count


def draw_image(color):
    """Jednostavna slika vode, da repozitorijum ne sadrži tuđe fotografije."""
    image = Image.new("RGB", (1200, 700), (196, 220, 232))
    draw = ImageDraw.Draw(image)
    draw.polygon([(0, 340), (300, 180), (620, 330), (900, 200), (1200, 340)], fill=(92, 120, 92))
    draw.rectangle((0, 340, 1200, 700), fill=color)
    lighter = tuple(channel + 30 for channel in color)
    for y in range(380, 700, 45):
        for x in range((y * 7) % 160 - 160, 1200, 160):
            draw.line((x, y, x + 80, y), fill=lighter, width=5)
    folder = Path(current_app.config["UPLOAD_DIR"])
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    image.save(folder / name, "JPEG", quality=85)
    return name
