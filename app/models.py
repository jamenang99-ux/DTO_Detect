from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    language: Mapped[str] = mapped_column(String(2), default="en", server_default="en")
    check_links: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
    check_files: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
    alerts: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Scan(Base):
    """One row per scanned artifact. Deliberately no message text, no file bytes."""

    __tablename__ = "scans"
    __table_args__ = (
        Index("ix_scans_user_created", "telegram_id", "created_at"),
        Index("ix_scans_subject", "subject"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(5))  # "url" | "file"
    subject: Mapped[str] = mapped_column(String(2048), index=True)
    verdict: Mapped[str] = mapped_column(String(10))
    reasons: Mapped[list[str]] = mapped_column(JSON, default=list)
    chat_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class BlocklistEntry(Base):
    __tablename__ = "blocklist"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    pattern: Mapped[str] = mapped_column(String(2048), unique=True, index=True)
    match_type: Mapped[str] = mapped_column(String(10))  # domain|suffix|url
    reason: Mapped[str] = mapped_column(String(255), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class GroupSettings(Base):
    __tablename__ = "group_settings"

    chat_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    allow_delete: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
    allow_restrict: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )
    language: Mapped[str] = mapped_column(String(2), default="en", server_default="en")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
