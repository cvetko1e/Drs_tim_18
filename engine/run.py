"""Pokretanje Engine-a za lokalni razvoj: `python run.py`.

Flask CLI (`flask db ...`) takođe koristi ovaj fajl preko FLASK_APP=run.py.
"""

import os

from dotenv import load_dotenv

load_dotenv()

from app import create_app  # noqa: E402
from app.extensions import socketio  # noqa: E402

app = create_app()

if __name__ == "__main__":
    socketio.run(
        app,
        host=os.environ.get("ENGINE_HOST", "127.0.0.1"),
        port=int(os.environ.get("ENGINE_PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
        # Razvojni Werkzeug server; produkcioni način dolazi sa Docker fazom.
        allow_unsafe_werkzeug=True,
    )
