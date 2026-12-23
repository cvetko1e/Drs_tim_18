"""Registracija, prijava i odjava."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt, jwt_required
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from ..errors import ApiError, validation_error
from ..extensions import db
from ..models.users import User
from ..schemas.users import normalize_email, parse_registration, user_json
from ..services import login_guard
from ..sockets import disconnect_room

bp = Blueprint("auth", __name__)

# Za nepostojeći email se proverava ovaj heš, da trajanje odgovora ne bi
# otkrivalo koji nalozi postoje.
_DUMMY_HASH = generate_password_hash("nepostojeci-nalog")


@bp.post("/register")
def register():
    fields, password = parse_registration(request.get_json(silent=True))
    user = User(**fields)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise email_taken() from None
    return jsonify(user_json(user)), 201


def email_taken():
    message = "Nalog sa ovom email adresom već postoji."
    return ApiError(409, "email_taken", message, fields={"email": message})


@bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "bad_request", "Očekuje se JSON objekat.")
    email = normalize_email(data.get("email"))
    password = data.get("password")
    if not email or len(email) > 254 or not isinstance(password, str) or not password:
        raise validation_error({"email": "Unesi email i lozinku."})

    # Tokom blokade se odbija i ispravna lozinka.
    seconds = login_guard.blocked_for(email)
    if seconds:
        raise blocked(seconds)

    user = db.session.scalar(db.select(User).where(User.email == email))
    password_ok = check_password_hash(user.password_hash if user else _DUMMY_HASH, password)
    if not user or not password_ok:
        attempts_left = login_guard.register_failure(email)
        if attempts_left == 0:
            raise blocked(login_guard.BLOCK_SECONDS)
        raise ApiError(
            401,
            "invalid_credentials",
            f"Pogrešan email ili lozinka. Preostalo pokušaja: {attempts_left}.",
            attempts_left=attempts_left,
        )

    # Paralelni pokušaji su u međuvremenu mogli da aktiviraju blokadu.
    seconds = login_guard.blocked_for(email)
    if seconds:
        raise blocked(seconds)
    login_guard.clear_failures(email)
    # `sub` u tokenu mora biti string.
    token = create_access_token(identity=str(user.id))
    return jsonify({"access_token": token, "user": user_json(user)})


def blocked(seconds):
    minutes = -(-seconds // 60)
    return ApiError(
        429,
        "login_blocked",
        f"Previše neuspešnih pokušaja. Pokušaj ponovo za {minutes} min.",
        retry_after_seconds=seconds,
    )


@bp.post("/logout")
@jwt_required()
def logout():
    token = get_jwt()
    login_guard.blacklist_token(token["jti"], token["exp"])
    disconnect_room(f"session:{token['jti']}")
    return "", 204
