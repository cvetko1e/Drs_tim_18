"""WebSocket veza: prijava tokenom i sobe koje dodeljuje Engine.

Sobe:
    admins          svi povezani administratori
    session:{jti}   sve veze otvorene jednim tokenom (gase se pri odjavi)
    user:{id}       sve veze jednog korisnika (gase se pri brisanju naloga)
"""

from flask import current_app, request
from flask_jwt_extended import decode_token
from flask_jwt_extended.exceptions import JWTExtendedException
from flask_socketio import ConnectionRefusedError, join_room
from jwt.exceptions import PyJWTError

from .extensions import db, socketio
from .models.users import ROLE_ADMIN, User
from .services.login_guard import is_blacklisted


@socketio.on("connect")
def connect(auth):
    token = auth.get("token") if isinstance(auth, dict) else None
    try:
        payload = decode_token(token or "")
    except (PyJWTError, JWTExtendedException):
        raise ConnectionRefusedError("unauthorized") from None

    user = db.session.get(User, int(payload["sub"]))
    if user is None or is_blacklisted(payload["jti"]):
        raise ConnectionRefusedError("unauthorized")

    join_room(f"session:{payload['jti']}")
    join_room(f"user:{user.id}")
    if user.role == ROLE_ADMIN:
        join_room("admins")
    current_app.logger.debug("WebSocket veza %s", request.sid)


def disconnect_room(room):
    """Prekida sve veze u sobi."""
    server = socketio.server
    for sid, _ in list(server.manager.get_participants("/", room)):
        server.disconnect(sid)


def notify_new_role_request(data):
    socketio.emit("author_request.created", data, to="admins")
