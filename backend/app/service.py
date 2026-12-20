from sqlalchemy.orm import Session

from . import models, schemas
from .validation import delta_check, evaluate


def record_result(db: Session, payload: schemas.LabResultIn) -> models.LabResult:
    flag, issues = evaluate(payload.test_code, payload.value, payload.unit)
    delta = None

    if flag != "REVIEW":
        previous = (
            db.query(models.LabResult)
            .filter(
                models.LabResult.patient_code == payload.patient_code,
                models.LabResult.test_code == payload.test_code,
                models.LabResult.flag != "REVIEW",
            )
            .order_by(models.LabResult.id.desc())
            .first()
        )
        if previous is not None:
            delta, note = delta_check(payload.test_code, previous.value, payload.value)
            if note:
                issues.append(note)
                if flag == "NORMAL":
                    flag = "REVIEW"

    row = models.LabResult(
        **payload.model_dump(), flag=flag, issues=issues, delta_percent=delta
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row