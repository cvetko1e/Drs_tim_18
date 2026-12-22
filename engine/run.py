"""Pokretanje Engine-a za lokalni razvoj: `python run.py`.

Flask CLI (`flask db ...`, `flask seed-demo`) koristi isti fajl preko
FLASK_APP=run.py i sam poziva create_app().
"""

import os

from dotenv import load_dotenv

from app import create_app
from app.extensions import socketio

# Aplikacija se pravi samo ovde: proces za slanje imejla na Windows-u ponovo
# uvozi ovaj fajl i ne treba mu Flask aplikacija ni pristup bazi.
if __name__ == "__main__":
    load_dotenv()
    socketio.run(
        create_app(),
        host=os.environ.get("ENGINE_HOST", "127.0.0.1"),
        port=int(os.environ.get("ENGINE_PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
        # Razvojni Werkzeug server; produkcioni način dolazi sa Docker fazom.
        allow_unsafe_werkzeug=True,
    )
