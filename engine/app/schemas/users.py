"""Provera ulaza i JSON prikaz korisnika i zahteva za autora."""

import re

from ..models.users import GENDERS
from .validator import Validator

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s.]+(\.[^@\s.]+)+")
PASSWORD_MIN = 8
PASSWORD_MAX = 128


def normalize_email(value):
    return value.strip().lower() if isinstance(value, str) else ""


def _profile_fields(form):
    email = form.text("email", 254)
    if email is not None:
        email = normalize_email(email)
        if not email.isascii() or not EMAIL_PATTERN.fullmatch(email):
            form.fail("email", "Unesi ispravnu email adresu.")
    return {
        "first_name": form.text("first_name", 50),
        "last_name": form.text("last_name", 50),
        "email": email,
        "birth_date": form.past_date("birth_date"),
        "gender": form.choice("gender", GENDERS),
        "country": form.text("country", 60),
        "street": form.text("street", 100),
        "street_number": form.text("street_number", 10),
    }


def _password(form, field):
    value = form.data.get(field)
    if not isinstance(value, str) or not PASSWORD_MIN <= len(value) <= PASSWORD_MAX:
        form.fail(field, f"Lozinka mora imati od {PASSWORD_MIN} do {PASSWORD_MAX} karaktera.")
    return value


def parse_registration(data):
    """Vraća (polja profila, lozinka). Uloga se ne čita iz zahteva."""
    form = Validator(data)
    fields = _profile_fields(form)
    password = _password(form, "password")
    form.check()
    return fields, password


def parse_profile(data):
    form = Validator(data)
    fields = _profile_fields(form)
    form.check()
    return fields


def parse_new_password(data):
    form = Validator(data)
    password = _password(form, "new_password")
    form.check()
    return password


def parse_rejection(data):
    form = Validator(data)
    reason = form.text("reason", 500, multiline=True)
    form.check()
    return reason


def user_json(user):
    return {
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "birth_date": user.birth_date.isoformat(),
        "gender": user.gender,
        "country": user.country,
        "street": user.street,
        "street_number": user.street_number,
        "role": user.role,
        "image": user.image,
        "created_at": user.created_at.isoformat(),
    }


def role_request_json(request):
    user = request.user
    return {
        "id": request.id,
        "status": request.status,
        "rejection_reason": request.rejection_reason,
        "created_at": request.created_at.isoformat(),
        "decided_at": request.decided_at.isoformat() if request.decided_at else None,
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
        },
    }
