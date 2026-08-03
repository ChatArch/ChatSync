"""Safe execution of reviewed synchronization actions."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat
import tempfile
from typing import BinaryIO

from .manifest import hash_file
from .models import ActionKind, ExecutionError, SyncAction, SyncPlan
from .paths import (
    ensure_safe_parent,
    remove_empty_parents,
    require_regular_file,
    safe_path,
    validate_endpoint_pair,
)


def execute_plan(
    plan: SyncPlan,
    source_root: str | os.PathLike[str],
    target_root: str | os.PathLike[str],
) -> dict[str, int]:
    """Execute a plan in order and report completed action counts."""

    source, target = validate_endpoint_pair(source_root, target_root)
    counts = {"copy": 0, "update": 0, "delete": 0}

    for action in plan.actions:
        try:
            if action.kind in {ActionKind.COPY, ActionKind.UPDATE}:
                _atomic_copy(source, target, action)
            elif action.kind is ActionKind.DELETE:
                if not plan.delete:
                    raise ExecutionError("plan contains deletion without delete opt-in")
                _delete_target(target, action)
            else:  # pragma: no cover - enum construction prevents this branch.
                raise ExecutionError(f"unsupported action kind: {action.kind}")
        except ExecutionError as exc:
            raise ExecutionError(
                str(exc),
                copy_count=counts["copy"],
                update_count=counts["update"],
                delete_count=counts["delete"],
            ) from exc
        except Exception as exc:
            raise ExecutionError(
                str(exc) or exc.__class__.__name__,
                copy_count=counts["copy"],
                update_count=counts["update"],
                delete_count=counts["delete"],
            ) from exc
        counts[action.kind.value] += 1

    return counts


def _atomic_copy(source_root: Path, target_root: Path, action: SyncAction) -> None:
    if action.source is None:
        raise ExecutionError("copy action is missing source metadata")

    source_path = safe_path(source_root, action.path)
    source_stat = require_regular_file(source_path, label="source path")
    if hash_file(source_path, action.path) != action.source:
        raise ExecutionError(f"source file changed after planning: {action.path}")

    destination = safe_path(target_root, action.path)
    if action.kind is ActionKind.COPY:
        if destination.exists():
            raise ExecutionError(f"copy destination appeared after planning: {action.path}")
    elif action.kind is ActionKind.UPDATE:
        if action.target is None:
            raise ExecutionError("update action is missing target metadata")
        require_regular_file(destination, label="update destination")
        if hash_file(destination, action.path) != action.target:
            raise ExecutionError(f"target file changed after planning: {action.path}")
    else:
        raise ExecutionError("atomic copy received a non-copy action")

    parent = ensure_safe_parent(target_root, destination)
    destination = safe_path(target_root, action.path)
    prefix = f".{destination.name}.chatsync-"
    descriptor, temporary_name = tempfile.mkstemp(prefix=prefix, dir=parent)
    temporary = Path(temporary_name)

    try:
        source_descriptor = _open_source_no_follow(source_path)
        try:
            with os.fdopen(source_descriptor, "rb", closefd=True) as source_stream:
                with os.fdopen(descriptor, "wb", closefd=True) as target_stream:
                    _copy_and_sync(source_stream, target_stream)
            descriptor = -1
        except Exception:
            if descriptor >= 0:
                os.close(descriptor)
                descriptor = -1
            raise

        os.chmod(temporary, stat.S_IMODE(source_stat.st_mode))
        if hash_file(temporary, action.path) != action.source:
            raise ExecutionError(f"source file changed while copying: {action.path}")

        # Recheck path components immediately before the atomic replacement.
        destination = safe_path(target_root, action.path)
        if action.kind is ActionKind.COPY and destination.exists():
            raise ExecutionError(f"copy destination appeared after planning: {action.path}")
        if action.kind is ActionKind.UPDATE:
            require_regular_file(destination, label="update destination")
            if hash_file(destination, action.path) != action.target:
                raise ExecutionError(f"target file changed after planning: {action.path}")
        os.replace(temporary, destination)
        _sync_directory(parent)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def _delete_target(target_root: Path, action: SyncAction) -> None:
    if action.target is None:
        raise ExecutionError("delete action is missing target metadata")
    destination = safe_path(target_root, action.path)
    require_regular_file(destination, label="delete destination")
    if hash_file(destination, action.path) != action.target:
        raise ExecutionError(f"target file changed after planning: {action.path}")
    try:
        destination.unlink()
    except OSError as exc:
        raise ExecutionError(f"cannot delete target file: {action.path}") from exc
    _sync_directory(destination.parent)
    remove_empty_parents(target_root, destination.parent)


def _open_source_no_follow(path: Path) -> int:
    flags = os.O_RDONLY
    flags |= getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
        source_stat = os.fstat(descriptor)
    except OSError as exc:
        raise ExecutionError(f"cannot open source file: {path.name}") from exc
    if not stat.S_ISREG(source_stat.st_mode):
        os.close(descriptor)
        raise ExecutionError(f"source path is not a regular file: {path.name}")
    return descriptor


def _copy_and_sync(source: BinaryIO, target: BinaryIO) -> None:
    shutil.copyfileobj(source, target, length=1024 * 1024)
    target.flush()
    os.fsync(target.fileno())


def _sync_directory(directory: Path) -> None:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    try:
        descriptor = os.open(directory, flags)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


__all__ = ["execute_plan"]
