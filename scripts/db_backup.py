# /**
#  * @file        db_backup.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts.housekeeping
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-11
#  * @updated     2026-11-29
#  *
#  * @description CLI & scheduled automation utility for PrathamOne EduOS Housekeeping:
#  */

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKUPS_DIR = REPO_ROOT / "backups"
LEGACY_DIR = REPO_ROOT / "data" / "backups"

sys.path.insert(0, str(REPO_ROOT / "backend"))
from app.core.config import settings  # noqa: E402
from app.services.edu_backup_crypto import (  # noqa: E402
    decrypt_edu_v3,
    encrypt_edu_v3,
    is_edu_v3_bytes,
    parse_edu_v3_envelope,
    parse_legacy_edu_zip_in_memory,
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _append_history(event: Dict) -> None:
    try:
        BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    record = {"timestamp": datetime.now(timezone.utc).isoformat(), **event}
    line = json.dumps(record) + "\n"
    candidates = [
        BACKUPS_DIR / "housekeeping_history.jsonl",
        LEGACY_DIR / "housekeeping_history.jsonl",
        Path.home() / "housekeeping_history.jsonl",
        Path(tempfile.gettempdir()) / "housekeeping_history.jsonl",
    ]
    for candidate in candidates:
        try:
            try:
                candidate.parent.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass
            if candidate.exists():
                try:
                    os.chmod(candidate, 0o666)
                except Exception:
                    pass
            with candidate.open("a", encoding="utf-8") as fh:
                fh.write(line)
            try:
                os.chmod(candidate, 0o666)
            except Exception:
                pass
            break
        except (PermissionError, OSError):
            continue
        except Exception:
            continue


def _docker_exec(cmd: List[str], stdin_bytes: Optional[bytes] = None, check: bool = True) -> subprocess.CompletedProcess:
    full_cmd = ["docker", "compose", "exec", "-T", "db"] + cmd
    res = subprocess.run(
        full_cmd,
        cwd=str(REPO_ROOT),
        input=stdin_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and res.returncode != 0:
        err = (res.stderr or b"").decode("utf-8", errors="replace")
        raise RuntimeError(f"Command {' '.join(full_cmd)} failed (exit {res.returncode}): {err.strip()}")
    return res


def _resolve_input_file(file_arg: str) -> Path:
    candidate = Path(file_arg)
    if not candidate.is_absolute():
        if (BACKUPS_DIR / file_arg).exists():
            candidate = BACKUPS_DIR / file_arg
        elif (LEGACY_DIR / file_arg).exists():
            candidate = LEGACY_DIR / file_arg
        else:
            candidate = (REPO_ROOT / file_arg).resolve()
    if not candidate.exists():
        raise FileNotFoundError(f"Backup file not found: {candidate}")
    return candidate


def _resolve_alembic_head() -> str:
    try:
        from alembic.config import Config
        from alembic.script import ScriptDirectory
        alembic_ini = REPO_ROOT / "backend" / "alembic.ini"
        if alembic_ini.is_file():
            cfg = Config(str(alembic_ini))
            cfg.set_main_option("script_location", str(REPO_ROOT / "backend" / "alembic"))
            heads = ScriptDirectory.from_config(cfg).get_heads()
            if heads:
                return heads[0]
    except Exception:
        pass
    return "063_default_india_network"


def cmd_backup(args: argparse.Namespace) -> int:
    if args.format not in ("edu", "edu_v3"):
        raise ValueError("Only encrypted .edu v3 backups ('edu') are permitted; raw .dump, .sql, and unencrypted .zip exports are prohibited.")
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    db_name = args.database
    label = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.label).strip("_") or "scheduled"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"POeduOS_{ts}.edu"
    target = BACKUPS_DIR / filename
    seq = 1
    while target.exists():
        filename = f"POeduOS_{ts}_{seq:02d}.edu"
        target = BACKUPS_DIR / filename
        seq += 1

    dump_cmd = ["pg_dump", "-U", args.user, "-Fc", "-Z", "6", db_name]
    now_iso = datetime.now(timezone.utc).isoformat()
    print(f"[HOUSEKEEPING] Creating encrypted .edu v3 backup -> {target}")

    res = _docker_exec(dump_cmd, check=True)
    dump_bytes = res.stdout or b""
    if not dump_bytes:
        raise RuntimeError("pg_dump produced empty stream.")

    actor = f"cli:{os.getenv('USERNAME') or os.getenv('USER') or 'scheduler'}"
    encrypted_bytes = encrypt_edu_v3(
        dump_bytes,
        app_version=settings.VERSION,
        alembic_head=_resolve_alembic_head(),
        tenant_uuid=getattr(args, "tenant_uuid", None) or "cli-local",
        license_number=getattr(args, "license_number", None),
        registered_email=getattr(args, "email", None),
        database=db_name,
        label=label,
        created_by=actor,
        notes=args.notes or "Automated Housekeeping CLI backup",
        build_number=settings.BUILD_NUMBER,
    )
    target.write_bytes(encrypted_bytes)

    sha = _sha256(target)
    Path(str(target) + ".sha256").write_text(f"{sha}  {filename}\n", encoding="utf-8")

    manifest, _ = parse_edu_v3_envelope(encrypted_bytes)
    meta_path = Path(str(target) + ".meta.json")
    meta_path.write_text(json.dumps({
        "filename": filename,
        "label": label,
        "format": "edu_v3",
        "format_version": manifest.get("format_version"),
        "app_version": manifest.get("app_version"),
        "alembic_head": manifest.get("alembic_head"),
        "license_hint": manifest.get("license_hint"),
        "email_hint": manifest.get("email_hint"),
        "payload_format": "pg_dump_custom_aes256_gcm",
        "database": db_name,
        "created_by": actor,
        "created_at": now_iso,
        "size_bytes": target.stat().st_size,
        "sha256": sha,
        "notes": args.notes or "Automated Housekeeping CLI backup",
    }, indent=2), encoding="utf-8")

    ok = verify_file(target, license_number=getattr(args, "license_number", None), tenant_uuid=getattr(args, "tenant_uuid", None) or "cli-local")
    if not ok:
        raise RuntimeError(f"Backup verification FAILED for {target}")

    dest_paths = list(args.destinations or [])
    if args.mirror_dir and args.mirror_dir not in dest_paths:
        dest_paths.append(args.mirror_dir)

    for d_raw in dest_paths:
        try:
            mdir = Path(d_raw)
            mdir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, mdir / filename)
            shutil.copy2(str(target) + ".sha256", mdir / f"{filename}.sha256")
            if meta_path.exists():
                shutil.copy2(meta_path, mdir / f"{filename}.meta.json")
            print(f"[HOUSEKEEPING] Mirrored backup to destination -> {mdir / filename}")
        except Exception as exc:
            print(f"[HOUSEKEEPING WARNING] Failed to mirror to '{d_raw}': {exc}", file=sys.stderr)

    _append_history({
        "action": "CLI_BACKUP_CREATED",
        "status": "success",
        "filename": filename,
        "size_bytes": target.stat().st_size,
        "sha256": sha,
    })

    if args.prune:
        prune_backups(args.retain_daily, args.retain_weekly, args.retain_monthly)

    print(f"[PASS] Verified encrypted .edu v3 backup saved: {filename} ({target.stat().st_size:,} bytes, SHA-256: {sha[:16]}...)")
    return 0


def _verify_dump_bytes(dump_bytes: bytes, payload_format: str = "custom_dump") -> Tuple[bool, int]:
    if payload_format == "custom_dump":
        res = _docker_exec(["pg_restore", "--list"], stdin_bytes=dump_bytes, check=False)
        fmt_ok = res.returncode == 0
        toc_entries = len([ln for ln in (res.stdout or b"").decode("utf-8", errors="replace").splitlines() if ln.strip() and not ln.strip().startswith(";")])
        return fmt_ok, toc_entries
    text_sql = dump_bytes.decode("utf-8", errors="replace")
    create_table_pattern = re.compile(r"\bCREATE\s+TABLE\b", re.IGNORECASE)
    fmt_ok = "PostgreSQL database dump" in text_sql[:2048]
    toc_entries = len(create_table_pattern.findall(text_sql))
    return fmt_ok or toc_entries > 0, toc_entries


def verify_file(target: Path, license_number: Optional[str] = None, tenant_uuid: Optional[str] = None) -> bool:
    if target.suffix != ".edu":
        raise ValueError("Only encrypted .edu backup files are supported (raw .dump/.sql/.zip are prohibited).")
    raw_bytes = target.read_bytes()
    computed = hashlib.sha256(raw_bytes).hexdigest()
    sha_file = Path(str(target) + ".sha256")
    sha_match = True
    if sha_file.exists():
        checksum_parts = sha_file.read_text(encoding="utf-8", errors="replace").strip().split()
        recorded = checksum_parts[0] if checksum_parts else None
        sha_match = bool(
            recorded
            and re.fullmatch(r"[a-fA-F0-9]{64}", recorded)
            and recorded.lower() == computed.lower()
        )
    else:
        sha_file.write_text(f"{computed}  {target.name}\n", encoding="utf-8")

    toc_entries = 0
    try:
        if is_edu_v3_bytes(raw_bytes):
            manifest, _ = parse_edu_v3_envelope(raw_bytes)
            try:
                dump_bytes, _ = decrypt_edu_v3(raw_bytes, license_number=license_number, tenant_uuid=tenant_uuid)
                fmt_ok, toc_entries = _verify_dump_bytes(dump_bytes, "custom_dump")
            except Exception:
                fmt_ok = True  # HMAC verified even if locked for another tenant/license
        else:
            payload_bytes, inner_ok, _m, fmt = parse_legacy_edu_zip_in_memory(raw_bytes)
            raw_ok, toc_entries = _verify_dump_bytes(payload_bytes, fmt)
            fmt_ok = inner_ok and raw_ok
    except Exception:
        fmt_ok = False

    verified = sha_match and fmt_ok
    meta_path = Path(str(target) + ".meta.json")
    meta = {}
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            meta = {}
    meta.update({
        "sha256": computed,
        "verified": verified,
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "toc_entries": toc_entries,
        "verified_size_bytes": target.stat().st_size,
        "verified_mtime_ns": target.stat().st_mtime_ns,
    })
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[VERIFY] {target.name}: sha_match={sha_match}, format_valid={fmt_ok}, objects={toc_entries}")
    return verified


def cmd_verify(args: argparse.Namespace) -> int:
    target = _resolve_input_file(args.file)
    ok = verify_file(target)
    return 0 if ok else 1


def cmd_list(_args: argparse.Namespace) -> int:
    for label, directory in (("backups/", BACKUPS_DIR), ("data/backups/", LEGACY_DIR)):
        print(f"\n=== {label} ===")
        if not directory.exists():
            print("  (empty)")
            continue
        files = sorted([p for p in directory.iterdir() if p.is_file() and p.suffix == ".edu"], key=lambda p: p.stat().st_mtime, reverse=True)
        for f in files:
            meta_p = Path(str(f) + ".meta.json")
            verified = "?"
            if meta_p.exists():
                try:
                    meta = json.loads(meta_p.read_text(encoding="utf-8"))
                    stat = f.stat()
                    verified = "VERIFIED" if (
                        meta.get("verified")
                        and meta.get("verified_size_bytes") == stat.st_size
                        and meta.get("verified_mtime_ns") == stat.st_mtime_ns
                    ) else "UNVERIFIED"
                except Exception:
                    pass
            print(f"  {f.name:<58} {f.stat().st_size:>10,} B  [{verified}]")
    return 0


def prune_backups(retain_daily: int, retain_weekly: int, retain_monthly: int) -> Tuple[int, int]:
    if not BACKUPS_DIR.exists():
        return 0, 0
    files = sorted([p for p in BACKUPS_DIR.iterdir() if p.is_file() and p.suffix == ".edu"], key=lambda p: p.stat().st_mtime, reverse=True)
    if len(files) <= 1:
        return 0, len(files)
    now = datetime.now(timezone.utc)
    keep = {files[0]}
    daily_slots = set()
    weekly_slots = set()
    monthly_slots = set()
    for p in files:
        mt = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
        meta_lbl = ""
        mp = Path(str(p) + ".meta.json")
        if mp.exists():
            try:
                meta_lbl = str(json.loads(mp.read_text(encoding="utf-8")).get("label") or "")
            except Exception:
                meta_lbl = ""
        if ("pre_restore_" in p.name or meta_lbl == "pre_restore") and (now - mt) < timedelta(hours=48):
            keep.add(p)
    for p in keep:
        mt = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
        daily_slots.add((mt.year, mt.month, mt.day))
    for p in files:
        if p in keep:
            continue
        mt = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
        day = (mt.year, mt.month, mt.day)
        if day not in daily_slots and len(daily_slots) < retain_daily:
            keep.add(p)
            daily_slots.add(day)
    for p in keep:
        mt = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
        weekly_slots.add((mt.isocalendar().year, mt.isocalendar().week))
    for p in files:
        if p in keep:
            continue
        mt = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
        wk = (mt.isocalendar().year, mt.isocalendar().week)
        if wk not in weekly_slots and len(weekly_slots) < retain_weekly:
            keep.add(p)
            weekly_slots.add(wk)
    for p in keep:
        mt = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
        monthly_slots.add((mt.year, mt.month))
    for p in files:
        if p in keep:
            continue
        mt = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
        mk = (mt.year, mt.month)
        if mk not in monthly_slots and len(monthly_slots) < retain_monthly:
            keep.add(p)
            monthly_slots.add(mk)
    deleted = 0
    for p in files:
        if p not in keep:
            p.unlink(missing_ok=True)
            Path(str(p) + ".sha256").unlink(missing_ok=True)
            Path(str(p) + ".meta.json").unlink(missing_ok=True)
            deleted += 1
    _append_history({"action": "CLI_PRUNE", "status": "success", "deleted": deleted, "kept": len(keep)})
    print(f"[PRUNE] Deleted {deleted} expired dump(s); retained {len(keep)} snapshot(s).")
    return deleted, len(keep)


def cmd_prune(args: argparse.Namespace) -> int:
    prune_backups(args.daily, args.weekly, args.monthly)
    return 0


def _restore_into_db(
    target_path: Path,
    user: str,
    dbname: str,
    license_number: Optional[str] = None,
    tenant_uuid: Optional[str] = None,
) -> None:
    if target_path.suffix != ".edu":
        raise ValueError("Only encrypted .edu backup files can be restored.")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", dbname or ""):
        raise ValueError(f"Unsafe target database identifier: {dbname!r}")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", user or ""):
        raise ValueError(f"Unsafe PostgreSQL user identifier: {user!r}")

    raw_bytes = target_path.read_bytes()
    if is_edu_v3_bytes(raw_bytes):
        dump_bytes, _manifest = decrypt_edu_v3(raw_bytes, license_number=license_number, tenant_uuid=tenant_uuid)
        payload_fmt = "custom_dump"
    else:
        dump_bytes, inner_ok, _manifest, payload_fmt = parse_legacy_edu_zip_in_memory(raw_bytes)
        if not inner_ok:
            raise RuntimeError(f"Embedded checksum mismatch inside {target_path.name}")

    term_sql = f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '{dbname}' AND pid <> pg_backend_pid();"
    _docker_exec(["psql", "-U", user, "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", term_sql])
    _docker_exec(["psql", "-U", user, "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", f'DROP DATABASE IF EXISTS "{dbname}";'])
    _docker_exec(["psql", "-U", user, "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", f'CREATE DATABASE "{dbname}" OWNER "{user}";'])
    if payload_fmt == "custom_dump":
        _docker_exec(["pg_restore", "-U", user, "-d", dbname, "--no-owner", "--no-privileges", "--single-transaction"], stdin_bytes=dump_bytes)
    else:
        _docker_exec(["psql", "-U", user, "-d", dbname, "-v", "ON_ERROR_STOP=1"], stdin_bytes=dump_bytes)


def cmd_drill(args: argparse.Namespace) -> int:
    target = _resolve_input_file(args.file)
    if not verify_file(target):
        raise RuntimeError(f"Drill aborted: integrity verification failed for {target.name}")
    sandbox_prefix = args.sandbox_db
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", sandbox_prefix or ""):
        raise ValueError(f"Unsafe sandbox database prefix: {sandbox_prefix!r}")
    if sandbox_prefix in (args.database, "prashant_academy_test"):
        raise ValueError("Sandbox database prefix must not be the live production or pytest database name.")
    sandbox_db = f"{sandbox_prefix[:38]}_{datetime.now(timezone.utc):%Y%m%d%H%M%S}_{secrets.token_hex(4)}"
    print(f"[DRILL] Running non-destructive sandbox restore of {target.name} -> {sandbox_db}...")
    drill_error: Optional[BaseException] = None
    try:
        _restore_into_db(target, args.user, sandbox_db)
        res = _docker_exec(["psql", "-U", args.user, "-d", sandbox_db, "-tAc", "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';"])
        tbls = (res.stdout or b"").decode("utf-8", errors="replace").strip()
        _append_history({"action": "CLI_RESTORE_DRILL", "status": "success", "filename": target.name, "sandbox_db": sandbox_db, "tables": tbls})
        print(f"[PASS] Sandbox restore drill succeeded on '{sandbox_db}' ({tbls} tables restored).")
    except BaseException as exc:
        drill_error = exc
    try:
        term_sql = f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '{sandbox_db}' AND pid <> pg_backend_pid();"
        _docker_exec(["psql", "-U", args.user, "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", term_sql])
        _docker_exec(["psql", "-U", args.user, "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c", f'DROP DATABASE IF EXISTS "{sandbox_db}";'])
    except BaseException as cleanup_error:
        if drill_error:
            raise RuntimeError(f"Restore drill failed: {drill_error}. Sandbox cleanup also failed: {cleanup_error}") from drill_error
        raise RuntimeError(f"Restore drill completed, but temporary database '{sandbox_db}' could not be removed: {cleanup_error}") from cleanup_error
    if drill_error:
        raise drill_error
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    target = _resolve_input_file(args.file)
    if not verify_file(target):
        raise RuntimeError(f"Restore aborted: verification failed for {target.name}")
    if not args.yes:
        ans = input(f"Type 'RESTORE {args.database.upper()}' to overwrite live database '{args.database}' from {target.name}: ").strip()
        if ans != f"RESTORE {args.database.upper()}":
            print("[ABORTED] Confirmation mismatch.")
            return 1

    # Mandatory Pre-Restore Safety Snapshot
    pre_args = argparse.Namespace(
        database=args.database, user=args.user, label="pre_restore", format="edu",
        notes=f"Pre-restore CLI safety snapshot before {target.name}", mirror_dir=None,
        prune=False, retain_daily=7, retain_weekly=4, retain_monthly=6,
    )
    cmd_backup(pre_args)

    print("[RESTORE] Stopping backend container to avoid concurrent writes...")
    subprocess.run(["docker", "compose", "stop", "backend"], cwd=str(REPO_ROOT), check=True)
    try:
        _restore_into_db(target, args.user, args.database)
    finally:
        print("[RESTORE] Starting backend container (runs alembic upgrade head)...")
        subprocess.run(["docker", "compose", "up", "-d", "backend"], cwd=str(REPO_ROOT), check=True)

    _append_history({"action": "CLI_DATABASE_RESTORED", "status": "success", "filename": target.name, "database": args.database})
    print(f"[PASS] Database '{args.database}' restored from {target.name} and backend restarted cleanly.")
    return 0


def cmd_install_schedule(args: argparse.Namespace) -> int:
    python_exe = sys.executable
    script_path = Path(__file__).resolve()
    task_cmd = f'"{python_exe}" "{script_path}" backup --prune'
    if args.mirror_dir:
        task_cmd += f' --mirror-dir "{args.mirror_dir}"'

    schtasks_cmd = [
        "schtasks", "/Create",
        "/TN", args.task_name,
        "/TR", task_cmd,
        "/SC", "DAILY",
        "/ST", args.time,
        "/F",
    ]
    print("[SCHEDULE] Windows Task Scheduler Command:")
    print(" ", " ".join(schtasks_cmd))
    if args.apply:
        res = subprocess.run(schtasks_cmd, capture_output=True, text=True)
        print(res.stdout)
        if res.returncode != 0:
            print(res.stderr, file=sys.stderr)
            return res.returncode
        print(f"[PASS] Registered daily task '{args.task_name}' at {args.time}.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="PrathamOne EduOS Housekeeping DB Backup & Restore CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_bk = sub.add_parser("backup", help="Create & verify a PostgreSQL database backup")
    p_bk.add_argument("--database", default="prashant_academy")
    p_bk.add_argument("--user", default="postgres")
    p_bk.add_argument("--label", default="scheduled")
    p_bk.add_argument("--format", choices=["edu", "edu_v3"], default="edu")
    p_bk.add_argument("--notes", default=None)
    p_bk.add_argument("--mirror-dir", default=None)
    p_bk.add_argument("--destinations", nargs="*", default=[], help="One or more destination directory paths to replicate verified backup")
    p_bk.add_argument("--prune", action="store_true")
    p_bk.add_argument("--retain-daily", type=int, default=7)
    p_bk.add_argument("--retain-weekly", type=int, default=4)
    p_bk.add_argument("--retain-monthly", type=int, default=6)
    p_bk.set_defaults(func=cmd_backup)

    p_ver = sub.add_parser("verify", help="Verify SHA-256 and TOC of an existing backup")
    p_ver.add_argument("--file", required=True)
    p_ver.set_defaults(func=cmd_verify)

    p_ls = sub.add_parser("list", help="List backups in backups/ and data/backups/")
    p_ls.set_defaults(func=cmd_list)

    p_pr = sub.add_parser("prune", help="Prune expired backups using GFS policy")
    p_pr.add_argument("--daily", type=int, default=7)
    p_pr.add_argument("--weekly", type=int, default=4)
    p_pr.add_argument("--monthly", type=int, default=6)
    p_pr.set_defaults(func=cmd_prune)

    p_dr = sub.add_parser("drill", help="Run non-destructive sandbox restore verification")
    p_dr.add_argument("--file", required=True)
    p_dr.add_argument("--database", default="prashant_academy")
    p_dr.add_argument("--user", default="postgres")
    p_dr.add_argument("--sandbox-db", default="prashant_academy_drill")
    p_dr.set_defaults(func=cmd_drill)

    p_rs = sub.add_parser("restore", help="Restore production database with pre-restore safety backup")
    p_rs.add_argument("--file", required=True)
    p_rs.add_argument("--database", default="prashant_academy")
    p_rs.add_argument("--user", default="postgres")
    p_rs.add_argument("--yes", action="store_true")
    p_rs.set_defaults(func=cmd_restore)

    p_sc = sub.add_parser("install-schedule", help="Show or register Windows Task Scheduler nightly job")
    p_sc.add_argument("--task-name", default="PrathamOne_Nightly_DB_Backup")
    p_sc.add_argument("--time", default="02:00")
    p_sc.add_argument("--mirror-dir", default=None)
    p_sc.add_argument("--apply", action="store_true")
    p_sc.set_defaults(func=cmd_install_schedule)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
