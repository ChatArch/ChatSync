import asyncio
import json

from click.testing import CliRunner
import httpx

from chatsync.api import create_app
from chatsync.cli import main
from chatsync.service import ChatSyncService


def request(app, method: str, path: str, **kwargs):
    async def perform():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(perform())


def test_cli_runs_complete_lifecycle_with_durable_home(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    home = tmp_path / "home"
    source.mkdir()
    target.mkdir()
    (source / "hello.txt").write_text("hello")
    runner = CliRunner()

    for name, path in (("source", source), ("target", target)):
        result = runner.invoke(
            main,
            ["--home", str(home), "endpoint", "add", name, str(path), "--json"],
        )
        assert result.exit_code == 0, result.output

    plan = runner.invoke(
        main,
        ["--home", str(home), "sync", "plan", "source", "target", "--json"],
    )
    assert plan.exit_code == 0, plan.output
    assert json.loads(plan.output)["counts"]["copy"] == 1

    run = runner.invoke(
        main,
        ["--home", str(home), "sync", "run", "source", "target", "--json"],
    )
    assert run.exit_code == 0, run.output
    run_id = json.loads(run.output)["id"]
    assert (target / "hello.txt").read_text() == "hello"

    verified = runner.invoke(
        main,
        ["--home", str(home), "sync", "verify", run_id, "--json"],
    )
    assert verified.exit_code == 0, verified.output
    assert json.loads(verified.output)["verified"] is True


def test_http_api_runs_real_lifecycle_and_dashboard(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    (source / "hello.txt").write_text("hello")

    with ChatSyncService(tmp_path / "state.sqlite3") as service:
        app = create_app(service=service, api_key=None)
        for name, path in (("source", source), ("target", target)):
            response = request(
                app,
                "POST",
                "/api/v1/endpoints",
                json={"name": name, "path": str(path)},
            )
            assert response.status_code == 201, response.text

        run = request(
            app,
            "POST",
            "/api/v1/runs",
            json={"source": "source", "target": "target", "delete": False},
        )
        assert run.status_code == 201, run.text
        run_id = run.json()["id"]

        verified = request(app, "POST", f"/api/v1/runs/{run_id}/verify")
        assert verified.status_code == 200, verified.text
        assert verified.json()["verified"] is True

        dashboard = request(app, "GET", "/")
        assert dashboard.status_code == 200
        assert "source" in dashboard.text
        assert "target" in dashboard.text
        assert "1</strong> planned actions" in dashboard.text
        assert "verified" in dashboard.text


def test_http_api_maps_domain_conflict_to_409(tmp_path):
    root = tmp_path / "root"
    root.mkdir()

    with ChatSyncService(tmp_path / "state.sqlite3") as service:
        app = create_app(service=service, api_key=None)
        first = request(
            app,
            "POST",
            "/api/v1/endpoints",
            json={"name": "first", "path": str(root)},
        )
        second = request(
            app,
            "POST",
            "/api/v1/endpoints",
            json={"name": "second", "path": str(root)},
        )

        assert first.status_code == 201
        assert second.status_code == 409
        assert second.json()["error"] == "ConflictError"
