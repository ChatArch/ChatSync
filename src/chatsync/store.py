"""SQLite persistence for ChatSync lifecycle records."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
from threading import RLock
from typing import Any

from .models import (
    ActionKind,
    ConflictError,
    Endpoint,
    ManifestEntry,
    NotFoundError,
    RunStatus,
    StoreError,
    SyncAction,
    SyncPlan,
    SyncRun,
    VerificationReport,
    datetime_from_text,
)


def _timestamp(value: str | None):
    parsed = datetime_from_text(value)
    if parsed is None:
        raise StoreError("stored lifecycle record is missing a timestamp")
    return parsed


def _entry(data: dict[str, Any]) -> ManifestEntry:
    return ManifestEntry(
        path=data["path"], size=int(data["size"]), sha256=data["sha256"]
    )


def _action(data: dict[str, Any]) -> SyncAction:
    return SyncAction(
        kind=ActionKind(data["kind"]),
        path=data["path"],
        source=_entry(data["source"]) if data.get("source") else None,
        target=_entry(data["target"]) if data.get("target") else None,
    )


def _endpoint(data: dict[str, Any]) -> Endpoint:
    return Endpoint(
        name=data["name"], root=data["root"], created_at=_timestamp(data["created_at"])
    )


def _plan(data: dict[str, Any]) -> SyncPlan:
    return SyncPlan(
        id=data["id"],
        source_endpoint=data["source_endpoint"],
        target_endpoint=data["target_endpoint"],
        delete=bool(data["delete"]),
        source_manifest=tuple(_entry(item) for item in data["source_manifest"]),
        target_manifest=tuple(_entry(item) for item in data["target_manifest"]),
        actions=tuple(_action(item) for item in data["actions"]),
        expected_manifest=tuple(_entry(item) for item in data["expected_manifest"]),
        created_at=_timestamp(data["created_at"]),
    )


def _run(data: dict[str, Any]) -> SyncRun:
    counts = data.get("counts", {})
    return SyncRun(
        id=data["id"],
        plan_id=data["plan_id"],
        status=RunStatus(data["status"]),
        created_at=_timestamp(data["created_at"]),
        started_at=datetime_from_text(data.get("started_at")),
        finished_at=datetime_from_text(data.get("finished_at")),
        copy_count=int(counts.get("copy", 0)),
        update_count=int(counts.get("update", 0)),
        delete_count=int(counts.get("delete", 0)),
        error=data.get("error"),
    )


def _verification(data: dict[str, Any]) -> VerificationReport:
    return VerificationReport(
        id=data["id"],
        run_id=data["run_id"],
        verified=bool(data["verified"]),
        expected_count=int(data["expected_count"]),
        actual_count=int(data["actual_count"]),
        missing_paths=tuple(data["missing_paths"]),
        mismatched_paths=tuple(data["mismatched_paths"]),
        unexpected_paths=tuple(data["unexpected_paths"]),
        created_at=_timestamp(data["created_at"]),
    )


def _payload(value: Any) -> str:
    return json.dumps(value.to_dict(), ensure_ascii=False, sort_keys=True)


class SQLiteStore:
    """Thread-safe durable store for one ChatSync home."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        try:
            self._connection = sqlite3.connect(
                self.path, check_same_thread=False, timeout=30
            )
            self._connection.execute("PRAGMA foreign_keys = ON")
            self._connection.execute("PRAGMA journal_mode = WAL")
            self._create_schema()
        except sqlite3.Error as exc:
            raise StoreError("cannot open ChatSync state database") from exc

    def _create_schema(self) -> None:
        with self._connection:
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS endpoints (
                    name TEXT PRIMARY KEY,
                    root TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS plans (
                    id TEXT PRIMARY KEY,
                    source_endpoint TEXT NOT NULL REFERENCES endpoints(name) ON DELETE RESTRICT,
                    target_endpoint TEXT NOT NULL REFERENCES endpoints(name) ON DELETE RESTRICT,
                    created_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    plan_id TEXT NOT NULL REFERENCES plans(id) ON DELETE RESTRICT,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS verifications (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS runs_created_idx
                    ON runs(created_at DESC, id DESC);
                CREATE INDEX IF NOT EXISTS verification_run_idx
                    ON verifications(run_id, created_at DESC, id DESC);
                """
            )

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def add_endpoint(self, endpoint: Endpoint) -> None:
        try:
            with self._lock, self._connection:
                self._connection.execute(
                    "INSERT INTO endpoints(name, root, created_at, payload) VALUES (?, ?, ?, ?)",
                    (
                        endpoint.name,
                        endpoint.root,
                        endpoint.to_dict()["created_at"],
                        _payload(endpoint),
                    ),
                )
        except sqlite3.IntegrityError as exc:
            raise ConflictError("endpoint name or root is already registered") from exc
        except sqlite3.Error as exc:
            raise StoreError("cannot save endpoint") from exc

    def list_endpoints(self) -> list[Endpoint]:
        rows = self._select("SELECT payload FROM endpoints ORDER BY name")
        return [_endpoint(json.loads(row[0])) for row in rows]

    def get_endpoint(self, name: str) -> Endpoint:
        rows = self._select("SELECT payload FROM endpoints WHERE name = ?", (name,))
        if not rows:
            raise NotFoundError(f"endpoint not found: {name}")
        return _endpoint(json.loads(rows[0][0]))

    def remove_endpoint(self, name: str) -> Endpoint:
        endpoint = self.get_endpoint(name)
        try:
            with self._lock, self._connection:
                cursor = self._connection.execute(
                    "DELETE FROM endpoints WHERE name = ?", (name,)
                )
                if cursor.rowcount != 1:
                    raise NotFoundError(f"endpoint not found: {name}")
        except sqlite3.IntegrityError as exc:
            raise ConflictError("endpoint is referenced by lifecycle history") from exc
        except sqlite3.Error as exc:
            raise StoreError("cannot remove endpoint") from exc
        return endpoint

    def save_plan(self, plan: SyncPlan) -> None:
        self._insert(
            "INSERT INTO plans(id, source_endpoint, target_endpoint, created_at, payload) VALUES (?, ?, ?, ?, ?)",
            (
                plan.id,
                plan.source_endpoint,
                plan.target_endpoint,
                plan.to_dict()["created_at"],
                _payload(plan),
            ),
            "cannot save sync plan",
        )

    def get_plan(self, plan_id: str) -> SyncPlan:
        rows = self._select("SELECT payload FROM plans WHERE id = ?", (plan_id,))
        if not rows:
            raise NotFoundError(f"sync plan not found: {plan_id}")
        return _plan(json.loads(rows[0][0]))

    def save_run(self, run: SyncRun) -> None:
        try:
            with self._lock, self._connection:
                self._connection.execute(
                    """
                    INSERT INTO runs(id, plan_id, status, created_at, payload)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        status = excluded.status,
                        payload = excluded.payload
                    """,
                    (
                        run.id,
                        run.plan_id,
                        run.status.value,
                        run.to_dict()["created_at"],
                        _payload(run),
                    ),
                )
        except sqlite3.Error as exc:
            raise StoreError("cannot save sync run") from exc

    def get_run(self, run_id: str) -> SyncRun:
        rows = self._select("SELECT payload FROM runs WHERE id = ?", (run_id,))
        if not rows:
            raise NotFoundError(f"sync run not found: {run_id}")
        return _run(json.loads(rows[0][0]))

    def list_runs(self) -> list[SyncRun]:
        rows = self._select(
            "SELECT payload FROM runs ORDER BY created_at DESC, id DESC"
        )
        return [_run(json.loads(row[0])) for row in rows]

    def save_verification(self, report: VerificationReport) -> None:
        self._insert(
            "INSERT INTO verifications(id, run_id, created_at, payload) VALUES (?, ?, ?, ?)",
            (
                report.id,
                report.run_id,
                report.to_dict()["created_at"],
                _payload(report),
            ),
            "cannot save verification report",
        )

    def latest_verification(self, run_id: str) -> VerificationReport | None:
        rows = self._select(
            """
            SELECT payload FROM verifications
            WHERE run_id = ?
            ORDER BY created_at DESC, id DESC LIMIT 1
            """,
            (run_id,),
        )
        return _verification(json.loads(rows[0][0])) if rows else None

    def _select(self, sql: str, parameters: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
        try:
            with self._lock:
                return list(self._connection.execute(sql, parameters).fetchall())
        except sqlite3.Error as exc:
            raise StoreError("cannot read ChatSync state") from exc

    def _insert(
        self,
        sql: str,
        parameters: tuple[Any, ...],
        message: str,
    ) -> None:
        try:
            with self._lock, self._connection:
                self._connection.execute(sql, parameters)
        except sqlite3.IntegrityError as exc:
            raise ConflictError(message) from exc
        except sqlite3.Error as exc:
            raise StoreError(message) from exc


__all__ = ["SQLiteStore"]
