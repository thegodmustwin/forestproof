"""Create private owner-auth secret files on the Linux host that will use them.

This command does not enable LIVE mode, owner auth, the case store, or a source.
It writes the same private API token to separate API and web environment files;
the scrypt verifier and session pepper are written only to the API file.
"""
from __future__ import annotations

import argparse
import getpass
import os
import secrets
import shlex
import stat
import sys
from pathlib import Path
from typing import Sequence

from app.owner_sessions import hash_owner_password


def _ensure_private_directory(directory: Path) -> None:
    if os.name != "posix":
        raise RuntimeError("Run credential provisioning on the Linux host, not Windows.")
    if not directory.is_absolute():
        raise ValueError("The credential directory must be an absolute path.")
    if ".." in directory.parts:
        raise ValueError("The credential directory path cannot contain parent-directory segments.")
    if any(parent.is_symlink() for parent in (directory, *directory.parents)):
        raise ValueError("The credential directory path cannot contain symbolic links.")

    created = False
    try:
        directory.mkdir(parents=True, mode=0o700)
        created = True
    except FileExistsError:
        pass

    if not directory.is_dir():
        raise ValueError("The credential path must be a directory.")
    if any(parent.is_symlink() for parent in (directory, *directory.parents)):
        raise ValueError("The credential directory path cannot contain symbolic links.")

    metadata = directory.stat()
    if metadata.st_uid != os.geteuid():
        raise PermissionError("The credential directory must belong to the account running this command.")
    if created:
        directory.chmod(0o700)
        metadata = directory.stat()
    elif stat.S_IMODE(metadata.st_mode) != 0o700:
        raise PermissionError("An existing credential directory must already have mode 0700; it was not changed.")
    if stat.S_IMODE(metadata.st_mode) != 0o700:
        raise PermissionError("The credential directory could not be restricted to mode 0700.")


def _write_new_private_file(path: Path, content: str, created_files: list[Path]) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(path, flags, 0o600)
    created_files.append(path)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            descriptor = -1
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def create_credential_files(directory: Path, password: str) -> tuple[Path, Path]:
    """Create API/web environment files without returning or displaying secrets."""
    _ensure_private_directory(directory)
    verifier = hash_owner_password(password)
    api_path = directory / "api-secrets.env"
    web_path = directory / "web-secrets.env"
    if api_path.exists() or api_path.is_symlink() or web_path.exists() or web_path.is_symlink():
        raise FileExistsError("Credential output already exists; no file was overwritten.")

    session_pepper = secrets.token_urlsafe(32)
    internal_token = secrets.token_urlsafe(32)
    api_values = {
        "FORESTPROOF_OWNER_PASSWORD_VERIFIER": verifier,
        "FORESTPROOF_OWNER_SESSION_PEPPER": session_pepper,
        "FORESTPROOF_INTERNAL_API_TOKEN": internal_token,
    }
    web_values = {"FORESTPROOF_INTERNAL_API_TOKEN": internal_token}

    def env_file(values: dict[str, str]) -> str:
        return "# Generated on-host by app.provision_owner; keep private and out of Git.\n" + "".join(
            f"{name}={shlex.quote(value)}\n" for name, value in values.items()
        )

    created_files: list[Path] = []
    try:
        _write_new_private_file(api_path, env_file(api_values), created_files)
        _write_new_private_file(web_path, env_file(web_values), created_files)
    except BaseException:
        # Avoid leaving a half-created credential pair if the second write fails.
        for created_path in reversed(created_files):
            try:
                created_path.unlink()
            except OSError:
                pass
        raise
    return api_path, web_path


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Provision private ForestProof owner-auth secrets on Linux.")
    parser.add_argument(
        "--directory",
        required=True,
        type=Path,
        help="absolute private directory for api-secrets.env and web-secrets.env",
    )
    args = parser.parse_args(argv)

    if not sys.stdin.isatty():
        print("SETUP DID NOT COMPLETE: run this command in an interactive terminal.", file=sys.stderr)
        return 2

    password = confirmation = ""
    try:
        password = getpass.getpass("New ForestProof owner password (input hidden): ")
        confirmation = getpass.getpass("Confirm owner password (input hidden): ")
        if not secrets.compare_digest(password.encode("utf-8"), confirmation.encode("utf-8")):
            raise ValueError("The two password entries did not match.")
        api_path, web_path = create_credential_files(args.directory, password)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"SETUP DID NOT COMPLETE: {error}", file=sys.stderr)
        return 2
    finally:
        password = ""
        confirmation = ""

    print("SUCCESS: private credential files created; secret values were not displayed.")
    print(f"API environment file: {api_path}")
    print(f"Web environment file: {web_path}")
    print("Owner auth, LIVE mode, case storage, source access, and publication remain disabled until configured separately.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
