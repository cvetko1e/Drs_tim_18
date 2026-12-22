"""Mala pomoćna klasa za proveru ulaza. Sakuplja sve greške, pa klijent
odjednom dobija poruke za sva neispravna polja."""

import math
from datetime import date

from ..errors import ApiError, validation_error

REQUIRED = "Polje je obavezno."


class Validator:
    def __init__(self, data):
        if not isinstance(data, dict):
            raise ApiError(400, "bad_request", "Očekuje se JSON objekat.")
        self.data = data
        self.errors = {}

    def fail(self, field, message):
        # Čuva se prva greška za polje.
        self.errors.setdefault(field, message)

    def check(self):
        if self.errors:
            raise validation_error(self.errors)

    def text(self, field, max_length, multiline=False):
        value = self.data.get(field)
        if not isinstance(value, str) or not value.strip():
            return self.fail(field, REQUIRED)
        value = value.strip()
        if len(value) > max_length:
            return self.fail(field, f"Najviše {max_length} karaktera.")
        allowed = "\n\r\t" if multiline else ""
        if any(ord(char) < 32 and char not in allowed for char in value):
            return self.fail(field, "Tekst sadrži nedozvoljene znakove.")
        return value

    def choice(self, field, options):
        value = self.data.get(field)
        if value not in options:
            return self.fail(field, "Izaberi jednu od ponuđenih vrednosti.")
        return value

    def number(self, field, low, high):
        value = self.data.get(field)
        # bool je u Python-u podtip int-a, pa se odbija posebno.
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return self.fail(field, "Unesi broj.")
        if not math.isfinite(value) or not low <= value <= high:
            return self.fail(field, f"Vrednost mora biti od {low} do {high}.")
        return value

    def integer(self, field, low, high):
        value = self.data.get(field)
        if isinstance(value, bool) or not isinstance(value, int):
            return self.fail(field, "Unesi ceo broj.")
        if not low <= value <= high:
            return self.fail(field, f"Vrednost mora biti od {low} do {high}.")
        return value

    def boolean(self, field):
        value = self.data.get(field, False)
        if not isinstance(value, bool):
            return self.fail(field, "Vrednost mora biti true ili false.")
        return value

    def past_date(self, field):
        value = self.data.get(field)
        try:
            parsed = date.fromisoformat(value)
        except (TypeError, ValueError):
            return self.fail(field, "Unesi ispravan datum.")
        if not date(1900, 1, 1) <= parsed < date.today():
            return self.fail(field, "Datum mora biti u prošlosti, posle 1900. godine.")
        return parsed
