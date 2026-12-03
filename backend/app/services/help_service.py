# /**
#  * @file        help_service.py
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
#  * @created     2026-11-11
#  * @updated     2026-12-03
#  *
#  * @description Service layer for PrathamOne EduOS Help & About Centre: seeding, unified search, contextual routing, support ticketing, CMS governance, product/company info, restricted system health telemetry, and campus LAN onboarding helpers.
#  */

import ipaddress
import json
import os
import secrets
import socket
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, desc, func, or_, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.help import (
    HelpArticle,
    HelpArticleRevision,
    HelpCategory,
    SupportRequest,
    SupportRequestComment,
)
from app.models.institution import Institution
from app.models.settings import InstitutionSetting, SettingAuditLog
from app.models.user import AuditLog, User
from app.services.help_seed_data import (
    HELP_ARTICLES_SEED,
    HELP_CATEGORIES,
    sanitize_build_number,
    sanitize_changelog_markdown,
    sanitize_release_text,
    validate_customer_safe_content,
)
from app.services.housekeeping_service import HousekeepingService
from app.services.license_service import LicenseArtifactError, calculate_license_mode, verify_signed_license_artifact
from app.services.release_service import ReleaseService


ADMIN_ROLES = {"superadmin", "sysadmin", "super_admin", "admin", "principal"}
SYSADMIN_ONLY_ROLES = {"superadmin", "sysadmin", "super_admin"}
SYSTEM_ONLY_PRODUCT_KEYS = {
    "smriti_introduction",
    "smriti_tech_profile",
    "smriti_website",
    "smriti_office",
    "smriti_leadership",
    "smriti_verification_status",
    "deployment_type",
}


def _is_sysadmin(user: User) -> bool:
    return (getattr(user, "role", None) or "").strip().lower() in SYSADMIN_ONLY_ROLES


# Customer-safe canonical module registry mirroring genuinely implemented application capabilities
GENUINE_MODULES_META: List[Dict[str, str]] = [
    {"key": "dashboard", "name": "Dashboard", "guide_slug": "guide-dashboard", "route": "/dashboard"},
    {"key": "students", "name": "Student Management", "guide_slug": "guide-students", "route": "/students"},
    {"key": "admissions", "name": "Admission Management", "guide_slug": "guide-admissions", "route": "/students/add"},
    {"key": "crm", "name": "Lead Management & CRM", "guide_slug": "guide-crm", "route": "/leads"},
    {"key": "fees", "name": "Fee Management", "guide_slug": "guide-fees", "route": "/fees"},
    {"key": "expenses", "name": "Expenses & Cash Register", "guide_slug": "guide-expenses", "route": "/expenses"},
    {"key": "budgeting", "name": "Budgeting & Forecasting", "guide_slug": "guide-budgeting", "route": "/finance/budgets"},
    {"key": "concessions", "name": "Concessions & Waivers", "guide_slug": "guide-concessions", "route": "/fees/concessions"},
    {"key": "scholarships", "name": "Scholarships & Student Benefits", "guide_slug": "guide-scholarships", "route": "/fees/concessions"},
    {"key": "attendance", "name": "Attendance Management", "guide_slug": "guide-attendance", "route": "/attendance"},
    {"key": "timetable", "name": "Timetable Management", "guide_slug": "guide-timetable", "route": "/academic/timetable"},
    {"key": "catalogue", "name": "Master Catalogues & Data Governance", "guide_slug": "guide-catalogue", "route": "/catalogue"},
    {"key": "courses", "name": "Study Materials & Courses", "guide_slug": "guide-courses", "route": "/courses"},
    {"key": "homework", "name": "Homework & Assignments", "guide_slug": "guide-homework", "route": "/homework"},
    {"key": "eduboard", "name": "EduBoard Interactive Classroom", "guide_slug": "guide-eduboard", "route": "/eduboard"},
    {"key": "planning", "name": "Tasks & Planning Center", "guide_slug": "guide-planning", "route": "/planning"},
    {"key": "examinations", "name": "Examination Management", "guide_slug": "guide-examinations", "route": "/examinations"},
    {"key": "results", "name": "Results & Report Cards", "guide_slug": "guide-results", "route": "/examinations/report-cards"},
    {"key": "staff", "name": "Staff Management", "guide_slug": "guide-staff", "route": "/teachers"},
    {"key": "communication", "name": "Communication Management", "guide_slug": "guide-communication", "route": "/communication"},
    {"key": "forms", "name": "Print Forms & KYC Studio", "guide_slug": "guide-forms", "route": "/forms"},
    {"key": "reports", "name": "Reports & Analytics", "guide_slug": "guide-reports", "route": "/reports"},
    {"key": "import_export", "name": "Import & Export Center", "guide_slug": "guide-import-export", "route": "/import-export"},
    {"key": "training", "name": "Training & Simulation Sandbox", "guide_slug": "guide-training", "route": "/training"},
    {"key": "users", "name": "User Accounts & Access Control", "guide_slug": "guide-users", "route": "/users"},
    {"key": "housekeeping", "name": "Housekeeping & Database Governance", "guide_slug": "guide-housekeeping", "route": "/housekeeping"},
    {"key": "licensing", "name": "Software License Activation", "guide_slug": "guide-licensing", "route": "/license-activation"},
    {"key": "releases", "name": "Release Governance & Update Notes", "guide_slug": "guide-releases", "route": "/releases"},
    {"key": "codex", "name": "CodeX Privacy Studio", "guide_slug": "guide-codex", "route": "/codex"},
    {"key": "sysadmin", "name": "System Administrator Governance", "guide_slug": "guide-sysadmin", "route": "/sysadmin"},
    {"key": "settings", "name": "Administration & Settings", "guide_slug": "guide-settings", "route": "/settings"},
]

# Longest prefix wins during contextual resolution
CONTEXTUAL_ROUTE_RULES: List[Tuple[str, str, str]] = [
    ("/fees/concessions", "guide-concessions", "concessions"),
    ("/fees/scholarships", "guide-scholarships", "scholarships"),
    ("/fees/import", "guide-import-export", "import_export"),
    ("/import/fee-register", "guide-import-export", "import_export"),
    ("/import-export", "guide-import-export", "import_export"),
    ("/finance/budgets", "guide-budgeting", "budgeting"),
    ("/finance/variance", "guide-budgeting", "budgeting"),
    ("/finance/forecasts", "guide-budgeting", "budgeting"),
    ("/finance/expenses", "guide-expenses", "expenses"),
    ("/finance/cash-register", "guide-expenses", "expenses"),
    ("/expenses", "guide-expenses", "expenses"),
    ("/cash-register", "guide-expenses", "expenses"),
    ("/cashbook", "guide-expenses", "expenses"),
    ("/fees", "guide-fees", "fees"),
    ("/payments", "guide-fees", "fees"),
    ("/receipt", "tutorial-receipt-generation", "fees"),
    ("/students/admission", "guide-admissions", "admissions"),
    ("/students/add", "guide-admissions", "admissions"),
    ("/students", "guide-students", "students"),
    ("/leads", "guide-crm", "crm"),
    ("/crm", "guide-crm", "crm"),
    ("/examinations/report-cards", "guide-results", "results"),
    ("/examinations/analytics", "guide-results", "results"),
    ("/examinations", "guide-examinations", "examinations"),
    ("/academic/timetable", "guide-timetable", "timetable"),
    ("/timetable", "guide-timetable", "timetable"),
    ("/academic", "branch-class-and-division-setup", "timetable"),
    ("/catalogue", "guide-catalogue", "catalogue"),
    ("/subjects", "guide-catalogue", "catalogue"),
    ("/courses", "guide-courses", "courses"),
    ("/homework", "guide-homework", "homework"),
    ("/eduboard", "guide-eduboard", "eduboard"),
    ("/planning", "guide-planning", "planning"),
    ("/tasks", "guide-planning", "planning"),
    ("/forms-documents", "guide-forms", "forms"),
    ("/forms", "guide-forms", "forms"),
    ("/attendance", "guide-attendance", "attendance"),
    ("/teachers", "guide-staff", "staff"),
    ("/staff", "guide-staff", "staff"),
    ("/teacher-payroll", "guide-staff", "staff"),
    ("/payroll", "guide-staff", "staff"),
    ("/communication", "guide-communication", "communication"),
    ("/reports", "guide-reports", "reports"),
    ("/users", "guide-users", "users"),
    ("/housekeeping", "guide-housekeeping", "housekeeping"),
    ("/license-activation", "guide-licensing", "licensing"),
    ("/admin/releases", "guide-releases", "releases"),
    ("/releases", "guide-releases", "releases"),
    ("/codex", "guide-codex", "codex"),
    ("/sysadmin", "guide-sysadmin", "sysadmin"),
    ("/settings", "guide-settings", "settings"),
    ("/admin/training", "guide-training", "training"),
    ("/training", "guide-training", "training"),
    ("/install", "welcome-to-prathamone-eduos", "dashboard"),
    ("/student-portal", "welcome-to-prathamone-eduos", "dashboard"),
    ("/teacher-portal", "guide-timetable", "timetable"),
    ("/dashboard", "guide-dashboard", "dashboard"),
    ("/help/support", "faq-common-application-errors", "dashboard"),
    ("/help", "welcome-to-prathamone-eduos", "dashboard"),
    ("/", "guide-dashboard", "dashboard"),
]

STATIC_PORTAL_SEARCH_TOPICS: List[Dict[str, Any]] = [
    {
        "type": "portal",
        "slug": "about-product",
        "section": "about_product",
        "title": "About PrathamOne EduOS — Product Overview & Capabilities",
        "summary": "Product introduction, philosophy, available modules, target coaching institutions, and supported deployment models.",
        "route": "/help/about-product",
        "keywords": ["prathamone", "eduos", "product", "capabilities", "modules", "philosophy", "about"],
    },
    {
        "type": "portal",
        "slug": "about-company",
        "section": "about_company",
        "title": "About SmritiSys — Company Profile",
        "summary": "Software developer and product ownership information, portfolio, and official contact channels.",
        "route": "/help/about-company",
        "keywords": ["smritisys", "developer", "company", "jawahar", "contact", "portfolio"],
    },
    {
        "type": "portal",
        "slug": "version-info",
        "section": "version",
        "title": "Product & Version Information",
        "summary": "Live software version, edition, build number, release updates, available modules, and licensing details.",
        "route": "/help/version",
        "keywords": ["version", "build", "release", "license", "edition", "update"],
    },
    {
        "type": "portal",
        "slug": "support-centre",
        "section": "support",
        "title": "Customer Support Centre — Submit & Track Requests",
        "summary": "Contact technical support, submit support tickets, report issues, suggest features, or share product feedback.",
        "route": "/help/support",
        "keywords": ["support", "ticket", "bug", "feature request", "feedback", "contact", "helpdesk"],
    },
]


def _json_loads(raw: Optional[str], fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def _validate_article_safety(title: str, summary: Optional[str], content_markdown: str, tags: List[str]) -> None:
    combined = "\n".join([title or "", summary or "", content_markdown or "", " ".join(tags or [])])
    violations = validate_customer_safe_content(combined)
    if violations:
        raise ValueError(" ".join(violations))


def serialize_category(cat: HelpCategory, article_count: Optional[int] = None) -> Dict[str, Any]:
    return {
        "id": cat.id,
        "slug": cat.slug,
        "name": cat.name,
        "section": cat.section,
        "description": cat.description,
        "icon": cat.icon,
        "sort_order": cat.sort_order,
        "is_active": cat.is_active,
        "article_count": article_count,
    }


def serialize_article(article: HelpArticle, include_content: bool = True) -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "id": article.id,
        "slug": article.slug,
        "category_id": article.category_id,
        "category_slug": article.category.slug if article.category else None,
        "category_name": article.category.name if article.category else None,
        "section": article.section,
        "module_key": article.module_key,
        "title": article.title,
        "summary": article.summary,
        "tags": _json_loads(article.tags, []),
        "required_permissions": _json_loads(article.required_permissions, []),
        "related_routes": _json_loads(article.related_routes, []),
        "related_slugs": _json_loads(article.related_slugs, []),
        "doc_version": article.doc_version,
        "status": article.status,
        "approval_status": article.approval_status,
        "approved_at": article.approved_at.isoformat() if article.approved_at else None,
        "published_at": article.published_at.isoformat() if article.published_at else None,
        "is_system": article.is_system,
        "sort_order": article.sort_order,
        "updated_at": article.updated_at.isoformat() if article.updated_at else None,
    }
    if include_content:
        data["content_markdown"] = article.content_markdown
    return data


def serialize_support_request(req: SupportRequest, include_comments: bool = True, include_internal: bool = False) -> Dict[str, Any]:
    comments_list: List[Dict[str, Any]] = []
    if include_comments and req.comments is not None:
        for c in req.comments:
            if c.is_internal_note and not include_internal:
                continue
            comments_list.append({
                "id": c.id,
                "request_id": c.request_id,
                "author_id": c.author_id,
                "author_name": c.author_name,
                "author_role": c.author_role,
                "message": c.message,
                "is_internal_note": c.is_internal_note,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            })
    return {
        "id": req.id,
        "ticket_number": req.ticket_number,
        "institution_id": req.institution_id,
        "user_id": req.user_id,
        "requester_name": req.user.full_name if req.user else None,
        "requester_role": req.user.role if req.user else None,
        "request_type": req.request_type,
        "category": req.category,
        "priority": req.priority,
        "subject": req.subject,
        "description": req.description,
        "module_key": req.module_key,
        "page_route": req.page_route,
        "error_reference_id": req.error_reference_id,
        "contact_email": req.contact_email,
        "contact_phone": req.contact_phone,
        "status": req.status,
        "resolution_notes": req.resolution_notes,
        "assigned_to_id": req.assigned_to_id,
        "assigned_to_name": req.assigned_to.full_name if req.assigned_to else None,
        "resolved_at": req.resolved_at.isoformat() if req.resolved_at else None,
        "created_at": req.created_at.isoformat() if req.created_at else None,
        "updated_at": req.updated_at.isoformat() if req.updated_at else None,
        "comments": comments_list if include_comments else [],
    }


async def ensure_seeded(db: AsyncSession) -> None:
    """Idempotently seeds categories and customer-facing Help & Legal articles and syncs updated baseline doc versions."""
    expected_cat_slugs = [c["slug"] for c in HELP_CATEGORIES]
    expected_art_versions = {a["slug"]: str(a.get("doc_version") or "1.0") for a in HELP_ARTICLES_SEED}
    cat_cnt = (
        await db.execute(
            select(func.count(HelpCategory.id)).where(HelpCategory.slug.in_(expected_cat_slugs))
        )
    ).scalar_one() or 0
    existing_art_rows = (
        await db.execute(select(HelpArticle.id, HelpArticle.slug, HelpArticle.doc_version, HelpArticle.is_system))
    ).all()
    existing_by_slug = {row.slug: row for row in existing_art_rows}
    needs_seed_or_upgrade = cat_cnt < len(expected_cat_slugs) or any(
        (slug not in existing_by_slug)
        or (existing_by_slug[slug].is_system and existing_by_slug[slug].doc_version != target_ver)
        for slug, target_ver in expected_art_versions.items()
    )
    if not needs_seed_or_upgrade:
        return

    for item in HELP_CATEGORIES:
        await db.execute(
            pg_insert(HelpCategory)
            .values(
                slug=item["slug"],
                name=item["name"],
                section=item["section"],
                description=item["description"],
                icon=item["icon"],
                sort_order=item["sort_order"],
                is_active=True,
            )
            .on_conflict_do_nothing(index_elements=["slug"])
        )

    cat_res = await db.execute(select(HelpCategory))
    existing_cats = {c.slug: c for c in cat_res.scalars().all()}

    now = datetime.now(timezone.utc)
    changed_any = False

    for entry in HELP_ARTICLES_SEED:
        slug = entry["slug"]
        target_ver = str(entry.get("doc_version") or "1.0")
        existing_row = existing_by_slug.get(slug)

        if existing_row is not None:
            if existing_row.is_system and existing_row.doc_version != target_ver:
                _validate_article_safety(
                    entry["title"],
                    entry.get("summary"),
                    entry["content_markdown"],
                    entry.get("tags", []),
                )
                art_obj = await db.get(HelpArticle, existing_row.id)
                if art_obj is not None:
                    art_obj.title = entry["title"]
                    art_obj.summary = entry.get("summary")
                    art_obj.content_markdown = entry["content_markdown"]
                    art_obj.tags = json.dumps(entry.get("tags", []))
                    art_obj.required_permissions = json.dumps(entry.get("required_permissions", []))
                    art_obj.related_routes = json.dumps(entry.get("related_routes", []))
                    art_obj.related_slugs = json.dumps(entry.get("related_slugs", []))
                    art_obj.doc_version = target_ver
                    db.add(
                        HelpArticleRevision(
                            article_id=art_obj.id,
                            doc_version=target_ver,
                            title=entry["title"],
                            summary=entry.get("summary"),
                            content_markdown=entry["content_markdown"],
                            status=art_obj.status,
                            approval_status=art_obj.approval_status,
                            change_note=f"Automated Help & About baseline update to doc v{target_ver}.",
                            changed_by_name="System Baseline",
                        )
                    )
                    changed_any = True
            continue

        _validate_article_safety(
            entry["title"],
            entry.get("summary"),
            entry["content_markdown"],
            entry.get("tags", []),
        )
        cat = existing_cats.get(entry["category_slug"])
        approval_status = entry.get("approval_status", "approved")
        status_val = entry.get("status", "published")
        inserted_id = (
            await db.execute(
                pg_insert(HelpArticle)
                .values(
                    slug=slug,
                    category_id=cat.id if cat else None,
                    section=entry["section"],
                    module_key=entry.get("module_key"),
                    title=entry["title"],
                    summary=entry.get("summary"),
                    content_markdown=entry["content_markdown"],
                    tags=json.dumps(entry.get("tags", [])),
                    required_permissions=json.dumps(entry.get("required_permissions", [])),
                    related_routes=json.dumps(entry.get("related_routes", [])),
                    related_slugs=json.dumps(entry.get("related_slugs", [])),
                    doc_version=target_ver,
                    status=status_val,
                    approval_status=approval_status,
                    approved_at=now if approval_status == "approved" else None,
                    published_at=now if status_val == "published" else None,
                    is_system=True,
                    sort_order=entry.get("sort_order", 0),
                )
                .on_conflict_do_nothing(index_elements=["slug"])
                .returning(HelpArticle.id)
            )
        ).scalar_one_or_none()

        if inserted_id is not None:
            db.add(
                HelpArticleRevision(
                    article_id=inserted_id,
                    doc_version=target_ver,
                    title=entry["title"],
                    summary=entry.get("summary"),
                    content_markdown=entry["content_markdown"],
                    status=status_val,
                    approval_status=approval_status,
                    change_note="Initial verified Help & About Centre baseline.",
                    changed_by_name="System Baseline",
                )
            )
            changed_any = True

    if changed_any:
        await db.flush()


async def list_categories(db: AsyncSession, include_inactive: bool = False) -> List[Dict[str, Any]]:
    await ensure_seeded(db)
    stmt = select(HelpCategory).order_by(HelpCategory.sort_order.asc(), HelpCategory.name.asc())
    if not include_inactive:
        stmt = stmt.where(HelpCategory.is_active == True)  # noqa: E712
    cats = (await db.execute(stmt)).scalars().all()

    count_stmt = (
        select(HelpArticle.category_id, func.count(HelpArticle.id))
        .where(HelpArticle.status != "unpublished")
        .group_by(HelpArticle.category_id)
    )
    counts = dict((await db.execute(count_stmt)).all())
    return [serialize_category(c, article_count=counts.get(c.id, 0)) for c in cats]


async def upsert_category(db: AsyncSession, payload: Dict[str, Any], actor: User) -> Dict[str, Any]:
    await ensure_seeded(db)
    violations = validate_customer_safe_content(f"{payload.get('name', '')}\n{payload.get('description') or ''}")
    if violations:
        raise ValueError(" ".join(violations))
    slug = payload["slug"].strip().lower()
    res = await db.execute(select(HelpCategory).where(HelpCategory.slug == slug))
    cat = res.scalar_one_or_none()
    if cat:
        cat.name = payload["name"]
        cat.section = payload["section"]
        cat.description = payload.get("description")
        cat.icon = payload.get("icon") or cat.icon
        cat.sort_order = payload.get("sort_order", cat.sort_order)
        if "is_active" in payload and payload["is_active"] is not None:
            cat.is_active = bool(payload["is_active"])
    else:
        cat = HelpCategory(
            slug=slug,
            name=payload["name"],
            section=payload["section"],
            description=payload.get("description"),
            icon=payload.get("icon") or "BookOpen",
            sort_order=payload.get("sort_order", 10),
            is_active=payload.get("is_active", True),
        )
        db.add(cat)
    await db.flush()
    db.add(
        AuditLog(
            user_id=actor.id,
            action="HELP_CATEGORY_UPSERT",
            resource_type="help_category",
            resource_id=cat.id,
            new_data=json.dumps({"slug": cat.slug, "name": cat.name, "section": cat.section}),
            details=f"Updated Help category '{cat.name}'",
        )
    )
    await db.flush()
    return serialize_category(cat)


async def list_articles(
    db: AsyncSession,
    section: Optional[str] = None,
    category_slug: Optional[str] = None,
    module_key: Optional[str] = None,
    include_unpublished: bool = False,
    limit: int = 200,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    await ensure_seeded(db)
    stmt = (
        select(HelpArticle)
        .options(selectinload(HelpArticle.category))
        .order_by(HelpArticle.sort_order.asc(), HelpArticle.title.asc())
    )
    if section:
        stmt = stmt.where(HelpArticle.section == section)
    if module_key:
        stmt = stmt.where(HelpArticle.module_key == module_key)
    if category_slug:
        stmt = stmt.join(HelpCategory, HelpArticle.category_id == HelpCategory.id).where(
            HelpCategory.slug == category_slug
        )
    if not include_unpublished:
        # Legal items remain visible with explicit pending_approval status banner,
        # while drafts/unpublished non-legal items are hidden unless governed view.
        stmt = stmt.where(
            or_(
                HelpArticle.status == "published",
                and_(HelpArticle.section == "legal", HelpArticle.status == "pending_approval"),
            )
        )
    stmt = stmt.limit(limit).offset(offset)
    articles = (await db.execute(stmt)).scalars().all()
    return [serialize_article(a, include_content=False) for a in articles]


async def get_article_by_slug(
    db: AsyncSession,
    slug: str,
    include_unpublished: bool = False,
) -> Optional[Dict[str, Any]]:
    await ensure_seeded(db)
    stmt = (
        select(HelpArticle)
        .options(selectinload(HelpArticle.category))
        .where(HelpArticle.slug == slug)
    )
    article = (await db.execute(stmt)).scalar_one_or_none()
    if not article:
        return None
    if not include_unpublished and article.status in ("draft", "unpublished"):
        return None

    data = serialize_article(article, include_content=True)
    rel_slugs = data.get("related_slugs") or []
    related_items: List[Dict[str, Any]] = []
    if rel_slugs:
        rel_stmt = (
            select(HelpArticle)
            .options(selectinload(HelpArticle.category))
            .where(HelpArticle.slug.in_(rel_slugs))
        )
        if not include_unpublished:
            rel_stmt = rel_stmt.where(HelpArticle.status.in_(["published", "pending_approval"]))
        rel_rows = (await db.execute(rel_stmt)).scalars().all()
        by_slug = {r.slug: serialize_article(r, include_content=False) for r in rel_rows}
        related_items = [by_slug[s] for s in rel_slugs if s in by_slug]
    data["related_articles"] = related_items
    return data


async def search_help(
    db: AsyncSession,
    query: str,
    section: Optional[str] = None,
    category_slug: Optional[str] = None,
    include_unpublished: bool = False,
) -> Dict[str, Any]:
    await ensure_seeded(db)
    q = (query or "").strip()
    stmt = (
        select(HelpArticle)
        .options(selectinload(HelpArticle.category))
        .order_by(HelpArticle.sort_order.asc(), HelpArticle.title.asc())
    )
    if section:
        stmt = stmt.where(HelpArticle.section == section)
    if category_slug:
        stmt = stmt.join(HelpCategory, HelpArticle.category_id == HelpCategory.id).where(
            HelpCategory.slug == category_slug
        )
    if not include_unpublished:
        stmt = stmt.where(
            or_(
                HelpArticle.status == "published",
                and_(HelpArticle.section == "legal", HelpArticle.status == "pending_approval"),
            )
        )

    ql = q.lower()
    terms = [t for t in ql.split() if len(t) >= 2] if ql else []
    if ql:
        sql_filters = [
            HelpArticle.title.ilike(f"%{q}%"),
            HelpArticle.summary.ilike(f"%{q}%"),
            HelpArticle.tags.ilike(f"%{q}%"),
            HelpArticle.content_markdown.ilike(f"%{q}%"),
        ]
        for term in terms:
            sql_filters.extend([
                HelpArticle.title.ilike(f"%{term}%"),
                HelpArticle.summary.ilike(f"%{term}%"),
                HelpArticle.tags.ilike(f"%{term}%"),
                HelpArticle.content_markdown.ilike(f"%{term}%"),
            ])
        stmt = stmt.where(or_(*sql_filters)).limit(100)
    else:
        stmt = stmt.limit(60)

    all_articles = (await db.execute(stmt)).scalars().all()
    scored_results: List[Tuple[int, Dict[str, Any]]] = []

    for art in all_articles:
        tags_list = _json_loads(art.tags, [])
        hay_title = art.title.lower()
        hay_summary = (art.summary or "").lower()
        hay_tags = " ".join(str(t).lower() for t in tags_list)
        hay_body = (art.content_markdown or "").lower()

        if not ql:
            score = 1
        else:
            score = 0
            if ql in hay_title:
                score += 40
            if ql in hay_tags:
                score += 30
            if ql in hay_summary:
                score += 20
            if ql in hay_body:
                score += 10
            for term in terms:
                if term in hay_title:
                    score += 12
                if term in hay_tags:
                    score += 10
                if term in hay_summary:
                    score += 6
                if term in hay_body:
                    score += 3
        if score > 0:
            item = serialize_article(art, include_content=False)
            item["type"] = "article"
            item["route"] = f"/help/legal/{art.slug}" if art.section == "legal" else f"/help/article/{art.slug}"
            scored_results.append((score, item))

    # Include verified static product/company/support portal destinations in unified search
    portal_hits: List[Tuple[int, Dict[str, Any]]] = []
    if not category_slug and (not section or section in ("about_product", "about_company", "version", "support")):
        for p in STATIC_PORTAL_SEARCH_TOPICS:
            if section and p["section"] != section:
                continue
            p_title = p["title"].lower()
            p_summary = p["summary"].lower()
            p_kw = " ".join(p["keywords"])
            if not ql:
                pscore = 1
            else:
                pscore = 0
                if ql in p_title:
                    pscore += 35
                if ql in p_kw:
                    pscore += 25
                if ql in p_summary:
                    pscore += 15
                for term in terms:
                    if term in p_title or term in p_kw:
                        pscore += 10
            if pscore > 0:
                portal_hits.append((pscore, {
                    "type": "portal",
                    "slug": p["slug"],
                    "section": p["section"],
                    "title": p["title"],
                    "summary": p["summary"],
                    "route": p["route"],
                    "tags": p["keywords"],
                }))

    combined = sorted(scored_results + portal_hits, key=lambda x: (-x[0], x[1]["title"]))
    results = [item for _, item in combined[:40]]

    suggestions = [
        "Fee Collection",
        "Concessions & Waivers",
        "Scholarships",
        "Student Admission",
        "Attendance",
        "Report Cards",
        "Receipt Printing",
        "About SmritiSys",
    ]
    if ql:
        matched_titles = [r["title"] for r in results[:6]]
        suggestions = matched_titles or suggestions[:5]

    return {
        "query": q,
        "total": len(results),
        "results": results,
        "suggestions": suggestions,
    }


async def resolve_contextual_help(
    db: AsyncSession,
    route_path: Optional[str] = None,
    module_key: Optional[str] = None,
) -> Dict[str, Any]:
    await ensure_seeded(db)
    target_slug = "welcome-to-prathamone-eduos"
    resolved_module = module_key or "dashboard"

    clean_route = (route_path or "/").split("?")[0].strip() or "/"
    article: Optional[Dict[str, Any]] = None

    if module_key:
        mod_map = {m["key"]: m["guide_slug"] for m in GENUINE_MODULES_META}
        if module_key in mod_map:
            target_slug = mod_map[module_key]
        else:
            custom_mod_row = (
                await db.execute(
                    select(HelpArticle.slug)
                    .where(
                        HelpArticle.module_key == module_key,
                        HelpArticle.status == "published",
                    )
                    .order_by(HelpArticle.is_system.asc(), HelpArticle.sort_order.asc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            if custom_mod_row:
                target_slug = custom_mod_row
    else:
        # Prefer explicit custom CMS articles mapped to matching route prefix before static route rules
        if clean_route != "/":
            custom_rows = (
                await db.execute(
                    select(HelpArticle.slug, HelpArticle.module_key, HelpArticle.related_routes)
                    .where(
                        HelpArticle.is_system == False,  # noqa: E712
                        HelpArticle.status == "published",
                        HelpArticle.related_routes.isnot(None),
                    )
                    .order_by(HelpArticle.sort_order.asc())
                )
            ).all()
            best_len = -1
            for row in custom_rows:
                routes = _json_loads(row.related_routes, [])
                if not isinstance(routes, list):
                    continue
                for pref in routes:
                    pref_str = str(pref or "").strip()
                    if not pref_str:
                        continue
                    if (
                        (clean_route == pref_str or (pref_str != "/" and clean_route.startswith(pref_str)))
                        and len(pref_str) > best_len
                    ):
                        best_len = len(pref_str)
                        target_slug = row.slug
                        resolved_module = row.module_key or resolved_module
        if target_slug == "welcome-to-prathamone-eduos":
            for prefix, slug, mod_k in CONTEXTUAL_ROUTE_RULES:
                if clean_route == prefix or (prefix != "/" and clean_route.startswith(prefix)):
                    target_slug = slug
                    resolved_module = mod_k
                    break

    article = await get_article_by_slug(db, target_slug, include_unpublished=False)
    if not article:
        article = await get_article_by_slug(db, "welcome-to-prathamone-eduos", include_unpublished=False)
    return {
        "route_path": clean_route,
        "module_key": resolved_module,
        "article": article,
        "help_route": f"/help/article/{article['slug']}" if article else "/help",
    }


async def create_article(db: AsyncSession, payload: Dict[str, Any], actor: User) -> Dict[str, Any]:
    await ensure_seeded(db)
    slug = payload["slug"].strip().lower()
    dup = (await db.execute(select(HelpArticle).where(HelpArticle.slug == slug))).scalar_one_or_none()
    if dup:
        raise ValueError(f"An article with slug '{slug}' already exists.")

    tags = payload.get("tags") or []
    _validate_article_safety(payload["title"], payload.get("summary"), payload["content_markdown"], tags)

    cat_id = payload.get("category_id")
    if not cat_id and payload.get("category_slug"):
        cat = (
            await db.execute(select(HelpCategory).where(HelpCategory.slug == payload["category_slug"]))
        ).scalar_one_or_none()
        cat_id = cat.id if cat else None

    section = payload["section"]
    status_val = payload.get("status") or ("pending_approval" if section == "legal" else "draft")
    approval_val = payload.get("approval_status") or ("pending_approval" if section == "legal" else "approved")
    if section == "legal" and status_val == "published" and approval_val != "approved":
        raise ValueError("Legal documents cannot be published without explicit approval status.")
    if section == "legal" and approval_val == "approved" and not _is_sysadmin(actor):
        raise PermissionError(
            "Maker-checker governance requires a second authorized reviewer or System Administrator to approve newly drafted legal documents."
        )

    now = datetime.now(timezone.utc)
    article = HelpArticle(
        slug=slug,
        category_id=cat_id,
        section=section,
        module_key=payload.get("module_key"),
        title=payload["title"].strip(),
        summary=payload.get("summary"),
        content_markdown=payload["content_markdown"],
        tags=json.dumps(tags),
        required_permissions=json.dumps(payload.get("required_permissions") or []),
        related_routes=json.dumps(payload.get("related_routes") or []),
        related_slugs=json.dumps(payload.get("related_slugs") or []),
        doc_version=payload.get("doc_version") or "1.0",
        status=status_val,
        approval_status=approval_val,
        approved_by_id=actor.id if approval_val == "approved" else None,
        approved_at=now if approval_val == "approved" else None,
        published_at=now if status_val == "published" else None,
        is_system=False,
        sort_order=payload.get("sort_order", 100),
        created_by_id=actor.id,
        updated_by_id=actor.id,
    )
    db.add(article)
    await db.flush()

    db.add(
        HelpArticleRevision(
            article_id=article.id,
            doc_version=article.doc_version,
            title=article.title,
            summary=article.summary,
            content_markdown=article.content_markdown,
            status=article.status,
            approval_status=article.approval_status,
            change_note=payload.get("change_note") or "Article created via Help Governance.",
            changed_by_id=actor.id,
            changed_by_name=actor.full_name or actor.username,
        )
    )
    db.add(
        AuditLog(
            user_id=actor.id,
            action="HELP_ARTICLE_CREATE",
            resource_type="help_article",
            resource_id=article.id,
            new_data=json.dumps({"slug": article.slug, "section": article.section, "status": article.status}),
            details=f"Created help article '{article.title}'",
        )
    )
    await db.flush()
    return await get_article_by_slug(db, article.slug, include_unpublished=True)  # type: ignore


async def update_article(db: AsyncSession, article_id: int, payload: Dict[str, Any], actor: User) -> Dict[str, Any]:
    await ensure_seeded(db)
    article = (
        await db.execute(
            select(HelpArticle).options(selectinload(HelpArticle.category)).where(HelpArticle.id == article_id)
        )
    ).scalar_one_or_none()
    if not article:
        raise LookupError("Help article not found.")

    next_title = payload.get("title", article.title).strip()
    next_summary = payload.get("summary", article.summary)
    next_content = payload.get("content_markdown", article.content_markdown)
    content_modified = next_content != article.content_markdown
    next_tags = payload.get("tags") if payload.get("tags") is not None else _json_loads(article.tags, [])
    _validate_article_safety(next_title, next_summary, next_content, next_tags)

    old_snapshot = {
        "title": article.title,
        "doc_version": article.doc_version,
        "status": article.status,
        "approval_status": article.approval_status,
    }

    if "category_id" in payload and payload["category_id"] is not None:
        article.category_id = payload["category_id"]
    elif payload.get("category_slug"):
        cat = (
            await db.execute(select(HelpCategory).where(HelpCategory.slug == payload["category_slug"]))
        ).scalar_one_or_none()
        if cat:
            article.category_id = cat.id

    article.title = next_title
    article.summary = next_summary
    article.content_markdown = next_content
    article.tags = json.dumps(next_tags)
    if payload.get("module_key") is not None:
        article.module_key = payload["module_key"] or None
    if payload.get("required_permissions") is not None:
        article.required_permissions = json.dumps(payload["required_permissions"])
    if payload.get("related_routes") is not None:
        article.related_routes = json.dumps(payload["related_routes"])
    if payload.get("related_slugs") is not None:
        article.related_slugs = json.dumps(payload["related_slugs"])
    if payload.get("doc_version"):
        article.doc_version = payload["doc_version"].strip()
    if payload.get("sort_order") is not None:
        article.sort_order = payload["sort_order"]

    now = datetime.now(timezone.utc)
    if article.section == "legal" and content_modified and not _is_sysadmin(actor):
        if payload.get("approval_status") == "approved":
            raise PermissionError(
                "Maker-checker governance requires a second authorized reviewer or System Administrator to approve modified legal content."
            )
        article.approval_status = "pending_approval"
        article.approved_by_id = None
        article.approved_at = None
        if article.status == "published":
            article.status = "pending_approval"

    if payload.get("approval_status") is not None:
        if payload["approval_status"] == "approved" and article.section == "legal":
            if article.is_system and not _is_sysadmin(actor):
                raise PermissionError(
                    "System-wide legal compliance documents require System Administrator approval."
                )
            last_editor_id = article.updated_by_id or article.created_by_id
            if not _is_sysadmin(actor) and last_editor_id == actor.id:
                raise PermissionError(
                    "Maker-checker governance prevents self-approving legal documents you authored or last edited."
                )
        article.approval_status = payload["approval_status"]
        if article.approval_status == "approved":
            article.approved_by_id = actor.id
            article.approved_at = now
        else:
            article.approved_by_id = None
            article.approved_at = None

    if payload.get("status") is not None:
        if article.section == "legal" and payload["status"] == "published" and article.approval_status != "approved":
            raise ValueError("Legal documents require explicit approval before publishing.")
        article.status = payload["status"]
        if article.status == "published" and not article.published_at:
            article.published_at = now

    article.updated_by_id = actor.id
    await db.flush()

    db.add(
        HelpArticleRevision(
            article_id=article.id,
            doc_version=article.doc_version,
            title=article.title,
            summary=article.summary,
            content_markdown=article.content_markdown,
            status=article.status,
            approval_status=article.approval_status,
            change_note=payload.get("change_note") or "Updated via Help Governance.",
            changed_by_id=actor.id,
            changed_by_name=actor.full_name or actor.username,
        )
    )
    db.add(
        AuditLog(
            user_id=actor.id,
            action="HELP_ARTICLE_UPDATE",
            resource_type="help_article",
            resource_id=article.id,
            old_data=json.dumps(old_snapshot),
            new_data=json.dumps({
                "title": article.title,
                "doc_version": article.doc_version,
                "status": article.status,
                "approval_status": article.approval_status,
            }),
            details=f"Updated help article '{article.title}' (v{article.doc_version})",
        )
    )
    await db.flush()
    return await get_article_by_slug(db, article.slug, include_unpublished=True)  # type: ignore


async def toggle_publish_article(
    db: AsyncSession,
    article_id: int,
    publish: bool,
    approve: Optional[bool],
    actor: User,
) -> Dict[str, Any]:
    await ensure_seeded(db)
    article = (
        await db.execute(select(HelpArticle).where(HelpArticle.id == article_id))
    ).scalar_one_or_none()
    if not article:
        raise LookupError("Help article not found.")

    now = datetime.now(timezone.utc)
    if approve is True:
        if article.section == "legal":
            if article.is_system and not _is_sysadmin(actor):
                raise PermissionError(
                    "System-wide legal compliance documents require System Administrator approval."
                )
            last_editor_id = article.updated_by_id or article.created_by_id
            if not _is_sysadmin(actor) and last_editor_id == actor.id:
                raise PermissionError(
                    "Maker-checker governance prevents self-approving legal documents you authored or last edited."
                )
        article.approval_status = "approved"
        article.approved_by_id = actor.id
        article.approved_at = now
    elif approve is False:
        article.approval_status = "pending_approval"
        article.approved_by_id = None
        article.approved_at = None

    if publish:
        if article.section == "legal" and article.approval_status != "approved":
            raise ValueError("Legal & Compliance articles must be marked Approved before publishing.")
        article.status = "published"
        article.published_at = now
    else:
        article.status = "pending_approval" if article.section == "legal" else "unpublished"

    article.updated_by_id = actor.id
    await db.flush()

    db.add(
        HelpArticleRevision(
            article_id=article.id,
            doc_version=article.doc_version,
            title=article.title,
            summary=article.summary,
            content_markdown=article.content_markdown,
            status=article.status,
            approval_status=article.approval_status,
            change_note=f"Publication status updated to '{article.status}' ({article.approval_status}).",
            changed_by_id=actor.id,
            changed_by_name=actor.full_name or actor.username,
        )
    )
    await db.flush()
    return await get_article_by_slug(db, article.slug, include_unpublished=True)  # type: ignore


async def list_article_revisions(db: AsyncSession, article_id: int) -> List[Dict[str, Any]]:
    res = await db.execute(
        select(HelpArticleRevision)
        .where(HelpArticleRevision.article_id == article_id)
        .order_by(desc(HelpArticleRevision.created_at), desc(HelpArticleRevision.id))
    )
    rows = res.scalars().all()
    return [
        {
            "id": r.id,
            "article_id": r.article_id,
            "doc_version": r.doc_version,
            "title": r.title,
            "summary": r.summary,
            "status": r.status,
            "approval_status": r.approval_status,
            "change_note": r.change_note,
            "changed_by_name": r.changed_by_name,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


async def _get_product_about_settings(db: AsyncSession, institution_id: Optional[int]) -> Dict[str, Any]:
    if not institution_id:
        inst = (await db.execute(select(Institution).limit(1))).scalar_one_or_none()
        institution_id = inst.id if inst else None
    if not institution_id:
        return {}
    rows = (
        await db.execute(
            select(InstitutionSetting).where(
                and_(
                    InstitutionSetting.institution_id == institution_id,
                    InstitutionSetting.category == "product_about",
                )
            )
        )
    ).scalars().all()
    parsed: Dict[str, Any] = {}
    for row in rows:
        if row.data_type == "json":
            parsed[row.key] = _json_loads(row.value, row.value)
        else:
            parsed[row.key] = row.value
    return parsed


async def _get_runtime_license_display(
    db: AsyncSession,
    institution_id: int | None,
) -> Dict[str, str | None]:
    if not institution_id:
        return {
            "license_status": "Not activated",
            "license_validity": "No active license snapshot",
            "license_verification_status": "not_activated",
        }
    setting = (
        await db.execute(
            select(InstitutionSetting).where(
                InstitutionSetting.institution_id == institution_id,
                InstitutionSetting.key == "license.artifact",
            )
        )
    ).scalar_one_or_none()
    if not setting or not setting.value:
        return {
            "license_status": "Not activated",
            "license_validity": "No active license snapshot",
            "license_verification_status": "not_activated",
        }
    try:
        envelope = json.loads(setting.value)
        payload = verify_signed_license_artifact(envelope, settings.LICENSE_PUBLIC_KEYS_JSON)
    except (json.JSONDecodeError, LicenseArtifactError, TypeError):
        return {
            "license_status": "Invalid signed license",
            "license_validity": "Unable to verify license validity",
            "license_verification_status": "invalid",
        }

    mode = calculate_license_mode(payload)
    status = str(payload.get("status") or "").upper()
    if status == "SUSPENDED":
        license_status = "Suspended"
    elif mode == "active":
        license_status = "Active"
    elif mode == "grace":
        license_status = "Grace period"
    elif status == "EXPIRED":
        license_status = "Expired (evaluation mode)"
    elif status == "DRAFT":
        license_status = "Evaluation"
    else:
        license_status = "Re-verification required (evaluation mode)"

    expires_at = payload.get("expires_at")
    if isinstance(expires_at, str) and expires_at:
        try:
            expiry_date = datetime.fromisoformat(expires_at[:10]).date()
            label = "Valid through" if expiry_date >= datetime.now(timezone.utc).date() else "Expired on"
            license_validity = f"{label} {expiry_date.strftime('%d %b %Y')}"
        except ValueError:
            license_validity = "Invalid expiry date in signed license"
    elif payload.get("license_model") == "on_premise_perpetual":
        license_validity = "Perpetual"
    else:
        license_validity = "No expiry date in signed license"

    return {
        "license_status": license_status,
        "license_validity": license_validity,
        "license_verification_status": mode,
    }


async def get_product_and_version_info(
    db: AsyncSession,
    institution_id: Optional[int] = None,
) -> Dict[str, Any]:
    current_release = await ReleaseService.get_current_release(db)
    custom = await _get_product_about_settings(db, institution_id)

    version_number = (
        current_release.get("version")
        if current_release and current_release.get("version")
        else settings.VERSION
    )
    build_number = sanitize_build_number(
        current_release.get("build_number")
        if current_release and current_release.get("build_number")
        else settings.BUILD_NUMBER
    )
    release_date = (
        current_release.get("published_at")
        if current_release and current_release.get("published_at")
        else settings.BUILD_DATE
    )
    latest_update_title = sanitize_release_text(
        current_release.get("title") if current_release else f"PrathamOne EduOS v{version_number}"
    )
    latest_update_notes = sanitize_changelog_markdown(
        current_release.get("release_notes_markdown") if current_release else None
    )

    inst: Optional[Institution] = None
    if institution_id:
        inst = (await db.execute(select(Institution).where(Institution.id == institution_id))).scalar_one_or_none()
    if not inst:
        inst = (await db.execute(select(Institution).limit(1))).scalar_one_or_none()
    runtime_license = await _get_runtime_license_display(db, inst.id if inst else institution_id)

    env_val = str(getattr(settings, "RELEASE_CHANNEL", "stable") or "stable").lower()
    default_deployment = "Institutional Dedicated Deployment (Desktop / Local Web Portal)"
    if env_val in ("beta", "staging"):
        default_deployment = "Institutional Managed Evaluation Deployment"

    return {
        "about_product": {
            "product_name": settings.PRODUCT_NAME,
            "product_category": "Education Management Operating System",
            "edition": settings.EDITION,
            "introduction": custom.get("product_introduction") or (
                "PrathamOne EduOS is an enterprise-grade Education Management Operating System tailored "
                "for coaching institutes and competitive exam academies. It unifies admissions, student "
                "lifecycles, academic schedules, attendance, examinations, fee accounting, concessions, "
                "scholarships, staff payroll, communication, and analytics in one connected workspace."
            ),
            "vision": custom.get("product_vision") or (
                "Empower coaching institutions of every size with transparent, auditable, and paperless "
                "academic and financial operations."
            ),
            "mission": custom.get("product_mission") or (
                "Deliver reliable Single Source of Truth workflows that save faculty and coordinator time, "
                "strengthen fee ledger integrity, and improve communication with parents and students."
            ),
            "vision_mission_status": custom.get("vision_mission_status") or "baseline_pending_commercial_signoff",
            "philosophy": [
                "Single Source of Truth (SSOT): Zero duplicate masters across student, user, subject, and fee ledgers.",
                "View-First Governance: Safe read-only screens by default requiring intentional Edit Mode activation.",
                "Financial Ledger Integrity: Immutable receipts, maker-checker concessions, and period-locked accounting.",
                "Role-Scoped Accountability: Tailored workspaces for Administrators, Principals, Accountants, Teachers, Staff, and Students.",
            ],
            "core_capabilities": [
                "End-to-end CRM Lead Pipeline & Student Admission Conversion",
                "Student Directory, Batch Enrollments, Exit/Reactivation & Printable ID Cards",
                "Configurable Fee Structures, Invoicing, Multi-Mode Collection Desk & Print-Matched A5/A4 PDF Official Receipts",
                "Governed Concessions, Waivers, Merit Scholarships & Sponsor Settlement Tracking",
                "Daily Roll Call, QR Self-Check Terminal, Monthly Register & Absentee Alerts",
                "Conflict-Checked Weekly Division Timetable & Teacher/Student Schedule Portals",
                "Homework & Assignment Studio with Batch/Individual Targeting, Versioned Student Submissions & Grading",
                "PrathamOne EduBoard Digital Classroom (Whiteboard, Greenboard, PDF Annotation, Display Modes & Pop-Out Sync)",
                "Examination Scheduling, Marks Entry, Merit Analytics & Consolidated Report Cards",
                "Unified Faculty & Staff Dossiers, Attendance/Leave Tracking & Teacher Payroll Vouchers",
                "WhatsApp, Email & SMS Communication Center with Expiring Document Sharing",
                "Interactive Tabular Analytics & XLSX/CSV Management Reporting",
            ],
            "available_modules": GENUINE_MODULES_META,
            "target_institutions": [
                "Coaching Institutes & Competitive Test Prep Academies (Foundation, JEE, NEET, CET, Commerce)",
                "Board & Tuition Academies (Standards 1–12)",
                "Skill & Subject-Specific Study Centres",
            ],
            "supported_deployment_models": [
                "Institutional Local / LAN Dedicated Deployment (Desktop & Browser Access)",
                "Hosted Private Institutional Cloud Deployment",
            ],
            "editions": [
                {
                    "name": settings.EDITION,
                    "status": "Active Installed Edition",
                    "description": "Designed for coaching institutes, tuition academies, and multi-batch study centres.",
                }
            ],
        },
        "about_company": {
            "developer_owner_label": "SmritiSys",
            "smriti_systems": {
                "company_name": "SmritiSys",
                "introduction": custom.get("smriti_introduction") or (
                    "SmritiSys develops and owns PrathamOne EduOS, an education operating system for "
                    "coaching institutes and other learning organizations."
                ),
                "technology_profile": custom.get("smriti_tech_profile") or (
                    "Focused on connected software products and practical business operations."
                ),
                "official_website": custom.get("smriti_website") or "https://smritisys.com",
                "registered_office": custom.get("smriti_office") or None,
                "leadership_note": custom.get("smriti_leadership") or None,
                "verification_status": custom.get("smriti_verification_status") or "pending_management_verification",
            },
            "aitdl": {
                "company_name": "SmritiSys",
                "product_architect": settings.AUTHOR,
                "introduction": "SmritiSys develops software products for education and business operations.",
                "official_website": "https://smritisys.com",
                "product_website": "https://prathamone.com",
                "support_phones": ["9323 023 007", "9324 117 007"],
                "support_email": "support@prathamone.com",
                "general_email": "contact@prathamone.com",
                "copyright_notice": "Copyright © 2026 SmritiSys. All rights reserved.",
                "product_portfolio": [
                    {
                        "name": "PrathamOne",
                        "tagline": "Education Operating System",
                        "website": "https://prathamone.com",
                        "description": "Enterprise coaching & institutional academic/financial operations suite.",
                    },
                    {
                        "name": "SmritiBooks",
                        "tagline": "Financial & Institutional Ledger",
                        "website": "https://smritibooks.com",
                        "description": "Accounting & Bookkeeping Software",
                    },
                    {
                        "name": "SmritiSys",
                        "tagline": "Platform & Automation Core",
                        "website": "https://smritisys.com",
                        "description": "E-commerce, Inventory & Warehouse Management",
                    },
                ],
            },
            "subscribing_institution": {
                "name": inst.name if inst else "Configured Coaching Institute",
                "code": inst.code if inst else None,
                "identity_separation_notice": (
                    "Institutional profile branding, student rosters, and financial ledgers belong exclusively "
                    "to the subscribing academy above, distinct from the software owner (SmritiSys)."
                ),
            },
        },
        "version_info": {
            "product_name": settings.PRODUCT_NAME,
            "product_edition": settings.EDITION,
            "version_number": version_number,
            "build_number": build_number,
            "release_date": release_date,
            "release_channel": settings.RELEASE_CHANNEL,
            "release_status": (
                current_release.get("status") if current_release else settings.RELEASE_STATUS
            ),
            **runtime_license,
            "deployment_type": custom.get("deployment_type") or default_deployment,
            "available_modules_count": len(GENUINE_MODULES_META),
            "available_modules": GENUINE_MODULES_META,
            "latest_update": {
                "version": version_number,
                "title": latest_update_title,
                "published_at": release_date,
                "notes_markdown": latest_update_notes,
            },
        },
    }


async def update_product_about_metadata(
    db: AsyncSession,
    institution_id: Optional[int],
    updates: Dict[str, Any],
    actor: User,
) -> Dict[str, Any]:
    allowed_keys = {
        "product_introduction",
        "product_vision",
        "product_mission",
        "vision_mission_status",
        "smriti_introduction",
        "smriti_tech_profile",
        "smriti_website",
        "smriti_office",
        "smriti_leadership",
        "smriti_verification_status",
        "deployment_type",
    }
    if not institution_id:
        inst = (await db.execute(select(Institution).limit(1))).scalar_one_or_none()
        if not inst:
            raise ValueError("No active institution found for storing product metadata.")
        institution_id = inst.id

    existing_rows = (
        await db.execute(
            select(InstitutionSetting).where(
                and_(
                    InstitutionSetting.institution_id == institution_id,
                    InstitutionSetting.category == "product_about",
                )
            )
        )
    ).scalars().all()
    existing_by_key = {row.key: row for row in existing_rows}
    is_sys = _is_sysadmin(actor)

    for k, v in updates.items():
        if k not in allowed_keys or v is None:
            continue
        str_val = str(v)
        existing = existing_by_key.get(k)
        prev_val = existing.value if existing else None

        # Skip redundant writes when nothing changed (or blank submitted for an unset field)
        if prev_val == str_val or (prev_val is None and str_val == ""):
            continue

        if k in SYSTEM_ONLY_PRODUCT_KEYS and not is_sys:
            raise PermissionError(
                "System Administrator privileges are required to modify commercial license or software vendor identity settings."
            )

        violations = validate_customer_safe_content(str_val)
        if violations:
            raise ValueError(f"Invalid content in '{k}': {' '.join(violations)}")

        if existing:
            existing.value = str_val
            existing.updated_by_id = actor.id
        else:
            db.add(
                InstitutionSetting(
                    institution_id=institution_id,
                    category="product_about",
                    key=k,
                    value=str_val,
                    data_type="string",
                    updated_by_id=actor.id,
                )
            )
        db.add(
            SettingAuditLog(
                institution_id=institution_id,
                setting_key=f"product_about.{k}",
                category="product_about",
                previous_value=prev_val,
                new_value=str_val,
                changed_by_id=actor.id,
                changed_by_name=actor.full_name or actor.username,
                reason=updates.get("change_note") or "Updated Help & About product metadata.",
            )
        )
    await db.flush()
    return await get_product_and_version_info(db, institution_id)


def _resolve_expected_alembic_head() -> str:
    """Resolve the authoritative Alembic head revision bundled with backend code."""
    try:
        from pathlib import Path
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        backend_root = Path(__file__).resolve().parents[2]
        alembic_ini = backend_root / "alembic.ini"
        if alembic_ini.is_file():
            cfg = Config(str(alembic_ini))
            cfg.set_main_option("script_location", str(backend_root / "alembic"))
            heads = ScriptDirectory.from_config(cfg).get_heads()
            if heads:
                return heads[0]
    except Exception:
        pass
    return "063_default_india_network"


async def get_system_information(
    db: AsyncSession,
    institution_id: Optional[int] = None,
    frontend_version: Optional[str] = None,
    frontend_build: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Restricted Admin-only system telemetry.
    Strictly redacts passwords, API keys, DB credentials, internal file paths, and infrastructure IPs.
    """
    db_status = "Connected"
    latency_ms: Optional[float] = None
    db_alembic_version: Optional[str] = None
    try:
        t0 = time.perf_counter()
        await db.execute(text("SELECT 1"))
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        try:
            db_alembic_version = (
                await db.execute(text("SELECT version_num FROM alembic_version LIMIT 1"))
            ).scalar_one_or_none()
        except Exception:
            db_alembic_version = None
    except Exception:
        db_status = "Unavailable"

    if not institution_id:
        inst = (await db.execute(select(Institution).limit(1))).scalar_one_or_none()
        institution_id = inst.id if inst else None

    settings_map: Dict[Tuple[str, str], str] = {}
    if institution_id:
        rows = (
            await db.execute(
                select(InstitutionSetting).where(
                    and_(
                        InstitutionSetting.institution_id == institution_id,
                        InstitutionSetting.category.in_(["communication", "integrations", "product_about"]),
                    )
                )
            )
        ).scalars().all()
        for r in rows:
            settings_map[(r.category, r.key)] = r.value

    def _bool_val(cat: str, key: str, default: bool = False) -> bool:
        raw = settings_map.get((cat, key))
        if raw is None:
            return default
        return str(raw).strip().lower() in ("true", "1", "yes", "enabled")

    # Safe backup summary via HousekeepingService (no filesystem paths leaked)
    backups = HousekeepingService.list_backups()
    verified_backups = [b for b in backups if b.get("verified")]
    latest_bk = verified_backups[0] if verified_backups else (backups[0] if backups else None)
    hk_policy = await HousekeepingService.get_housekeeping_policy(db, institution_id or 1) if institution_id else {}

    product_data = await get_product_and_version_info(db, institution_id)
    vinfo = product_data["version_info"]
    expected_head = _resolve_expected_alembic_head()
    backend_version = settings.VERSION
    fe_ver = (frontend_version or "").strip() or None
    fe_build = (frontend_build or "").strip() or None
    schema_aligned = bool(db_alembic_version and db_alembic_version == expected_head)
    app_aligned = bool(not fe_ver or fe_ver == backend_version)
    parity_warnings: List[str] = []
    if db_status == "Connected" and db_alembic_version and not schema_aligned:
        parity_warnings.append(
            f"Database schema ({db_alembic_version}) does not match expected backend migration head ({expected_head})."
        )
    if fe_ver and not app_aligned:
        parity_warnings.append(
            f"Frontend bundle (v{fe_ver}) differs from running backend API (v{backend_version}). Hard-refresh browser or run full upgrade."
        )

    whatsapp_enabled = _bool_val("communication", "whatsapp_enabled", True)
    whatsapp_provider = settings_map.get(("communication", "whatsapp_provider")) or "WhatsApp Web / Cloud Adapter"
    email_enabled = _bool_val("communication", "email_enabled", True)
    gateway_name = settings_map.get(("integrations", "payment_gateway")) or "Not Configured"
    gateway_mode = settings_map.get(("integrations", "payment_gateway_mode")) or "sandbox"

    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "application_health": {
            "status": "Healthy" if db_status == "Connected" else "Degraded",
            "api_service": "Operational",
            "security_governance": "View-First & RBAC Active",
        },
        "database_connectivity": {
            "status": db_status,
            "engine": "PostgreSQL",
            "latency_ms": latency_ms,
        },
        "module_availability": [
            {"module_key": m["key"], "name": m["name"], "status": "Available", "guide_slug": m["guide_slug"]}
            for m in GENUINE_MODULES_META
        ],
        "integration_status": [
            {
                "name": "WhatsApp Messaging",
                "provider": whatsapp_provider if "key" not in whatsapp_provider.lower() else "Configured Provider",
                "status": "Enabled" if whatsapp_enabled else "Disabled",
            },
            {
                "name": "Email Dispatch",
                "provider": "Configured Institutional Mailer",
                "status": "Enabled" if email_enabled else "Disabled",
            },
            {
                "name": "Online Payment Gateway",
                "provider": gateway_name,
                "status": f"Configured ({gateway_mode.title()} Mode)" if gateway_name != "Not Configured" else "Not Configured",
            },
        ],
        "last_successful_backup": {
            "status": (
                "Verified Healthy"
                if (latest_bk and latest_bk.get("verified"))
                else ("Recorded (Verification Pending)" if latest_bk else "No Verified Backup Recorded")
            ),
            "last_backup_at": latest_bk.get("created_at") if latest_bk else hk_policy.get("last_backup_date"),
            "verified": bool(latest_bk and latest_bk.get("verified")),
            "total_snapshots": len(backups),
            "frequency": settings_map.get(("integrations", "backup_frequency")) or str(hk_policy.get("backup_frequency", "Daily")).title(),
        },
        "latest_update_information": vinfo["latest_update"],
        "deployment_information": {
            "product_name": vinfo["product_name"],
            "edition": vinfo["product_edition"],
            "version": vinfo["version_number"],
            "build_number": vinfo["build_number"],
            "release_channel": vinfo["release_channel"],
            "deployment_type": vinfo["deployment_type"],
        },
        "version_parity": {
            "status": "Aligned" if (schema_aligned and app_aligned and db_status == "Connected") else "Conflict Detected",
            "frontend_version": fe_ver,
            "frontend_build": fe_build,
            "backend_version": backend_version,
            "backend_build": settings.BUILD_NUMBER,
            "db_alembic_version": db_alembic_version,
            "expected_alembic_head": expected_head,
            "schema_aligned": schema_aligned,
            "app_aligned": app_aligned,
            "warnings": parity_warnings,
        },
    }


async def create_support_request(
    db: AsyncSession,
    payload: Dict[str, Any],
    actor: User,
) -> Dict[str, Any]:
    inst_id = actor.institution_id
    if not inst_id:
        inst = (await db.execute(select(Institution).limit(1))).scalar_one_or_none()
        if not inst:
            raise ValueError("Unable to resolve institution context for support request.")
        inst_id = inst.id

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = secrets.token_hex(3).upper()
    ticket_number = f"SUP-{stamp}-{suffix}"

    raw_mod = payload.get("module_key")
    clean_mod = None if not raw_mod or raw_mod == "general" else raw_mod

    req = SupportRequest(
        ticket_number=ticket_number,
        institution_id=inst_id,
        user_id=actor.id,
        request_type=payload.get("request_type") or "support_request",
        category=payload.get("category") or "general",
        priority=payload.get("priority") or "medium",
        subject=payload["subject"].strip(),
        description=payload["description"].strip(),
        module_key=clean_mod,
        page_route=payload.get("page_route"),
        error_reference_id=payload.get("error_reference_id"),
        contact_email=payload.get("contact_email") or actor.email,
        contact_phone=payload.get("contact_phone") or getattr(actor, "phone", None),
        status="open",
    )
    db.add(req)
    await db.flush()

    db.add(
        AuditLog(
            user_id=actor.id,
            action="SUPPORT_REQUEST_CREATE",
            resource_type="support_request",
            resource_id=req.id,
            new_data=json.dumps({"ticket_number": req.ticket_number, "type": req.request_type}),
            details=f"Created support ticket {req.ticket_number}",
        )
    )
    await db.flush()
    return await get_support_request(db, req.id, actor)  # type: ignore


def _assert_support_request_access(
    req: SupportRequest,
    actor: User,
    *,
    require_admin: bool = False,
) -> bool:
    """Enforces role and strict multi-tenant institution boundaries on a support ticket."""
    is_admin = (getattr(actor, "role", None) or "").strip().lower() in ADMIN_ROLES
    if require_admin and not is_admin:
        raise PermissionError("Administrator authorization is required to update support ticket status.")
    if not is_admin and req.user_id != actor.id:
        raise PermissionError("You do not have permission to access another user's support request.")
    if is_admin and not _is_sysadmin(actor):
        if actor.institution_id is None or req.institution_id != actor.institution_id:
            raise PermissionError("You do not have permission to access support requests from another institution.")
    return is_admin


async def list_support_requests(
    db: AsyncSession,
    actor: User,
    status_filter: Optional[str] = None,
    request_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    is_admin = (getattr(actor, "role", None) or "").strip().lower() in ADMIN_ROLES
    stmt = (
        select(SupportRequest)
        .options(
            selectinload(SupportRequest.user),
            selectinload(SupportRequest.assigned_to),
            selectinload(SupportRequest.comments),
        )
        .order_by(desc(SupportRequest.created_at), desc(SupportRequest.id))
    )
    if not is_admin:
        stmt = stmt.where(SupportRequest.user_id == actor.id)
    elif not _is_sysadmin(actor):
        if actor.institution_id:
            stmt = stmt.where(SupportRequest.institution_id == actor.institution_id)
        else:
            stmt = stmt.where(SupportRequest.user_id == actor.id)

    if status_filter:
        stmt = stmt.where(SupportRequest.status == status_filter)
    if request_type:
        stmt = stmt.where(SupportRequest.request_type == request_type)

    stmt = stmt.limit(limit).offset(offset)
    rows = (await db.execute(stmt)).scalars().all()
    return [serialize_support_request(r, include_comments=True, include_internal=is_admin) for r in rows]


async def get_support_request(
    db: AsyncSession,
    request_id: int,
    actor: User,
) -> Optional[Dict[str, Any]]:
    req = (
        await db.execute(
            select(SupportRequest)
            .options(
                selectinload(SupportRequest.user),
                selectinload(SupportRequest.assigned_to),
                selectinload(SupportRequest.comments),
            )
            .where(SupportRequest.id == request_id)
        )
    ).scalar_one_or_none()
    if not req:
        return None
    is_admin = _assert_support_request_access(req, actor)
    return serialize_support_request(req, include_comments=True, include_internal=is_admin)


async def add_support_comment(
    db: AsyncSession,
    request_id: int,
    message: str,
    is_internal_note: bool,
    actor: User,
) -> Dict[str, Any]:
    req = (
        await db.execute(select(SupportRequest).where(SupportRequest.id == request_id))
    ).scalar_one_or_none()
    if not req:
        raise LookupError("Support request not found.")
    is_admin = _assert_support_request_access(req, actor)
    if is_internal_note and not is_admin:
        raise PermissionError("Only administrators can add internal support notes.")

    comment = SupportRequestComment(
        request_id=req.id,
        author_id=actor.id,
        author_name=actor.full_name or actor.username,
        author_role=actor.role or "user",
        message=message.strip(),
        is_internal_note=is_internal_note,
    )
    db.add(comment)
    await db.flush()
    return await get_support_request(db, req.id, actor)  # type: ignore


async def update_support_request_status(
    db: AsyncSession,
    request_id: int,
    payload: Dict[str, Any],
    actor: User,
) -> Dict[str, Any]:
    req = (
        await db.execute(select(SupportRequest).where(SupportRequest.id == request_id))
    ).scalar_one_or_none()
    if not req:
        raise LookupError("Support request not found.")
    _assert_support_request_access(req, actor, require_admin=True)

    old_status = req.status
    if payload.get("status"):
        req.status = payload["status"]
        if req.status in ("resolved", "closed"):
            if not req.resolved_at:
                req.resolved_at = datetime.now(timezone.utc)
        else:
            req.resolved_at = None
    if "resolution_notes" in payload and payload["resolution_notes"] is not None:
        req.resolution_notes = payload["resolution_notes"]
    if "assigned_to_id" in payload:
        assignee_id = payload["assigned_to_id"]
        if assignee_id is not None:
            assignee = (await db.execute(select(User).where(User.id == assignee_id))).scalar_one_or_none()
            if not assignee:
                raise ValueError("Assigned staff member does not exist.")
            if assignee.institution_id is not None and assignee.institution_id != req.institution_id:
                raise ValueError("Cannot assign a support request to a user from another institution.")
        req.assigned_to_id = assignee_id
    if payload.get("priority"):
        req.priority = payload["priority"]

    await db.flush()
    db.add(
        AuditLog(
            user_id=actor.id,
            action="SUPPORT_REQUEST_UPDATE",
            resource_type="support_request",
            resource_id=req.id,
            old_data=json.dumps({"status": old_status}),
            new_data=json.dumps({"status": req.status}),
            details=f"Updated ticket {req.ticket_number} status from '{old_status}' to '{req.status}'",
        )
    )
    await db.flush()
    return await get_support_request(db, req.id, actor)  # type: ignore


def _candidate_pki_asset_dirs() -> List[Path]:
    """Return ordered directories where Desktop PKI assets may reside."""
    candidates: List[Path] = []
    data_root = os.getenv("PRATHAM_DATA_ROOT", "").strip()
    if data_root:
        candidates.append(Path(data_root) / "assets")
    app_root = Path(__file__).resolve().parents[3]
    candidates.append(app_root / "assets")
    candidates.append(app_root / "installer" / "assets")
    program_data = os.getenv("ProgramData", r"C:\ProgramData").strip()
    if program_data:
        candidates.append(Path(program_data) / "PrathamOneEduOS" / "assets")
    return candidates


def resolve_local_ca_cert_path() -> Optional[Path]:
    """Locate the local root CA certificate (.cer) used to trust desktop HTTPS on campus LAN."""
    for folder in _candidate_pki_asset_dirs():
        candidate = folder / "Smritisys_AITDL_Local_CA.cer"
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def _has_server_ssl_cert() -> bool:
    for folder in _candidate_pki_asset_dirs():
        candidate = folder / "prathamone_ssl_cert.pem"
        try:
            if candidate.is_file():
                return True
        except OSError:
            continue
    return False


def _discover_lan_ipv4_addresses() -> List[str]:
    """Discover private RFC1918 LAN IPv4 addresses bound on this host without sending network traffic."""
    discovered: List[str] = []

    def _add_if_lan_ipv4(raw_ip: Optional[str]) -> None:
        if not raw_ip:
            return
        try:
            ip_obj = ipaddress.ip_address(str(raw_ip).strip())
        except ValueError:
            return
        if (
            ip_obj.version == 4
            and ip_obj.is_private
            and not ip_obj.is_loopback
            and not ip_obj.is_link_local
            and not ip_obj.is_unspecified
        ):
            ip_text = str(ip_obj)
            if ip_text not in discovered:
                discovered.append(ip_text)

    # Probe active default outbound route (UDP connect does not transmit packets)
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 80))
            _add_if_lan_ipv4(sock.getsockname()[0])
    except OSError:
        pass

    # Include any secondary active private NICs attached to the host
    try:
        hostname = socket.gethostname()
        _, _, ip_list = socket.gethostbyname_ex(hostname)
        for addr in ip_list:
            _add_if_lan_ipv4(addr)
    except OSError:
        pass

    return discovered


def get_lan_access_details(
    request_scheme: Optional[str] = None,
    request_host: Optional[str] = None,
    request_port: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Build safe Campus Wi-Fi / LAN onboarding URLs and CA trust metadata for multi-device setup.
    Hosted cloud deployments omit host NIC discovery and return only the active origin.
    """
    runtime_target = settings.runtime_target
    scheme = (request_scheme or "").strip().lower()
    if scheme not in ("http", "https"):
        scheme = "https" if _has_server_ssl_cert() else "http"

    try:
        default_port = int(os.getenv("PORT") or 2026)
    except (TypeError, ValueError):
        default_port = 2026
    port = request_port if (isinstance(request_port, int) and 1 <= request_port <= 65535) else default_port

    def _format_origin(host_val: str) -> str:
        is_std = (scheme == "http" and port == 80) or (scheme == "https" and port == 443)
        return f"{scheme}://{host_val}" if is_std else f"{scheme}://{host_val}:{port}"

    lan_urls: List[Dict[str, str]] = []
    lan_ips: List[str] = []

    if runtime_target == "desktop":
        lan_ips = _discover_lan_ipv4_addresses()
        for idx, ip_addr in enumerate(lan_ips):
            origin = _format_origin(ip_addr)
            lan_urls.append({
                "label": "Campus Wi-Fi IPv4" if idx == 0 else f"Campus Wi-Fi IPv4 ({idx + 1})",
                "host": ip_addr,
                "base_url": origin,
                "install_url": f"{origin}/install",
            })

        # Add local domain alias alongside LAN IPs
        mdns_origin = _format_origin("prathamone.local")
        lan_urls.append({
            "label": "Local Network Alias",
            "host": "prathamone.local",
            "base_url": mdns_origin,
            "install_url": f"{mdns_origin}/install",
        })
    elif request_host:
        origin = _format_origin(request_host)
        lan_urls.append({
            "label": "Cloud Campus Portal",
            "host": request_host,
            "base_url": origin,
            "install_url": f"{origin}/install",
        })

    if not lan_urls:
        fallback_host = (request_host or "127.0.0.1").strip() or "127.0.0.1"
        fallback_origin = _format_origin(fallback_host)
        lan_urls.append({
            "label": "This Workstation",
            "host": fallback_host,
            "base_url": fallback_origin,
            "install_url": f"{fallback_origin}/install",
        })

    primary = lan_urls[0]
    ca_cert_available = (runtime_target == "desktop") and (resolve_local_ca_cert_path() is not None)

    return {
        "runtime_target": runtime_target,
        "scheme": scheme,
        "port": port,
        "lan_ips": lan_ips,
        "lan_urls": lan_urls,
        "primary_base_url": primary["base_url"],
        "primary_install_url": primary["install_url"],
        "ca_cert_available": ca_cert_available,
        "ca_cert_filename": "Smritisys_AITDL_Local_CA.cer",
        "ca_cert_download_endpoint": "/api/v1/help/lan-ca-cert",
        "multi_device_steps": [
            "Connect reception laptops, teacher tablets, or phones to the same institute Wi-Fi router as this main computer.",
            "Scan the Campus QR Code (or type the Campus Wi-Fi URL into Chrome, Edge, or Safari).",
            "If prompted for local HTTPS security on a new LAN device, download and install the Campus Root Certificate (.cer) once.",
            "Tap 'Install App' / 'Add to Home Screen' to pin PrathamOne EduOS on that device.",
        ],
    }
