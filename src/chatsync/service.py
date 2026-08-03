"""Reusable orchestration service for the ChatSync lifecycle."""

from __future__ import annotations

from dataclasses import replace
import os
from pathlib import Path
from uuid import uuid4

from . import executor
from .manifest import scan_directory
from .models import (
    ConflictError,
    Endpoint,
    ExecutionError,
    RunStatus,
    StateError,
    StalePlanError,
    SyncPlan,
    SyncRun,
    VerificationReport,
    utc_now,
)
from .paths import (
    canonicalize_endpoint_root,
    validate_endpoint_name,
    validate_endpoint_pair,
)
from .planner import build_sync_plan, compare_manifests
from .store import SQLiteStore


class ChatSyncService:
    """Coordinate endpoint registration, planning, execution, and verification."""

    def __init__(
        self,
        state_path: str | os.PathLike[str] | None = None,
        *,
        home: str | os.PathLike[str] | None = None,
    ) -> None:
        if state_path is not None and home is not None:
            raise ValueError("state_path and home are mutually exclusive")
        if state_path is None:
            home_value = home or os.getenv("CHATSYNC_HOME")
            root = (
                Path(home_value).expanduser()
                if home_value
                else Path.home() / ".chatarch" / "chatsync"
            )
            state_path = root / "state.sqlite3"
        self.state_path = Path(state_path).expanduser()
        self.store = SQLiteStore(self.state_path)

    def __enter__(self) -> ChatSyncService:
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()

    def close(self) -> None:
        self.store.close()

    def register_endpoint(
        self, name: str, root: str | os.PathLike[str]
    ) -> Endpoint:
        endpoint_name = validate_endpoint_name(name)
        endpoint_root = canonicalize_endpoint_root(root)
        for existing in self.store.list_endpoints():
            existing_root = Path(existing.root)
            if (
                endpoint_root == existing_root
                or endpoint_root.is_relative_to(existing_root)
                or existing_root.is_relative_to(endpoint_root)
            ):
                raise ConflictError(
                    f"endpoint root overlaps registered endpoint: {existing.name}"
                )
        endpoint = Endpoint(
            name=endpoint_name,
            root=str(endpoint_root),
            created_at=utc_now(),
        )
        self.store.add_endpoint(endpoint)
        return endpoint

    def add_endpoint(self, name: str, path: str | os.PathLike[str]) -> Endpoint:
        return self.register_endpoint(name, path)

    def list_endpoints(self) -> list[Endpoint]:
        return self.store.list_endpoints()

    def get_endpoint(self, name: str) -> Endpoint:
        return self.store.get_endpoint(validate_endpoint_name(name))

    def remove_endpoint(self, name: str) -> Endpoint:
        return self.store.remove_endpoint(validate_endpoint_name(name))

    def create_plan(
        self, source: str, target: str, *, delete: bool = False
    ) -> SyncPlan:
        source_endpoint = self.get_endpoint(source)
        target_endpoint = self.get_endpoint(target)
        source_root, target_root = validate_endpoint_pair(
            source_endpoint.root, target_endpoint.root
        )
        plan = build_sync_plan(
            source_endpoint=source_endpoint.name,
            target_endpoint=target_endpoint.name,
            source_manifest=scan_directory(source_root),
            target_manifest=scan_directory(target_root),
            delete=delete,
        )
        self.store.save_plan(plan)
        return plan

    def plan(self, source: str, target: str, *, delete: bool = False) -> SyncPlan:
        return self.create_plan(source, target, delete=delete)

    def get_plan(self, plan_id: str) -> SyncPlan:
        return self.store.get_plan(plan_id)

    def execute_plan(self, plan_id: str) -> SyncRun:
        plan = self.get_plan(plan_id)
        source = self.get_endpoint(plan.source_endpoint)
        target = self.get_endpoint(plan.target_endpoint)
        source_root, target_root = validate_endpoint_pair(source.root, target.root)
        run = SyncRun(
            id=uuid4().hex,
            plan_id=plan.id,
            status=RunStatus.PLANNED,
            created_at=utc_now(),
        )
        self.store.save_run(run)

        try:
            current_source = scan_directory(source_root)
            if current_source != plan.source_manifest:
                raise StalePlanError("source endpoint changed after planning")
            current_target = scan_directory(target_root)
            if current_target != plan.target_manifest:
                raise StalePlanError("target endpoint changed after planning")

            run = replace(run, status=RunStatus.RUNNING, started_at=utc_now())
            self.store.save_run(run)
            counts = executor.execute_plan(plan, source_root, target_root)
            run = replace(
                run,
                status=RunStatus.COMPLETED,
                finished_at=utc_now(),
                copy_count=counts["copy"],
                update_count=counts["update"],
                delete_count=counts["delete"],
            )
            self.store.save_run(run)
            return run
        except ExecutionError as exc:
            message = self._sanitize_error(str(exc), source_root, target_root)
            failed = replace(
                run,
                status=RunStatus.FAILED,
                finished_at=utc_now(),
                copy_count=exc.copy_count,
                update_count=exc.update_count,
                delete_count=exc.delete_count,
                error=message,
            )
            self.store.save_run(failed)
            error_type = StalePlanError if isinstance(exc, StalePlanError) else ExecutionError
            raise error_type(
                message,
                copy_count=exc.copy_count,
                update_count=exc.update_count,
                delete_count=exc.delete_count,
            ) from exc
        except Exception as exc:
            message = self._sanitize_error(
                str(exc) or exc.__class__.__name__, source_root, target_root
            )
            failed = replace(
                run,
                status=RunStatus.FAILED,
                finished_at=utc_now(),
                error=message,
            )
            self.store.save_run(failed)
            raise ExecutionError(message) from exc

    def run(self, source: str, target: str, *, delete: bool = False) -> SyncRun:
        return self.execute_plan(self.create_plan(source, target, delete=delete).id)

    def get_run(self, run_id: str) -> SyncRun:
        return self.store.get_run(run_id)

    def history(self) -> list[SyncRun]:
        return self.store.list_runs()

    def verify_run(self, run_id: str) -> VerificationReport:
        run = self.get_run(run_id)
        if run.status not in {
            RunStatus.COMPLETED,
            RunStatus.VERIFIED,
            RunStatus.VERIFICATION_FAILED,
        }:
            raise StateError(f"run cannot be verified from status: {run.status.value}")
        plan = self.get_plan(run.plan_id)
        target = self.get_endpoint(plan.target_endpoint)
        actual = scan_directory(target.root)
        missing, mismatched, unexpected = compare_manifests(
            plan.expected_manifest, actual
        )
        report = VerificationReport(
            id=uuid4().hex,
            run_id=run.id,
            verified=not (missing or mismatched or unexpected),
            expected_count=len(plan.expected_manifest),
            actual_count=len(actual),
            missing_paths=missing,
            mismatched_paths=mismatched,
            unexpected_paths=unexpected,
            created_at=utc_now(),
        )
        self.store.save_verification(report)
        self.store.save_run(
            replace(
                run,
                status=(
                    RunStatus.VERIFIED
                    if report.verified
                    else RunStatus.VERIFICATION_FAILED
                ),
            )
        )
        return report

    def verify(self, run_id: str) -> VerificationReport:
        return self.verify_run(run_id)

    def latest_verification(self, run_id: str) -> VerificationReport | None:
        self.get_run(run_id)
        return self.store.latest_verification(run_id)

    @staticmethod
    def _sanitize_error(message: str, source_root: Path, target_root: Path) -> str:
        sanitized = message
        replacements = sorted(
            ((str(source_root), "<source>"), (str(target_root), "<target>")),
            key=lambda item: len(item[0]),
            reverse=True,
        )
        for value, label in replacements:
            sanitized = sanitized.replace(value, label)
        return sanitized


__all__ = ["ChatSyncService"]
