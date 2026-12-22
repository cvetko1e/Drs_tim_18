from sqlalchemy import func
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db

ROLE_FISHER = "ribolovac"
ROLE_AUTHOR = "autor"
ROLE_ADMIN = "admin"

GENDERS = ("muski", "zenski", "drugo")

REQUEST_PENDING = "pending"
REQUEST_APPROVED = "approved"
REQUEST_REJECTED = "rejected"


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint("role IN ('ribolovac', 'autor', 'admin')", name="ck_users_role"),
        db.CheckConstraint("gender IN ('muski', 'zenski', 'drugo')", name="ck_users_gender"),
    )

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    # Uvek se čuva normalizovan (mala slova), pa je jedinstven bez obzira na unos.
    email = db.Column(db.String(254), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    country = db.Column(db.String(60), nullable=False)
    street = db.Column(db.String(100), nullable=False)
    street_number = db.Column(db.String(10), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_FISHER)
    image = db.Column(db.String(64))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class RoleRequest(db.Model):
    """Zahtev ribolovca da postane autor."""

    __tablename__ = "role_requests"
    __table_args__ = (
        db.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')", name="ck_role_requests_status"
        ),
        # Najviše jedan otvoren zahtev po korisniku, i kada dva stignu istovremeno.
        db.Index(
            "uq_role_requests_one_pending",
            "user_id",
            unique=True,
            postgresql_where=db.text("status = 'pending'"),
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status = db.Column(db.String(10), nullable=False, default=REQUEST_PENDING)
    rejection_reason = db.Column(db.String(500))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    decided_at = db.Column(db.DateTime(timezone=True))

    user = db.relationship(User)
