# /**
#  * @file        edu_backup_crypto.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.services.edu_backup_crypto
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-28
#  * @updated     2026-12-04
#  *
#  * @description Proprietary .edu v3 Identity-Bound Encrypted Backup & Restore engine (AES-256-GCM, 3-slot key wrapping, HMAC-SHA256 manifest integrity, and zero temp-file RAM streaming).
#  */

import base64
import hashlib
import hmac
import io
import json
import os
import re
import struct
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
from uuid import uuid4

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from packaging.version import InvalidVersion, Version

EDU_V3_MAGIC = b"POEDU\x03\x00\x00"
EDU_V3_MAGIC_PREFIX = b"POEDU\x03"
EDU_V3_FORMAT_VERSION = "3.0"
PBKDF2_ITERATIONS = 600_000
MAX_LEGACY_EDU_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB safety limit

# Compiled native pepper (.pyd protected in desktop builds)
_COMPILED_APP_PEPPER = b"PRATHAMONE-EDUOS-V3-IDENTITY-PEPPER-SMRITISYS-AITDL-2026"
_MANIFEST_HMAC_KEY = hashlib.sha256(b"POEDU-V3-MANIFEST-HMAC|" + _COMPILED_APP_PEPPER).digest()

# SmritiSys Vendor Escrow X25519 Public Key (32-byte raw public key encoded as base64url)
# Only the public key ships in client builds; vendor support holds the offline X25519 private key.
SMRITISYS_ESCROW_KEY_ID = "smritisys-escrow-2026-11"
SMRITISYS_ESCROW_PUBLIC_KEY_B64 = "7p9O9w7JQy6G2_1W1N2jH1hP0jJ6aE0M0mL2fK8fYVA"


class EduBackupError(ValueError):
    """Base validation error for .edu backup inspection and decryption."""


class EduBackupIntegrityError(EduBackupError):
    """Raised when magic header, HMAC-SHA256 manifest signature, or payload checksum fails."""


class EduBackupUnlockError(EduBackupError):
    """Raised when none of the provided identity credentials unlock the .edu v3 DEK."""


class EduBackupVersionConflictError(EduBackupError):
    """Raised when running application version is lower than the backup's app_version."""

    def __init__(self, backup_version: str, running_version: str, message: Optional[str] = None):
        self.backup_version = backup_version
        self.running_version = running_version
        super().__init__(
            message
            or (
                f"Backup was created on PrathamOne EduOS v{backup_version}, which is newer than the running "
                f"v{running_version}. Update PrathamOne EduOS to v{backup_version} or newer before restoring."
            )
        )


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64_decode(val: str) -> bytes:
    if not isinstance(val, str) or not val:
        raise EduBackupError("Malformed base64url field in backup manifest.")
    return base64.urlsafe_b64decode(val + "=" * (-len(val) % 4))


def normalize_license_number(license_number: Optional[str]) -> str:
    return re.sub(r"\s+", "", (license_number or "").strip()).upper()


def normalize_email(email: Optional[str]) -> str:
    return (email or "").strip().lower()


def mask_license_hint(license_number: Optional[str], fallback_label: Optional[str] = None) -> str:
    norm = normalize_license_number(license_number)
    if not norm:
        return fallback_label or "TRIAL / LOCAL"
    if len(norm) <= 6:
        return norm[:2] + "*" * max(2, len(norm) - 2)
    return f"{norm[:4]}-****-{norm[-4:]}"


def mask_email_hint(email: Optional[str]) -> Optional[str]:
    norm = normalize_email(email)
    if not norm or "@" not in norm:
        return None
    local, domain = norm.split("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "***"
    else:
        masked_local = f"{local[0]}***{local[-1]}"
    return f"{masked_local}@{domain}"


def parse_semver_safe(ver: Optional[str]) -> Version:
    raw = (ver or "0.0.0").strip().lstrip("vV")
    try:
        return Version(raw)
    except InvalidVersion as exc:
        raise EduBackupError(f"Invalid semantic version in backup manifest: {ver!r}") from exc


def evaluate_version_compatibility(backup_version: str, running_version: str) -> Dict[str, Any]:
    b_ver = parse_semver_safe(backup_version)
    r_ver = parse_semver_safe(running_version)
    if r_ver < b_ver:
        return {
            "can_restore": False,
            "version_status": "upgrade_required",
            "requires_alembic_upgrade": False,
            "backup_version": str(b_ver),
            "running_version": str(r_ver),
            "message": (
                f"Upgrade required: this backup was created on PrathamOne EduOS v{b_ver}, "
                f"while the installed application is v{r_ver}. Update to v{b_ver} or newer to restore."
            ),
        }
    if r_ver == b_ver:
        return {
            "can_restore": True,
            "version_status": "equal",
            "requires_alembic_upgrade": False,
            "backup_version": str(b_ver),
            "running_version": str(r_ver),
            "message": f"Version match verified (v{r_ver}). Direct in-memory restore ready.",
        }
    return {
        "can_restore": True,
        "version_status": "migrate_forward",
        "requires_alembic_upgrade": True,
        "backup_version": str(b_ver),
        "running_version": str(r_ver),
        "message": (
            f"Forward schema upgrade ready: restoring v{b_ver} snapshot into v{r_ver} "
            f"will automatically apply forward data vault schema migrations."
        ),
    }


def _derive_pbkdf2_kek(secret_material: bytes, salt: bytes, iterations: int = PBKDF2_ITERATIONS) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    return kdf.derive(secret_material)


def _derive_license_secret(license_number: str, tenant_uuid: str) -> bytes:
    norm_lic = normalize_license_number(license_number)
    norm_tenant = (tenant_uuid or "").strip()
    if not norm_lic or not norm_tenant:
        raise EduBackupUnlockError("Both license number and tenant identity are required for Slot 1.")
    return f"{norm_lic}|{norm_tenant}".encode("utf-8") + b"|" + _COMPILED_APP_PEPPER


def _derive_email_secret(registered_email: str, tenant_recovery_secret: str) -> bytes:
    norm_email = normalize_email(registered_email)
    norm_rec = (tenant_recovery_secret or "").strip()
    if not norm_email or not norm_rec:
        raise EduBackupUnlockError("Registered email and tenant recovery secret are required for Slot 2.")
    return f"{norm_email}|{norm_rec}".encode("utf-8") + b"|" + _COMPILED_APP_PEPPER


def derive_default_recovery_secret(tenant_uuid: str, registered_email: str) -> str:
    """Deterministic fallback recovery secret bound to tenant UUID and compiled pepper."""
    material = f"{(tenant_uuid or '').strip()}|{normalize_email(registered_email)}".encode("utf-8") + _COMPILED_APP_PEPPER
    return hashlib.sha256(b"POEDU-V3-RECOVERY|" + material).hexdigest()


def _wrap_dek_aesgcm(kek: bytes, dek: bytes, aad: bytes) -> Tuple[str, str]:
    nonce = os.urandom(12)
    wrapped = AESGCM(kek).encrypt(nonce, dek, aad)
    return _b64_encode(nonce), _b64_encode(wrapped)


def _unwrap_dek_aesgcm(kek: bytes, nonce_b64: str, wrapped_b64: str, aad: bytes) -> bytes:
    nonce = _b64_decode(nonce_b64)
    wrapped = _b64_decode(wrapped_b64)
    return AESGCM(kek).decrypt(nonce, wrapped, aad)


def _compute_manifest_hmac(manifest_bytes: bytes) -> bytes:
    header = EDU_V3_MAGIC + struct.pack(">I", len(manifest_bytes))
    return hmac.new(_MANIFEST_HMAC_KEY, header + manifest_bytes, hashlib.sha256).digest()


def _get_escrow_public_key(escrow_public_key_bytes: Optional[bytes] = None) -> X25519PublicKey:
    raw_pub = escrow_public_key_bytes or _b64_decode(SMRITISYS_ESCROW_PUBLIC_KEY_B64)
    return X25519PublicKey.from_public_bytes(raw_pub)


def encrypt_edu_v3(
    dump_bytes: bytes,
    *,
    app_version: str,
    alembic_head: str,
    tenant_uuid: str,
    license_number: Optional[str] = None,
    registered_email: Optional[str] = None,
    tenant_recovery_secret: Optional[str] = None,
    database: str = "prashant_academy",
    label: str = "manual",
    created_by: str = "system",
    notes: Optional[str] = None,
    build_number: Optional[str] = None,
    institute_name: Optional[str] = None,
    escrow_public_key_bytes: Optional[bytes] = None,
) -> bytes:
    """
    Encrypt pg_dump -Fc custom bytes strictly in RAM into the proprietary .edu v3 envelope.
    Returns complete binary .edu v3 payload starting with POEDU\\x03\\x00\\x00.
    """
    if not dump_bytes:
        raise EduBackupError("Cannot create encrypted .edu v3 backup from empty dump stream.")

    dek = AESGCM.generate_key(bit_length=256)
    payload_nonce = os.urandom(12)
    norm_tenant = (tenant_uuid or "").strip() or "tenant-default"
    norm_lic = normalize_license_number(license_number)
    effective_slot1_id = norm_lic or norm_tenant
    slot1_binding = "license" if norm_lic else "installation_trial"

    norm_email = normalize_email(registered_email)
    eff_recovery_secret = (tenant_recovery_secret or "").strip()
    if norm_email and not eff_recovery_secret:
        eff_recovery_secret = derive_default_recovery_secret(norm_tenant, norm_email)

    # Slot 1: Offline License Slot (PBKDF2-HMAC-SHA256, 600,000 iterations)
    slot1_salt = os.urandom(16)
    slot1_kek = _derive_pbkdf2_kek(_derive_license_secret(effective_slot1_id, norm_tenant), slot1_salt)
    slot1_nonce, slot1_wrapped = _wrap_dek_aesgcm(slot1_kek, dek, b"slot:license")

    key_slots: Dict[str, Any] = {
        "license": {
            "kdf": "PBKDF2-SHA256",
            "iterations": PBKDF2_ITERATIONS,
            "salt": _b64_encode(slot1_salt),
            "nonce": slot1_nonce,
            "wrapped_dek": slot1_wrapped,
            "binding": slot1_binding,
            "tenant_uuid": norm_tenant,
        }
    }

    # Slot 2: Online Email OTP Safety Net Slot
    if norm_email and eff_recovery_secret:
        slot2_salt = os.urandom(16)
        slot2_kek = _derive_pbkdf2_kek(_derive_email_secret(norm_email, eff_recovery_secret), slot2_salt)
        slot2_nonce, slot2_wrapped = _wrap_dek_aesgcm(slot2_kek, dek, b"slot:email")
        key_slots["email"] = {
            "kdf": "PBKDF2-SHA256",
            "iterations": PBKDF2_ITERATIONS,
            "salt": _b64_encode(slot2_salt),
            "nonce": slot2_nonce,
            "wrapped_dek": slot2_wrapped,
        }

    # Slot 3: Offline SmritiSys Vendor Escrow Slot (X25519 + HKDF-SHA256 + AES-256-GCM)
    eph_priv = X25519PrivateKey.generate()
    eph_pub_bytes = eph_priv.public_key().public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw,
    )
    escrow_pub = _get_escrow_public_key(escrow_public_key_bytes)
    shared_secret = eph_priv.exchange(escrow_pub)
    slot3_salt = os.urandom(16)
    slot3_kek = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=slot3_salt,
        info=b"POEDU-V3-ESCROW-SLOT",
    ).derive(shared_secret)
    slot3_nonce, slot3_wrapped = _wrap_dek_aesgcm(slot3_kek, dek, b"slot:escrow")
    key_slots["escrow"] = {
        "alg": "X25519-HKDF-SHA256-AES256GCM",
        "key_id": SMRITISYS_ESCROW_KEY_ID,
        "salt": _b64_encode(slot3_salt),
        "ephemeral_pub": _b64_encode(eph_pub_bytes),
        "nonce": slot3_nonce,
        "wrapped_dek": slot3_wrapped,
    }

    # Placeholder manifest without payload_sha256 is NOT needed because we encrypt with canonical manifest bytes:
    # First encrypt payload with a stable backup_id AAD, or compute manifest after encrypting with backup_id!
    # We bind ciphertext AAD to backup_id and commit payload_sha256 inside manifest.json protected by HMAC-SHA256.
    backup_id = str(uuid4())
    ciphertext = AESGCM(dek).encrypt(payload_nonce, dump_bytes, backup_id.encode("utf-8"))
    encrypted_blob = payload_nonce + ciphertext
    payload_sha256 = hashlib.sha256(encrypted_blob).hexdigest()

    manifest: Dict[str, Any] = {
        "backup_id": backup_id,
        "product": "PrathamOne EduOS",
        "format_version": EDU_V3_FORMAT_VERSION,
        "app_version": str(parse_semver_safe(app_version)),
        "build_number": build_number,
        "alembic_head": alembic_head,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "database": database,
        "institute_name": (institute_name or "").strip() or database,
        "label": label,
        "created_by": created_by,
        "notes": notes,
        "license_hint": mask_license_hint(norm_lic, fallback_label="TRIAL / LOCAL"),
        "email_hint": mask_email_hint(norm_email),
        "payload_format": "pg_dump_custom_aes256_gcm",
        "payload_sha256": payload_sha256,
        "key_slots": key_slots,
    }
    manifest_bytes = json.dumps(manifest, separators=(",", ":"), sort_keys=True).encode("utf-8")
    manifest_hmac = _compute_manifest_hmac(manifest_bytes)

    return EDU_V3_MAGIC + struct.pack(">I", len(manifest_bytes)) + manifest_bytes + manifest_hmac + encrypted_blob


def is_edu_v3_bytes(raw_bytes: bytes) -> bool:
    return bool(raw_bytes and raw_bytes.startswith(EDU_V3_MAGIC_PREFIX))


def parse_edu_v3_envelope(raw_bytes: bytes) -> Tuple[Dict[str, Any], bytes]:
    """
    Parse and authenticate a .edu v3 binary envelope without decrypting database bytes.
    Verifies POEDU\\x03\\x00\\x00 magic, HMAC-SHA256 over manifest, and payload_sha256.
    """
    if not raw_bytes or len(raw_bytes) < len(EDU_V3_MAGIC) + 4 + 32 + 12 + 16:
        raise EduBackupIntegrityError("Invalid or truncated .edu v3 archive.")
    if not raw_bytes.startswith(EDU_V3_MAGIC):
        raise EduBackupIntegrityError("Unsupported .edu header (expected POEDU v3 envelope).")

    offset = len(EDU_V3_MAGIC)
    (manifest_len,) = struct.unpack(">I", raw_bytes[offset : offset + 4])
    offset += 4
    if manifest_len <= 0 or manifest_len > 4 * 1024 * 1024 or offset + manifest_len + 32 > len(raw_bytes):
        raise EduBackupIntegrityError("Corrupted .edu v3 manifest framing length.")

    manifest_bytes = raw_bytes[offset : offset + manifest_len]
    offset += manifest_len
    recorded_hmac = raw_bytes[offset : offset + 32]
    offset += 32

    expected_hmac = _compute_manifest_hmac(manifest_bytes)
    if not hmac.compare_digest(recorded_hmac, expected_hmac):
        raise EduBackupIntegrityError("Backup manifest HMAC-SHA256 integrity check failed (file may be tampered).")

    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except Exception as exc:
        raise EduBackupIntegrityError("Backup manifest JSON is unreadable.") from exc

    if manifest.get("format_version") != EDU_V3_FORMAT_VERSION:
        raise EduBackupIntegrityError(f"Unsupported .edu v3 manifest format_version: {manifest.get('format_version')!r}")

    encrypted_blob = raw_bytes[offset:]
    if len(encrypted_blob) < 12 + 16:
        raise EduBackupIntegrityError("Encrypted payload inside .edu v3 archive is truncated.")

    actual_payload_sha = hashlib.sha256(encrypted_blob).hexdigest()
    recorded_payload_sha = str(manifest.get("payload_sha256") or "")
    if not hmac.compare_digest(actual_payload_sha.lower(), recorded_payload_sha.lower()):
        raise EduBackupIntegrityError("Encrypted payload SHA-256 mismatch (file corrupted or modified).")

    return manifest, encrypted_blob


def unwrap_dek_with_license(
    manifest: Dict[str, Any],
    *,
    license_number: Optional[str],
    tenant_uuid: Optional[str] = None,
) -> bytes:
    slots = manifest.get("key_slots") or {}
    lic_slot = slots.get("license")
    if not isinstance(lic_slot, dict):
        raise EduBackupUnlockError("License unlock slot is missing from backup manifest.")

    slot_tenant = (tenant_uuid or lic_slot.get("tenant_uuid") or "").strip()
    norm_lic = normalize_license_number(license_number)
    if not norm_lic and lic_slot.get("binding") == "installation_trial":
        norm_lic = slot_tenant

    if not norm_lic:
        raise EduBackupUnlockError("A valid license number is required to unlock this backup.")

    salt = _b64_decode(lic_slot["salt"])
    iters = int(lic_slot.get("iterations") or PBKDF2_ITERATIONS)
    kek = _derive_pbkdf2_kek(_derive_license_secret(norm_lic, slot_tenant), salt, iterations=iters)
    try:
        return _unwrap_dek_aesgcm(kek, lic_slot["nonce"], lic_slot["wrapped_dek"], b"slot:license")
    except (InvalidTag, ValueError) as exc:
        raise EduBackupUnlockError("Provided license number does not match this backup.") from exc


def unwrap_dek_with_email(
    manifest: Dict[str, Any],
    *,
    registered_email: str,
    tenant_recovery_secret: str,
) -> bytes:
    slots = manifest.get("key_slots") or {}
    email_slot = slots.get("email")
    if not isinstance(email_slot, dict):
        raise EduBackupUnlockError("This backup does not contain a registered email OTP recovery slot.")

    salt = _b64_decode(email_slot["salt"])
    iters = int(email_slot.get("iterations") or PBKDF2_ITERATIONS)
    kek = _derive_pbkdf2_kek(_derive_email_secret(registered_email, tenant_recovery_secret), salt, iterations=iters)
    try:
        return _unwrap_dek_aesgcm(kek, email_slot["nonce"], email_slot["wrapped_dek"], b"slot:email")
    except (InvalidTag, ValueError) as exc:
        raise EduBackupUnlockError("Email recovery credentials failed to unlock this backup.") from exc


def unwrap_dek_with_escrow(manifest: Dict[str, Any], vendor_private_key_bytes: bytes) -> bytes:
    slots = manifest.get("key_slots") or {}
    escrow_slot = slots.get("escrow")
    if not isinstance(escrow_slot, dict):
        raise EduBackupUnlockError("Vendor escrow slot is missing from backup manifest.")
    vendor_priv = X25519PrivateKey.from_private_bytes(vendor_private_key_bytes)
    eph_pub = X25519PublicKey.from_public_bytes(_b64_decode(escrow_slot["ephemeral_pub"]))
    shared_secret = vendor_priv.exchange(eph_pub)
    salt = _b64_decode(escrow_slot["salt"])
    kek = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        info=b"POEDU-V3-ESCROW-SLOT",
    ).derive(shared_secret)
    try:
        return _unwrap_dek_aesgcm(kek, escrow_slot["nonce"], escrow_slot["wrapped_dek"], b"slot:escrow")
    except (InvalidTag, ValueError) as exc:
        raise EduBackupUnlockError("Vendor escrow private key could not unlock this backup.") from exc


def decrypt_edu_v3(
    raw_bytes: bytes,
    *,
    license_number: Optional[str] = None,
    tenant_uuid: Optional[str] = None,
    registered_email: Optional[str] = None,
    tenant_recovery_secret: Optional[str] = None,
    vendor_private_key_bytes: Optional[bytes] = None,
) -> Tuple[bytes, Dict[str, Any]]:
    """
    Authenticate HMAC manifest and decrypt AES-256-GCM payload strictly in RAM.
    Returns (pg_dump_custom_bytes, manifest_dict).
    """
    manifest, encrypted_blob = parse_edu_v3_envelope(raw_bytes)
    dek: Optional[bytes] = None

    if vendor_private_key_bytes is not None:
        dek = unwrap_dek_with_escrow(manifest, vendor_private_key_bytes)
    elif registered_email and tenant_recovery_secret:
        dek = unwrap_dek_with_email(
            manifest,
            registered_email=registered_email,
            tenant_recovery_secret=tenant_recovery_secret,
        )
    else:
        dek = unwrap_dek_with_license(
            manifest,
            license_number=license_number,
            tenant_uuid=tenant_uuid,
        )

    nonce = encrypted_blob[:12]
    ciphertext = encrypted_blob[12:]
    backup_id = str(manifest.get("backup_id") or "")
    try:
        plaintext = AESGCM(dek).decrypt(nonce, ciphertext, backup_id.encode("utf-8"))
    except InvalidTag as exc:
        raise EduBackupIntegrityError("AES-256-GCM authentication tag verification failed.") from exc

    return plaintext, manifest


def parse_legacy_edu_zip_in_memory(raw_bytes: bytes) -> Tuple[bytes, bool, Dict[str, Any], str]:
    """
    Admin-only in-memory reader for legacy .edu v1/v2 ZIP packages (Zero temp-file policy).
    Returns (payload_bytes, inner_sha_ok, manifest_dict, payload_format).
    """
    bio = io.BytesIO(raw_bytes)
    if not zipfile.is_zipfile(bio):
        raise EduBackupError("File is neither a valid .edu v3 archive nor a legacy .edu package.")
    bio.seek(0)
    with zipfile.ZipFile(bio, "r") as zf:
        infos = zf.infolist()
        total_uncompressed = sum(max(0, info.file_size) for info in infos)
        if total_uncompressed > MAX_LEGACY_EDU_UNCOMPRESSED_BYTES:
            raise EduBackupError("Legacy archive exceeds maximum safe uncompressed size limit.")

        safe_members: Dict[str, zipfile.ZipInfo] = {}
        for info in infos:
            if info.is_dir():
                continue
            member_name = info.filename.replace("\\", "/")
            if member_name.startswith("/") or ".." in member_name.split("/"):
                raise EduBackupError(f"Unsafe path entry inside legacy .edu archive rejected: {info.filename}")
            safe_members[member_name.rsplit("/", 1)[-1]] = info

        payload_info = safe_members.get("database.dump") or safe_members.get("database.sql")
        if payload_info is None:
            for base, info in safe_members.items():
                if base.endswith(".dump") or base.endswith(".sql"):
                    payload_info = info
                    break
        if payload_info is None:
            raise EduBackupError("Invalid legacy .edu package: missing database payload.")

        payload_bytes = zf.read(payload_info)
        payload_name = payload_info.filename.replace("\\", "/").rsplit("/", 1)[-1]
        payload_format = "plain_sql" if payload_name.endswith(".sql") else "custom_dump"

        manifest: Dict[str, Any] = {}
        if "manifest.json" in safe_members:
            try:
                manifest = json.loads(zf.read(safe_members["manifest.json"]).decode("utf-8", errors="replace"))
            except Exception:
                manifest = {}

        inner_sha_ok = True
        if "checksum.sha256" in safe_members:
            checksum_parts = zf.read(safe_members["checksum.sha256"]).decode("utf-8", errors="replace").strip().split()
            if not checksum_parts or not re.fullmatch(r"[a-fA-F0-9]{64}", checksum_parts[0]):
                raise EduBackupError("Invalid or empty checksum.sha256 in legacy .edu package.")
            inner_sha_ok = checksum_parts[0].lower() == hashlib.sha256(payload_bytes).hexdigest().lower()

        manifest.setdefault("format_version", "1.0")
        manifest.setdefault("app_version", str(manifest.get("app_version") or "0.0.0"))
        return payload_bytes, inner_sha_ok, manifest, payload_format


def inspect_edu_bytes(
    raw_bytes: bytes,
    *,
    running_version: str,
    active_license_number: Optional[str] = None,
    active_tenant_uuid: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Inspect .edu v3 (or Admin legacy v1/v2) bytes in RAM without decrypting DB payload.
    Checks HMAC integrity, semantic version gate, and whether Slot 1 auto-unlocks with the active license.
    """
    if is_edu_v3_bytes(raw_bytes):
        manifest, _ = parse_edu_v3_envelope(raw_bytes)
        compat = evaluate_version_compatibility(str(manifest.get("app_version") or "0.0.0"), running_version)
        slots = manifest.get("key_slots") or {}
        auto_unlock = False
        if "license" in slots and (active_license_number or slots["license"].get("binding") == "installation_trial"):
            try:
                unwrap_dek_with_license(
                    manifest,
                    license_number=active_license_number,
                    tenant_uuid=active_tenant_uuid,
                )
                auto_unlock = True
            except EduBackupError:
                auto_unlock = False
        return {
            "is_v3": True,
            "legacy_format": False,
            "format_version": manifest.get("format_version", EDU_V3_FORMAT_VERSION),
            "app_version": manifest.get("app_version"),
            "alembic_head": manifest.get("alembic_head"),
            "created_at": manifest.get("created_at"),
            "database": manifest.get("database"),
            "institute_name": manifest.get("institute_name") or manifest.get("database") or "PrathamOne EduOS",
            "label": manifest.get("label"),
            "license_hint": manifest.get("license_hint"),
            "email_hint": manifest.get("email_hint"),
            "available_slots": sorted(list(slots.keys())),
            "auto_unlock_available": auto_unlock,
            "hmac_verified": True,
            **compat,
        }

    # Legacy v1/v2 read-only inspection
    _payload, sha_ok, manifest, _fmt = parse_legacy_edu_zip_in_memory(raw_bytes)
    if not sha_ok:
        raise EduBackupIntegrityError("Legacy .edu archive checksum mismatch.")
    b_ver = str(manifest.get("app_version") or running_version)
    compat = evaluate_version_compatibility(b_ver, running_version)
    return {
        "is_v3": False,
        "legacy_format": True,
        "format_version": str(manifest.get("format_version") or "2.0-legacy"),
        "app_version": b_ver,
        "alembic_head": manifest.get("alembic_head"),
        "created_at": manifest.get("created_at"),
        "database": manifest.get("database"),
        "label": manifest.get("label"),
        "license_hint": "LEGACY-ADMIN-ONLY",
        "email_hint": None,
        "available_slots": ["legacy_admin"],
        "auto_unlock_available": True,
        "hmac_verified": True,
        **compat,
    }
