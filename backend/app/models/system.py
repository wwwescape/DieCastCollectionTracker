from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin


class User(TimestampMixin, Base):
    """Single admin account gatekeeping this instance — not a multi-tenant user model."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    public_share_token: Mapped[str | None] = mapped_column(
        String(64), unique=True, comment="Unlisted share-link token for the public Cars/Sets view"
    )
    currency: Mapped[str | None] = mapped_column(
        String(3), comment="Display currency (ISO 4217 code), shared by every browser"
    )
    overview_layout: Mapped[list[dict] | None] = mapped_column(
        JSON, comment="Overview page sections in display order, each {key, hidden}; null = the default layout"
    )
    last_seen_version: Mapped[str | None] = mapped_column(
        String(32),
        comment="Newest app version whose What's New was closed; null = an install from before What's New",
    )


class RefreshToken(Base):
    """Server-side record of issued refresh tokens, so they can be revoked before their
    natural expiry (logout, password change) — access tokens are short-lived and stateless
    and never get a table; only refresh tokens are dangerous enough for long to need this."""

    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    jti: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Set when the token was rotated. Presenting a rotated token again (after a short grace
    # period) means it was copied, so every session is signed out — see auth_service.
    replaced_by_jti: Mapped[str | None] = mapped_column(
        String(36), comment="Set when the token was rotated; presenting it again afterwards means reuse"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user: Mapped["User"] = relationship()
