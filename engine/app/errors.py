"""Greške API-ja. Svaka ima oblik {"error", "message"?, "fields"?}, bez stack trace-a."""

from flask import jsonify
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError


class ApiError(Exception):
    def __init__(self, status, error, message=None, **extra):
        super().__init__(error)
        self.status = status
        self.body = {"error": error, **extra}
        if message:
            self.body["message"] = message


def validation_error(fields):
    """`fields` je rečnik {naziv polja: poruka}."""
    return ApiError(400, "validation_error", "Proveri označena polja.", fields=fields)


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def api_error(error):
        return jsonify(error.body), error.status

    @app.errorhandler(400)
    def bad_request(_error):
        return jsonify({"error": "bad_request"}), 400

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "not_found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"error": "method_not_allowed"}), 405

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify({"error": "too_large", "message": "Slika može imati najviše 5 MB."}), 413

    @app.errorhandler(500)
    def internal_error(_error):
        return jsonify({"error": "internal_error"}), 500

    # Bez Redis-a ne možemo da proverimo blokadu ni odjavljene tokene, pa se
    # zahtev odbija umesto da se provera preskoči.
    @app.errorhandler(RedisError)
    @app.errorhandler(OperationalError)
    def dependency_unavailable(error):
        app.logger.warning("Zavisnost nije dostupna: %s", type(error).__name__)
        message = "Servis trenutno nije dostupan. Pokušaj ponovo."
        return jsonify({"error": "service_unavailable", "message": message}), 503
