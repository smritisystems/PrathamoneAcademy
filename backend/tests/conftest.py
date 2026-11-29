# /**
#  * @file        conftest.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.tests
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-03
#  * @updated     2026-11-29
#  *
#  * @description Pytest configuration fixtures providing test database session, test client, and auth helpers.
#  */

import os
import pytest
import asyncio
from decimal import Decimal
from datetime import date
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

# Configure isolated dev/test defaults prior to importing application settings
os.environ.setdefault("DEBUG", "True")
os.environ.setdefault("SECRET_KEY", "pytest_ephemeral_signing_secret_not_for_production_deployment_2026")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/prashant_academy_test",
)

# Ensure postgresql client binaries (pg_dump, psql) are in PATH for test environment if available
for candidate_bin in [
    r"F:\PrashantAcademy\build_staging\pgsql\bin",
    r"C:\Program Files\PostgreSQL\16\bin",
]:
    if os.path.isdir(candidate_bin) and candidate_bin not in os.environ.get("PATH", ""):
        os.environ["PATH"] = f"{candidate_bin};{os.environ.get('PATH', '')}"

from app.main import app
from app.core.database import Base, get_db
from app.core.security import get_password_hash
from app.models.user import User
from app.models.institution import Institution
from app.models.academic_year import AcademicYear
from app.models.student import Student
from app.models.fee import (
    FeeCategory,
    FeeStructure,
    StudentFeeAssignment,
    FeeInvoice,
    FeeInvoiceItem,
    FeeInvoiceInstallment,
    FeeInstallment,
)

from app.core.limiter import limiter

from sqlalchemy.pool import NullPool

# Disable rate limits during test execution
limiter.enabled = False

db_url = os.getenv("DATABASE_URL", "")
default_test_host = "db" if "@db:" in db_url else "127.0.0.1"
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    f"postgresql+asyncpg://postgres:postgres@{default_test_host}:5432/prashant_academy_test"
)

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
TestSessionLocal = async_sessionmaker(
    test_engine, expire_on_commit=False, class_=AsyncSession
)


@pytest.fixture(scope="session")
def event_loop():
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session", autouse=True)
async def db_setup():
    from sqlalchemy.sql import text
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

        # Seed default institution in test database
        await conn.execute(text("""
            INSERT INTO institutions (id, name, code, is_active, created_at, updated_at)
            VALUES (1, 'Prashant Academy', 'PA01', true, NOW(), NOW())
            ON CONFLICT (id) DO NOTHING;
        """))
        await conn.execute(text("SELECT setval('institutions_id_seq', (SELECT GREATEST(MAX(id), 1) FROM institutions));"))

        # Seed standard roles in test database
        await conn.execute(text("""
            INSERT INTO roles (name, description, created_at) VALUES
            ('superadmin', 'Super Administrator', NOW()),
            ('admin', 'Administrator', NOW()),
            ('principal', 'Principal', NOW()),
            ('accountant', 'Accountant', NOW()),
            ('teacher', 'Teacher', NOW()),
            ('staff', 'Staff Member', NOW()),
            ('student', 'Student Account', NOW()),
            ('sysadmin', 'System Administrator', NOW());
        """))

        # Seed standard permissions in test database
        role_rows = (await conn.execute(text("SELECT id, name FROM roles;"))).fetchall()
        role_map = {r[1]: r[0] for r in role_rows}

        perms_to_seed = [
            ("sysadmin", "*", "*"),
            ("sysadmin", "fees", "view"),
            ("sysadmin", "payments", "view"),
            ("sysadmin", "payments", "draft"),
            ("sysadmin", "payments", "edit_submitted"),
            ("sysadmin", "fee_workflow", "configure"),
            ("sysadmin", "payments", "refund_process"),
            ("sysadmin", "payments", "refund_approve"),
            ("sysadmin", "payments", "view_audit"),

            ("superadmin", "*", "*"),
            ("superadmin", "fees", "view"),
            ("superadmin", "payments", "view"),
            ("superadmin", "payments", "draft"),
            ("superadmin", "payments", "edit_submitted"),
            ("superadmin", "payments", "edit_posted"),
            ("superadmin", "fee_workflow", "configure"),
            ("superadmin", "payments", "refund_process"),
            ("superadmin", "payments", "refund_approve"),
            ("superadmin", "payments", "view_audit"),

            ("admin", "fees", "view"),
            ("admin", "payments", "view"),
            ("admin", "payments", "draft"),
            ("admin", "payments", "edit_submitted"),
            ("admin", "payments", "edit_posted"),
            ("admin", "fee_workflow", "configure"),
            ("admin", "payments", "refund_process"),
            ("admin", "payments", "refund_approve"),
            ("admin", "payments", "view_audit"),
            ("admin", "concessions", "view"),
            ("admin", "concessions", "nominate"),
            ("admin", "concessions", "verify"),
            ("admin", "concessions", "approve"),
            ("admin", "concessions", "apply"),
            ("admin", "concessions", "reverse"),
            ("admin", "concessions", "cancel"),
            ("admin", "concessions", "reports"),
            ("admin", "concessions", "sponsor_settle"),

            ("principal", "concessions", "view"),
            ("principal", "concessions", "nominate"),
            ("principal", "concessions", "verify"),
            ("principal", "concessions", "approve"),
            ("principal", "concessions", "apply"),
            ("principal", "concessions", "reports"),

            ("accountant", "fees", "view"),
            ("accountant", "payments", "view"),
            ("accountant", "payments", "draft"),
            ("accountant", "payments", "edit_submitted"),
            ("accountant", "payments", "refund_process"),
            ("accountant", "payments", "view_audit"),
            ("accountant", "concessions", "view"),
            ("accountant", "concessions", "nominate"),
            ("accountant", "concessions", "verify"),
            ("accountant", "concessions", "apply"),
            ("accountant", "concessions", "reverse"),
            ("accountant", "concessions", "reports"),
            ("accountant", "concessions", "sponsor_settle"),

            ("teacher", "concessions", "view"),
            ("teacher", "concessions", "nominate"),
            ("teacher", "eduboard", "view"),
            ("teacher", "eduboard", "create"),
            ("teacher", "eduboard", "edit"),
            ("teacher", "eduboard", "publish"),
            ("teacher", "eduboard", "download"),
            ("teacher", "eduboard", "manage_templates"),
            ("teacher", "eduboard", "collaborate"),

            ("staff", "concessions", "view"),
            ("staff", "concessions", "nominate"),
            ("staff", "eduboard", "view"),
            ("staff", "eduboard", "download"),

            ("student", "eduboard", "view"),
            ("student", "eduboard", "download"),

            ("admin", "eduboard", "view"),
            ("admin", "eduboard", "create"),
            ("admin", "eduboard", "edit"),
            ("admin", "eduboard", "delete"),
            ("admin", "eduboard", "publish"),
            ("admin", "eduboard", "download"),
            ("admin", "eduboard", "manage_templates"),
            ("admin", "eduboard", "collaborate"),

            ("principal", "eduboard", "view"),
            ("principal", "eduboard", "create"),
            ("principal", "eduboard", "edit"),
            ("principal", "eduboard", "delete"),
            ("principal", "eduboard", "publish"),
            ("principal", "eduboard", "download"),
            ("principal", "eduboard", "manage_templates"),
            ("principal", "eduboard", "collaborate"),

            ("superadmin", "library", "view"),
            ("superadmin", "library", "upload"),
            ("superadmin", "library", "curate"),
            ("superadmin", "library", "manage_scopes"),
            ("superadmin", "library", "analytics"),
            ("superadmin", "library", "policy"),
            ("superadmin", "library", "delete"),

            ("admin", "library", "view"),
            ("admin", "library", "upload"),
            ("admin", "library", "curate"),
            ("admin", "library", "manage_scopes"),
            ("admin", "library", "analytics"),
            ("admin", "library", "policy"),
            ("admin", "library", "delete"),

            ("principal", "library", "view"),
            ("principal", "library", "upload"),
            ("principal", "library", "curate"),
            ("principal", "library", "manage_scopes"),
            ("principal", "library", "analytics"),
            ("principal", "library", "policy"),
            ("principal", "library", "delete"),

            ("teacher", "library", "view"),
            ("teacher", "library", "upload"),
            ("teacher", "library", "curate"),
            ("teacher", "library", "manage_scopes"),
            ("teacher", "library", "analytics"),

            ("staff", "library", "view"),
            ("staff", "library", "upload"),

            ("student", "library", "view"),
        ]

        for rname, res, act in perms_to_seed:
            rid = role_map.get(rname)
            if rid:
                await conn.execute(text("""
                    INSERT INTO permissions (role_id, resource, action, created_at)
                    VALUES (:rid, :res, :act, NOW());
                """), {"rid": rid, "res": res, "act": act})

        # Seed default admin user (id=1) for tests relying on admin user 1
        await conn.execute(text("""
            INSERT INTO users (id, institution_id, username, email, hashed_password, first_name, last_name, role, role_id, is_active, created_at, updated_at)
            VALUES (1, 1, 'admin', 'admin@example.com', :hp, 'Admin', 'User', 'admin', :rid, true, NOW(), NOW())
            ON CONFLICT (id) DO NOTHING;
        """), {"hp": get_password_hash("testpassword"), "rid": role_map.get("admin")})
        await conn.execute(text("SELECT setval('users_id_seq', (SELECT GREATEST(MAX(id), 1) FROM users));"))

    yield
    async with test_engine.begin() as conn:
        await conn.execute(text("DROP VIEW IF EXISTS v_unified_audit_logs CASCADE;"))
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db():
    async with TestSessionLocal() as session:
        try:
            yield session
        finally:
            await session.rollback()
            await session.close()


@pytest.fixture(autouse=True)
def setup_test_license_override():
    """Autouse fixture ensuring test execution is not blocked by licensing lock."""
    from app.api.v1.endpoints.license import enforce_license_request
    app.dependency_overrides[enforce_license_request] = lambda: None
    yield
    app.dependency_overrides.pop(enforce_license_request, None)


@pytest.fixture
async def client(db):
    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
async def admin_user(db):
    import random
    from sqlalchemy import select
    from app.models.user import Role
    suffix = random.randint(100000, 999999)
    username = f"admin_{suffix}"
    role_res = await db.execute(select(Role).where(Role.name == "superadmin"))
    admin_role = role_res.scalar_one_or_none()
    role_id = admin_role.id if admin_role else None

    user = User(
        username=username,
        email=f"admin_{suffix}@test.com",
        hashed_password=get_password_hash("testpassword"),
        first_name="Test",
        last_name="Admin",
        role="superadmin",
        role_id=role_id,
        institution_id=None,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest.fixture
async def auth_headers(client, admin_user):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": admin_user.username, "password": "testpassword"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def test_institution(db):
    import uuid
    code = f"TA{uuid.uuid4().hex[:8]}"
    institution = Institution(
        name=f"Test Academy {code}", code=code, city="Test City"
    )
    db.add(institution)
    await db.commit()
    await db.refresh(institution)
    return institution


@pytest.fixture
async def test_academic_year(db, test_institution):
    year = AcademicYear(
        institution_id=test_institution.id,
        name="2024-25",
        start_date=date(2024, 6, 1),
        end_date=date(2025, 3, 31),
        is_current=True,
    )
    db.add(year)
    await db.commit()
    await db.refresh(year)
    return year


@pytest.fixture
async def test_student(db, test_institution):
    import uuid
    suffix = uuid.uuid4().hex[:8]
    student = Student(
        institution_id=test_institution.id,
        admission_number=f"TEST{suffix}",
        first_name="Test",
        last_name="Student",
        date_of_birth=date(2014, 1, 1),
        gender="male",
        admission_date=date(2024, 6, 1),
    )
    db.add(student)
    await db.commit()
    await db.refresh(student)
    return student


@pytest.fixture
async def test_fee_invoice(db, test_student, test_institution, test_academic_year, admin_user):
    """Setup: ₹24,000 invoice with 1 installment"""
    import uuid
    suffix = uuid.uuid4().hex[:8]

    admin_user.institution_id = test_institution.id
    await db.commit()
    await db.refresh(admin_user)

    category = FeeCategory(institution_id=test_institution.id, name=f"Tuition-{suffix}")
    db.add(category)
    await db.flush()

    structure = FeeStructure(
        institution_id=test_institution.id,
        academic_year_id=test_academic_year.id,
        category_id=category.id,
        name=f"Annual Tuition-{suffix}",
        amount=Decimal("24000.00"),
        frequency="annual",
    )
    db.add(structure)
    await db.flush()

    assignment = StudentFeeAssignment(
        student_id=test_student.id,
        fee_structure_id=structure.id,
        academic_year_id=test_academic_year.id,
        concession_amount=Decimal("0"),
    )
    db.add(assignment)
    await db.flush()

    invoice = FeeInvoice(
        invoice_number=f"TEST-INV-{suffix}",
        student_id=test_student.id,
        assignment_id=assignment.id,
        academic_year_id=test_academic_year.id,
        total_amount=Decimal("24000.00"),
        discount_amount=Decimal("0"),
        net_amount=Decimal("24000.00"),
        paid_amount=Decimal("0"),
        outstanding_amount=Decimal("24000.00"),
        issue_date=date(2024, 6, 1),
        due_date=date(2025, 3, 31),
        status="unpaid",
    )
    db.add(invoice)
    await db.flush()

    item = FeeInvoiceItem(
        invoice_id=invoice.id,
        fee_structure_id=structure.id,
        description="Annual Tuition Fee",
        amount=Decimal("24000.00"),
        discount_amount=Decimal("0"),
        net_amount=Decimal("24000.00"),
    )
    db.add(item)

    installment = FeeInvoiceInstallment(
        invoice_id=invoice.id,
        installment_number=1,
        description="Term 1 Tuition",
        amount=Decimal("24000.00"),
        paid_amount=Decimal("0.00"),
        outstanding_amount=Decimal("24000.00"),
        due_date=date(2025, 3, 31),
        status="unpaid",
    )
    db.add(installment)
    await db.commit()
    await db.refresh(invoice)
    await db.refresh(item)
    await db.refresh(installment)

    return {
        "invoice": invoice,
        "item": item,
        "installment": installment,
        "student": test_student,
        "academic_year": test_academic_year,
    }

