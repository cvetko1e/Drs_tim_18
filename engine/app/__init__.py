from flask import Flask, jsonify
from flask_cors import CORS

from .config import Config
from .extensions import db, init_redis, migrate, socketio


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(config or Config())

    db.init_app(app)
    migrate.init_app(app, db)
    init_redis(app)

    # Klijent je na drugom origin-u (Vite, kasnije nginx), pa REST i
    # WebSocket dozvoljavaju samo origin-e iz CLIENT_ORIGIN.
    CORS(app, resources={r"/api/*": {"origins": app.config["CLIENT_ORIGINS"]}})
    socketio.init_app(app, cors_allowed_origins=app.config["CLIENT_ORIGINS"])

    # Modeli moraju biti uvezeni da bi ih Flask-Migrate video.
    from . import models  # noqa: F401

    from .routes.system import bp as system_bp

    app.register_blueprint(system_bp, url_prefix="/api")

    register_error_handlers(app)
    return app


def register_error_handlers(app):
    """JSON greške bez stack trace-a i internih detalja."""

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "not_found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"error": "method_not_allowed"}), 405

    @app.errorhandler(500)
    def internal_error(_error):
        return jsonify({"error": "internal_error"}), 500
