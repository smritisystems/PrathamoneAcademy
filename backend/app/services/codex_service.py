# /**
#  * @file        codex_service.py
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
#  * @created     2026-11-06
#  * @updated     2026-12-04
#  *
#  * @description Comprehensive domain service for CodeX configurable feature activation, digit-to-symbol encoding, and scope precedence resolution.
#  */

import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, desc, and_, or_, func

from app.core.config import settings
from app.models.codex import (
    CodexConfig, CodexMappingProfile, CodexMappingVersion,
    CodexScopeAssignment, CodexAuditLog, CodexTemporaryToken
)
from app.models.user import User
from app.models.staff import StaffProfile

# Authoritative baseline default digit-to-symbol bijective mapping
DEFAULT_DIGIT_MAP: Dict[str, str] = {
    "0": "Q",
    "1": "A",
    "2": "Z",
    "3": "M",
    "4": "K",
    "5": "P",
    "6": "X",
    "7": "B",
    "8": "T",
    "9": "R",
}


def validate_digit_map(digit_map: Dict[str, str]) -> Tuple[bool, Optional[str]]:
    """
    Validates that a mapping dictionary has exactly 10 distinct, valid single symbols
    for digits '0' through '9'. Enforces bijectivity.
    """
    if not isinstance(digit_map, dict):
        return False, "Mapping must be a valid JSON dictionary."
    
    expected_digits = {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9"}
    if set(digit_map.keys()) != expected_digits:
        missing = expected_digits - set(digit_map.keys())
        extra = set(digit_map.keys()) - expected_digits
        return False, f"Mapping keys must be digits 0-9. Missing: {missing}, Extra: {extra}"

    symbols = [str(v).strip().upper() for v in digit_map.values()]
    
    # Check for empty symbols
    for digit, sym in digit_map.items():
        if not sym or len(str(sym).strip()) == 0:
            return False, f"Digit '{digit}' has an empty symbol mapping."
        if len(str(sym).strip()) > 2:
            return False, f"Symbol for digit '{digit}' must be at most 2 characters (preferred 1 character)."

    # Enforce bijective uniqueness
    if len(set(symbols)) != 10:
        duplicates = [s for s in symbols if symbols.count(s) > 1]
        return False, f"Mapping symbols must be unique. Duplicated symbols: {list(set(duplicates))}"

    return True, None


def encode_numeric_value(
    value: Any,
    digit_map: Dict[str, str],
    prefix: str = "CX-",
    suffix: str = "",
    decimal_symbol: str = ".",
    negative_symbol: str = "-",
) -> str:
    """
    Encodes any numeric value into its mapped alphabet representation.
    Supports negative values, decimals, and optional prefix/suffix.
    Example: 1250 -> 'CX-AZPQ'
    """
    if value is None:
        return ""

    val_str = str(value).strip().replace(",", "")
    is_negative = val_str.startswith("-")
    if is_negative:
        val_str = val_str[1:]

    parts = val_str.split(".")
    integer_part = parts[0]
    decimal_part = parts[1] if len(parts) > 1 else None

    # Map integer digits
    encoded_int = "".join(digit_map.get(d, d) for d in integer_part if d.isdigit())

    # Map decimal digits if present
    if decimal_part is not None:
        encoded_dec = "".join(digit_map.get(d, d) for d in decimal_part if d.isdigit())
        encoded_core = f"{encoded_int}{decimal_symbol}{encoded_dec}"
    else:
        encoded_core = encoded_int

    result = f"{prefix}{encoded_core}{suffix}"
    if is_negative:
        result = f"{negative_symbol}{result}"

    return result


def encode_phone_value(
    raw_phone: Optional[str],
    digit_map: Dict[str, str],
    prefix: str = "CX-",
    suffix: str = "",
) -> str:
    """
    Encode a phone string into a bijective CodeX symbol token (e.g., '+91 9876543210' -> 'CX-...').
    Preserves all digits in order (using trailing 10 digits when prefixed with Indian '91') so
    decode_coded_digits reverses back accurately without precision loss.
    """
    if not raw_phone:
        return ""
    digits = "".join(ch for ch in str(raw_phone) if ch.isdigit())
    if not digits:
        return ""
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    encoded_digits = "".join(digit_map.get(d, d) for d in digits)
    return f"{prefix}{encoded_digits}{suffix}"


def format_decoded_phone(digits_str: str) -> str:
    """Format decoded phone digits cleanly without currency prefixes."""
    clean = "".join(ch for ch in (digits_str or "") if ch.isdigit())
    if not clean:
        return ""
    if len(clean) == 10:
        return f"+91 {clean}"
    if len(clean) == 12 and clean.startswith("91"):
        return f"+91 {clean[2:]}"
    return clean


def decode_coded_digits(
    coded_str: str,
    digit_map: Dict[str, str],
    prefix: str = "CX-",
    suffix: str = "",
    decimal_symbol: str = ".",
    negative_symbol: str = "-",
) -> Tuple[Optional[str], Optional[str]]:
    """
    Reverses an encoded CodeX symbol string back to its exact reconstructed digit/decimal string.
    Preserves leading zeros (essential for phone numbers and identifiers).
    """
    if not coded_str or not isinstance(coded_str, str):
        return None, "Invalid or empty code string."

    s = coded_str.strip()

    is_negative = False
    if negative_symbol and s.startswith(negative_symbol):
        is_negative = True
        s = s[len(negative_symbol):]

    if prefix and s.startswith(prefix):
        s = s[len(prefix):]
    if suffix and s.endswith(suffix):
        s = s[:-len(suffix)]

    inverted_map = {str(sym).strip().upper(): digit for digit, sym in digit_map.items()}
    parts = s.split(decimal_symbol) if decimal_symbol else [s]
    int_str = parts[0]
    dec_str = parts[1] if len(parts) > 1 else None

    def _decode_segment(seg: str, label: str) -> Tuple[Optional[str], Optional[str]]:
        chars: List[str] = []
        idx = 0
        seg_upper = seg.upper()
        while idx < len(seg_upper):
            if idx + 2 <= len(seg_upper) and seg_upper[idx:idx + 2] in inverted_map:
                chars.append(inverted_map[seg_upper[idx:idx + 2]])
                idx += 2
            elif seg_upper[idx:idx + 1] in inverted_map:
                chars.append(inverted_map[seg_upper[idx:idx + 1]])
                idx += 1
            else:
                return None, f"Unrecognized {label}symbol '{seg_upper[idx]}' in code."
        return "".join(chars), None

    decoded_int, err_int = _decode_segment(int_str, "")
    if err_int is not None:
        return None, err_int
    decoded_int = decoded_int or "0"

    if dec_str is not None:
        decoded_dec, err_dec = _decode_segment(dec_str, "decimal ")
        if err_dec is not None:
            return None, err_dec
        reconstructed = f"{decoded_int}.{decoded_dec}"
    else:
        reconstructed = decoded_int

    if is_negative:
        reconstructed = f"-{reconstructed}"
    return reconstructed, None


def decode_coded_value(
    coded_str: str,
    digit_map: Dict[str, str],
    prefix: str = "CX-",
    suffix: str = "",
    decimal_symbol: str = ".",
    negative_symbol: str = "-",
) -> Tuple[Optional[float], Optional[str]]:
    """
    Reverses an encoded alphabet code back to its original numeric representation.
    Example: 'CX-AZPQ' -> 1250.0
    """
    decoded_numeric_str, err = decode_coded_digits(
        coded_str=coded_str,
        digit_map=digit_map,
        prefix=prefix,
        suffix=suffix,
        decimal_symbol=decimal_symbol,
        negative_symbol=negative_symbol,
    )
    if err or decoded_numeric_str is None:
        return None, err

    try:
        return float(decoded_numeric_str), None
    except ValueError:
        return None, f"Failed to parse numeric value from reconstructed string '{decoded_numeric_str}'."


class CodeXService:
    # In-memory brute-force tracker for PIN decoder attempts: { key: {"attempts": int, "locked_until": datetime} }
    _decode_attempts: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def get_lockout_status(cls, key: str) -> Tuple[bool, int]:
        """
        Checks if a key (e.g. 'inst:user_id') is currently locked out from decoding.
        Returns: (is_locked, remaining_lockout_seconds)
        """
        now = datetime.now(timezone.utc)
        record = cls._decode_attempts.get(key)
        if not record:
            return False, 0
        locked_until = record.get("locked_until")
        if locked_until:
            if now < locked_until:
                remaining = int((locked_until - now).total_seconds())
                return True, max(1, remaining)
            else:
                cls._decode_attempts.pop(key, None)
                return False, 0
        return False, 0

    @classmethod
    def record_failed_attempt(cls, key: str, max_attempts: int, lockout_seconds: int) -> Tuple[int, bool, int]:
        """
        Records a failed PIN attempt.
        Returns: (remaining_attempts, is_now_locked, lockout_seconds)
        """
        now = datetime.now(timezone.utc)
        record = cls._decode_attempts.setdefault(key, {"attempts": 0, "locked_until": None})
        record["attempts"] += 1
        current = record["attempts"]
        if current >= max_attempts:
            locked_until = now + timedelta(seconds=lockout_seconds)
            record["locked_until"] = locked_until
            return 0, True, lockout_seconds
        remaining = max_attempts - current
        return remaining, False, 0

    @classmethod
    @classmethod
    def reset_failed_attempts(cls, key: str) -> None:
        """Resets failed attempt tracking upon successful authentication."""
        cls._decode_attempts.pop(key, None)

    @classmethod
    async def get_lockout_status_persistent(
        cls,
        db: AsyncSession,
        institution_id: int,
        user_id: int,
        max_attempts: int,
        lockout_seconds: int,
    ) -> Tuple[bool, int, int]:
        """
        Determines PIN decoder lockout status with database-level multi-worker persistence.
        Queries the persistent codex_audit_logs ledger so lockout state survives backend restarts
        and is synchronized across multiple Uvicorn worker processes.
        Returns: (is_locked, remaining_lockout_seconds, remaining_attempts)
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=lockout_seconds)

        # 1. Fetch timestamp of most recent decode_success or decode_reset
        last_success_stmt = (
            select(func.max(CodexAuditLog.created_at))
            .where(
                CodexAuditLog.institution_id == institution_id,
                CodexAuditLog.user_id == user_id,
                CodexAuditLog.action.in_(["decode_success", "decode_reset"]),
            )
        )
        last_success_time = (await db.execute(last_success_stmt)).scalar()

        # 2. Count failures within lockout_seconds and after last_success_time
        failure_stmt = (
            select(
                func.count(CodexAuditLog.id),
                func.max(CodexAuditLog.created_at)
            )
            .where(
                CodexAuditLog.institution_id == institution_id,
                CodexAuditLog.user_id == user_id,
                CodexAuditLog.action == "decode_pin_failure",
                CodexAuditLog.created_at >= cutoff,
            )
        )
        if last_success_time:
            failure_stmt = failure_stmt.where(CodexAuditLog.created_at > last_success_time)

        res = (await db.execute(failure_stmt)).one()
        failed_count, last_failure_time = res[0] or 0, res[1]

        if failed_count >= max_attempts and last_failure_time:
            elapsed = int((now - last_failure_time).total_seconds())
            remaining = lockout_seconds - elapsed
            if remaining > 0:
                return True, remaining, 0

        remaining_attempts = max(0, max_attempts - failed_count)
        return False, 0, remaining_attempts

    @classmethod
    async def reset_failed_attempts_persistent(
        cls,
        db: AsyncSession,
        institution_id: int,
        user: Optional[User],
    ) -> None:
        """
        Persistently resets failed PIN attempt tracking across all workers by writing a decode_reset event.
        """
        if user:
            await cls.log_audit(
                db=db,
                institution_id=institution_id,
                action="decode_reset",
                entity_type="code",
                details={"reason": "Explicit attempt counter reset."},
                user=user,
                status="success",
            )

    @classmethod
    async def apply_financial_masking(
        cls,
        db: AsyncSession,
        institution_id: int,
        user: Optional[User],
        data: Dict[str, Any],
        numeric_fields: List[str],
        module: str = "general",
    ) -> Dict[str, Any]:
        """
        Applies CodeX presentation or access control masking on a financial dictionary payload.
        - 'coded_only': Masks actual raw numeric values (sets to None/null) and injects coded string.
          Sets is_masked=True and populates _masked_fields so clients distinguish masked figures from genuine 0.0 amounts.
        - 'both': Retains raw numeric value (and genuine zeros) AND injects coded string. Sets is_masked=False.
        - 'actual_only' / disabled: Retains raw numeric values unchanged. Sets is_masked=False.
        """
        scope_res = await cls.resolve_scope(db, institution_id, user, module=module)
        is_active = scope_res.get("is_enabled", False)
        mode = scope_res.get("visibility_mode", "actual_only")

        if not is_active or mode == "disabled":
            data["is_masked"] = False
            data["_masked_fields"] = []
            data["_codex"] = {
                "is_enabled": False,
                "visibility_mode": "disabled",
                "can_decode": False,
                "is_masked": False,
            }
            return data

        if mode == "actual_only":
            data["is_masked"] = False
            data["_masked_fields"] = []
            data["_codex"] = {
                "is_enabled": True,
                "visibility_mode": "actual_only",
                "can_decode": scope_res.get("can_decode", False),
                "is_masked": False,
            }
            return data

        profile = await cls.get_default_profile(db, institution_id)
        digit_map = json.loads(profile.digit_map)

        is_coded_only = (mode == "coded_only")
        masked_list: List[str] = []

        for field in numeric_fields:
            if field in data and data[field] is not None:
                val = data[field]
                coded_str = encode_numeric_value(
                    val,
                    digit_map=digit_map,
                    prefix=profile.prefix or "CX-",
                    suffix=profile.suffix or "",
                    decimal_symbol=profile.decimal_symbol or ".",
                    negative_symbol=profile.negative_symbol or "-",
                )
                data[f"{field}_coded"] = coded_str
                if is_coded_only:
                    # Sanitize raw amount to None (null) so unauthorized actual values are NEVER sent over the wire
                    # and genuine zero (0.0) transactions remain distinguishable from masked values.
                    data[field] = None
                    masked_list.append(field)

        data["is_masked"] = is_coded_only
        data["_masked_fields"] = masked_list
        data["_codex"] = {
            "is_enabled": True,
            "visibility_mode": mode,
            "can_decode": scope_res.get("can_decode", False),
            "is_masked": is_coded_only,
            "masked_fields": masked_list,
            "profile_code": profile.profile_code,
            "version": profile.version,
        }
        return data

    @classmethod
    async def mask_records_list(
        cls,
        db: AsyncSession,
        institution_id: int,
        user: Optional[User],
        records: List[Dict[str, Any]],
        numeric_fields: List[str],
        module: str = "general",
    ) -> List[Dict[str, Any]]:
        """
        Batch masks a list of financial records according to the user's CodeX visibility mode.
        """
        scope_res = await cls.resolve_scope(db, institution_id, user, module=module)
        is_active = scope_res.get("is_enabled", False)
        mode = scope_res.get("visibility_mode", "actual_only")

        if not is_active or mode in ("actual_only", "disabled"):
            for rec in records:
                rec["is_masked"] = False
                rec["_masked_fields"] = []
            return records

        profile = await cls.get_default_profile(db, institution_id)
        digit_map = json.loads(profile.digit_map)
        is_coded_only = (mode == "coded_only")

        for rec in records:
            rec["is_masked"] = is_coded_only
            m_fields: List[str] = []
            for field in numeric_fields:
                if field in rec and rec[field] is not None:
                    val = rec[field]
                    coded_str = encode_numeric_value(
                        val,
                        digit_map=digit_map,
                        prefix=profile.prefix or "CX-",
                        suffix=profile.suffix or "",
                        decimal_symbol=profile.decimal_symbol or ".",
                        negative_symbol=profile.negative_symbol or "-",
                    )
                    rec[f"{field}_coded"] = coded_str
                    if is_coded_only:
                        rec[field] = None
                        m_fields.append(field)
            rec["_masked_fields"] = m_fields
        return records

    @staticmethod
    def _apply_phone_fields(
        record: Dict[str, Any],
        *,
        phone_fields: List[str],
        mode: str,
        digit_map: Optional[Dict[str, str]],
        prefix: str,
        suffix: str,
        codex_meta: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Apply single-record CodeX phone privacy masking in place without touching non-phone fields."""
        hide_raw = mode in ("coded_only", "hidden")
        emit_code = mode in ("coded_only", "both") and bool(digit_map)
        masked_list: List[str] = []

        for field in phone_fields:
            raw_val = record.get(field)
            if raw_val:
                if emit_code and digit_map is not None:
                    record[f"{field}_coded"] = encode_phone_value(
                        str(raw_val),
                        digit_map=digit_map,
                        prefix=prefix,
                        suffix=suffix,
                    )
                else:
                    record[f"{field}_coded"] = None
                if hide_raw:
                    record[field] = None
                    masked_list.append(field)
            else:
                record.setdefault(f"{field}_coded", None)

        record["phone_masked"] = bool(hide_raw and masked_list)
        record["_codex_phone"] = {**codex_meta, "is_masked": hide_raw, "masked_fields": masked_list}
        return record

    @classmethod
    async def mask_phone_records(
        cls,
        db: AsyncSession,
        institution_id: int,
        user: Optional[User],
        records: List[Dict[str, Any]],
        phone_fields: List[str],
        module: str = "crm",
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Batch-applies CodeX phone privacy masking (CX- bijective cipher or hidden mode) to CRM records.
        Returns (masked_records, codex_meta) so callers can propagate scope status cleanly.
        """
        scope_res = await cls.resolve_scope(db, institution_id, user, module=module)
        is_active = bool(scope_res.get("is_enabled", False))
        mode = scope_res.get("visibility_mode", "actual_only")
        can_decode = bool(scope_res.get("can_decode", False))

        if not is_active or mode in ("actual_only", "disabled"):
            codex_meta = {
                "is_enabled": is_active,
                "visibility_mode": mode if is_active else "disabled",
                "can_decode": can_decode if is_active else False,
                "is_masked": False,
            }
            for rec in records:
                rec["phone_masked"] = False
                for field in phone_fields:
                    rec.setdefault(f"{field}_coded", None)
                rec["_codex_phone"] = codex_meta
            return records, codex_meta

        profile = await cls.get_default_profile(db, institution_id)
        digit_map = json.loads(profile.digit_map) if profile else DEFAULT_DIGIT_MAP
        prefix = (profile.prefix if profile else None) or "CX-"
        suffix = (profile.suffix if profile else None) or ""
        is_hide_raw = mode in ("coded_only", "hidden")

        codex_meta = {
            "is_enabled": True,
            "visibility_mode": mode,
            "can_decode": can_decode,
            "is_masked": is_hide_raw,
            "profile_code": profile.profile_code if profile else "DEFAULT",
            "version": profile.version if profile else 1,
        }
        for rec in records:
            cls._apply_phone_fields(
                rec,
                phone_fields=phone_fields,
                mode=mode,
                digit_map=digit_map,
                prefix=prefix,
                suffix=suffix,
                codex_meta=codex_meta,
            )
        return records, codex_meta

    @staticmethod
    async def get_config(db: AsyncSession, institution_id: int) -> CodexConfig:
        """
        Retrieves or initializes the institution's CodeX configuration.
        MANDATORY SYSTEM DEFAULT: is_master_enabled is always initialized to FALSE.
        """
        stmt = select(CodexConfig).where(CodexConfig.institution_id == institution_id)
        res = await db.execute(stmt)
        config = res.scalar_one_or_none()
        if not config:
            # Verify institution exists before persisting to avoid FK violation
            from app.models.institution import Institution
            inst_row = (await db.execute(select(Institution.id).where(Institution.id == institution_id))).scalar_one_or_none()
            if not inst_row:
                return CodexConfig(
                    institution_id=institution_id,
                    is_master_enabled=False,
                    feature_show_actual_amount=True,
                )
            config = CodexConfig(
                institution_id=institution_id,
                is_master_enabled=False,  # MANDATORY DEFAULT: DISABLED
                feature_numeric_to_alphabet=False,
                feature_alphabet_to_numeric=False,
                feature_custom_alphabet_mapping=False,
                feature_multiple_mapping_profiles=False,
                feature_mapping_version_history=False,
                feature_hide_actual_amount=False,
                feature_show_actual_amount=True,
                feature_show_both=False,
                feature_qr_generation=False,
                feature_mobile_decoder=False,
                feature_offline_decoder=False,
                feature_copy_share_code=False,
                feature_expiry_codes=False,
                feature_pin_protected_decoding=False,
                app_selling_price=False,
                app_purchase_cost=False,
                app_salary_payroll=False,
                app_commission=False,
                app_discounts=False,
                app_customer_specific_values=False,
                app_internal_reference_values=False,
                app_fee_structures=False,
                decoder_expiry_seconds=300,
                max_decoding_attempts=5,
            )
            db.add(config)
            await db.commit()
            await db.refresh(config)
        return config

    @staticmethod
    async def get_default_profile(db: AsyncSession, institution_id: int) -> CodexMappingProfile:
        """
        Retrieves or creates the primary bijective mapping profile for the institution.
        """
        stmt = select(CodexMappingProfile).where(
            CodexMappingProfile.institution_id == institution_id,
            CodexMappingProfile.is_default == True,
            CodexMappingProfile.is_active == True,
        )
        res = await db.execute(stmt)
        profile = res.scalar_one_or_none()

        if not profile:
            # Fallback to any active profile
            stmt_any = select(CodexMappingProfile).where(
                CodexMappingProfile.institution_id == institution_id,
                CodexMappingProfile.is_active == True,
            ).order_by(CodexMappingProfile.id.asc())
            res_any = await db.execute(stmt_any)
            profile = res_any.scalar_one_or_none()

        if not profile:
            # Verify institution exists before persisting to avoid FK violation
            from app.models.institution import Institution
            inst_row = (await db.execute(select(Institution.id).where(Institution.id == institution_id))).scalar_one_or_none()
            if not inst_row:
                return CodexMappingProfile(
                    id=0,
                    institution_id=institution_id,
                    profile_code="DEFAULT",
                    name="Standard AITDL CodeX Alphabet",
                    description="Default 0-9 bijective alphabet mapping profile for PrathamOne EduOS.",
                    version=1,
                    digit_map=json.dumps(DEFAULT_DIGIT_MAP),
                    decimal_symbol=".",
                    negative_symbol="-",
                    prefix="CX-",
                    suffix="",
                    is_active=True,
                    is_default=True,
                )

            # Initialize default baseline profile
            profile = CodexMappingProfile(
                institution_id=institution_id,
                profile_code="DEFAULT",
                name="Standard AITDL CodeX Alphabet",
                description="Default 0-9 bijective alphabet mapping profile for PrathamOne EduOS.",
                version=1,
                digit_map=json.dumps(DEFAULT_DIGIT_MAP),
                decimal_symbol=".",
                negative_symbol="-",
                prefix="CX-",
                suffix="",
                is_active=True,
                is_default=True,
            )
            db.add(profile)
            await db.commit()
            await db.refresh(profile)

            # Store version 1 snapshot
            v1 = CodexMappingVersion(
                profile_id=profile.id,
                version=1,
                digit_map=profile.digit_map,
                decimal_symbol=profile.decimal_symbol,
                negative_symbol=profile.negative_symbol,
                prefix=profile.prefix,
                suffix=profile.suffix,
                change_reason="Initial system baseline mapping profile.",
            )
            db.add(v1)
            await db.commit()

        return profile

    @staticmethod
    async def update_mapping_profile(
        db: AsyncSession,
        profile_id: int,
        name: str,
        digit_map: Dict[str, str],
        decimal_symbol: str,
        negative_symbol: str,
        prefix: str,
        suffix: str,
        change_reason: str,
        user_id: Optional[int] = None,
    ) -> CodexMappingProfile:
        """
        Updates a mapping profile and creates an immutable version snapshot.
        Preserves backward compatibility for historical decode operations.
        """
        valid, err = validate_digit_map(digit_map)
        if not valid:
            raise ValueError(err)

        stmt = select(CodexMappingProfile).where(CodexMappingProfile.id == profile_id)
        res = await db.execute(stmt)
        profile = res.scalar_one_or_none()
        if not profile:
            raise ValueError(f"Mapping profile with ID {profile_id} not found.")

        # Increment version
        new_version = profile.version + 1
        profile.name = name
        profile.version = new_version
        profile.digit_map = json.dumps(digit_map)
        profile.decimal_symbol = decimal_symbol or "."
        profile.negative_symbol = negative_symbol or "-"
        profile.prefix = prefix or ""
        profile.suffix = suffix or ""
        profile.updated_at = datetime.now(timezone.utc)

        # Create historical snapshot
        version_record = CodexMappingVersion(
            profile_id=profile.id,
            version=new_version,
            digit_map=profile.digit_map,
            decimal_symbol=profile.decimal_symbol,
            negative_symbol=profile.negative_symbol,
            prefix=profile.prefix,
            suffix=profile.suffix,
            change_reason=change_reason or f"Updated mapping profile to version {new_version}.",
            created_by_id=user_id,
        )
        db.add(version_record)
        await db.commit()
        await db.refresh(profile)
        return profile

    @staticmethod
    async def rollback_profile_version(
        db: AsyncSession,
        profile_id: int,
        target_version: int,
        user_id: Optional[int] = None,
    ) -> CodexMappingProfile:
        """
        Rolls back a mapping profile to a previous version snapshot while maintaining version audit trail.
        """
        stmt = select(CodexMappingVersion).where(
            CodexMappingVersion.profile_id == profile_id,
            CodexMappingVersion.version == target_version,
        )
        res = await db.execute(stmt)
        snapshot = res.scalar_one_or_none()
        if not snapshot:
            raise ValueError(f"Version {target_version} for profile {profile_id} not found.")

        target_digit_map = json.loads(snapshot.digit_map)
        return await CodeXService.update_mapping_profile(
            db=db,
            profile_id=profile_id,
            name=f"Profile (Restored v{target_version})",
            digit_map=target_digit_map,
            decimal_symbol=snapshot.decimal_symbol,
            negative_symbol=snapshot.negative_symbol,
            prefix=snapshot.prefix,
            suffix=snapshot.suffix,
            change_reason=f"Administrative rollback to version {target_version}.",
            user_id=user_id,
        )

    @staticmethod
    async def resolve_scope(
        db: AsyncSession,
        institution_id: int,
        user: Optional[User],
        module: str = "general",
    ) -> Dict[str, Any]:
        """
        Resolves CodeX activation and visibility mode based on strict precedence rules:
        1. Mandatory Security Restrictions & System Default
        2. Business Configuration (is_master_enabled)
        3. Department Override (from StaffProfile)
        4. Role Override
        5. User Override
        A more restrictive rule always overrides a permissive one.
        """
        # Step 1: System Default Policy & Master Business Config (read-only on hot path; never INSERT+COMMIT during GETs)
        cfg_res = await db.execute(select(CodexConfig).where(CodexConfig.institution_id == institution_id))
        config = cfg_res.scalar_one_or_none()
        if not config or not config.is_master_enabled:
            return {
                "is_enabled": False,
                "visibility_mode": "actual_only",
                "can_decode": False,
                "can_generate_qr": False,
                "allowed_modules": [],
                "reason": "CodeX is DISABLED for this business (System Default: OFF).",
            }

        # If user is not authenticated or system call, apply the business configuration default
        if not user:
            default_mode = "actual_only"
            if config.feature_hide_actual_amount:
                default_mode = "coded_only"
            elif config.feature_show_both:
                default_mode = "both"

            return {
                "is_enabled": True,
                "visibility_mode": default_mode,
                "can_decode": False,
                "can_generate_qr": False,
                "allowed_modules": ["all"],
                "reason": f"Default business visibility for unauthenticated/system call ({default_mode}).",
            }

        # Step 2: Fetch all scope assignments for this institution
        stmt = select(CodexScopeAssignment).where(CodexScopeAssignment.institution_id == institution_id)
        res = await db.execute(stmt)
        scopes = res.scalars().all()

        user_scope = next((s for s in scopes if s.scope_type == "user" and s.scope_target == str(user.id)), None)
        role_scope = next((s for s in scopes if s.scope_type == "role" and s.scope_target.lower() == user.role.lower()), None)

        # Department scope
        dept_scope = None
        stmt_staff = select(StaffProfile).where(StaffProfile.user_id == user.id)
        staff_res = await db.execute(stmt_staff)
        staff_prof = staff_res.scalar_one_or_none()
        if staff_prof and staff_prof.department:
            dept_scope = next((s for s in scopes if s.scope_type == "department" and s.scope_target.lower() == staff_prof.department.lower()), None)

        business_scope = next((s for s in scopes if s.scope_type == "business"), None)

        # Precedence evaluation: User > Role > Dept > Business
        active_scope = user_scope or role_scope or dept_scope or business_scope

        if not active_scope:
            default_mode = "actual_only"
            if config.feature_hide_actual_amount:
                default_mode = "coded_only"
            elif config.feature_show_both:
                default_mode = "both"

            return {
                "is_enabled": True,
                "visibility_mode": default_mode,
                "can_decode": True,
                "can_generate_qr": config.feature_qr_generation,
                "allowed_modules": ["all"],
                "reason": f"Default business visibility ({default_mode}).",
            }

        # Check module restriction
        allowed_mods = json.loads(active_scope.allowed_modules or "[]")
        if allowed_mods and "all" not in allowed_mods and module not in allowed_mods:
            return {
                "is_enabled": False,
                "visibility_mode": "actual_only",
                "can_decode": False,
                "can_generate_qr": False,
                "allowed_modules": allowed_mods,
                "reason": f"Module '{module}' not included in CodeX scope assignment.",
            }

        return {
            "is_enabled": active_scope.visibility_mode != "disabled",
            "visibility_mode": active_scope.visibility_mode,
            "can_decode": active_scope.can_decode,
            "can_generate_qr": active_scope.can_generate_qr,
            "allowed_modules": allowed_mods,
            "scope_applied": active_scope.scope_type,
            "reason": f"Resolved via {active_scope.scope_type} scope ({active_scope.scope_target}).",
        }

    @staticmethod
    def hash_pin(pin: str) -> str:
        """Hashes a PIN securely using SHA-256."""
        return hashlib.sha256(pin.encode("utf-8")).hexdigest()

    @staticmethod
    def verify_pin(provided_pin: str, stored_hash: Optional[str]) -> bool:
        """Verifies a plain text PIN against stored hash."""
        if not stored_hash:
            return True  # No PIN configured
        return hashlib.sha256(provided_pin.encode("utf-8")).hexdigest() == stored_hash

    @staticmethod
    async def create_temporary_token(
        db: AsyncSession,
        institution_id: int,
        encoded_payload: str,
        actual_val: Any,
        duration_seconds: int = 300,
        requires_pin: bool = False,
        user_id: Optional[int] = None,
    ) -> CodexTemporaryToken:
        """
        Creates a time-limited ephemeral token for QR code distribution and on-demand decoding.
        """
        token_str = secrets.token_urlsafe(32)
        val_hash = hashlib.sha256(str(actual_val).encode("utf-8")).hexdigest() if actual_val is not None else None
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=duration_seconds)

        token_record = CodexTemporaryToken(
            institution_id=institution_id,
            token=token_str,
            encoded_payload=encoded_payload,
            actual_value_hash=val_hash,
            expires_at=expires_at,
            requires_pin=requires_pin,
            created_by_id=user_id,
        )
        db.add(token_record)
        await db.commit()
        await db.refresh(token_record)
        return token_record

    @staticmethod
    async def log_audit(
        db: AsyncSession,
        institution_id: int,
        action: str,
        entity_type: str,
        details: Optional[Dict[str, Any]] = None,
        user: Optional[User] = None,
        entity_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        status: str = "success",
    ) -> CodexAuditLog:
        """
        Records an append-only security audit log entry for CodeX operations.
        """
        log_entry = CodexAuditLog(
            institution_id=institution_id,
            user_id=user.id if user else None,
            user_name=user.full_name if user else "System",
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=json.dumps(details) if details else None,
            ip_address=ip_address,
            user_agent=user_agent,
            status=status,
        )
        db.add(log_entry)
        await db.commit()
        return log_entry

