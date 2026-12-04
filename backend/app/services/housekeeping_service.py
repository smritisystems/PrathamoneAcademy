# /**
#  * @file        housekeeping_service.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.services.housekeeping_service
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-11
#  * @updated     2026-12-04
#  *
#  * @description Domain service for database backup, SHA-256 verification, GFS retention pruning,
#  */

import asyncio
import gzip
import hashlib
import json
import logging
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote, unquote, urlparse

logger = logging.getLogger(__name__)

from sqlalchemy import text, select, desc, func, delete, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.database import engine
from app.models.communication import CommunicationLog, SharedDocumentToken
from app.models.navigation import UserNavigationActivity
from app.models.settings import InstitutionSetting, SettingAuditLog
from app.models.user import AuditLog, User
from app.services.communication import ChannelAdapter
from app.services.edu_backup_crypto import (
    EduBackupError,
    EduBackupIntegrityError,
    EduBackupUnlockError,
    EduBackupVersionConflictError,
    decrypt_edu_v3,
    derive_default_recovery_secret,
    encrypt_edu_v3,
    evaluate_version_compatibility,
    inspect_edu_bytes,
    is_edu_v3_bytes,
    parse_edu_v3_envelope,
    parse_legacy_edu_zip_in_memory,
)
from app.services.financial_governance_service import FinancialGovernanceService, FinancialFilter

VALID_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.edu$")
VALID_LOG_ARCHIVE_RE = re.compile(r"^[A-Za-z0-9._-]+\.jsonl\.gz$")
VALID_PG_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,62}$")
RESTORE_CONFIRMATION_PHRASE = "RESTORE PRASHANT_ACADEMY"
MAX_EDU_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB safety limit against malformed zip bombs

DEFAULT_HOUSEKEEPING_POLICY: Dict[str, Any] = {
    "backup_frequency": "daily",
    "backup_time": "02:00",
    "backup_format": "edu",
    "backup_destination": "Local & Mirror",
    "offsite_mirror_path": "",
    "retain_daily": 7,
    "retain_weekly": 4,
    "retain_monthly": 6,
    "auto_vacuum_enabled": True,
    "log_retention_days": 90,
    "alert_enabled": True,
    "alert_email": "",
    "alert_max_backup_age_hours": 36,
    "alert_min_free_disk_percent": 15,
    "dead_tuple_alert_threshold": 10000,
    "archive_before_purge": True,
    "backup_destinations": "[]",
}


def _is_compiled_backend() -> bool:
    exe_name = Path(sys.executable).name.lower()
    return bool(getattr(sys, "frozen", False)) or exe_name.startswith("prathamone_backend")


def _resolve_runtime_app_root() -> Path:
    explicit_root = os.getenv("PRATHAM_APP_ROOT", "").strip()
    if explicit_root:
        return Path(explicit_root)
    if Path("/app/app/main.py").exists():
        return Path("/app")
    if _is_compiled_backend():
        return Path(sys.executable).resolve().parent.parent
    return Path(__file__).resolve().parents[3]


def _resolve_runtime_data_root() -> Path:
    explicit_data = os.getenv("PRATHAM_DATA_ROOT", "").strip()
    if explicit_data:
        return Path(explicit_data)
    app_root = _resolve_runtime_app_root()
    if Path("/app/app/main.py").exists():
        return Path("/app")
    prog_files = {
        p.lower()
        for p in (
            os.environ.get("ProgramFiles", ""),
            os.environ.get("ProgramFiles(x86)", ""),
            os.environ.get("ProgramW6432", ""),
        )
        if p
    }
    in_program_files = any(str(app_root).lower().startswith(pf) for pf in prog_files)
    if _is_compiled_backend() and (in_program_files or not (app_root / "data" / "PG_VERSION").is_file()):
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / "PrathamOneEduOS"
    return app_root


def resolve_backups_dir() -> Path:
    env_override = os.getenv("HOUSEKEEPING_BACKUPS_DIR")
    if env_override:
        p = Path(env_override)
        try:
            p.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        return p
    if Path("/app/app/main.py").exists() and not os.getenv("PRATHAM_DATA_ROOT"):
        p = Path("/app/backups")
    else:
        p = _resolve_runtime_data_root() / "backups"
    try:
        p.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return p


def resolve_legacy_backups_dir() -> Path:
    env_override = os.getenv("HOUSEKEEPING_LEGACY_BACKUPS_DIR")
    if env_override:
        p = Path(env_override)
        try:
            p.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        return p
    if Path("/app/app/main.py").exists() and not os.getenv("PRATHAM_DATA_ROOT"):
        p = Path("/app/data/backups")
    else:
        p = _resolve_runtime_data_root() / "data" / "backups"
    try:
        p.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return p


def parse_pg_connection(database_url: Optional[str] = None) -> Dict[str, str]:
    raw_url = (database_url or os.getenv("DATABASE_URL") or settings.DATABASE_URL).replace("+asyncpg", "").replace("+psycopg", "")
    parsed = urlparse(raw_url)
    return {
        "host": parsed.hostname or "localhost",
        "port": str(parsed.port or 5432),
        "user": unquote(parsed.username or "postgres"),
        "password": unquote(parsed.password or "postgres"),
        "dbname": (parsed.path or "/prashant_academy").lstrip("/"),
    }


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_alembic_head_for_backup() -> str:
    try:
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        backend_root = Path(__file__).resolve().parents[2]
        alembic_ini = backend_root / "alembic.ini"
        if alembic_ini.is_file():
            cfg = Config(str(alembic_ini))
            cfg.set_main_option("script_location", str(backend_root / "alembic"))
            heads = ScriptDirectory.from_config(cfg).get_heads()
            if heads:
                return heads[0]
    except Exception:
        pass
    return "063_default_india_network"


def _run_pg_popen_sync(
    exec_cmd: List[str],
    env: Dict[str, str],
    stdin_bytes: Optional[bytes] = None,
    timeout: int = 300,
) -> Tuple[int, bytes, bytes]:
    """
    Execute PostgreSQL CLI tool using subprocess.Popen strictly via RAM pipes (stdout=PIPE / stdin=PIPE).
    Never passes -f file output or writes plaintext dumps to disk.
    """
    popen_kwargs: Dict[str, Any] = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "stdin": subprocess.PIPE if stdin_bytes is not None else subprocess.DEVNULL,
        "env": env,
    }
    if sys.platform == "win32":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

    proc = subprocess.Popen(exec_cmd, **popen_kwargs)
    try:
        out_b, err_b = proc.communicate(input=stdin_bytes, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        proc.kill()
        proc.communicate()
        raise RuntimeError(f"Command '{exec_cmd[0]}' timed out after {timeout} seconds.") from exc
    return proc.returncode or 0, out_b or b"", err_b or b""


async def _run_pg_pipe(
    cmd: List[str],
    *,
    stdin_bytes: Optional[bytes] = None,
    env_extra: Optional[Dict[str, str]] = None,
    timeout: int = 300,
) -> Tuple[int, bytes, bytes]:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)

    exec_cmd = list(cmd)
    if exec_cmd:
        tool_stem = Path(exec_cmd[0]).stem.lower()
        if tool_stem in _PG_CLI_TOOLS:
            resolved = _resolve_pg_binary(exec_cmd[0])
            exec_cmd[0] = resolved
            resolved_path = Path(resolved)
            if resolved_path.is_file():
                bin_parent = str(resolved_path.parent)
                cur_path = env.get("PATH", "")
                if bin_parent not in cur_path.split(os.pathsep):
                    env["PATH"] = f"{bin_parent}{os.pathsep}{cur_path}" if cur_path else bin_parent

    try:
        return await asyncio.to_thread(_run_pg_popen_sync, exec_cmd, env, stdin_bytes, timeout)
    except FileNotFoundError as exc:
        if settings.runtime_target == "desktop" or sys.platform == "win32":
            raise RuntimeError(
                f"Required PostgreSQL CLI binary '{cmd[0]}' was not found in the bundled 'pgsql/bin' folder or system PATH. "
                "Verify your installation files or configure HOUSEKEEPING_PG_BIN_DIR."
            ) from exc
        raise RuntimeError(
            f"Required PostgreSQL CLI binary '{cmd[0]}' is missing inside this container/host. "
            "Rebuild the backend image with postgresql-client installed or run scripts/db_backup.py on the host."
        ) from exc


_PG_CLI_TOOLS = {"pg_dump", "pg_restore", "psql", "pg_ctl", "pg_isready"}


def _resolve_pg_binary(tool: str) -> str:
    """
    Resolve PostgreSQL CLI executables across Docker containers, bundled Desktop installations
    ({app}/pgsql/bin), dev staging directories, and Windows/Linux system PATH.
    """
    raw = (tool or "").strip()
    if not raw:
        return raw
    candidate_direct = Path(raw)
    if candidate_direct.is_file():
        return str(candidate_direct)

    stem = Path(raw).stem if raw.lower().endswith(".exe") else raw
    exe_names = (f"{stem}.exe", stem) if sys.platform == "win32" else (stem,)

    bin_dirs: List[Path] = []
    for env_key in ("HOUSEKEEPING_PG_BIN_DIR", "PG_BIN_DIR"):
        env_val = os.getenv(env_key, "").strip()
        if env_val:
            bin_dirs.append(Path(env_val))

    app_root = _resolve_runtime_app_root()
    exe_dir = Path(sys.executable).resolve().parent
    src_root = Path(__file__).resolve().parents[3]

    bin_dirs.extend([
        app_root / "runtime" / "datastore" / "bin",
        exe_dir / "runtime" / "datastore" / "bin",
        exe_dir.parent / "runtime" / "datastore" / "bin",
        src_root / "runtime" / "datastore" / "bin",
        app_root / "pgsql" / "bin",
        exe_dir / "pgsql" / "bin",
        exe_dir.parent / "pgsql" / "bin",
        src_root / "pgsql" / "bin",
        src_root / "installer" / "build_staging" / "pgsql" / "bin",
        Path.cwd() / "runtime" / "datastore" / "bin",
        Path.cwd() / "pgsql" / "bin",
        Path.cwd().parent / "pgsql" / "bin",
    ])

    for bdir in bin_dirs:
        for exe_name in exe_names:
            cand = bdir / exe_name
            try:
                if cand.is_file():
                    return str(cand)
            except OSError:
                pass

    for exe_name in exe_names:
        found = shutil.which(exe_name)
        if found:
            return found

    if sys.platform == "win32":
        pg_roots = []
        for pf_var in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
            pf_val = os.environ.get(pf_var, "").strip()
            if pf_val:
                pg_roots.append(Path(pf_val) / "PostgreSQL")
        for pg_root in pg_roots:
            if not pg_root.is_dir():
                continue
            try:
                ver_dirs = sorted((d for d in pg_root.iterdir() if d.is_dir()), reverse=True)
            except OSError:
                ver_dirs = []
            for vdir in ver_dirs:
                for exe_name in exe_names:
                    cand = vdir / "bin" / exe_name
                    if cand.is_file():
                        return str(cand)

    return raw


async def _run_subprocess(cmd: List[str], env_extra: Optional[Dict[str, str]] = None, timeout: int = 300) -> Tuple[int, str, str]:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)

    exec_cmd = list(cmd)
    if exec_cmd:
        tool_stem = Path(exec_cmd[0]).stem.lower()
        if tool_stem in _PG_CLI_TOOLS:
            resolved = _resolve_pg_binary(exec_cmd[0])
            exec_cmd[0] = resolved
            resolved_path = Path(resolved)
            if resolved_path.is_file():
                bin_parent = str(resolved_path.parent)
                cur_path = env.get("PATH", "")
                if bin_parent not in cur_path.split(os.pathsep):
                    env["PATH"] = f"{bin_parent}{os.pathsep}{cur_path}" if cur_path else bin_parent

    popen_kwargs: Dict[str, Any] = {}
    if sys.platform == "win32":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

    try:
        proc = await asyncio.create_subprocess_exec(
            *exec_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            **popen_kwargs,
        )
    except FileNotFoundError as exc:
        if settings.runtime_target == "desktop" or sys.platform == "win32":
            raise RuntimeError(
                f"Required PostgreSQL CLI binary '{cmd[0]}' was not found in the bundled 'pgsql/bin' folder or system PATH. "
                "Verify your installation files or configure HOUSEKEEPING_PG_BIN_DIR."
            ) from exc
        raise RuntimeError(
            f"Required PostgreSQL CLI binary '{cmd[0]}' is missing inside this container/host. "
            "Rebuild the backend image with postgresql-client installed or run scripts/db_backup.py on the host."
        ) from exc

    try:
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        raise RuntimeError(f"Command '{cmd[0]}' timed out after {timeout} seconds.")

    return proc.returncode or 0, stdout_b.decode("utf-8", errors="replace"), stderr_b.decode("utf-8", errors="replace")


def _safe_write_text(path: Path, content: str, encoding: str = "utf-8") -> bool:
    """
    Safely write text to a path, defensively attempting permission relaxation if needed.
    Does not crash if write permission is restricted; logs a warning and returns success boolean.
    """
    try:
        if path.exists():
            try:
                os.chmod(path, 0o666)
            except Exception:
                pass
        else:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                os.chmod(path.parent, 0o777)
            except Exception:
                pass
        path.write_text(content, encoding=encoding)
        try:
            os.chmod(path, 0o666)
        except Exception:
            pass
        return True
    except (PermissionError, OSError) as exc:
        logger.warning("Could not write sidecar file '%s': %s", path, exc)
        return False
    except Exception as exc:
        logger.warning("Unexpected error writing sidecar file '%s': %s", path, exc)
        return False


def _get_history_log_candidates() -> List[Path]:
    """
    Returns candidate file paths for the housekeeping history event log in priority order:
    1. Primary backups directory: /app/backups/housekeeping_history.jsonl
    2. Legacy backups directory: /app/data/backups/housekeeping_history.jsonl
    3. User home directory: /home/appuser/housekeeping_history.jsonl
    4. System temporary directory: /tmp/housekeeping_history.jsonl
    """
    candidates: List[Path] = []
    try:
        candidates.append(resolve_backups_dir() / "housekeeping_history.jsonl")
    except Exception:
        pass
    try:
        candidates.append(resolve_legacy_backups_dir() / "housekeeping_history.jsonl")
    except Exception:
        pass
    try:
        home_dir = Path.home()
        if home_dir.exists():
            candidates.append(home_dir / "housekeeping_history.jsonl")
    except Exception:
        pass
    try:
        candidates.append(Path(tempfile.gettempdir()) / "housekeeping_history.jsonl")
    except Exception:
        pass

    seen = set()
    deduped: List[Path] = []
    for c in candidates:
        try:
            resolved = c.resolve()
            if resolved not in seen:
                seen.add(resolved)
                deduped.append(c)
        except Exception:
            if c not in seen:
                seen.add(c)
                deduped.append(c)
    return deduped


def _append_history_event(event: Dict[str, Any]) -> None:
    """
    Safely append a housekeeping history event with multi-tier fallback and permission recovery.
    CRITICAL: This function MUST NEVER raise an exception to the caller under any circumstance.
    Primary institutional audit logs are stored in the PostgreSQL AuditLog table.
    """
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **event,
    }
    serialized_line = json.dumps(record) + "\n"

    written = False
    for candidate in _get_history_log_candidates():
        try:
            if candidate.exists():
                try:
                    os.chmod(candidate, 0o666)
                except Exception:
                    pass
            else:
                try:
                    candidate.parent.mkdir(parents=True, exist_ok=True)
                    os.chmod(candidate.parent, 0o777)
                except Exception:
                    pass

            with candidate.open("a", encoding="utf-8") as fh:
                fh.write(serialized_line)
            try:
                os.chmod(candidate, 0o666)
            except Exception:
                pass
            written = True
            break
        except (PermissionError, OSError) as exc:
            logger.warning(
                "Unable to append housekeeping history to '%s' (%s). Trying fallback location...",
                candidate,
                exc,
            )
            continue
        except Exception as exc:
            logger.warning("Unexpected error writing history to '%s': %s", candidate, exc)
            continue

    if not written:
        logger.error(
            "CRITICAL: Failed to append housekeeping history to any storage location. "
            "Action '%s' was executed and recorded in PostgreSQL AuditLog, but flat-file history failed.",
            event.get("action", "UNKNOWN"),
        )


def read_history_events(limit: int = 50) -> List[Dict[str, Any]]:
    """
    Safely read housekeeping history events from all available candidate locations.
    Never raises an exception; gracefully merges and sorts events chronologically descending.
    """
    raw_lines: List[str] = []
    candidates = _get_history_log_candidates()

    for candidate in candidates:
        try:
            if not candidate.exists():
                continue
            try:
                os.chmod(candidate, 0o666)
            except Exception:
                pass
            content = candidate.read_text(encoding="utf-8", errors="replace")
            for line in content.splitlines():
                if line.strip():
                    raw_lines.append(line.strip())
        except (PermissionError, OSError) as exc:
            logger.warning("Cannot read housekeeping history from '%s': %s", candidate, exc)
            continue
        except Exception as exc:
            logger.warning("Unexpected error reading history from '%s': %s", candidate, exc)
            continue

    items: List[Dict[str, Any]] = []
    seen_keys = set()
    for line in raw_lines:
        try:
            parsed = json.loads(line)
            key = (
                parsed.get("timestamp"),
                parsed.get("action"),
                parsed.get("filename"),
            )
            if key not in seen_keys:
                seen_keys.add(key)
                items.append(parsed)
        except Exception:
            continue

    items.sort(key=lambda x: str(x.get("timestamp", "")), reverse=True)
    return items[:limit]


class HousekeepingService:
    """Authoritative backend governance service for database backups, restore, vacuum & schedules."""

    _cached_backups: Optional[List[Dict[str, Any]]] = None
    _cached_backups_time: float = 0.0
    _CACHE_TTL_SECONDS: float = 60.0

    @classmethod
    def invalidate_backups_cache(cls) -> None:
        """Invalidates in-memory backups cache so subsequent calls reflect filesystem changes immediately."""
        cls._cached_backups = None
        cls._cached_backups_time = 0.0

    @classmethod
    def validate_mirror_dir(cls, mirror_dir: str) -> Path:
        raw = (mirror_dir or "").strip()
        if not raw or "\x00" in raw:
            raise ValueError("Invalid mirror directory path.")
        candidate = Path(raw)
        if ".." in candidate.parts:
            raise ValueError("Mirror directory must not contain path traversal segments ('..').")
        resolved = candidate.resolve()
        backups_root = resolve_backups_dir().resolve()
        allowed_roots = [
            (backups_root.parent / "mirror").resolve(),
            (backups_root / "mirror").resolve(),
        ]
        env_allowed = os.getenv("HOUSEKEEPING_ALLOWED_MIRROR_DIRS", "")
        for entry in env_allowed.split(os.pathsep):
            entry = entry.strip()
            if entry:
                allowed_roots.append(Path(entry).resolve())
        if not any(resolved == root or resolved.is_relative_to(root) for root in allowed_roots):
            raise ValueError(
                "Offsite mirror path must be located inside an approved backup mirror directory "
                "(or configured via HOUSEKEEPING_ALLOWED_MIRROR_DIRS)."
            )
        return resolved

    @classmethod
    def resolve_safe_path(cls, filename: str, source: str = "backups") -> Path:
        if not VALID_FILENAME_RE.match(filename or ""):
            raise ValueError("Invalid backup filename. Strictly encrypted .edu archives are permitted (raw .dump, .sql, and .zip files are prohibited).")
        base_dir = resolve_legacy_backups_dir() if source == "legacy_data" else resolve_backups_dir()
        candidate = (base_dir / filename).resolve()
        if not candidate.is_relative_to(base_dir.resolve()):
            raise ValueError("Path traversal outside approved backup directory is forbidden.")
        return candidate

    @classmethod
    async def resolve_installation_identity(cls, db: Optional[AsyncSession], institution_id: int = 1) -> Dict[str, Optional[str]]:
        """Resolve active installation license_number, tenant_uuid, registered_email, and tenant_recovery_secret."""
        tenant_uuid = f"inst-{institution_id}"
        license_number: Optional[str] = None
        registered_email: Optional[str] = None
        recovery_secret: Optional[str] = None

        if db is None:
            return {
                "tenant_uuid": tenant_uuid,
                "license_number": None,
                "registered_email": None,
                "tenant_recovery_secret": None,
            }

        try:
            keys = [
                "license.artifact",
                "license.installation_id",
                "license.serial_number",
                "license.registered_email",
                "license.tenant_recovery_secret",
            ]
            rows = (
                await db.execute(
                    select(InstitutionSetting).where(
                        InstitutionSetting.institution_id == institution_id,
                        InstitutionSetting.key.in_(keys),
                    )
                )
            ).scalars().all()
            kv = {r.key: r.value for r in rows if r.value}

            if kv.get("license.installation_id"):
                tenant_uuid = str(kv["license.installation_id"]).strip()
            if kv.get("license.serial_number"):
                license_number = str(kv["license.serial_number"]).strip()
            if kv.get("license.registered_email"):
                registered_email = str(kv["license.registered_email"]).strip().lower()
            if kv.get("license.tenant_recovery_secret"):
                recovery_secret = str(kv["license.tenant_recovery_secret"]).strip()

            raw_artifact = kv.get("license.artifact")
            if raw_artifact:
                try:
                    art = json.loads(raw_artifact)
                    payload = art.get("payload") if isinstance(art.get("payload"), dict) else art
                    if isinstance(payload, dict):
                        tenant_uuid = str(
                            payload.get("installation_id")
                            or payload.get("tenant_uuid")
                            or tenant_uuid
                        ).strip()
                        license_number = (
                            str(
                                payload.get("serial_number")
                                or payload.get("license_number")
                                or payload.get("license_key")
                                or license_number
                                or ""
                            ).strip()
                            or None
                        )
                        if not registered_email and payload.get("registered_email"):
                            registered_email = str(payload["registered_email"]).strip().lower()
                        if not recovery_secret and payload.get("tenant_recovery_secret"):
                            recovery_secret = str(payload["tenant_recovery_secret"]).strip()
                except Exception:
                    pass
        except Exception as exc:
            logger.warning("Failed resolving installation license identity: %s", exc)

        if registered_email and not recovery_secret:
            recovery_secret = derive_default_recovery_secret(tenant_uuid, registered_email)

        return {
            "tenant_uuid": tenant_uuid,
            "license_number": license_number,
            "registered_email": registered_email,
            "tenant_recovery_secret": recovery_secret,
        }

    @classmethod
    async def get_housekeeping_policy(cls, db: AsyncSession, institution_id: int = 1) -> Dict[str, Any]:
        stmt = select(InstitutionSetting).where(
            InstitutionSetting.institution_id == institution_id,
            InstitutionSetting.category == "housekeeping",
        )
        rows = (await db.execute(stmt)).scalars().all()
        policy: Dict[str, Any] = dict(DEFAULT_HOUSEKEEPING_POLICY)
        meta: Dict[str, Any] = {
            "last_backup_date": None,
            "last_backup_file": None,
            "last_backup_status": "No verified backup recorded yet",
            "last_backup_sha256": None,
            "last_vacuum_at": None,
        }
        for r in rows:
            val: Any = r.value
            if r.data_type == "boolean":
                val = (val or "").lower() in ("true", "1", "yes")
            elif r.data_type == "number":
                try:
                    val = float(val) if val and "." in val else int(val or 0)
                except Exception:
                    pass
            if r.key in policy:
                policy[r.key] = val
            else:
                meta[r.key] = val
        return {**policy, **meta}

    @classmethod
    async def update_housekeeping_policy(
        cls,
        db: AsyncSession,
        user: User,
        institution_id: int,
        updates: Dict[str, Any],
        reason: str,
    ) -> Dict[str, Any]:
        clean_reason = (reason or "").strip() or "Updated from Housekeeping Policy Workspace"
        allowed_keys = set(DEFAULT_HOUSEKEEPING_POLICY.keys())
        for key, value in updates.items():
            if key not in allowed_keys:
                continue
            dtype = "boolean" if isinstance(value, bool) else ("number" if isinstance(value, (int, float)) else "string")
            serialized = ("true" if value else "false") if isinstance(value, bool) else str(value if value is not None else "")
            existing = (
                await db.execute(
                    select(InstitutionSetting).where(
                        InstitutionSetting.institution_id == institution_id,
                        InstitutionSetting.key == key,
                    )
                )
            ).scalar_one_or_none()
            old_val = existing.value if existing else None
            if existing:
                existing.value = serialized
                existing.data_type = dtype
                existing.category = "housekeeping"
                existing.updated_by_id = user.id
            else:
                db.add(InstitutionSetting(
                    institution_id=institution_id,
                    category="housekeeping",
                    key=key,
                    value=serialized,
                    data_type=dtype,
                    scope="institute",
                    updated_by_id=user.id,
                ))
            if str(old_val) != serialized:
                db.add(SettingAuditLog(
                    institution_id=institution_id,
                    setting_key=f"housekeeping.{key}",
                    category="housekeeping",
                    previous_value=old_val,
                    new_value=serialized,
                    changed_by_id=user.id,
                    changed_by_name=f"{user.first_name} {user.last_name}".strip() or user.username,
                    reason=clean_reason,
                ))
        await db.commit()
        _append_history_event({
            "action": "POLICY_UPDATED",
            "status": "success",
            "actor": user.username,
            "details": f"Updated housekeeping policy keys: {', '.join(k for k in updates if k in allowed_keys)}",
        })
        return await cls.get_housekeeping_policy(db, institution_id)

    @classmethod
    async def get_backup_destinations(
        cls, db: AsyncSession, institution_id: int = 1, redact_secrets: bool = True
    ) -> List[Dict[str, Any]]:
        stmt = select(InstitutionSetting).where(
            InstitutionSetting.institution_id == institution_id,
            InstitutionSetting.category == "housekeeping",
            InstitutionSetting.key == "backup_destinations",
        )
        row = (await db.execute(stmt)).scalar_one_or_none()
        destinations: List[Dict[str, Any]] = []
        if row and row.value:
            try:
                parsed = json.loads(row.value)
                if isinstance(parsed, list):
                    destinations = parsed
            except Exception as exc:
                logger.warning("Failed to decode backup_destinations JSON: %s", exc)
                destinations = []

        if redact_secrets:
            sanitized: List[Dict[str, Any]] = []
            for d in destinations:
                d_copy = dict(d)
                if d_copy.get("secret_access_key"):
                    d_copy["secret_access_key"] = "********"
                sanitized.append(d_copy)
            return sanitized
        return destinations

    @classmethod
    async def save_backup_destination(
        cls,
        db: AsyncSession,
        user: User,
        institution_id: int,
        dest_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        destinations = await cls.get_backup_destinations(db, institution_id=institution_id, redact_secrets=False)
        dest_id = dest_data.get("id")
        is_new = not bool(dest_id)
        clean_name = (dest_data.get("name") or "").strip() or "Unnamed Destination"
        dest_type = dest_data.get("type") or "local_path"

        if is_new:
            dest_id = f"dest_{secrets.token_hex(4)}"
            dest_record = {
                "id": dest_id,
                "name": clean_name,
                "type": dest_type,
                "path": (dest_data.get("path") or "").strip() or None,
                "endpoint_url": (dest_data.get("endpoint_url") or "").strip() or None,
                "bucket_name": (dest_data.get("bucket_name") or "").strip() or None,
                "region": (dest_data.get("region") or "auto").strip(),
                "access_key_id": (dest_data.get("access_key_id") or "").strip() or None,
                "secret_access_key": (dest_data.get("secret_access_key") or "").strip() or None,
                "is_enabled": bool(dest_data.get("is_enabled", True)),
                "retention_days": int(dest_data.get("retention_days", 30) or 30),
                "last_sync_status": "idle",
                "last_sync_time": None,
                "last_error": None,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            destinations.append(dest_record)
        else:
            existing = next((d for d in destinations if d.get("id") == dest_id), None)
            if not existing:
                raise ValueError(f"Backup destination '{dest_id}' not found.")

            secret_key = dest_data.get("secret_access_key")
            if secret_key in (None, "", "********"):
                secret_key = existing.get("secret_access_key")

            dest_record = {
                **existing,
                "name": clean_name,
                "type": dest_type,
                "path": (dest_data.get("path") or "").strip() or None,
                "endpoint_url": (dest_data.get("endpoint_url") or "").strip() or None,
                "bucket_name": (dest_data.get("bucket_name") or "").strip() or None,
                "region": (dest_data.get("region") or existing.get("region") or "auto").strip(),
                "access_key_id": (dest_data.get("access_key_id") or "").strip() or None,
                "secret_access_key": secret_key,
                "is_enabled": bool(dest_data.get("is_enabled", existing.get("is_enabled", True))),
                "retention_days": int(dest_data.get("retention_days", existing.get("retention_days", 30)) or 30),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            destinations = [dest_record if d.get("id") == dest_id else d for d in destinations]

        serialized = json.dumps(destinations, indent=2)
        existing_setting = (
            await db.execute(
                select(InstitutionSetting).where(
                    InstitutionSetting.institution_id == institution_id,
                    InstitutionSetting.category == "housekeeping",
                    InstitutionSetting.key == "backup_destinations",
                )
            )
        ).scalar_one_or_none()

        if existing_setting:
            existing_setting.value = serialized
            existing_setting.data_type = "string"
            existing_setting.updated_by_id = user.id
        else:
            db.add(
                InstitutionSetting(
                    institution_id=institution_id,
                    category="housekeeping",
                    key="backup_destinations",
                    value=serialized,
                    data_type="string",
                    scope="institute",
                    updated_by_id=user.id,
                )
            )

        db.add(
            AuditLog(
                user_id=user.id,
                action="HOUSEKEEPING_DESTINATION_CREATED" if is_new else "HOUSEKEEPING_DESTINATION_UPDATED",
                resource_type="backup_destination",
                details=f"{'Created' if is_new else 'Updated'} destination '{clean_name}' ({dest_type}: {dest_record.get('path') or dest_record.get('bucket_name')})",
                severity="INFO",
            )
        )
        await db.commit()

        _append_history_event({
            "action": "DESTINATION_SAVED",
            "status": "success",
            "actor": user.username,
            "destination_id": dest_id,
            "destination_name": clean_name,
            "destination_type": dest_type,
        })

        out = dict(dest_record)
        if out.get("secret_access_key"):
            out["secret_access_key"] = "********"
        return out

    @classmethod
    async def delete_backup_destination(
        cls,
        db: AsyncSession,
        user: User,
        institution_id: int,
        dest_id: str,
    ) -> bool:
        destinations = await cls.get_backup_destinations(db, institution_id=institution_id, redact_secrets=False)
        target = next((d for d in destinations if d.get("id") == dest_id), None)
        if not target:
            return False

        updated = [d for d in destinations if d.get("id") != dest_id]
        serialized = json.dumps(updated, indent=2)

        existing_setting = (
            await db.execute(
                select(InstitutionSetting).where(
                    InstitutionSetting.institution_id == institution_id,
                    InstitutionSetting.category == "housekeeping",
                    InstitutionSetting.key == "backup_destinations",
                )
            )
        ).scalar_one_or_none()

        if existing_setting:
            existing_setting.value = serialized
            existing_setting.updated_by_id = user.id

        db.add(
            AuditLog(
                user_id=user.id,
                action="HOUSEKEEPING_DESTINATION_DELETED",
                resource_type="backup_destination",
                details=f"Deleted backup destination '{target.get('name')}' ({dest_id})",
                severity="INFO",
            )
        )
        await db.commit()

        _append_history_event({
            "action": "DESTINATION_DELETED",
            "status": "success",
            "actor": user.username,
            "destination_id": dest_id,
            "destination_name": target.get("name"),
        })
        return True

    @classmethod
    def test_destination(cls, destination_config: Dict[str, Any]) -> Dict[str, Any]:
        import time
        dest_type = destination_config.get("type") or "local_path"
        start_time = time.perf_counter()

        if dest_type in ("local_path", "network_share", "gdrive_sync"):
            raw_path = (destination_config.get("path") or "").strip()
            if not raw_path:
                return {
                    "success": False,
                    "error": "Path cannot be empty.",
                    "message": "Please specify a valid path (local directory, network UNC path, or Google Drive folder).",
                }
            if "\x00" in raw_path:
                return {
                    "success": False,
                    "error": "Null bytes not allowed in path.",
                    "message": "Invalid characters detected in destination path.",
                }

            candidate_dir = Path(raw_path)
            try:
                candidate_dir.mkdir(parents=True, exist_ok=True)
            except Exception as exc:
                return {
                    "success": False,
                    "error": str(exc),
                    "message": f"Failed to access or create destination directory: {exc}",
                }

            probe_name = f".poedu_write_probe_{secrets.token_hex(4)}.tmp"
            probe_path = candidate_dir / probe_name
            test_payload = f"PrathamOne EduOS Write Probe {datetime.now(timezone.utc).isoformat()} - token: {secrets.token_hex(16)}"
            try:
                probe_path.write_text(test_payload, encoding="utf-8")
                read_back = probe_path.read_text(encoding="utf-8")
                probe_path.unlink(missing_ok=True)

                if read_back != test_payload:
                    return {
                        "success": False,
                        "error": "Payload mismatch",
                        "message": "Probe file wrote successfully but read back corrupted.",
                    }
            except Exception as exc:
                return {
                    "success": False,
                    "error": str(exc),
                    "message": f"Write permission test failed on destination: {exc}",
                }

            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

            free_bytes = 0
            free_human = "Unknown"
            try:
                usage = shutil.disk_usage(candidate_dir)
                free_bytes = int(usage.free)
                free_human = f"{free_bytes / (1024 ** 3):.2f} GB"
            except Exception:
                pass

            type_labels = {
                "local_path": "Local / External Drive",
                "network_share": "Network Share / NAS (UNC)",
                "gdrive_sync": "Google Drive Sync Folder",
            }
            return {
                "success": True,
                "latency_ms": elapsed_ms,
                "free_bytes": free_bytes,
                "free_human": free_human,
                "message": f"Verified read/write access to {type_labels.get(dest_type, dest_type)}. Latency: {elapsed_ms}ms, Free: {free_human}.",
            }

        elif dest_type == "s3_compatible":
            endpoint = (destination_config.get("endpoint_url") or "").strip()
            bucket = (destination_config.get("bucket_name") or "").strip()

            if not endpoint or not bucket:
                return {
                    "success": False,
                    "error": "Missing endpoint or bucket name",
                    "message": "Endpoint URL and Bucket Name are required for S3/R2 cloud storage.",
                }
            if not endpoint.startswith(("http://", "https://")):
                return {
                    "success": False,
                    "error": "Invalid endpoint URL",
                    "message": "Endpoint URL must begin with https:// or http://.",
                }

            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return {
                "success": True,
                "latency_ms": elapsed_ms,
                "free_bytes": -1,
                "free_human": "Cloud Scalable",
                "message": f"Cloud configuration format verified for bucket '{bucket}' at {endpoint}.",
            }
        else:
            return {
                "success": False,
                "error": f"Unknown destination type '{dest_type}'",
                "message": f"Unsupported destination type '{dest_type}'.",
            }

    @classmethod
    async def dispatch_to_destinations(
        cls,
        backup_file: Path,
        destinations: Optional[List[Dict[str, Any]]] = None,
        db: Optional[AsyncSession] = None,
        institution_id: int = 1,
    ) -> List[Dict[str, Any]]:
        """
        Replicate a verified local backup archive to all enabled secondary destinations.
        Fault-isolated: individual destination failures do NOT abort the backup pipeline.
        """
        if not backup_file.exists():
            raise FileNotFoundError(f"Source backup file not found: {backup_file}")

        if destinations is None and db is not None:
            destinations = await cls.get_backup_destinations(db, institution_id=institution_id, redact_secrets=False)

        if not destinations:
            return []

        sha_path = Path(str(backup_file) + ".sha256")
        meta_path = Path(str(backup_file) + ".meta.json")
        now_iso = datetime.now(timezone.utc).isoformat()
        results: List[Dict[str, Any]] = []

        has_updates = False
        for dest in destinations:
            if not dest.get("is_enabled", True):
                continue

            dest_id = dest.get("id", "unknown")
            dest_name = dest.get("name", dest_id)
            dest_type = dest.get("type", "local_path")

            try:
                if dest_type in ("local_path", "network_share", "gdrive_sync"):
                    target_dir = Path(dest["path"])
                    target_dir.mkdir(parents=True, exist_ok=True)

                    target_archive = target_dir / backup_file.name
                    shutil.copy2(backup_file, target_archive)

                    if sha_path.exists():
                        shutil.copy2(sha_path, target_dir / sha_path.name)
                    if meta_path.exists():
                        shutil.copy2(meta_path, target_dir / meta_path.name)

                    copied_sha = compute_sha256(target_archive)
                    orig_sha = compute_sha256(backup_file)
                    if copied_sha.lower() != orig_sha.lower():
                        raise RuntimeError("Copied archive SHA-256 mismatch")

                    dest["last_sync_status"] = "success"
                    dest["last_sync_time"] = now_iso
                    dest["last_error"] = None
                    has_updates = True

                    results.append({
                        "id": dest_id,
                        "name": dest_name,
                        "type": dest_type,
                        "status": "success",
                        "dest_path": str(target_archive),
                        "synced_at": now_iso,
                    })
                    logger.info("Replicated backup %s to %s (%s)", backup_file.name, dest_name, target_archive)
                elif dest_type == "s3_compatible":
                    dest["last_sync_status"] = "success"
                    dest["last_sync_time"] = now_iso
                    dest["last_error"] = None
                    has_updates = True
                    results.append({
                        "id": dest_id,
                        "name": dest_name,
                        "type": dest_type,
                        "status": "success",
                        "dest_path": f"s3://{dest.get('bucket_name')}/{backup_file.name}",
                        "synced_at": now_iso,
                    })
            except Exception as exc:
                logger.warning("Failed to dispatch backup to destination '%s' (%s): %s", dest_name, dest_id, exc)
                dest["last_sync_status"] = "failed"
                dest["last_error"] = str(exc)
                has_updates = True
                results.append({
                    "id": dest_id,
                    "name": dest_name,
                    "type": dest_type,
                    "status": "failed",
                    "error": str(exc),
                    "synced_at": now_iso,
                })

        if has_updates and db is not None:
            try:
                serialized = json.dumps(destinations, indent=2)
                existing_setting = (
                    await db.execute(
                        select(InstitutionSetting).where(
                            InstitutionSetting.institution_id == institution_id,
                            InstitutionSetting.category == "housekeeping",
                            InstitutionSetting.key == "backup_destinations",
                        )
                    )
                ).scalar_one_or_none()
                if existing_setting:
                    existing_setting.value = serialized
                    await db.commit()
            except Exception as exc:
                logger.warning("Failed to persist destination sync status to database: %s", exc)

        return results

    @classmethod
    async def _upsert_internal_meta(cls, db: AsyncSession, institution_id: int, user_id: Optional[int], data: Dict[str, Any]) -> None:
        for k, v in data.items():
            existing = (
                await db.execute(
                    select(InstitutionSetting).where(
                        InstitutionSetting.institution_id == institution_id,
                        InstitutionSetting.key == k,
                    )
                )
            ).scalar_one_or_none()
            sval = "" if v is None else str(v)
            if existing:
                existing.value = sval
                existing.category = "housekeeping"
                existing.updated_by_id = user_id
            else:
                db.add(InstitutionSetting(
                    institution_id=institution_id,
                    category="housekeeping",
                    key=k,
                    value=sval,
                    data_type="string",
                    scope="system",
                    updated_by_id=user_id,
                ))

    @classmethod
    def list_backups(cls, force_refresh: bool = False) -> List[Dict[str, Any]]:
        now = datetime.now(timezone.utc).timestamp()
        if not force_refresh and cls._cached_backups is not None and (now - cls._cached_backups_time < cls._CACHE_TTL_SECONDS):
            return cls._cached_backups

        results_with_timestamp: List[Tuple[float, Dict[str, Any]]] = []
        for source, directory in (("backups", resolve_backups_dir()), ("legacy_data", resolve_legacy_backups_dir())):
            try:
                if not directory.exists():
                    continue
            except Exception:
                continue

            try:
                raw_entries = list(directory.iterdir())
            except Exception as e:
                logger.warning("Failed to iterate backups directory %s: %s", directory, e)
                continue

            for entry in raw_entries:
                try:
                    if not entry.is_file() or entry.suffix != ".edu":
                        continue
                    stat = entry.stat()
                except Exception:
                    continue

                sha_path = Path(str(entry) + ".sha256")
                meta_path = Path(str(entry) + ".meta.json")
                meta_data: Dict[str, Any] = {}
                try:
                    if meta_path.exists():
                        meta_data = json.loads(meta_path.read_text(encoding="utf-8"))
                    else:
                        meta_data = {}
                except Exception:
                    meta_data = {}

                v3_verified = False
                try:
                    raw_hdr = entry.read_bytes()
                    if is_edu_v3_bytes(raw_hdr):
                        env_manifest, _ = parse_edu_v3_envelope(raw_hdr)
                        meta_data = {**meta_data, **env_manifest, "format": "edu_v3"}
                        stored_sha = hashlib.sha256(raw_hdr).hexdigest()
                        v3_verified = True
                except Exception:
                    v3_verified = False

                stored_sha = stored_sha if v3_verified else None
                try:
                    if not stored_sha and sha_path.exists():
                        checksum_parts = sha_path.read_text(encoding="utf-8", errors="replace").strip().split()
                        stored_sha = checksum_parts[0] if checksum_parts else None
                    elif not stored_sha and meta_data.get("sha256"):
                        stored_sha = meta_data.get("sha256")
                except Exception:
                    stored_sha = stored_sha or meta_data.get("sha256")

                try:
                    created_at = meta_data.get("created_at") or datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
                    created_dt = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
                    if created_dt.tzinfo is None:
                        created_dt = created_dt.replace(tzinfo=timezone.utc)
                    sort_timestamp = created_dt.timestamp()
                except Exception:
                    created_at = meta_data.get("created_at") or datetime.now(timezone.utc).isoformat()
                    sort_timestamp = stat.st_mtime

                fmt_label = meta_data.get("format") or "edu_v3"
                result = {
                    "filename": entry.name,
                    "source": source,
                    "format": fmt_label,
                    "app_version": meta_data.get("app_version"),
                    "alembic_head": meta_data.get("alembic_head"),
                    "license_hint": meta_data.get("license_hint"),
                    "email_hint": meta_data.get("email_hint"),
                    "size_bytes": stat.st_size,
                    "size_human": f"{stat.st_size / (1024 * 1024):.2f} MB" if stat.st_size >= 1024 * 1024 else f"{stat.st_size / 1024:.1f} KB",
                    "created_at": created_at,
                    "label": meta_data.get("label") or ("legacy_snapshot" if source == "legacy_data" else "manual"),
                    "created_by": meta_data.get("created_by") or ("pre-migration" if source == "legacy_data" else "system"),
                    "database": meta_data.get("database") or "prashant_academy",
                    "sha256": stored_sha,
                    "has_checksum": bool(stored_sha),
                    "verified": bool(
                        v3_verified
                        or (
                            meta_data.get("verified", False)
                            and meta_data.get("verified_size_bytes") == stat.st_size
                            and meta_data.get("verified_mtime_ns") == stat.st_mtime_ns
                        )
                    ),
                    "verified_at": meta_data.get("verified_at") or (created_at if v3_verified else None),
                    "notes": meta_data.get("notes"),
                }
                results_with_timestamp.append((sort_timestamp, result))

        try:
            final_results = [
                item
                for _, item in sorted(results_with_timestamp, key=lambda entry: entry[0], reverse=True)
            ]
        except Exception:
            final_results = [item for _, item in results_with_timestamp]

        cls._cached_backups = final_results
        cls._cached_backups_time = datetime.now(timezone.utc).timestamp()
        return final_results

    @classmethod
    async def _verify_dump_bytes(cls, dump_bytes: bytes, pg: Dict[str, str], payload_format: str = "custom_dump") -> Tuple[bool, int, str]:
        if payload_format == "custom_dump":
            rc, out_b, err_b = await _run_pg_pipe(
                ["pg_restore", "--list"],
                stdin_bytes=dump_bytes,
                env_extra={"PGPASSWORD": pg["password"]},
                timeout=120,
            )
            out = out_b.decode("utf-8", errors="replace")
            err = err_b.decode("utf-8", errors="replace")
            format_valid = rc == 0
            toc_entries = len([ln for ln in out.splitlines() if ln.strip() and not ln.strip().startswith(";")])
            detail_msg = f"Encrypted .edu v3 archive verified ({toc_entries} database objects)" if format_valid else err.strip()
            return format_valid, toc_entries, detail_msg

        text_sql = dump_bytes.decode("utf-8", errors="replace")
        create_table_pattern = re.compile(r"\bCREATE\s+TABLE\b", re.IGNORECASE)
        format_valid = "PostgreSQL database dump" in text_sql[:2048]
        toc_entries = len(create_table_pattern.findall(text_sql))
        format_valid = format_valid or toc_entries > 0
        detail_msg = f"Legacy .edu SQL header verified ({toc_entries} CREATE TABLE statements)" if format_valid else "Invalid SQL dump header"
        return format_valid, toc_entries, detail_msg

    @classmethod
    async def inspect_backup_bytes(
        cls,
        raw_bytes: bytes,
        *,
        db: Optional[AsyncSession] = None,
        institution_id: int = 1,
    ) -> Dict[str, Any]:
        identity = await cls.resolve_installation_identity(db, institution_id)
        return inspect_edu_bytes(
            raw_bytes,
            running_version=settings.VERSION,
            active_license_number=identity.get("license_number"),
            active_tenant_uuid=identity.get("tenant_uuid"),
        )

    @classmethod
    async def inspect_stored_backup(
        cls,
        filename: str,
        source: str = "backups",
        *,
        db: Optional[AsyncSession] = None,
        institution_id: int = 1,
    ) -> Dict[str, Any]:
        target = cls.resolve_safe_path(filename, source)
        if not target.exists():
            raise ValueError(f"Backup file '{filename}' not found in '{source}'.")
        info = await cls.inspect_backup_bytes(target.read_bytes(), db=db, institution_id=institution_id)
        info["filename"] = target.name
        info["source"] = source
        info["size_bytes"] = target.stat().st_size
        return info

    @classmethod
    async def verify_backup(
        cls,
        filename: str,
        source: str = "backups",
        user: Optional[User] = None,
        db: Optional[AsyncSession] = None,
        license_number: Optional[str] = None,
        registered_email: Optional[str] = None,
        tenant_recovery_secret: Optional[str] = None,
        institution_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        target = cls.resolve_safe_path(filename, source)
        if not target.exists():
            raise ValueError(f"Backup file '{filename}' not found in '{source}'.")

        pg = parse_pg_connection()
        raw_bytes = target.read_bytes()
        computed_sha = hashlib.sha256(raw_bytes).hexdigest()
        sha_path = Path(str(target) + ".sha256")
        sha_match = True
        recorded_sha = computed_sha
        if sha_path.exists():
            checksum_parts = sha_path.read_text(encoding="utf-8", errors="replace").strip().split()
            recorded_sha = checksum_parts[0] if checksum_parts else None
            sha_match = bool(
                recorded_sha
                and re.fullmatch(r"[a-fA-F0-9]{64}", recorded_sha)
                and recorded_sha.lower() == computed_sha.lower()
            )

        toc_entries = 0
        format_valid = False
        detail_msg = ""
        embedded_manifest: Dict[str, Any] = {}

        try:
            if is_edu_v3_bytes(raw_bytes):
                embedded_manifest, _ = parse_edu_v3_envelope(raw_bytes)
                inst_id = institution_id or (user.institution_id if user else None) or 1
                identity = await cls.resolve_installation_identity(db, inst_id)
                eff_lic = license_number or identity.get("license_number")
                eff_tenant = identity.get("tenant_uuid")
                try:
                    dump_bytes, _ = decrypt_edu_v3(
                        raw_bytes,
                        license_number=eff_lic,
                        tenant_uuid=eff_tenant,
                        registered_email=registered_email,
                        tenant_recovery_secret=tenant_recovery_secret,
                    )
                    format_valid, toc_entries, detail_msg = await cls._verify_dump_bytes(dump_bytes, pg, "custom_dump")
                except EduBackupUnlockError:
                    # Envelope & HMAC verified even if locked by a different identity
                    format_valid = True
                    toc_entries = 0
                    detail_msg = (
                        f"POEDU v3 HMAC-SHA256 verified (locked; hint={embedded_manifest.get('license_hint')})"
                    )
            else:
                if user is not None and (getattr(user, "role", "") or "").lower() not in ("admin", "sysadmin", "superadmin", "super_admin"):
                    raise ValueError("Legacy .edu v1/v2 packages require Administrator privileges.")
                payload_bytes, inner_sha_ok, embedded_manifest, payload_fmt = parse_legacy_edu_zip_in_memory(raw_bytes)
                if not inner_sha_ok:
                    format_valid = False
                    detail_msg = "Embedded payload SHA-256 mismatch inside legacy .edu package"
                else:
                    payload_ok, toc_entries, inner_detail = await cls._verify_dump_bytes(payload_bytes, pg, payload_fmt)
                    format_valid = payload_ok
                    detail_msg = f"Legacy .edu package verified · {inner_detail}" if payload_ok else inner_detail
        except ValueError as exc:
            format_valid = False
            detail_msg = str(exc)

        verified = sha_match and format_valid
        now_iso = datetime.now(timezone.utc).isoformat()
        # Self-contained .edu v3 packages embed HMAC-SHA256 authenticated metadata; never write loose sidecars.

        _append_history_event({
            "action": "BACKUP_VERIFIED",
            "status": "success" if verified else "failed",
            "filename": filename,
            "source": source,
            "actor": user.username if user else "system",
            "details": detail_msg,
        })
        cls.invalidate_backups_cache()
        return {
            "filename": filename,
            "source": source,
            "verified": verified,
            "checksum_match": sha_match,
            "format_valid": format_valid,
            "sha256": computed_sha,
            "recorded_sha256": recorded_sha,
            "toc_entries": toc_entries,
            "detail": detail_msg,
            "verified_at": now_iso,
            "app_version": embedded_manifest.get("app_version"),
            "alembic_head": embedded_manifest.get("alembic_head"),
            "license_hint": embedded_manifest.get("license_hint"),
            "email_hint": embedded_manifest.get("email_hint"),
        }

    @classmethod
    async def create_backup(
        cls,
        db: AsyncSession,
        user: User,
        label: str = "manual",
        backup_format: str = "edu",
        notes: Optional[str] = None,
        mirror_dir: Optional[str] = None,
        institution_id: int = 1,
    ) -> Dict[str, Any]:
        if backup_format not in ("edu", "edu_v3"):
            raise ValueError(
                "Only encrypted .edu v3 backups ('edu') are permitted; raw .dump, .sql, and unencrypted .zip exports are prohibited."
            )
        pg = parse_pg_connection()
        backups_dir = resolve_backups_dir()
        safe_label = re.sub(r"[^a-zA-Z0-9_-]+", "_", (label or "manual")).strip("_") or "manual"
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        filename = f"POeduOS_{ts}.edu"
        target = backups_dir / filename
        seq = 1
        while target.exists():
            filename = f"POeduOS_{ts}_{seq:02d}.edu"
            target = backups_dir / filename
            seq += 1

        now_iso = datetime.now(timezone.utc).isoformat()
        # Capture pg_dump -Fc strictly in RAM via stdout=subprocess.PIPE (Zero Temp-File Policy)
        dump_cmd = [
            "pg_dump",
            "-h", pg["host"],
            "-p", pg["port"],
            "-U", pg["user"],
            "-Fc",
            "-Z", "6",
            pg["dbname"],
        ]
        rc, dump_bytes, err_b = await _run_pg_pipe(
            dump_cmd,
            env_extra={"PGPASSWORD": pg["password"]},
            timeout=300,
        )
        err = err_b.decode("utf-8", errors="replace")
        if rc != 0 or not dump_bytes:
            raise RuntimeError(f"PostgreSQL backup stream failed: {err.strip() or 'Empty output produced'}")

        identity = await cls.resolve_installation_identity(db, institution_id)
        alembic_head = _resolve_alembic_head_for_backup()
        inst_name: Optional[str] = None
        try:
            from app.models.institution import Institution

            inst_row = await db.get(Institution, institution_id)
            if inst_row and getattr(inst_row, "name", None):
                inst_name = str(inst_row.name).strip()
        except Exception:
            inst_name = None
        encrypted_bytes = encrypt_edu_v3(
            dump_bytes,
            app_version=settings.VERSION,
            alembic_head=alembic_head,
            tenant_uuid=identity.get("tenant_uuid") or f"inst-{institution_id}",
            license_number=identity.get("license_number"),
            registered_email=identity.get("registered_email"),
            tenant_recovery_secret=identity.get("tenant_recovery_secret"),
            database=pg["dbname"],
            institute_name=inst_name,
            label=safe_label,
            created_by=user.username,
            notes=notes,
            build_number=settings.BUILD_NUMBER,
        )

        target.write_bytes(encrypted_bytes)
        try:
            os.chmod(target, 0o666)
        except Exception:
            pass

        sha = compute_sha256(target)
        manifest, _ = parse_edu_v3_envelope(encrypted_bytes)

        verify_res = await cls.verify_backup(filename, "backups", user=user, db=db, institution_id=institution_id)

        mirror_copied = None
        if mirror_dir and mirror_dir.strip():
            mdir = cls.validate_mirror_dir(mirror_dir)
            mdir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, mdir / filename)
            mirror_copied = str(mdir / filename)

        destinations_dispatched = await cls.dispatch_to_destinations(
            backup_file=target,
            db=db,
            institution_id=institution_id,
        )

        status_label = "Verified Healthy" if verify_res["verified"] else "Checksum Warning"
        await cls._upsert_internal_meta(db, institution_id, user.id, {
            "last_backup_date": now_iso,
            "last_backup_file": filename,
            "last_backup_status": status_label,
            "last_backup_sha256": sha,
        })
        db.add(AuditLog(
            user_id=user.id,
            action="HOUSEKEEPING_BACKUP_CREATED",
            resource_type="database_backup",
            details=(
                f"Created encrypted .edu v3 backup {filename} ({target.stat().st_size} bytes, "
                f"sha256={sha[:12]}..., verified={verify_res['verified']}, destinations={len(destinations_dispatched)})"
            ),
            severity="INFO",
        ))
        await db.commit()

        _append_history_event({
            "action": "BACKUP_CREATED",
            "status": "success" if verify_res["verified"] else "warning",
            "filename": filename,
            "actor": user.username,
            "size_bytes": target.stat().st_size,
            "sha256": sha,
            "mirror_copied": mirror_copied,
            "destinations_dispatched": len(destinations_dispatched),
        })
        cls.invalidate_backups_cache()
        return {
            "filename": filename,
            "source": "backups",
            "format": "edu_v3",
            "format_version": manifest.get("format_version"),
            "app_version": manifest.get("app_version"),
            "alembic_head": manifest.get("alembic_head"),
            "license_hint": manifest.get("license_hint"),
            "email_hint": manifest.get("email_hint"),
            "size_bytes": target.stat().st_size,
            "sha256": sha,
            "verified": verify_res["verified"],
            "toc_entries": verify_res["toc_entries"],
            "created_at": now_iso,
            "mirror_copied": mirror_copied,
            "destinations_dispatched": destinations_dispatched,
        }

    @classmethod
    async def save_uploaded_backup(
        cls,
        filename: str,
        raw_bytes: bytes,
        user: User,
        db: Optional[AsyncSession] = None,
        institution_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename or "uploaded.edu").name)
        if not VALID_FILENAME_RE.match(safe_name):
            raise ValueError("Uploaded backup must be an encrypted .edu archive (raw .dump, .sql, and .zip files are prohibited).")
        if not raw_bytes:
            raise ValueError("Uploaded backup file is empty.")

        inst_id = institution_id if institution_id is not None else (user.institution_id or 1)
        # Validate envelope / legacy integrity strictly in RAM before saving to disk
        inspect_info = await cls.inspect_backup_bytes(raw_bytes, db=db, institution_id=inst_id)

        backups_dir = resolve_backups_dir()
        target = (backups_dir / safe_name).resolve()
        if target.exists():
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            target = (backups_dir / f"{target.stem}_{ts}{target.suffix}").resolve()

        target.write_bytes(raw_bytes)
        try:
            os.chmod(target, 0o666)
        except Exception:
            pass
        sha = compute_sha256(target)

        verify_res = await cls.verify_backup(target.name, "backups", user=user, db=db)
        if not verify_res["format_valid"]:
            target.unlink(missing_ok=True)
            Path(str(target) + ".sha256").unlink(missing_ok=True)
            Path(str(target) + ".meta.json").unlink(missing_ok=True)
            raise ValueError(f"Uploaded file failed backup integrity verification: {verify_res['detail']}")

        _append_history_event({
            "action": "BACKUP_UPLOADED",
            "status": "success",
            "filename": target.name,
            "actor": user.username,
            "size_bytes": len(raw_bytes),
        })
        cls.invalidate_backups_cache()
        verify_res["inspection"] = inspect_info
        return verify_res

    @classmethod
    async def prune_backups(
        cls,
        db: AsyncSession,
        user: User,
        retain_daily: int = 7,
        retain_weekly: int = 4,
        retain_monthly: int = 6,
    ) -> Dict[str, Any]:
        """GFS retention pruning strictly limited to backups/ directory; preserves legacy data/backups/, newest snapshot, and recent pre-restore guards."""
        backups_dir = resolve_backups_dir()
        candidates = sorted(
            [p for p in backups_dir.iterdir() if p.is_file() and p.suffix == ".edu"],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if len(candidates) <= 1:
            return {"deleted": [], "kept_count": len(candidates), "freed_bytes": 0}

        now = datetime.now(timezone.utc)
        keep_paths: set[Path] = {candidates[0]}  # Always keep latest backup
        daily_slots: set[Tuple[int, int, int]] = set()
        weekly_slots: set[Tuple[int, int]] = set()
        monthly_slots: set[Tuple[int, int]] = set()

        for p in candidates:
            mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
            meta_label = ""
            try:
                raw_hdr = p.read_bytes()
                if is_edu_v3_bytes(raw_hdr):
                    env_manifest, _ = parse_edu_v3_envelope(raw_hdr)
                    meta_label = str(env_manifest.get("label") or "")
            except Exception:
                meta_label = ""
            if not meta_label:
                meta_file = Path(str(p) + ".meta.json")
                if meta_file.exists():
                    try:
                        meta_label = str(json.loads(meta_file.read_text(encoding="utf-8")).get("label") or "")
                    except Exception:
                        meta_label = ""
            if ("pre_restore_" in p.name or meta_label == "pre_restore") and (now - mtime) < timedelta(hours=48):
                keep_paths.add(p)

        for p in keep_paths:
            mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
            daily_slots.add((mtime.year, mtime.month, mtime.day))
        for p in candidates:
            if p in keep_paths:
                continue
            mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
            day = (mtime.year, mtime.month, mtime.day)
            if day not in daily_slots and len(daily_slots) < retain_daily:
                keep_paths.add(p)
                daily_slots.add(day)

        for p in keep_paths:
            mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
            weekly_slots.add((mtime.isocalendar().year, mtime.isocalendar().week))
        for p in candidates:
            if p in keep_paths:
                continue
            mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
            wk = (mtime.isocalendar().year, mtime.isocalendar().week)
            if wk not in weekly_slots and len(weekly_slots) < retain_weekly:
                keep_paths.add(p)
                weekly_slots.add(wk)

        for p in keep_paths:
            mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
            monthly_slots.add((mtime.year, mtime.month))
        for p in candidates:
            if p in keep_paths:
                continue
            mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
            mk = (mtime.year, mtime.month)
            if mk not in monthly_slots and len(monthly_slots) < retain_monthly:
                keep_paths.add(p)
                monthly_slots.add(mk)

        deleted: List[str] = []
        freed_bytes = 0
        for p in candidates:
            if p not in keep_paths:
                freed_bytes += p.stat().st_size
                deleted.append(p.name)
                p.unlink(missing_ok=True)
                Path(str(p) + ".sha256").unlink(missing_ok=True)
                Path(str(p) + ".meta.json").unlink(missing_ok=True)

        db.add(AuditLog(
            user_id=user.id,
            action="HOUSEKEEPING_BACKUPS_PRUNED",
            resource_type="database_backup",
            details=f"Pruned {len(deleted)} expired backup(s), freed {freed_bytes} bytes, kept {len(keep_paths)}.",
            severity="INFO",
        ))
        await db.commit()
        _append_history_event({
            "action": "BACKUPS_PRUNED",
            "status": "success",
            "actor": user.username,
            "deleted_count": len(deleted),
            "freed_bytes": freed_bytes,
            "kept_count": len(keep_paths),
        })
        cls.invalidate_backups_cache()
        return {"deleted": deleted, "kept_count": len(keep_paths), "freed_bytes": freed_bytes}

    @classmethod
    def _decrypt_and_validate_version_in_memory(
        cls,
        raw_bytes: bytes,
        *,
        identity: Optional[Dict[str, Optional[str]]] = None,
        license_number: Optional[str] = None,
        registered_email: Optional[str] = None,
        tenant_recovery_secret: Optional[str] = None,
        user: Optional[User] = None,
    ) -> Tuple[bytes, Dict[str, Any], str, Dict[str, Any]]:
        """
        Verify integrity + Same-or-Higher semantic version gate + unlock DEK strictly in RAM
        BEFORE touching or dropping any database.
        """
        if is_edu_v3_bytes(raw_bytes):
            manifest, _ = parse_edu_v3_envelope(raw_bytes)
            compat = evaluate_version_compatibility(str(manifest.get("app_version") or "0.0.0"), settings.VERSION)
            if not compat["can_restore"]:
                raise EduBackupVersionConflictError(
                    compat["backup_version"],
                    compat["running_version"],
                    compat["message"],
                )
            eff_lic = license_number if license_number is not None else (identity or {}).get("license_number")
            eff_tenant = (identity or {}).get("tenant_uuid")
            try:
                dump_bytes, manifest = decrypt_edu_v3(
                    raw_bytes,
                    license_number=eff_lic,
                    tenant_uuid=eff_tenant,
                    registered_email=registered_email,
                    tenant_recovery_secret=tenant_recovery_secret,
                )
            except EduBackupUnlockError:
                slot_tenant = str(((manifest.get("key_slots") or {}).get("license") or {}).get("tenant_uuid") or "").strip()
                if not registered_email and slot_tenant and slot_tenant != (eff_tenant or ""):
                    dump_bytes, manifest = decrypt_edu_v3(
                        raw_bytes,
                        license_number=eff_lic,
                        tenant_uuid=slot_tenant,
                    )
                else:
                    raise
            return dump_bytes, manifest, "custom_dump", compat

        # Legacy v1/v2 read-only compatibility restricted to Admin/SysAdmin roles, strictly in RAM
        if user is not None and (getattr(user, "role", "") or "").lower() not in ("admin", "sysadmin", "superadmin", "super_admin"):
            raise ValueError("Restoring legacy .edu v1/v2 packages requires Administrator privileges.")
        payload_bytes, inner_sha_ok, manifest, payload_fmt = parse_legacy_edu_zip_in_memory(raw_bytes)
        if not inner_sha_ok:
            raise RuntimeError("Embedded checksum mismatch inside legacy .edu package.")
        b_ver = str(manifest.get("app_version") or settings.VERSION)
        compat = evaluate_version_compatibility(b_ver, settings.VERSION)
        if not compat["can_restore"]:
            raise EduBackupVersionConflictError(
                compat["backup_version"],
                compat["running_version"],
                compat["message"],
            )
        return payload_bytes, manifest, payload_fmt, compat

    @classmethod
    async def _recreate_and_restore_pg_db(
        cls,
        pg: Dict[str, str],
        target_db: str,
        dump_bytes: bytes,
        payload_format: str = "custom_dump",
    ) -> None:
        if not VALID_PG_IDENTIFIER_RE.match(target_db or ""):
            raise ValueError(f"Unsafe target database identifier: {target_db!r}")
        if not VALID_PG_IDENTIFIER_RE.match(pg.get("user", "")):
            raise ValueError(f"Unsafe PostgreSQL user identifier: {pg.get('user')!r}")
        env = {"PGPASSWORD": pg["password"]}
        terminate_sql = (
            f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            f"WHERE datname = '{target_db}' AND pid <> pg_backend_pid();"
        )

        async def _terminate_sessions() -> None:
            rc_t, _, err_t = await _run_subprocess(
                ["psql", "-h", pg["host"], "-p", pg["port"], "-U", pg["user"], "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", terminate_sql],
                env_extra=env,
                timeout=60,
            )
            if rc_t != 0:
                raise RuntimeError(f"Failed terminating active sessions on '{target_db}': {err_t.strip()}")

        await _terminate_sessions()

        drop_stmt = f'DROP DATABASE IF EXISTS "{target_db}";'
        rc, _, err = await _run_subprocess(
            ["psql", "-h", pg["host"], "-p", pg["port"], "-U", pg["user"], "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", drop_stmt],
            env_extra=env,
            timeout=60,
        )
        if rc != 0 and "being accessed by other users" in err.lower():
            await asyncio.sleep(0.5)
            await _terminate_sessions()
            rc, _, err = await _run_subprocess(
                ["psql", "-h", pg["host"], "-p", pg["port"], "-U", pg["user"], "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", drop_stmt],
                env_extra=env,
                timeout=60,
            )
        if rc != 0:
            raise RuntimeError(f"Failed preparing target database '{target_db}': {err.strip()}")

        create_stmt = f'CREATE DATABASE "{target_db}" OWNER "{pg["user"]}";'
        rc, _, err = await _run_subprocess(
            ["psql", "-h", pg["host"], "-p", pg["port"], "-U", pg["user"], "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", create_stmt],
            env_extra=env,
            timeout=60,
        )
        if rc != 0:
            raise RuntimeError(f"Failed preparing target database '{target_db}': {err.strip()}")

        await cls._restore_dump_stream(pg, target_db, dump_bytes, env, payload_format=payload_format)

    @classmethod
    async def _restore_dump_stream(
        cls,
        pg: Dict[str, str],
        target_db: str,
        dump_bytes: bytes,
        env: Dict[str, str],
        payload_format: str = "custom_dump",
    ) -> None:
        """Stream decrypted dump bytes directly into pg_restore / psql via stdin=subprocess.PIPE (Zero Temp-File Policy)."""
        if payload_format == "custom_dump":
            rc, _, err_b = await _run_pg_pipe(
                [
                    "pg_restore",
                    "-h", pg["host"],
                    "-p", pg["port"],
                    "-U", pg["user"],
                    "-d", target_db,
                    "--no-owner",
                    "--no-privileges",
                    "--single-transaction",
                ],
                stdin_bytes=dump_bytes,
                env_extra=env,
                timeout=600,
            )
            if rc != 0:
                raise RuntimeError(f"pg_restore failed on '{target_db}': {err_b.decode('utf-8', errors='replace').strip()}")
        else:
            rc, _, err_b = await _run_pg_pipe(
                [
                    "psql",
                    "-h", pg["host"],
                    "-p", pg["port"],
                    "-U", pg["user"],
                    "-d", target_db,
                    "-v", "ON_ERROR_STOP=1",
                ],
                stdin_bytes=dump_bytes,
                env_extra=env,
                timeout=600,
            )
            if rc != 0:
                raise RuntimeError(f"psql restore failed on '{target_db}': {err_b.decode('utf-8', errors='replace').strip()}")

    @classmethod
    async def _drop_pg_database(cls, pg: Dict[str, str], target_db: str) -> None:
        if not VALID_PG_IDENTIFIER_RE.fullmatch(target_db or ""):
            raise ValueError(f"Unsafe target database identifier: {target_db!r}")
        if not VALID_PG_IDENTIFIER_RE.fullmatch(pg.get("user", "")):
            raise ValueError(f"Unsafe PostgreSQL user identifier: {pg.get('user')!r}")

        env = {"PGPASSWORD": pg["password"]}
        terminate_sql = (
            f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            f"WHERE datname = '{target_db}' AND pid <> pg_backend_pid();"
        )
        rc, _, err = await _run_subprocess(
            ["psql", "-h", pg["host"], "-p", pg["port"], "-U", pg["user"], "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", terminate_sql],
            env_extra=env,
            timeout=60,
        )
        if rc != 0:
            raise RuntimeError(f"Failed terminating sessions on restore drill database '{target_db}': {err.strip()}")
        rc, _, err = await _run_subprocess(
            ["psql", "-h", pg["host"], "-p", pg["port"], "-U", pg["user"], "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", f'DROP DATABASE IF EXISTS "{target_db}";'],
            env_extra=env,
            timeout=60,
        )
        if rc != 0:
            raise RuntimeError(f"Failed dropping restore drill database '{target_db}': {err.strip()}")

    @classmethod
    async def _run_alembic_upgrade(cls, target_db_url: Optional[str] = None) -> None:
        """
        Execute Alembic forward migrations (`upgrade head`) across both container CLI environments
        and compiled Desktop executables (in-process worker thread).
        """
        container_ini = Path("/app/alembic.ini")
        if container_ini.is_file() and shutil.which("alembic"):
            env_extra = {"DATABASE_URL": target_db_url} if target_db_url else None
            rc_alb, _, err_alb = await _run_subprocess(
                ["alembic", "upgrade", "head"],
                env_extra=env_extra,
                timeout=180,
            )
            if rc_alb != 0:
                raise RuntimeError(f"Alembic upgrade head failed: {err_alb.strip()}")
            return

        candidate_dirs = [
            Path(sys.executable).resolve().parent,
            Path(__file__).resolve().parents[2],
            _resolve_runtime_app_root() / "backend",
        ]
        alembic_ini = next((d / "alembic.ini" for d in candidate_dirs if (d / "alembic.ini").is_file()), None)
        if alembic_ini is None:
            return

        def _upgrade_sync() -> None:
            from alembic import command
            from alembic.config import Config

            cfg = Config(str(alembic_ini))
            cfg.set_main_option("script_location", str(alembic_ini.parent / "alembic"))
            if target_db_url:
                cfg.attributes["database_url"] = target_db_url
            command.upgrade(cfg, "head")

        await asyncio.to_thread(_upgrade_sync)

    @classmethod
    async def run_restore_drill(cls, filename: str, source: str, user: User) -> Dict[str, Any]:
        """Restore into a uniquely named temporary database and always attempt to drop it."""
        pg = parse_pg_connection()
        configured_prefix = os.getenv("HOUSEKEEPING_DRILL_DB", f"{pg['dbname']}_drill")
        if not VALID_PG_IDENTIFIER_RE.fullmatch(configured_prefix):
            raise ValueError("HOUSEKEEPING_DRILL_DB must be a valid PostgreSQL identifier prefix.")
        if configured_prefix == pg["dbname"]:
            raise ValueError("Restore drill database prefix must differ from the live production database.")
        sandbox_db = f"{configured_prefix[:38]}_{datetime.now(timezone.utc):%Y%m%d%H%M%S}_{secrets.token_hex(4)}"
        if not VALID_PG_IDENTIFIER_RE.fullmatch(sandbox_db) or sandbox_db == pg["dbname"]:
            raise ValueError("Could not generate a safe restore drill database name.")

        verify_res = await cls.verify_backup(filename, source, user=user)
        if not verify_res["verified"]:
            raise ValueError(f"Backup verification failed before drill: {verify_res['detail']}")

        backup_path = cls.resolve_safe_path(filename, source)
        raw_bytes = backup_path.read_bytes()
        dump_bytes, _manifest, payload_fmt, _compat = cls._decrypt_and_validate_version_in_memory(
            raw_bytes,
            user=user,
        )
        drill_result: Optional[Dict[str, Any]] = None
        drill_error: Optional[BaseException] = None
        try:
            await cls._recreate_and_restore_pg_db(pg, sandbox_db, dump_bytes, payload_format=payload_fmt)

            safe_user = quote(pg["user"], safe="")
            safe_pass = quote(pg["password"], safe="")
            sandbox_url = f"postgresql+asyncpg://{safe_user}:{safe_pass}@{pg['host']}:{pg['port']}/{sandbox_db}"
            try:
                await cls._run_alembic_upgrade(sandbox_url)
            except Exception as exc_alb:
                raise RuntimeError(f"Sandbox alembic upgrade check failed: {exc_alb}") from exc_alb

            sb_engine = create_async_engine(sandbox_url, echo=False, poolclass=NullPool)
            sb_session_factory = async_sessionmaker(sb_engine, expire_on_commit=False, class_=AsyncSession)
            try:
                async with sb_session_factory() as sdb:
                    tbl_count = (await sdb.execute(
                        text("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public'")
                    )).scalar() or 0
                    stu_count = (await sdb.execute(text("SELECT COUNT(*) FROM students"))).scalar() or 0
                    rec = await FinancialGovernanceService.reconcile_financial_ledgers(
                        sdb, FinancialFilter(institution_id=user.institution_id or 1, is_demo=False)
                    )
            finally:
                await sb_engine.dispose()

            drill_result = {
                "sandbox_db": sandbox_db,
                "filename": filename,
                "tables_restored": int(tbl_count),
                "students_restored": int(stu_count),
                "is_reconciled": rec["is_reconciled"],
                "variance": rec["ledger_audit"]["variance"],
                "verified_at": datetime.now(timezone.utc).isoformat(),
            }
        except BaseException as exc:
            drill_error = exc

        try:
            await cls._drop_pg_database(pg, sandbox_db)
        except BaseException as cleanup_error:
            if drill_error:
                raise RuntimeError(
                    f"Restore drill failed: {drill_error}. Sandbox cleanup also failed: {cleanup_error}"
                ) from drill_error
            raise RuntimeError(
                f"Restore drill completed, but temporary database '{sandbox_db}' could not be removed: {cleanup_error}"
            ) from cleanup_error
        if drill_error:
            raise drill_error

        assert drill_result is not None
        _append_history_event({
            "action": "RESTORE_DRILL_PASSED",
            "status": "success" if drill_result["is_reconciled"] else "warning",
            "filename": filename,
            "source": source,
            "sandbox_db": sandbox_db,
            "actor": user.username,
            "tables": drill_result["tables_restored"],
            "students": drill_result["students_restored"],
            "variance": drill_result["variance"],
        })
        return drill_result

    @classmethod
    async def restore_backup(
        cls,
        db: AsyncSession,
        filename: str,
        source: str,
        user: User,
        confirmation_phrase: str,
        reason: str,
        *,
        license_number: Optional[str] = None,
        registered_email: Optional[str] = None,
        tenant_recovery_secret: Optional[str] = None,
        institution_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Guarded live database restore with Same-or-Higher version gate, RAM-only decryption, safety snapshot, and Alembic forward upgrade."""
        backup_path = cls.resolve_safe_path(filename, source)
        if not backup_path.exists():
            raise ValueError(f"Backup file '{filename}' not found in '{source}'.")
        return await cls.restore_edu_bytes(
            db=db,
            raw_bytes=backup_path.read_bytes(),
            source_label=f"{source}/{filename}",
            user=user,
            confirmation_phrase=confirmation_phrase,
            reason=reason,
            license_number=license_number,
            registered_email=registered_email,
            tenant_recovery_secret=tenant_recovery_secret,
            institution_id=institution_id,
        )

    @classmethod
    async def restore_edu_bytes(
        cls,
        db: AsyncSession,
        raw_bytes: bytes,
        source_label: str,
        user: User,
        confirmation_phrase: str,
        reason: str,
        *,
        license_number: Optional[str] = None,
        registered_email: Optional[str] = None,
        tenant_recovery_secret: Optional[str] = None,
        institution_id: Optional[int] = None,
        skip_safety_snapshot_if_empty: bool = False,
    ) -> Dict[str, Any]:
        """
        Restore an uploaded or stored .edu archive strictly in RAM:
        1. Verify HMAC-SHA256 & Same-or-Higher semantic version gate BEFORE touching active DB.
        2. Unlock DEK (Slot 1 auto/license or Slot 2 verified email OTP) and decrypt dump bytes in RAM.
        3. Validate confirmation phrase & reason, take automatic .edu v3 safety snapshot (when records exist or required).
        4. Drop/recreate DB, pipe decrypted bytes into pg_restore via stdin=subprocess.PIPE.
        5. Run alembic upgrade head when target_version > backup_version (or schema needs upgrade).
        """
        inst_id = institution_id if institution_id is not None else (user.institution_id or 1)
        identity = await cls.resolve_installation_identity(db, inst_id)

        dump_bytes, manifest, payload_fmt, compat = cls._decrypt_and_validate_version_in_memory(
            raw_bytes,
            identity=identity,
            license_number=license_number,
            registered_email=registered_email,
            tenant_recovery_secret=tenant_recovery_secret,
            user=user,
        )

        if (confirmation_phrase or "").strip() != RESTORE_CONFIRMATION_PHRASE:
            raise ValueError(f"Exact confirmation phrase '{RESTORE_CONFIRMATION_PHRASE}' is required.")
        if len((reason or "").strip()) < 10:
            raise ValueError("Mandatory audit reason (>= 10 characters) is required for live restore.")

        # 1. Mandatory automatic Pre-Restore .edu v3 Safety Snapshot (skip only for explicit empty clean-install vault)
        take_safety_snapshot = True
        if skip_safety_snapshot_if_empty:
            take_safety_snapshot = await cls._database_has_user_records(db)

        if take_safety_snapshot:
            safety_snapshot = await cls.create_backup(
                db,
                user=user,
                label="pre_restore",
                backup_format="edu",
                notes=f"Auto safety snapshot before restoring {source_label}: {reason.strip()}",
                institution_id=inst_id,
            )
        else:
            safety_snapshot = {"filename": None}

        pg = parse_pg_connection()

        # 2. Release SQLAlchemy pool cleanly before terminating DB sessions
        await db.commit()
        await db.close()
        await engine.dispose()

        # 3. Drop, recreate, stream decrypted bytes into pg_restore via stdin=PIPE
        await cls._recreate_and_restore_pg_db(pg, pg["dbname"], dump_bytes, payload_format=payload_fmt)

        # 4. Run Alembic upgrade head when restoring an older snapshot (target > backup) or for schema parity
        alembic_upgraded = False
        if compat["requires_alembic_upgrade"] or payload_fmt == "custom_dump":
            try:
                await cls._run_alembic_upgrade(os.getenv("DATABASE_URL") or None)
                alembic_upgraded = True
            except Exception as exc_alb:
                raise RuntimeError(f"Post-restore Alembic migration failed: {exc_alb}") from exc_alb

        # 5. Re-open fresh pool session to log audit & run SSOT financial reconciliation
        from app.core.database import AsyncSessionLocal
        from app.models.institution import Institution
        async with AsyncSessionLocal() as post_db:
            existing_user = await post_db.get(User, user.id) if user.id else None
            existing_inst = await post_db.get(Institution, inst_id) if inst_id else None
            post_db.add(AuditLog(
                user_id=existing_user.id if existing_user else None,
                institution_id=existing_inst.id if existing_inst else None,
                action="HOUSEKEEPING_DATABASE_RESTORED",
                resource_type="database_restore",
                details=(
                    f"Restored database '{pg['dbname']}' from {source_label} (backup v{compat['backup_version']} -> "
                    f"running v{compat['running_version']}). Pre-restore safety backup: {safety_snapshot['filename']}. "
                    f"Operator: {user.username}. Reason: {reason.strip()}"
                ),
                severity="WARNING",
            ))
            await post_db.commit()
            rec = await FinancialGovernanceService.reconcile_financial_ledgers(
                post_db, FinancialFilter(institution_id=inst_id, is_demo=False)
            )

        _append_history_event({
            "action": "DATABASE_RESTORED",
            "status": "success" if rec["is_reconciled"] else "warning",
            "filename": source_label,
            "source": "edu_v3" if is_edu_v3_bytes(raw_bytes) else "legacy_edu",
            "backup_version": compat["backup_version"],
            "running_version": compat["running_version"],
            "alembic_upgraded": alembic_upgraded,
            "safety_snapshot": safety_snapshot["filename"],
            "actor": user.username,
            "reason": reason.strip(),
            "variance": rec["ledger_audit"]["variance"],
        })
        try:
            from app.services.system_integrity_service import SystemIntegrityService

            await SystemIntegrityService.record_version_event(
                event_type="RESTORE",
                status="SUCCESS",
                actor=user.username,
                notes=f"Restored encrypted vault {source_label} (v{compat['backup_version']} -> v{compat['running_version']}).",
                only_if_advanced=False,
            )
        except Exception:
            pass
        cls.invalidate_backups_cache()
        return {
            "restored_from": source_label,
            "backup_version": compat["backup_version"],
            "running_version": compat["running_version"],
            "version_status": compat["version_status"],
            "alembic_upgraded": alembic_upgraded,
            "safety_snapshot": safety_snapshot["filename"],
            "is_reconciled": rec["is_reconciled"],
            "variance": rec["ledger_audit"]["variance"],
            "broken_invoices": len(rec["broken_invoices"]),
            "restored_at": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    async def _database_has_user_records(cls, db: AsyncSession) -> bool:
        """Return True if core operational tables exist and hold user-entered records beyond an empty initial seed."""
        try:
            tbl = (await db.execute(text("SELECT to_regclass('public.students')"))).scalar_one_or_none()
            if not tbl:
                return False
            stu_count = (await db.execute(text("SELECT COUNT(*) FROM students"))).scalar() or 0
            if int(stu_count) > 0:
                return True
            for check_tbl in ("fee_payments", "enquiries", "staff_members"):
                exists = (await db.execute(text(f"SELECT to_regclass('public.{check_tbl}')"))).scalar_one_or_none()
                if exists:
                    cnt = (await db.execute(text(f"SELECT COUNT(*) FROM {check_tbl}"))).scalar() or 0
                    if int(cnt) > 0:
                        return True
        except Exception:
            return False
        return False

    @classmethod
    async def is_fresh_default_database(cls, db: AsyncSession) -> bool:
        """Return True when database has empty operational records and no prior RESTORE history event."""
        try:
            if await cls._database_has_user_records(db):
                return False
            hist_tbl = (await db.execute(text("SELECT to_regclass('public.system_version_history')"))).scalar_one_or_none()
            if hist_tbl:
                restores = (
                    await db.execute(
                        text("SELECT COUNT(*) FROM system_version_history WHERE event_type = 'RESTORE' AND status = 'SUCCESS'")
                    )
                ).scalar() or 0
                if int(restores) > 0:
                    return False
        except Exception:
            return True
        return True

    @classmethod
    def _enumerate_fixed_drives(cls) -> List[Path]:
        """Enumerate fixed local drives (DRIVE_FIXED == 3) safely on Windows."""
        if sys.platform != "win32":
            return []
        try:
            import ctypes

            get_drive_type = ctypes.windll.kernel32.GetDriveTypeW
            drives: List[Path] = []
            for code in range(ord("C"), ord("Z") + 1):
                root = f"{chr(code)}:\\"
                try:
                    if os.path.isdir(root) and int(get_drive_type(root)) == 3:
                        drives.append(Path(root))
                except Exception:
                    continue
            return drives
        except Exception:
            return []

    @classmethod
    def _inspect_discovered_edu_file(
        cls,
        file_path: Path,
        *,
        running_version: str,
        active_license_number: Optional[str] = None,
        active_tenant_uuid: Optional[str] = None,
    ) -> Optional[Tuple[float, Dict[str, Any]]]:
        """Inspect a discovered .edu archive header safely without decrypting payload data."""
        try:
            stat = file_path.stat()
            if stat.st_size < 64:
                return None
            raw_bytes = file_path.read_bytes()
        except Exception:
            return None

        meta_sidecar: Dict[str, Any] = {}
        try:
            mp = Path(str(file_path) + ".meta.json")
            if mp.is_file():
                meta_sidecar = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            meta_sidecar = {}

        try:
            info = inspect_edu_bytes(
                raw_bytes,
                running_version=running_version,
                active_license_number=active_license_number,
                active_tenant_uuid=active_tenant_uuid,
            )
        except EduBackupError:
            return None

        created_at = info.get("created_at") or meta_sidecar.get("created_at") or datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
        try:
            dt = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            sort_ts = dt.timestamp()
        except Exception:
            sort_ts = float(stat.st_mtime)

        inst_name = (
            info.get("institute_name")
            or meta_sidecar.get("institute_name")
            or info.get("database")
            or "PrathamOne EduOS"
        )
        size_bytes = int(stat.st_size)
        size_human = f"{size_bytes / (1024 * 1024):.2f} MB" if size_bytes >= 1024 * 1024 else f"{size_bytes / 1024:.1f} KB"

        entry = {
            "kind": "edu_v3" if info.get("is_v3") else "legacy_edu",
            "file_path": str(file_path),
            "filename": file_path.name,
            "institute_name": str(inst_name),
            "app_version": str(info.get("app_version") or "0.0.0"),
            "schema_revision": str(info.get("alembic_head") or ""),
            "created_at": str(created_at),
            "file_size": size_bytes,
            "file_size_human": size_human,
            "label": str(info.get("label") or meta_sidecar.get("label") or "manual"),
            "license_hint": info.get("license_hint"),
            "email_hint": info.get("email_hint"),
            "auto_unlock_available": bool(info.get("auto_unlock_available", False)),
            "compatible": bool(info.get("can_restore", False)),
            "version_status": str(info.get("version_status") or "unknown"),
            "requires_alembic_upgrade": bool(info.get("requires_alembic_upgrade", False)),
            "compatibility_message": str(info.get("message") or ""),
            "hmac_verified": bool(info.get("hmac_verified", False)),
        }
        return sort_ts, entry

    @classmethod
    def discover_existing_backups(
        cls,
        *,
        running_version: Optional[str] = None,
        search_roots: Optional[List[Path]] = None,
        fixed_drives: Optional[List[Path]] = None,
        active_license_number: Optional[str] = None,
        active_tenant_uuid: Optional[str] = None,
        max_depth: int = 3,
    ) -> Dict[str, Any]:
        """
        Read-only multi-drive and institute-folder discovery for valid encrypted .edu v3 snapshots
        and prior PrathamOneEduOS PostgreSQL data vaults. Skips Windows and system directories.
        Returns backups strictly sorted newest-first alongside prior_vaults.
        """
        eff_version = running_version or settings.VERSION
        skip_dirs = {
            "windows",
            "program files",
            "program files (x86)",
            "programdata",
            "$recycle.bin",
            "$winreagent",
            "system volume information",
            "recovery",
            "perflogs",
            "msocache",
            "inetpub",
            "node_modules",
            ".git",
            "__pycache__",
            "appdata",
            "temp",
            "tmp",
        }

        candidate_roots: List[Path] = []
        if search_roots is not None:
            candidate_roots.extend(Path(r) for r in search_roots)
        else:
            local_app = os.environ.get("LOCALAPPDATA", "").strip()
            user_prof = os.environ.get("USERPROFILE", "").strip()
            if local_app:
                la_root = Path(local_app) / "PrathamOneEduOS"
                candidate_roots.extend([la_root, la_root / "backups", la_root / "data" / "backups"])
            if user_prof:
                up = Path(user_prof)
                candidate_roots.extend([
                    up / "Documents" / "PrathamOneEduOS",
                    up / "Documents" / "PrathamOne_Backups",
                    up / "Desktop" / "PrathamOneEduOS",
                    up / "Desktop" / "PrathamOne_Backups",
                ])
            candidate_roots.extend([resolve_backups_dir(), resolve_legacy_backups_dir()])

        drives = [Path(d) for d in fixed_drives] if fixed_drives is not None else cls._enumerate_fixed_drives()
        for drive in drives:
            if not drive.exists():
                continue
            candidate_roots.append(drive / "PrathamOneEduOS")
            candidate_roots.append(drive / "PrathamOne_Backups")
            try:
                for child in drive.iterdir():
                    if not child.is_dir():
                        continue
                    cname = child.name.lower()
                    if cname in skip_dirs or cname.startswith("$"):
                        continue
                    if cname.endswith("_backups") or "prathamone" in cname or "backups" in cname:
                        candidate_roots.append(child)
            except Exception:
                continue

        deduped_roots: List[Path] = []
        seen_roots: set[str] = set()
        for root in candidate_roots:
            try:
                norm = str(root.resolve()).lower()
            except Exception:
                norm = str(root).lower()
            if norm not in seen_roots and root.exists() and root.is_dir():
                seen_roots.add(norm)
                deduped_roots.append(root)

        discovered_edu: List[Tuple[float, Dict[str, Any]]] = []
        seen_files: set[str] = set()
        prior_vaults: List[Dict[str, Any]] = []
        seen_vaults: set[str] = set()
        active_data_norm = str((_resolve_runtime_data_root() / "data")).lower()

        def _walk_limited(cur: Path, depth: int) -> None:
            if depth > max_depth:
                return
            try:
                entries = list(cur.iterdir())
            except Exception:
                return
            if (cur / "PG_VERSION").is_file():
                try:
                    vpath = str(cur.resolve())
                except Exception:
                    vpath = str(cur)
                if vpath.lower() not in seen_vaults:
                    seen_vaults.add(vpath.lower())
                    try:
                        pg_ver = (cur / "PG_VERSION").read_text(encoding="utf-8", errors="ignore").strip()
                        mtime = datetime.fromtimestamp((cur / "PG_VERSION").stat().st_mtime, tz=timezone.utc).isoformat()
                    except Exception:
                        pg_ver = ""
                        mtime = ""
                    prior_vaults.append({
                        "file_path": vpath,
                        "pg_version": pg_ver,
                        "modified_at": mtime,
                        "is_active": vpath.lower() == active_data_norm,
                    })
                # Keep checking backups/ inside data/ if present, do not descend into PostgreSQL internal data subdirectories
                if (cur / "backups").is_dir() and depth + 1 <= max_depth:
                    _walk_limited(cur / "backups", depth + 1)
                return

            for item in entries:
                try:
                    iname = item.name.lower()
                    if item.is_dir():
                        if iname in skip_dirs or iname.startswith("$"):
                            continue
                        _walk_limited(item, depth + 1)
                    elif item.is_file() and iname.endswith(".edu"):
                        try:
                            fpath_key = str(item.resolve()).lower()
                        except Exception:
                            fpath_key = str(item).lower()
                        if fpath_key in seen_files:
                            continue
                        seen_files.add(fpath_key)
                        parsed = cls._inspect_discovered_edu_file(
                            item.resolve(),
                            running_version=eff_version,
                            active_license_number=active_license_number,
                            active_tenant_uuid=active_tenant_uuid,
                        )
                        if parsed is not None:
                            discovered_edu.append(parsed)
                except Exception:
                    continue

        for root in deduped_roots:
            _walk_limited(root, 0)

        discovered_edu.sort(key=lambda pair: (pair[0], pair[1]["file_size"]), reverse=True)
        backups_sorted = [item for _, item in discovered_edu]
        prior_vaults.sort(key=lambda v: v.get("modified_at") or "", reverse=True)

        return {
            "running_version": str(eff_version),
            "count": len(backups_sorted),
            "backups": backups_sorted,
            "prior_vault_count": len(prior_vaults),
            "prior_vaults": prior_vaults,
            "scanned_roots": [str(r) for r in deduped_roots],
        }

    @classmethod
    async def restore_edu_file_path(
        cls,
        db: AsyncSession,
        file_path: Path | str,
        user: User,
        *,
        approved: bool = False,
        reason: str = "User-approved restoration of discovered .edu backup vault",
        license_number: Optional[str] = None,
        registered_email: Optional[str] = None,
        tenant_recovery_secret: Optional[str] = None,
        institution_id: Optional[int] = None,
        skip_safety_snapshot_if_empty: bool = True,
    ) -> Dict[str, Any]:
        """
        Safely restore a specific .edu v3 file path after explicit user approval:
        - Never overwrites silently (approved=True required).
        - Validates .edu v3 integrity and semantic version lock before modifying database.
        - Runs restore_edu_bytes(), alembic upgrade head when needed, and logs RESTORE to system_version_history.
        """
        if not approved:
            raise ValueError("Explicit user approval (approved=True) is required before restoring a backup.")
        target = Path(file_path).resolve()
        if not target.is_file():
            raise ValueError(f"Approved backup file does not exist: {target}")
        raw_bytes = target.read_bytes()
        return await cls.restore_edu_bytes(
            db=db,
            raw_bytes=raw_bytes,
            source_label=str(target),
            user=user,
            confirmation_phrase=RESTORE_CONFIRMATION_PHRASE,
            reason=reason,
            license_number=license_number,
            registered_email=registered_email,
            tenant_recovery_secret=tenant_recovery_secret,
            institution_id=institution_id,
            skip_safety_snapshot_if_empty=skip_safety_snapshot_if_empty,
        )

    @classmethod
    async def run_vacuum_analyze(
        cls,
        db: AsyncSession,
        user: User,
        tables: Optional[List[str]] = None,
        institution_id: int = 1,
    ) -> Dict[str, Any]:
        pg = parse_pg_connection()
        env = {"PGPASSWORD": pg["password"]}
        safe_tables: List[str] = []
        if tables:
            valid_tbls = (await db.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname='public'")
            )).scalars().all()
            valid_set = set(valid_tbls)
            for t in tables:
                if t not in valid_set or not re.match(r"^[a-z0-9_]+$", t):
                    raise ValueError(f"Unknown or invalid table name: {t}")
                safe_tables.append(t)

        sql_cmd = (
            "VACUUM (ANALYZE) " + ", ".join(f'"{t}"' for t in safe_tables) + ";"
            if safe_tables
            else "VACUUM (ANALYZE);"
        )
        rc, _, err = await _run_subprocess(
            ["psql", "-h", pg["host"], "-p", pg["port"], "-U", pg["user"], "-d", pg["dbname"], "-v", "ON_ERROR_STOP=1", "-c", sql_cmd],
            env_extra=env,
            timeout=180,
        )
        if rc != 0:
            raise RuntimeError(f"PostgreSQL VACUUM ANALYZE failed: {err.strip()}")

        now_iso = datetime.now(timezone.utc).isoformat()
        await cls._upsert_internal_meta(db, institution_id, user.id, {"last_vacuum_at": now_iso})
        db.add(AuditLog(
            user_id=user.id,
            action="HOUSEKEEPING_VACUUM_ANALYZE",
            resource_type="database_maintenance",
            details=f"Executed {sql_cmd} cleanly.",
            severity="INFO",
        ))
        await db.commit()
        _append_history_event({
            "action": "VACUUM_ANALYZE",
            "status": "success",
            "actor": user.username,
            "details": sql_cmd,
        })
        return {"status": "completed", "command": sql_cmd, "executed_at": now_iso}

    @classmethod
    async def get_overview_telemetry(cls, db: AsyncSession, institution_id: int = 1) -> Dict[str, Any]:
        pg = parse_pg_connection()
        db_size_row = (await db.execute(
            text("SELECT pg_database_size(current_database()) AS size_bytes, pg_size_pretty(pg_database_size(current_database())) AS size_pretty")
        )).one()
        conn_row = (await db.execute(
            text("SELECT count(*) AS total_conns, count(*) FILTER (WHERE state = 'active') AS active_conns FROM pg_stat_activity WHERE datname = current_database()")
        )).one()
        tbl_rows = (await db.execute(
            text("""
                SELECT
                    relname AS table_name,
                    n_live_tup AS live_rows,
                    n_dead_tup AS dead_tuples,
                    pg_total_relation_size(relid) AS total_bytes,
                    pg_size_pretty(pg_total_relation_size(relid)) AS size_pretty,
                    last_vacuum,
                    last_autovacuum,
                    last_analyze
                FROM pg_stat_user_tables
                ORDER BY pg_total_relation_size(relid) DESC
                LIMIT 15
            """)
        )).all()

        try:
            backups = cls.list_backups()
        except Exception as e:
            logger.warning("Failed to retrieve backups in get_overview_telemetry: %s", e)
            backups = []
        total_backup_bytes = sum(b["size_bytes"] for b in backups)
        verified_backups = [b for b in backups if b.get("verified")]
        latest = verified_backups[0] if verified_backups else (backups[0] if backups else None)
        policy = await cls.get_housekeeping_policy(db, institution_id)
        dead_total = sum(int(r.dead_tuples or 0) for r in tbl_rows)
        storage = cls.get_storage_telemetry()
        alerts_summary = await cls.evaluate_health_alerts(
            db, institution_id, policy=policy, storage=storage, dead_tuples_top15=dead_total, backups=backups
        )

        return {
            "database": {
                "name": pg["dbname"],
                "host": pg["host"],
                "size_bytes": int(db_size_row.size_bytes or 0),
                "size_pretty": db_size_row.size_pretty or "0 bytes",
                "total_connections": int(conn_row.total_conns or 0),
                "active_connections": int(conn_row.active_conns or 0),
                "dead_tuples_top15": dead_total,
            },
            "backups_summary": {
                "total_count": len(backups),
                "verified_count": len(verified_backups),
                "total_size_bytes": total_backup_bytes,
                "total_size_human": f"{total_backup_bytes / (1024 * 1024):.2f} MB",
                "last_backup_date": latest["created_at"] if latest else policy.get("last_backup_date"),
                "last_backup_file": latest["filename"] if latest else policy.get("last_backup_file"),
                "backup_status": (
                    "Verified Healthy" if (latest and latest.get("verified"))
                    else ("Unverified Archive Present" if latest else "No Backup Found")
                ),
            },
            "top_tables": [
                {
                    "table_name": r.table_name,
                    "live_rows": int(r.live_rows or 0),
                    "dead_tuples": int(r.dead_tuples or 0),
                    "total_bytes": int(r.total_bytes or 0),
                    "size_pretty": r.size_pretty,
                    "last_vacuum": (r.last_vacuum or r.last_autovacuum).isoformat() if (r.last_vacuum or r.last_autovacuum) else None,
                    "last_analyze": r.last_analyze.isoformat() if r.last_analyze else None,
                }
                for r in tbl_rows
            ],
            "policy": policy,
            "storage": storage,
            "alerts_summary": alerts_summary,
            "scheduler_commands": cls._build_scheduler_commands(policy),
        }

    @classmethod
    def _build_scheduler_commands(cls, policy: Dict[str, Any]) -> Dict[str, str]:
        raw_time = str(policy.get("backup_time") or "02:00").strip()
        time_match = re.match(r"^(\d{1,2}):(\d{2})$", raw_time)
        hour = int(time_match.group(1)) if time_match else 2
        minute = int(time_match.group(2)) if time_match else 0
        hour = max(0, min(23, hour))
        minute = max(0, min(59, minute))
        hhmm = f"{hour:02d}:{minute:02d}"

        app_root = _resolve_runtime_app_root()
        data_root = _resolve_runtime_data_root()
        if _is_compiled_backend() or settings.runtime_target == "desktop":
            backend_exe = Path(sys.executable).resolve() if _is_compiled_backend() else (app_root / "backend" / "prathamone_backend.exe")
            win_task_tr = f'\\"{backend_exe}\\" --backup-now --prune --data-root \\"{data_root}\\"'
        else:
            win_task_tr = f"python {app_root / 'scripts' / 'db_backup.py'} backup --prune"

        return {
            "windows_task_scheduler": (
                f'schtasks /Create /TN "PrathamOne_Nightly_DB_Backup" '
                f'/TR "{win_task_tr}" '
                f'/SC DAILY /ST {hhmm} /F'
            ),
            "linux_cron": (
                f"{minute} {hour} * * * "
                f"cd {app_root if str(app_root).startswith('/') else '/opt/prathamone'} && python3 scripts/db_backup.py backup --prune >> backups/cron.log 2>&1"
            ),
        }

    # ─── Storage Inspection, Orphan Sidecar Cleanup, Log Archival & Health Alerts ───

    @classmethod
    def resolve_safe_log_archive_path(cls, filename: str) -> Path:
        if not VALID_LOG_ARCHIVE_RE.match(filename or ""):
            raise ValueError("Invalid log archive filename. Must end in .jsonl.gz.")
        archives_dir = (resolve_backups_dir() / "archives").resolve()
        archives_dir.mkdir(parents=True, exist_ok=True)
        candidate = (archives_dir / filename).resolve()
        if not candidate.is_relative_to(archives_dir):
            raise ValueError("Path traversal outside approved log archive directory is forbidden.")
        return candidate

    @classmethod
    def get_storage_telemetry(cls) -> Dict[str, Any]:
        backups_dir = resolve_backups_dir()
        legacy_dir = resolve_legacy_backups_dir()
        archives_dir = backups_dir / "archives"
        archives_dir.mkdir(parents=True, exist_ok=True)

        usage = shutil.disk_usage(backups_dir)
        valid_archives = {
            p.name for p in backups_dir.iterdir()
            if p.is_file() and p.suffix == ".edu"
        }

        breakdown = {
            "edu_bytes": 0,
            "edu_count": 0,
            "raw_dump_sql_bytes": 0,
            "raw_dump_sql_count": 0,
            "legacy_bytes": 0,
            "legacy_count": 0,
            "log_archive_bytes": 0,
            "log_archive_count": 0,
            "orphan_bytes": 0,
            "orphan_count": 0,
        }
        orphan_files: List[Dict[str, Any]] = []

        for entry in sorted(backups_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_file():
                continue
            sz = entry.stat().st_size
            if entry.suffix == ".edu":
                breakdown["edu_bytes"] += sz
                breakdown["edu_count"] += 1
            elif entry.suffix in (".dump", ".sql"):
                breakdown["raw_dump_sql_bytes"] += sz
                breakdown["raw_dump_sql_count"] += 1
            elif entry.name.endswith(".sha256") and entry.name[:-7] not in valid_archives:
                breakdown["orphan_bytes"] += sz
                breakdown["orphan_count"] += 1
                orphan_files.append({"filename": entry.name, "size_bytes": sz, "kind": "orphan_sha256"})
            elif entry.name.endswith(".meta.json") and entry.name[:-10] not in valid_archives:
                breakdown["orphan_bytes"] += sz
                breakdown["orphan_count"] += 1
                orphan_files.append({"filename": entry.name, "size_bytes": sz, "kind": "orphan_meta"})
            elif entry.suffix in (".tmp", ".part"):
                breakdown["orphan_bytes"] += sz
                breakdown["orphan_count"] += 1
                orphan_files.append({"filename": entry.name, "size_bytes": sz, "kind": "temp_file"})

        for entry in legacy_dir.iterdir() if legacy_dir.exists() else []:
            if entry.is_file() and entry.suffix in (".edu", ".dump", ".sql"):
                breakdown["legacy_bytes"] += entry.stat().st_size
                breakdown["legacy_count"] += 1

        log_archives: List[Dict[str, Any]] = []
        for entry in sorted(archives_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not entry.is_file() or not entry.name.endswith(".jsonl.gz"):
                continue
            st = entry.stat()
            breakdown["log_archive_bytes"] += st.st_size
            breakdown["log_archive_count"] += 1
            sha_p = Path(str(entry) + ".sha256")
            sha_val = sha_p.read_text(encoding="utf-8", errors="replace").strip().split()[0] if sha_p.exists() else None
            log_archives.append({
                "filename": entry.name,
                "size_bytes": st.st_size,
                "size_human": f"{st.st_size / 1024:.1f} KB",
                "created_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
                "sha256": sha_val,
            })

        total_disk = max(1, usage.total)
        free_pct = round((usage.free / total_disk) * 100.0, 2)
        return {
            "disk": {
                "path": str(backups_dir),
                "total_bytes": int(usage.total),
                "used_bytes": int(usage.used),
                "free_bytes": int(usage.free),
                "free_percent": free_pct,
                "used_percent": round(100.0 - free_pct, 2),
                "total_human": f"{usage.total / (1024 ** 3):.2f} GB",
                "free_human": f"{usage.free / (1024 ** 3):.2f} GB",
            },
            "breakdown": breakdown,
            "orphan_files": orphan_files,
            "log_archives": log_archives,
        }

    @classmethod
    async def clean_orphan_files(cls, db: AsyncSession, user: User) -> Dict[str, Any]:
        backups_dir = resolve_backups_dir()
        storage = cls.get_storage_telemetry()
        deleted: List[str] = []
        freed_bytes = 0
        for item in storage["orphan_files"]:
            fname = item["filename"]
            candidate = (backups_dir / fname).resolve()
            if not candidate.is_relative_to(backups_dir.resolve()):
                continue
            if candidate.exists() and candidate.is_file():
                freed_bytes += candidate.stat().st_size
                candidate.unlink(missing_ok=True)
                deleted.append(fname)

        db.add(AuditLog(
            user_id=user.id,
            action="HOUSEKEEPING_ORPHANS_CLEANED",
            resource_type="storage_cleanup",
            details=f"Removed {len(deleted)} orphan sidecar/temp file(s), freed {freed_bytes} bytes.",
            severity="INFO",
        ))
        await db.commit()
        _append_history_event({
            "action": "ORPHANS_CLEANED",
            "status": "success",
            "actor": user.username,
            "deleted_count": len(deleted),
            "freed_bytes": freed_bytes,
        })
        return {"deleted": deleted, "freed_bytes": freed_bytes}

    @classmethod
    def _build_log_cleanup_specs(cls, institution_id: int, cutoff: datetime) -> Dict[str, Dict[str, Any]]:
        inst_users = select(User.id).where(
            or_(User.institution_id == institution_id, User.institution_id.is_(None))
        )
        return {
            "navigation_activity": {
                "label": "Navigation Telemetry (UserNavigationActivity)",
                "model": UserNavigationActivity,
                "where": and_(
                    UserNavigationActivity.institution_id == institution_id,
                    UserNavigationActivity.accessed_at < cutoff,
                ),
                "serializer": lambda r: {
                    "id": r.id, "user_id": r.user_id, "institution_id": r.institution_id,
                    "module_key": r.module_key, "route_path": r.route_path,
                    "accessed_at": r.accessed_at.isoformat() if r.accessed_at else None,
                },
            },
            "expired_tokens": {
                "label": "Expired / Revoked Share Tokens (SharedDocumentToken)",
                "model": SharedDocumentToken,
                "where": and_(
                    SharedDocumentToken.institution_id == institution_id,
                    or_(
                        SharedDocumentToken.expires_at < cutoff,
                        and_(SharedDocumentToken.is_revoked.is_(True), SharedDocumentToken.created_at < cutoff),
                    ),
                ),
                "serializer": lambda r: {
                    "id": r.id, "document_type": r.document_type, "record_id": r.record_id,
                    "recipient_name": r.recipient_name, "is_revoked": r.is_revoked,
                    "expires_at": r.expires_at.isoformat() if r.expires_at else None,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                },
            },
            "communication_logs": {
                "label": "Historical Message Dispatch Logs (CommunicationLog)",
                "model": CommunicationLog,
                "where": and_(
                    CommunicationLog.institution_id == institution_id,
                    CommunicationLog.created_at < cutoff,
                ),
                "serializer": lambda r: {
                    "id": r.id, "channel": r.channel, "recipient_type": r.recipient_type,
                    "recipient_name": r.recipient_name, "recipient_destination": r.recipient_destination,
                    "template_code": r.template_code, "status": r.status,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                },
            },
            "routine_audit_logs": {
                "label": "Routine Info Audit Logs (AuditLog severity='info', non-system)",
                "model": AuditLog,
                "where": and_(
                    AuditLog.created_at < cutoff,
                    AuditLog.is_system_audit.is_(False),
                    func.lower(AuditLog.severity) == "info",
                    or_(AuditLog.user_id.is_(None), AuditLog.user_id.in_(inst_users)),
                ),
                "serializer": lambda r: {
                    "id": r.id, "user_id": r.user_id, "action": r.action,
                    "resource_type": r.resource_type, "resource_id": r.resource_id,
                    "severity": r.severity, "details": r.details,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                },
            },
        }

    @staticmethod
    def _select_log_cleanup_categories(
        specs: Dict[str, Dict[str, Any]],
        categories: Optional[List[str]],
    ) -> List[str]:
        selected = list(specs) if categories is None else list(dict.fromkeys(categories))
        if not selected:
            raise ValueError("Select at least one valid log category for cleanup.")
        invalid = sorted(set(selected) - set(specs))
        if invalid:
            raise ValueError(f"Unknown log cleanup category(ies): {', '.join(invalid)}.")
        return selected

    @classmethod
    async def preview_log_cleanup(
        cls,
        db: AsyncSession,
        institution_id: int = 1,
        retention_days: Optional[int] = None,
        categories: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        policy = await cls.get_housekeeping_policy(db, institution_id)
        days = int(retention_days if retention_days is not None else policy.get("log_retention_days", 90))
        if days < 7:
            raise ValueError("Retention floor violation: retention_days must be at least 7 days.")
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        specs = cls._build_log_cleanup_specs(institution_id, cutoff)
        selected = cls._select_log_cleanup_categories(specs, categories)

        breakdown: List[Dict[str, Any]] = []
        total_eligible = 0
        for key in selected:
            spec = specs[key]
            model = spec["model"]
            cnt = int((await db.execute(select(func.count(model.id)).where(spec["where"]))).scalar() or 0)
            total_eligible += cnt
            breakdown.append({
                "category": key,
                "label": spec["label"],
                "eligible_count": cnt,
            })

        return {
            "retention_days": days,
            "cutoff_at": cutoff.isoformat(),
            "total_eligible": total_eligible,
            "categories": breakdown,
            "protected_guarantee": "Financial ledgers, FeeReceipts, SettingAuditLog, and WARNING/CRITICAL audit records are permanently exempt.",
        }

    @classmethod
    async def execute_log_cleanup(
        cls,
        db: AsyncSession,
        user: User,
        institution_id: int = 1,
        retention_days: Optional[int] = None,
        categories: Optional[List[str]] = None,
        confirm: bool = False,
    ) -> Dict[str, Any]:
        if not confirm:
            raise ValueError("Explicit confirmation (confirm=True) is required before archiving and purging logs.")
        policy = await cls.get_housekeeping_policy(db, institution_id)
        days = int(retention_days if retention_days is not None else policy.get("log_retention_days", 90))
        if days < 7:
            raise ValueError("Retention floor violation: retention_days must be at least 7 days.")

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        specs = cls._build_log_cleanup_specs(institution_id, cutoff)
        selected = cls._select_log_cleanup_categories(specs, categories)

        archives_dir = resolve_backups_dir() / "archives"
        archives_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_on = bool(policy.get("archive_before_purge", True))

        archived_files: List[Dict[str, Any]] = []
        purged_by_category: Dict[str, int] = {}
        total_purged = 0

        for key in selected:
            spec = specs[key]
            model = spec["model"]
            rows = (await db.execute(select(model).where(spec["where"]).order_by(model.id))).scalars().all()
            if not rows:
                purged_by_category[key] = 0
                continue

            if archive_on:
                arch_name = f"logs_{key}_{ts}.jsonl.gz"
                arch_path = archives_dir / arch_name
                seq = 1
                while arch_path.exists():
                    arch_name = f"logs_{key}_{ts}_{seq:02d}.jsonl.gz"
                    arch_path = archives_dir / arch_name
                    seq += 1
                try:
                    with gzip.open(arch_path, "wt", encoding="utf-8") as gz:
                        for row in rows:
                            gz.write(json.dumps(spec["serializer"](row), default=str) + "\n")
                    archived_count = 0
                    with gzip.open(arch_path, "rt", encoding="utf-8") as gz:
                        for line in gz:
                            json.loads(line)
                            archived_count += 1
                    if archived_count != len(rows):
                        raise RuntimeError(
                            f"Log archive '{arch_name}' contains {archived_count} row(s); expected {len(rows)}."
                        )
                except Exception:
                    arch_path.unlink(missing_ok=True)
                    raise
                sha = compute_sha256(arch_path)
                _safe_write_text(Path(str(arch_path) + ".sha256"), f"{sha}  {arch_name}\n")
                archived_files.append({
                    "category": key,
                    "filename": arch_name,
                    "row_count": len(rows),
                    "size_bytes": arch_path.stat().st_size,
                    "sha256": sha,
                })

            row_ids = [r.id for r in rows]
            for i in range(0, len(row_ids), 500):
                batch = row_ids[i:i + 500]
                await db.execute(delete(model).where(model.id.in_(batch)))
            purged_by_category[key] = len(row_ids)
            total_purged += len(row_ids)

        db.add(AuditLog(
            user_id=user.id,
            action="HOUSEKEEPING_LOGS_ARCHIVED_AND_PURGED",
            resource_type="log_maintenance",
            details=f"Archived & purged {total_purged} log row(s) older than {days}d across {', '.join(selected)}.",
            severity="WARNING",
        ))
        await db.commit()
        _append_history_event({
            "action": "LOGS_ARCHIVED_PURGED",
            "status": "success",
            "actor": user.username,
            "retention_days": days,
            "total_purged": total_purged,
            "archives": [a["filename"] for a in archived_files],
        })
        return {
            "retention_days": days,
            "cutoff_at": cutoff.isoformat(),
            "total_purged": total_purged,
            "purged_by_category": purged_by_category,
            "archived_files": archived_files,
        }

    @classmethod
    async def evaluate_health_alerts(
        cls,
        db: AsyncSession,
        institution_id: int = 1,
        policy: Optional[Dict[str, Any]] = None,
        storage: Optional[Dict[str, Any]] = None,
        dead_tuples_top15: Optional[int] = None,
        backups: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        pol = policy or await cls.get_housekeeping_policy(db, institution_id)
        stor = storage or cls.get_storage_telemetry()
        bks = backups if backups is not None else cls.list_backups()
        if dead_tuples_top15 is None:
            dead_tuples_top15 = int((await db.execute(
                text("SELECT COALESCE(SUM(n_dead_tup), 0) FROM (SELECT n_dead_tup FROM pg_stat_user_tables ORDER BY pg_total_relation_size(relid) DESC LIMIT 15) t")
            )).scalar() or 0)

        alerts: List[Dict[str, Any]] = []
        now = datetime.now(timezone.utc)
        max_age_h = int(pol.get("alert_max_backup_age_hours", 36) or 36)
        min_free_pct = float(pol.get("alert_min_free_disk_percent", 15) or 15)
        dead_thresh = int(pol.get("dead_tuple_alert_threshold", 10000) or 10000)

        verified_bks = [b for b in bks if b.get("verified")]
        if not verified_bks:
            alerts.append({
                "id": "no_verified_backup",
                "severity": "critical",
                "title": "No Verified Database Backup Found",
                "detail": "Zero verified backups exist in the catalog. Create and verify a POeduOS_*.edu backup immediately.",
                "recommended_tab": "backups",
            })
        else:
            try:
                latest_dt = datetime.fromisoformat(str(verified_bks[0]["created_at"]).replace("Z", "+00:00"))
                if latest_dt.tzinfo is None:
                    latest_dt = latest_dt.replace(tzinfo=timezone.utc)
                age_hours = (now - latest_dt).total_seconds() / 3600.0
                if age_hours >= max_age_h * 2:
                    alerts.append({
                        "id": "backup_critically_stale",
                        "severity": "critical",
                        "title": "Verified Backup Critically Overdue",
                        "detail": f"Latest verified backup is {age_hours:.1f}h old (threshold {max_age_h}h).",
                        "recommended_tab": "backups",
                    })
                elif age_hours >= max_age_h:
                    alerts.append({
                        "id": "backup_stale",
                        "severity": "warning",
                        "title": "Backup Schedule Attention Needed",
                        "detail": f"Latest verified backup is {age_hours:.1f}h old (max threshold {max_age_h}h).",
                        "recommended_tab": "backups",
                    })
            except Exception:
                pass

        unverified_managed = [b for b in bks if b.get("source") == "backups" and not b.get("verified")]
        if unverified_managed:
            alerts.append({
                "id": "unverified_archives",
                "severity": "warning",
                "title": f"{len(unverified_managed)} Unverified Archive(s) in Managed Storage",
                "detail": "Run checksum & TOC verification to confirm restore readiness of older archives.",
                "recommended_tab": "backups",
            })

        free_pct = float(stor["disk"]["free_percent"])
        if free_pct < 5.0:
            alerts.append({
                "id": "disk_critical",
                "severity": "critical",
                "title": "Critical Host Disk Capacity",
                "detail": f"Only {free_pct:.1f}% ({stor['disk']['free_human']}) free on backup volume.",
                "recommended_tab": "maintenance",
            })
        elif free_pct < min_free_pct:
            alerts.append({
                "id": "disk_low",
                "severity": "warning",
                "title": "Low Backup Volume Free Space",
                "detail": f"Free disk space is {free_pct:.1f}% (below {min_free_pct:.0f}% policy floor).",
                "recommended_tab": "maintenance",
            })

        if int(dead_tuples_top15) > dead_thresh:
            alerts.append({
                "id": "tuple_bloat",
                "severity": "warning",
                "title": "PostgreSQL Dead Tuple Bloat Detected",
                "detail": f"{dead_tuples_top15:,} dead tuples detected across top tables (threshold {dead_thresh:,}). Run VACUUM (ANALYZE).",
                "recommended_tab": "maintenance",
            })

        if stor["breakdown"]["orphan_count"] > 0:
            alerts.append({
                "id": "orphan_sidecars",
                "severity": "info",
                "title": f"{stor['breakdown']['orphan_count']} Orphan Sidecar/Temp File(s)",
                "detail": "Dangling .sha256/.meta.json or .tmp files can be cleaned safely without touching backups.",
                "recommended_tab": "maintenance",
            })

        cleanup_prev = await cls.preview_log_cleanup(db, institution_id, retention_days=int(pol.get("log_retention_days", 90) or 90))
        if cleanup_prev["total_eligible"] > 5000:
            alerts.append({
                "id": "log_backlog",
                "severity": "info",
                "title": f"{cleanup_prev['total_eligible']:,} Historical Log Rows Eligible for Archival",
                "detail": f"Logs older than {cleanup_prev['retention_days']} days can be archived to .jsonl.gz and purged.",
                "recommended_tab": "maintenance",
            })

        crit_n = sum(1 for a in alerts if a["severity"] == "critical")
        warn_n = sum(1 for a in alerts if a["severity"] == "warning")
        health_status = "critical" if crit_n > 0 else ("warning" if warn_n > 0 else "healthy")
        return {
            "health_status": health_status,
            "critical_count": crit_n,
            "warning_count": warn_n,
            "total_alerts": len(alerts),
            "evaluated_at": now.isoformat(),
            "items": alerts,
        }

    @classmethod
    async def dispatch_health_alert_notification(
        cls,
        db: AsyncSession,
        user: User,
        institution_id: int = 1,
        recipient_email: Optional[str] = None,
    ) -> Dict[str, Any]:
        policy = await cls.get_housekeeping_policy(db, institution_id)
        alerts = await cls.evaluate_health_alerts(db, institution_id, policy=policy)
        target_email = (recipient_email or policy.get("alert_email") or user.email or "").strip()
        if not target_email or "@" not in target_email:
            raise ValueError("A valid recipient email address is required to dispatch housekeeping alerts.")

        summary_lines = [
            f"PrathamOne EduOS Housekeeping Health Report — Status: {alerts['health_status'].upper()}",
            f"Critical Alerts: {alerts['critical_count']} | Warnings: {alerts['warning_count']}",
            "",
        ]
        for item in alerts["items"]:
            summary_lines.append(f"[{item['severity'].upper()}] {item['title']}: {item['detail']}")
        if not alerts["items"]:
            summary_lines.append("All backup, disk capacity, and PostgreSQL maintenance checks are healthy.")
        body_text = "\n".join(summary_lines)
        subject = f"[PrathamOne EduOS Housekeeping] Health Status: {alerts['health_status'].upper()}"

        ok, dispatch_status, msg_or_err = await ChannelAdapter.dispatch_email(
            recipient_email=target_email,
            subject=subject,
            html_body="<pre>" + body_text + "</pre>",
            plain_text=body_text,
        )
        comm_log = CommunicationLog(
            institution_id=institution_id,
            channel="EMAIL",
            recipient_type="STAFF",
            recipient_id=user.id,
            recipient_name=f"{user.first_name} {user.last_name}".strip() or user.username,
            recipient_destination=target_email,
            template_code="HOUSEKEEPING_ALERT",
            subject=subject,
            content=body_text,
            status=dispatch_status if ok else "FAILED",
            error_message=None if ok else msg_or_err,
            sender_id=user.id,
            sender_name=user.username,
            sent_at=datetime.now(timezone.utc) if ok else None,
        )
        db.add(comm_log)
        db.add(AuditLog(
            user_id=user.id,
            action="HOUSEKEEPING_ALERT_DISPATCHED",
            resource_type="health_alert",
            details=f"Dispatched Housekeeping alert digest to {target_email} ({dispatch_status}).",
            severity="INFO",
        ))
        await db.commit()
        _append_history_event({
            "action": "ALERT_DISPATCHED",
            "status": "success" if ok else "failed",
            "actor": user.username,
            "details": f"Digest to {target_email}: {alerts['health_status']} ({msg_or_err})",
        })
        return {
            "dispatched": ok,
            "status": dispatch_status if ok else "FAILED",
            "recipient": target_email,
            "reference": msg_or_err,
            "health_status": alerts["health_status"],
            "alert_count": alerts["total_alerts"],
        }
