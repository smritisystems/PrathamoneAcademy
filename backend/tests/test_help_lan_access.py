# /**
#  * @file        test_help_lan_access.py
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
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description Unit and API tests for Campus Wi-Fi LAN onboarding discovery and Local CA trust certificate endpoints.
#  */

from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.endpoints import help as help_endpoint
from app.api.v1.endpoints.license import _resolve_license_module
from app.core.deps import get_current_active_user
from app.services import help_service


def test_help_lan_routes_mapped_to_core_module():
    assert _resolve_license_module("/api/v1/help/lan-access") == "core"
    assert _resolve_license_module("/api/v1/help/lan-ca-cert") == "core"


def test_desktop_lan_access_details_discovers_private_ip_and_ca_cert(tmp_path, monkeypatch):
    assets = tmp_path / "assets"
    assets.mkdir(parents=True)
    ca_file = assets / "Smritisys_AITDL_Local_CA.cer"
    ca_file.write_bytes(b"CERT-BYTES-DEMO")
    (assets / "prathamone_ssl_cert.pem").write_text("PEM", encoding="utf-8")

    monkeypatch.setenv("PRATHAM_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("PORT", "2026")
    monkeypatch.setattr(help_service.settings, "APP_RUNTIME_TARGET", "desktop")
    monkeypatch.setattr(help_service, "_discover_lan_ipv4_addresses", lambda: ["192.168.1.45"])

    info = help_service.get_lan_access_details(request_scheme="https", request_host="127.0.0.1", request_port=2026)

    assert info["runtime_target"] == "desktop"
    assert info["scheme"] == "https"
    assert info["port"] == 2026
    assert info["lan_ips"] == ["192.168.1.45"]
    assert info["primary_install_url"] == "https://192.168.1.45:2026/install"
    assert info["ca_cert_available"] is True
    assert any(item["host"] == "prathamone.local" for item in info["lan_urls"])


def test_hosted_mode_does_not_leak_internal_lan_ips_or_local_ca(tmp_path, monkeypatch):
    assets = tmp_path / "assets"
    assets.mkdir(parents=True)
    (assets / "Smritisys_AITDL_Local_CA.cer").write_bytes(b"CERT-BYTES-DEMO")

    monkeypatch.setenv("PRATHAM_DATA_ROOT", str(tmp_path))
    monkeypatch.setattr(help_service.settings, "APP_RUNTIME_TARGET", "hosted")
    monkeypatch.setattr(help_service, "_discover_lan_ipv4_addresses", lambda: ["10.20.30.40"])

    info = help_service.get_lan_access_details(request_scheme="https", request_host="app.prathamone.com", request_port=443)

    assert info["runtime_target"] == "hosted"
    assert info["lan_ips"] == []
    assert info["primary_install_url"] == "https://app.prathamone.com/install"
    assert info["ca_cert_available"] is False


def test_lan_access_and_ca_cert_endpoints(tmp_path, monkeypatch):
    app = FastAPI()
    app.include_router(help_endpoint.router, prefix="/api/v1/help")
    app.dependency_overrides[get_current_active_user] = lambda: SimpleNamespace(
        id=1, institution_id=1, role="admin", is_active=True
    )

    assets = tmp_path / "assets"
    assets.mkdir(parents=True)
    cert_path = assets / "Smritisys_AITDL_Local_CA.cer"
    cert_path.write_bytes(b"DER-OR-PEM-CA-DATA")

    monkeypatch.setattr(help_service, "resolve_local_ca_cert_path", lambda: cert_path)
    monkeypatch.setattr(help_service.settings, "APP_RUNTIME_TARGET", "desktop")
    monkeypatch.setattr(help_service, "_discover_lan_ipv4_addresses", lambda: ["192.168.29.88"])

    client = TestClient(app)

    lan_res = client.get("/api/v1/help/lan-access")
    assert lan_res.status_code == 200
    body = lan_res.json()
    assert body["lan_ips"] == ["192.168.29.88"]
    assert body["ca_cert_available"] is True

    cert_res = client.get("/api/v1/help/lan-ca-cert")
    assert cert_res.status_code == 200
    assert cert_res.content == b"DER-OR-PEM-CA-DATA"
    assert "Smritisys_AITDL_Local_CA.cer" in cert_res.headers.get("content-disposition", "")

    monkeypatch.setattr(help_service, "resolve_local_ca_cert_path", lambda: None)
    missing_res = client.get("/api/v1/help/lan-ca-cert")
    assert missing_res.status_code == 404
