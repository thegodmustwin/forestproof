from __future__ import annotations

import os
import shlex
import stat
from pathlib import Path
from types import SimpleNamespace

import pytest

import app.provision_owner as provision_owner
from app.owner_sessions import _verify_password


PASSWORD = "a-long-test-owner-password-42"


def read_env_file(path: Path) -> dict[str, str]:
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        name, value = line.split("=", 1)
        values[name] = shlex.split(value)[0]
    return values


@pytest.mark.skipif(os.name != "posix", reason="Credential file permissions are Linux-specific")
def test_creates_split_private_secret_files_without_plaintext(tmp_path):
    directory = tmp_path / "forestproof-secrets"
    api_path, web_path = provision_owner.create_credential_files(directory, PASSWORD)

    assert directory.stat().st_uid == os.geteuid()
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    assert stat.S_IMODE(api_path.stat().st_mode) == 0o600
    assert stat.S_IMODE(web_path.stat().st_mode) == 0o600

    api = read_env_file(api_path)
    web = read_env_file(web_path)
    assert set(api) == {
        "FORESTPROOF_OWNER_PASSWORD_VERIFIER",
        "FORESTPROOF_OWNER_SESSION_PEPPER",
        "FORESTPROOF_INTERNAL_API_TOKEN",
    }
    assert set(web) == {"FORESTPROOF_INTERNAL_API_TOKEN"}
    assert api["FORESTPROOF_INTERNAL_API_TOKEN"] == web["FORESTPROOF_INTERNAL_API_TOKEN"]
    assert api["FORESTPROOF_OWNER_SESSION_PEPPER"] != api["FORESTPROOF_INTERNAL_API_TOKEN"]
    assert _verify_password(PASSWORD, api["FORESTPROOF_OWNER_PASSWORD_VERIFIER"])
    assert PASSWORD not in api_path.read_text(encoding="utf-8")
    assert PASSWORD not in web_path.read_text(encoding="utf-8")
    assert "FORESTPROOF_MODE" not in api and "FORESTPROOF_LIVE_CASE_STORE_ENABLED" not in api


@pytest.mark.skipif(os.name != "posix", reason="Credential file permissions are Linux-specific")
def test_existing_secret_directory_must_already_be_private(tmp_path):
    directory = tmp_path / "shared"
    directory.mkdir()
    directory.chmod(0o755)

    with pytest.raises(PermissionError, match="must already have mode 0700"):
        provision_owner.create_credential_files(directory, PASSWORD)
    assert stat.S_IMODE(directory.stat().st_mode) == 0o755
    assert list(directory.iterdir()) == []


@pytest.mark.skipif(os.name != "posix", reason="Credential file permissions are Linux-specific")
def test_refuses_symlink_directory(tmp_path):
    target = tmp_path / "private"
    target.mkdir(mode=0o700)
    alias = tmp_path / "alias"
    alias.symlink_to(target, target_is_directory=True)

    with pytest.raises(ValueError, match="symbolic links"):
        provision_owner.create_credential_files(alias, PASSWORD)
    assert list(target.iterdir()) == []


@pytest.mark.skipif(os.name != "posix", reason="Credential file permissions are Linux-specific")
def test_refuses_existing_output_without_overwriting_or_partial_pair(tmp_path):
    directory = tmp_path / "forestproof-secrets"
    directory.mkdir(mode=0o700)
    existing_web = directory / "web-secrets.env"
    existing_web.write_text("keep-this-file\n", encoding="utf-8")
    existing_web.chmod(0o600)

    with pytest.raises(FileExistsError, match="no file was overwritten"):
        provision_owner.create_credential_files(directory, PASSWORD)
    assert existing_web.read_text(encoding="utf-8") == "keep-this-file\n"
    assert not (directory / "api-secrets.env").exists()


@pytest.mark.skipif(os.name != "posix", reason="Credential file permissions are Linux-specific")
def test_removes_first_file_if_second_write_fails(tmp_path, monkeypatch):
    directory = tmp_path / "forestproof-secrets"
    original = provision_owner._write_new_private_file
    calls = 0

    def fail_second_write(path, content, created_files):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("test-only write failure")
        original(path, content, created_files)

    monkeypatch.setattr(provision_owner, "_write_new_private_file", fail_second_write)
    with pytest.raises(OSError, match="test-only write failure"):
        provision_owner.create_credential_files(directory, PASSWORD)
    assert list(directory.iterdir()) == []


def test_non_interactive_cli_refuses_before_prompt_or_file_creation(tmp_path, monkeypatch, capsys):
    directory = tmp_path / "secrets"
    monkeypatch.setattr(provision_owner.sys, "stdin", SimpleNamespace(isatty=lambda: False))

    def unexpected_prompt(_prompt):
        raise AssertionError("must not prompt when stdin is not interactive")

    monkeypatch.setattr(provision_owner.getpass, "getpass", unexpected_prompt)
    assert provision_owner.main(["--directory", str(directory)]) == 2
    assert "interactive terminal" in capsys.readouterr().err
    assert not directory.exists()


@pytest.mark.skipif(os.name != "posix", reason="Credential file provisioning runs on Linux")
def test_cli_confirms_password_and_never_displays_it(tmp_path, monkeypatch, capsys):
    directory = tmp_path / "secrets"
    monkeypatch.setattr(provision_owner.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    password_entries = iter((PASSWORD, PASSWORD))
    monkeypatch.setattr(provision_owner.getpass, "getpass", lambda _prompt: next(password_entries))

    result = provision_owner.main(["--directory", str(directory)])
    captured = capsys.readouterr()
    assert result == 0
    assert "SUCCESS" in captured.out
    assert PASSWORD not in captured.out
    assert "scrypt$" not in captured.out
    assert "OWNER_SESSION_PEPPER" not in captured.out
    assert "INTERNAL_API_TOKEN" not in captured.out
    assert (directory / "api-secrets.env").exists()
    assert (directory / "web-secrets.env").exists()


def test_cli_password_mismatch_creates_no_credentials(tmp_path, monkeypatch, capsys):
    directory = tmp_path / "secrets"
    monkeypatch.setattr(provision_owner.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    password_entries = iter((PASSWORD, "a-different-long-password-99"))
    monkeypatch.setattr(provision_owner.getpass, "getpass", lambda _prompt: next(password_entries))

    assert provision_owner.main(["--directory", str(directory)]) == 2
    captured = capsys.readouterr()
    assert PASSWORD not in captured.out + captured.err
    assert not directory.exists()


def test_password_confirmation_supports_unicode_without_echo(tmp_path, monkeypatch, capsys):
    if os.name != "posix":
        pytest.skip("Credential file provisioning runs on Linux")
    directory = tmp_path / "secrets"
    password = "forestproof-🌳-long-password-2026"
    monkeypatch.setattr(provision_owner.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    entries = iter((password, password))
    monkeypatch.setattr(provision_owner.getpass, "getpass", lambda _prompt: next(entries))

    assert provision_owner.main(["--directory", str(directory)]) == 0
    captured = capsys.readouterr()
    assert password not in captured.out + captured.err
    verifier = read_env_file(directory / "api-secrets.env")["FORESTPROOF_OWNER_PASSWORD_VERIFIER"]
    assert _verify_password(password, verifier)
