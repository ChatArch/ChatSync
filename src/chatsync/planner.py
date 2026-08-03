"""Pure manifest planning and verification comparisons."""

from __future__ import annotations

from datetime import datetime
from typing import Iterable
from uuid import uuid4

from .models import (
    ActionKind,
    ManifestEntry,
    PlanningError,
    SyncAction,
    SyncPlan,
    utc_now,
)
from .paths import normalize_relative_path, validate_endpoint_name


def build_sync_plan(
    *,
    source_endpoint: str,
    target_endpoint: str,
    source_manifest: Iterable[ManifestEntry],
    target_manifest: Iterable[ManifestEntry],
    delete: bool = False,
    plan_id: str | None = None,
    created_at: datetime | None = None,
) -> SyncPlan:
    """Build an ordered plan without touching the filesystem or store."""

    validate_endpoint_name(source_endpoint)
    validate_endpoint_name(target_endpoint)
    if source_endpoint == target_endpoint:
        raise PlanningError("source and target endpoints must differ")

    normalized_source = _normalize_manifest(source_manifest, "source")
    normalized_target = _normalize_manifest(target_manifest, "target")
    source_by_path = {item.path: item for item in normalized_source}
    target_by_path = {item.path: item for item in normalized_target}

    actions: list[SyncAction] = []
    for path in sorted(source_by_path.keys() | target_by_path.keys()):
        source_entry = source_by_path.get(path)
        target_entry = target_by_path.get(path)
        if source_entry is not None and target_entry is None:
            actions.append(
                SyncAction(
                    kind=ActionKind.COPY,
                    path=path,
                    source=source_entry,
                )
            )
        elif source_entry is not None and target_entry is not None:
            if source_entry != target_entry:
                actions.append(
                    SyncAction(
                        kind=ActionKind.UPDATE,
                        path=path,
                        source=source_entry,
                        target=target_entry,
                    )
                )
        elif delete and target_entry is not None:
            actions.append(
                SyncAction(
                    kind=ActionKind.DELETE,
                    path=path,
                    target=target_entry,
                )
            )

    if delete:
        expected = normalized_source
    else:
        expected_by_path = dict(target_by_path)
        expected_by_path.update(source_by_path)
        expected = tuple(expected_by_path[path] for path in sorted(expected_by_path))

    return SyncPlan(
        id=plan_id or uuid4().hex,
        source_endpoint=source_endpoint,
        target_endpoint=target_endpoint,
        delete=delete,
        source_manifest=normalized_source,
        target_manifest=normalized_target,
        actions=tuple(actions),
        expected_manifest=expected,
        created_at=created_at or utc_now(),
    )


def compare_manifests(
    expected: Iterable[ManifestEntry],
    actual: Iterable[ManifestEntry],
) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """Return missing, mismatched, and unexpected paths in sorted order."""

    expected_items = _normalize_manifest(expected, "expected")
    actual_items = _normalize_manifest(actual, "actual")
    expected_by_path = {item.path: item for item in expected_items}
    actual_by_path = {item.path: item for item in actual_items}

    missing = tuple(sorted(expected_by_path.keys() - actual_by_path.keys()))
    unexpected = tuple(sorted(actual_by_path.keys() - expected_by_path.keys()))
    mismatched = tuple(
        path
        for path in sorted(expected_by_path.keys() & actual_by_path.keys())
        if expected_by_path[path] != actual_by_path[path]
    )
    return missing, mismatched, unexpected


def _normalize_manifest(
    manifest: Iterable[ManifestEntry], label: str
) -> tuple[ManifestEntry, ...]:
    by_path: dict[str, ManifestEntry] = {}
    for item in manifest:
        if not isinstance(item, ManifestEntry):
            raise PlanningError(f"{label} manifest contains a non-entry value")
        try:
            normalized = normalize_relative_path(item.path)
        except Exception as exc:
            raise PlanningError(f"invalid {label} manifest path: {item.path!r}") from exc
        if normalized in by_path:
            raise PlanningError(f"duplicate {label} manifest path: {normalized}")
        by_path[normalized] = item
    return tuple(by_path[path] for path in sorted(by_path))


__all__ = ["build_sync_plan", "compare_manifests"]
