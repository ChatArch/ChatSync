from datetime import datetime, timezone
import hashlib
from pathlib import Path

import pytest

from chatsync import executor
from chatsync.manifest import scan_directory
from chatsync.models import (
    ActionKind,
    ConflictError,
    ExecutionError,
    ManifestEntry,
    ManifestError,
    PathSafetyError,
    RunStatus,
    StalePlanError,
)
from chatsync.paths import safe_path
from chatsync.planner import build_sync_plan
from chatsync.service import ChatSyncService


FIXED_TIME = datetime(2026, 8, 3, 4, 0, tzinfo=timezone.utc)


def entry(path: str, content: bytes) -> ManifestEntry:
    return ManifestEntry(
        path=path,
        size=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
    )


def write_file(root: Path, relative_path: str, content: bytes) -> Path:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def test_planner_is_deterministic_and_deletion_is_opt_in():
    source = (
        entry("updated.txt", b"new"),
        entry("added.txt", b"added"),
        entry("same.txt", b"same"),
    )
    target = (
        entry("target-only.txt", b"keep by default"),
        entry("same.txt", b"same"),
        entry("updated.txt", b"old"),
    )

    plan = build_sync_plan(
        source_endpoint="source",
        target_endpoint="target",
        source_manifest=source,
        target_manifest=target,
        delete=False,
        plan_id="plan-1",
        created_at=FIXED_TIME,
    )
    repeated = build_sync_plan(
        source_endpoint="source",
        target_endpoint="target",
        source_manifest=reversed(source),
        target_manifest=reversed(target),
        delete=False,
        plan_id="plan-1",
        created_at=FIXED_TIME,
    )

    assert plan == repeated
    assert [(action.kind, action.path) for action in plan.actions] == [
        (ActionKind.COPY, "added.txt"),
        (ActionKind.UPDATE, "updated.txt"),
    ]
    assert [item.path for item in plan.expected_manifest] == [
        "added.txt",
        "same.txt",
        "target-only.txt",
        "updated.txt",
    ]
    assert plan.counts == {"copy": 1, "update": 1, "delete": 0}

    delete_plan = build_sync_plan(
        source_endpoint="source",
        target_endpoint="target",
        source_manifest=source,
        target_manifest=target,
        delete=True,
        plan_id="plan-2",
        created_at=FIXED_TIME,
    )

    assert [(action.kind, action.path) for action in delete_plan.actions] == [
        (ActionKind.COPY, "added.txt"),
        (ActionKind.DELETE, "target-only.txt"),
        (ActionKind.UPDATE, "updated.txt"),
    ]
    assert delete_plan.expected_manifest == tuple(
        sorted(source, key=lambda item: item.path)
    )


def test_endpoint_registration_rejects_aliases_and_overlapping_pairs(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    nested_target = source / "nested-target"
    nested_target.mkdir()
    root_alias = tmp_path / "source-alias"
    root_alias.symlink_to(source, target_is_directory=True)

    with ChatSyncService(tmp_path / "state.sqlite3") as service:
        registered = service.register_endpoint("source", source)

        assert registered.root == str(source.resolve())
        with pytest.raises(ConflictError):
            service.register_endpoint("same-root", source)
        with pytest.raises(PathSafetyError):
            service.register_endpoint("alias", root_alias)
        with pytest.raises(ConflictError, match="overlap"):
            service.register_endpoint("nested", nested_target)


def test_manifest_scan_is_sorted_hashed_and_rejects_symlinks(tmp_path):
    root = tmp_path / "endpoint"
    root.mkdir()
    write_file(root, "z.txt", b"z")
    write_file(root, "nested/a.txt", b"alpha")

    manifest = scan_directory(root)

    assert manifest == (
        entry("nested/a.txt", b"alpha"),
        entry("z.txt", b"z"),
    )

    (root / "link.txt").symlink_to(root / "z.txt")
    with pytest.raises(ManifestError, match="symlink"):
        scan_directory(root)


def test_safe_path_rejects_traversal_absolute_paths_and_symlink_parents(tmp_path):
    root = tmp_path / "endpoint"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "escape").symlink_to(outside, target_is_directory=True)

    with pytest.raises(PathSafetyError):
        safe_path(root, "../outside/file.txt")
    with pytest.raises(PathSafetyError):
        safe_path(root, str((outside / "file.txt").resolve()))
    with pytest.raises(PathSafetyError, match="symlink"):
        safe_path(root, "escape/file.txt")


def test_complete_lifecycle_is_atomic_verified_and_durable(tmp_path, monkeypatch):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    write_file(source, "same.txt", b"same")
    write_file(source, "updated.txt", b"new")
    write_file(source, "nested/new.txt", b"new file")
    write_file(target, "same.txt", b"same")
    write_file(target, "updated.txt", b"old")
    write_file(target, "target-only.txt", b"preserve")

    replace_calls: list[tuple[Path, Path]] = []
    real_replace = executor.os.replace

    def record_replace(source_path, target_path):
        replace_calls.append((Path(source_path), Path(target_path)))
        real_replace(source_path, target_path)

    monkeypatch.setattr(executor.os, "replace", record_replace)
    state_path = tmp_path / "state.sqlite3"

    with ChatSyncService(state_path) as service:
        service.register_endpoint("source", source)
        service.register_endpoint("target", target)
        plan = service.create_plan("source", "target")

        assert [(action.kind, action.path) for action in plan.actions] == [
            (ActionKind.COPY, "nested/new.txt"),
            (ActionKind.UPDATE, "updated.txt"),
        ]

        run = service.execute_plan(plan.id)
        assert run.status is RunStatus.COMPLETED
        assert (run.copy_count, run.update_count, run.delete_count) == (1, 1, 0)
        assert (target / "target-only.txt").read_bytes() == b"preserve"

        report = service.verify_run(run.id)
        assert report.verified is True
        assert report.expected_count == report.actual_count == 4
        assert service.get_run(run.id).status is RunStatus.VERIFIED

        delete_plan = service.create_plan("source", "target", delete=True)
        assert [(action.kind, action.path) for action in delete_plan.actions] == [
            (ActionKind.DELETE, "target-only.txt"),
        ]
        delete_run = service.execute_plan(delete_plan.id)
        delete_report = service.verify_run(delete_run.id)
        assert delete_report.verified is True
        assert not (target / "target-only.txt").exists()

    assert replace_calls
    assert all(temp.parent == destination.parent for temp, destination in replace_calls)
    assert all(".chatsync-" in temp.name for temp, _ in replace_calls)
    assert not [path for path in target.rglob("*") if ".chatsync-" in path.name]

    with ChatSyncService(state_path) as reopened:
        assert reopened.get_plan(delete_plan.id) == delete_plan
        assert reopened.get_run(delete_run.id).status is RunStatus.VERIFIED
        assert reopened.latest_verification(delete_run.id) == delete_report
        assert [endpoint.name for endpoint in reopened.list_endpoints()] == [
            "source",
            "target",
        ]


def test_execute_rejects_a_stale_reviewed_plan_and_persists_failure(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    write_file(source, "new.txt", b"planned")

    with ChatSyncService(tmp_path / "state.sqlite3") as service:
        service.register_endpoint("source", source)
        service.register_endpoint("target", target)
        plan = service.create_plan("source", "target")
        write_file(target, "appeared-after-plan.txt", b"do not overwrite")

        with pytest.raises(StalePlanError, match="target endpoint changed"):
            service.execute_plan(plan.id)

        failed = service.history()[0]
        assert failed.status is RunStatus.FAILED
        assert failed.copy_count == 0
        assert str(source.resolve()) not in (failed.error or "")
        assert str(target.resolve()) not in (failed.error or "")
        assert not (target / "new.txt").exists()
        assert (target / "appeared-after-plan.txt").read_bytes() == b"do not overwrite"


def test_partial_execution_failure_keeps_completed_files_and_sanitizes_error(
    tmp_path, monkeypatch
):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    write_file(source, "a.txt", b"a")
    write_file(source, "b.txt", b"b")

    with ChatSyncService(tmp_path / "state.sqlite3") as service:
        service.register_endpoint("source", source)
        service.register_endpoint("target", target)
        plan = service.create_plan("source", "target")
        real_atomic_copy = executor._atomic_copy

        def fail_second(source_root, target_root, action):
            if action.path == "b.txt":
                raise OSError(f"write failed under {target_root}/private")
            return real_atomic_copy(source_root, target_root, action)

        monkeypatch.setattr(executor, "_atomic_copy", fail_second)

        with pytest.raises(ExecutionError, match="write failed"):
            service.execute_plan(plan.id)

        failed = service.history()[0]
        assert failed.status is RunStatus.FAILED
        assert (failed.copy_count, failed.update_count, failed.delete_count) == (1, 0, 0)
        assert (target / "a.txt").read_bytes() == b"a"
        assert not (target / "b.txt").exists()
        assert str(target.resolve()) not in (failed.error or "")
        assert "<target>" in (failed.error or "")


def test_update_rechecks_target_immediately_before_replace(tmp_path, monkeypatch):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    write_file(source, "file.txt", b"planned-new")
    target_file = write_file(target, "file.txt", b"planned-old")

    with ChatSyncService(tmp_path / "state.sqlite3") as service:
        service.register_endpoint("source", source)
        service.register_endpoint("target", target)
        plan = service.create_plan("source", "target")
        real_copy = executor._copy_and_sync

        def mutate_target_during_copy(source_stream, target_stream):
            real_copy(source_stream, target_stream)
            target_file.write_bytes(b"external-change")

        monkeypatch.setattr(executor, "_copy_and_sync", mutate_target_during_copy)

        with pytest.raises(ExecutionError, match="target file changed"):
            service.execute_plan(plan.id)

        assert target_file.read_bytes() == b"external-change"
        assert service.history()[0].status is RunStatus.FAILED


def test_verification_detects_drift_and_persists_the_report(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    write_file(source, "file.txt", b"expected")

    state_path = tmp_path / "state.sqlite3"
    with ChatSyncService(state_path) as service:
        service.register_endpoint("source", source)
        service.register_endpoint("target", target)
        run = service.execute_plan(service.create_plan("source", "target").id)
        write_file(target, "file.txt", b"drifted")
        write_file(target, "unexpected.txt", b"unexpected")

        report = service.verify_run(run.id)

        assert report.verified is False
        assert report.missing_paths == ()
        assert report.mismatched_paths == ("file.txt",)
        assert report.unexpected_paths == ("unexpected.txt",)
        assert service.get_run(run.id).status is RunStatus.VERIFICATION_FAILED

    with ChatSyncService(state_path) as reopened:
        assert reopened.latest_verification(run.id) == report
        assert reopened.get_run(run.id).status is RunStatus.VERIFICATION_FAILED
