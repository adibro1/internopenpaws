from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, Field


class DonorOut(BaseModel):
    id: int
    full_name: str
    email: str


class RiskScoreOut(BaseModel):
    donor: DonorOut
    churn_risk: float = Field(ge=0.0, le=1.0)
    risk_band: str
    top_signals: list[str]


class DonorDetailOut(BaseModel):
    donor: DonorOut
    churn_risk: float = Field(ge=0.0, le=1.0)
    risk_band: str
    top_signals: list[str]
    last_donation_on: dt.date | None
    lifetime_total_usd: float
    email_open_rate_8w: float | None
    events_last_6m: int


class MessageRequest(BaseModel):
    donor_id: int
    tone: str = "warm"
    channel: str = "email"


class MessageResponse(BaseModel):
    donor_id: int
    subject: str
    body: str
    used_llm: bool

