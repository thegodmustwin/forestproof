"""Safe creation and validation of private file-backed worker databases."""
from __future__ import annotations

import os
import stat
from pathlib import Path


class PrivateStorageError(RuntimeError):
    """A worker database path is not private, regular, and service-owned."""


def ensure_private_sqlite_path(path: Path) -> None:
    """Create a missing database path privately; never repair a shared path."""
    absolute = Path(os.path.abspath(path))
    if any(component.is_symlink() for component in (absolute, *absolute.parents)):
        raise PrivateStorageError("Worker storage paths cannot contain symbolic links.")
    try:
        absolute.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    except OSError as error:
        raise PrivateStorageError("Private worker storage could not be prepared.") from error
    if not absolute.parent.is_dir():
        raise PrivateStorageError("Worker database parent must be a directory.")

    if os.name == "posix":
        parent = absolute.parent.stat(follow_symlinks=False)
        if parent.st_uid != os.geteuid() or stat.S_IMODE(parent.st_mode) != 0o700:
            raise PrivateStorageError("Worker database directory must be service-owned and private (0700).")

    if not absolute.exists():
        try:
            descriptor = os.open(absolute, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
        except FileExistsError:
            pass
        except OSError as error:
            raise PrivateStorageError("Worker database could not be created safely.") from error
        else:
            os.close(descriptor)

    try:
        metadata = absolute.stat(follow_symlinks=False)
    except OSError as error:
        raise PrivateStorageError("Worker database could not be inspected safely.") from error
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise PrivateStorageError("Worker database must be a regular, single-link file.")
    if os.name == "posix" and (
        metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o600
    ):
        raise PrivateStorageError("Worker database must be service-owned and private (0600).")
