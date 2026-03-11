from __future__ import annotations

import datetime as dt

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import engine, get_db
from app.features import donor_feature_row
from app.llm import generate_message
from app.models import Base, Donor, Donation, EmailEngagement, EventParticipation
from app.scoring import score
from app.schemas import DonorDetailOut, DonorOut, MessageRequest, MessageResponse, RiskScoreOut
from app.settings import settings


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Donor Retention Predictor API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/donors", response_model=list[RiskScoreOut])
def list_donors(db: Session = Depends(get_db), limit: int = 200):
    donors = db.execute(select(Donor).order_by(Donor.id.asc()).limit(limit)).scalars().all()
    out: list[RiskScoreOut] = []
    for d in donors:
        row = donor_feature_row(db, d.id)
        risk, signals, band, _used_model = score(row)
        out.append(
            RiskScoreOut(
                donor=DonorOut(id=d.id, full_name=d.full_name, email=d.email),
                churn_risk=risk,
                risk_band=band,
                top_signals=signals,
            )
        )
    out.sort(key=lambda x: x.churn_risk, reverse=True)
    return out


@app.get("/donors/{donor_id}", response_model=DonorDetailOut)
def donor_detail(donor_id: int, db: Session = Depends(get_db)):
    donor = db.get(Donor, donor_id)
    if not donor:
        raise HTTPException(status_code=404, detail="Donor not found")

    row = donor_feature_row(db, donor_id)
    risk, signals, band, _used_model = score(row)

    last_donation_on = db.execute(select(Donation.donated_on).where(Donation.donor_id == donor_id).order_by(Donation.donated_on.desc()).limit(1)).scalar_one_or_none()
    lifetime_total = float(sum(x.amount_usd for x in donor.donations)) if donor.donations else 0.0

    as_of = dt.date.today()
    window_start = as_of - dt.timedelta(days=7 * 8)
    sent = sum(e.emails_sent for e in donor.email_engagement if e.week_start >= window_start)
    opens = sum(e.opens for e in donor.email_engagement if e.week_start >= window_start)
    open_rate = (float(opens) / float(sent)) if sent > 0 else None

    events_6m = sum(1 for ev in donor.events if ev.event_on >= (as_of - dt.timedelta(days=183)))

    return DonorDetailOut(
        donor=DonorOut(id=donor.id, full_name=donor.full_name, email=donor.email),
        churn_risk=risk,
        risk_band=band,
        top_signals=signals,
        last_donation_on=last_donation_on,
        lifetime_total_usd=lifetime_total,
        email_open_rate_8w=open_rate,
        events_last_6m=events_6m,
    )


@app.post("/messages", response_model=MessageResponse)
async def create_message(req: MessageRequest, db: Session = Depends(get_db)):
    donor = db.get(Donor, req.donor_id)
    if not donor:
        raise HTTPException(status_code=404, detail="Donor not found")

    last_donation_on = (
        db.execute(
            select(Donation.donated_on)
            .where(Donation.donor_id == donor.id)
            .order_by(Donation.donated_on.desc())
            .limit(1)
        ).scalar_one_or_none()
    )
    lifetime_total = float(sum(x.amount_usd for x in donor.donations)) if donor.donations else 0.0
    events_6m = sum(1 for ev in donor.events if ev.event_on >= (dt.date.today() - dt.timedelta(days=183)))

    subject, body, used_llm = await generate_message(
        donor_name=donor.full_name,
        last_donation_on=last_donation_on,
        lifetime_total_usd=lifetime_total,
        events_last_6m=events_6m,
        tone=req.tone,
        channel=req.channel,
    )

    return MessageResponse(donor_id=donor.id, subject=subject, body=body, used_llm=used_llm)

