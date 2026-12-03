---
title: "Zero-Plaintext Sealed Database Credential & Vault Hardening Blueprint"
module: "12_RBAC_SECURITY"
category: "ARCHITECTURE-BLUEPRINT"
document_type: "BLUEPRINT"
product: "PrathamOne EduOS"
edition: "Coaching Institute Edition"
version: "1.201.1"
doc_version: "1.0"
created_date: "2026-12-02"
updated_date: "2026-12-02"
author: "Jawahar R. Mallah"
organization: "Smritisys & AITDL Networks"
status: "Proposed"
tags: ["security", "dpapi", "postgresql", "scram-sha-256", "credentials", "blueprint"]
entities: ["InstitutionSetting", "SystemVersionHistory"]
api_routes: ["/health"]
related_modules: ["02_INSTALLATION_DEPLOYMENT", "10_FINANCE_ACCOUNTING", "16_DATABASE_API"]
---

# Zero-Plaintext Sealed Database Credential & Vault Hardening Blueprint

## 1. Current Baseline Audit (v1.201.1)

An engineering inspection of `backend/run_server.py`, `backend/app/core/config.py`, and `installer/prathamone_setup.iss` identifies three gaps that allow local DB credential visibility and connection:

1. **Plaintext `.env` Credentials:** `_ensure_env_file()` writes `POSTGRES_PASSWORD`, `DATABASE_URL`, and `SECRET_KEY` in plaintext inside `%LOCALAPPDATA%\PrathamOneEduOS\.env`.
2. **Loopback `trust` Authentication:** Both `pg_ctl init` / `initdb` in `run_server.py` and `installer/prathamone_setup.iss` initialize PostgreSQL 16 with `-U postgres -A trust`, permitting local tools (`psql`, pgAdmin, DBeaver) on `127.0.0.1:5433` to connect without a password challenge.
3. **Process Environment Propagation:** `DATABASE_URL` is exported into `os.environ` during server boot.

> **Why Simple Static Compilation Alone Fails:** Hardcoding a fixed DB password inside Nuitka / Cython (`.pyd`) makes every installation share one static secret (recoverable via memory inspection) and provides zero protection unless `pg_hba.conf` is moved off `trust` to `scram-sha-256`.

---

## 2. Architecture Options Comparison

| Option | Approach | Protection vs File Read | Protection vs `psql`/GUI | Recommended? |
| --- | --- | --- | --- | --- |
| **Option 1** | Current Plaintext `.env` + `-A trust` | None | None | Baseline Only |
| **Option 2** | Static Password Compiled into `config.pyd` | Low (shared secret) | None if `trust` stays | No |
| **Option 3 (Recommended)** | **Windows DPAPI (`vault.dpapi`) + `.pyd` Pepper + `scram-sha-256` + Non-Superuser App Role** | High (OS + Machine bound) | Blocked without unsealed secret | **Yes (Production Standard)** |
| **Option 4 (Max Hardening)** | **Option 3 + Per-Boot Ephemeral Password Rotation + NTFS ACL + Ledger SHA-256 Chaining** | Maximum | Blocked + Offline Tamper Detected | Future / Enterprise Plus |

---

## 3. Recommended 4-Layer Architecture (Option 3 + Option 4 Roadmap)

### Layer 1 — Zero-Plaintext `.env` + Windows DPAPI (`CryptProtectData`) + Compiled `.pyd` Pepper
- `.env` stores **only non-sensitive routing config** (`PORT`, `POSTGRES_PORT`, `APP_RUNTIME_TARGET`, `INSTITUTE_SLUG`).
- First bootstrap generates high-entropy 256-bit `POSTGRES_PASSWORD` and `SECRET_KEY` and seals them into `%LOCALAPPDATA%\PrathamOneEduOS\vault.dpapi` via Windows DPAPI (`CryptProtectData`) + application entropy compiled inside `app/core/config.pyd` (Rule 018 Gate 1).

### Layer 2 — PostgreSQL `scram-sha-256` & Least-Privilege `prathamone_app` Role
- Eliminate `-A trust` and enforce `host all all 127.0.0.1/32 scram-sha-256` and `host all all ::1/128 scram-sha-256` in `data/pg_hba.conf` (`listen_addresses = '127.0.0.1'`).
- Create a restricted `prathamone_app` role for runtime queries instead of connecting as `postgres` superuser, and reject unauthorized `psql`/`pgAdmin` connections.

### Layer 3 — In-Memory Credential Injection & `os.environ` Scrubbing
- Unseal secrets inside memory in `app/core/config.pyd` / `run_server.py`, construct the SQLAlchemy async engine (`app/core/database.pyd`) directly in RAM, and scrub `DATABASE_URL` / `POSTGRES_PASSWORD` / `SECRET_KEY` from child `os.environ`.

### Layer 4 — Tamper-Evident Financial Ledger Chaining & Rule 013 Upgrade Path
- Optional append-only triggers + SHA-256 hash chains across `fee_payments`, `fee_invoices`, and `license_ledger` to detect offline storage manipulation.
- **Zero-Downtime In-Place Upgrades (Rule 013):** Automated `.edu v3` backup before migration, auto-sealing existing `.env` secrets into `vault.dpapi`, rotating PostgreSQL to `scram-sha-256`, and scrubbing plaintext credentials from `.env`.

---

## 4. Visual Deliverables
- **PDF Blueprint:** [PrathamOne_EduOS_Zero_Plaintext_DB_Security_Blueprint_v1.201.1.pdf](file:///f:/PrashantAcademy/docs/assets/security/PrathamOne_EduOS_Zero_Plaintext_DB_Security_Blueprint_v1.201.1.pdf)
- **PPTX Executive Deck:** [PrathamOne_EduOS_Zero_Plaintext_DB_Security_Blueprint_v1.201.1.pptx](file:///f:/PrashantAcademy/docs/assets/security/PrathamOne_EduOS_Zero_Plaintext_DB_Security_Blueprint_v1.201.1.pptx)
