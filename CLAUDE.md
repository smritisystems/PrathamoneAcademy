# PRATHAMONE EduOS — CLAUDE AGENT GOVERNANCE DIRECTIVE
Product: PrathamOne EduOS (Coaching Institute Edition v1.0.0)  
Product Architect: Jawahar R. Mallah  
Organization: Smritisys & AITDL Networks  

## Core Directives
1. **Rule 010 (View-First Governance):** All application screens default to View Mode. Explicit Edit Mode is mandatory for updates.
2. **Rule 011 (Canonical Deduplication):** Master records (standards, subjects, fees) are registered once and reused across grade levels.
3. **Rule 012 (Automated Release Hygiene):**
   - Strictly follow `installer/release_whitelist.json`.
   - Never stage or package development tests, markdown docs, raw artwork, video clips (`.mp4`), or secrets into `dist/` or `.exe` builds.
   - Always run pre-release audit: `python scripts/check_release_hygiene.py`.
4. **Header Attribution:** Every source file must carry the Jawahar R. Mallah / Smritisys corporate header. Verify with `python scripts/manage_headers.py check`.
5. **Documentation:** Save all documentation into `docs/<MODULE>/` with valid YAML frontmatter and reindex with `python tools/docs_manager.py reindex`.
6. **Rule 018 (Zero-Skip Release Assessment, Security Gate & Provenance Policy):**
   - **Zero Release Bypass Enforcement:** Never pass `--skip-gate1`, `--skip-gate2`, `--skip-tests`, or `--skip-frontend` on production / `--archive-release` builds (`python build_staging/build_release.py --archive-release`); any bypass flag hard-exits non-zero.
   - **Gate 0 (Version, Schema & Clean Git Parity):** Version parity (`VERSION`, `frontend/package.json`, `installer/installer_config.json`, config/manifests), single linear Alembic head, and zero uncommitted/untracked files in production mode (`scripts/assess_release_readiness.py`).
   - **Gate 1 & Gate 2 (Cryptographic Provenance & Complete Payload Verification):** Generate `build_provenance.json` (source + binary SHA-256, ABI, toolchains, lockfile hash) and `integrity_manifest.json` + standalone `integrity_manifest.sha256` without self-referential checksums; reject stale binaries, missing/stray/modified files, uncompiled `.py` in protected `backend/app/` or entrypoints, or missing `.pyd`/runtime deps.
   - **Gate 3 & Gate 4 (Zero-Skip Test Matrix & Smoke Probes):** Enforce `{PASS, FAIL, BLOCKED, NOT TESTED}` matrix in `release_assessment_report.json` (zero skips/`-k` exclusions), execute compiled `--integrity-check` and `--discover-backups` smoke probes prior to `ISCC.exe`, verify `python scripts/verify_release_policy.py --strict --post-build`, and archive all provenance & assessment artifacts into `dist/Released/`.
