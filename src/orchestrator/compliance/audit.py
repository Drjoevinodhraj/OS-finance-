from __future__ import annotations

import json
import os
import threading
from collections import defaultdict
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from typing import Any


@dataclass
class AuditEvent:
    event_id: str
    event_type: str
    tenant_id: str
    workflow_id: str | None
    step_id: str | None
    user_id: str | None
    data: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    ip_address: str | None = None


class AuditTrail:
    _instance: AuditTrail | None = None
    _lock = threading.Lock()

    def __init__(self, max_events: int = 100000):
        self._events: list[AuditEvent] = []
        self._max_events = max_events
        self._event_lock = threading.Lock()
        self._index: dict[str, list[int]] = defaultdict(list)

    @classmethod
    def get_instance(cls) -> AuditTrail:
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = AuditTrail()
        return cls._instance

    def record(
        self,
        event_type: str,
        tenant_id: str = "default",
        workflow_id: str | None = None,
        step_id: str | None = None,
        user_id: str | None = None,
        data: dict | None = None,
        ip_address: str | None = None,
    ) -> AuditEvent:
        event_id = f"evt-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{len(self._events)}"
        event = AuditEvent(
            event_id=event_id,
            event_type=event_type,
            tenant_id=tenant_id,
            workflow_id=workflow_id,
            step_id=step_id,
            user_id=user_id,
            data=data or {},
            ip_address=ip_address,
        )
        with self._event_lock:
            idx = len(self._events)
            self._events.append(event)
            self._index[f"_t:{tenant_id}"].append(idx)
            if event_type:
                self._index[f"_e:{event_type}"].append(idx)
            if workflow_id:
                self._index[f"_w:{workflow_id}"].append(idx)
            if len(self._events) > self._max_events:
                self._events.pop(0)
                for k in list(self._index.keys()):
                    self._index[k] = [i - 1 for i in self._index[k] if i > 0]
        return event

    def query(
        self,
        tenant_id: str | None = None,
        event_type: str | None = None,
        workflow_id: str | None = None,
        limit: int = 100,
    ) -> list[AuditEvent]:
        candidates = set(range(len(self._events)))
        if tenant_id:
            candidates &= set(self._index.get(f"_t:{tenant_id}", []))
        if event_type:
            candidates &= set(self._index.get(f"_e:{event_type}", []))
        if workflow_id:
            candidates &= set(self._index.get(f"_w:{workflow_id}", []))
        sorted_indices = sorted(candidates, reverse=True)[:limit]
        return [self._events[i] for i in sorted_indices]

    def export_json(self, filepath: str, tenant_id: str | None = None) -> int:
        events = self.query(tenant_id=tenant_id, limit=self._max_events) if tenant_id else self._events
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
        with open(filepath, "w") as f:
            json.dump([asdict(e) for e in events], f, indent=2, default=str)
        return len(events)

    def clear(self, tenant_id: str | None = None) -> int:
        with self._event_lock:
            if tenant_id:
                indices = self._index.get(f"_t:{tenant_id}", [])
                remaining = [e for i, e in enumerate(self._events) if i not in indices]
                count = len(indices)
                self._events = remaining
                self._rebuild_index()
                return count
            count = len(self._events)
            self._events.clear()
            self._index.clear()
            return count

    def _rebuild_index(self) -> None:
        self._index.clear()
        for i, e in enumerate(self._events):
            self._index[f"_t:{e.tenant_id}"].append(i)
            if e.event_type:
                self._index[f"_e:{e.event_type}"].append(i)
            if e.workflow_id:
                self._index[f"_w:{e.workflow_id}"].append(i)


class ComplianceReport:
    def __init__(self, audit_trail: AuditTrail | None = None):
        self.audit = audit_trail or AuditTrail.get_instance()

    def generate_summary(self, tenant_id: str, start_date: str | None = None, end_date: str | None = None) -> dict[str, Any]:
        events = self.audit.query(tenant_id=tenant_id, limit=10000)
        if start_date:
            events = [e for e in events if e.timestamp >= start_date]
        if end_date:
            events = [e for e in events if e.timestamp <= end_date]

        by_type: dict[str, int] = defaultdict(int)
        by_hour: dict[str, int] = defaultdict(int)
        workflow_ids: set[str] = set()

        for e in events:
            by_type[e.event_type] += 1
            hour_key = e.timestamp[:13]
            by_hour[hour_key] += 1
            if e.workflow_id:
                workflow_ids.add(e.workflow_id)

        return {
            "tenant_id": tenant_id,
            "period": f"{start_date or 'all'} to {end_date or 'all'}",
            "total_events": len(events),
            "unique_workflows": len(workflow_ids),
            "events_by_type": dict(by_type),
            "events_by_hour": dict(sorted(by_hour.items())),
            "generated_at": datetime.utcnow().isoformat(),
        }

    def generate_workflow_report(self, workflow_id: str) -> dict[str, Any]:
        events = self.audit.query(workflow_id=workflow_id, limit=5000)
        by_step: dict[str, list[AuditEvent]] = defaultdict(list)
        for e in events:
            if e.step_id:
                by_step[e.step_id].append(e)

        return {
            "workflow_id": workflow_id,
            "total_events": len(events),
            "steps_with_events": {
                step_id: {
                    "count": len(evts),
                    "types": list({e.event_type for e in evts}),
                    "first": evts[0].timestamp if evts else None,
                    "last": evts[-1].timestamp if evts else None,
                }
                for step_id, evts in by_step.items()
            },
            "generated_at": datetime.utcnow().isoformat(),
        }


class DataRetentionPolicy:
    def __init__(self, audit_trail: AuditTrail | None = None):
        self.audit = audit_trail or AuditTrail.get_instance()
        self._policies: dict[str, int] = {}

    def set_policy(self, tenant_id: str, retention_days: int) -> None:
        self._policies[tenant_id] = retention_days

    def get_policy(self, tenant_id: str) -> int:
        return self._policies.get(tenant_id, 365)

    def enforce(self) -> dict[str, int]:
        now = datetime.utcnow()
        total_purged = 0
        results = {}
        for tenant_id, days in self._policies.items():
            cutoff = (now - timedelta(days=days)).isoformat()
            events = self.audit.query(tenant_id=tenant_id, limit=100000)
            indices_to_remove = [i for i, e in enumerate(self.audit._events) if e.tenant_id == tenant_id and e.timestamp < cutoff]
            count = len(indices_to_remove)
            if count > 0:
                keep = [e for i, e in enumerate(self.audit._events) if i not in indices_to_remove]
                self.audit._events = keep
                self.audit._rebuild_index()
            results[tenant_id] = count
            total_purged += count
        results["_total_purged"] = total_purged
        return results
