import asyncio

import httpx

from chatsync import __version__


class FakeService:
    def __init__(self):
        self.endpoints = [
            {"name": "source", "root": "/data/source", "created_at": "now"}
        ]
        self.runs = [
            {
                "id": "run-1",
                "source": "source",
                "target": "target",
                "status": "completed",
                "action_count": 2,
                "created_at": "now",
                "error": None,
            }
        ]

    def list_endpoints(self):
        return self.endpoints

    def history(self):
        return self.runs

    def add_endpoint(self, name, path):
        item = {"name": name, "root": path, "created_at": "now"}
        self.endpoints.append(item)
        return item

    def plan(self, source, target, delete=False):
        return {
            "id": "plan-1",
            "source": source,
            "target": target,
            "delete": delete,
            "actions": [],
        }

    def run(self, source, target, delete=False):
        return {
            "id": "run-2",
            "source": source,
            "target": target,
            "status": "completed",
            "action_count": 0,
            "delete": delete,
        }

    def verify(self, run_id):
        return {"run_id": run_id, "ok": True, "missing": [], "mismatched": []}


def make_app(api_key: str | None = "secret"):
    from chatsync.api import create_app

    return create_app(service=FakeService(), api_key=api_key)


def request(app, method: str, path: str, **kwargs):
    async def perform():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(perform())


def test_read_routes_and_dashboard_are_available():
    app = make_app()

    assert request(app, "GET", "/health").json() == {
        "status": "ok",
        "version": __version__,
    }
    assert request(app, "GET", "/api/v1/endpoints").json()[0]["name"] == "source"
    assert request(app, "GET", "/api/v1/runs").json()[0]["id"] == "run-1"
    dashboard = request(app, "GET", "/")
    assert dashboard.status_code == 200
    assert "ChatSync" in dashboard.text
    assert "/data/source" in dashboard.text


def test_write_routes_require_configured_key():
    app = make_app(api_key="secret")
    payload = {"name": "target", "path": "/data/target"}

    assert request(app, "POST", "/api/v1/endpoints", json=payload).status_code == 401
    assert request(
        app,
        "POST",
        "/api/v1/endpoints",
        json=payload,
        headers={"X-ChatSync-Key": "wrong"},
    ).status_code == 401

    response = request(
        app,
        "POST",
        "/api/v1/endpoints",
        json=payload,
        headers={"X-ChatSync-Key": "secret"},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "target"
    assert "secret" not in response.text


def test_plan_run_and_verify_use_one_service_contract():
    app = make_app(api_key=None)

    plan = request(
        app,
        "POST",
        "/api/v1/plans",
        json={"source": "source", "target": "target"},
    )
    assert plan.status_code == 201
    assert plan.json()["id"] == "plan-1"

    run = request(
        app,
        "POST",
        "/api/v1/runs",
        json={"source": "source", "target": "target", "delete": False},
    )
    assert run.status_code == 201
    assert run.json()["status"] == "completed"

    verify = request(app, "POST", "/api/v1/runs/run-2/verify")
    assert verify.status_code == 200
    assert verify.json() == {
        "run_id": "run-2",
        "ok": True,
        "missing": [],
        "mismatched": [],
    }
