# /**
#  * @file        test_license_service.py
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
#  * @created     2026-11-16
#  * @updated     2026-12-03
#  *
#  * @description Focused signature validation and license-mode tests.
#  */

import base64
import inspect
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from starlette.requests import Request

from app.api.v1.endpoints import license as license_endpoint
from app.api.v1.endpoints.license import (
    _enforce_module_entitlement,
    _is_evaluation_read_allowed,
    LicenseActivationRequest,
    LicenseRegistrationRequest,
    OfflineActivationRequest,
    _resolve_license_module,
)
from app.services.license_service import (
    LicenseArtifactError,
    calculate_license_mode,
    create_license_clock_checkpoint,
    create_refresh_keypair,
    decrypt_refresh_private_key,
    encrypt_refresh_private_key,
    sign_license_management_request,
    sign_refresh_request,
    verify_license_clock_checkpoint,
    verify_signed_license_artifact,
)


def _b64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _signed_artifact():
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key().public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw,
    )
    payload = {
        "schema_version": 1,
        "document_id": "artifact-001",
        "product_code": "prathamone-eduos",
        "company_binding": "PA001",
        "installation_id": "installation-001",
        "license_model": "on_premise_subscription",
        "status": "ACTIVE",
        "starts_at": "2026-01-01",
        "expires_at": "2026-11-10",
        "subscription_grace_days": 7,
        "rollout_stage": "enforced",
        "evaluation_policy": {"allow_reports": True},
        "entitlements": {},
        "issued_at": datetime.now(timezone.utc).isoformat(),
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    signature = private_key.sign(payload_bytes)
    artifact = {
        "document_id": payload["document_id"],
        "algorithm": "Ed25519",
        "key_id": "test-key",
        "payload": _b64url(payload_bytes),
        "signature": _b64url(signature),
    }
    public_keys = json.dumps({"test-key": _b64url(public_key)})
    return artifact, public_keys, payload


def test_verifies_signed_artifact_with_pinned_public_key():
    artifact, public_keys, expected_payload = _signed_artifact()
    assert verify_signed_license_artifact(artifact, public_keys) == expected_payload


def test_rejects_tampered_signature_and_untrusted_key():
    artifact, public_keys, _ = _signed_artifact()
    tampered = {**artifact, "signature": _b64url(b"x" * 64)}
    with pytest.raises(LicenseArtifactError, match="signature verification failed"):
        verify_signed_license_artifact(tampered, public_keys)
    with pytest.raises(LicenseArtifactError, match="untrusted key"):
        verify_signed_license_artifact(artifact, "{}")


def test_license_mode_preserves_perpetual_operation_and_enforces_subscription_grace():
    now = datetime(2026, 11, 16, tzinfo=timezone.utc)
    perpetual = {
        "license_model": "on_premise_perpetual",
        "status": "ACTIVE",
        "starts_at": "2020-01-01",
        "expires_at": "2020-01-02",
        "issued_at": now.isoformat(),
    }
    subscription = {
        "license_model": "on_premise_subscription",
        "status": "EXPIRED",
        "starts_at": "2026-01-01",
        "expires_at": "2026-11-10",
        "subscription_grace_days": 7,
        "issued_at": "2026-11-16T00:00:00+00:00",
    }
    beyond_grace = {**subscription, "expires_at": "2026-11-08"}
    draft_perpetual = {**perpetual, "status": "DRAFT"}
    draft_one_time = {**perpetual, "license_model": "cloud_one_time", "status": "DRAFT"}
    assert calculate_license_mode(perpetual, now) == "active"
    assert calculate_license_mode(draft_perpetual, now) == "evaluation"
    assert calculate_license_mode(draft_one_time, now) == "evaluation"
    assert calculate_license_mode(subscription, now) == "grace"
    assert calculate_license_mode(beyond_grace, now) == "evaluation"


def test_stale_snapshot_enters_evaluation_and_refresh_key_is_encrypted_and_bound_to_institution():
    private_key, public_key = create_refresh_keypair()
    encrypted_key = encrypt_refresh_private_key(private_key, "test-secret", 41)
    assert private_key.hex() not in encrypted_key
    assert decrypt_refresh_private_key(encrypted_key, "test-secret", 41) == private_key
    with pytest.raises(LicenseArtifactError, match="cannot be decrypted"):
        decrypt_refresh_private_key(encrypted_key, "other-secret", 41)
    with pytest.raises(LicenseArtifactError, match="cannot be decrypted"):
        decrypt_refresh_private_key(encrypted_key, "test-secret", 42)

    signature = sign_refresh_request(
        private_key,
        "prathamone-eduos",
        "PA001",
        "installation-001",
        "activation-001",
        1794787200000,
        "nonce-001",
    )
    public_key_bytes = base64.urlsafe_b64decode(public_key + "=" * (-len(public_key) % 4))
    Ed25519PublicKey.from_public_bytes(public_key_bytes).verify(
        base64.urlsafe_b64decode(signature + "=" * (-len(signature) % 4)),
        "\n".join((
            "prathamone-eduos",
            "PA001",
            "installation-001",
            "activation-001",
            "1794787200000",
            "nonce-001",
        )).encode("utf-8"),
    )
    assert len(public_key_bytes) == 32

    management_nonce = "7fe3d2c8-f389-44d4-bcf1-302db11d3c41"
    management_timestamp = 1794787200000
    management_signature = sign_license_management_request(
        private_key,
        "deactivate",
        "prathamone-eduos",
        "PA001",
        "installation-001",
        "activation-001",
        management_timestamp,
        management_nonce,
    )
    Ed25519PublicKey.from_public_bytes(public_key_bytes).verify(
        base64.urlsafe_b64decode(management_signature + "=" * (-len(management_signature) % 4)),
        "\n".join((
            "license-management-v1",
            "deactivate",
            "prathamone-eduos",
            "PA001",
            "installation-001",
            "activation-001",
            str(management_timestamp),
            management_nonce,
        )).encode("utf-8"),
    )
    with pytest.raises(LicenseArtifactError, match="Unsupported license management action"):
        sign_license_management_request(
            private_key, "activate", "prathamone-eduos", "PA001",
            "installation-001", "activation-001", management_timestamp, management_nonce,
        )

    stale = {
        "license_model": "on_premise_perpetual",
        "status": "ACTIVE",
        "starts_at": "2020-01-01",
        "expires_at": None,
        "issued_at": "2026-10-30T00:00:00+00:00",
    }
    assert calculate_license_mode(stale, datetime(2026, 11, 16, tzinfo=timezone.utc)) == "evaluation"


def test_signed_clock_checkpoint_detects_tampering_and_is_institution_bound():
    issued_at = datetime(2026, 11, 15, 12, 0, tzinfo=timezone.utc)
    checkpoint = create_license_clock_checkpoint(41, issued_at, "stable-application-secret")

    assert verify_license_clock_checkpoint(41, checkpoint, "stable-application-secret") == issued_at
    with pytest.raises(LicenseArtifactError, match="clock checkpoint is invalid"):
        verify_license_clock_checkpoint(42, checkpoint, "stable-application-secret")
    with pytest.raises(LicenseArtifactError, match="clock checkpoint is invalid"):
        verify_license_clock_checkpoint(41, checkpoint, "different-application-secret")
    with pytest.raises(LicenseArtifactError, match="clock checkpoint is invalid"):
        verify_license_clock_checkpoint(41, f"{checkpoint}x", "stable-application-secret")


@pytest.mark.asyncio
async def test_license_clock_checkpoint_blocks_rollback_and_advances_on_trusted_time(monkeypatch):
    previous_time = datetime(2026, 11, 15, 12, 0, tzinfo=timezone.utc)
    checkpoint = create_license_clock_checkpoint(41, previous_time, "stable-application-secret")
    saved_settings = []

    class FakeDatabase:
        async def commit(self):
            return None

    async def get_setting(_db, _institution_id, _key):
        return SimpleNamespace(value=checkpoint)

    async def save_setting(_db, institution_id, _user, key, value, description):
        saved_settings.append((institution_id, key, value, description))

    monkeypatch.setattr(license_endpoint.settings, "SECRET_KEY", "stable-application-secret")
    monkeypatch.setattr(license_endpoint, "_get_setting", get_setting)
    monkeypatch.setattr(license_endpoint, "_save_setting", save_setting)
    rollback = await license_endpoint._check_license_clock_checkpoint(
        FakeDatabase(), 41, previous_time - timedelta(hours=1),
    )
    assert rollback and "moved backwards" in rollback
    assert saved_settings == []

    trusted_time = previous_time + timedelta(minutes=16)
    accepted = await license_endpoint._check_license_clock_checkpoint(
        FakeDatabase(), 41, trusted_time,
    )
    assert accepted is None
    assert saved_settings[0][0:2] == (41, "license.clock_checkpoint")
    assert verify_license_clock_checkpoint(
        41, saved_settings[0][2], "stable-application-secret",
    ) == trusted_time


@pytest.mark.asyncio
async def test_invalid_clock_checkpoint_puts_verified_license_in_evaluation_mode(monkeypatch):
    settings_by_key = {
        "license.artifact": SimpleNamespace(value='{"document_id":"artifact-001"}'),
        "license.installation_id": SimpleNamespace(value="installation-001"),
        "license.activation_identifier": SimpleNamespace(value="activation-001"),
        "license.clock_checkpoint": SimpleNamespace(value="tampered-checkpoint"),
    }

    async def get_setting(_db, _institution_id, key):
        return settings_by_key.get(key)

    monkeypatch.setattr(license_endpoint, "_get_setting", get_setting)
    monkeypatch.setattr(
        license_endpoint,
        "verify_signed_license_artifact",
        lambda _artifact, _keys: {
            "document_id": "artifact-001",
            "product_code": "prathamone-eduos",
            "installation_id": "installation-001",
            "company_binding": "ACADEMY-41",
            "rollout_stage": "enforced",
        },
    )
    monkeypatch.setattr(license_endpoint.settings, "LICENSE_ENFORCEMENT_STAGE", "enforced")
    monkeypatch.setattr(license_endpoint.settings, "LICENSE_PRODUCT_CODE", "prathamone-eduos")
    monkeypatch.setattr(license_endpoint.settings, "LICENSE_PUBLIC_KEYS_JSON", '{"test-key":"public"}')
    monkeypatch.setattr(license_endpoint.settings, "SECRET_KEY", "stable-application-secret")

    context = await license_endpoint._load_license_context(
        SimpleNamespace(), 41, "ACADEMY-41",
    )

    assert context["mode"] == "evaluation"
    assert context["payload"]["document_id"] == "artifact-001"
    assert "time-integrity check failed" in context["error"]


def test_offline_snapshot_validity_is_per_artifact_with_fourteen_days_and_seven_day_grace():
    now = datetime(2026, 11, 16, tzinfo=timezone.utc)
    base = {
        "license_model": "on_premise_perpetual",
        "status": "ACTIVE",
        "starts_at": "2020-01-01",
        "expires_at": None,
    }
    recent_14_day = {
        **base,
        "issued_at": (now - timedelta(days=13)).isoformat(),
        "offline_validity_days": 14,
    }
    boundary_14_day = {
        **base,
        "issued_at": (now - timedelta(days=14)).isoformat(),
        "offline_validity_days": 14,
    }
    grace_14_day = {
        **base,
        "issued_at": (now - timedelta(days=16)).isoformat(),
        "offline_validity_days": 14,
    }
    stale_14_day = {
        **base,
        "issued_at": (now - timedelta(days=22)).isoformat(),
        "offline_validity_days": 14,
    }
    boundary_21_day = {
        **base,
        "issued_at": (now - timedelta(days=21)).isoformat(),
        "offline_validity_days": 14,
    }
    past_21_day = {
        **base,
        "issued_at": (now - timedelta(days=21, seconds=1)).isoformat(),
        "offline_validity_days": 14,
    }
    recent_legacy = {
        **base,
        "issued_at": (now - timedelta(days=6)).isoformat(),
    }
    grace_legacy = {
        **base,
        "issued_at": (now - timedelta(days=10)).isoformat(),
    }
    stale_legacy = {
        **base,
        "issued_at": (now - timedelta(days=15)).isoformat(),
    }
    assert calculate_license_mode(recent_14_day, now) == "active"
    assert calculate_license_mode(boundary_14_day, now) == "active"
    assert calculate_license_mode(grace_14_day, now) == "grace"
    assert calculate_license_mode(boundary_21_day, now) == "grace"
    assert calculate_license_mode(past_21_day, now) == "evaluation"
    assert calculate_license_mode(stale_14_day, now) == "evaluation"
    assert calculate_license_mode(recent_legacy, now) == "active"
    assert calculate_license_mode(grace_legacy, now) == "grace"
    assert calculate_license_mode(stale_legacy, now) == "evaluation"
    with pytest.raises(LicenseArtifactError, match="freshness"):
        calculate_license_mode({**recent_14_day, "offline_validity_days": 0}, now)


def test_activation_registration_requires_contact_and_institution_details():
    registration = LicenseRegistrationRequest(
        institution_name="Prashant Academy",
        contact_name="Jawahar Mallah",
        contact_email="contact@example.test",
        phone="+91-8779-123-007",
    )
    request = OfflineActivationRequest(serial_number="SMR-LIC-0123456789ABCDEF0123", registration=registration)
    assert request.registration.contact_email == "contact@example.test"
    with pytest.raises(ValueError):
        LicenseRegistrationRequest(
            institution_name="Prashant Academy",
            contact_name="Jawahar Mallah",
            contact_email="contact@example.test",
        )


@pytest.mark.asyncio
async def test_due_refresh_uses_installation_signature_without_resending_license_key(monkeypatch):
    private_key, _ = create_refresh_keypair()
    encrypted_key = encrypt_refresh_private_key(private_key, license_endpoint.settings.SECRET_KEY, 41)
    issued_at = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    request_payloads = []
    saved_artifacts = []

    class FakeDatabase:
        async def commit(self):
            return None

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"artifact": {"document_id": "refreshed-artifact"}}

    class FakeClient:
        def __init__(self, **kwargs):
            assert kwargs["timeout"].connect == 5.0

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, json):
            assert url.endswith("/api/license/refresh")
            request_payloads.append(json)
            return FakeResponse()

    async def load_context(db, institution_id, company_binding):
        return {
            "payload": {"issued_at": issued_at},
            "installation_id": "installation-001",
            "activation_identifier": "activation-001",
        }

    async def get_setting(db, institution_id, key):
        if key == "license.refresh_private_key":
            return SimpleNamespace(value=encrypted_key)
        return None

    async def save_setting(db, institution_id, user, key, value, description):
        saved_artifacts.append((key, value))

    def verify_artifact(artifact, public_keys_json):
        return {
            "product_code": "prathamone-eduos",
            "installation_id": "installation-001",
            "activation_identifier": "activation-001",
            "company_binding": "ACADEMY-41",
        }

    monkeypatch.setattr(license_endpoint, "_load_license_context", load_context)
    monkeypatch.setattr(license_endpoint, "_get_setting", get_setting)
    monkeypatch.setattr(license_endpoint, "_save_setting", save_setting)
    monkeypatch.setattr(license_endpoint, "verify_signed_license_artifact", verify_artifact)
    monkeypatch.setattr(license_endpoint.httpx, "AsyncClient", FakeClient)
    monkeypatch.setattr(license_endpoint.settings, "LICENSE_AUTHORITY_URL", "https://license.example")

    async def claim_attempt(*args):
        return True

    monkeypatch.setattr(license_endpoint, "_claim_refresh_attempt", claim_attempt)
    result = await license_endpoint._refresh_license_if_due(FakeDatabase(), 41, "ACADEMY-41")

    assert result == "refreshed"
    assert len(request_payloads) == 1
    assert "license_key" not in request_payloads[0]
    assert request_payloads[0]["product_code"] == "prathamone-eduos"
    assert request_payloads[0]["company_binding"] == "ACADEMY-41"
    assert request_payloads[0]["installation_id"] == "installation-001"
    assert request_payloads[0]["activation_identifier"] == "activation-001"
    assert request_payloads[0]["nonce"]
    assert request_payloads[0]["signature"]
    assert request_payloads[0]["health_snapshot"]["app_version"]
    assert request_payloads[0]["health_snapshot"]["runtime_target"] in {"desktop", "hosted"}
    assert request_payloads[0]["health_snapshot"]["active_branches"] >= 1
    assert saved_artifacts[0][0] == "license.artifact"


def test_license_module_routes_are_mapped_and_unknown_routes_fail_closed():
    assert _resolve_license_module("/api/v1/students") == "students"
    assert _resolve_license_module("/api/v1/students/42") == "students"
    assert _resolve_license_module("/api/v1/reports/intelligence/summary") == "premium_analytics"
    assert _resolve_license_module("/api/v1/license/status") is None
    with pytest.raises(HTTPException) as error:
        _resolve_license_module("/api/v1/unmapped-business-route")
    assert error.value.status_code == 423
    with pytest.raises(HTTPException) as denied:
        _enforce_module_entitlement("/api/v1/students", {"module.students": False})
    assert denied.value.status_code == 423


@pytest.mark.asyncio
async def test_shadow_rollout_metadata_does_not_bypass_license_enforcement(monkeypatch):
    class FakeDatabase:
        async def get(self, _model, _institution_id):
            return SimpleNamespace(code="ACADEMY-41")

    async def enforce_institution_access(**_kwargs):
        return 41

    async def load_shadow_context(_db, _institution_id, _company_binding):
        return {
            "mode": "evaluation",
            "rollout_stage": "shadow",
            "payload": {
                "entitlements": {},
                "evaluation_policy": {
                    "allow_dashboard": True,
                    "allow_read_only_records": True,
                    "allow_reports": True,
                    "allow_backups": True,
                    "allow_exports": True,
                    "locked_modules": [],
                },
            },
        }

    monkeypatch.setattr(license_endpoint, "enforce_institution_access", enforce_institution_access)
    monkeypatch.setattr(license_endpoint, "_load_license_context", load_shadow_context)
    request = Request({
        "type": "http",
        "method": "POST",
        "path": "/api/v1/students",
        "headers": [],
        "query_string": b"",
        "server": ("test", 80),
        "client": ("127.0.0.1", 1),
    })
    request.scope["path_params"] = {}

    with pytest.raises(HTTPException) as denied:
        await license_endpoint.enforce_license_request(
            request=request,
            current_user=SimpleNamespace(),
            db=FakeDatabase(),
            data_environment="PRODUCTION",
        )

    assert denied.value.status_code == 423


def test_evaluation_mode_allows_only_configured_read_and_recovery_paths():
    policy = {
        "allow_dashboard": True,
        "allow_read_only_records": True,
        "allow_reports": True,
        "allow_backups": True,
        "allow_exports": True,
    }

    def request(method: str, path: str) -> Request:
        return Request({
            "type": "http",
            "method": method,
            "path": path,
            "headers": [],
            "query_string": b"",
            "server": ("test", 80),
            "client": ("test", 123),
            "scheme": "http",
        })

    assert _is_evaluation_read_allowed(request("GET", "/api/v1/reports"), policy)
    assert _is_evaluation_read_allowed(request("POST", "/api/v1/reports/attendance/generate"), policy)
    assert _is_evaluation_read_allowed(request("POST", "/api/v1/import-export/export"), policy)
    assert _is_evaluation_read_allowed(request("POST", "/api/v1/housekeeping/backups"), policy)
    assert not _is_evaluation_read_allowed(request("POST", "/api/v1/housekeeping/backups/prune"), policy)
    assert not _is_evaluation_read_allowed(request("POST", "/api/v1/students"), policy)


@pytest.mark.asyncio
async def test_license_activation_route_allows_admin_and_sysadmin_roles_only():
    dependency = inspect.signature(license_endpoint.activate_license).parameters["current_user"].default.dependency
    admin = SimpleNamespace(role="admin", is_active=True)
    sysadmin = SimpleNamespace(role="sysadmin", is_active=True)
    staff = SimpleNamespace(role="staff", is_active=True)

    assert await dependency(admin) is admin
    assert await dependency(sysadmin) is sysadmin
    with pytest.raises(HTTPException) as error:
        await dependency(staff)
    assert error.value.status_code == 403


@pytest.mark.asyncio
async def test_institution_admin_cannot_select_another_institution():
    with pytest.raises(HTTPException) as error:
        await license_endpoint.activate_license(
            body=LicenseActivationRequest(license_key="LIC-TEST-KEY"),
            db=SimpleNamespace(),
            current_user=SimpleNamespace(role="admin", institution_id=41),
            institution_id=42,
            data_environment="PRODUCTION",
        )

    assert error.value.status_code == 403
    assert "own institution" in error.value.detail


@pytest.mark.asyncio
async def test_deactivation_preserves_authority_transfer_cooldown_response(monkeypatch):
    class FakeDatabase:
        async def get(self, _model, _key):
            return SimpleNamespace(code="ACADEMY-41", is_active=True)

    class FakeResponse:
        status_code = 429

        def json(self):
            return {"error": "Self-service transfer is available after 2026-12-15."}

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, _exc_type, _exc_value, _traceback):
            return None

        async def post(self, _url, json):
            assert json["action"] == "deactivate"
            return FakeResponse()

    settings_by_key = {
        "license.installation_id": SimpleNamespace(value="installation-001"),
        "license.activation_identifier": SimpleNamespace(value="activation-001"),
        "license.refresh_private_key": SimpleNamespace(value="encrypted-private-key"),
    }

    async def get_setting(_db, _institution_id, key):
        return settings_by_key.get(key)

    async def load_context(_db, _institution_id, _company_binding):
        return {"payload": {"status": "ACTIVE"}}

    monkeypatch.setattr(license_endpoint, "_get_setting", get_setting)
    monkeypatch.setattr(license_endpoint, "_load_license_context", load_context)
    monkeypatch.setattr(license_endpoint, "decrypt_refresh_private_key", lambda *_args: b"private-key")
    monkeypatch.setattr(license_endpoint, "sign_license_management_request", lambda *_args: "signature")
    monkeypatch.setattr(license_endpoint.httpx, "AsyncClient", FakeClient)
    monkeypatch.setattr(license_endpoint.settings, "LICENSE_AUTHORITY_URL", "https://license.example")
    monkeypatch.setattr(license_endpoint.settings, "LICENSE_PRODUCT_CODE", "prathamone-eduos")

    with pytest.raises(HTTPException) as error:
        await license_endpoint.deactivate_license(
            current_user=SimpleNamespace(role="admin", institution_id=41),
            db=FakeDatabase(),
            institution_id=None,
            data_environment="PRODUCTION",
        )

    assert error.value.status_code == 429
    assert "available after 2026-12-15" in error.value.detail


@pytest.mark.asyncio
async def test_reactivation_refreshes_snapshot_without_changing_installation_identity(monkeypatch):
    stored_settings = {}
    authority_calls = []
    artifact_number = 0

    class FakeDatabase:
        async def get(self, model, key):
            assert model.__name__ == "Institution"
            assert key == 41
            return SimpleNamespace(code="ACADEMY-41", is_active=True)

        async def commit(self):
            return None

    class FakeResponse:
        status_code = 201

        def __init__(self, document_id):
            self.document_id = document_id

        def json(self):
            return {"artifact": {"document_id": self.document_id}}

    class FakeClient:
        def __init__(self, **kwargs):
            assert kwargs["timeout"].connect == 5.0

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, json=None, headers=None, **kwargs):
            nonlocal artifact_number
            artifact_number += 1
            authority_calls.append({"url": url, "body": json, "headers": headers})
            return FakeResponse(f"artifact-{artifact_number}")

    async def get_setting(db, institution_id, key):
        assert institution_id == 41
        value = stored_settings.get(key)
        return SimpleNamespace(value=value) if value is not None else None

    async def save_setting(db, institution_id, user, key, value, description):
        assert institution_id == 41
        stored_settings[key] = value

    def verify_artifact(artifact, public_keys_json):
        request_body = authority_calls[-1]["body"]
        return {
            "document_id": artifact["document_id"],
            "product_code": request_body["product_code"],
            "installation_id": request_body["installation_id"],
            "activation_identifier": request_body["activation_identifier"],
            "company_binding": request_body["company_binding"],
            "license_model": "on_premise_subscription",
            "status": "ACTIVE",
            "starts_at": "2026-01-01",
            "expires_at": "2027-01-01",
            "issued_at": datetime.now(timezone.utc).isoformat(),
        }

    monkeypatch.setattr(license_endpoint.settings, "LICENSE_AUTHORITY_URL", "https://license.example")
    monkeypatch.setattr(license_endpoint.settings, "LICENSE_PRODUCT_CODE", "prathamone-eduos")
    monkeypatch.setattr(license_endpoint.settings, "LICENSE_PUBLIC_KEYS_JSON", '{"test-key":"public"}')
    monkeypatch.setattr(license_endpoint, "_get_setting", get_setting)
    monkeypatch.setattr(license_endpoint, "_save_setting", save_setting)
    monkeypatch.setattr(license_endpoint, "verify_signed_license_artifact", verify_artifact)
    monkeypatch.setattr(license_endpoint.httpx, "AsyncClient", FakeClient)

    db = FakeDatabase()
    user = SimpleNamespace(id=7, full_name="Test Admin", role="admin", institution_id=41)
    request = LicenseActivationRequest(license_key="LIC-TEST-KEY")

    first = await license_endpoint.activate_license(
        body=request,
        db=db,
        current_user=user,
        institution_id=None,
        data_environment="PRODUCTION",
    )
    first_installation_id = stored_settings["license.installation_id"]
    first_activation_id = stored_settings["license.activation_identifier"]

    second = await license_endpoint.activate_license(
        body=request,
        db=db,
        current_user=user,
        institution_id=None,
        data_environment="PRODUCTION",
    )

    assert first["document_id"] == "artifact-1"
    assert second["document_id"] == "artifact-2"
    assert len(authority_calls) == 2
    assert all(call["url"] == "https://license.example/api/license/activate" for call in authority_calls)
    assert all(call["body"]["license_key"] == "LIC-TEST-KEY" for call in authority_calls)
    assert all(call["body"]["installation_id"] == first_installation_id for call in authority_calls)
    assert all(call["body"]["activation_identifier"] == first_activation_id for call in authority_calls)
    assert all(call["body"]["company_binding"] == "ACADEMY-41" for call in authority_calls)
    assert "LIC-TEST-KEY" not in repr(stored_settings)


@pytest.mark.asyncio
async def test_batch_activation_forwards_registration_and_never_persists_activation_key(monkeypatch):
    stored_settings = {}
    authority_calls = []
    activation_key = "A1B2C3D4E5F6G7H8"

    class FakeDatabase:
        async def get(self, model, key):
            return SimpleNamespace(code="ACADEMY-41", is_active=True)

        async def commit(self):
            return None

    class FakeResponse:
        status_code = 201

        def json(self):
            return {"artifact": {"document_id": "batch-artifact"}}

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, json=None, headers=None, **kwargs):
            authority_calls.append({"url": url, "body": json, "headers": headers})
            return FakeResponse()

    async def save_setting(db, institution_id, user, key, value, description):
        stored_settings[key] = value

    def verify_artifact(artifact, public_keys_json):
        request_body = authority_calls[-1]["body"]
        return {
            "document_id": artifact["document_id"],
            "product_code": request_body["product_code"],
            "installation_id": request_body["installation_id"],
            "activation_identifier": request_body["activation_identifier"],
            "company_binding": request_body["company_binding"],
            "serial_number": request_body["serial_number"],
            "license_model": "on_premise_subscription",
            "status": "ACTIVE",
            "starts_at": "2026-01-01",
            "expires_at": "2027-01-01",
            "issued_at": datetime.now(timezone.utc).isoformat(),
            "offline_validity_days": 90,
        }

    monkeypatch.setattr(license_endpoint.settings, "LICENSE_AUTHORITY_URL", "https://license.example")
    monkeypatch.setattr(license_endpoint.settings, "LICENSE_PRODUCT_CODE", "prathamone-eduos")
    monkeypatch.setattr(license_endpoint, "_prepare_installation_identity", lambda *args: _identity_result())
    monkeypatch.setattr(license_endpoint, "_save_setting", save_setting)
    monkeypatch.setattr(license_endpoint, "verify_signed_license_artifact", verify_artifact)
    monkeypatch.setattr(license_endpoint.httpx, "AsyncClient", FakeClient)

    async def identity_result():
        return ("installation-001", "activation-001", "public-key")

    async def _identity_result():
        return await identity_result()

    registration = LicenseRegistrationRequest(
        institution_name="Prashant Academy",
        contact_name="Jawahar Mallah",
        contact_email="contact@example.test",
        phone="+91-8779-123-007",
    )
    response = await license_endpoint.activate_license(
        body=LicenseActivationRequest(
            serial_number="123456789",
            activation_key=activation_key,
            registration=registration,
        ),
        db=FakeDatabase(),
        current_user=SimpleNamespace(id=9, full_name="Admin", role="admin", institution_id=41, email="admin@example.test"),
        institution_id=None,
        data_environment="PRODUCTION",
    )

    assert response["mode"] == "active"
    assert authority_calls[0]["body"]["serial_number"] == "123456789"
    assert authority_calls[0]["body"]["activation_key"] == activation_key
    assert authority_calls[0]["body"]["registration"]["contact_email"] == "contact@example.test"
    assert "license_key" not in authority_calls[0]["body"]
    assert activation_key not in repr(stored_settings)
    assert stored_settings[_SETTING_SERIAL_NUMBER := "license.serial_number"] == "123456789"


@pytest.mark.asyncio
async def test_offline_request_and_import_are_bound_to_the_pending_installation(monkeypatch):
    saved_settings = []

    class FakeDatabase:
        async def get(self, model, key):
            return SimpleNamespace(code="ACADEMY-41", is_active=True)

        async def commit(self):
            return None

    async def save_setting(db, institution_id, user, key, value, description):
        saved_settings.append((key, value))

    registration = LicenseRegistrationRequest(
        institution_name="Prashant Academy",
        contact_name="Jawahar Mallah",
        contact_email="contact@example.test",
        phone="+91-8779-123-007",
        address="12 Academy Road",
    )
    async def identity(*args):
        return ("installation-001", "activation-001", "public-key")

    monkeypatch.setattr(license_endpoint, "_prepare_installation_identity", identity)
    monkeypatch.setattr(license_endpoint, "_save_setting", save_setting)
    challenge = await license_endpoint.create_offline_activation_request(
        body=OfflineActivationRequest(
            serial_number="987654321",
            registration=registration,
        ),
        current_user=SimpleNamespace(id=9, full_name="Admin", role="admin", institution_id=41),
        db=FakeDatabase(),
        institution_id=None,
        data_environment="PRODUCTION",
    )
    assert challenge["request_type"] == "prathamone-offline-activation-request"
    assert challenge["installation_id"] == "installation-001"
    assert challenge["registration"]["contact_email"] == "contact@example.test"
    assert "activation_key" not in challenge
    assert "private_key" not in challenge

    settings = {
        "license.installation_id": "installation-001",
        "license.activation_identifier": "activation-001",
        "license.serial_number": "987654321",
    }

    async def get_setting(db, institution_id, key):
        value = settings.get(key)
        return SimpleNamespace(value=value) if value else None

    def verify_artifact(artifact, public_keys_json):
        return {
            "document_id": artifact["document_id"],
            "product_code": "prathamone-eduos",
            "installation_id": artifact["installation_id"],
            "activation_identifier": artifact["activation_identifier"],
            "company_binding": "ACADEMY-41",
            "serial_number": artifact["serial_number"],
            "license_model": "on_premise_perpetual",
            "status": "ACTIVE",
            "issued_at": datetime.now(timezone.utc).isoformat(),
            "offline_validity_days": 90,
            "starts_at": "2026-01-01",
            "expires_at": None,
        }

    monkeypatch.setattr(license_endpoint, "_get_setting", get_setting)
    monkeypatch.setattr(license_endpoint, "verify_signed_license_artifact", verify_artifact)
    monkeypatch.setattr(license_endpoint, "calculate_license_mode", lambda payload: "active")
    imported = await license_endpoint.import_offline_activation_artifact(
        body=license_endpoint.OfflineArtifactImportRequest(artifact={
            "document_id": "offline-artifact",
            "installation_id": "installation-001",
            "activation_identifier": "activation-001",
            "serial_number": "987654321",
        }),
        current_user=SimpleNamespace(id=9, full_name="Admin", role="admin", institution_id=41),
        db=FakeDatabase(),
        institution_id=None,
        data_environment="PRODUCTION",
    )
    assert imported["document_id"] == "offline-artifact"
    assert saved_settings[-1][0] == "license.artifact"

    with pytest.raises(HTTPException) as mismatch:
        await license_endpoint.import_offline_activation_artifact(
            body=license_endpoint.OfflineArtifactImportRequest(artifact={
                "document_id": "wrong-install",
                "installation_id": "other-installation",
                "activation_identifier": "activation-001",
                "serial_number": "987654321",
            }),
            current_user=SimpleNamespace(id=9, full_name="Admin", role="admin", institution_id=41),
            db=FakeDatabase(),
            institution_id=None,
            data_environment="PRODUCTION",
        )
    assert mismatch.value.status_code == 400


def test_all_license_protected_api_routes_resolve_without_423_config_error():
    from app.main import app as fastapi_app

    unconfigured_routes = []
    for route in fastapi_app.routes:
        path = getattr(route, "path", "")
        if not path.startswith("/api/v1"):
            continue
        dependant = getattr(route, "dependant", None)
        deps = getattr(dependant, "dependencies", ()) if dependant else ()
        uses_license_guard = any(
            getattr(d, "call", None) is license_endpoint.enforce_license_request
            for d in deps
        )
        if not uses_license_guard:
            continue
        try:
            license_endpoint._resolve_license_module(path)
        except HTTPException as exc:
            unconfigured_routes.append((path, exc.detail))

    assert unconfigured_routes == []
    assert license_endpoint._resolve_license_module("/api/v1/catalogue/overview") == "academic_management"
    assert license_endpoint._resolve_license_module("/api/v1/planning/tasks/summary") == "planning"
    assert license_endpoint._resolve_license_module("/api/v1/chat/rooms") == "communication"
    assert license_endpoint._resolve_license_module("/api/v1/security/device-binding/settings") == "administration"
    assert license_endpoint._resolve_license_module("/api/v1/video-studio/templates") == "video_studio"
    assert license_endpoint._resolve_license_module("/api/v1/finance/expenses") == "accounting"


def test_student_create_defaults_admission_date_when_omitted():
    from datetime import date
    from app.api.v1.endpoints.students import StudentCreate

    payload = StudentCreate(
        first_name="Aarav",
        last_name="Sharma",
        date_of_birth="2010-01-01",
        gender="male",
    )
    assert payload.admission_date == date.today()


def test_core_boot_reads_stay_unlocked_and_allowlist_gates_optional_modules():
    # Core safe GET lookups resolve to 'core' even when feature modules are restricted
    assert license_endpoint._resolve_license_module("/api/v1/institutions", "GET") == "core"
    assert license_endpoint._resolve_license_module("/api/v1/academic-years", "GET") == "core"
    assert license_endpoint._resolve_license_module("/api/v1/settings/profile", "GET") == "core"
    assert license_endpoint._resolve_license_module("/api/v1/users/me", "GET") == "core"

    # Writes to those domains remain governed by their respective modules
    assert license_endpoint._resolve_license_module("/api/v1/institutions", "POST") == "academic_management"
    assert license_endpoint._resolve_license_module("/api/v1/academic-years", "POST") == "academic_management"

    starter_entitlements = {
        "module_policy": "allowlist",
        "module.core": True,
        "module.dashboard": True,
        "module.students": True,
        "module.billing": True,
    }
    # Core boot and allowed modules succeed
    assert license_endpoint._enforce_module_entitlement("/api/v1/institutions", starter_entitlements, "GET") == "core"
    assert license_endpoint._enforce_module_entitlement("/api/v1/fees/matrix", starter_entitlements, "GET") == "billing"
    assert license_endpoint._enforce_module_entitlement("/api/v1/finance/budgets", {"module_policy": "allowlist", "module.accounting": True}, "GET") == "accounting"

    # Unlisted optional modules lock under allowlist policy
    with pytest.raises(HTTPException) as payroll_denied:
        license_endpoint._enforce_module_entitlement("/api/v1/teacher-payroll", starter_entitlements, "GET")
    assert payroll_denied.value.status_code == 423
    assert "payroll" in payroll_denied.value.detail

    active, locked = license_endpoint.resolve_module_lists(starter_entitlements, mode="active")
    assert "billing" in active
    assert "core" in active
    assert "payroll" in locked
    assert "eduboard" in locked

    # Legacy opt-out licenses (no module_policy) remain 100% open by default
    legacy_active, legacy_locked = license_endpoint.resolve_module_lists({"seats": 10}, mode="active")
    assert legacy_locked == []
    assert "payroll" in legacy_active
    assert "eduboard" in legacy_active

