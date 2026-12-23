"""JWT: ko je prijavljen i šta sme. Uloga se uvek čita iz baze, ne iz tokena,
pa odobrenje autora i brisanje naloga važe odmah."""

from functools import wraps

from flask import jsonify
from flask_jwt_extended import current_user, jwt_required

from .errors import ApiError
from .extensions import db, jwt
from .models.users import User
from .services.login_guard import is_blacklisted


def roles_required(*roles):
    """Ruta je dostupna samo prijavljenim korisnicima sa jednom od uloga."""

    def decorator(view):
        @wraps(view)
        @jwt_required()
        def wrapper(*args, **kwargs):
            if current_user.role not in roles:
                raise ApiError(403, "forbidden", "Nemaš dozvolu za ovu radnju.")
            return view(*args, **kwargs)

        return wrapper

    return decorator


@jwt.user_lookup_loader
def load_user(_header, payload):
    return db.session.get(User, int(payload["sub"]))


@jwt.token_in_blocklist_loader
def token_revoked(_header, payload):
    return is_blacklisted(payload["jti"])


def _unauthorized(*_args):
    body = {"error": "unauthorized", "message": "Prijavi se ponovo."}
    return jsonify(body), 401


# Token ne postoji, neispravan je, istekao, odjavljen ili je nalog obrisan.
jwt.unauthorized_loader(_unauthorized)
jwt.invalid_token_loader(_unauthorized)
jwt.expired_token_loader(_unauthorized)
jwt.revoked_token_loader(_unauthorized)
jwt.user_lookup_error_loader(_unauthorized)
