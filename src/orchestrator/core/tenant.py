from __future__ import annotations

import copy
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable

from src.orchestrator.core.exceptions import OrchestratorException


class TenantError(OrchestratorException):
    pass


@dataclass
class Tenant:
    tenant_id: str
    name: str
    plan: str = "free"
    features: list[str] = field(default_factory=lambda: ["basic"])
    config: dict[str, Any] = field(default_factory=dict)
    max_workflows: int = 10
    max_concurrent: int = 2
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    active: bool = True


class TenantProvider:
    _instance: TenantProvider | None = None
    _lock = threading.Lock()

    def __init__(self):
        self._tenants: dict[str, Tenant] = {
            "default": Tenant(
                tenant_id="default",
                name="Default Tenant",
                plan="enterprise",
                features=["basic", "finance", "quant", "ml", "compliance", "api-gateway"],
                max_workflows=100,
                max_concurrent=20,
            ),
        }
        self._tenant_workflows: dict[str, set[str]] = {}

    @classmethod
    def get_instance(cls) -> TenantProvider:
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = TenantProvider()
        return cls._instance

    def register_tenant(self, tenant: Tenant) -> Tenant:
        if tenant.tenant_id in self._tenants:
            raise TenantError(f"Tenant '{tenant.tenant_id}' already exists")
        self._tenants[tenant.tenant_id] = tenant
        return tenant

    def get_tenant(self, tenant_id: str) -> Tenant | None:
        return copy.deepcopy(self._tenants.get(tenant_id))

    def list_tenants(self) -> list[Tenant]:
        return [copy.deepcopy(t) for t in self._tenants.values()]

    def update_tenant(self, tenant_id: str, **updates) -> Tenant:
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            raise TenantError(f"Unknown tenant: '{tenant_id}'")
        for k, v in updates.items():
            if hasattr(tenant, k):
                setattr(tenant, k, v)
        return copy.deepcopy(tenant)

    def delete_tenant(self, tenant_id: str) -> None:
        if tenant_id == "default":
            raise TenantError("Cannot delete default tenant")
        self._tenants.pop(tenant_id, None)

    def has_feature(self, tenant_id: str, feature: str) -> bool:
        tenant = self._tenants.get(tenant_id)
        if not tenant or not tenant.active:
            return False
        return feature in tenant.features

    def check_limits(self, tenant_id: str) -> None:
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            raise TenantError(f"Unknown tenant: '{tenant_id}'")
        if not tenant.active:
            raise TenantError(f"Tenant '{tenant_id}' is deactivated")
        wf_count = len(self._tenant_workflows.get(tenant_id, set()))
        if wf_count >= tenant.max_workflows:
            raise TenantError(f"Tenant '{tenant_id}' exceeded max workflows ({tenant.max_workflows})")

    def register_workflow(self, tenant_id: str, workflow_id: str) -> None:
        if tenant_id not in self._tenant_workflows:
            self._tenant_workflows[tenant_id] = set()
        self._tenant_workflows[tenant_id].add(workflow_id)

    def unregister_workflow(self, tenant_id: str, workflow_id: str) -> None:
        ws = self._tenant_workflows.get(tenant_id)
        if ws:
            ws.discard(workflow_id)

    def get_tenant_for_workflow(self, workflow_id: str) -> str | None:
        for tid, wf_ids in self._tenant_workflows.items():
            if workflow_id in wf_ids:
                return tid
        return None


class TenantAwareStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._stores: dict[str, dict[str, Any]] = {}

    def put(self, tenant_id: str, key: str, value: Any) -> None:
        with self._lock:
            if tenant_id not in self._stores:
                self._stores[tenant_id] = {}
            self._stores[tenant_id][key] = value

    def get(self, tenant_id: str, key: str, default: Any = None) -> Any:
        return self._stores.get(tenant_id, {}).get(key, default)

    def delete(self, tenant_id: str, key: str) -> None:
        store = self._stores.get(tenant_id)
        if store:
            store.pop(key, None)

    def list(self, tenant_id: str) -> list[str]:
        return list(self._stores.get(tenant_id, {}).keys())

    def clear_tenant(self, tenant_id: str) -> None:
        self._stores.pop(tenant_id, None)


def require_tenant(
    features: list[str] | None = None,
) -> Callable:
    def decorator(fn: Callable) -> Callable:
        def wrapper(data: dict[str, Any], *args, **kwargs):
            tenant_id = data.get("tenant_id", "default")
            provider = TenantProvider.get_instance()
            if features:
                for feat in features:
                    if not provider.has_feature(tenant_id, feat):
                        raise TenantError(
                            f"Tenant '{tenant_id}' lacks required feature '{feat}'"
                        )
            provider.check_limits(tenant_id)
            result = fn(data, *args, **kwargs)
            if isinstance(result, dict):
                result.setdefault("_tenant_id", tenant_id)
            return result
        return wrapper
    return decorator
