#!/usr/bin/env python3
# /**
#  * @file        assess_release_readiness.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts.assess_release_readiness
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
#  * @description Enterprise Zero-Skip Release Assessment & Cryptographic Provenance Engine
#  */

from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PAYLOAD_DIR = REPO_ROOT / "build_staging" / "release_payload"
DEFAULT_PROVENANCE_PATH = DEFAULT_PAYLOAD_DIR / "build_provenance.json"
DEFAULT_ASSESSMENT_REPORT_PATH = REPO_ROOT / "build_staging" / "release_assessment_report.json"

STATUS_PASS = "PASS"
STATUS_FAIL = "FAIL"
STATUS_BLOCKED = "BLOCKED"
STATUS_NOT_TESTED = "NOT TESTED"
VALID_TEST_STATUSES = {STATUS_PASS, STATUS_FAIL, STATUS_BLOCKED, STATUS_NOT_TESTED}

PROVENANCE_METADATA_FILES = {
    "build_provenance.json",
    "integrity_manifest.json",
    "integrity_manifest.sha256",
    "release_assessment_report.json",
}

MANDATORY_TEST_SUITES: tuple[str, ...] = (
    "manage_headers",
    "docs_validate",
    "verify_release_policy",
    "alembic_linear_head",
    "backend_pytest",
    "frontend_typecheck",
    "frontend_build_hygiene",
    "frontend_vitest_footer",
    "frontend_vitest_housekeeping",
    "csharp_launcher_static_guards",
)

BYPASS_FLAGS: tuple[str, ...] = (
    "--skip-gate1",
    "--skip-gate2",
    "--skip-tests",
    "--skip-frontend",
)


def sha256_file(file_path: Path) -> str:
    """Compute lowercase hexadecimal SHA-256 digest using chunked streaming."""
    h = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _run_cmd(
    cmd: list[str],
    *,
    cwd: Path,
    timeout: int = 300,
    env: Optional[dict[str, str]] = None,
) -> tuple[int, str, str, float, bool]:
    """Execute a subprocess safely without shell=True and return (rc, stdout, stderr, duration_s, timed_out)."""
    t0 = time.time()
    try:
        res = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return res.returncode, res.stdout or "", res.stderr or "", round(time.time() - t0, 3), False
    except FileNotFoundError as exc:
        return 127, "", f"Tool unavailable: {exc}", round(time.time() - t0, 3), False
    except subprocess.TimeoutExpired as exc:
        out_s = (exc.stdout or "") if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", "replace")
        err_s = (exc.stderr or "") if isinstance(exc.stderr, str) else (exc.stderr or b"").decode("utf-8", "replace")
        return 124, out_s, f"Timed out after {timeout}s. {err_s}".strip(), round(time.time() - t0, 3), True


def collect_git_head(repo_root: Path = REPO_ROOT) -> str:
    rc, out, _err, _dur, _to = _run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_root, timeout=15)
    return out.strip() if rc == 0 and out.strip() else "UNKNOWN"


def collect_git_status_porcelain(repo_root: Path = REPO_ROOT) -> tuple[int, list[str], str]:
    rc, out, err, _dur, _to = _run_cmd(["git", "status", "--porcelain"], cwd=repo_root, timeout=15)
    lines = [line for line in out.splitlines() if line.strip()] if rc == 0 else []
    return rc, lines, err.strip()


def extract_single_alembic_head(repo_root: Path = REPO_ROOT) -> tuple[bool, list[str], str]:
    """Verify single linear Alembic migration head strictly via AST DAG analysis."""
    versions_dir = repo_root / "backend" / "alembic" / "versions"
    if not versions_dir.is_dir():
        return False, [], f"Missing Alembic versions directory: {versions_dir}"

    version_files = sorted(versions_dir.glob("*.py"))
    if not version_files:
        return False, [], "No Alembic migration files found."

    revs: set[str] = set()
    down_revs: set[str] = set()
    for vf in version_files:
        try:
            tree = ast.parse(vf.read_text(encoding="utf-8"), filename=str(vf))
        except Exception as exc:
            return False, [], f"Failed parsing Alembic migration {vf.name}: {exc}"

        for node in tree.body:
            target_id = None
            val_node = None
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                target_id = node.targets[0].id
                val_node = node.value
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                target_id = node.target.id
                val_node = node.value

            if target_id == "revision" and isinstance(val_node, ast.Constant) and isinstance(val_node.value, str):
                revs.add(val_node.value)
            elif target_id == "down_revision" and val_node is not None:
                if isinstance(val_node, ast.Constant) and isinstance(val_node.value, str):
                    down_revs.add(val_node.value)
                elif isinstance(val_node, (ast.Tuple, ast.List)):
                    for elt in val_node.elts:
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                            down_revs.add(elt.value)

    heads = sorted(revs - down_revs)
    if len(heads) != 1:
        return False, heads, f"Expected exactly 1 linear Alembic head, found {len(heads)}: {heads}"
    return True, heads, f"Single linear Alembic head verified: {heads[0]} ({len(version_files)} revisions)"


def _find_csc_exe() -> Optional[str]:
    for cand in (
        shutil.which("csc"),
        r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe",
        r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe",
    ):
        if cand and Path(cand).is_file():
            return str(cand)
    return None


def _find_iscc_exe() -> Optional[str]:
    for cand in (
        shutil.which("ISCC"),
        shutil.which("iscc"),
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe"),
    ):
        if cand and Path(cand).is_file():
            return str(cand)
    return None


def get_python_abi_metadata() -> dict[str, str]:
    impl_tag = getattr(sys.implementation, "cache_tag", "") or f"cp{sys.version_info.major}{sys.version_info.minor}"
    ext_suffix = sysconfig.get_config_var("EXT_SUFFIX") or ""
    plat_tag = sysconfig.get_platform().replace("-", "_")
    abi_tag = f"{impl_tag}-{plat_tag}"
    return {
        "version": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": sysconfig.get_platform(),
        "ext_suffix": str(ext_suffix),
        "abi_tag": abi_tag,
    }


def get_toolchain_versions(repo_root: Path = REPO_ROOT) -> dict[str, str]:
    """Capture deterministic versions for Cython, Nuitka/PyInstaller, csc.exe, Node/Vite, and ISCC.exe."""
    versions: dict[str, str] = {}

    for pkg_name, key in (("Cython", "cython"), ("nuitka", "nuitka"), ("PyInstaller", "pyinstaller")):
        try:
            mod = __import__(pkg_name)
            versions[key] = str(getattr(mod, "__version__", "installed"))
        except Exception:
            versions[key] = "not_installed"

    csc = _find_csc_exe()
    if csc:
        rc, out, err, _dur, _to = _run_cmd([csc, "/nologo", "/?"], cwd=repo_root, timeout=10)
        rc2, v_out, v_err, _d2, _t2 = _run_cmd([csc], cwd=repo_root, timeout=10)
        combined = f"{v_out}\n{v_err}\n{out}\n{err}"
        m = re.search(r"Compiler version\s+([0-9.]+)", combined)
        versions["csc"] = f"csc {m.group(1)} (C# 5)" if m else "installed"
    else:
        versions["csc"] = "not_found"

    rc_node, out_node, _en, _dn, _tn = _run_cmd(["node", "--version"], cwd=repo_root, timeout=10)
    versions["node"] = out_node.strip() if rc_node == 0 else "not_found"

    vite_ver = "unknown"
    fe_pkg = repo_root / "frontend" / "package.json"
    if fe_pkg.is_file():
        try:
            data = json.loads(fe_pkg.read_text(encoding="utf-8"))
            vite_ver = str((data.get("devDependencies") or {}).get("vite") or vite_ver)
        except Exception:
            pass
    versions["vite"] = vite_ver

    iscc = _find_iscc_exe()
    if iscc:
        rc_i, out_i, err_i, _di, _ti = _run_cmd([iscc], cwd=repo_root, timeout=10)
        m_i = re.search(r"Inno Setup\s+([0-9.]+)", f"{out_i}\n{err_i}")
        versions["iscc"] = f"Inno Setup {m_i.group(1)}" if m_i else "installed"
    else:
        versions["iscc"] = "not_found"

    return versions


def _collect_version_sources(repo_root: Path) -> dict[str, str]:
    versions: dict[str, str] = {}

    version_txt = repo_root / "VERSION"
    if version_txt.is_file():
        versions["VERSION"] = version_txt.read_text(encoding="utf-8").strip().splitlines()[0].strip()

    pkg_file = repo_root / "package.json"
    if pkg_file.is_file():
        versions["package.json"] = str(json.loads(pkg_file.read_text(encoding="utf-8")).get("version", ""))

    fe_pkg = repo_root / "frontend" / "package.json"
    if fe_pkg.is_file():
        versions["frontend/package.json"] = str(json.loads(fe_pkg.read_text(encoding="utf-8")).get("version", ""))

    inst_cfg = repo_root / "installer" / "installer_config.json"
    if inst_cfg.is_file():
        versions["installer/installer_config.json"] = str(json.loads(inst_cfg.read_text(encoding="utf-8")).get("version", ""))

    cfg_py = repo_root / "backend" / "app" / "core" / "config.py"
    if cfg_py.is_file():
        m = re.search(r'VERSION:\s*str\s*=\s*"([^"]+)"', cfg_py.read_text(encoding="utf-8"))
        versions["backend/app/core/config.py"] = m.group(1) if m else ""

    rel_man = repo_root / "backend" / "app" / "release_manifest.json"
    if rel_man.is_file():
        versions["backend/app/release_manifest.json"] = str(json.loads(rel_man.read_text(encoding="utf-8")).get("version", ""))

    iss_file = repo_root / "installer" / "prathamone_setup.iss"
    if iss_file.is_file():
        m = re.search(r'#define\s+MyAppVersion\s+"([^"]+)"', iss_file.read_text(encoding="utf-8"))
        versions["installer/prathamone_setup.iss"] = m.group(1) if m else ""

    for cs_rel in ("installer/src/PrathamOneLauncher.cs", "installer/src/StopPrathamOne.cs"):
        cs_path = repo_root / cs_rel
        if cs_path.is_file():
            m = re.search(r'\[assembly:\s*AssemblyVersion\("([^"]+)"\)\]', cs_path.read_text(encoding="utf-8"))
            versions[cs_rel] = ".".join(m.group(1).split(".")[:3]) if m else ""

    return versions


def run_gate0_version_schema_git(
    *,
    repo_root: Path = REPO_ROOT,
    mode: str = "production",
    git_status_lines: Optional[list[str]] = None,
) -> dict[str, Any]:
    """Gate 0: Enforce synchronized version, linear Alembic head, and clean Git state in production mode."""
    errors: list[str] = []
    warnings: list[str] = []

    versions = _collect_version_sources(repo_root)
    distinct_versions = {v for v in versions.values() if v}
    if not versions or any(not v for v in versions.values()) or len(distinct_versions) != 1:
        errors.append(f"Version parity mismatch across manifests: {versions}")

    if (repo_root / "VERSION").is_file() and (repo_root / "frontend" / "package.json").is_file():
        if versions.get("VERSION") != versions.get("frontend/package.json"):
            errors.append("VERSION file does not match frontend/package.json.")

    if (repo_root / "installer" / "installer_config.json").is_file() and (repo_root / "frontend" / "package.json").is_file():
        if versions.get("installer/installer_config.json") != versions.get("frontend/package.json"):
            errors.append("installer/installer_config.json version does not match frontend/package.json.")

    alembic_ok, heads, alembic_msg = extract_single_alembic_head(repo_root)
    if not alembic_ok:
        errors.append(alembic_msg)
    else:
        head_match = re.match(r"^(\d+)_", heads[0])
        if head_match and int(head_match.group(1)) < 64:
            errors.append(f"Alembic head {heads[0]} precedes minimum 064_system_version_history.")

    if git_status_lines is None:
        rc_git, dirty_lines, err_git = collect_git_status_porcelain(repo_root)
        if rc_git != 0:
            if mode == "production":
                errors.append(f"Unable to verify clean git workspace: {err_git}")
            else:
                warnings.append(f"git status unavailable: {err_git}")
            dirty_lines = []
    else:
        dirty_lines = [line for line in git_status_lines if line.strip()]

    if dirty_lines:
        msg = f"Dirty/untracked files detected in git workspace ({len(dirty_lines)} item(s)): {dirty_lines[:10]}"
        if mode == "production":
            errors.append(msg)
        else:
            warnings.append(msg)

    status = STATUS_PASS if not errors else STATUS_FAIL
    return {
        "gate": "Gate 0",
        "status": status,
        "mode": mode,
        "versions": versions,
        "resolved_version": next(iter(distinct_versions), ""),
        "alembic_heads": heads,
        "alembic_message": alembic_msg,
        "git_head": collect_git_head(repo_root),
        "git_dirty_count": len(dirty_lines),
        "git_dirty_entries": dirty_lines,
        "errors": errors,
        "warnings": warnings,
    }


def _collect_source_fingerprints(repo_root: Path) -> dict[str, str]:
    """Collect deterministic SHA-256 hashes for all tracked Python, C#, Inno Setup, and Frontend source files."""
    files: list[Path] = []
    for single_rel in (
        "backend/run_server.py",
        "backend/seed.py",
        "backend/alembic.ini",
        "installer/prathamone_setup.iss",
        "frontend/index.html",
        "frontend/package.json",
    ):
        p = repo_root / single_rel
        if p.is_file():
            files.append(p)

    for glob_base, pattern in (
        (repo_root / "backend" / "app", "*.py"),
        (repo_root / "backend" / "alembic", "*.py"),
        (repo_root / "installer" / "src", "*.cs"),
        (repo_root / "frontend" / "src", "*"),
    ):
        if not glob_base.is_dir():
            continue
        for item in glob_base.rglob(pattern):
            if not item.is_file():
                continue
            if "__pycache__" in item.parts or item.suffix.lower() in {".pyc", ".pyo"}:
                continue
            if glob_base.name == "src" and item.parent.parent.name == "frontend":
                if item.suffix.lower() not in {".ts", ".tsx", ".js", ".jsx", ".css", ".json"}:
                    continue
            files.append(item)

    for cfg_item in (repo_root / "frontend").glob("tsconfig*.json"):
        if cfg_item.is_file():
            files.append(cfg_item)
    for vite_cfg in (repo_root / "frontend").glob("vite.config.*"):
        if vite_cfg.is_file():
            files.append(vite_cfg)

    fingerprints: dict[str, str] = {}
    for fp in sorted(set(files), key=lambda p: p.relative_to(repo_root).as_posix().lower()):
        rel = fp.relative_to(repo_root).as_posix()
        fingerprints[rel] = sha256_file(fp)
    return fingerprints


def _collect_compiled_binary_fingerprints(
    repo_root: Path,
    payload_dir: Path,
    source_fingerprints: dict[str, str],
) -> dict[str, dict[str, str]]:
    """Map compiled .pyd, backend executable, and C# shell binaries to SHA-256 + source SHA-256 provenance."""
    compiled: dict[str, dict[str, str]] = {}

    for sub in ("app/core", "app/services"):
        sub_dir = payload_dir / "backend" / sub
        if not sub_dir.is_dir():
            continue
        for pyd in sorted(sub_dir.glob("*.pyd")):
            rel_payload = pyd.relative_to(payload_dir).as_posix()
            stem = pyd.name.split(".")[0]
            src_rel = f"backend/{sub}/{stem}.py"
            src_file = repo_root / src_rel
            src_sha = source_fingerprints.get(src_rel) or (sha256_file(src_file) if src_file.is_file() else "")
            compiled[rel_payload] = {
                "sha256": sha256_file(pyd),
                "source_path": src_rel,
                "source_sha256": src_sha,
            }

    backend_exe = payload_dir / "backend" / "prathamone_backend.exe"
    if backend_exe.is_file():
        entry_rel = "backend/run_server.py"
        entry_file = repo_root / entry_rel
        compiled["backend/prathamone_backend.exe"] = {
            "sha256": sha256_file(backend_exe),
            "source_path": entry_rel,
            "source_sha256": source_fingerprints.get(entry_rel) or (sha256_file(entry_file) if entry_file.is_file() else ""),
        }

    launcher_pairs = (
        (("PrathamOneLauncher.exe", "PrathamOne.exe"), "installer/src/PrathamOneLauncher.cs", "PrathamOneLauncher.exe"),
        (("StopPrathamOne.exe",), "installer/src/StopPrathamOne.cs", "StopPrathamOne.exe"),
    )
    for exe_names, src_rel, logical_name in launcher_pairs:
        src_file = repo_root / src_rel
        src_sha = source_fingerprints.get(src_rel) or (sha256_file(src_file) if src_file.is_file() else "")
        for exe_name in exe_names:
            exe_path = payload_dir / exe_name
            if exe_path.is_file():
                compiled[exe_name] = {
                    "sha256": sha256_file(exe_path),
                    "source_path": src_rel,
                    "source_sha256": src_sha,
                    "logical_name": logical_name,
                }

    return compiled


def collect_payload_inventory(payload_dir: Path) -> dict[str, dict[str, Any]]:
    """Build deterministic inventory of all non-manifest payload files inside release_payload/."""
    inventory: dict[str, dict[str, Any]] = {}
    if not payload_dir.is_dir():
        return inventory
    for item in sorted(payload_dir.rglob("*"), key=lambda p: p.relative_to(payload_dir).as_posix().lower()):
        if not item.is_file():
            continue
        rel = item.relative_to(payload_dir).as_posix()
        if rel in PROVENANCE_METADATA_FILES:
            continue
        inventory[rel] = {
            "sha256": sha256_file(item),
            "size_bytes": item.stat().st_size,
        }
    return inventory


def generate_build_provenance(
    *,
    repo_root: Path = REPO_ROOT,
    payload_dir: Path = DEFAULT_PAYLOAD_DIR,
    build_configuration: str = "production",
    output_path: Optional[Path] = None,
    integrity_manifest_sha256: Optional[str] = None,
    toolchain_versions: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    """Gate 1 Provenance: Generate deterministic build_provenance.json with full source & binary hashes."""
    source_fingerprints = _collect_source_fingerprints(repo_root)
    compiled_binary_fingerprints = _collect_compiled_binary_fingerprints(repo_root, payload_dir, source_fingerprints)
    lockfile = repo_root / "frontend" / "package-lock.json"
    inventory = collect_payload_inventory(payload_dir)

    provenance: dict[str, Any] = {
        "schema_version": "1.0.0",
        "product": "PrathamOne EduOS",
        "edition": "Coaching Institute Edition",
        "git_commit_sha": collect_git_head(repo_root),
        "build_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "build_configuration": build_configuration,
        "python_version_and_abi": get_python_abi_metadata(),
        "toolchain_versions": toolchain_versions if toolchain_versions is not None else get_toolchain_versions(repo_root),
        "frontend_lockfile_sha256": sha256_file(lockfile) if lockfile.is_file() else "",
        "source_fingerprints": source_fingerprints,
        "compiled_binary_fingerprints": compiled_binary_fingerprints,
        "payload_inventory": inventory,
        "integrity_manifest_sha256": integrity_manifest_sha256 or "",
    }

    target_out = output_path or (payload_dir / "build_provenance.json")
    target_out.parent.mkdir(parents=True, exist_ok=True)
    target_out.write_text(json.dumps(provenance, indent=2, sort_keys=True), encoding="utf-8")
    return provenance


def verify_provenance_freshness(
    provenance: dict[str, Any],
    *,
    repo_root: Path = REPO_ROOT,
    payload_dir: Path = DEFAULT_PAYLOAD_DIR,
    mode: str = "production",
) -> list[str]:
    """Reject any stale, mismatched, or untraceable compiled artifact via cryptographic source SHA-256 comparison."""
    errors: list[str] = []
    if not isinstance(provenance, dict):
        return ["Invalid build_provenance.json payload (expected JSON object)."]

    compiled = provenance.get("compiled_binary_fingerprints")
    if not isinstance(compiled, dict) or not compiled:
        return ["Missing compiled_binary_fingerprints in build_provenance.json."]

    if mode == "production":
        cur_head = collect_git_head(repo_root)
        prov_head = str(provenance.get("git_commit_sha") or "")
        if cur_head != "UNKNOWN" and prov_head and prov_head != cur_head:
            errors.append(
                f"Stale git commit provenance: build recorded {prov_head}, workspace HEAD is {cur_head}."
            )

    for rel_bin, meta in sorted(compiled.items()):
        if not isinstance(meta, dict):
            errors.append(f"Invalid compiled binary record for {rel_bin}.")
            continue
        bin_path = payload_dir / rel_bin
        if not bin_path.is_file():
            errors.append(f"Provenance compiled artifact missing on disk: {rel_bin}")
            continue
        actual_bin_sha = sha256_file(bin_path)
        expected_bin_sha = str(meta.get("sha256") or "").lower()
        if not expected_bin_sha or actual_bin_sha != expected_bin_sha:
            errors.append(
                f"Compiled artifact SHA-256 mismatch for {rel_bin} (expected {expected_bin_sha}, got {actual_bin_sha})."
            )

        src_rel = str(meta.get("source_path") or "").strip()
        recorded_src_sha = str(meta.get("source_sha256") or "").lower()
        if not src_rel or not recorded_src_sha:
            errors.append(f"Untraceable compiled artifact {rel_bin}: missing source_path or source_sha256.")
            continue
        src_file = repo_root / src_rel
        if not src_file.is_file():
            errors.append(f"Missing workspace source '{src_rel}' referenced by compiled artifact {rel_bin}.")
            continue
        current_src_sha = sha256_file(src_file)
        if recorded_src_sha != current_src_sha:
            errors.append(
                f"Stale compiled artifact {rel_bin}: built from {src_rel} SHA {recorded_src_sha[:12]}, "
                f"but current workspace source SHA is {current_src_sha[:12]}."
            )

    # Also verify no compiled binary on disk was left untracked in compiled_binary_fingerprints
    on_disk_compiled: set[str] = set()
    for sub in ("app/core", "app/services"):
        sub_dir = payload_dir / "backend" / sub
        if sub_dir.is_dir():
            for pyd in sub_dir.glob("*.pyd"):
                on_disk_compiled.add(pyd.relative_to(payload_dir).as_posix())
    for extra_bin in ("backend/prathamone_backend.exe", "PrathamOne.exe", "PrathamOneLauncher.exe", "StopPrathamOne.exe"):
        if (payload_dir / extra_bin).is_file():
            on_disk_compiled.add(extra_bin)

    for untraceable in sorted(on_disk_compiled - set(compiled.keys())):
        errors.append(f"Untraceable compiled binary on disk absent from build_provenance.json: {untraceable}")

    return errors


def _classify_payload_file(rel_posix: str) -> str:
    if rel_posix.startswith("backend/app/") and rel_posix.endswith(".pyd"):
        return "protected_extension"
    if rel_posix.startswith("backend/"):
        return "backend_runtime"
    if rel_posix.startswith("frontend/dist/"):
        return "frontend_dist"
    if rel_posix.startswith("runtime/datastore/"):
        return "datastore_runtime"
    if rel_posix.startswith("runtimes/"):
        return "webview2_runtime"
    return "root_or_support"


def generate_complete_integrity_manifest(
    *,
    payload_dir: Path = DEFAULT_PAYLOAD_DIR,
    provenance: Optional[dict[str, Any]] = None,
    provenance_path: Optional[Path] = None,
    version: str = "",
    git_commit_sha: str = "",
    build_configuration: str = "production",
) -> tuple[dict[str, Any], str]:
    """
    Gate 2: Write complete non-self-referential payload integrity_manifest.json and standalone integrity_manifest.sha256.
    """
    inventory = collect_payload_inventory(payload_dir)
    files_map: dict[str, dict[str, Any]] = {}
    for rel, info in inventory.items():
        # Strictly guarantee top-level metadata manifests never self-reference themselves
        if rel in PROVENANCE_METADATA_FILES or rel.lstrip("./") in {"integrity_manifest.json", "integrity_manifest.sha256"}:
            continue
        files_map[rel] = {
            "sha256": info["sha256"],
            "size_bytes": info["size_bytes"],
            "category": _classify_payload_file(rel),
        }

    manifest: dict[str, Any] = {
        "schema_version": "1.0.0",
        "product": "PrathamOne EduOS",
        "build_version": version,
        "git_commit_sha": git_commit_sha,
        "build_configuration": build_configuration,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "file_count": len(files_map),
        "files": files_map,
    }

    manifest_path = payload_dir / "integrity_manifest.json"
    serialized = json.dumps(manifest, indent=2, sort_keys=True)
    manifest_path.write_text(serialized, encoding="utf-8")
    manifest_sha = sha256_file(manifest_path)

    sha_file = payload_dir / "integrity_manifest.sha256"
    sha_file.write_text(f"{manifest_sha} *integrity_manifest.json\n", encoding="utf-8")

    if provenance is not None:
        provenance["integrity_manifest_sha256"] = manifest_sha
        prov_out = provenance_path or (payload_dir / "build_provenance.json")
        prov_out.write_text(json.dumps(provenance, indent=2, sort_keys=True), encoding="utf-8")

    return manifest, manifest_sha


def _check_required_payload_paths(payload_dir: Path) -> list[str]:
    errors: list[str] = []
    required_dirs = (
        "assets",
        "backend",
        "backend/app/core",
        "backend/app/services",
        "frontend/dist",
        "runtime/datastore",
        "runtime/datastore/bin",
        "runtime/datastore/share",
        "runtimes",
    )
    for d in required_dirs:
        if not (payload_dir / d).is_dir():
            errors.append(f"Incorrect directory structure: missing required directory '{d}'")

    for forbidden_dir in ("logs", "data", "tests", ".git", "__pycache__"):
        if (payload_dir / forbidden_dir).exists():
            errors.append(f"Incorrect directory structure: forbidden runtime/dev directory '{forbidden_dir}' in payload")

    required_files = (
        "backend/prathamone_backend.exe",
        "backend/integrity_manifest.json",
        "backend/alembic.ini",
        "frontend/dist/index.html",
        "runtime/datastore/bin/postgres.exe",
        "runtime/datastore/bin/initdb.exe",
        "runtime/datastore/bin/pg_ctl.exe",
        "runtime/datastore/bin/psql.exe",
        "runtime/datastore/bin/pg_restore.exe",
        "runtime/datastore/bin/vcruntime140.dll",
        "runtime/datastore/bin/vcruntime140_1.dll",
        "runtime/datastore/bin/msvcp140.dll",
        "runtime/datastore/share/postgres.bki",
        "StopPrathamOne.exe",
    )
    for rf in required_files:
        if not (payload_dir / rf).is_file():
            errors.append(f"Missing required payload file: {rf}")

    if not ((payload_dir / "PrathamOne.exe").is_file() or (payload_dir / "PrathamOneLauncher.exe").is_file()):
        errors.append("Missing required desktop launcher executable (PrathamOne.exe / PrathamOneLauncher.exe)")

    webview_native = list((payload_dir / "runtimes").rglob("WebView2Loader.dll")) if (payload_dir / "runtimes").is_dir() else []
    if not webview_native and not (payload_dir / "WebView2Loader.dll").is_file():
        errors.append("Missing required WebView2 runtime dependency (WebView2Loader.dll)")

    fe_assets = payload_dir / "frontend" / "dist" / "assets"
    if not fe_assets.is_dir() or not any(fe_assets.iterdir()):
        errors.append("Missing compiled frontend/dist/assets bundle")

    return errors


def _check_protected_backend_sources(repo_root: Path, payload_dir: Path) -> list[str]:
    errors: list[str] = []
    backend_app = payload_dir / "backend" / "app"
    if backend_app.is_dir():
        for item in sorted(backend_app.rglob("*")):
            if item.is_file() and item.suffix.lower() in {".py", ".pyc", ".pyo", ".c", ".o"}:
                errors.append(
                    f"Uncompiled/prohibited Python source or intermediate file in protected backend/app/: "
                    f"{item.relative_to(payload_dir).as_posix()}"
                )

    entry_py = payload_dir / "backend" / "run_server.py"
    if entry_py.is_file():
        errors.append("Uncompiled entrypoint path backend/run_server.py must not exist in finalized payload")

    for sub in ("app/core", "app/services"):
        src_sub = repo_root / "backend" / sub
        dst_sub = payload_dir / "backend" / sub
        if src_sub.is_dir():
            expected_stems = {p.stem for p in src_sub.glob("*.py") if p.name != "__init__.py"}
            actual_stems = {p.name.split(".")[0] for p in dst_sub.glob("*.pyd")} if dst_sub.is_dir() else set()
            for missing_mod in sorted(expected_stems - actual_stems):
                errors.append(f"Missing compiled .pyd extension for backend/{sub}/{missing_mod}.py")

    return errors


def verify_gate2_payload(
    *,
    repo_root: Path = REPO_ROOT,
    payload_dir: Path = DEFAULT_PAYLOAD_DIR,
    provenance_path: Optional[Path] = None,
    mode: str = "production",
) -> dict[str, Any]:
    """Gate 2: Validate finalized release_payload/ against integrity_manifest.json, build_provenance.json, and canonical rules."""
    errors: list[str] = []
    if not payload_dir.is_dir():
        return {"gate": "Gate 2", "status": STATUS_FAIL, "errors": [f"Missing release_payload directory: {payload_dir}"]}

    errors.extend(_check_required_payload_paths(payload_dir))
    errors.extend(_check_protected_backend_sources(repo_root, payload_dir))

    manifest_path = payload_dir / "integrity_manifest.json"
    sha_path = payload_dir / "integrity_manifest.sha256"
    prov_file = provenance_path or (payload_dir / "build_provenance.json")

    if not manifest_path.is_file():
        errors.append(f"Missing Gate 2 payload manifest: {manifest_path}")
        return {"gate": "Gate 2", "status": STATUS_FAIL, "errors": errors}

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"Corrupt integrity_manifest.json: {exc}")
        return {"gate": "Gate 2", "status": STATUS_FAIL, "errors": errors}

    files_map = manifest.get("files") if isinstance(manifest.get("files"), dict) else None
    if files_map is None:
        errors.append("integrity_manifest.json missing required 'files' object mapping.")
        files_map = {}

    # Critical Rule: integrity_manifest.json must NEVER contain its own checksum
    for forbidden_self in ("integrity_manifest.json", "./integrity_manifest.json", "integrity_manifest.sha256"):
        if forbidden_self in files_map or forbidden_self in manifest:
            errors.append(
                f"Self-referential checksum violation: '{forbidden_self}' must NOT appear inside integrity_manifest.json"
            )

    # Check backend/integrity_manifest.json too for self-checksum rule
    backend_man_path = payload_dir / "backend" / "integrity_manifest.json"
    if backend_man_path.is_file():
        try:
            backend_man = json.loads(backend_man_path.read_text(encoding="utf-8"))
            if "integrity_manifest.json" in backend_man or "backend/integrity_manifest.json" in backend_man:
                errors.append("Self-referential checksum violation inside backend/integrity_manifest.json")
        except Exception as exc:
            errors.append(f"Corrupt backend/integrity_manifest.json: {exc}")

    # Standalone SHA-256 verification
    actual_manifest_sha = sha256_file(manifest_path)
    if not sha_path.is_file():
        errors.append("Missing standalone integrity_manifest.sha256 digest file")
    else:
        recorded_line = sha_path.read_text(encoding="utf-8").strip().split()[0].lower() if sha_path.read_text(encoding="utf-8").strip() else ""
        if recorded_line != actual_manifest_sha:
            errors.append(
                f"Standalone integrity_manifest.sha256 mismatch (recorded {recorded_line}, actual {actual_manifest_sha})"
            )

    # Provenance verification (staleness + inventory + standalone manifest hash)
    prov_inventory: dict[str, Any] = {}
    if not prov_file.is_file():
        errors.append(f"Missing Gate 1 provenance file: {prov_file}")
    else:
        try:
            provenance = json.loads(prov_file.read_text(encoding="utf-8"))
            errors.extend(verify_provenance_freshness(provenance, repo_root=repo_root, payload_dir=payload_dir, mode=mode))
            prov_sha = str(provenance.get("integrity_manifest_sha256") or "").lower()
            if prov_sha != actual_manifest_sha:
                errors.append(
                    f"build_provenance.json integrity_manifest_sha256 mismatch (recorded {prov_sha}, actual {actual_manifest_sha})"
                )
            if isinstance(provenance.get("payload_inventory"), dict):
                prov_inventory = provenance["payload_inventory"]
        except Exception as exc:
            errors.append(f"Corrupt build_provenance.json: {exc}")

    # Compare on-disk files vs declared manifest + inventory
    disk_files = {
        p.relative_to(payload_dir).as_posix(): p
        for p in payload_dir.rglob("*")
        if p.is_file() and p.relative_to(payload_dir).as_posix() not in PROVENANCE_METADATA_FILES
    }

    declared_keys = set(files_map.keys())
    disk_keys = set(disk_files.keys())

    for missing in sorted(declared_keys - disk_keys):
        errors.append(f"Missing file declared in integrity_manifest.json: {missing}")

    for stray in sorted(disk_keys - declared_keys):
        errors.append(f"Unexpected / stray file in release_payload/ not declared in manifest: {stray}")

    if prov_inventory:
        for stray_inv in sorted(disk_keys - set(prov_inventory.keys())):
            errors.append(f"Unexpected / stray file absent from build_provenance.json inventory: {stray_inv}")

    for rel in sorted(declared_keys & disk_keys):
        meta = files_map[rel]
        expected_sha = str((meta.get("sha256") if isinstance(meta, dict) else meta) or "").lower()
        actual_sha = sha256_file(disk_files[rel])
        if not expected_sha or actual_sha != expected_sha:
            errors.append(f"Modified file SHA-256 mismatch for '{rel}' (expected {expected_sha}, got {actual_sha})")

    return {
        "gate": "Gate 2",
        "status": STATUS_PASS if not errors else STATUS_FAIL,
        "manifest_path": str(manifest_path),
        "manifest_sha256": actual_manifest_sha,
        "verified_file_count": len(declared_keys & disk_keys),
        "errors": errors,
    }


def _check_csharp_launcher_static_guards(repo_root: Path) -> dict[str, Any]:
    """Verify strict C# 5 compatibility, valid UTF-8 encoding, and escaped '&&' UI mnemonics across C# launcher sources."""
    t0 = time.time()
    errors: list[str] = []
    cs_files = [
        repo_root / "installer" / "src" / "PrathamOneLauncher.cs",
        repo_root / "installer" / "src" / "StopPrathamOne.cs",
    ]
    checked = 0
    for cs in cs_files:
        if not cs.is_file():
            errors.append(f"Missing C# source file: {cs}")
            continue
        checked += 1
        raw = cs.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{cs.name} is not valid UTF-8: {exc}")
            continue

        # Detect C# 6+ syntax constructs forbidden by .NET 4 csc.exe (C# 5 compiler)
        if re.search(r'(?<![@\\])\$"', text):
            errors.append(f"{cs.name} contains C# 6+ interpolated string ($\"...\") unsupported by C# 5 csc.exe")
        if re.search(r"\bnameof\s*\(", text):
            errors.append(f"{cs.name} contains C# 6+ nameof() unsupported by C# 5 csc.exe")
        if re.search(r"\?\.", text):
            errors.append(f"{cs.name} contains C# 6+ null-conditional operator (?.) unsupported by C# 5 csc.exe")

        # Check WinForms UI control Text assignments (Label/Button/MenuItem) so literal '&' uses '&&'
        for idx, line in enumerate(text.splitlines(), 1):
            m = re.search(r'\b(?:btn|lbl|menu)[A-Za-z0-9_]*\.Text\s*=\s*"([^"]+)"|CreateRecoveryButton\("([^"]+)"', line)
            if m:
                ui_str = m.group(1) or m.group(2) or ""
                if re.search(r"(?<!&)&(?!&)", ui_str):
                    errors.append(f"{cs.name}:{idx} has unescaped '&' mnemonic in WinForms text: {ui_str!r}")

    status = STATUS_PASS if not errors and checked == len(cs_files) else STATUS_FAIL
    return {
        "name": "csharp_launcher_static_guards",
        "command": "static UTF-8 + C# 5 + WinForms '&&' mnemonic check",
        "status": status,
        "exit_code": 0 if status == STATUS_PASS else 1,
        "passed_count": checked if status == STATUS_PASS else 0,
        "failed_count": len(errors),
        "skipped_count": 0,
        "duration_s": round(time.time() - t0, 3),
        "details": "All C# 5 UTF-8 and && mnemonic guards passed." if status == STATUS_PASS else "; ".join(errors),
    }


def parse_test_runner_counts(output: str) -> dict[str, int]:
    """Extract passed, failed, skipped counts from pytest or vitest console output (stripping ANSI codes)."""
    clean_out = re.sub(r"\x1b\[[0-9;]*m", "", output)
    passed = 0
    failed = 0
    skipped = 0

    m_pass = re.search(r"\b(\d+)\s+passed\b", clean_out, re.IGNORECASE)
    if m_pass:
        passed = int(m_pass.group(1))
    m_fail = re.search(r"\b(\d+)\s+(?:failed|errors?)\b", clean_out, re.IGNORECASE)
    if m_fail:
        failed = int(m_fail.group(1))
    m_skip = re.search(r"\b(\d+)\s+(?:skipped|deselected|todo)\b", clean_out, re.IGNORECASE)
    if m_skip:
        skipped = int(m_skip.group(1))
    return {"passed": passed, "failed": failed, "skipped": skipped}


def _execute_suite(
    name: str,
    cmd: list[str],
    *,
    cwd: Path,
    timeout: int = 300,
    detect_skips: bool = False,
    runner: Optional[Callable[..., tuple[int, str, str, float, bool]]] = None,
) -> dict[str, Any]:
    if detect_skips and any(arg == "-k" or arg.startswith("-k") for arg in cmd):
        return {
            "name": name,
            "command": " ".join(cmd),
            "status": STATUS_BLOCKED,
            "exit_code": 1,
            "passed_count": 0,
            "failed_count": 0,
            "skipped_count": 1,
            "duration_s": 0.0,
            "details": "Test exclusion flag (-k) is prohibited on mandatory release suites.",
        }

    exec_fn = runner or _run_cmd
    rc, stdout, stderr, dur, timed_out = exec_fn(cmd, cwd=cwd, timeout=timeout)
    combined = f"{stdout}\n{stderr}"
    counts = parse_test_runner_counts(combined) if detect_skips else {"passed": 1 if rc == 0 else 0, "failed": 0 if rc == 0 else 1, "skipped": 0}

    if timed_out or rc in (124, 127):
        status = STATUS_BLOCKED
        detail = stderr.strip() or f"Blocked (exit={rc}, timed_out={timed_out})"
    elif detect_skips and (counts["skipped"] > 0 or rc == 5):
        status = STATUS_BLOCKED
        detail = f"Mandatory suite reported skipped/deselected/no tests (skipped={counts['skipped']}, rc={rc})."
    elif rc != 0 or counts["failed"] > 0:
        status = STATUS_FAIL
        detail = "\n".join(combined.strip().splitlines()[-12:])
    else:
        status = STATUS_PASS
        detail = f"Passed (duration={dur}s)."

    return {
        "name": name,
        "command": " ".join(cmd),
        "status": status,
        "exit_code": rc,
        "passed_count": counts["passed"],
        "failed_count": counts["failed"],
        "skipped_count": counts["skipped"],
        "duration_s": dur,
        "details": detail,
    }


def evaluate_test_matrix(
    test_matrix: dict[str, dict[str, Any]],
    *,
    mode: str = "production",
    required_suites: Iterable[str] = MANDATORY_TEST_SUITES,
) -> dict[str, Any]:
    """Strict gate evaluator: every mandatory suite must be PASS with zero skips, zero blocked, zero untested."""
    blocking_reasons: list[str] = []
    normalized: dict[str, dict[str, Any]] = {}

    for suite in required_suites:
        entry = test_matrix.get(suite)
        if not isinstance(entry, dict):
            normalized[suite] = {
                "name": suite,
                "status": STATUS_NOT_TESTED,
                "skipped_count": 0,
                "details": "Suite did not execute.",
            }
            blocking_reasons.append(f"{suite}: {STATUS_NOT_TESTED}")
            continue

        raw_status = str(entry.get("status") or STATUS_NOT_TESTED).upper()
        skipped = int(entry.get("skipped_count") or 0)
        warnings_converted = bool(entry.get("warnings_converted", False))
        if raw_status not in VALID_TEST_STATUSES:
            raw_status = STATUS_BLOCKED
        if warnings_converted or skipped > 0:
            raw_status = STATUS_BLOCKED

        cleaned = dict(entry)
        cleaned["status"] = raw_status
        cleaned["skipped_count"] = skipped
        normalized[suite] = cleaned

        if raw_status != STATUS_PASS:
            blocking_reasons.append(f"{suite}: {raw_status} ({cleaned.get('details', '')})")

    overall_status = STATUS_PASS if not blocking_reasons else (
        STATUS_FAIL if any(normalized[s]["status"] == STATUS_FAIL for s in normalized) else STATUS_BLOCKED
    )
    release_allowed = len(blocking_reasons) == 0 if mode == "production" else overall_status == STATUS_PASS
    return {
        "overall_status": overall_status,
        "release_allowed": release_allowed,
        "blocking_reasons": blocking_reasons,
        "test_matrix": normalized,
    }


def run_gate3_test_matrix(
    *,
    repo_root: Path = REPO_ROOT,
    mode: str = "production",
    runner: Optional[Callable[..., tuple[int, str, str, float, bool]]] = None,
) -> dict[str, Any]:
    """Gate 3: Execute every mandatory verification suite and enforce strict zero-skip PASS evaluation."""
    py = sys.executable
    npx_bin = shutil.which("npx") or "npx"
    npm_bin = shutil.which("npm") or "npm"
    docs_script = "tools/docs_manager.py" if (repo_root / "tools" / "docs_manager.py").is_file() else "scripts/docs_manager.py"
    policy_script = "scripts/verify_release_policy.py" if (repo_root / "scripts" / "verify_release_policy.py").is_file() else "installer/verify_release_policy.py"

    matrix: dict[str, dict[str, Any]] = {}
    matrix["manage_headers"] = _execute_suite("manage_headers", [py, "scripts/manage_headers.py", "check"], cwd=repo_root, runner=runner)
    matrix["docs_validate"] = _execute_suite("docs_validate", [py, docs_script, "validate"], cwd=repo_root, runner=runner)
    matrix["verify_release_policy"] = _execute_suite("verify_release_policy", [py, policy_script, "--strict"], cwd=repo_root, runner=runner)

    ok_head, heads, head_msg = extract_single_alembic_head(repo_root)
    matrix["alembic_linear_head"] = {
        "name": "alembic_linear_head",
        "command": "alembic heads (AST linear DAG parity)",
        "status": STATUS_PASS if ok_head else STATUS_FAIL,
        "exit_code": 0 if ok_head else 1,
        "passed_count": 1 if ok_head else 0,
        "failed_count": 0 if ok_head else 1,
        "skipped_count": 0,
        "duration_s": 0.0,
        "details": head_msg,
        "heads": heads,
    }

    pytest_targets = [
        p for p in (
            "tests/test_system_integrity.py",
            "tests/test_housekeeping.py",
            "tests/test_release_assessment.py",
        )
        if (repo_root / "backend" / p).is_file()
    ]
    matrix["backend_pytest"] = _execute_suite(
        "backend_pytest",
        [py, "-m", "pytest", *pytest_targets, "-v"],
        cwd=repo_root / "backend",
        timeout=600,
        detect_skips=True,
        runner=runner,
    )

    fe_dir = repo_root / "frontend"
    matrix["frontend_typecheck"] = _execute_suite("frontend_typecheck", [npx_bin, "tsc", "--noEmit"], cwd=fe_dir, timeout=180, runner=runner)
    matrix["frontend_build_hygiene"] = _execute_suite("frontend_build_hygiene", [npm_bin, "run", "build:hygiene"], cwd=fe_dir, timeout=300, runner=runner)
    matrix["frontend_vitest_footer"] = _execute_suite(
        "frontend_vitest_footer",
        [npx_bin, "vitest", "run", "src/test/Footer.test.tsx", "--pool=forks"],
        cwd=fe_dir,
        timeout=180,
        detect_skips=True,
        runner=runner,
    )
    matrix["frontend_vitest_housekeeping"] = _execute_suite(
        "frontend_vitest_housekeeping",
        [npx_bin, "vitest", "run", "src/test/Housekeeping.test.tsx", "--pool=forks"],
        cwd=fe_dir,
        timeout=180,
        detect_skips=True,
        runner=runner,
    )
    matrix["csharp_launcher_static_guards"] = _check_csharp_launcher_static_guards(repo_root)

    evaluated = evaluate_test_matrix(matrix, mode=mode)
    evaluated["gate"] = "Gate 3"
    evaluated["status"] = evaluated["overall_status"]
    return evaluated


def run_compiled_smoke_probes(
    *,
    payload_dir: Path = DEFAULT_PAYLOAD_DIR,
    timeout: int = 45,
) -> dict[str, Any]:
    """Gate 4 Smoke Probes: Run compiled prathamone_backend.exe --integrity-check and --discover-backups safely."""
    backend_exe = payload_dir / "backend" / "prathamone_backend.exe"
    if not backend_exe.is_file():
        return {
            "gate": "Gate 4 Smoke Probes",
            "status": STATUS_FAIL,
            "errors": [f"Missing compiled backend executable: {backend_exe}"],
            "probes": {},
        }

    errors: list[str] = []
    probes: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="pratham_smoke_") as tmp_dir:
        tmp_data = Path(tmp_dir)
        env = os.environ.copy()
        for k in ("PYTHONPATH", "VIRTUAL_ENV", "DATABASE_URL"):
            env.pop(k, None)
        env["PRATHAM_APP_ROOT"] = str(payload_dir)
        env["PRATHAM_DATA_ROOT"] = str(tmp_data)
        env["PRATHAM_LOGS_DIR"] = str(tmp_data / "logs")
        ds_bin = payload_dir / "runtime" / "datastore" / "bin"
        if ds_bin.is_dir():
            env["HOUSEKEEPING_PG_BIN_DIR"] = str(ds_bin)

        # Probe 1: --integrity-check must produce valid JSON diagnostics without import/traceback crashes
        rc_i, out_i, err_i, dur_i, to_i = _run_cmd(
            [str(backend_exe), "--integrity-check", "--data-root", str(tmp_data)],
            cwd=backend_exe.parent,
            timeout=timeout,
            env=env,
        )
        probe1_ok = False
        try:
            parsed_i = json.loads(out_i)
            probe1_ok = isinstance(parsed_i, dict) and "recommendation" in parsed_i and not to_i
        except Exception:
            parsed_i = None
        if not probe1_ok:
            errors.append(
                f"Compiled smoke probe --integrity-check failed (rc={rc_i}, timed_out={to_i}): "
                f"{(err_i or out_i)[-300:]}"
            )
        probes["integrity_check"] = {
            "status": STATUS_PASS if probe1_ok else STATUS_FAIL,
            "exit_code": rc_i,
            "duration_s": dur_i,
            "recommendation": (parsed_i or {}).get("recommendation") if isinstance(parsed_i, dict) else None,
        }

        # Probe 2: --discover-backups must return rc=0 and valid JSON payload
        rc_d, out_d, err_d, dur_d, to_d = _run_cmd(
            [str(backend_exe), "--discover-backups", "--data-root", str(tmp_data)],
            cwd=backend_exe.parent,
            timeout=timeout,
            env=env,
        )
        probe2_ok = False
        try:
            parsed_d = json.loads(out_d)
            probe2_ok = rc_d == 0 and isinstance(parsed_d, dict) and "running_version" in parsed_d and "backups" in parsed_d
        except Exception:
            parsed_d = None
        if not probe2_ok:
            errors.append(
                f"Compiled smoke probe --discover-backups failed (rc={rc_d}, timed_out={to_d}): "
                f"{(err_d or out_d)[-300:]}"
            )
        probes["discover_backups"] = {
            "status": STATUS_PASS if probe2_ok else STATUS_FAIL,
            "exit_code": rc_d,
            "duration_s": dur_d,
            "running_version": (parsed_d or {}).get("running_version") if isinstance(parsed_d, dict) else None,
        }

    return {
        "gate": "Gate 4 Smoke Probes",
        "status": STATUS_PASS if not errors else STATUS_FAIL,
        "errors": errors,
        "probes": probes,
    }


def enforce_no_release_bypasses(
    *,
    mode: str = "production",
    skip_gate1: bool = False,
    skip_gate2: bool = False,
    skip_tests: bool = False,
    skip_frontend: bool = False,
    archive_release: bool = False,
) -> None:
    """Hard-block any bypass flags in production or --archive-release mode."""
    if mode != "production" and not archive_release:
        return
    requested: list[str] = []
    if skip_gate1:
        requested.append("--skip-gate1")
    if skip_gate2:
        requested.append("--skip-gate2")
    if skip_tests:
        requested.append("--skip-tests")
    if skip_frontend:
        requested.append("--skip-frontend")
    if requested:
        raise RuntimeError(
            f"RELEASE BYPASS BLOCKED: {', '.join(requested)} strictly prohibited in production/--archive-release mode."
        )


def write_assessment_report(
    report: dict[str, Any],
    *,
    output_path: Path = DEFAULT_ASSESSMENT_REPORT_PATH,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="PrathamOne EduOS Enterprise Zero-Skip Release Assessment Engine")
    parser.add_argument("--mode", choices=["production", "staging"], default="production", help="Assessment enforcement mode")
    parser.add_argument("--gate", choices=["0", "1", "2", "3", "4", "all"], default="all", help="Specific gate(s) to evaluate")
    parser.add_argument("--payload-dir", default=str(DEFAULT_PAYLOAD_DIR), help="Path to finalized release_payload/ directory")
    parser.add_argument("--provenance-out", default="", help="Optional build_provenance.json path")
    parser.add_argument("--report-out", default=str(DEFAULT_ASSESSMENT_REPORT_PATH), help="Path to write release_assessment_report.json")
    parser.add_argument("--generate-provenance", action="store_true", help="Write build_provenance.json and Gate 2 integrity_manifest.json + .sha256")
    parser.add_argument("--skip-gate1", action="store_true", help="Explicitly rejected in production mode")
    parser.add_argument("--skip-gate2", action="store_true", help="Explicitly rejected in production mode")
    parser.add_argument("--skip-tests", action="store_true", help="Explicitly rejected in production mode")
    parser.add_argument("--skip-frontend", action="store_true", help="Explicitly rejected in production mode")
    args = parser.parse_args()

    try:
        enforce_no_release_bypasses(
            mode=args.mode,
            skip_gate1=args.skip_gate1,
            skip_gate2=args.skip_gate2,
            skip_tests=args.skip_tests,
            skip_frontend=args.skip_frontend,
        )
    except RuntimeError as exc:
        print(f"[BLOCKED] {exc}", file=sys.stderr)
        return 2

    payload_dir = Path(args.payload_dir).resolve()
    prov_path = Path(args.provenance_out).resolve() if args.provenance_out.strip() else (payload_dir / "build_provenance.json")
    report_path = Path(args.report_out).resolve()

    report: dict[str, Any] = {
        "schema_version": "1.0.0",
        "product": "PrathamOne EduOS",
        "organization": "Smritisys & AITDL Networks",
        "assessed_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": args.mode,
        "git_commit_sha": collect_git_head(REPO_ROOT),
        "gates": {},
        "test_matrix": {},
        "overall_status": STATUS_PASS,
        "release_allowed": True,
    }

    overall_ok = True

    if args.gate in ("0", "all"):
        g0 = run_gate0_version_schema_git(repo_root=REPO_ROOT, mode=args.mode)
        report["gates"]["gate_0"] = g0
        if g0["status"] != STATUS_PASS:
            overall_ok = False

    if args.gate in ("1", "2", "all") and args.generate_provenance:
        prov = generate_build_provenance(
            repo_root=REPO_ROOT,
            payload_dir=payload_dir,
            build_configuration=args.mode,
            output_path=prov_path,
        )
        ver = report.get("gates", {}).get("gate_0", {}).get("resolved_version", "")
        generate_complete_integrity_manifest(
            payload_dir=payload_dir,
            provenance=prov,
            provenance_path=prov_path,
            version=ver,
            git_commit_sha=prov["git_commit_sha"],
            build_configuration=args.mode,
        )

    if args.gate in ("1", "all"):
        if prov_path.is_file():
            prov_data = json.loads(prov_path.read_text(encoding="utf-8"))
            g1_errs = verify_provenance_freshness(prov_data, repo_root=REPO_ROOT, payload_dir=payload_dir, mode=args.mode)
        else:
            g1_errs = [f"Missing Gate 1 build_provenance.json at {prov_path}"]
        g1 = {"gate": "Gate 1", "status": STATUS_PASS if not g1_errs else STATUS_FAIL, "errors": g1_errs}
        report["gates"]["gate_1"] = g1
        if g1["status"] != STATUS_PASS:
            overall_ok = False

    if args.gate in ("2", "all"):
        g2 = verify_gate2_payload(repo_root=REPO_ROOT, payload_dir=payload_dir, provenance_path=prov_path, mode=args.mode)
        report["gates"]["gate_2"] = g2
        if g2["status"] != STATUS_PASS:
            overall_ok = False

    if args.gate in ("3", "all"):
        g3 = run_gate3_test_matrix(repo_root=REPO_ROOT, mode=args.mode)
        report["gates"]["gate_3"] = g3
        report["test_matrix"] = g3["test_matrix"]
        if not g3["release_allowed"]:
            overall_ok = False

    if args.gate in ("4", "all"):
        g4 = run_compiled_smoke_probes(payload_dir=payload_dir)
        report["gates"]["gate_4_smoke"] = g4
        if g4["status"] != STATUS_PASS:
            overall_ok = False

    report["overall_status"] = STATUS_PASS if overall_ok else STATUS_FAIL
    report["release_allowed"] = overall_ok
    write_assessment_report(report, output_path=report_path)

    print(f"[RELEASE ASSESSMENT] status={report['overall_status']} mode={args.mode} report={report_path}")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
