"""SQLAlchemy modeli Engine-a.

Svaki član dodaje modele svoje oblasti u zaseban modul (npr. users.py,
locations.py, catches.py) i uvozi ga ovde, da bi `flask db migrate` video
nove tabele. Primer:

    from .users import User  # noqa: F401
"""
