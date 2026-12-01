"""서버 보안 장치 테스트: 보기 전용 모드(ADMIN_KEY), 정적 파일 경로 조작 차단.

TestClient를 with 문 없이 써서 서버 시작 절차(재생 데이터 로드·시뮬레이션 루프)는 돌리지 않는다.
"""

from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

import main

CONTROL_REQUESTS = [
    "/api/approve/abc",
    "/api/reject/abc",
    "/api/speed/2",
    "/api/pause?paused=true",
    "/api/seek/100",
    "/api/reset",
]


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def admin_key(monkeypatch):
    monkeypatch.setattr(main, "ADMIN_KEY", "test-secret")
    return "test-secret"


@pytest.mark.parametrize("path", CONTROL_REQUESTS)
def test_control_api_forbidden_without_key(client, admin_key, path):
    res = client.post(path)
    assert res.status_code == 403
    assert res.json()["success"] is False


@pytest.mark.parametrize("path", CONTROL_REQUESTS)
def test_control_api_forbidden_with_wrong_key(client, admin_key, path):
    res = client.post(path, headers={"X-Admin-Key": "wrong"})
    assert res.status_code == 403


def test_control_api_passes_middleware_with_key(client, admin_key):
    res = client.post("/api/speed/2", headers={"X-Admin-Key": admin_key})
    assert res.status_code != 403


def test_read_only_endpoints_stay_open(client, admin_key):
    assert client.get("/healthz").status_code == 200
    assert client.get("/api/jump_points").status_code == 200


def test_is_admin_key_rules(monkeypatch):
    monkeypatch.setattr(main, "ADMIN_KEY", "")
    assert main.is_admin_key(None) is True, "키 미설정(로컬)이면 누구나 조작"
    monkeypatch.setattr(main, "ADMIN_KEY", "k")
    assert main.is_admin_key("k") is True
    assert main.is_admin_key("") is False
    assert main.is_admin_key(None) is False
    assert main.is_admin_key("k2") is False


@pytest.mark.parametrize("path", [
    "/%2e%2e/config.py",
    "/..%2fconfig.py",
    "/%2e%2e%2fmain.py",
    "/static/%2e%2e/config.py",
])
def test_path_traversal_is_blocked(client, path):
    res = client.get(path)
    assert res.status_code == 404
    assert "ADMIN_KEY" not in res.text and "MAP_WARNING_LOW" not in res.text


@pytest.mark.parametrize("name", ["../config.py", "../../etc/passwd", "..\\config.py", "/etc/passwd"])
def test_static_route_rejects_outside_files(name):
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main.serve_static_root_asset(name))
    assert exc.value.status_code == 404


def test_static_files_inside_folder_are_served(client):
    assert client.get("/app.js").status_code == 200
    assert client.get("/style.css").status_code == 200
