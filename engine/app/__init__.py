from flask import Flask
from flask_cors import CORS

from .config import Config
from .errors import register_error_handlers
from .extensions import db, init_redis, jwt, migrate, socketio


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(config or Config())

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    init_redis(app)

    # Klijent je na drugom origin-u (Vite, kasnije nginx), pa REST i
    # WebSocket dozvoljavaju samo origin-e iz CLIENT_ORIGIN.
    CORS(app, resources={r"/api/*": {"origins": app.config["CLIENT_ORIGINS"]}})
    socketio.init_app(app, cors_allowed_origins=app.config["CLIENT_ORIGINS"])

    # Modeli moraju biti uvezeni da bi ih Flask-Migrate video. Uvoz modula auth
    # i sockets prijavljuje JWT i WebSocket funkcije.
    from . import auth, models, sockets  # noqa: F401
    from .cli import seed_demo
    from .routes import admin, images, locations, system, users
    from .routes import auth as auth_routes

    app.register_blueprint(system.bp, url_prefix="/api")
    app.register_blueprint(images.bp, url_prefix="/api")
    app.register_blueprint(auth_routes.bp, url_prefix="/api/auth")
    app.register_blueprint(users.bp, url_prefix="/api/users")
    app.register_blueprint(admin.bp, url_prefix="/api/admin")
    app.register_blueprint(locations.bp, url_prefix="/api")

    app.cli.add_command(seed_demo)
    register_error_handlers(app)
    return app
