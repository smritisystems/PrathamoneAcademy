# /**
#  * @file        test_sealed_vault_secrets.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.tests
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-12-02
#  * @updated     2026-12-03
#  *
#  * @description Unit tests validating Option 3 DPAPI sealed vault.dpapi, zero-plaintext .env scrubbing,
#  */

import os
from pathlib import Path

import pytest

from app.core.config import Settings
from app.core import vault_secrets
import run_server


@pytest.mark.skipif(not vault_secrets.is_dpapi_supported(), reason="Windows DPAPI test only")
def test_dpapi_seal_unseal_roundtrip_and_zero_plaintext(tmp_path):
    bundle = vault_secrets.generate_db_credential_bundle(5433)
    vault_path = vault_secrets.seal_secrets(tmp_path, bundle)

    assert vault_path.is_file()
    raw_text = vault_path.read_text(encoding="utf-8")
    assert '"format": "POVAULT1"' in raw_text
    assert bundle["POSTGRES_PASSWORD"] not in raw_text
    assert bundle["DB_APP_PASSWORD"] not in raw_text
    assert bundle["SECRET_KEY"] not in raw_text

    restored = vault_secrets.unseal_secrets(tmp_path)
    assert restored == bundle


def test_scrub_env_secrets_removes_credentials_keeps_routing(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "POSTGRES_USER=postgres\n"
        "POSTGRES_PASSWORD=SuperSecretDbPw123\n"
        "POSTGRES_PORT=5433\n"
        "DATABASE_URL=postgresql+asyncpg://postgres:SuperSecretDbPw123@127.0.0.1:5433/prashant_academy\n"
        "SECRET_KEY=" + ("a" * 64) + "\n"
        'INSTITUTE_NAME="Demo Campus"\n',
        encoding="utf-8",
    )

    changed = vault_secrets.scrub_env_secrets(env_file)
    assert changed is True
    clean_txt = env_file.read_text(encoding="utf-8")
    assert "POSTGRES_PORT=5433" in clean_txt
    assert 'INSTITUTE_NAME="Demo Campus"' in clean_txt
    assert "SuperSecretDbPw123" not in clean_txt
    assert "DATABASE_URL=" not in clean_txt
    assert "POSTGRES_PASSWORD=" not in clean_txt
    assert "SECRET_KEY=" not in clean_txt
    assert "vault.dpapi" in clean_txt


@pytest.mark.skipif(not vault_secrets.is_dpapi_supported(), reason="Windows DPAPI test only")
def test_settings_unseals_dpapi_vault_in_ram_and_scrubs_environ(tmp_path, monkeypatch):
    bundle = vault_secrets.generate_db_credential_bundle(5435)
    vault_secrets.seal_secrets(tmp_path, bundle)
    env_file = tmp_path / ".env"
    env_file.write_text("POSTGRES_PORT=5435\n", encoding="utf-8")

    monkeypatch.setenv("PRATHAM_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("PRATHAM_ENV_FILE", str(env_file))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)

    cfg = Settings(DEBUG=False)
    assert cfg.DATABASE_URL == bundle["DATABASE_URL"]
    assert cfg.SECRET_KEY == bundle["SECRET_KEY"]

    # Simulate main() setting temporary os.environ during bootstrap then scrubbing cleanly
    os.environ["DATABASE_URL"] = bundle["DATABASE_URL"]
    os.environ["POSTGRES_PASSWORD"] = bundle["POSTGRES_PASSWORD"]
    os.environ["SECRET_KEY"] = bundle["SECRET_KEY"]
    vault_secrets.scrub_process_environ_secrets()

    assert "DATABASE_URL" not in os.environ
    assert "POSTGRES_PASSWORD" not in os.environ
    assert "SECRET_KEY" not in os.environ


@pytest.mark.skipif(not vault_secrets.is_dpapi_supported(), reason="Windows DPAPI test only")
def test_ensure_sealed_vault_migrates_legacy_trust_to_scram_sha_256(tmp_path, monkeypatch):
    data_root = tmp_path / "appdata"
    data_dir = data_root / "data"
    logs_dir = data_root / "logs"
    pg_bin = tmp_path / "pg" / "bin"
    data_dir.mkdir(parents=True)
    logs_dir.mkdir(parents=True)
    pg_bin.mkdir(parents=True)
    pg_ctl = pg_bin / "pg_ctl.exe"
    pg_ctl.write_bytes(b"stub")
    (data_dir / "postmaster.pid").write_text("99999\n", encoding="utf-8")
    (data_dir / "postgresql.conf").write_text("port = 5433\n", encoding="utf-8")
    (data_dir / "pg_hba.conf").write_text("host all all 127.0.0.1/32 trust\n", encoding="utf-8")

    env_path = data_root / ".env"
    env_path.write_text(
        "POSTGRES_PASSWORD=LegacyPw99\n"
        "POSTGRES_PORT=5433\n"
        "DATABASE_URL=postgresql+asyncpg://postgres:LegacyPw99@127.0.0.1:5433/prashant_academy\n"
        "SECRET_KEY=" + ("b" * 64) + "\n",
        encoding="utf-8",
    )

    seen_legacy: list[str] = []
    reload_calls: list[list[str]] = []

    async def _fake_apply(pg_port: int, legacy_pw: str, bundle: dict[str, str]) -> bool:
        assert pg_port == 5433
        seen_legacy.append(legacy_pw)
        assert bundle["DB_APP_USER"] == vault_secrets.APP_DB_ROLE
        assert bundle["POSTGRES_PASSWORD"] != "LegacyPw99"
        return True

    class _OkRes:
        returncode = 0

    monkeypatch.setattr(run_server, "_apply_postgres_scram_and_roles", _fake_apply)
    monkeypatch.setattr(
        run_server.subprocess,
        "run",
        lambda cmd, **_kw: reload_calls.append(cmd) or _OkRes(),
    )

    bundle = run_server._ensure_sealed_vault_and_harden_pg(
        data_root,
        data_dir,
        5433,
        pg_ctl,
        logs_dir,
    )

    assert bundle is not None
    assert seen_legacy == ["LegacyPw99"]
    assert any("reload" in cmd for cmd in reload_calls)
    hba_txt = (data_dir / "pg_hba.conf").read_text(encoding="utf-8")
    assert "trust" not in hba_txt.lower()
    assert "127.0.0.1/32" in hba_txt and "scram-sha-256" in hba_txt
    conf_txt = (data_dir / "postgresql.conf").read_text(encoding="utf-8")
    assert "password_encryption = 'scram-sha-256'" in conf_txt
    env_after = env_path.read_text(encoding="utf-8")
    assert "LegacyPw99" not in env_after
    assert "DATABASE_URL=" not in env_after
    assert "POSTGRES_PORT=5433" in env_after
    assert vault_secrets.unseal_secrets(data_root)["SECRET_KEY"] == "b" * 64


@pytest.mark.skipif(not vault_secrets.is_dpapi_supported(), reason="Windows DPAPI test only")
def test_fresh_pg_init_places_pwfile_outside_data_dir_and_uses_scram(tmp_path, monkeypatch):
    """Ensure pg_ctl init never drops pwfile inside empty data/ dir (which causes initdb exit 1)."""
    app_root = tmp_path / "app"
    data_root = tmp_path / "appdata"
    (app_root / "pgsql" / "bin").mkdir(parents=True)
    (app_root / "pgsql" / "bin" / "postgres.exe").write_bytes(b"stub")
    (app_root / "pgsql" / "bin" / "pg_ctl.exe").write_bytes(b"stub")

    captured_cmds: list[list[str]] = []

    class _OkCompleted:
        returncode = 0
        stdout = ""
        stderr = ""

    def _fake_subproc_run(cmd, **_kw):
        captured_cmds.append(cmd)
        if len(cmd) >= 2 and cmd[1] == "init":
            # Verify data_dir has zero pre-seeded files (like .pg_init_pw_*.tmp) before initdb runs
            assert list((data_root / "data").iterdir()) == []
        return _OkCompleted()

    monkeypatch.setattr(run_server.subprocess, "run", _fake_subproc_run)
    monkeypatch.setattr(run_server, "_is_port_in_use", lambda _p: False)
    monkeypatch.setattr(run_server, "_clean_stale_pid_file", lambda _d: None)
    monkeypatch.setattr(run_server, "_run_inprocess_bootstrap", lambda *_a, **_k: None)

    handle, _port = run_server._start_embedded_postgres(
        app_root,
        tmp_path / "backend",
        data_root=data_root,
        run_bootstrap=False,
    )
    assert handle is not None
    init_calls = [c for c in captured_cmds if len(c) >= 2 and c[1] == "init"]
    assert len(init_calls) == 1
    opts = init_calls[0][-1]
    assert "-A scram-sha-256" in opts
    assert f'--pwfile="{data_root}' in opts
    assert not list(data_root.glob(".pg_init_pw_*.tmp"))
    assert vault_secrets.unseal_secrets(data_root).get("POSTGRES_PASSWORD")
