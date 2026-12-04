#!/usr/bin/env python3
# /**
#  * @file        run_server.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.run_server
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-25
#  * @updated     2026-12-04
#  *
#  * @description Standalone Windows backend entrypoint compiled with Nuitka.
#  */

import argparse
import asyncio
import atexit
import copy
import ctypes
import datetime
import faulthandler
import hashlib
import ipaddress
import json
import logging
from logging.handlers import RotatingFileHandler
import os
import re
import secrets
import shutil
import signal
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, List, Optional
from urllib.parse import urlparse


def _resolve_dirs() -> tuple[Path, Path]:
    """Resolve backend directory and application root directory for both frozen Nuitka and dev runs."""
    exe_name = Path(sys.executable).name.lower()
    is_compiled = bool(getattr(sys, "frozen", False)) or (
        exe_name not in ("python.exe", "pythonw.exe", "python", "python3")
    )
    if is_compiled:
        backend_dir = Path(sys.executable).resolve().parent
    else:
        backend_dir = Path(__file__).resolve().parent
    return backend_dir, backend_dir.parent


def _is_dir_writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / f".write_probe_{os.getpid()}"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except Exception:
        return False


def _extract_cli_data_root() -> Optional[Path]:
    """Read optional --data-root <path> or --data-root=<path> CLI flag prior to full argparse."""
    argv = sys.argv[1:]
    for idx, arg in enumerate(argv):
        if arg.startswith("--data-root="):
            val = arg.split("=", 1)[1].strip().strip('"')
            if val:
                return Path(val)
        elif arg == "--data-root" and idx + 1 < len(argv):
            val = argv[idx + 1].strip().strip('"')
            if val:
                return Path(val)
    return None


def _resolve_data_root(app_root: Path) -> Path:
    """Resolve user-writable storage root for data/, logs/, backups/, and .env (aligned with PrathamOneLauncher.cs)."""
    cli_override = _extract_cli_data_root()
    if cli_override is not None:
        return cli_override

    override = os.getenv("PRATHAM_DATA_ROOT", "").strip()
    if override:
        return Path(override)

    # Preserve existing portable non-Program-Files clusters (e.g., D:\PrathamOneEduOS\data\PG_VERSION)
    existing_local_data = app_root / "data"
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
    if not in_program_files and (existing_local_data / "PG_VERSION").is_file() and _is_dir_writable(app_root):
        return app_root

    local_app_data = os.environ.get("LOCALAPPDATA")
    local_root = (Path(local_app_data) / "PrathamOneEduOS") if local_app_data else None
    if local_root is not None and (local_root / "data" / "PG_VERSION").is_file():
        return local_root

    if not in_program_files and (existing_local_data.is_dir() or (app_root / ".env").is_file()) and _is_dir_writable(app_root):
        return app_root

    if local_root is not None:
        return local_root

    if not in_program_files and _is_dir_writable(app_root):
        return app_root

    try:
        return Path.home() / "AppData" / "Local" / "PrathamOneEduOS"
    except Exception:
        import tempfile
        return Path(tempfile.gettempdir()) / "PrathamOneEduOS"


def _resolve_logs_dir(app_root: Path, data_root: Path, create_app_logs: bool = False) -> Path:
    """Resolve logs/ strictly in PRATHAM_LOGS_DIR, %LOCALAPPDATA%/PrathamOneEduOS/logs, or explicit --data-root/logs (never <app>/logs)."""
    env_logs = os.getenv("PRATHAM_LOGS_DIR", "").strip()
    if env_logs:
        cand = Path(env_logs)
        if _is_dir_writable(cand):
            return cand

    local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
    default_local_root = (Path(local_app_data) / "PrathamOneEduOS") if local_app_data else None
    try:
        dr_resolved = data_root.resolve()
        ar_resolved = app_root.resolve()
        is_default_roots = (dr_resolved == ar_resolved) or (
            default_local_root is not None and dr_resolved == default_local_root.resolve()
        )
    except Exception:
        is_default_roots = True

    if is_default_roots and default_local_root is not None:
        fallback = default_local_root / "logs"
        if _is_dir_writable(fallback):
            return fallback

    if data_root.resolve() != app_root.resolve():
        return data_root / "logs"
    if default_local_root is not None:
        return default_local_root / "logs"
    return data_root / "logs"


BACKEND_DIR, APP_ROOT = _resolve_dirs()
DATA_ROOT = _resolve_data_root(APP_ROOT)
LOGS_DIR = _resolve_logs_dir(APP_ROOT, DATA_ROOT, create_app_logs=False)
os.environ.setdefault("PRATHAM_APP_ROOT", str(APP_ROOT))
os.environ.setdefault("PRATHAM_DATA_ROOT", str(DATA_ROOT))
os.environ.setdefault("HOUSEKEEPING_BACKUPS_DIR", str(DATA_ROOT / "backups"))
os.environ.setdefault("HOUSEKEEPING_LEGACY_BACKUPS_DIR", str(DATA_ROOT / "data" / "backups"))
def _resolve_datastore_dir(root_dir: Path) -> Path:
    """Resolve bundled data vault binaries preferring <app>/runtime/datastore with fallback to legacy <app>/pgsql."""
    modern = root_dir / "runtime" / "datastore"
    if (modern / "bin" / "postgres.exe").is_file() or (modern / "bin" / "pg_ctl.exe").is_file():
        return modern
    return root_dir / "pgsql"


_EMBEDDED_PG_BIN_DIR = _resolve_datastore_dir(APP_ROOT) / "bin"
if _EMBEDDED_PG_BIN_DIR.is_dir():
    os.environ.setdefault("HOUSEKEEPING_PG_BIN_DIR", str(_EMBEDDED_PG_BIN_DIR))
    _cur_path = os.environ.get("PATH", "")
    if str(_EMBEDDED_PG_BIN_DIR) not in _cur_path.split(os.pathsep):
        os.environ["PATH"] = f"{_EMBEDDED_PG_BIN_DIR}{os.pathsep}{_cur_path}" if _cur_path else str(_EMBEDDED_PG_BIN_DIR)
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
os.chdir(str(BACKEND_DIR))


_LOG_FP = None
_ROTATING_LOG_HANDLER: Optional[RotatingFileHandler] = None
_STDIO_FALLBACK_LOCK = None
LOG_MAX_BYTES = 5 * 1024 * 1024
LOG_BACKUP_COUNT = 5

_SECRET_URL_RE = re.compile(r"(?i)(postgres(?:ql)?(?:\+\w+)?://[^:\s/]+:)([^@\s]+)(@)")
_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}(?:\.[A-Za-z0-9_-]+)?")
_SECRET_KV_RE = re.compile(
    r"""(?i)(["']?(?:secret[_-]?key|secret|password|passwd|api[_-]?key|access[_-]?key|private[_-]?key|token|desktop[_-]?token|pratham_desktop_token|credential|recovery[_-]?secret|signing[_-]?key)["']?\s*[:=]\s*["']?)([^\s"',;}\]]+)"""
)


def _scrub_secrets(text: Optional[str]) -> str:
    """Redact credentials, tokens, private keys, and passwords from log/audit strings."""
    if not text:
        return ""
    clean = str(text)
    clean = _SECRET_URL_RE.sub(r"\1[REDACTED]\3", clean)
    clean = _BEARER_RE.sub("Bearer [REDACTED]", clean)
    clean = _JWT_RE.sub("[REDACTED_JWT]", clean)
    clean = _SECRET_KV_RE.sub(r"\1[REDACTED]", clean)
    return clean


def _scrub_nested(value: Any) -> Any:
    """Recursively redact secrets across dict/list payloads for integrity JSONL logs."""
    if isinstance(value, str):
        return _scrub_secrets(value)
    if isinstance(value, dict):
        redacted: dict[Any, Any] = {}
        for k, v in value.items():
            kl = str(k).lower()
            if any(s in kl for s in ("secret", "password", "passwd", "token", "api_key", "private_key", "credential")):
                redacted[k] = "[REDACTED]" if v else v
            else:
                redacted[k] = _scrub_nested(v)
        return redacted
    if isinstance(value, list):
        return [_scrub_nested(v) for v in value]
    return value


class _SecretScrubFilter(logging.Filter):
    """Logging filter scrubbing secrets/credentials from log records before disk write."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            scrubbed = _scrub_secrets(rendered)
            if scrubbed != rendered:
                record.msg = scrubbed
                record.args = ()
        except Exception:
            pass
        return True


def _rotate_file_if_oversized(path: Path, max_bytes: int = LOG_MAX_BYTES, backup_count: int = LOG_BACKUP_COUNT) -> None:
    """Windows-safe file size rotation (5 MB x 5) for JSONL and external daemon logs."""
    try:
        if not path.is_file() or path.stat().st_size < max_bytes:
            return
        for idx in range(backup_count, 0, -1):
            src = path if idx == 1 else Path(f"{path}.{idx - 1}")
            dst = Path(f"{path}.{idx}")
            if not src.exists():
                continue
            try:
                if dst.exists():
                    dst.unlink(missing_ok=True)
                src.replace(dst)
            except PermissionError:
                shutil.copy2(src, dst)
                with open(src, "r+b") as fp:
                    fp.truncate(0)
    except Exception:
        pass


def _append_datastore_log(logs_dir: Path, message: str) -> None:
    """Append scrubbed, rotating Data Vault (PostgreSQL) lifecycle message to logs/datastore.log."""
    try:
        ds_log = logs_dir / "datastore.log"
        ds_log.parent.mkdir(parents=True, exist_ok=True)
        _rotate_file_if_oversized(ds_log)
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]
        with open(ds_log, "a", encoding="utf-8") as fp:
            fp.write(f"{ts} [DATASTORE] {_scrub_secrets(message)}\n")
    except Exception:
        pass


def _append_integrity_audit_event(logs_dir: Path, event: dict) -> Path:
    """Append a scrubbed structured JSONL integrity record to logs/integrity_audit.jsonl."""
    audit_path = logs_dir / "integrity_audit.jsonl"
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    _rotate_file_if_oversized(audit_path)
    scrubbed_event = _scrub_nested(dict(event))
    record = {
        "timestamp": scrubbed_event.get("timestamp") or datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "actor": scrubbed_event.get("actor", "system"),
        "operation": scrubbed_event.get("operation", "unknown"),
        "app_version": scrubbed_event.get("app_version"),
        "build_number": scrubbed_event.get("build_number"),
        "logs_dir": str(logs_dir),
        "schema_before": scrubbed_event.get("schema_before", []),
        "schema_after": scrubbed_event.get("schema_after", []),
        "pending_migrations": scrubbed_event.get("pending_migrations", []),
        "backup_path": scrubbed_event.get("backup_path"),
        "recommendation": scrubbed_event.get("recommendation"),
        "outcome": scrubbed_event.get("outcome", "unknown"),
        "reason": scrubbed_event.get("reason", ""),
    }
    with open(audit_path, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(record, ensure_ascii=False) + "\n")
    return audit_path


def _is_compiled_runtime() -> bool:
    exe_name = Path(sys.executable).name.lower()
    return bool(getattr(sys, "frozen", False)) or (
        exe_name not in ("python.exe", "pythonw.exe", "python", "python3")
    )


class _WindowsSafeRotatingFileHandler(RotatingFileHandler):
    """RotatingFileHandler that safely falls back to copy-truncate on Windows if another FD holds the file open."""

    def rotate(self, source: str, dest: str) -> None:
        try:
            super().rotate(source, dest)
        except PermissionError:
            if os.path.exists(source):
                shutil.copy2(source, dest)
                with open(source, "r+b") as fp:
                    fp.truncate(0)


def _clean_stray_root_logs(app_root: Path, data_root: Path, logs_dir: Optional[Path] = None) -> None:
    """Remove stale 0-byte log files outside active logs/ when centralized log directory is active."""
    active_logs_dir = (logs_dir or (data_root / "logs")).resolve()
    candidate_dirs = {app_root.resolve(), data_root.resolve(), (data_root / "data").resolve()}
    for d in candidate_dirs:
        if d == active_logs_dir or not d.is_dir():
            continue
        for fname in (
            "core_service.log",
            "datastore.log",
            "integrity_audit.jsonl",
            "backend_server.log",
            "launcher.log",
            "frontend_errors.log",
        ):
            fpath = d / fname
            try:
                if fpath.is_file() and fpath.stat().st_size == 0:
                    fpath.unlink()
            except Exception:
                pass


def _ensure_stdio_streams(log_path: Path):
    """Unconditionally redirect stdout/stderr (plus OS FD 1/2 in frozen mode) to <dataRoot>/logs/backend_server.log."""
    global _LOG_FP
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_fp = open(str(log_path), "a", encoding="utf-8", buffering=1)
    if hasattr(log_fp, "reconfigure"):
        try:
            log_fp.reconfigure(write_through=True)
        except Exception:
            pass
    _LOG_FP = log_fp
    sys.stdout = log_fp
    sys.stderr = log_fp
    if _is_compiled_runtime():
        try:
            fd = log_fp.fileno()
            os.dup2(fd, 1)
            os.dup2(fd, 2)
        except Exception:
            pass
        try:
            faulthandler.enable(file=log_fp, all_threads=True)
        except Exception:
            pass
    return log_fp


def _get_rotating_handler(log_path: Path) -> _WindowsSafeRotatingFileHandler:
    global _ROTATING_LOG_HANDLER
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if _ROTATING_LOG_HANDLER is None:
        handler = _WindowsSafeRotatingFileHandler(
            str(log_path),
            maxBytes=LOG_MAX_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] [%(name)s] %(message)s")
        )
        handler.addFilter(_SecretScrubFilter())
        handler.setLevel(logging.INFO)
        _ROTATING_LOG_HANDLER = handler
    return _ROTATING_LOG_HANDLER


def _configure_rotating_logging(log_path: Path) -> None:
    """Attach a 5 MB x 5 RotatingFileHandler to root, uvicorn, fastapi, alembic, and app loggers."""
    handler = _get_rotating_handler(log_path)
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    if handler not in root_logger.handlers:
        root_logger.addHandler(handler)

    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access", "fastapi", "alembic", "app"):
        target_logger = logging.getLogger(logger_name)
        target_logger.setLevel(logging.INFO)
        target_logger.handlers = [handler]
        target_logger.propagate = False

    def _log_uncaught_exc(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            return
        logging.getLogger("app").critical(
            "Uncaught backend exception", exc_info=(exc_type, exc_value, exc_tb)
        )

    sys.excepthook = _log_uncaught_exc
    if hasattr(threading_mod := __import__("threading"), "excepthook"):
        def _thread_exc_hook(args):
            logging.getLogger("app").error(
                "Uncaught exception in background thread %s",
                getattr(args.thread, "name", "unknown"),
                exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
            )
        threading_mod.excepthook = _thread_exc_hook


def _create_uvicorn_handler(log_path: Path):
    """Return the shared Windows-safe rotating file handler for Uvicorn dictConfig."""
    return _get_rotating_handler(log_path)


def _build_uvicorn_log_config(log_path: Path) -> dict:
    """Build Uvicorn logging config writing cleanly through the 5 MB x 5 RotatingFileHandler."""
    import uvicorn.config

    cfg = copy.deepcopy(uvicorn.config.LOGGING_CONFIG)
    cfg["formatters"]["default"] = {
        "format": "%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    }
    cfg["handlers"] = {
        "rotating_file": {
            "()": _create_uvicorn_handler,
            "log_path": log_path,
            "formatter": "default",
        },
    }
    cfg["loggers"] = {
        "uvicorn": {"handlers": ["rotating_file"], "level": "INFO", "propagate": False},
        "uvicorn.error": {"handlers": ["rotating_file"], "level": "INFO", "propagate": False},
        "uvicorn.access": {"handlers": ["rotating_file"], "level": "INFO", "propagate": False},
    }
    return cfg


def _is_port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _find_free_port(start_port: int, max_scan: int = 25) -> int:
    for p in range(start_port, start_port + max_scan):
        if not _is_port_in_use(p):
            return p
    return start_port


def _load_env_file(env_path: Path) -> dict[str, str]:
    loaded: dict[str, str] = {}
    if not env_path.is_file():
        return loaded
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            loaded[k.strip()] = v.strip().strip("'\"")
    return loaded


def _get_institute_slug(root_dir: Path) -> str:
    slug = "prathamone"
    cfg_file = root_dir / "setup_config.json"
    if cfg_file.is_file():
        try:
            data = json.loads(cfg_file.read_text(encoding="utf-8"))
            val = str(data.get("institute_name", ""))
            cleaned = "".join(c.lower() for c in val if c.isalnum())
            if cleaned and cleaned not in ("youracademyname", "institute"):
                return cleaned
        except Exception:
            pass
    env_vars = _load_env_file(root_dir / ".env")
    for key in ("INSTITUTE_SLUG", "INSTITUTE_NAME"):
        val = env_vars.get(key, "")
        cleaned = "".join(c.lower() for c in val if c.isalnum())
        if cleaned and cleaned not in ("youracademyname", "institute"):
            return cleaned
    return slug


def generate_local_pki(output_dir: Path, extra_slugs: Optional[List[str]] = None):
    """Generate Smritisys & AITDL local Root CA and SAN server SSL certificates."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    output_dir.mkdir(parents=True, exist_ok=True)
    ca_cert_path = output_dir / "Smritisys_AITDL_Local_CA.cer"
    ca_key_path = output_dir / "Smritisys_AITDL_Local_CA.key"
    server_cert_path = output_dir / "prathamone_ssl_cert.pem"
    server_key_path = output_dir / "prathamone_ssl_key.pem"

    now = datetime.datetime.now(datetime.timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Smritisys & AITDL Networks"),
        x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "Security Operations"),
        x509.NameAttribute(NameOID.COMMON_NAME, "Smritisys & AITDL Networks Local Root CA"),
    ])
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                key_encipherment=False,
                key_cert_sign=True,
                crl_sign=True,
                content_commitment=False,
                data_encipherment=False,
                key_agreement=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .sign(ca_key, hashes.SHA256())
    )
    ca_cert_path.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    ca_key_path.write_bytes(
        ca_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )

    server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    server_name = x509.Name([
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Smritisys & AITDL Networks"),
        x509.NameAttribute(NameOID.COMMON_NAME, "prathamone.local"),
    ])
    domain_names = [
        "localhost",
        "*.localhost",
        "prathamone",
        "prathamone.local",
        "classesname",
        "classesname.local",
    ]
    if extra_slugs:
        for slug in extra_slugs:
            cleaned = "".join(c.lower() for c in slug if c.isalnum())
            if cleaned and cleaned not in domain_names:
                domain_names.append(cleaned)
                domain_names.append(f"{cleaned}.local")

    san_list: List[x509.GeneralName] = [x509.DNSName(d) for d in domain_names]
    san_list.append(x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")))
    san_list.append(x509.IPAddress(ipaddress.IPv6Address("::1")))

    try:
        host_name = socket.gethostname().lower()
        for h_variant in (host_name, f"{host_name}.local"):
            if h_variant not in domain_names:
                domain_names.append(h_variant)
                san_list.append(x509.DNSName(h_variant))
        _, _, ip_list = socket.gethostbyname_ex(host_name)
        for ip_str in ip_list:
            try:
                ip_obj = ipaddress.ip_address(ip_str)
                if not ip_obj.is_loopback and x509.IPAddress(ip_obj) not in san_list:
                    san_list.append(x509.IPAddress(ip_obj))
            except ValueError:
                pass
    except Exception:
        pass

    server_cert = (
        x509.CertificateBuilder()
        .subject_name(server_name)
        .issuer_name(ca_name)
        .public_key(server_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=1825))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName(san_list), critical=False)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    server_cert_path.write_bytes(server_cert.public_bytes(serialization.Encoding.PEM))
    server_key_path.write_bytes(
        server_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    print(f"[SSL PKI] Generated certificates in {output_dir} ({len(san_list)} SANs).")


def configure_local_domains(root_dir: Path, backend_port: int = 2026) -> None:
    """Configure Windows hosts entries and portproxy rules cleanly."""
    slug = _get_institute_slug(root_dir)
    hosts_path = Path(r"C:\Windows\System32\drivers\etc\hosts")
    if hosts_path.exists():
        try:
            content = hosts_path.read_text(encoding="utf-8", errors="ignore")
            required = ["prathamone", "prathamone.local", "classesname", "classesname.local"]
            if slug and slug not in required:
                required.extend([slug, f"{slug}.local"])
            missing = [d for d in required if not re.search(rf"\b{re.escape(d)}\b", content, re.IGNORECASE)]
            if missing:
                entries = "\n\n# PrathamOne EduOS Local Domain Aliases\n" + "".join(
                    f"127.0.0.1    {d}\n" for d in missing
                )
                os.chmod(str(hosts_path), stat.S_IWRITE)
                with open(str(hosts_path), "a", encoding="utf-8") as f:
                    f.write(entries)
                subprocess.run(["ipconfig", "/flushdns"], capture_output=True, check=False)
        except Exception as exc:
            print(f"[HOSTS WARN] {exc}")

    for cmd in [
        ["netsh", "interface", "portproxy", "add", "v4tov4", "listenport=80", "listenaddress=127.0.0.1", f"connectport={backend_port}", "connectaddress=127.0.0.1"],
        ["netsh", "interface", "portproxy", "add", "v4tov4", "listenport=443", "listenaddress=127.0.0.1", f"connectport={backend_port}", "connectaddress=127.0.0.1"],
        ["netsh", "advfirewall", "firewall", "add", "rule", "name=PrathamOne EduOS Local Network", "dir=in", "action=allow", "protocol=TCP", f"localport={backend_port},80,443"],
    ]:
        try:
            subprocess.run(cmd, capture_output=True, check=False)
        except Exception:
            pass


def _ensure_env_file(
    root_dir: Path,
    db_port: int,
    db_password: str,
    institute_name: str = "",
    data_root: Optional[Path] = None,
    seal_credentials: bool = False,
) -> Path:
    """Create or synchronize <dataRoot>/.env, stripping plaintext DB/JWT secrets when vault.dpapi is sealed."""
    from app.core.vault_secrets import scrub_env_secrets

    effective_root = data_root or root_dir
    env_path = effective_root / ".env"
    env_example = root_dir / ".env.example"

    if env_path.exists():
        try:
            existing_lines = env_path.read_text(encoding="utf-8").splitlines()
            expected_url = f"postgresql+asyncpg://postgres:{db_password}@127.0.0.1:{db_port}/prashant_academy"
            updated_lines = []
            changed = False
            saw_port = False
            saw_url = False
            for line in existing_lines:
                if line.startswith("POSTGRES_PORT="):
                    saw_port = True
                    target_line = f"POSTGRES_PORT={db_port}"
                    if line != target_line:
                        changed = True
                    updated_lines.append(target_line)
                elif line.startswith("DATABASE_URL="):
                    saw_url = True
                    if seal_credentials:
                        changed = True
                        continue
                    if line != f"DATABASE_URL={expected_url}":
                        changed = True
                    updated_lines.append(f"DATABASE_URL={expected_url}")
                elif seal_credentials and line.split("=", 1)[0].strip() in {
                    "POSTGRES_USER",
                    "POSTGRES_PASSWORD",
                    "ADMIN_DATABASE_URL",
                    "DB_APP_USER",
                    "DB_APP_PASSWORD",
                    "SECRET_KEY",
                }:
                    changed = True
                    continue
                else:
                    updated_lines.append(line)
            if not saw_port:
                updated_lines.append(f"POSTGRES_PORT={db_port}")
                changed = True
            if not saw_url and not seal_credentials:
                updated_lines.append(f"DATABASE_URL={expected_url}")
                changed = True
            if changed:
                env_path.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")
            if seal_credentials:
                scrub_env_secrets(env_path)
        except Exception:
            pass
        return env_path

    if seal_credentials:
        slug = "".join(c.lower() for c in institute_name if c.isalnum()) or "prathamone"
        lines = [
            "POSTGRES_DB=prashant_academy",
            f"POSTGRES_PORT={db_port}",
            f'INSTITUTE_NAME="{institute_name}"',
            f'INSTITUTE_SLUG="{slug}"',
        ]
        env_path.parent.mkdir(parents=True, exist_ok=True)
        env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        scrub_env_secrets(env_path)
        return env_path

    if not env_example.exists():
        secret_key = secrets.token_hex(32)
        db_url = f"postgresql+asyncpg://postgres:{db_password}@127.0.0.1:{db_port}/prashant_academy"
        content = (
            f"POSTGRES_USER=postgres\n"
            f"POSTGRES_PASSWORD={db_password}\n"
            f"POSTGRES_DB=prashant_academy\n"
            f"POSTGRES_PORT={db_port}\n"
            f"DATABASE_URL={db_url}\n"
            f"SECRET_KEY={secret_key}\n"
            f"ALGORITHM=HS256\n"
        )
    else:
        content = env_example.read_text(encoding="utf-8")
        secret_key = secrets.token_hex(32)
        db_url = f"postgresql+asyncpg://postgres:{db_password}@127.0.0.1:{db_port}/prashant_academy"
        lines = []
        for line in content.splitlines():
            if line.startswith("SECRET_KEY="):
                lines.append(f"SECRET_KEY={secret_key}")
            elif line.startswith("POSTGRES_PORT="):
                lines.append(f"POSTGRES_PORT={db_port}")
            elif line.startswith("POSTGRES_PASSWORD="):
                lines.append(f"POSTGRES_PASSWORD={db_password}")
            elif line.startswith("DATABASE_URL="):
                lines.append(f"DATABASE_URL={db_url}")
            else:
                lines.append(line)
        content = "\n".join(lines) + "\n"

    slug = "".join(c.lower() for c in institute_name if c.isalnum()) or "prathamone"
    if "INSTITUTE_NAME=" not in content:
        content += f'\nINSTITUTE_NAME="{institute_name}"\nINSTITUTE_SLUG="{slug}"\n'

    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(content, encoding="utf-8")
    return env_path


def _resolve_vault_or_env_db_url(
    data_root: Path,
    pg_port: int,
    env_vars: Optional[dict[str, str]] = None,
    prefer_admin: bool = False,
) -> str:
    """Resolve active DB connection URL from sealed vault.dpapi first, falling back to env_vars/defaults."""
    from app.core.vault_secrets import APP_DB_ROLE, unseal_secrets

    sealed = unseal_secrets(data_root)
    if sealed:
        user = "postgres" if prefer_admin else (sealed.get("DB_APP_USER") or APP_DB_ROLE)
        pw = sealed.get("POSTGRES_PASSWORD") if prefer_admin else (sealed.get("DB_APP_PASSWORD") or sealed.get("POSTGRES_PASSWORD"))
        db_name = sealed.get("POSTGRES_DB") or "prashant_academy"
        if user and pw:
            return f"postgresql+asyncpg://{user}:{pw}@127.0.0.1:{pg_port}/{db_name}"
        key = "ADMIN_DATABASE_URL" if prefer_admin else "DATABASE_URL"
        if sealed.get(key):
            return sealed[key]

    merged_env = env_vars or {}
    explicit = (merged_env.get("DATABASE_URL") or os.environ.get("DATABASE_URL") or "").strip()
    if explicit:
        return explicit
    db_pw = merged_env.get("POSTGRES_PASSWORD") or os.environ.get("POSTGRES_PASSWORD") or "postgres"
    return f"postgresql+asyncpg://postgres:{db_pw}@127.0.0.1:{pg_port}/prashant_academy"


def _write_scram_pg_hba(data_dir: Path) -> None:
    """Rewrite pg_hba.conf and postgresql.conf to enforce SCRAM-SHA-256 on loopback only."""
    pg_hba = data_dir / "pg_hba.conf"
    if pg_hba.parent.is_dir():
        pg_hba.write_text(
            "# PrathamOne EduOS Hardened Local Data Vault Access (SCRAM-SHA-256 Only)\n"
            "host    all             all             127.0.0.1/32            scram-sha-256\n"
            "host    all             all             ::1/128                 scram-sha-256\n",
            encoding="utf-8",
        )
    pg_conf = data_dir / "postgresql.conf"
    if pg_conf.is_file():
        conf_txt = pg_conf.read_text(encoding="utf-8", errors="ignore")
        additions = []
        if "password_encryption = 'scram-sha-256'" not in conf_txt:
            additions.append("password_encryption = 'scram-sha-256'")
        if "listen_addresses = '127.0.0.1'" not in conf_txt:
            additions.append("listen_addresses = '127.0.0.1'")
        if additions:
            pg_conf.write_text(conf_txt.rstrip() + "\n" + "\n".join(additions) + "\n", encoding="utf-8")


async def _apply_postgres_scram_and_roles(
    pg_port: int,
    legacy_pw: str,
    bundle: dict[str, str],
) -> bool:
    """Ensure SCRAM passwords, restricted prathamone_app role ownership, and verified login before sealing pg_hba."""
    import asyncpg

    pg_admin_pw = bundle["POSTGRES_PASSWORD"]
    app_user = bundle["DB_APP_USER"]
    app_pw = bundle["DB_APP_PASSWORD"]
    db_name = bundle.get("POSTGRES_DB") or "prashant_academy"

    candidates = []
    for cand in (pg_admin_pw, legacy_pw, "postgres", ""):
        if cand not in candidates:
            candidates.append(cand)

    conn = None
    for cand_pw in candidates:
        try:
            conn = await asyncpg.connect(
                user="postgres",
                password=cand_pw,
                host="127.0.0.1",
                port=pg_port,
                database="postgres",
                timeout=6.0,
            )
            break
        except Exception:
            conn = None
    if conn is None:
        return False

    try:
        esc_admin_pw = pg_admin_pw.replace("'", "''")
        esc_app_pw = app_pw.replace("'", "''")
        await conn.execute("SET password_encryption = 'scram-sha-256'")
        await conn.execute(f"ALTER USER postgres WITH PASSWORD '{esc_admin_pw}'")
        role_exists = await conn.fetchval("SELECT 1 FROM pg_roles WHERE rolname = $1", app_user)
        if role_exists:
            await conn.execute(
                f'ALTER ROLE "{app_user}" WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD \'{esc_app_pw}\''
            )
        else:
            await conn.execute(
                f'CREATE ROLE "{app_user}" WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD \'{esc_app_pw}\''
            )
        db_exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", db_name)
        if not db_exists:
            await conn.execute(f'CREATE DATABASE "{db_name}" OWNER "{app_user}" ENCODING "UTF8"')
        else:
            await conn.execute(f'ALTER DATABASE "{db_name}" OWNER TO "{app_user}"')
    finally:
        await conn.close()

    # Grant full schema/table/sequence ownership inside target DB cleanly without touching system catalogs
    db_conn = await asyncpg.connect(
        user="postgres",
        password=pg_admin_pw,
        host="127.0.0.1",
        port=pg_port,
        database=db_name,
        timeout=8.0,
    )
    try:
        await db_conn.execute(f'ALTER SCHEMA public OWNER TO "{app_user}"')
        await db_conn.execute(f'GRANT ALL ON SCHEMA public TO "{app_user}"')
        await db_conn.execute(f'GRANT ALL PRIVILEGES ON DATABASE "{db_name}" TO "{app_user}"')
        await db_conn.execute(f'GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO "{app_user}"')
        await db_conn.execute(f'GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO "{app_user}"')
        await db_conn.execute(f'ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO "{app_user}"')
        await db_conn.execute(f'ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO "{app_user}"')
        await db_conn.execute(
            f"""
            DO $$
            DECLARE r RECORD;
            BEGIN
                FOR r IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
                    EXECUTE format('ALTER TABLE public.%I OWNER TO "{app_user}"', r.tablename);
                END LOOP;
                FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname = 'public' LOOP
                    EXECUTE format('ALTER SEQUENCE public.%I OWNER TO "{app_user}"', r.sequencename);
                END LOOP;
            END $$;
            """
        )
    finally:
        await db_conn.close()

    # Verify the restricted runtime role can authenticate before enforcing SCRAM in pg_hba.conf
    verify_conn = await asyncpg.connect(
        user=app_user,
        password=app_pw,
        host="127.0.0.1",
        port=pg_port,
        database=db_name,
        timeout=6.0,
    )
    await verify_conn.close()
    return True


def _ensure_sealed_vault_and_harden_pg(
    effective_root: Path,
    data_dir: Path,
    pg_port: int,
    pg_ctl: Path,
    logs_dir: Path,
    institute_name: str = "",
) -> Optional[dict[str, str]]:
    """Seal DPAPI credentials, provision SCRAM roles, rewrite pg_hba.conf, and scrub plaintext .env."""
    from app.core.vault_secrets import (
        generate_db_credential_bundle,
        is_dpapi_supported,
        scrub_env_secrets,
        seal_secrets,
        unseal_secrets,
    )

    if not is_dpapi_supported():
        return None

    env_path = effective_root / ".env"
    env_vars = _load_env_file(env_path)
    legacy_pw = env_vars.get("POSTGRES_PASSWORD") or "postgres"
    existing_secret = env_vars.get("SECRET_KEY") or os.environ.get("SECRET_KEY") or ""

    bundle = unseal_secrets(effective_root)
    if bundle and bundle.get("POSTGRES_PASSWORD") and bundle.get("DB_APP_PASSWORD") and bundle.get("SECRET_KEY"):
        if bundle.get("POSTGRES_PORT") != str(pg_port):
            bundle = generate_db_credential_bundle(
                pg_port,
                admin_password=bundle["POSTGRES_PASSWORD"],
                app_password=bundle["DB_APP_PASSWORD"],
                secret_key=bundle["SECRET_KEY"],
                app_user=bundle.get("DB_APP_USER") or "prathamone_app",
            )
            seal_secrets(effective_root, bundle)
    else:
        bundle = generate_db_credential_bundle(
            pg_port,
            secret_key=existing_secret if len(existing_secret.strip()) >= 32 else None,
        )
        seal_secrets(effective_root, bundle)

    pg_hba = data_dir / "pg_hba.conf"
    if not pg_hba.is_file():
        needs_role_hardening = True
    else:
        hba_lines = [
            ln.strip()
            for ln in pg_hba.read_text(encoding="utf-8", errors="ignore").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
        needs_role_hardening = any("trust" in ln.lower().split() for ln in hba_lines) or not hba_lines
    # Ensure DB roles exist and SCRAM works before tightening pg_hba.conf
    if needs_role_hardening or not (effective_root / ".bootstrap_complete").is_file():
        try:
            ok = asyncio.run(_apply_postgres_scram_and_roles(pg_port, legacy_pw, bundle))
        except Exception as exc:
            _append_datastore_log(logs_dir, f"Skipped live DB role hardening (stub/offline): {exc}")
            ok = False
        if ok:
            _write_scram_pg_hba(data_dir)
            if pg_ctl.is_file() and (data_dir / "postmaster.pid").is_file():
                flags = 0x08000000 if sys.platform == "win32" else 0
                subprocess.run(
                    [str(pg_ctl), "reload", "-D", str(data_dir)],
                    cwd=str(pg_ctl.parent),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=flags,
                    timeout=10,
                )
            _append_datastore_log(
                logs_dir,
                f"PostgreSQL hardened to scram-sha-256 with sealed DPAPI vault and restricted role {bundle['DB_APP_USER']}.",
            )

    if env_path.is_file():
        scrub_env_secrets(env_path)
    elif institute_name:
        _ensure_env_file(effective_root, pg_port, "", institute_name=institute_name, data_root=effective_root, seal_credentials=True)
    return bundle


async def _ensure_database_exists(db_url: str):
    import asyncpg

    clean_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
    parsed = urlparse(clean_url)
    target_db = parsed.path.lstrip("/") or "prashant_academy"
    user = parsed.username or "postgres"
    password = parsed.password or ""
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 5432

    conn = None
    try:
        conn = await asyncpg.connect(user=user, password=password, host=host, port=port, database="postgres", timeout=10.0)
        exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", target_db)
        if not exists:
            await conn.execute(f'CREATE DATABASE "{target_db}" OWNER "{user}" ENCODING "UTF8"')
    finally:
        if conn:
            await conn.close()


async def _save_license_credentials(db_url: str, serial_number: str, activation_key: str):
    if not serial_number and not activation_key:
        return
    import asyncpg

    clean_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
    conn = None
    try:
        conn = await asyncpg.connect(clean_url)
        row = await conn.fetchrow("SELECT id FROM institutions ORDER BY id ASC LIMIT 1")
        inst_id = row["id"] if row else 1
        if serial_number:
            await conn.execute(
                """
                INSERT INTO institution_settings (institution_id, category, key, value, data_type, is_secret, is_public, description, created_at, updated_at)
                VALUES ($1, 'licensing', 'license.serial_number', $2, 'string', false, false, 'Serial number captured during setup', NOW(), NOW())
                ON CONFLICT (institution_id, key) DO UPDATE SET value = EXCLUDED.value, updated_at = NOW()
                """,
                inst_id,
                serial_number,
            )
        if activation_key:
            await conn.execute(
                """
                INSERT INTO institution_settings (institution_id, category, key, value, data_type, is_secret, is_public, description, created_at, updated_at)
                VALUES ($1, 'licensing', 'license.activation_identifier', $2, 'string', false, false, 'Activation key captured during setup', NOW(), NOW())
                ON CONFLICT (institution_id, key) DO UPDATE SET value = EXCLUDED.value, updated_at = NOW()
                """,
                inst_id,
                activation_key,
            )
    except Exception as exc:
        print(f"[BOOTSTRAP WARN] Failed to store license keys: {exc}")
    finally:
        if conn:
            await conn.close()


def _run_inprocess_bootstrap(root_dir: Path, backend_dir: Path, pg_port: int, data_root: Optional[Path] = None):
    """Execute zero-touch DB creation, Alembic migrations, master seeding, and PKI verification."""
    effective_root = data_root or root_dir
    cfg_file = effective_root / "setup_config.json"
    if not cfg_file.exists():
        cfg_file = root_dir / "setup_config.json"
    setup_config = {}
    if cfg_file.exists():
        try:
            setup_config = json.loads(cfg_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    has_setup_wizard_config = bool(setup_config)
    explicit_admin_pw = (
        setup_config.get("bootstrap_admin_secret")
        or setup_config.get("admin_password")
    )
    raw_inst_name = str(setup_config.get("institute_name") or "").strip()
    institute_name = (
        raw_inst_name
        if raw_inst_name and raw_inst_name != "Prashant Academy Coaching Institute"
        else "Your Academy Name"
    )
    branch_name = str(setup_config.get("branch_name", "Main Campus")).strip() or "Main Campus"
    address = str(setup_config.get("address", "Campus Address, Education Hub")).strip() or "Campus Address, Education Hub"
    phone = str(setup_config.get("phone", "+91-8779-123-007")).strip() or "+91-8779-123-007"
    boards = setup_config.get("boards") or "MSBSHSE,CBSE,ICSE,GSEB,COMPETITIVE"
    mediums = setup_config.get("mediums") or "English,Semi-English,Hindi,Marathi,Gujarati"

    logo_url = "/media/logo/prathamone-symbol-icon.svg"
    raw_logo_path = str(setup_config.get("logo_path", "")).strip()
    if raw_logo_path and Path(raw_logo_path).is_file():
        try:
            logo_ext = Path(raw_logo_path).suffix or ".png"
            dest_name = f"custom-academy-logo{logo_ext}"
            for sub in ("frontend/dist/media/logo", "backend/media/logo"):
                dest_dir = root_dir / sub
                if _is_dir_writable(dest_dir):
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(raw_logo_path, dest_dir / dest_name)
            logo_url = f"/media/logo/{dest_name}"
        except Exception:
            pass

    from app.core.vault_secrets import unseal_secrets

    env_path = effective_root / ".env"
    env_vars = _load_env_file(env_path)
    if not env_vars and not env_path.exists():
        env_vars = _load_env_file(root_dir / ".env")
    sealed_vault = unseal_secrets(effective_root)
    db_password = env_vars.get("POSTGRES_PASSWORD") or sealed_vault.get("POSTGRES_PASSWORD") or "postgres"
    _ensure_env_file(
        root_dir,
        pg_port,
        db_password,
        institute_name,
        data_root=effective_root,
        seal_credentials=bool(sealed_vault),
    )
    env_vars = _load_env_file(env_path)
    os.environ["PRATHAM_ENV_FILE"] = str(env_path)
    os.environ.update(env_vars)
    if sealed_vault.get("SECRET_KEY"):
        os.environ["SECRET_KEY"] = sealed_vault["SECRET_KEY"]

    admin_db_url = _resolve_vault_or_env_db_url(effective_root, pg_port, env_vars, prefer_admin=True)
    db_url = _resolve_vault_or_env_db_url(effective_root, pg_port, env_vars, prefer_admin=False)
    os.environ["POSTGRES_PORT"] = str(pg_port)
    os.environ["DATABASE_URL"] = db_url
    if explicit_admin_pw:
        os.environ["INITIAL_ADMIN_PASSWORD"] = explicit_admin_pw
        os.environ["FORCE_ADMIN_PASSWORD_RESET"] = "1"
    else:
        os.environ.pop("INITIAL_ADMIN_PASSWORD", None)
        os.environ.pop("FORCE_ADMIN_PASSWORD_RESET", None)

    if has_setup_wizard_config:
        os.environ["FORCE_INSTITUTE_PROFILE_RESET"] = "1"
    else:
        os.environ.pop("FORCE_INSTITUTE_PROFILE_RESET", None)

    os.environ["INSTITUTE_NAME"] = institute_name
    os.environ["INSTITUTE_BRANCH"] = branch_name
    os.environ["INSTITUTE_ADDRESS"] = address
    os.environ["INSTITUTE_PHONE"] = phone
    os.environ["INSTITUTE_LOGO_URL"] = logo_url
    os.environ["SEED_BOARDS"] = boards
    os.environ["SEED_MEDIUMS"] = mediums

    asyncio.run(_ensure_database_exists(admin_db_url))

    alembic_ini = backend_dir / "alembic.ini"
    if alembic_ini.exists():
        from alembic import command
        from alembic.config import Config

        alembic_cfg = Config(str(alembic_ini))
        alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        alembic_cfg.attributes["database_url"] = db_url
        try:
            command.upgrade(alembic_cfg, "head")
        except Exception:
            logging.getLogger("alembic").exception("Alembic upgrade head failed during bootstrap")
            raise

    import seed
    try:
        asyncio.run(seed.seed(bootstrap_only=True))
    except Exception:
        logging.getLogger("app").exception("Database bootstrap seeding failed")
        raise

    serial_number = str(setup_config.get("serial_number", "")).strip()
    activation_key = str(setup_config.get("activation_key", "")).strip()
    asyncio.run(_save_license_credentials(db_url, serial_number, activation_key))

    slug = "".join(c.lower() for c in institute_name if c.isalnum())
    assets_dir = root_dir / "assets"
    if not (assets_dir / "prathamone_ssl_cert.pem").exists() and _is_dir_writable(assets_dir):
        generate_local_pki(assets_dir, extra_slugs=[slug] if slug else None)

    # Normal server boot MUST strictly validate DB/secret security without diagnostic bypass
    os.environ.pop("PRATHAM_CLI_DIAGNOSTIC", None)

    app_ver, build_num = _resolve_app_version_metadata()
    bootstrap_marker = effective_root / ".bootstrap_complete"
    try:
        bootstrap_marker.parent.mkdir(parents=True, exist_ok=True)
        bootstrap_marker.write_text(
            json.dumps(
                {
                    "version": app_ver,
                    "build_number": build_num,
                    "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    except Exception:
        pass

    for cand_cfg in {cfg_file, effective_root / "setup_config.json", root_dir / "setup_config.json"}:
        if cand_cfg.exists():
            try:
                cand_cfg.unlink()
            except Exception:
                pass


def _clean_stale_pid_file(data_dir: Path):
    pid_file = data_dir / "postmaster.pid"
    if not pid_file.exists():
        return
    try:
        lines = pid_file.read_text(encoding="utf-8").splitlines()
        if lines:
            pid = int(lines[0].strip())
            is_alive = False
            if sys.platform == "win32":
                h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
                if h:
                    ctypes.windll.kernel32.CloseHandle(h)
                    is_alive = True
            if not is_alive:
                pid_file.unlink(missing_ok=True)
    except Exception:
        try:
            pid_file.unlink(missing_ok=True)
        except Exception:
            pass


class _PgCtlProcessHandle:
    """Process-like handle for pg_ctl-managed PostgreSQL so shutdown hooks stop cleanly."""

    def __init__(self, data_dir: Path, pg_ctl: Path):
        self._data_dir = data_dir
        self._pg_ctl = pg_ctl
        self._stopped = False

    def poll(self) -> Optional[int]:
        if self._stopped or not (self._data_dir / "postmaster.pid").is_file():
            return 0
        return None

    def terminate(self) -> None:
        if self._stopped:
            return
        flags = 0x08000000 if sys.platform == "win32" else 0
        if self._pg_ctl.exists() and self._data_dir.exists():
            subprocess.run(
                [str(self._pg_ctl), "stop", "-w", "-t", "20", "-D", str(self._data_dir), "-m", "fast"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                timeout=25,
            )
        self._stopped = True


def _start_embedded_postgres(
    root_dir: Path,
    backend_dir: Path,
    data_root: Optional[Path] = None,
    run_bootstrap: bool = True,
) -> tuple[Optional[Any], int]:
    """Start bundled PrathamOne Data Vault if present in runtime/datastore (or legacy pgsql), returning (proc_handle, pg_port)."""
    effective_root = data_root or root_dir
    pgsql_dir = _resolve_datastore_dir(root_dir)
    data_dir = effective_root / "data"
    logs_dir = _resolve_logs_dir(root_dir, effective_root)
    pg_ctl = pgsql_dir / "bin" / "pg_ctl.exe"
    postgres_exe = pgsql_dir / "bin" / "postgres.exe"
    pg_isready = pgsql_dir / "bin" / "pg_isready.exe"
    initdb = pgsql_dir / "bin" / "initdb.exe"
    flags = 0x08000000 if sys.platform == "win32" else 0

    if not postgres_exe.exists():
        return None, int(os.getenv("POSTGRES_PORT", "5432"))

    _clean_stale_pid_file(data_dir)
    if not (data_dir / "PG_VERSION").exists() and (pg_ctl.exists() or initdb.exists()):
        from app.core.vault_secrets import (
            generate_db_credential_bundle,
            is_dpapi_supported,
            seal_secrets,
            unseal_secrets,
        )

        data_dir.mkdir(parents=True, exist_ok=True)
        _append_datastore_log(logs_dir, f"Initializing PostgreSQL cluster at {data_dir}")
        pwfile_path: Optional[Path] = None
        init_auth_args = "-U postgres -A trust --encoding=UTF8 --locale=C --no-instructions"
        if is_dpapi_supported():
            existing_env = _load_env_file(effective_root / ".env")
            pre_bundle = unseal_secrets(effective_root)
            if not pre_bundle or not pre_bundle.get("POSTGRES_PASSWORD"):
                raw_sec = existing_env.get("SECRET_KEY") or os.environ.get("SECRET_KEY") or ""
                pre_bundle = generate_db_credential_bundle(
                    5433,
                    secret_key=raw_sec if len(raw_sec.strip()) >= 32 else None,
                )
                seal_secrets(effective_root, pre_bundle)
            pwfile_path = effective_root / f".pg_init_pw_{os.getpid()}.tmp"
            pwfile_path.write_text(pre_bundle["POSTGRES_PASSWORD"] + "\n", encoding="utf-8")
            init_auth_args = f'-U postgres -A scram-sha-256 --pwfile="{pwfile_path}" --encoding=UTF8 --locale=C --no-instructions'

        pg_env = os.environ.copy()
        extra_bins = [
            str(pgsql_dir / "bin"),
            str(root_dir / "backend"),
            str(root_dir / "backend" / "_internal"),
        ]
        existing_path = pg_env.get("PATH", "")
        pg_env["PATH"] = os.pathsep.join([p for p in extra_bins if p] + ([existing_path] if existing_path else []))

        try:
            if pg_ctl.exists():
                # pg_ctl drops elevated Windows Admin tokens automatically before invoking initdb/postgres.
                init_res = subprocess.run(
                    [str(pg_ctl), "init", "-D", str(data_dir), "-o", init_auth_args],
                    cwd=str(pg_ctl.parent),
                    env=pg_env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    creationflags=flags,
                )
            else:
                init_cmd = [str(initdb), "-D", str(data_dir), "-U", "postgres"]
                if pwfile_path is not None:
                    init_cmd.extend(["-A", "scram-sha-256", f"--pwfile={pwfile_path}"])
                else:
                    init_cmd.extend(["-A", "trust"])
                init_cmd.extend(["--encoding=UTF8", "--locale=C", "--no-instructions"])
                init_res = subprocess.run(
                    init_cmd,
                    env=pg_env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    creationflags=flags,
                )
            if init_res.returncode != 0:
                combined_out = "\n".join(part for part in (init_res.stdout, init_res.stderr) if part and part.strip()).strip()
                err_hex = f"0x{init_res.returncode & 0xFFFFFFFF:08X}" if init_res.returncode < 0 or init_res.returncode > 255 else str(init_res.returncode)
                _append_datastore_log(
                    logs_dir,
                    f"PostgreSQL cluster init failed (exit={err_hex}): {combined_out or 'no output captured'}",
                )
                raise RuntimeError(
                    f"PostgreSQL cluster init failed (exit={err_hex}) at {data_dir}: {combined_out or 'no output'}"
                )
        finally:
            if pwfile_path is not None:
                pwfile_path.unlink(missing_ok=True)
        if pwfile_path is not None:
            _write_scram_pg_hba(data_dir)

    own_pid_file = data_dir / "postmaster.pid"
    own_running_port = None
    if own_pid_file.exists():
        try:
            pid_lines = own_pid_file.read_text(encoding="utf-8", errors="ignore").splitlines()
            if len(pid_lines) >= 4 and pid_lines[3].strip().isdigit():
                cand_port = int(pid_lines[3].strip())
                if _is_port_in_use(cand_port):
                    own_running_port = cand_port
        except Exception:
            pass

    if own_running_port:
        pg_port = own_running_port
    else:
        pg_port = next((p for p in range(5432, 5450) if not _is_port_in_use(p)), 5433)
    if pg_port != 5432:
        conf_file = data_dir / "postgresql.conf"
        if conf_file.exists() and f"port = {pg_port}" not in conf_file.read_text(encoding="utf-8"):
            with open(conf_file, "a", encoding="utf-8") as f:
                f.write(f"\nport = {pg_port}\n")

    pg_proc: Optional[Any] = None
    if not _is_port_in_use(pg_port):
        data_dir.mkdir(parents=True, exist_ok=True)
        logs_dir.mkdir(parents=True, exist_ok=True)
        ds_log_path = logs_dir / "datastore.log"
        _rotate_file_if_oversized(ds_log_path)
        _append_datastore_log(logs_dir, f"Starting PrathamOne Data Vault on 127.0.0.1:{pg_port}")
        if pg_ctl.exists():
            # Use pg_ctl start -w with DEVNULL stdio so postgres.exe never keeps PIPE handles open on Windows.
            start_res = subprocess.run(
                [str(pg_ctl), "start", "-w", "-t", "90", "-D", str(data_dir), "-o", f"-p {pg_port}", "-l", str(ds_log_path)],
                cwd=str(pg_ctl.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
            if start_res.returncode != 0:
                detail = ds_log_path.read_text(encoding="utf-8", errors="ignore")[-800:].strip() if ds_log_path.is_file() else ""
                _append_datastore_log(logs_dir, f"pg_ctl start failed (exit {start_res.returncode}): {detail}")
                raise RuntimeError(f"Embedded PostgreSQL pg_ctl start failed (exit {start_res.returncode}): {detail}")
            pg_proc = _PgCtlProcessHandle(data_dir, pg_ctl)
        else:
            pg_log = open(str(ds_log_path), "a", encoding="utf-8")
            pg_proc = subprocess.Popen(
                [str(postgres_exe), "-D", str(data_dir), "-p", str(pg_port)],
                stdout=pg_log,
                stderr=pg_log,
                creationflags=flags,
            )
            for _ in range(90):
                if pg_isready.exists():
                    chk = subprocess.run(
                        [str(pg_isready), "-h", "127.0.0.1", "-p", str(pg_port), "-U", "postgres"],
                        capture_output=True,
                        creationflags=flags,
                    )
                    if chk.returncode == 0:
                        break
                elif _is_port_in_use(pg_port):
                    break
                time.sleep(0.5)

    _ensure_sealed_vault_and_harden_pg(effective_root, data_dir, pg_port, pg_ctl, logs_dir)

    if run_bootstrap:
        # Check if bootstrap/alembic stamp needs execution
        bootstrap_marker = data_dir / ".bootstrap_complete"
        alembic_dir = backend_dir / "alembic" / "versions"
        stamp_src = b"standalone"
        if alembic_dir.exists():
            stamp_src += "|".join(sorted(p.name for p in alembic_dir.iterdir())).encode("utf-8")
        current_stamp = hashlib.sha256(stamp_src).hexdigest()
        needs_bootstrap = (
            not (effective_root / ".env").exists()
            or (effective_root / "setup_config.json").exists()
            or (root_dir / "setup_config.json").exists()
            or not bootstrap_marker.exists()
            or bootstrap_marker.read_text(encoding="utf-8").strip() != current_stamp
        )
        if needs_bootstrap:
            _run_inprocess_bootstrap(root_dir, backend_dir, pg_port, data_root=effective_root)
            bootstrap_marker.write_text(current_stamp, encoding="utf-8")

    return pg_proc, pg_port


def _stop_postgres_graceful(root_dir: Path, pg_proc: Optional[Any], data_root: Optional[Path] = None):
    effective_root = data_root or root_dir
    logs_dir = _resolve_logs_dir(root_dir, effective_root)
    pg_ctl = _resolve_datastore_dir(root_dir) / "bin" / "pg_ctl.exe"
    data_dir = effective_root / "data"
    flags = 0x08000000 if sys.platform == "win32" else 0
    if pg_proc and pg_proc.poll() is None and pg_ctl.exists() and data_dir.exists():
        _append_datastore_log(logs_dir, f"Stopping PrathamOne Data Vault gracefully (data_dir={data_dir})")
        try:
            subprocess.run(
                [str(pg_ctl), "stop", "-w", "-t", "20", "-D", str(data_dir), "-m", "fast"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                timeout=25,
            )
            _append_datastore_log(logs_dir, "PrathamOne Data Vault stopped cleanly.")
        except Exception as exc:
            _append_datastore_log(logs_dir, f"Graceful pg_ctl stop fell back to terminate: {exc}")
            try:
                pg_proc.terminate()
            except Exception:
                pass


def _nuitka_dependency_hints():
    """Ensure Nuitka standalone includes dynamic runtime dependencies used by external app/ modules."""
    import aiohttp.client  # noqa
    import alembic  # noqa
    import alembic.config  # noqa
    import alembic.script  # noqa
    import asyncpg  # noqa
    import bcrypt  # noqa
    import click  # noqa
    import cryptography  # noqa
    import cryptography.exceptions  # noqa
    import cryptography.hazmat.primitives  # noqa
    import cryptography.hazmat.primitives.asymmetric.ed25519  # noqa
    import cryptography.hazmat.primitives.ciphers.aead  # noqa
    import dotenv  # noqa
    import email_validator  # noqa
    import fastapi  # noqa
    import fastapi.security  # noqa
    import greenlet  # noqa
    import h11  # noqa
    import httpx  # noqa
    import jinja2  # noqa
    import jwt  # noqa
    import jwt.exceptions  # noqa
    import limits  # noqa
    import limits.aio  # noqa
    import limits.storage  # noqa
    import multipart  # noqa
    import openpyxl  # noqa
    import openpyxl.styles  # noqa
    import openpyxl.utils  # noqa
    import passlib  # noqa
    import passlib.handlers.bcrypt  # noqa
    import PIL.Image  # noqa
    import psycopg2  # noqa
    import pydantic  # noqa
    import pydantic_core  # noqa
    import pydantic_settings  # noqa
    import python_multipart  # noqa
    import qrcode  # noqa
    import qrcode.image.svg  # noqa
    import slowapi  # noqa
    import slowapi.util  # noqa
    import sqlalchemy  # noqa
    import sqlalchemy.dialects.postgresql  # noqa
    import sqlalchemy.dialects.postgresql.asyncpg  # noqa
    import sqlalchemy.ext.asyncio  # noqa
    import sqlalchemy.orm  # noqa
    import sqlalchemy.pool  # noqa
    import sqlalchemy.sql.base  # noqa
    import starlette  # noqa
    import starlette.requests  # noqa
    import tzdata  # noqa
    import uvicorn  # noqa
    import uvicorn.lifespan.on  # noqa
    import uvicorn.loops.asyncio  # noqa
    import uvicorn.protocols.http.h11_impl  # noqa
    import uvicorn.protocols.websockets.websockets_impl  # noqa
    import websockets  # noqa
    import binascii  # noqa
    import calendar  # noqa
    import csv  # noqa
    import dataclasses  # noqa
    import decimal  # noqa
    import faulthandler  # noqa
    import functools  # noqa
    import gzip  # noqa
    import hmac  # noqa
    import html  # noqa
    import ipaddress  # noqa
    import logging.config  # noqa
    import logging.handlers  # noqa
    import math  # noqa
    import string  # noqa
    import struct  # noqa
    import tempfile  # noqa
    import urllib.error  # noqa
    import urllib.request  # noqa
    import uuid  # noqa
    import winreg  # noqa
    import zipfile  # noqa
    import zoneinfo  # noqa


def _prewarm_sqlalchemy_and_alembic() -> None:
    """Synchronously initialize SQLAlchemy & Alembic on the main thread before concurrent imports/health checks."""
    try:
        import sqlalchemy  # noqa: F401
        import sqlalchemy.orm  # noqa: F401
        import sqlalchemy.ext.asyncio  # noqa: F401
        import sqlalchemy.sql.base  # noqa: F401
        import alembic.config  # noqa: F401
        import alembic.script  # noqa: F401
    except Exception as exc:
        logging.getLogger("app").warning(
            "SQLAlchemy/Alembic main-thread prewarm warning (%s): %s",
            type(exc).__name__,
            exc,
        )


def _create_progressive_asgi_app(shutdown_callback=None):
    """Bind /health, /openapi.json, and SPA static assets immediately while loading full routers in background."""
    import threading
    from fastapi import FastAPI, Request
    from fastapi.responses import FileResponse, JSONResponse, Response
    from fastapi.staticfiles import StaticFiles

    _prewarm_sqlalchemy_and_alembic()

    bootstrap_app = FastAPI(
        title="PrathamOne EduOS — Coaching Institute Edition",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
    )

    @bootstrap_app.middleware("http")
    async def _bootstrap_ipc_guard(request: Request, call_next):
        desktop_token = os.getenv("PRATHAM_DESKTOP_TOKEN")
        path = request.url.path or ""

        async def _proceed():
            resp = await call_next(request)
            if path.startswith("/api/") or path == "/health" or path.startswith("/health/"):
                resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
                resp.headers["Pragma"] = "no-cache"
                resp.headers["Expires"] = "0"
            return resp

        if not desktop_token:
            return await _proceed()
        if path == "/health" or path.startswith("/health/"):
            return await _proceed()
        client_host = request.client.host if request.client else "127.0.0.1"
        is_loopback = False
        is_private_lan = False
        try:
            ip_obj = ipaddress.ip_address(client_host)
            is_loopback = ip_obj.is_loopback
            is_private_lan = ip_obj.is_private and not ip_obj.is_loopback
        except ValueError:
            is_loopback = client_host in ("127.0.0.1", "::1", "localhost")

        if is_loopback:
            token_hdr = request.headers.get("x-pratham-client-token")
            cookie_token = request.cookies.get("pratham_client_token")
            if not ((token_hdr == desktop_token) or (cookie_token == desktop_token)):
                return JSONResponse(
                    status_code=403,
                    content={
                        "detail": "Direct loopback access forbidden. Please launch PrathamOne EduOS via the native desktop application."
                    },
                )
            response = await _proceed()
            if token_hdr == desktop_token and cookie_token != desktop_token:
                response.set_cookie(
                    key="pratham_client_token",
                    value=desktop_token,
                    httponly=True,
                    samesite="lax",
                    path="/",
                    secure=(request.url.scheme == "https"),
                )
            return response

        allow_lan = os.getenv("PRATHAM_ALLOW_LAN_ACCESS", "true").lower() in ("true", "1", "yes")
        if is_private_lan and not allow_lan:
            return JSONResponse(
                status_code=403,
                content={"detail": "LAN network access is disabled by institute administrator."},
            )
        if not is_private_lan:
            return JSONResponse(
                status_code=403,
                content={"detail": "External untrusted network access forbidden."},
            )
        return await _proceed()

    static_dir = os.getenv(
        "STATIC_DIR",
        os.path.join(str(APP_ROOT), "frontend", "dist"),
    )

    @bootstrap_app.get("/")
    async def _bootstrap_root():
        index_file = os.path.join(static_dir, "index.html")
        if os.path.isdir(static_dir) and os.path.isfile(index_file):
            return FileResponse(index_file)
        return {"product": "PrathamOne EduOS", "status": "initializing"}

    @bootstrap_app.get("/health")
    async def _bootstrap_health():
        return _get_bootstrap_health_payload()

    if os.path.isdir(static_dir) and os.path.isfile(os.path.join(static_dir, "index.html")):
        assets_dir = os.path.join(static_dir, "assets")
        if os.path.isdir(assets_dir):
            bootstrap_app.mount("/assets", StaticFiles(directory=assets_dir), name="bootstrap_spa_assets")

        @bootstrap_app.get("/{full_path:path}", include_in_schema=False)
        async def _bootstrap_spa(full_path: str):
            if full_path == "api" or full_path.startswith("api/"):
                return JSONResponse(status_code=404, content={"detail": "API endpoint not found"})
            if full_path == "health":
                return _get_bootstrap_health_payload()
            static_root = Path(static_dir).resolve()
            candidate = (static_root / full_path).resolve()
            if candidate.is_relative_to(static_root) and candidate.is_file():
                return FileResponse(str(candidate))
            return FileResponse(os.path.join(static_dir, "index.html"))

    state = {
        "real_app": None,
        "ready_event": None,
        "error": None,
    }

    async def _finalize_real_app(loaded_app):
        try:
            await loaded_app.router.startup()
            state["real_app"] = loaded_app
        except Exception as exc:
            logging.getLogger("app").exception("FastAPI router startup failed")
            state["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            if state["ready_event"] is not None:
                state["ready_event"].set()

    def _background_import(loop: asyncio.AbstractEventLoop):
        try:
            from app.main import app as loaded_app
            loop.call_soon_threadsafe(lambda: asyncio.create_task(_finalize_real_app(loaded_app)))
        except Exception as exc:
            logging.getLogger("app").exception("Failed to import app.main in background loader")
            state["error"] = f"{type(exc).__name__}: {exc}"
            if state["ready_event"] is not None:
                loop.call_soon_threadsafe(state["ready_event"].set)

    async def _wait_for_real_app():
        ev = state["ready_event"]
        if ev is not None and not ev.is_set():
            await asyncio.wait_for(ev.wait(), timeout=120.0)

    async def progressive_asgi(scope, receive, send):
        real_app = state["real_app"]
        scope_type = scope.get("type")

        if scope_type == "lifespan":
            while True:
                message = await receive()
                msg_type = message.get("type")
                if msg_type == "lifespan.startup":
                    _prewarm_sqlalchemy_and_alembic()
                    state["ready_event"] = asyncio.Event()
                    loop = asyncio.get_running_loop()
                    threading.Thread(
                        target=_background_import,
                        args=(loop,),
                        name="prathamone-router-loader",
                        daemon=True,
                    ).start()
                    await send({"type": "lifespan.startup.complete"})
                elif msg_type == "lifespan.shutdown":
                    loaded = state["real_app"]
                    if loaded is not None:
                        try:
                            await loaded.router.shutdown()
                        except Exception:
                            pass
                        try:
                            from app.core.database import engine
                            await engine.dispose()
                        except Exception:
                            pass
                    await send({"type": "lifespan.shutdown.complete"})
                    return
            return

        path = scope.get("path", "")
        if path == "/_desktop/shutdown" and scope.get("method") == "POST" and shutdown_callback is not None:
            desktop_token = os.getenv("PRATHAM_DESKTOP_TOKEN")
            client_host = (scope.get("client") or ("127.0.0.1", 0))[0]
            try:
                is_loopback = ipaddress.ip_address(client_host).is_loopback
            except ValueError:
                is_loopback = client_host in ("127.0.0.1", "::1", "localhost")
            hdrs = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers", [])}
            token_ok = bool(desktop_token) and hdrs.get("x-pratham-client-token") == desktop_token
            if is_loopback and token_ok:
                shutdown_callback()
                resp = JSONResponse(status_code=200, content={"status": "shutting_down"})
            else:
                resp = JSONResponse(status_code=403, content={"detail": "Forbidden"})
            await resp(scope, receive, send)
            return

        if real_app is not None:
            try:
                await real_app(scope, receive, send)
            except Exception:
                logging.getLogger("app").exception(
                    "Unhandled ASGI exception on %s %s",
                    scope.get("method", "WS"),
                    scope.get("path", ""),
                )
                raise
            return

        if scope_type == "websocket":
            await _wait_for_real_app()
            if state["real_app"] is not None:
                await state["real_app"](scope, receive, send)
            return

        path = scope.get("path", "")
        if path.startswith("/api/"):
            await _wait_for_real_app()
            if state["real_app"] is not None:
                await state["real_app"](scope, receive, send)
                return
            err_resp = JSONResponse(
                status_code=503,
                content={"detail": f"Backend initializing or unavailable: {state['error'] or 'timeout'}"},
            )
            await err_resp(scope, receive, send)
            return

        await bootstrap_app(scope, receive, send)

    return progressive_asgi


# Populated inside clean_src during ADR-009 Gate 2 release builds
_EXPECTED_PYD_MANIFEST: Optional[dict[str, str]] = None


def _preload_data_root_env(app_root: Path, data_root: Path) -> tuple[Optional[Path], dict[str, str]]:
    """Load <data_root>/.env plus unsealed DPAPI secrets into an in-memory config map."""
    from app.core.vault_secrets import unseal_secrets

    env_path = data_root / ".env"
    if not env_path.is_file() and (app_root / ".env").is_file():
        env_path = app_root / ".env"
    env_vars = _load_env_file(env_path)
    sealed = unseal_secrets(data_root)
    if sealed:
        merged = dict(env_vars)
        merged.update(sealed)
        env_vars = merged
    if env_path.is_file():
        os.environ.setdefault("PRATHAM_ENV_FILE", str(env_path))
        for k, v in env_vars.items():
            os.environ.setdefault(k, v)
    elif sealed:
        for k, v in sealed.items():
            os.environ.setdefault(k, v)
    if len(os.environ.get("SECRET_KEY", "").strip()) < 32:
        os.environ["SECRET_KEY"] = secrets.token_hex(32)
    return (env_path if env_path.is_file() else None), env_vars


_BOOTSTRAP_HEALTH_CACHE: dict[str, dict] = {}


def _get_bootstrap_health_payload(backend_dir: Optional[Path] = None) -> dict:
    """Return cached progressive-boot health payload synchronized with active VERSION and Alembic head."""
    try:
        resolved_dir = backend_dir or BACKEND_DIR
        cache_key = str(resolved_dir)
        cached = _BOOTSTRAP_HEALTH_CACHE.get(cache_key)
        if cached is not None:
            return dict(cached)
        try:
            app_version, build_number = _resolve_app_version_metadata()
        except Exception:
            app_version, build_number = "unknown", "unknown"
        heads, _, _ = _get_alembic_script_info(resolved_dir)
        alembic_ini_exists = (resolved_dir / "alembic.ini").exists()
        if alembic_ini_exists and not heads:
            return {
                "status": "warming_up",
                "product": "PrathamOne EduOS",
                "version": app_version,
                "build_number": build_number,
                "alembic_head": "unknown",
            }
        payload = {
            "status": "healthy",
            "product": "PrathamOne EduOS",
            "version": app_version,
            "build_number": build_number,
            "alembic_head": heads[0] if heads else "unknown",
        }
        _BOOTSTRAP_HEALTH_CACHE[cache_key] = payload
        return dict(payload)
    except Exception as exc:
        logging.getLogger("app").warning(
            "Bootstrap health payload fallback triggered due to %s: %s",
            type(exc).__name__,
            exc,
        )
        return {
            "status": "warming_up",
            "product": "PrathamOne EduOS",
            "version": "unknown",
            "build_number": "unknown",
            "alembic_head": "unknown",
        }


def _resolve_app_version_metadata() -> tuple[str, str]:
    """Return (VERSION, BUILD_NUMBER) without exposing secrets or failing when .env has not initialized."""
    for manifest_file in (BACKEND_DIR / "app" / "release_manifest.json", BACKEND_DIR / "release_manifest.json"):
        if manifest_file.is_file():
            try:
                manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
                ver = str(manifest.get("version") or "").strip()
                bld = str(manifest.get("build_number") or "").strip()
                if ver:
                    return ver, bld or ver
            except Exception:
                pass

    was_config_loaded = "app.core.config" in sys.modules
    had_db_url = "DATABASE_URL" in os.environ
    had_secret = "SECRET_KEY" in os.environ
    if not had_db_url:
        os.environ["DATABASE_URL"] = "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/prashant_academy"
    if not had_secret:
        os.environ["SECRET_KEY"] = "metadata_probe_secret_key_for_version_inspection_only_1234567890ab"
    try:
        from app.core.config import Settings

        cfg = Settings()
        return str(cfg.VERSION), str(cfg.BUILD_NUMBER)
    except Exception:
        return "1.194.1", "unknown"
    finally:
        if not was_config_loaded:
            sys.modules.pop("app.core.config", None)
        if not had_db_url:
            os.environ.pop("DATABASE_URL", None)
        if not had_secret:
            os.environ.pop("SECRET_KEY", None)


def _append_upgrade_audit_event(data_root: Path, event: dict, logs_dir: Optional[Path] = None) -> Path:
    """Append structured, secret-scrubbed audit records to upgrade_audit.jsonl and integrity_audit.jsonl."""
    audit_path = data_root / "logs" / "upgrade_audit.jsonl"
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    _rotate_file_if_oversized(audit_path)
    scrubbed_event = _scrub_nested(dict(event))
    record = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "actor": scrubbed_event.get("actor", "system"),
        "operation": scrubbed_event.get("operation", "unknown"),
        "app_version": scrubbed_event.get("app_version"),
        "build_number": scrubbed_event.get("build_number"),
        "data_root": str(data_root),
        "schema_before": scrubbed_event.get("schema_before", []),
        "schema_after": scrubbed_event.get("schema_after", []),
        "pending_migrations": scrubbed_event.get("pending_migrations", []),
        "backup_path": scrubbed_event.get("backup_path"),
        "recommendation": scrubbed_event.get("recommendation"),
        "outcome": scrubbed_event.get("outcome", "unknown"),
        "reason": scrubbed_event.get("reason", ""),
    }
    with open(audit_path, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(record, ensure_ascii=False) + "\n")
    target_logs_dir = logs_dir or _resolve_logs_dir(APP_ROOT, data_root)
    if target_logs_dir.resolve() != audit_path.parent.resolve():
        _append_integrity_audit_event(target_logs_dir, record)
    else:
        _append_integrity_audit_event(audit_path.parent, record)
    return audit_path


async def _inspect_database_state(db_url: str, all_known_revs: set[str]) -> dict:
    """Inspect existing PostgreSQL database schema version, domain record counts, and license metadata safely."""
    import asyncpg

    clean_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
    conn = await asyncpg.connect(clean_url, timeout=8.0)
    try:
        pg_version = await conn.fetchval("SHOW server_version")
        has_alembic = bool(await conn.fetchval("SELECT to_regclass('public.alembic_version') IS NOT NULL"))
        current_revs: list[str] = []
        if has_alembic:
            rows = await conn.fetch("SELECT version_num FROM alembic_version")
            current_revs = [str(r["version_num"]) for r in rows if r["version_num"]]

        has_institutions = bool(await conn.fetchval("SELECT to_regclass('public.institutions') IS NOT NULL"))
        has_students = bool(await conn.fetchval("SELECT to_regclass('public.students') IS NOT NULL"))
        has_settings = bool(await conn.fetchval("SELECT to_regclass('public.institution_settings') IS NOT NULL"))

        inst_count = int(await conn.fetchval("SELECT COUNT(*) FROM institutions") or 0) if has_institutions else 0
        student_count = int(await conn.fetchval("SELECT COUNT(*) FROM students") or 0) if has_students else 0

        license_meta = {
            "has_artifact": False,
            "serial_number": None,
            "installation_id": None,
            "tier": None,
            "status": None,
        }
        if has_settings:
            lic_rows = await conn.fetch(
                """
                SELECT key, value
                FROM institution_settings
                WHERE key IN (
                    'license.artifact',
                    'license.serial_number',
                    'license.installation_id',
                    'license.tier',
                    'license.status'
                )
                ORDER BY institution_id ASC
                """
            )
            for row in lic_rows:
                k = str(row["key"])
                v = row["value"]
                if k == "license.artifact" and v:
                    license_meta["has_artifact"] = True
                elif k == "license.serial_number" and v and not license_meta["serial_number"]:
                    license_meta["serial_number"] = str(v)
                elif k == "license.installation_id" and v and not license_meta["installation_id"]:
                    license_meta["installation_id"] = str(v)
                elif k == "license.tier" and v and not license_meta["tier"]:
                    license_meta["tier"] = str(v)
                elif k == "license.status" and v and not license_meta["status"]:
                    license_meta["status"] = str(v)

        unknown_revs = [r for r in current_revs if r not in all_known_revs]
        return {
            "reachable": True,
            "postgres_version": str(pg_version or ""),
            "has_alembic_version": has_alembic,
            "current_revisions": current_revs,
            "unknown_revisions": unknown_revs,
            "has_institutions_table": has_institutions,
            "institutions_count": inst_count,
            "students_count": student_count,
            "license": license_meta,
        }
    finally:
        await conn.close()


def _get_alembic_script_info(backend_dir: Path) -> tuple[list[str], set[str], list[str]]:
    """Return (heads, all_revision_ids, ordered_revisions_base_to_head) from local Alembic scripts."""
    try:
        alembic_ini = backend_dir / "alembic.ini"
        if not alembic_ini.exists():
            return [], set(), []
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        alembic_cfg = Config(str(alembic_ini))
        alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        script = ScriptDirectory.from_config(alembic_cfg)
        heads = list(script.get_heads())
        ordered_desc = [rev.revision for rev in script.walk_revisions()]
        ordered_asc = list(reversed(ordered_desc))
        return heads, set(ordered_asc), ordered_asc
    except Exception as exc:
        logging.getLogger("app").warning(
            "Fallback empty Alembic script info during bootstrap/inspection (%s): %s",
            type(exc).__name__,
            exc,
        )
        return [], set(), []


def _compute_pending_revisions(current_revs: list[str], heads: list[str], ordered_asc: list[str]) -> list[str]:
    """Compute ordered revision IDs still needed to reach Alembic head(s)."""
    if not heads:
        return []
    if set(current_revs) == set(heads):
        return []
    if not current_revs:
        return list(ordered_asc)
    try:
        max_idx = max(ordered_asc.index(rev) for rev in current_revs if rev in ordered_asc)
        return ordered_asc[max_idx + 1 :]
    except ValueError:
        return []


def run_integrity_check(
    app_root: Path,
    backend_dir: Path,
    data_root: Path,
    json_out: Optional[Path] = None,
    db_url_override: Optional[str] = None,
    start_pg_if_stopped: bool = True,
    actor: str = "cli",
    operation: str = "integrity_check",
) -> tuple[int, dict]:
    """Run unified multi-layer System Integrity & Recovery diagnostics across code, UI, datastore, locks, schema, and ledger parity."""
    _env_path, env_vars = _preload_data_root_env(app_root, data_root)
    os.environ["PRATHAM_APP_ROOT"] = str(app_root)
    os.environ["PRATHAM_DATA_ROOT"] = str(data_root)
    os.environ["PRATHAM_CLI_DIAGNOSTIC"] = "1"
    app_version, build_number = _resolve_app_version_metadata()

    from app.services.system_integrity_service import SystemIntegrityService

    data_dir = data_root / "data"
    has_pg_cluster = (data_dir / "PG_VERSION").is_file()
    probe_port = int(os.environ.get("POSTGRES_PORT") or env_vars.get("POSTGRES_PORT") or "5433")
    db_url = (db_url_override or "").strip()
    if not db_url and (env_vars.get("DATABASE_URL") or env_vars.get("POSTGRES_PORT") or env_vars.get("DB_APP_PASSWORD")):
        db_url = _resolve_vault_or_env_db_url(data_root, probe_port, env_vars)
    started_pg_proc = None
    pg_start_error = None
    if start_pg_if_stopped and has_pg_cluster and not db_url_override:
        locks_preview = SystemIntegrityService.inspect_locks_and_ports(
            app_root,
            data_root,
            probe_port,
            int(os.environ.get("PORT") or 2026),
        )
        if not locks_preview.get("stale_lock") and not _is_port_in_use(probe_port):
            try:
                started_pg_proc, probe_port = _start_embedded_postgres(
                    app_root,
                    backend_dir,
                    data_root=data_root,
                    run_bootstrap=False,
                )
                db_url = _resolve_vault_or_env_db_url(data_root, probe_port, env_vars)
                os.environ["POSTGRES_PORT"] = str(probe_port)
            except Exception as exc:
                pg_start_error = str(exc)

    if db_url:
        os.environ["DATABASE_URL"] = db_url

    try:
        exit_code, report = asyncio.run(
            SystemIntegrityService.diagnose_all(
                app_root=app_root,
                backend_dir=backend_dir,
                data_root=data_root,
                db_url_override=db_url or None,
                pg_port_override=probe_port,
            )
        )
        if pg_start_error and not report.get("db_reachable"):
            report["reason"] = f"Local Data Vault failed to start cleanly: {pg_start_error}"
            report["conflicts"].insert(
                0,
                {
                    "code": "VAULT_START_FAILED",
                    "severity": "critical",
                    "title": "Data Vault Startup Failed",
                    "summary": report["reason"],
                    "technical_detail": pg_start_error,
                    "recommended_mode": "cleanup_locks" if report.get("locks", {}).get("pid_file_present") else "restore_edu",
                    "action_label": "Clear Stale Vault Locks" if report.get("locks", {}).get("pid_file_present") else "Restore .edu v3 Backup",
                },
            )
    finally:
        if started_pg_proc is not None:
            _stop_postgres_graceful(app_root, started_pg_proc, data_root)

    if _is_dir_writable(data_root):
        try:
            _append_upgrade_audit_event(
                data_root,
                {
                    "actor": actor,
                    "operation": operation,
                    "app_version": app_version,
                    "build_number": build_number,
                    "schema_before": report.get("schema_current", []),
                    "schema_after": report.get("schema_current", []),
                    "pending_migrations": report.get("pending_migrations", []),
                    "recommendation": report.get("recommendation"),
                    "outcome": "ok" if exit_code == 0 else "blocked",
                    "reason": report.get("reason"),
                },
            )
        except Exception:
            pass

    if json_out is not None:
        json_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    return exit_code, report


def run_preflight_check(
    app_root: Path,
    backend_dir: Path,
    data_root: Path,
    json_out: Optional[Path] = None,
    db_url_override: Optional[str] = None,
    start_pg_if_stopped: bool = False,
    actor: str = "cli",
) -> tuple[int, dict]:
    """Inspect existing installation, Data Vault cluster, schema state, disk space, and license parity via SSOT Integrity Service."""
    return run_integrity_check(
        app_root=app_root,
        backend_dir=backend_dir,
        data_root=data_root,
        json_out=json_out,
        db_url_override=db_url_override,
        start_pg_if_stopped=start_pg_if_stopped,
        actor=actor,
        operation="preflight_check",
    )


def run_repair(
    app_root: Path,
    backend_dir: Path,
    data_root: Path,
    mode: str,
    json_out: Optional[Path] = None,
    db_url_override: Optional[str] = None,
    actor: str = "cli",
) -> tuple[int, dict]:
    """Execute idempotent System Integrity & Recovery repair mode with automatic pre-repair snapshot."""
    _env_path, env_vars = _preload_data_root_env(app_root, data_root)
    os.environ["PRATHAM_APP_ROOT"] = str(app_root)
    os.environ["PRATHAM_DATA_ROOT"] = str(data_root)
    os.environ["PRATHAM_CLI_DIAGNOSTIC"] = "1"
    app_version, build_number = _resolve_app_version_metadata()

    from app.services.system_integrity_service import SystemIntegrityService

    clean_mode = (mode or "").strip().lower()
    has_pg_cluster = (data_root / "data" / "PG_VERSION").is_file()
    probe_port = int(os.environ.get("POSTGRES_PORT") or env_vars.get("POSTGRES_PORT") or "5433")
    db_url = (db_url_override or "").strip()
    if not db_url and (env_vars.get("DATABASE_URL") or env_vars.get("POSTGRES_PORT") or env_vars.get("DB_APP_PASSWORD")):
        db_url = _resolve_vault_or_env_db_url(data_root, probe_port, env_vars)

    started_pg_proc = None
    try:
        if (
            clean_mode != "cleanup_locks"
            and has_pg_cluster
            and not db_url_override
            and (_resolve_datastore_dir(app_root) / "bin" / "postgres.exe").is_file()
        ):
            if not _is_port_in_use(probe_port):
                started_pg_proc, probe_port = _start_embedded_postgres(
                    app_root,
                    backend_dir,
                    data_root=data_root,
                    run_bootstrap=False,
                )
                db_url = _resolve_vault_or_env_db_url(data_root, probe_port, env_vars)
                os.environ["POSTGRES_PORT"] = str(probe_port)

        if db_url:
            os.environ["DATABASE_URL"] = db_url

        result = asyncio.run(
            SystemIntegrityService.repair(
                clean_mode,
                app_root=app_root,
                backend_dir=backend_dir,
                data_root=data_root,
                db_url_override=db_url or None,
                actor=actor,
            )
        )
        if _is_dir_writable(data_root):
            _append_upgrade_audit_event(
                data_root,
                {
                    "actor": actor,
                    "operation": f"repair_{clean_mode}",
                    "app_version": app_version,
                    "build_number": build_number,
                    "outcome": "success",
                    "reason": f"Completed repair mode '{clean_mode}'.",
                    "backup_path": (result.get("pre_repair_backup") or {}).get("filename"),
                },
            )
        if json_out is not None:
            json_out.parent.mkdir(parents=True, exist_ok=True)
            json_out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        return 0, result
    except Exception as exc:
        logging.getLogger("app").exception("System integrity repair '%s' failed", mode)
        err_payload = {"outcome": "failed", "mode": clean_mode, "error": str(exc)}
        if json_out is not None:
            json_out.parent.mkdir(parents=True, exist_ok=True)
            json_out.write_text(json.dumps(err_payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return 1, err_payload
    finally:
        if started_pg_proc is not None:
            _stop_postgres_graceful(app_root, started_pg_proc, data_root)


def run_migrate_only(
    app_root: Path,
    backend_dir: Path,
    data_root: Path,
    backup_path: Optional[str] = None,
    actor: str = "installer",
    db_url_override: Optional[str] = None,
    start_pg: bool = True,
) -> tuple[int, dict]:
    """Execute Alembic migrations forward to head, verify resulting revision, and record an audit trail."""
    _env_path, env_vars = _preload_data_root_env(app_root, data_root)
    app_version, build_number = _resolve_app_version_metadata()
    heads, all_known_revs, ordered_asc = _get_alembic_script_info(backend_dir)

    started_pg_proc = None
    schema_before: list[str] = []
    schema_after: list[str] = []
    pending_revs: list[str] = []
    try:
        db_url = (db_url_override or os.environ.get("DATABASE_URL") or env_vars.get("DATABASE_URL") or "").strip()
        if start_pg and not db_url_override and (_resolve_datastore_dir(app_root) / "bin" / "postgres.exe").is_file():
            if not (data_root / "data" / "PG_VERSION").is_file():
                raise RuntimeError(
                    f"Existing data vault cluster not found at {data_root / 'data'}; aborting upgrade without re-initialization."
                )
            started_pg_proc, pg_port = _start_embedded_postgres(
                app_root,
                backend_dir,
                data_root=data_root,
                run_bootstrap=False,
            )
            db_url = _resolve_vault_or_env_db_url(data_root, pg_port, env_vars)
            os.environ["POSTGRES_PORT"] = str(pg_port)

        if not db_url:
            raise RuntimeError("No DATABASE_URL or embedded PostgreSQL configuration found for migration.")

        os.environ["DATABASE_URL"] = db_url
        before_state = asyncio.run(_inspect_database_state(db_url, all_known_revs))
        schema_before = before_state.get("current_revisions", [])
        pending_revs = _compute_pending_revisions(schema_before, heads, ordered_asc)

        alembic_ini = backend_dir / "alembic.ini"
        if not alembic_ini.is_file():
            raise RuntimeError(f"Missing Alembic configuration: {alembic_ini}")

        from alembic import command
        from alembic.config import Config

        alembic_cfg = Config(str(alembic_ini))
        alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        alembic_cfg.set_main_option("sqlalchemy.url", db_url.replace("%", "%%"))
        alembic_cfg.attributes["database_url"] = db_url
        command.upgrade(alembic_cfg, "head")

        after_state = asyncio.run(_inspect_database_state(db_url, all_known_revs))
        schema_after = after_state.get("current_revisions", [])
        if heads and set(schema_after) != set(heads):
            raise RuntimeError(
                f"Post-migration schema verification failed: expected head {heads}, got {schema_after}."
            )

        marker = data_root / ".bootstrap_complete"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(
            json.dumps(
                {
                    "version": app_version,
                    "build_number": build_number,
                    "schema_revisions": schema_after,
                    "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        result = {
            "outcome": "success",
            "app_version": app_version,
            "schema_before": schema_before,
            "schema_after": schema_after,
            "applied_migrations": pending_revs,
            "backup_path": backup_path,
        }
        _append_upgrade_audit_event(
            data_root,
            {
                **result,
                "actor": actor,
                "operation": "migrate_only",
                "build_number": build_number,
                "pending_migrations": pending_revs,
                "reason": "Verified forward Alembic migration to head.",
            },
        )
        try:
            from app.services.system_integrity_service import SystemIntegrityService

            asyncio.run(
                SystemIntegrityService.record_version_event(
                    event_type="MIGRATE",
                    status="SUCCESS",
                    actor=actor,
                    notes=f"Installer/CLI forward schema upgrade ({len(pending_revs)} migration step(s)).",
                    app_root=app_root,
                    backend_dir=backend_dir,
                    data_root=data_root,
                    db_url_override=db_url,
                    only_if_advanced=False,
                    schema_revision_override=schema_after[0] if schema_after else None,
                )
            )
        except Exception:
            pass
        return 0, result
    except Exception as exc:
        recovery_note = f"Restore from pre-upgrade backup: {backup_path}" if backup_path else "Review logs/upgrade_audit.jsonl and restore verified pre-upgrade pg_dump."
        reason = f"Migration failed without automatic downgrade ({exc}). {recovery_note}"
        _append_upgrade_audit_event(
            data_root,
            {
                "actor": actor,
                "operation": "migrate_only",
                "app_version": app_version,
                "build_number": build_number,
                "schema_before": schema_before,
                "schema_after": schema_after,
                "pending_migrations": pending_revs,
                "backup_path": backup_path,
                "outcome": "failed",
                "reason": reason,
            },
        )
        return 1, {"outcome": "failed", "reason": reason, "schema_before": schema_before}
    finally:
        if started_pg_proc is not None:
            _stop_postgres_graceful(app_root, started_pg_proc, data_root)


def run_cli_backup(
    app_root: Path,
    backend_dir: Path,
    data_root: Path,
    prune: bool = False,
) -> tuple[int, dict]:
    """Execute a headless verified Housekeeping backup (and optional GFS prune) for Windows Task Scheduler."""
    env_path = data_root / ".env"
    if not env_path.is_file() and (app_root / ".env").is_file():
        env_path = app_root / ".env"
    env_vars = _load_env_file(env_path)
    if env_path.is_file():
        os.environ["PRATHAM_ENV_FILE"] = str(env_path)
        for k, v in env_vars.items():
            os.environ.setdefault(k, v)

    started_pg_proc = None
    try:
        pg_port = int(env_vars.get("POSTGRES_PORT") or os.environ.get("POSTGRES_PORT") or "5432")
        if (_resolve_datastore_dir(app_root) / "bin" / "postgres.exe").is_file():
            own_pid = data_root / "data" / "postmaster.pid"
            already_up = False
            if own_pid.is_file():
                try:
                    lines = own_pid.read_text(encoding="utf-8", errors="ignore").splitlines()
                    if len(lines) >= 4 and lines[3].strip().isdigit():
                        cand_port = int(lines[3].strip())
                        if _is_port_in_use(cand_port):
                            pg_port = cand_port
                            already_up = True
                except Exception:
                    pass
            if not already_up:
                started_pg_proc, pg_port = _start_embedded_postgres(
                    app_root,
                    backend_dir,
                    data_root=data_root,
                    run_bootstrap=False,
                )
            os.environ["POSTGRES_PORT"] = str(pg_port)
            os.environ["DATABASE_URL"] = _resolve_vault_or_env_db_url(data_root, pg_port, env_vars)

        async def _exec_backup() -> dict:
            from sqlalchemy import select
            from app.core.database import AsyncSessionLocal, engine
            from app.models.user import User
            from app.services.housekeeping_service import HousekeepingService

            try:
                async with AsyncSessionLocal() as db:
                    actor_user = (
                        await db.execute(select(User).order_by(User.id.asc()).limit(1))
                    ).scalar_one_or_none()
                    if actor_user is None:
                        raise RuntimeError("No active database user found for scheduled backup audit.")
                    created = await HousekeepingService.create_backup(
                        db=db,
                        user=actor_user,
                        label="scheduled",
                        backup_format="edu",
                        notes="Automated OS scheduler backup",
                        mirror_dir=mirror,
                        institution_id=actor_user.institution_id or 1,
                    )
                    pruned = None
                    if prune:
                        pruned = await HousekeepingService.prune_backups(
                            db=db,
                            user=actor_user,
                            retain_daily=int(policy.get("retain_daily", 7) or 7),
                            retain_weekly=int(policy.get("retain_weekly", 4) or 4),
                            retain_monthly=int(policy.get("retain_monthly", 6) or 6),
                        )
                    return {"outcome": "success", "backup": created, "pruned": pruned}
            finally:
                await engine.dispose()

        result = asyncio.run(_exec_backup())
        return 0, result
    except Exception as exc:
        logging.getLogger("app").exception("Scheduled CLI backup failed")
        return 1, {"outcome": "failed", "error": str(exc)}
    finally:
        if started_pg_proc is not None:
            _stop_postgres_graceful(app_root, started_pg_proc, data_root)


def run_cli_discover_backups(
    app_root: Path,
    backend_dir: Path,
    data_root: Path,
    *,
    check_fresh_db: bool = False,
    license_key: Optional[str] = None,
) -> tuple[int, dict]:
    """Read-only multi-drive & folder discovery for valid .edu v3 snapshots and prior data vaults."""
    os.environ["PRATHAM_APP_ROOT"] = str(app_root)
    os.environ["PRATHAM_DATA_ROOT"] = str(data_root)
    os.environ["PRATHAM_CLI_DIAGNOSTIC"] = "1"
    os.environ["HOUSEKEEPING_BACKUPS_DIR"] = str(data_root / "backups")
    os.environ["HOUSEKEEPING_LEGACY_BACKUPS_DIR"] = str(data_root / "data" / "backups")

    from app.core.vault_secrets import unseal_secrets

    env_path = data_root / ".env"
    if not env_path.is_file() and (app_root / ".env").is_file():
        env_path = app_root / ".env"
    env_vars = _load_env_file(env_path)
    if env_path.is_file():
        os.environ["PRATHAM_ENV_FILE"] = str(env_path)
        for k, v in env_vars.items():
            os.environ.setdefault(k, v)
    sealed_vault = unseal_secrets(data_root)
    if sealed_vault.get("SECRET_KEY"):
        os.environ["SECRET_KEY"] = sealed_vault["SECRET_KEY"]

    eff_lic = (license_key or "").strip() or None
    if not eff_lic:
        cfg_file = data_root / "setup_config.json"
        if not cfg_file.is_file() and (app_root / "setup_config.json").is_file():
            cfg_file = app_root / "setup_config.json"
        if cfg_file.is_file():
            try:
                cfg_data = json.loads(cfg_file.read_text(encoding="utf-8", errors="ignore"))
                eff_lic = (cfg_data.get("serial_number") or "").strip() or None
            except Exception:
                pass

    started_pg_proc = None
    db_check_ready = False
    if check_fresh_db:
        try:
            pg_port = int(env_vars.get("POSTGRES_PORT") or os.environ.get("POSTGRES_PORT") or "5432")
            data_dir = data_root / "data"
            if (data_dir / "PG_VERSION").is_file() and (_resolve_datastore_dir(app_root) / "bin" / "postgres.exe").is_file():
                own_pid = data_dir / "postmaster.pid"
                already_up = False
                if own_pid.is_file():
                    try:
                        lines = own_pid.read_text(encoding="utf-8", errors="ignore").splitlines()
                        if len(lines) >= 4 and lines[3].strip().isdigit():
                            cand = int(lines[3].strip())
                            if _is_port_in_use(cand):
                                pg_port = cand
                                already_up = True
                    except Exception:
                        pass
                if not already_up:
                    started_pg_proc, pg_port = _start_embedded_postgres(
                        app_root,
                        backend_dir,
                        data_root=data_root,
                        run_bootstrap=False,
                    )
                os.environ["POSTGRES_PORT"] = str(pg_port)
                os.environ["DATABASE_URL"] = _resolve_vault_or_env_db_url(data_root, pg_port, env_vars)
                db_check_ready = True
        except Exception as exc:
            logging.getLogger("app").debug("Pre-discovery Data Vault setup skipped: %s", exc)

    try:
        from app.services.housekeeping_service import HousekeepingService

        discovery = HousekeepingService.discover_existing_backups(
            active_license_number=eff_lic,
        )
        dismissed = (data_root / ".first_run_restore_dismissed").is_file()
        discovery["prompt_dismissed"] = dismissed
        discovery["is_fresh_seed"] = None

        if check_fresh_db:
            if db_check_ready:
                async def _check_fresh() -> bool:
                    from app.core.database import AsyncSessionLocal, engine

                    try:
                        async with AsyncSessionLocal() as db:
                            return await HousekeepingService.is_fresh_default_database(db)
                    finally:
                        await engine.dispose()

                discovery["is_fresh_seed"] = asyncio.run(_check_fresh())
            else:
                discovery["is_fresh_seed"] = True
        return 0, discovery
    except Exception as exc:
        logging.getLogger("app").debug("Fresh DB check skipped: %s", exc)
        return 0, {
            "running_version": "unknown",
            "count": 0,
            "backups": [],
            "prior_vault_count": 0,
            "prior_vaults": [],
            "prompt_dismissed": False,
            "is_fresh_seed": None,
        }
    finally:
        if started_pg_proc is not None:
            _stop_postgres_graceful(app_root, started_pg_proc, data_root)


def run_cli_restore_backup(
    app_root: Path,
    backend_dir: Path,
    data_root: Path,
    *,
    backup_path: str,
    approved: bool = False,
    license_key: Optional[str] = None,
    registered_email: Optional[str] = None,
    recovery_secret: Optional[str] = None,
    actor: str = "cli",
) -> tuple[int, dict]:
    """Explicitly approved, version-gated CLI restore of a discovered .edu v3 archive."""
    if not approved:
        return 1, {"outcome": "blocked", "error": "Explicit user approval (--approve-restore) is required."}

    os.environ["PRATHAM_APP_ROOT"] = str(app_root)
    os.environ["PRATHAM_DATA_ROOT"] = str(data_root)
    os.environ["PRATHAM_CLI_DIAGNOSTIC"] = "1"
    os.environ["HOUSEKEEPING_BACKUPS_DIR"] = str(data_root / "backups")
    os.environ["HOUSEKEEPING_LEGACY_BACKUPS_DIR"] = str(data_root / "data" / "backups")

    from app.core.vault_secrets import unseal_secrets

    env_path = data_root / ".env"
    if not env_path.is_file() and (app_root / ".env").is_file():
        env_path = app_root / ".env"
    env_vars = _load_env_file(env_path)
    if env_path.is_file():
        os.environ["PRATHAM_ENV_FILE"] = str(env_path)
        for k, v in env_vars.items():
            os.environ.setdefault(k, v)
    sealed_vault = unseal_secrets(data_root)
    if sealed_vault.get("SECRET_KEY"):
        os.environ["SECRET_KEY"] = sealed_vault["SECRET_KEY"]

    started_pg_proc = None
    try:
        pg_port = int(env_vars.get("POSTGRES_PORT") or os.environ.get("POSTGRES_PORT") or "5432")
        data_dir = data_root / "data"
        pg_bin_override = os.getenv("HOUSEKEEPING_PG_BIN_DIR", "").strip()
        has_embedded_pg = (_resolve_datastore_dir(app_root) / "bin" / "postgres.exe").is_file() or bool(
            pg_bin_override and (Path(pg_bin_override) / "postgres.exe").is_file()
        )
        if has_embedded_pg:
            own_pid = data_dir / "postmaster.pid"
            already_up = False
            if own_pid.is_file():
                try:
                    lines = own_pid.read_text(encoding="utf-8", errors="ignore").splitlines()
                    if len(lines) >= 4 and lines[3].strip().isdigit():
                        cand = int(lines[3].strip())
                        if _is_port_in_use(cand):
                            pg_port = cand
                            already_up = True
                except Exception:
                    pass
            if not already_up:
                started_pg_proc, pg_port = _start_embedded_postgres(
                    app_root,
                    backend_dir,
                    data_root=data_root,
                    run_bootstrap=False,
                )
            os.environ["POSTGRES_PORT"] = str(pg_port)
            # Use superuser postgres credentials so DROP/CREATE DATABASE, pg_restore, and Alembic succeed cleanly
            os.environ["DATABASE_URL"] = _resolve_vault_or_env_db_url(
                data_root,
                pg_port,
                env_vars,
                prefer_admin=True,
            )
        elif sealed_vault:
            os.environ["DATABASE_URL"] = _resolve_vault_or_env_db_url(
                data_root,
                pg_port,
                env_vars,
                prefer_admin=True,
            )

        from app.services.edu_backup_crypto import (
            EduBackupUnlockError,
            EduBackupVersionConflictError,
        )
        from app.services.housekeeping_service import HousekeepingService

        eff_lic = (license_key or "").strip() or None
        if not eff_lic:
            cfg_file = data_root / "setup_config.json"
            if not cfg_file.is_file() and (app_root / "setup_config.json").is_file():
                cfg_file = app_root / "setup_config.json"
            if cfg_file.is_file():
                try:
                    cfg_data = json.loads(cfg_file.read_text(encoding="utf-8", errors="ignore"))
                    eff_lic = (cfg_data.get("serial_number") or "").strip() or None
                except Exception:
                    pass

        async def _exec_restore() -> dict:
            from sqlalchemy import select
            from app.core.database import AsyncSessionLocal, engine
            from app.models.user import User

            try:
                async with AsyncSessionLocal() as db:
                    actor_user: Optional[User] = None
                    try:
                        actor_user = (
                            await db.execute(select(User).where(User.role.in_(["admin", "sysadmin"])).order_by(User.id.asc()).limit(1))
                        ).scalar_one_or_none()
                    except Exception:
                        actor_user = None
                    if actor_user is None:
                        actor_user = User(id=None, username=actor or "installer", role="admin", institution_id=1)

                    return await HousekeepingService.restore_edu_file_path(
                        db=db,
                        file_path=backup_path,
                        user=actor_user,
                        approved=True,
                        reason=f"User-approved clean install / first-run restore via {actor}",
                        license_number=eff_lic,
                        registered_email=(registered_email or "").strip() or None,
                        tenant_recovery_secret=(recovery_secret or "").strip() or None,
                        institution_id=actor_user.institution_id or 1,
                        skip_safety_snapshot_if_empty=True,
                    )
            finally:
                await engine.dispose()

        restore_result = asyncio.run(_exec_restore())

        # Re-apply restricted prathamone_app role ownership & privileges onto all restored tables/sequences
        if has_embedded_pg and sealed_vault:
            legacy_pw = env_vars.get("POSTGRES_PASSWORD") or sealed_vault.get("POSTGRES_PASSWORD") or "postgres"
            asyncio.run(_apply_postgres_scram_and_roles(pg_port, legacy_pw, sealed_vault))

        # Stamp bootstrap marker and remove clean-install setup_config.json so restored data is never overwritten
        try:
            alembic_dir = backend_dir / "alembic" / "versions"
            stamp_src = b"standalone"
            if alembic_dir.exists():
                stamp_src += "|".join(sorted(p.name for p in alembic_dir.iterdir())).encode("utf-8")
            current_stamp = hashlib.sha256(stamp_src).hexdigest()
            data_dir.mkdir(parents=True, exist_ok=True)
            (data_dir / ".bootstrap_complete").write_text(current_stamp, encoding="utf-8")
            for cfg_candidate in (data_root / "setup_config.json", app_root / "setup_config.json"):
                if cfg_candidate.is_file():
                    cfg_candidate.unlink(missing_ok=True)
        except Exception:
            pass

        return 0, {"outcome": "restored", **restore_result}
    except EduBackupVersionConflictError as exc:
        return 3, {"outcome": "version_conflict", "error": str(exc)}
    except EduBackupUnlockError as exc:
        return 2, {"outcome": "unlock_required", "error": str(exc)}
    except Exception as exc:
        logging.getLogger("app").exception("CLI restore backup failed")
        return 1, {"outcome": "failed", "error": str(exc)}
    finally:
        if started_pg_proc is not None:
            _stop_postgres_graceful(app_root, started_pg_proc, data_root)


def _verify_pyd_integrity() -> None:
    """Verify compiled app/core and app/services .pyd binaries against the embedded release manifest."""
    exe_name = Path(sys.executable).name.lower()
    is_compiled = bool(getattr(sys, "frozen", False)) or (
        exe_name not in ("python.exe", "pythonw.exe", "python", "python3")
    )
    manifest = _EXPECTED_PYD_MANIFEST
    if not is_compiled and not manifest:
        return

    for sub in ("app/core", "app/services"):
        sub_dir = BACKEND_DIR / sub
        if not sub_dir.is_dir():
            continue
        for item in sub_dir.rglob("*"):
            if item.is_file() and item.suffix.lower() in {".py", ".pyc", ".pyo"}:
                raise SystemExit(f"CRITICAL: Unauthorized Python source file detected in {sub}: {item.name}")

    if not manifest:
        return

    for rel_posix, expected_hash in manifest.items():
        target = BACKEND_DIR / rel_posix
        if not target.is_file():
            raise SystemExit(f"CRITICAL: Protected extension missing: {rel_posix}")
        actual_hash = hashlib.sha256(target.read_bytes()).hexdigest().lower()
        if actual_hash != expected_hash.lower():
            raise SystemExit(f"CRITICAL: Runtime integrity mismatch detected for {rel_posix}")


def main():
    parser = argparse.ArgumentParser(description="PrathamOne EduOS Standalone Backend Server")
    parser.add_argument("--port", type=int, default=0, help="Explicit HTTP/HTTPS port override")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host address (default loopback 127.0.0.1)")
    parser.add_argument("--no-browser", action="store_true", help="Compatibility flag for desktop shell")
    parser.add_argument("--uvicorn-only", action="store_true", help="Skip embedded PostgreSQL management")
    parser.add_argument("--generate-ssl", action="store_true", help="Generate local SSL certificates and exit")
    parser.add_argument("--configure-domains", action="store_true", help="Configure local hosts and portproxy and exit")
    parser.add_argument("--healthcheck-smoke", action="store_true", help="Verify app import, .pyd extensions, and OpenAPI schema")
    parser.add_argument("--preflight-check", action="store_true", help="Inspect installation, DB schema, disk space, and license parity cleanly")
    parser.add_argument("--integrity-check", action="store_true", help="Run unified System Integrity & Recovery diagnostics across all layers and exit")
    parser.add_argument(
        "--repair",
        choices=["migrate", "rebuild_indexes", "rebuild_masters", "cleanup_locks"],
        default="",
        help="Execute an idempotent System Integrity & Recovery repair mode and exit",
    )
    parser.add_argument("--migrate-only", action="store_true", help="Execute forward Alembic migrations to head with schema verification and exit")
    parser.add_argument("--seal-vault", action="store_true", help="Initialize and seal embedded PostgreSQL with DPAPI vault & SCRAM-SHA-256 and exit")
    parser.add_argument("--backup-now", action="store_true", help="Run a headless verified PostgreSQL backup and exit")
    parser.add_argument("--prune", action="store_true", help="Apply GFS retention pruning alongside --backup-now")
    parser.add_argument("--discover-backups", action="store_true", help="Read-only multi-drive discovery of valid .edu v3 snapshots and prior data vaults")
    parser.add_argument("--check-fresh-db", action="store_true", help="Include empty/fresh-seed database check in --discover-backups output")
    parser.add_argument("--restore-backup", default="", help="Path to an existing .edu v3 archive to restore")
    parser.add_argument("--approve-restore", action="store_true", help="Explicit user approval flag required by --restore-backup")
    parser.add_argument("--license-key", default="", help="Optional license key used to unlock .edu v3 backup Slot 1")
    parser.add_argument("--registered-email", default="", help="Optional registered email used with --recovery-secret for Slot 2")
    parser.add_argument("--recovery-secret", default="", help="Optional email recovery secret for Slot 2")
    parser.add_argument("--data-root", default="", help="Explicit user-writable data root override for data/, logs/, backups/, and .env")
    parser.add_argument("--json-out", default="", help="Optional JSON output file path for --preflight-check / --migrate-only")
    parser.add_argument("--backup-path", default="", help="Verified pre-upgrade backup path recorded in upgrade_audit.jsonl")
    parser.add_argument("--actor", default="cli", help="Actor label for upgrade_audit.jsonl")
    args = parser.parse_args()

    if args.generate_ssl:
        slug = _get_institute_slug(APP_ROOT)
        assets_dir = APP_ROOT / "assets"
        generate_local_pki(assets_dir, extra_slugs=[slug] if slug else None)
        return

    if args.configure_domains:
        configure_local_domains(APP_ROOT, backend_port=args.port or 2026)
        return

    if args.healthcheck_smoke:
        _verify_pyd_integrity()
        os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/prashant_academy")
        os.environ.setdefault("SECRET_KEY", "smoke_test_secret_key_for_verification_only_1234567890abcdef12345678")
        os.environ.setdefault("DEBUG", "false")
        from app.main import app as fastapi_app
        schema = fastapi_app.openapi()
        paths_count = len(schema.get("paths", {}))
        if paths_count < 10:
            raise RuntimeError(f"Unexpectedly small OpenAPI schema path count: {paths_count}")
        print(f"SMOKE_OK paths={paths_count}")
        return

    if args.preflight_check or args.integrity_check:
        _verify_pyd_integrity()
        json_out = Path(args.json_out) if args.json_out.strip() else None
        if args.integrity_check:
            code, report = run_integrity_check(
                APP_ROOT,
                BACKEND_DIR,
                DATA_ROOT,
                json_out=json_out,
                start_pg_if_stopped=True,
                actor=args.actor or "cli",
            )
        else:
            code, report = run_preflight_check(
                APP_ROOT,
                BACKEND_DIR,
                DATA_ROOT,
                json_out=json_out,
                start_pg_if_stopped=True,
                actor=args.actor or "cli",
            )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        sys.exit(code)

    if args.repair:
        _verify_pyd_integrity()
        active_logs_dir = _resolve_logs_dir(APP_ROOT, DATA_ROOT, create_app_logs=True)
        os.environ["PRATHAM_LOGS_DIR"] = str(active_logs_dir)
        core_log_path = active_logs_dir / "core_service.log"
        _configure_rotating_logging(core_log_path)
        json_out = Path(args.json_out) if args.json_out.strip() else None
        code, result = run_repair(
            APP_ROOT,
            BACKEND_DIR,
            DATA_ROOT,
            mode=args.repair,
            json_out=json_out,
            actor=args.actor or "cli",
        )
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(code)

    if args.migrate_only:
        _verify_pyd_integrity()
        os.environ.pop("PRATHAM_CLI_DIAGNOSTIC", None)
        active_logs_dir = _resolve_logs_dir(APP_ROOT, DATA_ROOT, create_app_logs=True)
        os.environ["PRATHAM_LOGS_DIR"] = str(active_logs_dir)
        core_log_path = active_logs_dir / "core_service.log"
        _configure_rotating_logging(core_log_path)
        code, result = run_migrate_only(
            APP_ROOT,
            BACKEND_DIR,
            DATA_ROOT,
            backup_path=args.backup_path.strip() or None,
            actor=args.actor or "installer",
            start_pg=True,
        )
        if args.json_out.strip():
            out_path = Path(args.json_out.strip())
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(code)

    if args.discover_backups:
        _verify_pyd_integrity()
        code, result = run_cli_discover_backups(
            APP_ROOT,
            BACKEND_DIR,
            DATA_ROOT,
            check_fresh_db=bool(args.check_fresh_db),
            license_key=args.license_key,
        )
        if args.json_out.strip():
            out_path = Path(args.json_out.strip())
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(code)

    if args.restore_backup:
        _verify_pyd_integrity()
        active_logs_dir = _resolve_logs_dir(APP_ROOT, DATA_ROOT, create_app_logs=True)
        os.environ["PRATHAM_LOGS_DIR"] = str(active_logs_dir)
        core_log_path = active_logs_dir / "core_service.log"
        _configure_rotating_logging(core_log_path)
        code, result = run_cli_restore_backup(
            APP_ROOT,
            BACKEND_DIR,
            DATA_ROOT,
            backup_path=args.restore_backup,
            approved=bool(args.approve_restore),
            license_key=args.license_key,
            registered_email=args.registered_email,
            recovery_secret=args.recovery_secret,
            actor=args.actor or "cli",
        )
        if args.json_out.strip():
            out_path = Path(args.json_out.strip())
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(code)

    if args.seal_vault:
        _verify_pyd_integrity()
        active_logs_dir = _resolve_logs_dir(APP_ROOT, DATA_ROOT, create_app_logs=True)
        os.environ["PRATHAM_LOGS_DIR"] = str(active_logs_dir)
        core_log_path = active_logs_dir / "core_service.log"
        _configure_rotating_logging(core_log_path)
        pg_proc_seal = None
        try:
            pg_proc_seal, pg_port_seal = _start_embedded_postgres(
                APP_ROOT,
                BACKEND_DIR,
                data_root=DATA_ROOT,
                run_bootstrap=False,
            )
            print(json.dumps({"outcome": "sealed", "data_root": str(DATA_ROOT), "pg_port": pg_port_seal}))
        except Exception:
            logging.getLogger("app").exception("Sealed vault initialization failed during --seal-vault")
            raise
        finally:
            if pg_proc_seal is not None:
                _stop_postgres_graceful(APP_ROOT, pg_proc_seal, DATA_ROOT)
        return

    if args.backup_now:
        _verify_pyd_integrity()
        active_logs_dir = _resolve_logs_dir(APP_ROOT, DATA_ROOT, create_app_logs=True)
        os.environ["PRATHAM_LOGS_DIR"] = str(active_logs_dir)
        core_log_path = active_logs_dir / "core_service.log"
        _configure_rotating_logging(core_log_path)
        code, result = run_cli_backup(APP_ROOT, BACKEND_DIR, DATA_ROOT, prune=args.prune)
        if args.json_out.strip():
            out_path = Path(args.json_out.strip())
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(code)

    active_logs_dir = _resolve_logs_dir(APP_ROOT, DATA_ROOT, create_app_logs=True)
    os.environ["PRATHAM_LOGS_DIR"] = str(active_logs_dir)
    core_log_path = active_logs_dir / "core_service.log"
    _clean_stray_root_logs(APP_ROOT, DATA_ROOT, active_logs_dir)
    _ensure_stdio_streams(core_log_path)
    _configure_rotating_logging(core_log_path)
    logging.getLogger("app").info(
        "Starting PrathamOne EduOS standalone backend (data_root=%s, logs_dir=%s)",
        DATA_ROOT,
        active_logs_dir,
    )
    _verify_pyd_integrity()

    pg_proc: Optional[subprocess.Popen] = None
    pg_port = int(os.getenv("POSTGRES_PORT", "5432"))
    if not args.uvicorn_only:
        pg_proc, pg_port = _start_embedded_postgres(APP_ROOT, BACKEND_DIR, data_root=DATA_ROOT)
        atexit.register(_stop_postgres_graceful, APP_ROOT, pg_proc, DATA_ROOT)

    from app.core.vault_secrets import scrub_process_environ_secrets, unseal_secrets

    data_env_path = DATA_ROOT / ".env"
    sealed_vault = unseal_secrets(DATA_ROOT)
    seal_mode = bool(sealed_vault)
    if not data_env_path.exists():
        db_pw = sealed_vault.get("POSTGRES_PASSWORD") or os.environ.get("POSTGRES_PASSWORD") or "postgres"
        _ensure_env_file(APP_ROOT, pg_port, db_pw, data_root=DATA_ROOT, seal_credentials=seal_mode)
    elif not args.uvicorn_only and (_resolve_datastore_dir(APP_ROOT) / "bin" / "postgres.exe").exists():
        cur_env = _load_env_file(data_env_path)
        db_pw = sealed_vault.get("POSTGRES_PASSWORD") or cur_env.get("POSTGRES_PASSWORD") or "postgres"
        _ensure_env_file(APP_ROOT, pg_port, db_pw, data_root=DATA_ROOT, seal_credentials=seal_mode)

    os.environ["PRATHAM_ENV_FILE"] = str(data_env_path)
    env_vars = _load_env_file(data_env_path)
    for k, v in env_vars.items():
        os.environ[k] = v

    if not args.uvicorn_only and (_resolve_datastore_dir(APP_ROOT) / "bin" / "postgres.exe").exists():
        os.environ["POSTGRES_PORT"] = str(pg_port)
        os.environ["DATABASE_URL"] = _resolve_vault_or_env_db_url(DATA_ROOT, pg_port, env_vars)
        if sealed_vault.get("SECRET_KEY"):
            os.environ["SECRET_KEY"] = sealed_vault["SECRET_KEY"]

    # Bind sealed credentials into settings & SQLAlchemy engine in RAM, then scrub os.environ cleanly
    if seal_mode:
        import app.core.config  # noqa: F401
        import app.core.database  # noqa: F401

        scrub_process_environ_secrets()

    # Normal server boot MUST strictly validate DB/secret security without diagnostic bypass
    os.environ.pop("PRATHAM_CLI_DIAGNOSTIC", None)

    app_ver, build_num = _resolve_app_version_metadata()
    try:
        _append_integrity_audit_event(
            active_logs_dir,
            {
                "actor": "core_service",
                "operation": "server_startup",
                "app_version": app_ver,
                "build_number": build_num,
                "outcome": "starting",
                "reason": "Core service initialized with verified runtime manifest.",
            },
        )
    except Exception:
        pass

    static_dist = APP_ROOT / "frontend" / "dist"
    if static_dist.exists():
        os.environ["STATIC_DIR"] = str(static_dist)

    port = args.port or int(os.getenv("PORT", "2026"))
    if not args.port and _is_port_in_use(port):
        port = _find_free_port(2027)

    cert_file = next(
        (c for c in [APP_ROOT / "assets" / "prathamone_ssl_cert.pem", APP_ROOT / "installer" / "assets" / "prathamone_ssl_cert.pem"] if c.is_file()),
        None,
    )
    key_file = next(
        (k for k in [APP_ROOT / "assets" / "prathamone_ssl_key.pem", APP_ROOT / "installer" / "assets" / "prathamone_ssl_key.pem"] if k.is_file()),
        None,
    )

    def _handle_sig(_signum, _frame):
        _stop_postgres_graceful(APP_ROOT, pg_proc, DATA_ROOT)
        sys.exit(0)

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    import uvicorn

    server_ref: dict[str, Optional[uvicorn.Server]] = {"server": None}

    def _trigger_graceful_shutdown():
        srv = server_ref["server"]
        if srv is not None:
            srv.should_exit = True

    _prewarm_sqlalchemy_and_alembic()
    progressive_app = _create_progressive_asgi_app(shutdown_callback=_trigger_graceful_shutdown)

    uvicorn_kwargs = {
        "host": args.host,
        "port": port,
        "log_level": "info",
        "use_colors": False,
        "log_config": _build_uvicorn_log_config(core_log_path),
    }
    if cert_file and key_file:
        uvicorn_kwargs["ssl_certfile"] = str(cert_file)
        uvicorn_kwargs["ssl_keyfile"] = str(key_file)

    try:
        config = uvicorn.Config(progressive_app, **uvicorn_kwargs)
        server = uvicorn.Server(config)
        server_ref["server"] = server
        server.run()
    except Exception:
        logging.getLogger("app").exception("Standalone backend server terminated with fatal error")
        raise


if __name__ == "__main__":
    main()
