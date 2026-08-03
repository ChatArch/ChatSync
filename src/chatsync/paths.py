"""Endpoint and relative-path safety helpers."""

from __future__ import annotations

import os
from pathlib import Path, PurePosixPath
import re
import stat

from .models import PathSafetyError


_ENDPOINT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def validate_endpoint_name(name: str) -> str:
    """Validate a stable endpoint identifier used by CLI, API, and SQLite."""

    if not isinstance(name, str) or not _ENDPOINT_NAME_RE.fullmatch(name):
        raise PathSafetyError(
            "endpoint name must start with an alphanumeric character and contain "
            "only alphanumerics, '.', '_', or '-' (maximum 64 characters)"
        )
    return name


def canonicalize_endpoint_root(path: str | os.PathLike[str]) -> Path:
    """Return an existing canonical directory while rejecting a root symlink."""

    root = Path(path).expanduser()
    try:
        root_stat = root.lstat()
    except (FileNotFoundError, OSError) as exc:
        raise PathSafetyError(f"endpoint root does not exist: {root}") from exc
    if stat.S_ISLNK(root_stat.st_mode):
        raise PathSafetyError("endpoint root must not be a symlink")
    if not stat.S_ISDIR(root_stat.st_mode):
        raise PathSafetyError("endpoint root must be a directory")
    try:
        return root.resolve(strict=True)
    except OSError as exc:
        raise PathSafetyError(f"cannot resolve endpoint root: {root}") from exc


def validate_endpoint_pair(
    source_root: str | os.PathLike[str],
    target_root: str | os.PathLike[str],
) -> tuple[Path, Path]:
    """Canonicalize roots and reject equal or nested endpoint pairs."""

    source = canonicalize_endpoint_root(source_root)
    target = canonicalize_endpoint_root(target_root)
    if source == target or source.is_relative_to(target) or target.is_relative_to(source):
        raise PathSafetyError("source and target endpoint roots overlap")
    return source, target


def normalize_relative_path(relative_path: str | os.PathLike[str]) -> str:
    """Validate and normalize a manifest path to an exact POSIX spelling."""

    raw = os.fspath(relative_path)
    if not isinstance(raw, str) or not raw or "\x00" in raw:
        raise PathSafetyError("relative path must be a non-empty text path")
    if "\\" in raw:
        raise PathSafetyError("relative paths must use POSIX separators")
    pure = PurePosixPath(raw)
    if pure.is_absolute() or raw.startswith("/"):
        raise PathSafetyError("absolute paths are not allowed inside endpoints")
    if raw != pure.as_posix():
        raise PathSafetyError("relative path must already be normalized")
    if not pure.parts or any(part in {"", ".", ".."} for part in pure.parts):
        raise PathSafetyError("relative path traversal is not allowed")
    return pure.as_posix()


def safe_path(
    root: str | os.PathLike[str],
    relative_path: str | os.PathLike[str],
) -> Path:
    """Resolve a relative endpoint path without following symlink components."""

    canonical_root = canonicalize_endpoint_root(root)
    normalized = normalize_relative_path(relative_path)
    candidate = canonical_root.joinpath(*PurePosixPath(normalized).parts)
    _reject_symlink_components(canonical_root, candidate)
    try:
        resolved = candidate.resolve(strict=False)
    except OSError as exc:
        raise PathSafetyError(f"cannot resolve endpoint-relative path: {normalized}") from exc
    if not resolved.is_relative_to(canonical_root):
        raise PathSafetyError("relative path escapes the endpoint root")
    return candidate


def require_regular_file(path: Path, *, label: str = "path") -> os.stat_result:
    """Require an existing non-symlink regular file."""

    try:
        file_stat = path.lstat()
    except (FileNotFoundError, OSError) as exc:
        raise PathSafetyError(f"{label} is not an existing regular file") from exc
    if stat.S_ISLNK(file_stat.st_mode):
        raise PathSafetyError(f"{label} must not be a symlink")
    if not stat.S_ISREG(file_stat.st_mode):
        raise PathSafetyError(f"{label} must be a regular file")
    return file_stat


def ensure_safe_parent(root: Path, candidate: Path) -> Path:
    """Create a candidate's parent directories one level at a time."""

    canonical_root = canonicalize_endpoint_root(root)
    try:
        relative_parent = candidate.parent.relative_to(canonical_root)
    except ValueError as exc:
        raise PathSafetyError("destination parent escapes the endpoint root") from exc

    current = canonical_root
    for part in relative_parent.parts:
        current = current / part
        try:
            current_stat = current.lstat()
        except FileNotFoundError:
            try:
                current.mkdir()
                current_stat = current.lstat()
            except OSError as exc:
                raise PathSafetyError(
                    f"cannot create destination directory for {candidate.name}"
                ) from exc
        except OSError as exc:
            raise PathSafetyError(
                f"cannot inspect destination directory for {candidate.name}"
            ) from exc
        if stat.S_ISLNK(current_stat.st_mode):
            raise PathSafetyError("destination parent must not contain a symlink")
        if not stat.S_ISDIR(current_stat.st_mode):
            raise PathSafetyError("destination parent component is not a directory")
    return candidate.parent


def remove_empty_parents(root: Path, start: Path) -> None:
    """Remove empty directories below an endpoint without crossing its root."""

    canonical_root = canonicalize_endpoint_root(root)
    current = start
    while current != canonical_root and current.is_relative_to(canonical_root):
        try:
            current_stat = current.lstat()
        except FileNotFoundError:
            current = current.parent
            continue
        if stat.S_ISLNK(current_stat.st_mode) or not stat.S_ISDIR(current_stat.st_mode):
            return
        try:
            current.rmdir()
        except OSError:
            return
        current = current.parent


def _reject_symlink_components(root: Path, candidate: Path) -> None:
    try:
        relative = candidate.relative_to(root)
    except ValueError as exc:
        raise PathSafetyError("relative path escapes the endpoint root") from exc

    current = root
    for index, part in enumerate(relative.parts):
        current = current / part
        try:
            current_stat = current.lstat()
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise PathSafetyError(f"cannot inspect endpoint path component: {part}") from exc
        if stat.S_ISLNK(current_stat.st_mode):
            raise PathSafetyError("endpoint path must not contain a symlink")
        if index < len(relative.parts) - 1 and not stat.S_ISDIR(current_stat.st_mode):
            raise PathSafetyError("endpoint parent component is not a directory")


__all__ = [
    "canonicalize_endpoint_root",
    "ensure_safe_parent",
    "normalize_relative_path",
    "remove_empty_parents",
    "require_regular_file",
    "safe_path",
    "validate_endpoint_name",
    "validate_endpoint_pair",
]
