# /**
#  * @file        system_integrity_service.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.services
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-29
#  * @updated     2026-11-29
#  *
#  * @description Unified System Integrity & Recovery engine providing multi-layer version diagnostics, lock/port/schema/ledger auditing, and idempotent repair workflows across CLI, Installer, Launcher, and Housekeeping UI.
#  */

import asyncio
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.models.version_history import SystemVersionHistory
from app.services.financial_governance_service import FinancialFilter, FinancialGovernanceService
from app.services.housekeeping_service import (
    HousekeepingService,
    _append_history_event,
    _resolve_pg_binary,
    _resolve_runtime_app_root,
    _resolve_runtime_data_root,
    parse_pg_connection,
    resolve_backups_dir,
)

logger = logging.getLogger(__name__)

VALID_REPAIR_MODES: Tuple[str, ...] = (
    "migrate",
    "rebuild_indexes",
    "rebuild_masters",
    "cleanup_locks",
)

CORE_TABLES: Tuple[str, ...] = (
    "institutions",
    "users",
    "roles",
    "permissions",
    "students",
    "academic_years",
    "boards",
    "standards",
    "canonical_subjects",
    "institution_settings",
    "alembic_version",
)

MIN_RECOMMENDED_FREE_MB = 512
MAX_BACKUP_AGE_HOURS = 36


def _is_pid_running(pid: int) -> Tuple[bool, str]:
    """Check whether an OS process ID is alive without spawning extra binaries on Windows."""
    if pid <= 0:
        return False, ""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return False, ""
        try:
            exit_code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return False, ""
            if exit_code.value != STILL_ACTIVE:
                return False, ""
            buf_len = wintypes.DWORD(512)
            buf = ctypes.create_unicode_buffer(512)
            proc_name = ""
            if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(buf_len)):
                proc_name = Path(buf.value).name.lower()
            return True, proc_name
        finally:
            kernel32.CloseHandle(handle)

    try:
        os.kill(pid, 0)
        return True, ""
    except OSError:
        return False, ""


def _terminate_orphan_datastore_pid(pid: int) -> bool:
    """Terminate only a verified orphaned postgres process holding a stale lock."""
    alive, proc_name = _is_pid_running(pid)
    if not alive:
        return True
    if proc_name and "postgres" not in proc_name:
        return False
    if sys.platform == "win32":
        import ctypes

        PROCESS_TERMINATE = 0x0001
        SYNCHRONIZE = 0x00100000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_TERMINATE | SYNCHRONIZE, False, int(pid))
        if not handle:
            return False
        try:
            ok = bool(kernel32.TerminateProcess(handle, 1))
            if ok:
                kernel32.WaitForSingleObject(handle, 3000)
            return ok
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 15)
        return True
    except OSError:
        return False


def _is_tcp_port_open(host: str, port: int, timeout: float = 0.25) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex((host, port)) == 0


class SystemIntegrityService:
    """Unified multi-layer integrity diagnostics and safe recovery workflows."""

    @staticmethod
    def resolve_paths(
        app_root: Optional[Path] = None,
        backend_dir: Optional[Path] = None,
        data_root: Optional[Path] = None,
    ) -> Tuple[Path, Path, Path]:
        resolved_app = Path(app_root) if app_root else _resolve_runtime_app_root()
        resolved_data = Path(data_root) if data_root else _resolve_runtime_data_root()
        if backend_dir:
            resolved_backend = Path(backend_dir)
        elif (resolved_app / "backend" / "alembic.ini").is_file():
            resolved_backend = resolved_app / "backend"
        elif (resolved_app / "alembic.ini").is_file():
            resolved_backend = resolved_app
        else:
            resolved_backend = Path(__file__).resolve().parents[2]
        return resolved_app, resolved_backend, resolved_data

    @staticmethod
    def resolve_version_metadata(app_root: Optional[Path] = None) -> Tuple[str, str]:
        version_val = (getattr(settings, "VERSION", "") or "").strip()
        build_val = (getattr(settings, "BUILD_NUMBER", "") or "").strip()
        if app_root:
            vfile = app_root / "VERSION"
            if (not version_val or version_val == "0.0.0") and vfile.is_file():
                try:
                    version_val = vfile.read_text(encoding="utf-8").strip()
                except Exception:
                    pass
        return version_val or "1.0.0", build_val or "unknown"

    @staticmethod
    def inspect_frontend_bundle(
        app_root: Path,
        backend_version: str,
        frontend_version_override: Optional[str] = None,
        frontend_build_override: Optional[str] = None,
    ) -> Dict[str, Any]:
        static_env = os.getenv("STATIC_DIR", "").strip()
        static_dir = Path(static_env) if static_env else (app_root / "frontend" / "dist")
        if not static_dir.is_dir() and (app_root / "dist").is_dir():
            static_dir = app_root / "dist"

        has_dist = (static_dir / "index.html").is_file()
        pkg_path = app_root / "frontend" / "package.json"
        detected_version = (frontend_version_override or "").strip() or None
        source = "client_header" if detected_version else "none"

        if not detected_version and pkg_path.is_file():
            try:
                pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
                pkg_ver = str(pkg.get("version") or "").strip()
                if pkg_ver:
                    detected_version = pkg_ver
                    source = "package_json"
            except Exception:
                pass

        if not detected_version and has_dist:
            vfile = app_root / "VERSION"
            if vfile.is_file():
                try:
                    detected_version = vfile.read_text(encoding="utf-8").strip() or None
                    source = "release_manifest"
                except Exception:
                    pass

        parity_match = (detected_version == backend_version) if detected_version else True
        return {
            "version": detected_version or backend_version,
            "build_number": (frontend_build_override or "").strip() or None,
            "source": source,
            "bundle_present": has_dist,
            "static_dir": str(static_dir),
            "version_parity": parity_match,
        }

    @staticmethod
    def get_alembic_script_info(backend_dir: Path) -> Tuple[List[str], set[str], List[str]]:
        alembic_ini = backend_dir / "alembic.ini"
        alembic_dir = backend_dir / "alembic"
        if not alembic_ini.is_file() or not alembic_dir.is_dir():
            return [], set(), []
        try:
            from alembic.config import Config
            from alembic.script import ScriptDirectory

            cfg = Config(str(alembic_ini))
            cfg.set_main_option("script_location", str(alembic_dir))
            script = ScriptDirectory.from_config(cfg)
            heads = list(script.get_heads())
            revs_asc = [rev.revision for rev in reversed(list(script.walk_revisions()))]
            return heads, set(revs_asc), revs_asc
        except Exception as exc:
            logger.warning("Unable to parse migration script metadata: %s", exc)
            return [], set(), []

    @staticmethod
    def compute_pending_revisions(
        current_revs: List[str],
        heads: List[str],
        ordered_asc: List[str],
    ) -> List[str]:
        if not ordered_asc:
            return []
        if not current_revs:
            return list(ordered_asc)
        if set(current_revs) == set(heads):
            return []
        try:
            max_idx = max(ordered_asc.index(rev) for rev in current_revs if rev in ordered_asc)
            return ordered_asc[max_idx + 1 :]
        except ValueError:
            return []

    @staticmethod
    def inspect_datastore_runtime(app_root: Path, data_root: Path) -> Dict[str, Any]:
        runtime_ds = app_root / "runtime" / "datastore"
        legacy_ds = app_root / "pgsql"
        datastore_dir = runtime_ds if (runtime_ds / "bin").is_dir() else legacy_ds
        postgres_bin = None
        for candidate in (
            datastore_dir / "bin" / "postgres.exe",
            datastore_dir / "bin" / "postgres",
        ):
            if candidate.is_file():
                postgres_bin = candidate
                break

        if not postgres_bin:
            resolved = _resolve_pg_binary("postgres")
            if Path(resolved).is_file():
                postgres_bin = Path(resolved)

        binary_version: Optional[str] = None
        if postgres_bin and postgres_bin.is_file():
            try:
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if sys.platform == "win32" else 0
                res = subprocess.run(
                    [str(postgres_bin), "--version"],
                    capture_output=True,
                    text=True,
                    timeout=3,
                    creationflags=creationflags,
                )
                if res.returncode == 0 and res.stdout.strip():
                    binary_version = res.stdout.strip()
            except Exception:
                pass

        data_dir = data_root / "data"
        pg_version_file = data_dir / "PG_VERSION"
        cluster_major = None
        if pg_version_file.is_file():
            try:
                cluster_major = pg_version_file.read_text(encoding="utf-8").strip() or None
            except Exception:
                pass

        return {
            "layout": "runtime/datastore" if datastore_dir == runtime_ds else ("legacy_pgsql" if datastore_dir.is_dir() else "external"),
            "datastore_dir": str(datastore_dir) if datastore_dir.is_dir() else None,
            "binary_version": binary_version,
            "has_local_cluster": pg_version_file.is_file(),
            "cluster_major": cluster_major,
        }

    @staticmethod
    def inspect_locks_and_ports(app_root: Path, data_root: Path, pg_port: int, api_port: int) -> Dict[str, Any]:
        pid_file = data_root / "data" / "postmaster.pid"
        pid_exists = pid_file.is_file()
        pid_val: Optional[int] = None
        pid_port: Optional[int] = None
        pid_alive = False
        pid_proc_name = ""
        stale_lock = False

        if pid_exists:
            try:
                lines = [ln.strip() for ln in pid_file.read_text(encoding="utf-8", errors="ignore").splitlines()]
                if lines and lines[0].lstrip("-").isdigit():
                    pid_val = abs(int(lines[0]))
                if len(lines) >= 4 and lines[3].isdigit():
                    pid_port = int(lines[3])
            except Exception:
                pass
            if pid_val:
                pid_alive, pid_proc_name = _is_pid_running(pid_val)
                stale_lock = not pid_alive
            else:
                stale_lock = True

        active_pg_port = pid_port or pg_port
        pg_port_open = _is_tcp_port_open("127.0.0.1", active_pg_port)
        api_port_open = _is_tcp_port_open("127.0.0.1", api_port)

        # If postmaster.pid points to an orphan process while our expected local port is closed, treat as stale lock
        if pid_exists and pid_alive and not pg_port_open and "postgres" not in pid_proc_name:
            stale_lock = True

        return {
            "pid_file": str(pid_file),
            "pid_file_present": pid_exists,
            "pid": pid_val,
            "pid_process": pid_proc_name or None,
            "pid_alive": pid_alive,
            "stale_lock": stale_lock,
            "pg_port": active_pg_port,
            "pg_port_open": pg_port_open,
            "api_port": api_port,
            "api_port_open": api_port_open,
            "legacy_pgsql_present": (app_root / "pgsql").is_dir(),
        }

    @staticmethod
    async def _inspect_live_db(
        db: Optional[AsyncSession],
        db_url: str,
        all_known_revs: set[str],
    ) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            "reachable": False,
            "postgres_version": None,
            "current_revisions": [],
            "unknown_revisions": [],
            "existing_tables": [],
            "missing_core_tables": list(CORE_TABLES),
            "has_institutions_table": False,
            "has_users_table": False,
            "institutions_count": 0,
            "students_count": 0,
            "roles_count": 0,
            "permissions_count": 0,
            "canonical_subjects_count": 0,
            "license": {},
            "ledger_parity": None,
            "error": None,
        }

        own_engine = None
        session = db
        try:
            if session is None:
                if not db_url:
                    return result
                own_engine = create_async_engine(db_url, pool_pre_ping=True, poolclass=NullPool)
                session_factory = async_sessionmaker(own_engine, expire_on_commit=False, class_=AsyncSession)
                session = session_factory()

            await session.execute(text("SELECT 1"))
            result["reachable"] = True

            try:
                pg_ver = (await session.execute(text("SELECT version()"))).scalar_one_or_none()
                result["postgres_version"] = str(pg_ver or "").split(",")[0].strip() or None
            except Exception:
                pass

            tbl_rows = (
                await session.execute(
                    text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
                )
            ).scalars().all()
            existing_set = {str(t) for t in tbl_rows}
            result["existing_tables"] = sorted(existing_set)
            result["missing_core_tables"] = [t for t in CORE_TABLES if t not in existing_set]
            result["has_institutions_table"] = "institutions" in existing_set
            result["has_users_table"] = "users" in existing_set

            if "alembic_version" in existing_set:
                revs = [
                    str(r)
                    for r in (
                        await session.execute(text("SELECT version_num FROM alembic_version"))
                    ).scalars().all()
                    if r
                ]
                result["current_revisions"] = revs
                if all_known_revs:
                    result["unknown_revisions"] = [r for r in revs if r not in all_known_revs]

            for tbl, key in (
                ("institutions", "institutions_count"),
                ("students", "students_count"),
                ("roles", "roles_count"),
                ("permissions", "permissions_count"),
                ("canonical_subjects", "canonical_subjects_count"),
            ):
                if tbl in existing_set:
                    try:
                        async with session.begin_nested():
                            cnt = (await session.execute(text(f'SELECT COUNT(*) FROM "{tbl}"'))).scalar_one()
                            result[key] = int(cnt or 0)
                    except Exception:
                        pass

            if "institution_settings" in existing_set:
                try:
                    async with session.begin_nested():
                        lic_rows = (
                            await session.execute(
                                text(
                                    "SELECT institution_id, key, value FROM institution_settings "
                                    "WHERE key IN ("
                                    "'license.artifact', 'license.serial_number', 'license.installation_id', 'license.tier', 'license.status'"
                                    ") ORDER BY institution_id ASC"
                                )
                            )
                        ).all()
                        lic_meta: Dict[str, Any] = {
                            "institution_id": None,
                            "has_artifact": False,
                            "serial_number": None,
                            "installation_id": None,
                            "tier": None,
                            "status": None,
                        }
                        for inst_id_row, k, v in lic_rows:
                            if lic_meta["institution_id"] is None and inst_id_row is not None:
                                lic_meta["institution_id"] = int(inst_id_row)
                            key_str = str(k or "")
                            val_str = str(v) if v else None
                            if key_str == "license.artifact" and val_str:
                                lic_meta["has_artifact"] = True
                            elif key_str == "license.serial_number" and val_str and not lic_meta["serial_number"]:
                                lic_meta["serial_number"] = val_str
                            elif key_str == "license.installation_id" and val_str and not lic_meta["installation_id"]:
                                lic_meta["installation_id"] = val_str
                            elif key_str == "license.tier" and val_str and not lic_meta["tier"]:
                                lic_meta["tier"] = val_str
                            elif key_str == "license.status" and val_str and not lic_meta["status"]:
                                lic_meta["status"] = val_str
                        result["license"] = lic_meta
                except Exception:
                    pass

            if {"fee_invoices", "payments", "students"}.issubset(existing_set):
                try:
                    async with session.begin_nested():
                        inst_id = int((result.get("license") or {}).get("institution_id") or 1)
                        rec = await FinancialGovernanceService.reconcile_financial_ledgers(
                            session,
                            FinancialFilter(institution_id=inst_id, is_demo=False),
                        )
                        audit = rec.get("ledger_audit") or {}
                        result["ledger_parity"] = {
                            "is_reconciled": bool(rec.get("is_reconciled", True)),
                            "variance": float(audit.get("variance", 0) or 0),
                            "payment_vs_invoice_variance": float(audit.get("payment_vs_invoice_variance", 0) or 0),
                            "broken_invoices_count": len(rec.get("broken_invoices") or []),
                        }
                except Exception as exc:
                    result["ledger_parity"] = {
                        "is_reconciled": True,
                        "variance": 0.0,
                        "broken_invoices_count": 0,
                        "note": f"Skipped parity scan: {exc}",
                    }
        except Exception as exc:
            result["error"] = str(exc)
        finally:
            if own_engine is not None:
                if session is not None:
                    await session.close()
                await own_engine.dispose()
        return result

    @staticmethod
    def inspect_latest_snapshot() -> Dict[str, Any]:
        try:
            backups = HousekeepingService.list_backups()
        except Exception:
            backups = []
        if not backups:
            return {
                "count": 0,
                "latest_filename": None,
                "latest_age_hours": None,
                "verified": False,
                "stale": True,
            }
        latest = backups[0]
        age_hours: Optional[float] = None
        created_at = latest.get("created_at")
        if created_at:
            try:
                dt = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                age_hours = round((datetime.now(timezone.utc) - dt).total_seconds() / 3600.0, 1)
            except Exception:
                pass
        return {
            "count": len(backups),
            "latest_filename": latest.get("filename"),
            "latest_age_hours": age_hours,
            "verified": bool(latest.get("verified")),
            "format": latest.get("format"),
            "stale": age_hours is None or age_hours > MAX_BACKUP_AGE_HOURS,
        }

    @classmethod
    async def diagnose_all(
        cls,
        *,
        db: Optional[AsyncSession] = None,
        app_root: Optional[Path] = None,
        backend_dir: Optional[Path] = None,
        data_root: Optional[Path] = None,
        db_url_override: Optional[str] = None,
        frontend_version_override: Optional[str] = None,
        frontend_build_override: Optional[str] = None,
        pg_port_override: Optional[int] = None,
    ) -> Tuple[int, Dict[str, Any]]:
        """Audit all application, datastore, schema, lock, ledger, and vault snapshot layers."""
        r_app, r_backend, r_data = cls.resolve_paths(app_root, backend_dir, data_root)
        app_version, build_number = cls.resolve_version_metadata(r_app)
        heads, all_known_revs, ordered_asc = cls.get_alembic_script_info(r_backend)
        frontend_info = cls.inspect_frontend_bundle(
            r_app,
            app_version,
            frontend_version_override=frontend_version_override,
            frontend_build_override=frontend_build_override,
        )
        datastore_info = cls.inspect_datastore_runtime(r_app, r_data)

        installed_version = None
        bootstrap_marker = r_data / ".bootstrap_complete"
        if bootstrap_marker.is_file():
            try:
                marker_data = json.loads(bootstrap_marker.read_text(encoding="utf-8"))
                if isinstance(marker_data, dict):
                    installed_version = marker_data.get("version") or marker_data.get("app_version")
            except Exception:
                pass
        if not installed_version and (r_app / "VERSION").is_file():
            try:
                installed_version = (r_app / "VERSION").read_text(encoding="utf-8").strip() or None
            except Exception:
                pass

        disk_target = r_data if r_data.exists() else r_app
        free_mb = int(shutil.disk_usage(str(disk_target)).free // (1024 * 1024))

        env_url = (db_url_override or os.environ.get("DATABASE_URL") or settings.DATABASE_URL or "").strip()
        pg_conn = parse_pg_connection(env_url or None)
        effective_pg_port = pg_port_override or int(os.environ.get("POSTGRES_PORT") or pg_conn.get("port") or 5432)
        effective_api_port = int(os.environ.get("PORT") or 2026)

        locks_info = cls.inspect_locks_and_ports(r_app, r_data, effective_pg_port, effective_api_port)
        db_state = await cls._inspect_live_db(db, env_url, all_known_revs)
        snapshot_info = cls.inspect_latest_snapshot()

        current_revs = db_state.get("current_revisions", [])
        unknown_revs = db_state.get("unknown_revisions", [])
        pending_revs = cls.compute_pending_revisions(current_revs, heads, ordered_asc) if db_state.get("reachable") else []
        missing_tables = db_state.get("missing_core_tables", [])

        conflicts: List[Dict[str, Any]] = []
        has_pg_cluster = bool(datastore_info.get("has_local_cluster"))

        if not env_url and not has_pg_cluster and db is None:
            recommendation = "FRESH_INSTALL"
            reason = "No existing Data Vault cluster or runtime configuration detected; ready for clean setup."
            exit_code = 0
        else:
            if locks_info.get("stale_lock"):
                conflicts.append({
                    "code": "STALE_VAULT_LOCK",
                    "severity": "critical",
                    "title": "Stale Vault Lock Detected",
                    "summary": "An uncleaned lock file is blocking local Data Vault startup.",
                    "technical_detail": f"PID={locks_info.get('pid')} in {locks_info.get('pid_file')} is no longer active.",
                    "recommended_mode": "cleanup_locks",
                    "action_label": "Clear Stale Vault Locks",
                })

            if not db_state.get("reachable"):
                conflicts.append({
                    "code": "VAULT_UNREACHABLE",
                    "severity": "critical",
                    "title": "Data Vault Engine Unreachable",
                    "summary": "Unable to establish a live connection to the PrathamOne Data Vault.",
                    "technical_detail": db_state.get("error") or "Connection refused or timed out",
                    "recommended_mode": "cleanup_locks" if locks_info.get("stale_lock") else "restore_edu",
                    "action_label": "Clear Stale Vault Locks" if locks_info.get("stale_lock") else "Restore .edu v3 Backup",
                })

            if unknown_revs:
                conflicts.append({
                    "code": "UNKNOWN_SCHEMA_REVISION",
                    "severity": "critical",
                    "title": "Unrecognized Schema Revision",
                    "summary": "Database schema revision does not match this application release.",
                    "technical_detail": f"Unknown alembic_version entries: {', '.join(unknown_revs)}",
                    "recommended_mode": "restore_edu",
                    "action_label": "Restore .edu v3 Backup",
                })

            if db_state.get("reachable") and missing_tables:
                conflicts.append({
                    "code": "MISSING_CORE_TABLES",
                    "severity": "critical" if not db_state.get("has_institutions_table") else "warning",
                    "title": "Missing Core System Tables",
                    "summary": f"{len(missing_tables)} core table(s) or master baselines are missing.",
                    "technical_detail": f"Missing tables: {', '.join(missing_tables)}",
                    "recommended_mode": "rebuild_masters" if not pending_revs else "migrate",
                    "action_label": "Repair Canonical Masters" if not pending_revs else "Upgrade & Migrate",
                })

            if db_state.get("reachable") and pending_revs:
                conflicts.append({
                    "code": "SCHEMA_UPGRADE_REQUIRED",
                    "severity": "warning",
                    "title": "Schema Upgrade Pending",
                    "summary": f"{len(pending_revs)} forward schema upgrade step(s) are pending.",
                    "technical_detail": f"Current={current_revs or ['uninitialized']}, Target={heads}, Pending={pending_revs}",
                    "recommended_mode": "migrate",
                    "action_label": "Upgrade & Migrate",
                })

            if db_state.get("reachable") and db_state.get("has_institutions_table") and (
                db_state.get("permissions_count", 0) == 0 or db_state.get("canonical_subjects_count", 0) == 0
            ):
                conflicts.append({
                    "code": "MASTER_CATALOG_INCOMPLETE",
                    "severity": "warning",
                    "title": "Canonical Permissions or Subject Catalog Incomplete",
                    "summary": "Baseline RBAC permissions or canonical subjects need non-destructive repair.",
                    "technical_detail": (
                        f"roles={db_state.get('roles_count', 0)}, permissions={db_state.get('permissions_count', 0)}, "
                        f"canonical_subjects={db_state.get('canonical_subjects_count', 0)}"
                    ),
                    "recommended_mode": "rebuild_masters",
                    "action_label": "Repair Canonical Masters",
                })

            if not frontend_info.get("version_parity", True):
                conflicts.append({
                    "code": "FRONTEND_BACKEND_VERSION_MISMATCH",
                    "severity": "warning",
                    "title": "UI & Backend Build Version Mismatch",
                    "summary": "Web bundle version differs from running backend service version. Refresh browser cache or re-run installer upgrade.",
                    "technical_detail": f"frontend={frontend_info.get('version')}, backend={app_version}",
                    "recommended_mode": "manual",
                    "action_label": "Reload Application Shell",
                })

            ledger = db_state.get("ledger_parity") or {}
            if ledger and not ledger.get("is_reconciled", True):
                conflicts.append({
                    "code": "LEDGER_PARITY_VARIANCE",
                    "severity": "warning",
                    "title": "Financial Ledger Parity Variance Detected",
                    "summary": "Invoice and receipt totals show reconciliation variance.",
                    "technical_detail": (
                        f"variance={ledger.get('variance')}, broken_invoices={ledger.get('broken_invoices_count')}"
                    ),
                    "recommended_mode": "rebuild_indexes",
                    "action_label": "Optimize Vault Indexes",
                })

            if snapshot_info.get("stale"):
                conflicts.append({
                    "code": "SNAPSHOT_STALE",
                    "severity": "info",
                    "title": "Encrypted .edu v3 Backup Overdue",
                    "summary": "No verified .edu v3 snapshot captured within the last 36 hours.",
                    "technical_detail": (
                        f"latest={snapshot_info.get('latest_filename')}, age_hours={snapshot_info.get('latest_age_hours')}"
                    ),
                    "recommended_mode": "backup_now",
                    "action_label": "Create .edu v3 Backup",
                })

            if free_mb < MIN_RECOMMENDED_FREE_MB:
                conflicts.append({
                    "code": "LOW_DISK_SPACE",
                    "severity": "warning",
                    "title": "Low Storage Space on Data Volume",
                    "summary": f"Only {free_mb} MB free space remains on the PrathamOne data volume.",
                    "technical_detail": f"free_mb={free_mb}, recommended_min_mb={MIN_RECOMMENDED_FREE_MB}",
                    "recommended_mode": "manual",
                    "action_label": "Review Storage & Retention",
                })

            if not db_state.get("reachable"):
                recommendation = "MANUAL_INTERVENTION"
                reason = f"Data Vault could not be reached: {db_state.get('error') or 'connection unavailable'}."
                exit_code = 2
            elif unknown_revs:
                recommendation = "MANUAL_INTERVENTION"
                reason = f"Unrecognized schema revision(s) found: {', '.join(unknown_revs)}."
                exit_code = 2
            elif (not db_state.get("has_institutions_table") or not db_state.get("has_users_table")) and bootstrap_marker.is_file():
                recommendation = "RECOVERY_REQUIRED"
                reason = "Core institutional tables are missing despite prior installation completion."
                exit_code = 3
            elif pending_revs:
                recommendation = "UPGRADE_WITH_MIGRATION"
                reason = f"Data Vault requires {len(pending_revs)} forward schema upgrade step(s) to reach head."
                exit_code = 0
            elif any(c["severity"] in ("critical", "warning") for c in conflicts):
                recommendation = "REPAIR_RECOMMENDED"
                reason = conflicts[0]["summary"]
                exit_code = 0
            elif installed_version and installed_version != app_version:
                recommendation = "UPGRADE_STANDARD"
                reason = f"Upgrading runtime from {installed_version} to {app_version} with aligned schema."
                exit_code = 0
            else:
                recommendation = "UP_TO_DATE"
                reason = f"All Data Vault layers, schema revisions, and runtime services are aligned at v{app_version}."
                exit_code = 0

        try:
            from app.core.hardware import get_machine_hardware_fingerprint

            machine_fp = get_machine_hardware_fingerprint()
        except Exception:
            machine_fp = "UNKNOWN"

        lic_info = db_state.get("license") or {}
        registered_hw = lic_info.get("installation_id")
        hardware_match = None
        if registered_hw:
            hardware_match = registered_hw.strip().upper() == machine_fp.strip().upper()

        vault_engine_masked = cls.format_vault_engine_label(
            db_state.get("postgres_version") or datastore_info.get("binary_version"),
            datastore_info.get("cluster_major"),
        )
        schema_badge = cls.format_schema_badge(current_revs, heads, pending_revs)
        lic_status_raw = (lic_info.get("status") or "").strip()
        lic_tier = (lic_info.get("tier") or "").strip()
        if lic_info.get("serial_number") or lic_info.get("has_artifact"):
            license_display = f"{lic_tier or 'Registered'} ({lic_status_raw or 'Active'})"
        else:
            license_display = "Evaluation / Trial Sandbox"

        runtime_mode = getattr(settings, "runtime_target", "hosted")
        about_matrix = [
            {
                "id": "desktop_web_app",
                "label": "PrathamOne EduOS Desktop / Web App",
                "value": f"v{frontend_info['version']}",
                "badge": f"Build #{build_number}",
                "status": "healthy" if frontend_info["version_parity"] else "warning",
                "technical": f"frontend={frontend_info['version']}, source={frontend_info.get('source')}",
            },
            {
                "id": "backend_core",
                "label": "Backend Core Runtime",
                "value": f"v{app_version}",
                "badge": "Synced" if frontend_info["version_parity"] else "Drift Detected",
                "status": "healthy" if frontend_info["version_parity"] else "warning",
                "technical": f"runtime_target={runtime_mode}, build={build_number}",
            },
            {
                "id": "data_vault",
                "label": "PrathamOne Data Vault",
                "value": f"{vault_engine_masked} · {schema_badge}",
                "badge": "Aligned" if not pending_revs and not unknown_revs and db_state.get("reachable") else "Attention",
                "status": (
                    "critical"
                    if unknown_revs or not db_state.get("reachable")
                    else ("warning" if pending_revs else "healthy")
                ),
                "technical": (
                    f"alembic_version={', '.join(current_revs) if current_revs else 'none'}, "
                    f"head={', '.join(heads) if heads else 'none'}, "
                    f"engine={db_state.get('postgres_version') or datastore_info.get('binary_version') or 'unknown'}, "
                    f"cluster_major={datastore_info.get('cluster_major') or 'external'}"
                ),
            },
            {
                "id": "license_edition",
                "label": "License & Edition",
                "value": f"{getattr(settings, 'EDITION', 'Coaching Institute Edition')} · {license_display}",
                "badge": "Desktop Standalone" if runtime_mode == "desktop" else "Hosted Cloud",
                "status": "healthy",
                "technical": (
                    f"serial={lic_info.get('serial_number') or 'EVAL'}, "
                    f"hardware_match={hardware_match}"
                ),
            },
        ]

        version_history = await cls.get_version_history(db=db, db_url=env_url, limit=20)

        layers = [
            {
                "id": "backend",
                "label": "Backend Core Service",
                "status": "healthy",
                "version": app_version,
                "detail": f"Build {build_number}",
            },
            {
                "id": "frontend",
                "label": "Web Application Bundle",
                "status": "healthy" if frontend_info["version_parity"] else "warning",
                "version": frontend_info["version"],
                "detail": "Aligned with Backend" if frontend_info["version_parity"] else f"Expected v{app_version}",
            },
            {
                "id": "datastore",
                "label": "PrathamOne Data Vault Engine",
                "status": "healthy" if db_state.get("reachable") else "critical",
                "version": db_state.get("postgres_version") or datastore_info.get("binary_version") or "Unknown",
                "detail": (
                    f"{datastore_info.get('layout')} (Cluster v{datastore_info.get('cluster_major') or 'external'})"
                ),
            },
            {
                "id": "schema",
                "label": "Vault Schema Revision",
                "status": (
                    "critical"
                    if unknown_revs or not db_state.get("reachable")
                    else ("warning" if pending_revs else "healthy")
                ),
                "version": ", ".join(current_revs) if current_revs else "uninitialized",
                "detail": (
                    f"Target head: {', '.join(heads)}"
                    + (f" ({len(pending_revs)} pending)" if pending_revs else " (Aligned)")
                ),
            },
            {
                "id": "masters",
                "label": "Core Tables & Canonical Masters",
                "status": "critical" if missing_tables else "healthy",
                "version": f"{len(CORE_TABLES) - len(missing_tables)}/{len(CORE_TABLES)} core tables",
                "detail": (
                    f"Roles={db_state.get('roles_count', 0)} · Subjects={db_state.get('canonical_subjects_count', 0)}"
                    if not missing_tables
                    else f"Missing: {', '.join(missing_tables[:4])}"
                ),
            },
            {
                "id": "locks",
                "label": "Locks & Service Ports",
                "status": "critical" if locks_info.get("stale_lock") else "healthy",
                "version": f"Vault:{locks_info['pg_port']} · Web:{locks_info['api_port']}",
                "detail": "Stale PID lock detected" if locks_info.get("stale_lock") else "No blocking vault locks",
            },
            {
                "id": "snapshots",
                "label": "Encrypted .edu v3 Vault Backups",
                "status": "warning" if snapshot_info.get("stale") else "healthy",
                "version": snapshot_info.get("latest_filename") or "None",
                "detail": (
                    f"{snapshot_info.get('count', 0)} archive(s)"
                    + (
                        f" · {snapshot_info['latest_age_hours']}h ago"
                        if snapshot_info.get("latest_age_hours") is not None
                        else ""
                    )
                ),
            },
            {
                "id": "ledger",
                "label": "Financial Ledger Parity",
                "status": (
                    "warning"
                    if db_state.get("ledger_parity") and not db_state["ledger_parity"].get("is_reconciled", True)
                    else ("healthy" if db_state.get("reachable") else "info")
                ),
                "version": (
                    "Reconciled"
                    if not db_state.get("ledger_parity") or db_state["ledger_parity"].get("is_reconciled", True)
                    else f"Variance {db_state['ledger_parity'].get('variance')}"
                ),
                "detail": f"Free disk: {free_mb} MB",
            },
        ]

        report: Dict[str, Any] = {
            "status": (
                "critical"
                if exit_code in (2, 3)
                else ("warning" if any(c["severity"] in ("critical", "warning") for c in conflicts) else "healthy")
            ),
            "recommendation": recommendation,
            "reason": reason,
            "exit_code": exit_code,
            "target_version": app_version,
            "target_build": build_number,
            "installed_version": installed_version,
            "app_root": str(r_app),
            "data_root": str(r_data),
            "has_pg_cluster": has_pg_cluster,
            "pg_cluster_major": datastore_info.get("cluster_major"),
            "datastore": datastore_info,
            "frontend": frontend_info,
            "free_disk_mb": free_mb,
            "db_reachable": bool(db_state.get("reachable")),
            "postgres_version": db_state.get("postgres_version"),
            "schema_current": current_revs,
            "schema_target": heads,
            "pending_migrations": pending_revs,
            "pending_count": len(pending_revs),
            "missing_core_tables": missing_tables,
            "institutions_count": db_state.get("institutions_count", 0),
            "students_count": db_state.get("students_count", 0),
            "locks": locks_info,
            "snapshots": snapshot_info,
            "ledger_parity": db_state.get("ledger_parity"),
            "layers": layers,
            "conflicts": conflicts,
            "about_matrix": about_matrix,
            "version_history": version_history,
            "edition": getattr(settings, "EDITION", "Coaching Institute Edition"),
            "organization": getattr(settings, "ORGANIZATION", "Smritisys & AITDL Networks"),
            "runtime_target": runtime_mode,
            "vault_engine_masked": vault_engine_masked,
            "schema_badge": schema_badge,
            "license_status": license_display,
            "can_auto_repair": any(
                c.get("recommended_mode") in VALID_REPAIR_MODES for c in conflicts
            ),
            "license_present": bool(lic_info.get("has_artifact") or lic_info.get("serial_number")),
            "license_serial": lic_info.get("serial_number"),
            "license_registered_hardware": registered_hw,
            "machine_hardware_fingerprint": machine_fp,
            "hardware_match": hardware_match,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
        return exit_code, report

    @classmethod
    async def _capture_pre_repair_snapshot(
        cls,
        *,
        db: Optional[AsyncSession],
        db_url: str,
        mode: str,
        user: Any = None,
        institution_id: int = 1,
    ) -> Dict[str, Any]:
        """Attempt an automatic .edu v3 safety snapshot before any mutating repair when datastore is readable."""
        if mode == "cleanup_locks":
            return {
                "captured": False,
                "reason": "Skipped logical vault dump because datastore lock cleanup runs prior to service startup.",
            }

        own_engine = None
        session = db
        try:
            if session is None:
                if not db_url:
                    return {"captured": False, "reason": "No database URL configured for safety snapshot."}
                own_engine = create_async_engine(db_url, pool_pre_ping=True, poolclass=NullPool)
                session = async_sessionmaker(own_engine, expire_on_commit=False, class_=AsyncSession)()

            actor_user = user
            if actor_user is None:
                try:
                    from app.models.user import User

                    actor_user = (await session.execute(select(User).order_by(User.id.asc()).limit(1))).scalar_one_or_none()
                except Exception:
                    actor_user = None

            if actor_user is None:
                return {
                    "captured": False,
                    "reason": "Skipped .edu v3 snapshot because users table is not yet initialized.",
                }

            inst_id = institution_id or getattr(actor_user, "institution_id", None) or 1
            snap = await HousekeepingService.create_backup(
                session,
                user=actor_user,
                label=f"pre_repair_{mode}",
                backup_format="edu",
                notes=f"Automatic System Integrity & Recovery pre-repair safety snapshot before '{mode}'.",
                institution_id=inst_id,
            )
            return {
                "captured": True,
                "filename": snap.get("filename"),
                "sha256": snap.get("sha256"),
                "size_bytes": snap.get("size_bytes"),
            }
        except Exception as exc:
            logger.warning("Pre-repair .edu v3 snapshot fallback (%s): %s", mode, exc)
            return {"captured": False, "reason": f"Safety snapshot unavailable: {exc}"}
        finally:
            if own_engine is not None:
                if session is not None:
                    await session.close()
                await own_engine.dispose()

    @classmethod
    async def repair_canonical_masters(cls, session: AsyncSession) -> Dict[str, Any]:
        """Idempotently repair missing roles, baseline permissions, canonical subjects, and settings without altering live student, batch, board-active, or fee ledger records."""
        from app.core.database import Base
        from app.core.permissions_seed import ensure_baseline_role_permissions
        from app.models.institution import Institution
        from app.models.subject import CanonicalSubject
        from app.models.board import Board

        backend_path_str = str(cls.resolve_paths()[1])
        if backend_path_str not in sys.path:
            sys.path.insert(0, backend_path_str)
        from seed import ALL_CANONICAL_SUBJECTS, ALL_INDIAN_BOARDS

        # Ensure any missing ORM tables exist cleanly without altering existing table schemas/data
        conn = await session.connection()
        await conn.run_sync(Base.metadata.create_all)

        await ensure_baseline_role_permissions(session)

        inst = (await session.execute(select(Institution).order_by(Institution.id.asc()).limit(1))).scalar_one_or_none()
        created_subjects = 0
        created_boards = 0

        if inst is not None:
            existing_codes = {
                (b.code or "").strip().upper()
                for b in (
                    await session.execute(select(Board).where(Board.institution_id == inst.id))
                ).scalars().all()
            }
            for b_data in ALL_INDIAN_BOARDS:
                code = b_data["code"].strip().upper()
                if code not in existing_codes:
                    session.add(
                        Board(
                            institution_id=inst.id,
                            name=b_data["name"],
                            code=code,
                            description=b_data["description"],
                            is_active=bool(b_data.get("is_active", False)),
                        )
                    )
                    existing_codes.add(code)
                    created_boards += 1

            existing_subj_rows = (
                await session.execute(
                    select(CanonicalSubject.code, func.lower(func.trim(CanonicalSubject.name))).where(
                        CanonicalSubject.institution_id == inst.id
                    )
                )
            ).all()
            existing_subj_codes = {(c or "").strip().upper() for c, _ in existing_subj_rows if c}
            existing_subj_names = {(n or "").strip().lower() for _, n in existing_subj_rows if n}

            for s_data in ALL_CANONICAL_SUBJECTS:
                scode = s_data["code"].strip().upper()
                sname = s_data["name"].strip()
                if scode not in existing_subj_codes and sname.lower() not in existing_subj_names:
                    session.add(
                        CanonicalSubject(
                            institution_id=inst.id,
                            name=sname,
                            code=scode,
                            category=s_data["category"],
                            description=s_data.get("description"),
                            aliases=s_data.get("aliases"),
                            is_active=True,
                        )
                    )
                    existing_subj_codes.add(scode)
                    existing_subj_names.add(sname.lower())
                    created_subjects += 1

        await session.commit()
        return {
            "tables_verified": True,
            "roles_permissions_synced": True,
            "boards_inserted": created_boards,
            "canonical_subjects_inserted": created_subjects,
            "live_data_preserved": True,
        }

    @classmethod
    async def repair(
        cls,
        mode: str,
        *,
        db: Optional[AsyncSession] = None,
        user: Any = None,
        app_root: Optional[Path] = None,
        backend_dir: Optional[Path] = None,
        data_root: Optional[Path] = None,
        db_url_override: Optional[str] = None,
        actor: str = "system_integrity",
        institution_id: int = 1,
    ) -> Dict[str, Any]:
        """Execute a safe, idempotent recovery action with automatic pre-repair .edu v3 protection."""
        clean_mode = (mode or "").strip().lower()
        if clean_mode not in VALID_REPAIR_MODES:
            raise ValueError(f"Unsupported repair mode '{mode}'. Valid modes: {', '.join(VALID_REPAIR_MODES)}")

        r_app, r_backend, r_data = cls.resolve_paths(app_root, backend_dir, data_root)
        env_url = (db_url_override or os.environ.get("DATABASE_URL") or settings.DATABASE_URL or "").strip()

        pre_backup = await cls._capture_pre_repair_snapshot(
            db=db,
            db_url=env_url,
            mode=clean_mode,
            user=user,
            institution_id=institution_id,
        )

        details: Dict[str, Any] = {}
        if clean_mode == "cleanup_locks":
            pg_conn = parse_pg_connection(env_url or None)
            locks = cls.inspect_locks_and_ports(
                r_app,
                r_data,
                int(os.environ.get("POSTGRES_PORT") or pg_conn.get("port") or 5432),
                int(os.environ.get("PORT") or 2026),
            )
            pid_file = Path(locks["pid_file"])
            removed_lock = False
            terminated_pid = None
            if pid_file.is_file():
                pid_val = locks.get("pid")
                if locks.get("pid_alive") and pid_val and "postgres" in str(locks.get("pid_process") or "").lower() and not locks.get("pg_port_open"):
                    if _terminate_orphan_datastore_pid(int(pid_val)):
                        terminated_pid = pid_val
                if not locks.get("pid_alive") or terminated_pid is not None or pid_val is None:
                    try:
                        pid_file.unlink()
                        removed_lock = True
                    except Exception as exc:
                        raise RuntimeError(f"Unable to remove lock file {pid_file}: {exc}") from exc
            details = {
                "lock_file": str(pid_file),
                "stale_lock_removed": removed_lock,
                "terminated_orphan_pid": terminated_pid,
                "post_check_clean": not pid_file.is_file() or bool(locks.get("pg_port_open")),
            }

        elif clean_mode == "migrate":
            heads, _known, ordered_asc = cls.get_alembic_script_info(r_backend)
            before_state = await cls._inspect_live_db(db, env_url, set(ordered_asc))
            schema_before = before_state.get("current_revisions", [])
            alembic_ini = r_backend / "alembic.ini"
            if not alembic_ini.is_file():
                raise RuntimeError(f"Missing migration configuration at {alembic_ini}")

            def _run_upgrade() -> None:
                from alembic import command
                from alembic.config import Config

                cfg = Config(str(alembic_ini))
                cfg.set_main_option("script_location", str(r_backend / "alembic"))
                if env_url:
                    cfg.set_main_option("sqlalchemy.url", env_url.replace("%", "%%"))
                    cfg.attributes["database_url"] = env_url
                command.upgrade(cfg, "head")

            await asyncio.to_thread(_run_upgrade)
            after_state = await cls._inspect_live_db(db, env_url, set(ordered_asc))
            schema_after = after_state.get("current_revisions", [])
            if heads and set(schema_after) != set(heads):
                raise RuntimeError(f"Post-migration schema verification failed: expected {heads}, got {schema_after}")

            app_version, build_number = cls.resolve_version_metadata(r_app)
            marker = r_data / ".bootstrap_complete"
            try:
                marker.parent.mkdir(parents=True, exist_ok=True)
                marker.write_text(
                    json.dumps(
                        {
                            "version": app_version,
                            "build_number": build_number,
                            "schema_revisions": schema_after,
                            "updated_at": datetime.now(timezone.utc).isoformat(),
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
            except Exception:
                pass
            details = {
                "schema_before": schema_before,
                "schema_after": schema_after,
                "target_heads": heads,
            }

        elif clean_mode == "rebuild_indexes":
            if not env_url:
                raise RuntimeError("No DATABASE_URL configured for index optimization.")
            pg = parse_pg_connection(env_url)
            dbname = pg["dbname"]
            if not re.match(r"^[a-zA-Z0-9_]+$", dbname):
                raise ValueError(f"Refusing index maintenance on invalid database identifier: {dbname}")
            if db is not None:
                await db.commit()

            autocommit_engine = create_async_engine(
                env_url,
                isolation_level="AUTOCOMMIT",
                pool_pre_ping=True,
                poolclass=NullPool,
            )
            try:
                async with autocommit_engine.connect() as conn:
                    await conn.execute(text(f'REINDEX DATABASE "{dbname}"'))
                    await conn.execute(text("VACUUM (ANALYZE)"))
            finally:
                await autocommit_engine.dispose()

            HousekeepingService.invalidate_backups_cache()
            details = {
                "database": dbname,
                "operations": ["REINDEX DATABASE", "VACUUM (ANALYZE)", "cache_invalidated"],
            }

        elif clean_mode == "rebuild_masters":
            own_engine = None
            session = db
            try:
                if session is None:
                    if not env_url:
                        raise RuntimeError("No DATABASE_URL configured for canonical master repair.")
                    os.environ["DATABASE_URL"] = env_url
                    own_engine = create_async_engine(env_url, pool_pre_ping=True, poolclass=NullPool)
                    session = async_sessionmaker(own_engine, expire_on_commit=False, class_=AsyncSession)()
                details = await cls.repair_canonical_masters(session)
            finally:
                if own_engine is not None:
                    if session is not None:
                        await session.close()
                    await own_engine.dispose()

        _append_history_event({
            "action": f"INTEGRITY_REPAIR_{clean_mode.upper()}",
            "status": "success",
            "actor": getattr(user, "username", None) or actor,
            "mode": clean_mode,
            "pre_repair_backup": pre_backup.get("filename"),
            "details": json.dumps(details),
        })

        event_type = "MIGRATE" if clean_mode == "migrate" else "REPAIR"
        await cls.record_version_event(
            event_type=event_type,
            status="SUCCESS",
            actor=getattr(user, "username", None) or actor,
            notes=f"System Integrity action '{clean_mode}' completed.",
            db=db,
            app_root=r_app,
            backend_dir=r_backend,
            data_root=r_data,
            db_url_override=env_url,
            only_if_advanced=False,
        )

        return {
            "mode": clean_mode,
            "status": "success",
            "actor": getattr(user, "username", None) or actor,
            "pre_repair_backup": pre_backup,
            "details": details,
            "repaired_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def format_vault_engine_label(postgres_version: Optional[str], cluster_major: Optional[str]) -> str:
        """Format internal datastore version into a white-labeled Vault Engine string."""
        major = (cluster_major or "").strip()
        if not major and postgres_version:
            m = re.search(r"(\d+)(?:\.\d+)?", str(postgres_version))
            if m:
                major = m.group(1)
        return f"Vault Engine v{major}" if major else "Vault Engine v16"

    @staticmethod
    def format_schema_badge(
        current_revs: List[str],
        heads: List[str],
        pending_revs: List[str],
    ) -> str:
        """Return clean UI schema revision badge hiding raw migration file identifiers."""
        if not current_revs:
            return "Schema Uninitialized"
        primary = current_revs[0]
        m = re.match(r"^(\d+)_", primary)
        rev_tag = f"R{m.group(1)}" if m else f"R{primary[:6]}"
        if heads and set(current_revs) == set(heads) and not pending_revs:
            return f"Schema {rev_tag} · Aligned"
        if pending_revs:
            return f"Schema {rev_tag} · {len(pending_revs)} Pending"
        return f"Schema {rev_tag}"

    @classmethod
    async def get_version_history(
        cls,
        *,
        db: Optional[AsyncSession] = None,
        db_url: str = "",
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """Read chronological entries from system_version_history safely inside a savepoint."""
        own_engine = None
        session = db
        try:
            if session is None:
                if not db_url:
                    return []
                own_engine = create_async_engine(db_url, pool_pre_ping=True, poolclass=NullPool)
                session = async_sessionmaker(own_engine, expire_on_commit=False, class_=AsyncSession)()

            async with session.begin_nested():
                reg = (await session.execute(text("SELECT to_regclass('public.system_version_history')"))).scalar_one_or_none()
                if not reg:
                    return []
                rows = (
                    await session.execute(
                        select(SystemVersionHistory)
                        .order_by(SystemVersionHistory.id.desc())
                        .limit(max(1, min(int(limit), 100)))
                    )
                ).scalars().all()

            items: List[Dict[str, Any]] = []
            for row in rows:
                rev = row.schema_revision or ""
                m = re.match(r"^(\d+)_", rev)
                short_rev = f"R{m.group(1)}" if m else (rev[:12] or "—")
                items.append({
                    "id": row.id,
                    "app_version": row.app_version,
                    "build_number": row.build_number,
                    "schema_revision": rev,
                    "schema_label": short_rev,
                    "vault_engine_version": row.vault_engine_version or "Vault Engine v16",
                    "runtime_target": row.runtime_target,
                    "event_type": row.event_type,
                    "status": row.status,
                    "actor": row.actor or "system",
                    "notes": row.notes,
                    "recorded_at": row.recorded_at.isoformat() if row.recorded_at else None,
                })
            return items
        except Exception as exc:
            logger.debug("Skipping system_version_history lookup: %s", exc)
            return []
        finally:
            if own_engine is not None:
                if session is not None:
                    await session.close()
                await own_engine.dispose()

    @classmethod
    async def record_version_event(
        cls,
        *,
        event_type: str = "UPGRADE",
        status: str = "SUCCESS",
        actor: str = "system",
        notes: Optional[str] = None,
        db: Optional[AsyncSession] = None,
        app_root: Optional[Path] = None,
        backend_dir: Optional[Path] = None,
        data_root: Optional[Path] = None,
        db_url_override: Optional[str] = None,
        only_if_advanced: bool = False,
        schema_revision_override: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Safely append a version/schema lifecycle record to system_version_history.
        When only_if_advanced=True, skips insertion if the latest SUCCESS entry already
        matches the active app_version, schema_revision, and runtime_target.
        """
        clean_event = (event_type or "UPGRADE").strip().upper()
        clean_status = (status or "SUCCESS").strip().upper()
        r_app, r_backend, r_data = cls.resolve_paths(app_root, backend_dir, data_root)
        app_version, build_number = cls.resolve_version_metadata(r_app)
        heads, _, _ = cls.get_alembic_script_info(r_backend)
        datastore_info = cls.inspect_datastore_runtime(r_app, r_data)
        runtime_mode = getattr(settings, "runtime_target", "hosted")
        env_url = (db_url_override or os.environ.get("DATABASE_URL") or settings.DATABASE_URL or "").strip()

        own_engine = None
        session = db
        try:
            if session is None:
                if not env_url:
                    return None
                own_engine = create_async_engine(env_url, pool_pre_ping=True, poolclass=NullPool)
                session = async_sessionmaker(own_engine, expire_on_commit=False, class_=AsyncSession)()

            async with session.begin_nested():
                reg = (await session.execute(text("SELECT to_regclass('public.system_version_history')"))).scalar_one_or_none()
                if not reg:
                    return None

                live_pg_ver = None
                try:
                    live_pg_ver = (await session.execute(text("SELECT version()"))).scalar_one_or_none()
                except Exception:
                    pass

                schema_rev = (schema_revision_override or "").strip()
                if not schema_rev:
                    try:
                        has_alembic = (
                            await session.execute(text("SELECT to_regclass('public.alembic_version')"))
                        ).scalar_one_or_none()
                        if has_alembic:
                            revs = (
                                await session.execute(text("SELECT version_num FROM alembic_version ORDER BY version_num DESC LIMIT 1"))
                            ).scalars().all()
                            if revs:
                                schema_rev = str(revs[0])
                    except Exception:
                        pass
                if not schema_rev:
                    schema_rev = heads[0] if heads else "unknown"

                masked_vault = cls.format_vault_engine_label(
                    str(live_pg_ver) if live_pg_ver else datastore_info.get("binary_version"),
                    datastore_info.get("cluster_major"),
                )

                if only_if_advanced and clean_status == "SUCCESS":
                    latest = (
                        await session.execute(
                            select(SystemVersionHistory)
                            .where(SystemVersionHistory.status == "SUCCESS")
                            .order_by(SystemVersionHistory.id.desc())
                            .limit(1)
                        )
                    ).scalar_one_or_none()
                    if latest is None:
                        if clean_event == "UPGRADE":
                            clean_event = "INSTALL"
                    elif (
                        latest.app_version == app_version
                        and latest.schema_revision == schema_rev
                        and latest.runtime_target == runtime_mode
                    ):
                        return None

                entry = SystemVersionHistory(
                    app_version=app_version,
                    build_number=build_number,
                    schema_revision=schema_rev,
                    vault_engine_version=masked_vault,
                    runtime_target=runtime_mode,
                    event_type=clean_event,
                    status=clean_status,
                    actor=actor,
                    notes=notes,
                )
                session.add(entry)
                await session.flush()
                created_id = entry.id

            if own_engine is not None or db is not None:
                await session.commit()

            return {
                "id": created_id,
                "app_version": app_version,
                "build_number": build_number,
                "schema_revision": schema_rev,
                "vault_engine_version": masked_vault,
                "runtime_target": runtime_mode,
                "event_type": clean_event,
                "status": clean_status,
            }
        except Exception as exc:
            logger.debug("Skipped system_version_history write (%s): %s", clean_event, exc)
            return None
        finally:
            if own_engine is not None:
                if session is not None:
                    await session.close()
                await own_engine.dispose()
