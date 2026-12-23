"""SQLAlchemy modeli Engine-a.

Svaki član dodaje modele svoje oblasti u zaseban modul i uvozi ga ovde, da bi
`flask db migrate` video nove tabele.
"""

from .locations import Comment, Favorite, FishSpecies, Location, Rating  # noqa: F401
from .users import RoleRequest, User  # noqa: F401
