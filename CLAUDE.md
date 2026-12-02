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
6. **Rule 018 (Permanent Release Build & Security Gate Governance Policy):**
   - **Zero `--skip-gate1` / `--skip-gate2` on Release Builds:** Never pass `--skip-gate1` or `--skip-gate2` to `build_staging/build_release.py`; always execute `python build_staging/build_release.py --archive-release`.
   - **Automatic Gate 1 Trigger:** Any modification to `backend/run_server.py`, `backend/app/**/*.py`, `backend/alembic/versions/*.py`, or `installer/src/*.cs` mandates full Gate 1 compilation (`.pyd` extensions + native C# launcher recompilation) and Gate 2 integrity manifest regeneration (`prathamone_backend.exe`).
   - **Pre-Build Checklist:** Run `python scripts/manage_headers.py check`, `python tools/docs_manager.py validate`, `python installer/verify_release_policy.py --strict`, and verify `alembic heads` has a single linear head matching `system_version_history` before packaging.
   - **Post-Build Smoke Gate:** Verify `build_staging/release_payload` contains freshly compiled `.pyd` binaries matching `VERSION` and valid Gate 2 integrity manifests (`python installer/verify_release_policy.py --strict --post-build`).
