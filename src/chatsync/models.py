"""Typed domain models and errors for the ChatSync lifecycle."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import re
from typing import Any, Iterable


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ChatSyncError(Exception):
    """Base class for errors that callers may safely present to users."""


class ValidationError(ChatSyncError):
    """Input or lifecycle validation failed."""


class PathSafetyError(ValidationError):
    """A filesystem path violates an endpoint safety rule."""


class ManifestError(ValidationError):
    """A directory cannot be represented as a safe manifest."""


class PlanningError(ValidationError):
    """Manifest inputs cannot produce a valid synchronization plan."""


class StoreError(ChatSyncError):
    """Persistent lifecycle state could not be read or written."""


class ConflictError(StoreError):
    """A durable object conflicts with an existing object."""


class NotFoundError(StoreError):
    """A requested durable object does not exist."""


class StateError(ChatSyncError):
    """A lifecycle transition is not valid from the current state."""


class ExecutionError(ChatSyncError):
    """Execution stopped after zero or more actions completed."""

    def __init__(
        self,
        message: str,
        *,
        copy_count: int = 0,
        update_count: int = 0,
        delete_count: int = 0,
    ) -> None:
        super().__init__(message)
        self.copy_count = copy_count
        self.update_count = update_count
        self.delete_count = delete_count


class StalePlanError(ExecutionError):
    """An endpoint changed after its plan was reviewed."""


class ActionKind(str, Enum):
    COPY = "copy"
    UPDATE = "update"
    DELETE = "delete"


class RunStatus(str, Enum):
    PLANNED = "planned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    VERIFIED = "verified"
    VERIFICATION_FAILED = "verification_failed"


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""

    return datetime.now(timezone.utc)


def datetime_to_text(value: datetime | None) -> str | None:
    if value is None:
        return None
    _require_aware_datetime(value, "timestamp")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def datetime_from_text(value: str | None) -> datetime | None:
    if value is None:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    _require_aware_datetime(parsed, "timestamp")
    return parsed.astimezone(timezone.utc)


def _require_aware_datetime(value: datetime, field_name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValidationError(f"{field_name} must be timezone-aware")


def _as_tuple(values: Iterable[Any]) -> tuple[Any, ...]:
    return values if isinstance(values, tuple) else tuple(values)


@dataclass(frozen=True)
class Endpoint:
    name: str
    root: str
    created_at: datetime

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValidationError("endpoint name must not be empty")
        if not self.root:
            raise ValidationError("endpoint root must not be empty")
        _require_aware_datetime(self.created_at, "created_at")

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "root": self.root,
            "created_at": datetime_to_text(self.created_at),
        }


@dataclass(frozen=True, order=True)
class ManifestEntry:
    path: str
    size: int
    sha256: str

    def __post_init__(self) -> None:
        if not self.path:
            raise ValidationError("manifest path must not be empty")
        if self.size < 0:
            raise ValidationError("manifest size must not be negative")
        if not _SHA256_RE.fullmatch(self.sha256):
            raise ValidationError("manifest sha256 must be 64 lowercase hex characters")

    def to_dict(self) -> dict[str, Any]:
        return {"path": self.path, "size": self.size, "sha256": self.sha256}


@dataclass(frozen=True)
class SyncAction:
    kind: ActionKind
    path: str
    source: ManifestEntry | None = None
    target: ManifestEntry | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ActionKind):
            object.__setattr__(self, "kind", ActionKind(self.kind))
        if not self.path:
            raise ValidationError("action path must not be empty")
        if self.source is not None and self.source.path != self.path:
            raise ValidationError("source metadata path does not match action path")
        if self.target is not None and self.target.path != self.path:
            raise ValidationError("target metadata path does not match action path")
        if self.kind is ActionKind.COPY and not (
            self.source is not None and self.target is None
        ):
            raise ValidationError("copy actions require only source metadata")
        if self.kind is ActionKind.UPDATE and not (
            self.source is not None and self.target is not None
        ):
            raise ValidationError("update actions require source and target metadata")
        if self.kind is ActionKind.DELETE and not (
            self.source is None and self.target is not None
        ):
            raise ValidationError("delete actions require only target metadata")

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "path": self.path,
            "source": self.source.to_dict() if self.source else None,
            "target": self.target.to_dict() if self.target else None,
        }


@dataclass(frozen=True)
class SyncPlan:
    id: str
    source_endpoint: str
    target_endpoint: str
    delete: bool
    source_manifest: tuple[ManifestEntry, ...]
    target_manifest: tuple[ManifestEntry, ...]
    actions: tuple[SyncAction, ...]
    expected_manifest: tuple[ManifestEntry, ...]
    created_at: datetime

    def __post_init__(self) -> None:
        for field_name in (
            "source_manifest",
            "target_manifest",
            "actions",
            "expected_manifest",
        ):
            object.__setattr__(self, field_name, _as_tuple(getattr(self, field_name)))
        if not self.id:
            raise ValidationError("plan id must not be empty")
        if self.source_endpoint == self.target_endpoint:
            raise ValidationError("source and target endpoints must differ")
        _require_aware_datetime(self.created_at, "created_at")
        for field_name in ("source_manifest", "target_manifest", "expected_manifest"):
            items = getattr(self, field_name)
            paths = [item.path for item in items]
            if paths != sorted(paths) or len(paths) != len(set(paths)):
                raise ValidationError(f"{field_name} must be sorted with unique paths")
        action_paths = [action.path for action in self.actions]
        if action_paths != sorted(action_paths) or len(action_paths) != len(
            set(action_paths)
        ):
            raise ValidationError("actions must be sorted with unique paths")

    @property
    def counts(self) -> dict[str, int]:
        return {
            kind.value: sum(action.kind is kind for action in self.actions)
            for kind in ActionKind
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source_endpoint": self.source_endpoint,
            "target_endpoint": self.target_endpoint,
            "delete": self.delete,
            "counts": self.counts,
            "actions": [action.to_dict() for action in self.actions],
            "source_manifest": [item.to_dict() for item in self.source_manifest],
            "target_manifest": [item.to_dict() for item in self.target_manifest],
            "expected_manifest": [item.to_dict() for item in self.expected_manifest],
            "created_at": datetime_to_text(self.created_at),
        }


@dataclass(frozen=True)
class SyncRun:
    id: str
    plan_id: str
    status: RunStatus
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    copy_count: int = 0
    update_count: int = 0
    delete_count: int = 0
    error: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, RunStatus):
            object.__setattr__(self, "status", RunStatus(self.status))
        if not self.id or not self.plan_id:
            raise ValidationError("run id and plan id must not be empty")
        _require_aware_datetime(self.created_at, "created_at")
        if self.started_at is not None:
            _require_aware_datetime(self.started_at, "started_at")
        if self.finished_at is not None:
            _require_aware_datetime(self.finished_at, "finished_at")
        if min(self.copy_count, self.update_count, self.delete_count) < 0:
            raise ValidationError("run counts must not be negative")

    @property
    def counts(self) -> dict[str, int]:
        return {
            "copy": self.copy_count,
            "update": self.update_count,
            "delete": self.delete_count,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "plan_id": self.plan_id,
            "status": self.status.value,
            "created_at": datetime_to_text(self.created_at),
            "started_at": datetime_to_text(self.started_at),
            "finished_at": datetime_to_text(self.finished_at),
            "counts": self.counts,
            "error": self.error,
        }


@dataclass(frozen=True)
class VerificationReport:
    id: str
    run_id: str
    verified: bool
    expected_count: int
    actual_count: int
    missing_paths: tuple[str, ...]
    mismatched_paths: tuple[str, ...]
    unexpected_paths: tuple[str, ...]
    created_at: datetime

    def __post_init__(self) -> None:
        for field_name in (
            "missing_paths",
            "mismatched_paths",
            "unexpected_paths",
        ):
            values = _as_tuple(getattr(self, field_name))
            object.__setattr__(self, field_name, values)
            if list(values) != sorted(values) or len(values) != len(set(values)):
                raise ValidationError(f"{field_name} must be sorted and unique")
        if not self.id or not self.run_id:
            raise ValidationError("verification id and run id must not be empty")
        if min(self.expected_count, self.actual_count) < 0:
            raise ValidationError("verification counts must not be negative")
        _require_aware_datetime(self.created_at, "created_at")
        calculated = not (
            self.missing_paths or self.mismatched_paths or self.unexpected_paths
        )
        if self.verified is not calculated:
            raise ValidationError("verified flag does not match verification differences")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "run_id": self.run_id,
            "verified": self.verified,
            "expected_count": self.expected_count,
            "actual_count": self.actual_count,
            "missing_paths": list(self.missing_paths),
            "mismatched_paths": list(self.mismatched_paths),
            "unexpected_paths": list(self.unexpected_paths),
            "created_at": datetime_to_text(self.created_at),
        }


__all__ = [
    "ActionKind",
    "ChatSyncError",
    "ConflictError",
    "Endpoint",
    "ExecutionError",
    "ManifestEntry",
    "ManifestError",
    "NotFoundError",
    "PathSafetyError",
    "PlanningError",
    "RunStatus",
    "StateError",
    "StalePlanError",
    "StoreError",
    "SyncAction",
    "SyncPlan",
    "SyncRun",
    "ValidationError",
    "VerificationReport",
    "datetime_from_text",
    "datetime_to_text",
    "utc_now",
]
