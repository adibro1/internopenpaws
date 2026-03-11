from __future__ import annotations

import datetime as dt
import pathlib

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import select

from app.db import SessionLocal
from app.features import FEATURE_ORDER, donor_feature_row
from app.models import Donation, Donor


ARTIFACT_DIR = pathlib.Path(__file__).resolve().parents[1] / "artifacts"
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = ARTIFACT_DIR / "churn_model.joblib"


def label_churn(db, donor_id: int, as_of: dt.date) -> int:
    """
    Prototype label: churn=1 if no donation in last 120 days as_of.
    In production this comes from real retention outcomes.
    """
    last_donation = db.execute(
        select(Donation.donated_on).where(Donation.donor_id == donor_id).order_by(Donation.donated_on.desc()).limit(1)
    ).scalar_one_or_none()
    if not last_donation:
        return 1
    return 1 if (as_of - last_donation).days > 120 else 0


def main(seed: int = 42):
    db = SessionLocal()
    try:
        donor_ids = db.execute(select(Donor.id)).scalars().all()
        if not donor_ids:
            raise SystemExit("No donors found. Run seed first.")

        as_of = dt.date.today()
        X_rows: list[list[float]] = []
        y: list[int] = []

        for donor_id in donor_ids:
            row = donor_feature_row(db, donor_id, as_of=as_of)
            X_rows.append([row[k] for k in FEATURE_ORDER])
            y.append(label_churn(db, donor_id, as_of=as_of))

        X = np.array(X_rows, dtype=np.float64)
        y_arr = np.array(y, dtype=np.int64)

        X_train, X_test, y_train, y_test = train_test_split(X, y_arr, test_size=0.25, random_state=seed, stratify=y_arr)

        clf = Pipeline(
            steps=[
                ("scaler", StandardScaler()),
                ("lr", LogisticRegression(max_iter=200, random_state=seed)),
            ]
        )
        clf.fit(X_train, y_train)
        acc = float(clf.score(X_test, y_test))

        joblib.dump(clf, MODEL_PATH)
        print(f"Trained model saved to {MODEL_PATH}. Test accuracy={acc:.3f}")
    finally:
        db.close()


if __name__ == "__main__":
    main()

