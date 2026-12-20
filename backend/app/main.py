from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.orm import Session

from . import models, schemas, service
from .auth import (
    check_password,
    create_token,
    current_user,
    hash_password,
    require_roles,
)
from .database import get_db
from .estimator import estimate_wait
from .validation import DELTA_LIMITS, REFERENCE

app = FastAPI(title="LabFlow API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

signed_in = Depends(current_user)
staff = Depends(require_roles("technician", "admin"))
admin_only = Depends(require_roles("admin"))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/tests")
def list_tests():
    return [
        {
            "code": k,
            "name": v[0],
            "unit": v[1],
            "low": v[2],
            "high": v[3],
            "critical_low": v[4],
            "critical_high": v[5],
            "delta_limit": DELTA_LIMITS.get(k),
        }
        for k, v in REFERENCE.items()
    ]


@app.post("/auth/login", response_model=schemas.LoginOut)
def login(payload: schemas.LoginIn, db: Session = Depends(get_db)):
    name = payload.username.strip().lower()
    user = db.query(models.User).filter(models.User.username == name).first()
    if user is None or not check_password(payload.password, user.password_hash):
        raise HTTPException(401, "Wrong username or password")
    return schemas.LoginOut(
        access_token=create_token(user),
        user=schemas.UserOut.model_validate(user),
    )


@app.get("/auth/me", response_model=schemas.UserOut)
def me(user: models.User = Depends(current_user)):
    return user


@app.post(
    "/auth/users",
    response_model=schemas.UserOut,
    status_code=201,
    dependencies=[admin_only],
)
def create_user(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    taken = db.query(models.User).filter(models.User.username == payload.username).first()
    if taken:
        raise HTTPException(409, "Username already taken")
    user = models.User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post(
    "/lab-results",
    response_model=schemas.LabResultOut,
    status_code=201,
    dependencies=[staff],
)
def create_result(payload: schemas.LabResultIn, db: Session = Depends(get_db)):
    return service.record_result(db, payload)


@app.get(
    "/lab-results",
    response_model=list[schemas.LabResultOut],
    dependencies=[signed_in],
)
def list_results(
    flag: str | None = None,
    patient_code: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(models.LabResult)
    if flag:
        q = q.filter(models.LabResult.flag == flag.upper())
    if patient_code:
        q = q.filter(models.LabResult.patient_code == patient_code)
    return q.order_by(models.LabResult.id.desc()).offset(offset).limit(limit).all()


@app.get(
    "/lab-results/{result_id}",
    response_model=schemas.LabResultOut,
    dependencies=[signed_in],
)
def get_result(result_id: int, db: Session = Depends(get_db)):
    row = db.get(models.LabResult, result_id)
    if not row:
        raise HTTPException(404, "Result not found")
    return row


@app.get(
    "/patients/{patient_code}/trend",
    response_model=list[schemas.LabResultOut],
    dependencies=[signed_in],
)
def patient_trend(
    patient_code: str,
    test_code: str,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(models.LabResult)
        .filter(
            models.LabResult.patient_code == patient_code,
            models.LabResult.test_code == test_code.upper(),
        )
        .order_by(models.LabResult.id.desc())
        .limit(limit)
        .all()
    )
    return list(reversed(rows))


@app.post(
    "/queue/tokens",
    response_model=schemas.TokenOut,
    status_code=201,
    dependencies=[staff],
)
def issue_token(payload: schemas.TokenIn, db: Session = Depends(get_db)):
    today = datetime.now(timezone.utc).date()
    last = (
        db.query(func.max(models.QueueToken.token_no))
        .filter(
            models.QueueToken.counter == payload.counter,
            func.date(models.QueueToken.created_at) == today,
        )
        .scalar()
    )
    token = models.QueueToken(counter=payload.counter, token_no=(last or 0) + 1)
    db.add(token)
    db.commit()
    db.refresh(token)
    return token


@app.get(
    "/queue/tokens",
    response_model=list[schemas.TokenOut],
    dependencies=[signed_in],
)
def list_tokens(
    counter: str | None = None,
    status: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(models.QueueToken)
    if counter:
        q = q.filter(models.QueueToken.counter == counter)
    if status:
        q = q.filter(models.QueueToken.status == status.upper())
    return q.order_by(models.QueueToken.id.desc()).limit(limit).all()


@app.post(
    "/queue/tokens/{token_id}/call",
    response_model=schemas.TokenOut,
    dependencies=[staff],
)
def call_token(token_id: int, db: Session = Depends(get_db)):
    token = db.get(models.QueueToken, token_id)
    if not token:
        raise HTTPException(404, "Token not found")
    if token.status != "WAITING":
        raise HTTPException(409, f"Token is already {token.status}")
    token.status = "CALLED"
    token.called_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(token)
    return token


@app.post(
    "/queue/tokens/{token_id}/complete",
    response_model=schemas.TokenOut,
    dependencies=[staff],
)
def complete_token(token_id: int, db: Session = Depends(get_db)):
    token = db.get(models.QueueToken, token_id)
    if not token:
        raise HTTPException(404, "Token not found")
    if token.status != "CALLED":
        raise HTTPException(409, "Token must be CALLED before completing")
    token.status = "DONE"
    token.done_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(token)
    return token


@app.get(
    "/analytics/queue",
    response_model=list[schemas.QueueStats],
    dependencies=[signed_in],
)
def queue_stats(db: Session = Depends(get_db)):
    T = models.QueueToken
    today = datetime.now(timezone.utc).date()
    counters = [c for (c,) in db.query(T.counter).distinct().all()]
    out = []
    for c in counters:
        base = db.query(T).filter(T.counter == c, func.date(T.created_at) == today)
        waiting = base.filter(T.status == "WAITING").count()
        served = base.filter(T.status == "DONE").count()
        avg_wait = (
            db.query(func.avg(func.extract("epoch", T.called_at - T.created_at)))
            .filter(T.counter == c, T.called_at.isnot(None))
            .scalar()
        )
        avg_service = (
            db.query(func.avg(func.extract("epoch", T.done_at - T.called_at)))
            .filter(T.counter == c, T.done_at.isnot(None))
            .scalar()
        )
        out.append(
            schemas.QueueStats(
                counter=c,
                waiting=waiting,
                served_today=served,
                avg_wait_seconds=float(avg_wait) if avg_wait is not None else None,
                avg_service_seconds=float(avg_service) if avg_service is not None else None,
            )
        )
    return out


@app.get(
    "/queue/estimate",
    response_model=schemas.WaitEstimate,
    dependencies=[signed_in],
)
def wait_estimate(counter: str, db: Session = Depends(get_db)):
    T = models.QueueToken
    recent = (
        db.query(T)
        .filter(
            T.counter == counter,
            T.status == "DONE",
            T.called_at.isnot(None),
            T.done_at.isnot(None),
        )
        .order_by(T.id.desc())
        .limit(30)
        .all()
    )
    durations = [(t.done_at - t.called_at).total_seconds() for t in reversed(recent)]
    waiting = db.query(T).filter(T.counter == counter, T.status == "WAITING").count()
    at_counter = (
        db.query(T)
        .filter(T.counter == counter, T.status == "CALLED")
        .order_by(T.called_at.asc())
        .first()
    )
    elapsed = None
    if at_counter is not None and at_counter.called_at is not None:
        elapsed = (datetime.now(timezone.utc) - at_counter.called_at).total_seconds()

    avg, wait = estimate_wait(durations, waiting, elapsed)
    return schemas.WaitEstimate(
        counter=counter,
        waiting=waiting,
        sample_size=len(durations),
        avg_service_seconds=avg,
        estimated_wait_seconds=wait,
    )