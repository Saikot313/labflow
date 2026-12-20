from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, Integer, String, JSON
from .database import Base


def now():
    return datetime.now(timezone.utc)


class LabResult(Base):
    __tablename__ = "lab_results"

    id = Column(Integer, primary_key=True, index=True)
    patient_code = Column(String(32), index=True, nullable=False)
    test_code = Column(String(16), index=True, nullable=False)
    value = Column(Float, nullable=False)
    unit = Column(String(16), nullable=False)
    flag = Column(String(16), nullable=False)  
    issues = Column(JSON, nullable=False, default=list)
    delta_percent = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=now)


class QueueToken(Base):
    __tablename__ = "queue_tokens"

    id = Column(Integer, primary_key=True, index=True)
    counter = Column(String(16), index=True, nullable=False)
    token_no = Column(Integer, nullable=False)
    status = Column(String(16), default="WAITING", index=True)  
    created_at = Column(DateTime(timezone=True), default=now)
    called_at = Column(DateTime(timezone=True), nullable=True)
    done_at = Column(DateTime(timezone=True), nullable=True)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(100), nullable=False)
    role = Column(String(16), nullable=False)
    created_at = Column(DateTime(timezone=True), default=now)