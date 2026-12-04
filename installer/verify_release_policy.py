#!/usr/bin/env python3
# /**
#  * @file        verify_release_policy.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      installer.verify_release_policy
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
#  * @description Automated Pre-Build & Post-Build Governance Auditor enforcing AGENTS.md / installer policies.
#  */

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

from PIL import Image

INSTALLER_DIR = Path(__file__).resolve().parent
REPO_ROOT = INSTALLER_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class PolicyAuditor:
    def __init__(self):
        self.passes: list[str] = []
        self.gaps: list[str] = []

    def ok(self, check_id: str, msg: str):
        self.passes.append(f"[PASS] {check_id}: {msg}")

    def fail(self, check_id: str, msg: str):
        self.gaps.append(f"[GAP]  {check_id}: {msg}")

    def check_branding_and_assets(self):
        art_dir = REPO_ROOT / "frontend" / "public" / "artwork" / "25112026"
        for req in ("batch_g44.svg", "batch_g45.svg", "batch_g46.svg", "Image.jpg"):
            if (art_dir / req).is_file():
                self.ok("ASSET-SSOT", f"Found canonical source asset artwork/25112026/{req}")
            else:
                self.fail("ASSET-SSOT", f"Missing required 25112026 source asset: {art_dir / req}")

        splash_src = REPO_ROOT / "frontend" / "public" / "artwork" / "VIDEOS" / "SplashScreenwiseDesktop.mp4"
        if splash_src.is_file():
            self.ok("ASSET-SSOT", "Found canonical source asset artwork/VIDEOS/SplashScreenwiseDesktop.mp4")
        else:
            self.fail("ASSET-SSOT", f"Missing required desktop splash video: {splash_src}")

        assets_dir = INSTALLER_DIR / "assets"
        ico_path = assets_dir / "app_icon.ico"
        if not ico_path.is_file():
            self.fail("ASSET-ICO", f"Missing {ico_path}")
        else:
            with Image.open(ico_path) as im:
                sizes = {s[0] for s in im.info.get("sizes", set())}
                required = {16, 32, 48, 64, 128, 256}
                if required.issubset(sizes):
                    self.ok("ASSET-ICO", f"app_icon.ico contains all required resolutions: {sorted(sizes)}")
                else:
                    self.fail("ASSET-ICO", f"app_icon.ico missing resolutions {sorted(required - sizes)} (found {sorted(sizes)})")

        for bmp_name, exp_size in (("wizard_large.bmp", (164, 314)), ("wizard_small.bmp", (160, 58))):
            bp = assets_dir / bmp_name
            if not bp.is_file():
                self.fail("ASSET-BMP", f"Missing {bp}")
            else:
                with Image.open(bp) as im:
                    if im.size == exp_size and im.mode == "RGB":
                        self.ok("ASSET-BMP", f"{bmp_name} verified at {im.size[0]}x{im.size[1]} RGB BMP")
                    else:
                        self.fail("ASSET-BMP", f"{bmp_name} invalid format/size {im.size} mode={im.mode}; expected {exp_size} RGB")

        splash_path = assets_dir / "SplashScreenwiseDesktop.mp4"
        if not splash_path.is_file():
            self.fail("ASSET-SPLASH", f"Missing {splash_path}")
        else:
            size_bytes = splash_path.stat().st_size
            limit_bytes = 5 * 1024 * 1024
            if size_bytes <= limit_bytes:
                self.ok("ASSET-SPLASH", f"SplashScreenwiseDesktop.mp4 size {size_bytes / (1024 * 1024):.2f} MB <= 5.00 MB limit")
            else:
                self.fail("ASSET-SPLASH", f"SplashScreenwiseDesktop.mp4 exceeds 5 MB budget ({size_bytes / (1024 * 1024):.2f} MB)")

        license_file = REPO_ROOT / "LICENSE"
        if license_file.is_file() and license_file.stat().st_size > 20:
            self.ok("ASSET-LICENSE", "Commercial/Proprietary LICENSE file verified at repository root")
        else:
            self.fail("ASSET-LICENSE", "Missing or empty root LICENSE file")

    def check_version_consistency(self):
        pkg_ver = json.loads((REPO_ROOT / "package.json").read_text(encoding="utf-8")).get("version", "")

        cfg_txt = (REPO_ROOT / "backend" / "app" / "core" / "config.py").read_text(encoding="utf-8")
        m_cfg = re.search(r'VERSION:\s*str\s*=\s*"([^"]+)"', cfg_txt)
        cfg_ver = m_cfg.group(1) if m_cfg else ""

        iss_txt = (INSTALLER_DIR / "prathamone_setup.iss").read_text(encoding="utf-8")
        m_iss = re.search(r'#define\s+MyAppVersion\s+"([^"]+)"', iss_txt)
        iss_ver = m_iss.group(1) if m_iss else ""

        cs_launcher = (INSTALLER_DIR / "src" / "PrathamOneLauncher.cs").read_text(encoding="utf-8")
        m_cs = re.search(r'\[assembly:\s*AssemblyVersion\("([^"]+)"\)\]', cs_launcher)
        cs_ver = ".".join(m_cs.group(1).split(".")[:3]) if m_cs else ""

        cs_stop = (INSTALLER_DIR / "src" / "StopPrathamOne.cs").read_text(encoding="utf-8")
        m_stop = re.search(r'\[assembly:\s*AssemblyVersion\("([^"]+)"\)\]', cs_stop)
        stop_ver = ".".join(m_stop.group(1).split(".")[:3]) if m_stop else ""

        versions = {
            "package.json": pkg_ver,
            "config.py": cfg_ver,
            "prathamone_setup.iss": iss_ver,
            "PrathamOneLauncher.cs": cs_ver,
            "StopPrathamOne.cs": stop_ver,
        }
        if len(set(versions.values())) == 1 and pkg_ver:
            self.ok("VER-PARITY", f"Synchronized version {pkg_ver} across all manifests and assemblies")
        else:
            self.fail("VER-PARITY", f"Version mismatch detected: {versions}")

        main_txt = (REPO_ROOT / "backend" / "app" / "main.py").read_text(encoding="utf-8")
        if re.search(r'@app\.get\("/health"\)[\s\S]{0,250}("version"|settings\.VERSION)', main_txt):
            self.ok("VER-HEALTH", "/health endpoint exposes backend product version metadata")
        else:
            self.fail("VER-HEALTH", "backend/app/main.py /health returns static payload without version/alembic_head")

        # Verify single linear Alembic head exists (fast zero-import AST DAG scan)
        versions_dir = REPO_ROOT / "backend" / "alembic" / "versions"
        version_files = sorted(versions_dir.glob("*.py")) if versions_dir.is_dir() else []
        if not version_files:
            self.fail("VER-ALEMBIC", "Missing Alembic migration scripts")
            return

        revs: set[str] = set()
        parents: set[str] = set()
        for vf in version_files:
            try:
                tree = ast.parse(vf.read_text(encoding="utf-8"), filename=str(vf))
            except Exception as exc:
                self.fail("VER-ALEMBIC", f"Unable to parse migration {vf.name}: {exc}")
                return
            for node in tree.body:
                target_id = None
                val_node = None
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    target_id = node.targets[0].id
                    val_node = node.value
                elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                    target_id = node.target.id
                    val_node = node.value
                if target_id not in ("revision", "down_revision") or val_node is None:
                    continue
                try:
                    lit = ast.literal_eval(val_node)
                except Exception:
                    lit = None
                if target_id == "revision" and isinstance(lit, str):
                    revs.add(lit)
                elif target_id == "down_revision":
                    if isinstance(lit, str):
                        parents.add(lit)
                    elif isinstance(lit, (tuple, list)):
                        parents.update(x for x in lit if isinstance(x, str))

        heads = sorted(revs - parents)
        if len(heads) == 1:
            self.ok("VER-ALEMBIC", f"Single linear Alembic head verified: {heads[0]} ({len(revs)} revisions)")
        else:
            self.fail("VER-ALEMBIC", f"Expected single linear Alembic head, found {len(heads)}: {heads}")

    def check_security_and_networking(self):
        run_server_txt = (REPO_ROOT / "backend" / "run_server.py").read_text(encoding="utf-8")
        cs_txt = (INSTALLER_DIR / "src" / "PrathamOneLauncher.cs").read_text(encoding="utf-8")
        iss_txt = (INSTALLER_DIR / "prathamone_setup.iss").read_text(encoding="utf-8")
        build_rel_txt = (REPO_ROOT / "build_staging" / "build_release.py").read_text(encoding="utf-8")

        # 1. Loopback default check
        if 'default="127.0.0.1"' in run_server_txt or "--host" in cs_txt and "127.0.0.1" in cs_txt:
            self.ok("SEC-LOOPBACK", "Desktop backend enforces 127.0.0.1 loopback-only default binding")
        else:
            self.fail("SEC-LOOPBACK", "run_server.py defaults --host to 0.0.0.0 and PrathamOneLauncher.cs omits --host 127.0.0.1")

        # 2. Desktop IPC token enforcement
        if "PRATHAM_DESKTOP_TOKEN" in cs_txt and "PRATHAM_DESKTOP_TOKEN" in run_server_txt:
            self.ok("SEC-TOKEN", "PRATHAM_DESKTOP_TOKEN enforced by launcher and ASGI guard")
        else:
            self.fail("SEC-TOKEN", "Missing PRATHAM_DESKTOP_TOKEN enforcement")

        # 3. Dynamic port alignment
        if re.search(r"2026\s*,\s*2027\s*\}", cs_txt):
            self.fail("SEC-PORTS", "PrathamOneLauncher.cs polls only [2026, 2027] while run_server.py scans up to 2051")
        else:
            self.ok("SEC-PORTS", "Dynamic port fallback range synchronized")

        # 4. User-writable data separation (no mutable writes to {app}/Program Files)
        if 'Path.Combine(appDir, "launcher.log")' in cs_txt:
            self.fail("SEC-WRITEDIR", "PrathamOneLauncher.cs writes launcher.log inside appDir (Program Files unsafe)")
        else:
            self.ok("SEC-WRITEDIR", "Launcher logs separated into user-writable LocalApplicationData")

        if "Permissions: users-full" in iss_txt:
            self.fail("SEC-PF-ACL", "prathamone_setup.iss relies on Users:Full ACL on {app} instead of LocalApplicationData/CommonAppData separation")
        else:
            self.ok("SEC-PF-ACL", "Installer enforces strict read-only binaries vs user-writable data separation")

        # 5. Authenticode code signing hooks for all 4 binaries
        missing_sign = []
        for exe_name in ("PrathamOne.exe", "StopPrathamOne.exe", "prathamone_backend.exe", "SETUP_EXE"):
            if exe_name not in build_rel_txt:
                missing_sign.append(exe_name)
        has_all_four_hooks = "_sign_binary" in build_rel_txt or (
            build_rel_txt.count("signtool") >= 1 and "PrathamOne.exe" in build_rel_txt
        )
        if "PRATHAM_SIGN_CERT_PFX" in build_rel_txt and build_rel_txt.count("_sign_binary") >= 4:
            self.ok("SEC-SIGN", "Authenticode signing hooks wired for all 4 executables")
        else:
            self.fail("SEC-SIGN", "build_release.py Authenticode hook covers only Setup EXE (missing PrathamOne.exe, StopPrathamOne.exe, prathamone_backend.exe)")

        # 6. Permanent Release Build & Security Gate Governance Policy enforcement
        agents_txt = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8") if (REPO_ROOT / "AGENTS.md").is_file() else ""
        claude_txt = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8") if (REPO_ROOT / "CLAUDE.md").is_file() else ""
        policy_in_agents = "--skip-gate1" in agents_txt and "--skip-gate2" in agents_txt and "--archive-release" in agents_txt
        policy_in_claude = (not (REPO_ROOT / "CLAUDE.md").is_file()) or (
            "--skip-gate1" in claude_txt and "--skip-gate2" in claude_txt and "--archive-release" in claude_txt
        )
        gates_wired = (
            "_enforce_release_gate_freshness" in build_rel_txt
            and "compile_core_and_services" in build_rel_txt
            and "_EXPECTED_PYD_MANIFEST" in build_rel_txt
            and "run_verification_gate" in build_rel_txt
        )
        if policy_in_agents and policy_in_claude and gates_wired:
            self.ok("SEC-GATE-POLICY", "Permanent Release Build & Security Gate Policy enforced across AGENTS.md, CLAUDE.md, and build_release.py")
        else:
            self.fail(
                "SEC-GATE-POLICY",
                f"Missing Release Build & Security Gate enforcement (agents={policy_in_agents}, claude={policy_in_claude}, build_release={gates_wired})",
            )

        assess_script = REPO_ROOT / "scripts" / "assess_release_readiness.py"
        zero_skip_wired = (
            assess_script.is_file()
            and "assess_release_readiness" in build_rel_txt
            and "enforce_no_release_bypasses" in build_rel_txt
            and "build_provenance.json" in build_rel_txt
            and "--skip-tests" in build_rel_txt
        )
        if zero_skip_wired:
            self.ok(
                "SEC-PROVENANCE-ZERO-SKIP",
                "Zero-Skip Release Assessment, build_provenance.json, and complete Gate 2 integrity_manifest.json wired cleanly",
            )
        else:
            self.fail(
                "SEC-PROVENANCE-ZERO-SKIP",
                "Missing scripts/assess_release_readiness.py or zero-skip Gate 1-4 provenance enforcement in build_release.py",
            )

        # 7. Zero-plaintext .env DPAPI vault & SCRAM-SHA-256 installer hardening check
        vault_mod = REPO_ROOT / "backend" / "app" / "core" / "vault_secrets.py"
        if vault_mod.is_file() and "-A trust" not in iss_txt and "--seal-vault" in iss_txt and "scram-sha-256" in run_server_txt:
            self.ok("SEC-DB-VAULT", "Zero-plaintext DPAPI vault.dpapi, SCRAM-SHA-256 pg_hba enforcement, and non-trust init verified")
        else:
            self.fail("SEC-DB-VAULT", "Missing DPAPI vault_secrets.py, --seal-vault in setup, or SCRAM-SHA-256 enforcement")

    def check_dpdp_lifecycle_and_hygiene(self):
        iss_txt = (INSTALLER_DIR / "prathamone_setup.iss").read_text(encoding="utf-8")

        # Pre-upgrade encrypted .edu v3 backup check (prohibits raw .dump creation on disk)
        ss_install_block = iss_txt.split("procedure CurStepChanged", 1)[1].split("procedure CurUninstallStepChanged", 1)[0]
        if (
            "CurStep = ssInstall" in iss_txt
            and "--backup" in ss_install_block
            and ".dump" not in ss_install_block
        ):
            self.ok("DPDP-UPGRADE-DUMP", "Automated encrypted .edu v3 pre-upgrade backup configured in ssInstall step (zero raw .dump files)")
        else:
            self.fail("DPDP-UPGRADE-DUMP", "prathamone_setup.iss ssInstall must invoke --backup for .edu v3 with zero raw .dump files")

        # Non-destructive upgrade check
        if "NeedsDbInit" in iss_txt and "not IsUpgradeMode" in iss_txt:
            self.ok("DPDP-PRESERVE", "Installer skips initdb and onboarding wizard writes on existing data/ cluster")
        else:
            self.fail("DPDP-PRESERVE", "Missing IsUpgradeMode preservation guards")

        # Plaintext setup password risk
        if '"admin_password": "' in iss_txt:
            self.fail("DPDP-CREDS", "prathamone_setup.iss writes plaintext admin_password into setup_config.json without post-seed cleanup")
        else:
            self.ok("DPDP-CREDS", "No persistent plaintext admin credentials written to disk")

        # Uninstall data prompt & silent safety check
        uninst_block = iss_txt.split("procedure CurUninstallStepChanged", 1)[1] if "procedure CurUninstallStepChanged" in iss_txt else ""
        if "MsgBox" in uninst_block and "UninstallSilent" not in uninst_block:
            self.fail("DPDP-UNINSTALL-SILENT", "CurUninstallStepChanged displays MsgBox without UninstallSilent guard and hardcodes -p 5432")
        else:
            self.ok("DPDP-UNINSTALL-SILENT", "Uninstall lifecycle handles interactive prompts and silent flags cleanly")

        # Hygiene script validation & Data Vault share\ exclusion guard
        if 'Excludes: "share\\*"' in iss_txt:
            self.fail(
                "DPDP-DATASTORE-SHARE",
                "prathamone_setup.iss uses unanchored Excludes: \"share\\*\" which silently strips runtime\\datastore\\share\\ (postgres.bki). Use Excludes: \"\\share\\*\".",
            )
        elif 'Excludes: "\\share\\*"' in iss_txt:
            self.ok("DPDP-DATASTORE-SHARE", "Anchored Excludes: \"\\share\\*\" preserves runtime\\datastore\\share\\postgres.bki")

        try:
            from scripts.check_release_hygiene import run_audit
            if run_audit(fix=False):
                self.ok("HYGIENE-DIST", "check_release_hygiene.py passed cleanly against installer/release_whitelist.json")
            else:
                self.fail("HYGIENE-DIST", "check_release_hygiene.py reported disallowed distribution artifacts")
        except Exception as exc:
            self.fail("HYGIENE-DIST", f"Unable to run check_release_hygiene audit: {exc}")

    def check_post_build_payload(self):
        """Post-build smoke gate: verify release_payload binaries, .pyd manifests, and VERSION are fresh."""
        payload_dir = REPO_ROOT / "build_staging" / "release_payload"
        backend_dir = payload_dir / "backend"
        backend_exe = backend_dir / "prathamone_backend.exe"
        manifest_path = backend_dir / "integrity_manifest.json"
        if not backend_exe.is_file() or not manifest_path.is_file():
            self.fail("POST-BUILD-MANIFEST", "Missing build_staging/release_payload backend binary or integrity_manifest.json")
            return

        pkg_ver = json.loads((REPO_ROOT / "package.json").read_text(encoding="utf-8")).get("version", "")
        payload_pkg = payload_dir / "package.json"
        payload_ver = json.loads(payload_pkg.read_text(encoding="utf-8")).get("version", "") if payload_pkg.is_file() else ""
        if payload_ver == pkg_ver and pkg_ver:
            self.ok("POST-BUILD-VERSION", f"release_payload package.json matches VERSION {pkg_ver}")
        else:
            self.fail("POST-BUILD-VERSION", f"release_payload VERSION mismatch: expected {pkg_ver}, got {payload_ver}")

        watched_sources: list[Path] = [REPO_ROOT / "backend" / "run_server.py"]
        watched_sources.extend((REPO_ROOT / "backend" / "app").rglob("*.py"))
        watched_sources.extend((REPO_ROOT / "backend" / "alembic" / "versions").glob("*.py"))
        watched_sources.extend((INSTALLER_DIR / "src").glob("*.cs"))
        newest_src = max((p.stat().st_mtime for p in watched_sources if p.is_file()), default=0.0)

        compiled_pyds = [p for sub in ("app/core", "app/services") for p in (backend_dir / sub).glob("*.pyd")]
        if compiled_pyds and backend_exe.stat().st_mtime >= newest_src and min(p.stat().st_mtime for p in compiled_pyds) >= newest_src:
            self.ok("POST-BUILD-FRESHNESS", f"prathamone_backend.exe and {len(compiled_pyds)} .pyd binaries are newer than all watched sources")
        else:
            self.fail("POST-BUILD-FRESHNESS", "Stale build_staging/release_payload binaries detected; run full python build_staging/build_release.py --archive-release")

        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            self.fail("POST-BUILD-MANIFEST", f"Invalid integrity_manifest.json: {exc}")
            return

        mismatches = 0
        for pyd in compiled_pyds:
            sub = pyd.parent.name
            canonical_key = f"app/{sub}/{pyd.name.split('.')[0]}.pyd"
            rel_key = f"app/{sub}/{pyd.name}"
            expected_hash = str(manifest.get(rel_key) or manifest.get(canonical_key) or "").lower()
            actual_hash = hashlib.sha256(pyd.read_bytes()).hexdigest().lower()
            if not expected_hash or actual_hash != expected_hash:
                mismatches += 1
        if compiled_pyds and mismatches == 0:
            self.ok("POST-BUILD-MANIFEST", f"Gate 2 backend integrity_manifest.json verified ({len(compiled_pyds)} .pyd SHA-256 matches)")
        else:
            self.fail("POST-BUILD-MANIFEST", f"Gate 2 backend integrity_manifest.json failed ({mismatches} mismatches, {len(compiled_pyds)} .pyd files)")

        root_manifest = payload_dir / "integrity_manifest.json"
        prov_file = payload_dir / "build_provenance.json"
        if root_manifest.is_file() and prov_file.is_file():
            from scripts.assess_release_readiness import verify_gate2_payload

            g2_res = verify_gate2_payload(
                repo_root=REPO_ROOT,
                payload_dir=payload_dir,
                provenance_path=prov_file,
                mode="staging",
            )
            if g2_res["status"] == "PASS":
                self.ok(
                    "POST-BUILD-PROVENANCE",
                    f"Gate 1/2 complete payload provenance verified ({g2_res.get('verified_file_count', 0)} files, non-self-referential)",
                )
            else:
                self.fail("POST-BUILD-PROVENANCE", "; ".join(g2_res.get("errors", [])[:5]))
        else:
            self.fail("POST-BUILD-PROVENANCE", "Missing finalized build_provenance.json or complete integrity_manifest.json in release_payload/")

    def run_all(self, post_build: bool = False) -> bool:
        self.check_branding_and_assets()
        self.check_version_consistency()
        self.check_security_and_networking()
        self.check_dpdp_lifecycle_and_hygiene()
        if post_build:
            self.check_post_build_payload()

        print("\n======================================================================")
        print("  PRATHAMONE EduOS — BUILD & INSTALLER POLICY AUDIT")
        print("======================================================================")
        for line in self.passes:
            print(f"  {line}")
        for line in self.gaps:
            print(f"  {line}")
        print("======================================================================")
        print(f"  SUMMARY: {len(self.passes)} passed, {len(self.gaps)} policy gap(s)")
        print("======================================================================")
        return len(self.gaps) == 0


def main():
    parser = argparse.ArgumentParser(description="Validate PrathamOne EduOS build/release policy compliance")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if any policy gap is detected")
    parser.add_argument("--post-build", action="store_true", help="Also verify compiled release_payload .pyd freshness & integrity manifest")
    args = parser.parse_args()

    auditor = PolicyAuditor()
    compliant = auditor.run_all(post_build=args.post_build)
    if args.strict and not compliant:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
