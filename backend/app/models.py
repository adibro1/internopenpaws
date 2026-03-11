from __future__ import annotations

import datetime as dt

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Donor(Base):
    __tablename__ = "donors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=dt.datetime.utcnow)

    donations: Mapped[list[Donation]] = relationship(back_populates="donor", cascade="all, delete-orphan")
    email_engagement: Mapped[list[EmailEngagement]] = relationship(
        back_populates="donor", cascade="all, delete-orphan"
    )
    events: Mapped[list[EventParticipation]] = relationship(back_populates="donor", cascade="all, delete-orphan")


class Donation(Base):
    __tablename__ = "donations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    donor_id: Mapped[int] = mapped_column(ForeignKey("donors.id"), index=True)
    donated_on: Mapped[dt.date] = mapped_column(Date, index=True)
    amount_usd: Mapped[float] = mapped_column(Float)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=True)

    donor: Mapped[Donor] = relationship(back_populates="donations")


class EmailEngagement(Base):
    __tablename__ = "email_engagement"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    donor_id: Mapped[int] = mapped_column(ForeignKey("donors.id"), index=True)
    week_start: Mapped[dt.date] = mapped_column(Date, index=True)
    emails_sent: Mapped[int] = mapped_column(Integer)
    opens: Mapped[int] = mapped_column(Integer)
    clicks: Mapped[int] = mapped_column(Integer)

    donor: Mapped[Donor] = relationship(back_populates="email_engagement")


class EventParticipation(Base):
    __tablename__ = "event_participation"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    donor_id: Mapped[int] = mapped_column(ForeignKey("donors.id"), index=True)
    event_on: Mapped[dt.date] = mapped_column(Date, index=True)
    event_type: Mapped[str] = mapped_column(String(80))

    donor: Mapped[Donor] = relationship(back_populates="events")

