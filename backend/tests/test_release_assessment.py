# /**
#  * @file        test_release_assessment.py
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
#  * @created     2026-12-04
#  * @updated     2026-12-04
#  *
#  * @description Unit & governance tests for Enterprise Zero-Skip Release Assessment,
#  */

import json
import os
import subprocess
import sys
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.assess_release_readiness import (
    MANDATORY_TEST_SUITES,
    STATUS_BLOCKED,
    STATUS_FAIL,
    STATUS_NOT_TESTED,
    STATUS_PASS,
    _execute_suite,
    enforce_no_release_bypasses,
    evaluate_test_matrix,
    generate_build_provenance,
    generate_complete_integrity_manifest,
    run_gate0_version_schema_git,
    sha256_file,
    verify_gate2_payload,
    verify_provenance_freshness,
)


def _write_text(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_bytes(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _build_fixture_workspace_and_payload(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    payload = repo / "build_staging" / "release_payload"

    ver = "1.210.1"
    _write_text(repo / "VERSION", f"{ver}\n")
    _write_text(repo / "package.json", json.dumps({"name": "root", "version": ver}))
    _write_text(repo / "frontend" / "package.json", json.dumps({"name": "fe", "version": ver, "devDependencies": {"vite": "^8.3.8"}}))
    _write_text(repo / "frontend" / "package-lock.json", '{"lockfileVersion": 3}\n')
    _write_text(repo / "frontend" / "index.html", "<html></html>\n")
    _write_text(repo / "frontend" / "src" / "main.tsx", "export const ver = '1.210.1';\n")
    _write_text(repo / "installer" / "installer_config.json", json.dumps({"version": ver}))
    _write_text(repo / "backend" / "app" / "core" / "__init__.py", "")
    _write_text(repo / "backend" / "app" / "core" / "config.py", f'VERSION: str = "{ver}"\n')
    _write_text(repo / "backend" / "app" / "services" / "__init__.py", "")
    _write_text(repo / "backend" / "app" / "services" / "housekeeping_service.py", "def ok():\n    return 1\n")
    _write_text(repo / "backend" / "run_server.py", "print('boot')\n")
    _write_text(
        repo / "backend" / "alembic" / "versions" / "064_system_version_history.py",
        'revision = "064_system_version_history"\ndown_revision = None\n',
    )
    _write_text(repo / "installer" / "prathamone_setup.iss", f'#define MyAppVersion "{ver}"\n')
    _write_text(repo / "installer" / "src" / "PrathamOneLauncher.cs", f'[assembly: AssemblyVersion("{ver}.0")]\n')
    _write_text(repo / "installer" / "src" / "StopPrathamOne.cs", f'[assembly: AssemblyVersion("{ver}.0")]\n')

    # Populate finalized payload matching repo source modules
    _write_bytes(payload / "backend" / "app" / "core" / "config.pyd", b"COMPILED_CONFIG_PYD_V1")
    _write_bytes(payload / "backend" / "app" / "services" / "housekeeping_service.pyd", b"COMPILED_HK_PYD_V1")
    _write_bytes(payload / "backend" / "prathamone_backend.exe", b"MZ_BACKEND_EXE")
    _write_bytes(payload / "PrathamOne.exe", b"MZ_LAUNCHER_EXE")
    _write_bytes(payload / "StopPrathamOne.exe", b"MZ_STOP_EXE")
    _write_text(payload / "backend" / "alembic.ini", "[alembic]\n")
    _write_bytes(
        payload / "backend" / "integrity_manifest.json",
        json.dumps(
            {
                "app/core/config.pyd": sha256_file(payload / "backend" / "app" / "core" / "config.pyd"),
                "app/services/housekeeping_service.pyd": sha256_file(payload / "backend" / "app" / "services" / "housekeeping_service.pyd"),
            }
        ).encode("utf-8"),
    )
    _write_text(payload / "frontend" / "dist" / "index.html", "<html><body>PrathamOne</body></html>")
    _write_text(payload / "frontend" / "dist" / "assets" / "app.js", "console.log('ok');")
    for bin_name in (
        "postgres.exe",
        "initdb.exe",
        "pg_ctl.exe",
        "psql.exe",
        "pg_restore.exe",
        "vcruntime140.dll",
        "vcruntime140_1.dll",
        "msvcp140.dll",
    ):
        _write_bytes(payload / "runtime" / "datastore" / "bin" / bin_name, b"MZ_PG_BIN")
    _write_bytes(payload / "runtime" / "datastore" / "share" / "postgres.bki", b"# pg bki")
    _write_bytes(payload / "runtimes" / "win-x64" / "native" / "WebView2Loader.dll", b"MZ_WV2")
    _write_bytes(payload / "assets" / "app_icon.ico", b"ICO")

    return repo, payload


def test_gate0_version_alembic_and_dirty_git_enforcement(tmp_path):
    """Gate 0 validates version parity, single linear Alembic head, and rejects dirty git state in production mode."""
    repo, _ = _build_fixture_workspace_and_payload(tmp_path)

    clean_res = run_gate0_version_schema_git(repo_root=repo, mode="production", git_status_lines=[])
    assert clean_res["status"] == STATUS_PASS
    assert clean_res["resolved_version"] == "1.210.1"
    assert clean_res["alembic_heads"] == ["064_system_version_history"]

    dirty_prod = run_gate0_version_schema_git(repo_root=repo, mode="production", git_status_lines=[" M backend/run_server.py"])
    assert dirty_prod["status"] == STATUS_FAIL
    assert any("Dirty/untracked" in err for err in dirty_prod["errors"])

    # Mismatch between VERSION and frontend/package.json fails Gate 0
    _write_text(repo / "VERSION", "1.999.0\n")
    mismatch = run_gate0_version_schema_git(repo_root=repo, mode="production", git_status_lines=[])
    assert mismatch["status"] == STATUS_FAIL
    assert any("VERSION" in err for err in mismatch["errors"])


def test_stale_binary_source_hash_rejected_even_with_newer_mtime(tmp_path):
    """(a) Gate 1/2 cryptographic provenance rejects compiled binaries whose source SHA-256 changed, regardless of mtime."""
    repo, payload = _build_fixture_workspace_and_payload(tmp_path)

    prov = generate_build_provenance(
        repo_root=repo,
        payload_dir=payload,
        build_configuration="production",
        toolchain_versions={"cython": "3.0.0", "nuitka": "4.3.5", "csc": "csc 4.8 (C# 5)", "node": "v22", "vite": "8.3.8", "iscc": "6.7.3"},
    )
    generate_complete_integrity_manifest(
        payload_dir=payload,
        provenance=prov,
        version="1.210.1",
        git_commit_sha=prov["git_commit_sha"],
        build_configuration="production",
    )

    assert verify_provenance_freshness(prov, repo_root=repo, payload_dir=payload, mode="staging") == []
    assert verify_gate2_payload(repo_root=repo, payload_dir=payload, mode="staging")["status"] == STATUS_PASS

    # Modify source file WITHOUT recompiling .pyd, and force binary mtime newer than source to prove hash-based check
    hk_src = repo / "backend" / "app" / "services" / "housekeeping_service.py"
    hk_pyd = payload / "backend" / "app" / "services" / "housekeeping_service.pyd"
    hk_src.write_text("def ok():\n    return 999  # edited without recompile\n", encoding="utf-8")
    src_mtime = hk_src.stat().st_mtime
    os.utime(hk_pyd, (src_mtime + 3600, src_mtime + 3600))

    stale_errors = verify_provenance_freshness(prov, repo_root=repo, payload_dir=payload, mode="staging")
    assert any("Stale compiled artifact" in e and "housekeeping_service.pyd" in e for e in stale_errors)

    g2_after = verify_gate2_payload(repo_root=repo, payload_dir=payload, mode="staging")
    assert g2_after["status"] == STATUS_FAIL
    assert any("Stale compiled artifact" in e for e in g2_after["errors"])


def test_gate2_detects_stray_uncompiled_py_missing_pyd_and_tampered_files(tmp_path):
    """(b) Gate 2 detects unexpected/stray files, uncompiled .py in protected backend/app/, missing .pyd, and tampered hashes."""
    repo, payload = _build_fixture_workspace_and_payload(tmp_path)
    prov = generate_build_provenance(
        repo_root=repo,
        payload_dir=payload,
        build_configuration="production",
        toolchain_versions={"cython": "3.0.0"},
    )
    generate_complete_integrity_manifest(
        payload_dir=payload,
        provenance=prov,
        version="1.210.1",
        git_commit_sha=prov["git_commit_sha"],
        build_configuration="production",
    )
    assert verify_gate2_payload(repo_root=repo, payload_dir=payload, mode="staging")["status"] == STATUS_PASS

    # 1. Inject stray undeclared file
    stray = _write_text(payload / "stray_debug_notes.txt", "should not exist")
    res_stray = verify_gate2_payload(repo_root=repo, payload_dir=payload, mode="staging")
    assert res_stray["status"] == STATUS_FAIL
    assert any("Unexpected / stray file" in e and "stray_debug_notes.txt" in e for e in res_stray["errors"])
    stray.unlink()

    # 2. Inject uncompiled .py file inside protected backend/app/services/ and entrypoint run_server.py
    leaked_py = _write_text(payload / "backend" / "app" / "services" / "leaked_secret.py", "x = 1")
    leaked_entry = _write_text(payload / "backend" / "run_server.py", "print('uncompiled')")
    res_py = verify_gate2_payload(repo_root=repo, payload_dir=payload, mode="staging")
    assert res_py["status"] == STATUS_FAIL
    assert any("Uncompiled/prohibited Python source" in e and "leaked_secret.py" in e for e in res_py["errors"])
    assert any("backend/run_server.py" in e for e in res_py["errors"])
    leaked_py.unlink()
    leaked_entry.unlink()

    # 3. Byte-for-byte tampering of frontend asset
    _write_text(payload / "frontend" / "dist" / "index.html", "<html>TAMPERED</html>")
    res_mod = verify_gate2_payload(repo_root=repo, payload_dir=payload, mode="staging")
    assert res_mod["status"] == STATUS_FAIL
    assert any("Modified file SHA-256 mismatch" in e and "frontend/dist/index.html" in e for e in res_mod["errors"])


def test_manifest_never_contains_self_checksum(tmp_path):
    """(c) integrity_manifest.json must exclude itself and store its digest separately in integrity_manifest.sha256 & provenance."""
    repo, payload = _build_fixture_workspace_and_payload(tmp_path)
    prov = generate_build_provenance(
        repo_root=repo,
        payload_dir=payload,
        build_configuration="production",
        toolchain_versions={"cython": "3.0.0"},
    )
    manifest, manifest_sha = generate_complete_integrity_manifest(
        payload_dir=payload,
        provenance=prov,
        version="1.210.1",
        git_commit_sha=prov["git_commit_sha"],
        build_configuration="production",
    )

    assert "integrity_manifest.json" not in manifest["files"]
    assert "integrity_manifest.sha256" not in manifest["files"]
    assert "build_provenance.json" not in manifest["files"]
    assert (payload / "integrity_manifest.sha256").read_text(encoding="utf-8").startswith(manifest_sha)
    assert json.loads((payload / "build_provenance.json").read_text(encoding="utf-8"))["integrity_manifest_sha256"] == manifest_sha

    # Explicitly verify Gate 2 rejects a manifest tampered to contain a self-referential checksum
    tampered = dict(manifest)
    tampered["files"] = dict(manifest["files"])
    tampered["files"]["integrity_manifest.json"] = {"sha256": manifest_sha, "size_bytes": 100}
    manifest_file = payload / "integrity_manifest.json"
    manifest_file.write_text(json.dumps(tampered, indent=2), encoding="utf-8")
    new_sha = sha256_file(manifest_file)
    (payload / "integrity_manifest.sha256").write_text(f"{new_sha} *integrity_manifest.json\n", encoding="utf-8")

    res_self = verify_gate2_payload(repo_root=repo, payload_dir=payload, mode="staging")
    assert res_self["status"] == STATUS_FAIL
    assert any("Self-referential checksum violation" in e for e in res_self["errors"])


def test_gate3_matrix_blocks_on_blocked_not_tested_or_skipped_tests(tmp_path):
    """(d) Gate 3 matrix requires 100% PASS with zero skips, zero BLOCKED, zero NOT TESTED, and blocks -k filtering."""
    full_pass_matrix = {
        suite: {"name": suite, "status": STATUS_PASS, "skipped_count": 0, "details": "ok"}
        for suite in MANDATORY_TEST_SUITES
    }
    ok_eval = evaluate_test_matrix(full_pass_matrix, mode="production")
    assert ok_eval["overall_status"] == STATUS_PASS
    assert ok_eval["release_allowed"] is True

    # 1. Missing suite -> NOT TESTED -> blocked
    missing_matrix = dict(full_pass_matrix)
    del missing_matrix["frontend_vitest_footer"]
    res_missing = evaluate_test_matrix(missing_matrix, mode="production")
    assert res_missing["release_allowed"] is False
    assert res_missing["test_matrix"]["frontend_vitest_footer"]["status"] == STATUS_NOT_TESTED

    # 2. Any suite with skipped_count > 0 -> downgraded to BLOCKED -> blocked
    skip_matrix = dict(full_pass_matrix)
    skip_matrix["backend_pytest"] = {"name": "backend_pytest", "status": STATUS_PASS, "skipped_count": 2, "details": "2 skipped"}
    res_skip = evaluate_test_matrix(skip_matrix, mode="production")
    assert res_skip["release_allowed"] is False
    assert res_skip["test_matrix"]["backend_pytest"]["status"] == STATUS_BLOCKED

    # 3. Any suite explicitly BLOCKED -> blocked
    blk_matrix = dict(full_pass_matrix)
    blk_matrix["frontend_typecheck"] = {"name": "frontend_typecheck", "status": STATUS_BLOCKED, "skipped_count": 0, "details": "timeout"}
    res_blk = evaluate_test_matrix(blk_matrix, mode="production")
    assert res_blk["release_allowed"] is False
    assert res_blk["overall_status"] == STATUS_BLOCKED

    # 4. -k exclusion or pytest "1 skipped" in _execute_suite marks suite BLOCKED
    k_res = _execute_suite("backend_pytest", ["pytest", "-k", "subset"], cwd=tmp_path, detect_skips=True)
    assert k_res["status"] == STATUS_BLOCKED

    fake_skip_runner = lambda cmd, cwd, timeout: (0, "10 passed, 1 skipped in 1.2s", "", 1.2, False)
    parsed_skip_res = _execute_suite(
        "backend_pytest",
        ["pytest", "tests/test_housekeeping.py"],
        cwd=tmp_path,
        detect_skips=True,
        runner=fake_skip_runner,
    )
    assert parsed_skip_res["status"] == STATUS_BLOCKED
    assert parsed_skip_res["skipped_count"] == 1


def test_bypass_flags_rejected_in_production_and_cli_entrypoints():
    """(e) --skip-gate1, --skip-gate2, --skip-tests, and --skip-frontend are hard-blocked in production/--archive-release mode."""
    for kwargs in (
        {"mode": "production", "skip_gate1": True},
        {"mode": "production", "skip_gate2": True},
        {"mode": "production", "skip_tests": True},
        {"mode": "production", "skip_frontend": True},
        {"mode": "staging", "archive_release": True, "skip_gate1": True},
        {"mode": "staging", "archive_release": True, "skip_gate2": True},
        {"mode": "staging", "archive_release": True, "skip_tests": True},
    ):
        with pytest.raises(RuntimeError, match="RELEASE BYPASS BLOCKED"):
            enforce_no_release_bypasses(**kwargs)

    # Real CLI subprocess invocations must immediately exit non-zero before executing any gate
    r_assess = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "assess_release_readiness.py"), "--mode", "production", "--skip-gate1"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert r_assess.returncode != 0
    assert "RELEASE BYPASS BLOCKED" in (r_assess.stderr + r_assess.stdout)

    for bypass in ("--skip-gate1", "--skip-gate2", "--skip-tests"):
        r_build = subprocess.run(
            [sys.executable, str(REPO_ROOT / "build_staging" / "build_release.py"), "--archive-release", bypass],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert r_build.returncode != 0
        assert "RELEASE BYPASS BLOCKED" in (r_build.stderr + r_build.stdout)


def test_cli_diagnostic_flags_handle_unconfigured_data_root_while_server_enforces_db(tmp_path):
    """Gate 4 smoke probes (--integrity-check / --discover-backups) must emit JSON on empty DATA_ROOT without relaxing normal server security."""
    clean_env = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "SECRET_KEY", "PRATHAM_CLI_DIAGNOSTIC")}
    clean_env["PRATHAM_DATA_ROOT"] = str(tmp_path)
    clean_env["DEBUG"] = "false"

    # Normal import without PRATHAM_CLI_DIAGNOSTIC=1 and empty DATABASE_URL must fail fast
    r_fail = subprocess.run(
        [sys.executable, "-c", "import app.core.config"],
        cwd=str(tmp_path),
        env={**clean_env, "PYTHONPATH": str(REPO_ROOT / "backend")},
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert r_fail.returncode != 0
    assert "FATAL: DATABASE_URL is not configured" in (r_fail.stderr + r_fail.stdout)

    # Diagnostic CLI flags on unconfigured DATA_ROOT must emit valid JSON payloads
    r_disc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "backend" / "run_server.py"), "--discover-backups", "--data-root", str(tmp_path)],
        cwd=str(tmp_path),
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert r_disc.returncode == 0, r_disc.stderr + r_disc.stdout
    disc_json = json.loads(r_disc.stdout)
    assert "running_version" in disc_json and "backups" in disc_json

    r_int = subprocess.run(
        [sys.executable, str(REPO_ROOT / "backend" / "run_server.py"), "--integrity-check", "--data-root", str(tmp_path)],
        cwd=str(tmp_path),
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    int_json = json.loads(r_int.stdout)
    assert "recommendation" in int_json

