from __future__ import annotations

import datetime as dt
import random

from sqlalchemy import delete

from app.db import SessionLocal, engine
from app.models import Base, Donation, Donor, EmailEngagement, EventParticipation


def _rand_name(i: int) -> str:
    first = ["Ava", "Noah", "Mia", "Liam", "Sofia", "Ethan", "Isha", "Arjun", "Zara", "Kai"]
    last = ["Patel", "Singh", "Garcia", "Nguyen", "Khan", "Kim", "Brown", "Wilson", "Martinez", "Sharma"]
    return f"{random.choice(first)} {random.choice(last)}"


def main(n_donors: int = 120, seed: int = 7):
    random.seed(seed)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # wipe
        db.execute(delete(EventParticipation))
        db.execute(delete(EmailEngagement))
        db.execute(delete(Donation))
        db.execute(delete(Donor))
        db.commit()

        today = dt.date.today()

        donors: list[Donor] = []
        for i in range(n_donors):
            d = Donor(full_name=_rand_name(i), email=f"donor{i}@example.org")
            db.add(d)
            donors.append(d)
        db.commit()

        for d in donors:
            # Hidden-ish churn behavior: some donors drift away
            churny = random.random() < 0.28
            generous = random.random() < 0.22
            active_event = random.random() < 0.35

            base_amount = 15 if not generous else random.choice([25, 35, 50])
            months = random.randint(6, 24)

            last_donation_months_ago = random.randint(0, 2) if not churny else random.randint(3, 10)
            last_on = today - dt.timedelta(days=30 * last_donation_months_ago)

            # monthly donations up to last_on
            for m in range(months):
                donated_on = today - dt.timedelta(days=30 * (months - m))
                if donated_on > last_on:
                    continue
                if churny and random.random() < 0.12:
                    continue
                amount = base_amount + random.choice([0, 0, 5, 10])
                db.add(Donation(donor_id=d.id, donated_on=donated_on, amount_usd=float(amount), is_recurring=True))

            # Email engagement weekly for 12 weeks
            for w in range(12):
                week_start = today - dt.timedelta(days=7 * w)
                sent = random.randint(1, 3)
                if churny and w < 8:
                    # recently stopped engaging
                    opens = 0 if random.random() < 0.8 else 1
                    clicks = 0 if opens == 0 else (1 if random.random() < 0.2 else 0)
                else:
                    opens = sum(1 for _ in range(sent) if random.random() < (0.42 if not churny else 0.25))
                    clicks = sum(1 for _ in range(sent) if random.random() < (0.12 if not churny else 0.05))
                db.add(
                    EmailEngagement(
                        donor_id=d.id,
                        week_start=week_start,
                        emails_sent=sent,
                        opens=opens,
                        clicks=clicks,
                    )
                )

            # Events in last 6 months
            if active_event and not churny:
                for _ in range(random.randint(1, 3)):
                    event_on = today - dt.timedelta(days=random.randint(5, 170))
                    db.add(
                        EventParticipation(
                            donor_id=d.id,
                            event_on=event_on,
                            event_type=random.choice(["webinar", "townhall", "volunteer"]),
                        )
                    )
            elif (not active_event) and (random.random() < 0.12):
                # occasional one-off event
                event_on = today - dt.timedelta(days=random.randint(30, 170))
                db.add(EventParticipation(donor_id=d.id, event_on=event_on, event_type="webinar"))

        db.commit()
        print(f"Seeded {n_donors} donors.")
    finally:
        db.close()


if __name__ == "__main__":
    main()

