"""Deterministic regular-file scanning and SHA-256 hashing."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import stat

from .models import ManifestEntry, ManifestError, PathSafetyError
from .paths import canonicalize_endpoint_root, normalize_relative_path


_HASH_CHUNK_SIZE = 1024 * 1024


def scan_directory(root: str | os.PathLike[str]) -> tuple[ManifestEntry, ...]:
    """Scan an endpoint into a sorted immutable manifest.

    Directory symlinks are rejected rather than skipped so a successful scan
    proves that every reachable entry stayed within the registered endpoint.
    """

    try:
        canonical_root = canonicalize_endpoint_root(root)
    except PathSafetyError as exc:
        raise ManifestError(str(exc)) from exc

    entries: list[ManifestEntry] = []
    _scan_directory(canonical_root, canonical_root, entries)
    entries.sort(key=lambda item: item.path)
    return tuple(entries)


def hash_file(path: Path, relative_path: str) -> ManifestEntry:
    """Hash one non-symlink regular file and detect concurrent replacement."""

    normalized = normalize_relative_path(relative_path)
    flags = os.O_RDONLY
    flags |= getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)

    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise ManifestError(f"cannot open regular file: {normalized}") from exc

    digest = hashlib.sha256()
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ManifestError(f"manifest entry is not a regular file: {normalized}")
        while True:
            chunk = os.read(descriptor, _HASH_CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
        after = os.fstat(descriptor)
    except OSError as exc:
        raise ManifestError(f"cannot hash regular file: {normalized}") from exc
    finally:
        os.close(descriptor)

    if (
        before.st_dev,
        before.st_ino,
        before.st_size,
        before.st_mtime_ns,
    ) != (
        after.st_dev,
        after.st_ino,
        after.st_size,
        after.st_mtime_ns,
    ):
        raise ManifestError(f"file changed while it was being scanned: {normalized}")

    try:
        current = path.lstat()
    except OSError as exc:
        raise ManifestError(f"file changed while it was being scanned: {normalized}") from exc
    if stat.S_ISLNK(current.st_mode) or (
        current.st_dev,
        current.st_ino,
        current.st_size,
        current.st_mtime_ns,
    ) != (
        after.st_dev,
        after.st_ino,
        after.st_size,
        after.st_mtime_ns,
    ):
        raise ManifestError(f"file changed while it was being scanned: {normalized}")

    return ManifestEntry(path=normalized, size=after.st_size, sha256=digest.hexdigest())


def _scan_directory(root: Path, directory: Path, entries: list[ManifestEntry]) -> None:
    try:
        with os.scandir(directory) as iterator:
            children = sorted(iterator, key=lambda item: item.name)
    except OSError as exc:
        relative = directory.relative_to(root).as_posix()
        label = relative if relative != "." else "endpoint root"
        raise ManifestError(f"cannot scan directory: {label}") from exc

    for child in children:
        relative_path = child.path
        relative = Path(relative_path).relative_to(root).as_posix()
        try:
            child_stat = child.stat(follow_symlinks=False)
        except OSError as exc:
            raise ManifestError(f"cannot inspect manifest entry: {relative}") from exc

        if stat.S_ISLNK(child_stat.st_mode):
            raise ManifestError(f"symlink entries are not allowed: {relative}")
        if stat.S_ISDIR(child_stat.st_mode):
            _scan_directory(root, Path(relative_path), entries)
            continue
        if stat.S_ISREG(child_stat.st_mode):
            try:
                entries.append(hash_file(Path(relative_path), relative))
            except PathSafetyError as exc:
                raise ManifestError(str(exc)) from exc
            continue
        raise ManifestError(f"non-regular filesystem entry is not allowed: {relative}")


__all__ = ["hash_file", "scan_directory"]
