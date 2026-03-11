from __future__ import annotations

import datetime as dt

import numpy as np
from dateutil.relativedelta import relativedelta
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Donation, EmailEngagement, EventParticipation


def _today() -> dt.date:
    return dt.date.today()


def donor_feature_row(db: Session, donor_id: int, as_of: dt.date | None = None) -> dict[str, float]:
    """
    Returns a single feature row (dict) for the churn model.
    All features are computable from current tables (no labels).
    """
    as_of = as_of or _today()

    # Donation features
    last_donation = db.execute(
        select(func.max(Donation.donated_on)).where(Donation.donor_id == donor_id)
    ).scalar_one_or_none()

    lifetime_total = (
        db.execute(select(func.coalesce(func.sum(Donation.amount_usd), 0.0)).where(Donation.donor_id == donor_id))
        .scalar_one()
    )

    donations_90d = (
        db.execute(
            select(func.count(Donation.id)).where(
                Donation.donor_id == donor_id, Donation.donated_on >= (as_of - dt.timedelta(days=90))
            )
        ).scalar_one()
    )

    days_since_last_donation = float((as_of - last_donation).days) if last_donation else 999.0

    # Email engagement features (last 8 weeks)
    window_start = as_of - dt.timedelta(days=7 * 8)
    sent, opens, clicks = db.execute(
        select(
            func.coalesce(func.sum(EmailEngagement.emails_sent), 0),
            func.coalesce(func.sum(EmailEngagement.opens), 0),
            func.coalesce(func.sum(EmailEngagement.clicks), 0),
        ).where(EmailEngagement.donor_id == donor_id, EmailEngagement.week_start >= window_start)
    ).one()

    open_rate_8w = float(opens) / float(sent) if sent and sent > 0 else 0.0
    click_rate_8w = float(clicks) / float(sent) if sent and sent > 0 else 0.0

    # Events (last 6 months)
    events_6m = db.execute(
        select(func.count(EventParticipation.id)).where(
            EventParticipation.donor_id == donor_id,
            EventParticipation.event_on >= (as_of - relativedelta(months=6)),
        )
    ).scalar_one()

    return {
        "days_since_last_donation": days_since_last_donation,
        "donations_90d": float(donations_90d),
        "lifetime_total_usd": float(lifetime_total),
        "email_open_rate_8w": float(open_rate_8w),
        "email_click_rate_8w": float(click_rate_8w),
        "events_last_6m": float(events_6m),
    }


FEATURE_ORDER = [
    "days_since_last_donation",
    "donations_90d",
    "lifetime_total_usd",
    "email_open_rate_8w",
    "email_click_rate_8w",
    "events_last_6m",
]


def row_to_vector(row: dict[str, float]) -> np.ndarray:
    return np.array([row.get(k, 0.0) for k in FEATURE_ORDER], dtype=np.float64).reshape(1, -1)

