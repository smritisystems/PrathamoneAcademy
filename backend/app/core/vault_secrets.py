# /**
#  * @file        vault_secrets.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.core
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
#  * @description Zero-plaintext sealed credential broker combining Windows DPAPI
#  */

import base64
import ctypes
from ctypes import wintypes
import hashlib
import json
import logging
import os
from pathlib import Path
import secrets
import sys
from typing import Dict, Optional, Set, Tuple

logger = logging.getLogger(__name__)

VAULT_FILENAME = "vault.dpapi"
APP_DB_ROLE = "prathamone_app"
_SEALED_PEPPER = b"PrathamOne-EduOS-Vault-DPAPI-Pepper-2026-SmritiSys-AITDL-v1"
_SENSITIVE_ENV_KEYS: Set[str] = {
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "DATABASE_URL",
    "ADMIN_DATABASE_URL",
    "DB_APP_USER",
    "DB_APP_PASSWORD",
    "SECRET_KEY",
}
_SECRET_NOTICE_COMMENT = "# Sensitive database and JWT secrets are sealed in vault.dpapi (DPAPI + compiled .pyd)."


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def is_dpapi_supported() -> bool:
    """Return True when native Windows DPAPI encryption APIs are available."""
    return sys.platform == "win32"


def _derive_entropy_bytes() -> bytes:
    """Derive compiled application entropy combined into DPAPI seals."""
    return hashlib.sha256(_SEALED_PEPPER).digest()


def dpapi_protect(raw_bytes: bytes) -> bytes:
    """Encrypt raw bytes with Windows DPAPI bound to current user + compiled pepper."""
    if not is_dpapi_supported():
        raise RuntimeError("Windows DPAPI is only supported on win32 hosts.")
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    entropy = _derive_entropy_bytes()

    in_buf = ctypes.create_string_buffer(raw_bytes, len(raw_bytes))
    ent_buf = ctypes.create_string_buffer(entropy, len(entropy))
    in_blob = _DATA_BLOB(len(raw_bytes), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))
    ent_blob = _DATA_BLOB(len(entropy), ctypes.cast(ent_buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = _DATA_BLOB()

    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB),
        wintypes.LPCWSTR,
        ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DATA_BLOB),
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL

    ok = crypt32.CryptProtectData(
        ctypes.byref(in_blob),
        "PrathamOneEduOSVault",
        ctypes.byref(ent_blob),
        None,
        None,
        0x01,  # CRYPTPROTECT_UI_FORBIDDEN
        ctypes.byref(out_blob),
    )
    if not ok:
        raise OSError(f"CryptProtectData failed (winerror={ctypes.GetLastError()})")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        if out_blob.pbData:
            kernel32.LocalFree(out_blob.pbData)


def dpapi_unprotect(protected_bytes: bytes) -> bytes:
    """Decrypt DPAPI bytes using compiled pepper entropy."""
    if not is_dpapi_supported():
        raise RuntimeError("Windows DPAPI is only supported on win32 hosts.")
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    entropy = _derive_entropy_bytes()

    in_buf = ctypes.create_string_buffer(protected_bytes, len(protected_bytes))
    ent_buf = ctypes.create_string_buffer(entropy, len(entropy))
    in_blob = _DATA_BLOB(len(protected_bytes), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))
    ent_blob = _DATA_BLOB(len(entropy), ctypes.cast(ent_buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = _DATA_BLOB()

    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB),
        ctypes.POINTER(wintypes.LPWSTR),
        ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DATA_BLOB),
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL

    ok = crypt32.CryptUnprotectData(
        ctypes.byref(in_blob),
        None,
        ctypes.byref(ent_blob),
        None,
        None,
        0x01,  # CRYPTPROTECT_UI_FORBIDDEN
        ctypes.byref(out_blob),
    )
    if not ok:
        raise OSError(f"CryptUnprotectData failed (winerror={ctypes.GetLastError()})")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        if out_blob.pbData:
            kernel32.LocalFree(out_blob.pbData)


def seal_secrets(data_root: Path, secrets_map: Dict[str, str]) -> Path:
    """Seal secret dictionary into <data_root>/vault.dpapi using DPAPI + compiled pepper."""
    vault_path = Path(data_root) / VAULT_FILENAME
    vault_path.parent.mkdir(parents=True, exist_ok=True)
    clean_payload: Dict[str, str] = {
        str(k): str(v) for k, v in secrets_map.items() if v is not None and str(v) != ""
    }
    raw_json = json.dumps(clean_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    protected = dpapi_protect(raw_json)
    envelope = {
        "format": "POVAULT1",
        "cipher": "dpapi-entropy-v1",
        "blob_b64": base64.b64encode(protected).decode("ascii"),
    }
    tmp_path = vault_path.with_suffix(".dpapi.tmp")
    tmp_path.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
    tmp_path.replace(vault_path)
    return vault_path


def unseal_secrets(data_root: Path) -> Dict[str, str]:
    """Read and decrypt <data_root>/vault.dpapi in memory; return {} when absent or unreadable."""
    vault_path = Path(data_root) / VAULT_FILENAME
    if not vault_path.is_file() or not is_dpapi_supported():
        return {}
    try:
        envelope = json.loads(vault_path.read_text(encoding="utf-8"))
        if envelope.get("format") != "POVAULT1" or not envelope.get("blob_b64"):
            return {}
        raw_protected = base64.b64decode(envelope["blob_b64"])
        plain = dpapi_unprotect(raw_protected)
        parsed = json.loads(plain.decode("utf-8"))
        if isinstance(parsed, dict):
            return {str(k): str(v) for k, v in parsed.items() if isinstance(v, str)}
    except Exception as exc:
        logger.warning("Unable to unseal %s: %s", vault_path, exc)
    return {}


def generate_db_credential_bundle(
    pg_port: int,
    db_name: str = "prashant_academy",
    admin_password: Optional[str] = None,
    app_password: Optional[str] = None,
    secret_key: Optional[str] = None,
    app_user: str = APP_DB_ROLE,
) -> Dict[str, str]:
    """Generate high-entropy URL-safe PostgreSQL & JWT credentials + connection strings."""
    pg_pw = (admin_password or "").strip() or secrets.token_urlsafe(24)
    runtime_pw = (app_password or "").strip() or secrets.token_urlsafe(24)
    jwt_secret = (secret_key or "").strip()
    if len(jwt_secret) < 32:
        jwt_secret = secrets.token_hex(32)
    return {
        "POSTGRES_USER": "postgres",
        "POSTGRES_PASSWORD": pg_pw,
        "DB_APP_USER": app_user,
        "DB_APP_PASSWORD": runtime_pw,
        "POSTGRES_DB": db_name,
        "POSTGRES_PORT": str(pg_port),
        "DATABASE_URL": f"postgresql+asyncpg://{app_user}:{runtime_pw}@127.0.0.1:{pg_port}/{db_name}",
        "ADMIN_DATABASE_URL": f"postgresql+asyncpg://postgres:{pg_pw}@127.0.0.1:{pg_port}/{db_name}",
        "SECRET_KEY": jwt_secret,
    }


def scrub_env_secrets(env_path: Path) -> bool:
    """Remove plaintext credentials from .env while preserving non-sensitive settings."""
    target = Path(env_path)
    if not target.is_file():
        return False
    raw_lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
    filtered = []
    removed = False
    has_notice = False
    for line in raw_lines:
        stripped = line.strip()
        if stripped == _SECRET_NOTICE_COMMENT:
            has_notice = True
        if "=" in stripped and not stripped.startswith("#"):
            key = stripped.split("=", 1)[0].strip()
            if key in _SENSITIVE_ENV_KEYS:
                removed = True
                continue
        filtered.append(line)
    if not removed and has_notice:
        return False
    if not has_notice:
        filtered.append(_SECRET_NOTICE_COMMENT)
    target.write_text("\n".join(filtered).rstrip() + "\n", encoding="utf-8")
    return True


def scrub_process_environ_secrets(extra_keys: Optional[Tuple[str, ...]] = None) -> None:
    """Remove sensitive DB/JWT secrets from os.environ after in-memory initialization."""
    keys = set(_SENSITIVE_ENV_KEYS)
    if extra_keys:
        keys.update(extra_keys)
    for key in keys:
        os.environ.pop(key, None)


def resolve_candidate_data_roots() -> list:
    """Resolve likely data_root directories for Settings() in-memory vault unsealing."""
    candidates = []
    explicit_root = os.getenv("PRATHAM_DATA_ROOT", "").strip()
    if explicit_root:
        candidates.append(Path(explicit_root))
    explicit_env = os.getenv("PRATHAM_ENV_FILE", "").strip()
    if explicit_env:
        candidates.append(Path(explicit_env).resolve().parent)
    app_root = os.getenv("PRATHAM_APP_ROOT", "").strip()
    if app_root:
        candidates.append(Path(app_root))
    local_app = os.getenv("LOCALAPPDATA", "").strip()
    if local_app:
        candidates.append(Path(local_app) / "PrathamOneEduOS")
    deduped = []
    seen = set()
    for cand in candidates:
        key = str(cand).lower()
        if key not in seen:
            seen.add(key)
            deduped.append(cand)
    return deduped


def load_unsealed_runtime_secrets() -> Dict[str, str]:
    """Unseal credentials from the first matching data_root containing vault.dpapi."""
    for root in resolve_candidate_data_roots():
        vault = unseal_secrets(root)
        if vault:
            return vault
    return {}
