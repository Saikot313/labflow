import os
import random
from datetime import datetime, timedelta, timezone

from . import models, schemas
from .auth import hash_password
from .database import SessionLocal
from .service import record_result

PASSWORD = os.getenv("SEED_PASSWORD", "labflow-demo")

USERS = [("admin", "admin"), ("tech1", "technician"), ("doctor1", "doctor")]

BASELINES = {
    "HGB": (14.0, "g/dL", 1.2),
    "WBC": (7.0, "10^3/uL", 1.5),
    "PLT": (250.0, "10^3/uL", 40.0),
    "GLU": (88.0, "mg/dL", 9.0),
    "CREA": (0.9, "mg/dL", 0.15),
}

COUNTERS = ["LAB-1", "LAB-2", "BLOOD-1"]


def seed_users(db):
    for name, role in USERS:
        db.add(models.User(username=name, password_hash=hash_password(PASSWORD), role=role))
    db.commit()


def seed_results(db, rng):
    now = datetime.now(timezone.utc)
    for n in range(1, 9):
        patient = f"PT-{1000 + n}"
        for code, (base, unit, spread) in BASELINES.items():
            if rng.random() < 0.35:
                continue
            personal = base + rng.uniform(-spread, spread)
            for visit in range(4):
                value = round(max(personal + rng.gauss(0, spread * 0.4), 0.1), 2)
                if rng.random() < 0.08:
                    value = round(value * rng.choice([0.55, 1.6]), 2)
                row = record_result(
                    db,
                    schemas.LabResultIn(
                        patient_code=patient, test_code=code, value=value, unit=unit
                    ),
                )
                row.created_at = now - timedelta(
                    hours=(3 - visit) * 6, minutes=rng.randint(0, 120)
                )
        db.commit()


def seed_queue(db, rng):
    now = datetime.now(timezone.utc)
    start = now - timedelta(minutes=150)
    for counter in COUNTERS:
        for i in range(25):
            created = start + timedelta(minutes=i * 6)
            token = models.QueueToken(counter=counter, token_no=i + 1, created_at=created)
            if i < 20:
                token.called_at = created + timedelta(minutes=rng.uniform(2, 12))
                token.done_at = token.called_at + timedelta(minutes=rng.uniform(3, 8))
                token.status = "DONE"
            elif i == 20:
                token.called_at = now - timedelta(minutes=2)
                token.status = "CALLED"
            else:
                token.status = "WAITING"
            db.add(token)
    db.commit()


def main():
    rng = random.Random(7)
    db = SessionLocal()
    try:
        if db.query(models.User).count() == 0:
            seed_users(db)
            print(f"Users created: admin, tech1, doctor1 (password: {PASSWORD})")
        if db.query(models.LabResult).count() == 0:
            seed_results(db, rng)
            print("Lab results created")
        if db.query(models.QueueToken).count() == 0:
            seed_queue(db, rng)
            print("Queue tokens created")
    finally:
        db.close()


if __name__ == "__main__":
    main()