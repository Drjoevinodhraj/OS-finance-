from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from typing import Any

try:
    from sqlalchemy import create_engine, Column, String, Float, Integer, Text, DateTime, JSON, UniqueConstraint
    from sqlalchemy.orm import sessionmaker, declarative_base
    _HAS_SQLALCHEMY = True
except ModuleNotFoundError:
    _HAS_SQLALCHEMY = False

Base: Any = None
Session: Any = None
engine: Any = None
_db_init_lock = threading.Lock()


class _AuditEventModel(Base):
    __tablename__ = "audit_events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(64), unique=True, nullable=False)
    event_type = Column(String(128), nullable=False, index=True)
    tenant_id = Column(String(64), nullable=False, index=True)
    workflow_id = Column(String(128), nullable=True, index=True)
    step_id = Column(String(128), nullable=True)
    user_id = Column(String(128), nullable=True)
    ip_address = Column(String(64), nullable=True)
    data = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)


class _TenantModel(Base):
    __tablename__ = "tenants"
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(256), nullable=False)
    plan = Column(String(64), default="basic")
    config = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class _ResultModel(Base):
    __tablename__ = "workflow_results"
    id = Column(Integer, primary_key=True, autoincrement=True)
    result_id = Column(String(64), unique=True, nullable=False, index=True)
    workflow_id = Column(String(128), nullable=False, index=True)
    tenant_id = Column(String(64), nullable=False, index=True)
    status = Column(String(32), nullable=False)
    data = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class _MLModelModel(Base):
    __tablename__ = "ml_models"
    id = Column(Integer, primary_key=True, autoincrement=True)
    model_id = Column(String(64), unique=True, nullable=False, index=True)
    model_type = Column(String(128), nullable=False)
    name = Column(String(128), nullable=False, index=True)
    tenant_id = Column(String(64), nullable=False, index=True)
    params = Column(Text, nullable=True)
    metadata_ = Column("metadata", Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (UniqueConstraint("name", "tenant_id", name="uq_model_name_tenant"),)


def init_db(db_url: str | None = None) -> bool:
    global Base, Session, engine
    if not _HAS_SQLALCHEMY:
        return False
    if engine is not None:
        return True
    with _db_init_lock:
        if engine is not None:
            return True
        db_url = db_url or os.environ.get("DATABASE_URL", "sqlite:///data/hedgefund.db")
        os.makedirs(os.path.dirname(db_url.replace("sqlite:///", "")) or ".", exist_ok=True)
        engine = create_engine(db_url, echo=False)
        Session = sessionmaker(bind=engine)
        Base = declarative_base()
        Base.metadata.create_all(engine)
    return True


def get_session():
    if Session is None:
        init_db()
    return Session()


class SQLiteStore:
    """Generic SQLite-backed key-value store with tenant isolation."""

    def __init__(self, db_url: str | None = None):
        self.db_url = db_url
        init_db(db_url)

    def save_json(self, table: str, record: dict[str, Any]) -> bool:
        session = get_session()
        try:
            if table == "audit":
                m = _AuditEventModel(
                    event_id=record["event_id"],
                    event_type=record["event_type"],
                    tenant_id=record["tenant_id"],
                    workflow_id=record.get("workflow_id"),
                    step_id=record.get("step_id"),
                    user_id=record.get("user_id"),
                    ip_address=record.get("ip_address"),
                    data=json.dumps(record.get("data", {})),
                    timestamp=record.get("timestamp", datetime.utcnow()),
                )
            elif table == "result":
                m = _ResultModel(
                    result_id=record["result_id"],
                    workflow_id=record["workflow_id"],
                    tenant_id=record["tenant_id"],
                    status=record["status"],
                    data=json.dumps(record.get("data", {})),
                )
            elif table == "ml_model":
                m = _MLModelModel(
                    model_id=record["model_id"],
                    model_type=record["model_type"],
                    name=record["name"],
                    tenant_id=record["tenant_id"],
                    params=json.dumps(record.get("params", {})),
                    metadata_=json.dumps(record.get("metadata", {})),
                )
            else:
                return False
            session.add(m)
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def query(
        self, table: str, filters: dict[str, Any] | None = None, limit: int = 100
    ) -> list[dict[str, Any]]:
        session = get_session()
        try:
            if table == "audit":
                q = session.query(_AuditEventModel)
            elif table == "result":
                q = session.query(_ResultModel)
            elif table == "tenant":
                q = session.query(_TenantModel)
            elif table == "ml_model":
                q = session.query(_MLModelModel)
            else:
                return []
            if filters:
                for key, value in filters.items():
                    col = getattr(q.entity, key, None)
                    if col is not None:
                        q = q.filter(col == value)
            rows = q.order_by(q.entity.id.desc()).limit(limit).all()
            return [{c.name: getattr(r, c.name) for c in r.__table__.columns} for r in rows]
        finally:
            session.close()

    def delete(self, table: str, filters: dict[str, Any]) -> int:
        session = get_session()
        try:
            if table == "audit":
                q = session.query(_AuditEventModel)
            elif table == "result":
                q = session.query(_ResultModel)
            elif table == "tenant":
                q = session.query(_TenantModel)
            else:
                return 0
            for key, value in filters.items():
                col = getattr(q.entity, key, None)
                if col is not None:
                    q = q.filter(col == value)
            count = q.count()
            q.delete()
            session.commit()
            return count
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
