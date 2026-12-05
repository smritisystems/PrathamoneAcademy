# /**
#  * @file        config.py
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
#  * @created     2026-11-03
#  * @updated     2026-12-05
#  *
#  * @description Global application settings, environment variables, security secrets, and CORS policies.
#  */

import hashlib
import os
from pydantic import model_validator
from pydantic_settings import BaseSettings
from typing import Any, List
import json
import sys

_EXPLICIT_ENV_FILE = os.getenv("PRATHAM_ENV_FILE", "").strip()


def _cy_probe() -> None:
    """Marker callable whose runtime type covers Cython cyfunction in Pydantic ignored_types."""
    return None


def detect_default_runtime_target() -> str:
    """Resolve default deployment target: 'desktop' when frozen/compiled, 'hosted' otherwise."""
    explicit = os.getenv("APP_RUNTIME_TARGET", "").strip().lower()
    if explicit in {"desktop", "hosted"}:
        return explicit
    main_mod = sys.modules.get("__main__")
    is_compiled_main = bool(main_mod and hasattr(main_mod, "__compiled__"))
    is_frozen = bool(getattr(sys, "frozen", False)) or "__compiled__" in globals() or is_compiled_main
    exe_name = os.path.basename(getattr(sys, "executable", "") or "").lower()
    is_bundled_exe = exe_name.startswith("prathamone_backend") or bool(os.getenv("PRATHAM_DESKTOP_TOKEN", "").strip())
    return "desktop" if (is_frozen or is_bundled_exe) else "hosted"


_INSECURE_DEFAULT = "changeme-in-production-use-long-random-string"
_INSECURE_SECRETS = {
    _INSECURE_DEFAULT,
    "REPLACE_WITH_RANDOM_64_CHAR_HEX_SECRET",
}
_INSECURE_SECRET_HASHES = {
    "2e4735dc199a4f5933d6537f39d1a98d0445dbfdb22683851bb3a64e4cf61bb",
}

PRODUCT_APP_ICON_URL = "/artwork/16112026/001/path8-5-8.png"


class Settings(BaseSettings):
    DATABASE_URL: str = ""
    SECRET_KEY: str = _INSECURE_DEFAULT
    ALGORITHM: str = "HS256"
    # Shortened from 24 h to 60 min for security; use refresh tokens for long sessions
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    APP_NAME: str = "PrathamOne EduOS"
    PRODUCT_NAME: str = "PrathamOne EduOS"
    PRODUCT_DESCRIPTION: str = "PrathamOne EduOS — Education Operating System"
    EDITION: str = "Coaching Institute Edition"
    TAGLINE: str = "COACHING MANAGEMENT. SIMPLIFIED."
    VERSION: str = "1.212.2"
    BUILD_NUMBER: str = "2026.12.05-REV-387-v1.212.2-1381568E"
    RELEASE_CHANNEL: str = "Release Candidate"
    RELEASE_STATUS: str = "Minor Release Candidate"
    BUILD_DATE: str = "2026-12-05"
    AUTHOR: str = "Jawahar R Mallah"
    ORGANIZATION: str = "Smritisys & AITDL Networks"
    LICENSE_AUTHORITY_URL: str = "https://smritisys.com"
    PRATHAMONE_HEALTH_PING_URL: str = ""
    LICENSE_PRODUCT_CODE: str = "prathamone-eduos"
    LICENSE_PUBLIC_KEYS_JSON: str = '{"smritisys-ed25519-2026-11":"GWsJlKHUjTYmSDpi8JmsGb43NoR6S1qL1jIy1jzBC4w"}'
    LICENSE_ENFORCEMENT_STAGE: str = "enforced"
    APP_RUNTIME_TARGET: str = detect_default_runtime_target()
    DEBUG: bool = False

    @property
    def runtime_target(self) -> str:
        val = (self.APP_RUNTIME_TARGET or "").strip().lower()
        return "desktop" if val == "desktop" else "hosted"

    # PRATHAMONE CodeX — Mandatory Default Directives (Opt-in only, System Default: DISABLED)
    CODEX_SYSTEM_DEFAULT: bool = False
    CODEX_AUTO_ACTIVATION: bool = False
    CODEX_NEW_BUSINESS_DEFAULT: bool = False
    CODEX_NEW_USER_DEFAULT: bool = False
    CODEX_AUTO_ENABLE_ON_UPDATE: bool = False
    CODEX_AUTO_ENABLE_ON_INSTALL: bool = False

    # PRATHAMONE Optional Device-Wise Security Binding (Opt-in only, System Default: DISABLED)
    DEVICE_BINDING_SYSTEM_DEFAULT: bool = False
    DEVICE_BINDING_SHADOW_MODE_DEFAULT: bool = True
    DEVICE_BINDING_MAX_DEVICES_DEFAULT: int = 3
    ALLOWED_ORIGINS: Any = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:2026",
        "https://localhost:2026",
        "http://localhost:80",
        "https://localhost:443",
        "http://localhost",
        "https://localhost",
        "http://127.0.0.1:2026",
        "https://127.0.0.1:2026",
        "http://127.0.0.1",
        "https://127.0.0.1",
        "http://prathamone:2026",
        "https://prathamone:2026",
        "http://prathamone",
        "https://prathamone",
        "http://prathamone.local:2026",
        "https://prathamone.local:2026",
        "http://prathamone.local",
        "https://prathamone.local",
        "http://classesname:2026",
        "https://classesname:2026",
        "http://classesname",
        "https://classesname",
        "http://classesname.local:2026",
        "https://classesname.local:2026",
        "http://classesname.local",
        "https://classesname.local",
    ]

    @property
    def cors_origins(self) -> List[str]:
        v = self.ALLOWED_ORIGINS
        origins: List[str] = []
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                try:
                    origins = json.loads(v)
                except Exception:
                    pass
            else:
                origins = [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, list):
            origins = [str(i) for i in v]
        else:
            raise ValueError(
                "ALLOWED_ORIGINS is misconfigured. "
                "Set it to a JSON list or comma-separated string of origins."
            )

        canonical = [
            "http://localhost:2026",
            "https://localhost:2026",
            "http://localhost:80",
            "https://localhost:443",
            "http://localhost",
            "https://localhost",
            "http://127.0.0.1:2026",
            "https://127.0.0.1:2026",
            "http://127.0.0.1",
            "https://127.0.0.1",
            "http://prathamone:2026",
            "https://prathamone:2026",
            "http://prathamone",
            "https://prathamone",
            "http://prathamone.local:2026",
            "https://prathamone.local:2026",
            "http://prathamone.local",
            "https://prathamone.local",
            "http://classesname:2026",
            "https://classesname:2026",
            "http://classesname",
            "https://classesname",
            "http://classesname.local:2026",
            "https://classesname.local:2026",
            "http://classesname.local",
            "https://classesname.local",
        ]
        merged = list(origins)
        for c in canonical:
            if c not in merged:
                merged.append(c)
        return merged

    @model_validator(mode="after")
    def _populate_sealed_vault_secrets(self) -> "Settings":
        """Fill DATABASE_URL / SECRET_KEY from DPAPI-sealed vault.dpapi unless explicitly passed via env/init."""
        env_has_db = bool(os.getenv("DATABASE_URL", "").strip())
        env_has_sec = bool(os.getenv("SECRET_KEY", "").strip())
        need_db = not str(self.DATABASE_URL or "").strip() or (not env_has_db and bool(os.getenv("PRATHAM_DATA_ROOT", "").strip()))
        need_secret = (
            ("SECRET_KEY" not in self.model_fields_set and self.SECRET_KEY == _INSECURE_DEFAULT)
            or (not env_has_sec and bool(os.getenv("PRATHAM_DATA_ROOT", "").strip()))
        )
        if need_db or need_secret:
            from app.core.vault_secrets import load_unsealed_runtime_secrets

            sealed = load_unsealed_runtime_secrets()
            if need_db and sealed.get("DATABASE_URL"):
                self.DATABASE_URL = sealed["DATABASE_URL"]
            if need_secret and sealed.get("SECRET_KEY"):
                self.SECRET_KEY = sealed["SECRET_KEY"]
        return self

    def validate_security(self) -> None:
        """Fail fast in production when insecure defaults or missing DB URLs are detected."""
        if os.getenv("PRATHAM_CLI_DIAGNOSTIC", "").strip() == "1":
            return
        if not self.DEBUG:
            if not str(self.DATABASE_URL or "").strip():
                print(
                    "FATAL: DATABASE_URL is not configured in environment, .env, or sealed vault.dpapi.",
                    file=sys.stderr,
                )
                sys.exit(1)
            secret_digest = hashlib.sha256(self.SECRET_KEY.encode("utf-8", "ignore")).hexdigest()
            if (
                self.SECRET_KEY in _INSECURE_SECRETS
                or secret_digest in _INSECURE_SECRET_HASHES
                or len(self.SECRET_KEY) < 32
            ):
                print(
                    "FATAL: SECRET_KEY is insecure. "
                    "Set a strong SECRET_KEY in your .env file before running in production.",
                    file=sys.stderr,
                )
                sys.exit(1)

    model_config = {
        "env_file": (_EXPLICIT_ENV_FILE,) if _EXPLICIT_ENV_FILE else (".env", "../.env"),
        "extra": "ignore",
        "ignored_types": (type(_cy_probe),),
    }


settings = Settings()
settings.validate_security()
