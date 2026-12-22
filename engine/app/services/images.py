"""Slike se čuvaju kao fajlovi u UPLOAD_DIR, a u bazi samo ime fajla."""

import uuid
from pathlib import Path

from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError

from ..errors import validation_error

ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP")
MAX_PIXELS = 40_000_000
MAX_SIDE = 1600


def save_image(file):
    """Proverava da je fajl zaista slika i čuva je kao JPEG. Vraća ime fajla.

    Slika se ponovo snima, pa EXIF podaci (npr. GPS telefona) ne ostaju u njoj.
    """
    if file is None or not file.filename:
        raise validation_error({"image": "Izaberi sliku."})
    try:
        with Image.open(file.stream, formats=ALLOWED_FORMATS) as image:
            if image.width * image.height > MAX_PIXELS:
                raise validation_error({"image": "Slika ima previše piksela."})
            image = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError):
        raise validation_error({"image": "Dozvoljene su JPEG, PNG i WebP slike."}) from None

    image.thumbnail((MAX_SIDE, MAX_SIDE))
    name = f"{uuid.uuid4().hex}.jpg"
    folder = Path(current_app.config["UPLOAD_DIR"])
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / name, "JPEG", quality=85)
    return name


def delete_images(names):
    """Poziva se tek posle uspešnog commit-a. Neuspeh ne kvari zahtev."""
    for name in names:
        if name:
            try:
                (Path(current_app.config["UPLOAD_DIR"]) / name).unlink(missing_ok=True)
            except OSError:
                current_app.logger.warning("Slika %s nije obrisana", name)
