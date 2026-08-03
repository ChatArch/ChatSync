import json

from click.testing import CliRunner

from chatsync.cli import main
from chatsync.models import ConflictError


class FakeService:
    def __init__(self):
        self.calls = []

    def add_endpoint(self, name, path):
        self.calls.append(("add_endpoint", name, str(path)))
        return {"name": name, "root": str(path), "created_at": "now"}

    def list_endpoints(self):
        return [{"name": "source", "root": "/source", "created_at": "now"}]

    def get_endpoint(self, name):
        return {"name": name, "root": f"/{name}", "created_at": "now"}

    def remove_endpoint(self, name):
        self.calls.append(("remove_endpoint", name))
        return {"name": name, "removed": True}

    def plan(self, source, target, delete=False):
        self.calls.append(("plan", source, target, delete))
        return {
            "id": "plan-1",
            "source": source,
            "target": target,
            "delete": delete,
            "actions": [{"kind": "copy", "path": "a.txt"}],
        }

    def run(self, source, target, delete=False):
        self.calls.append(("run", source, target, delete))
        return {
            "id": "run-1",
            "source": source,
            "target": target,
            "status": "completed",
            "action_count": 1,
        }

    def verify(self, run_id):
        self.calls.append(("verify", run_id))
        return {"run_id": run_id, "ok": True}

    def history(self):
        return [{"id": "run-1", "status": "completed"}]


def invoke(args, service=None):
    return CliRunner().invoke(main, args, obj={"service": service or FakeService()})


def test_help_lists_real_command_groups():
    result = invoke(["--help"])

    assert result.exit_code == 0
    assert "endpoint" in result.output
    assert "sync" in result.output
    assert "web" in result.output


def test_cli_uses_active_profile_home_when_option_is_missing(tmp_path, monkeypatch):
    import chatsync.config as config_module

    profile_home = tmp_path / "profile-state"
    fallback_home = tmp_path / "fallback-home"
    endpoint_root = tmp_path / "endpoint"
    fallback_home.mkdir()
    endpoint_root.mkdir()

    class Field:
        value = str(profile_home)

    class Config:
        CHATSYNC_HOME = Field()

    monkeypatch.setenv("HOME", str(fallback_home))
    monkeypatch.delenv("CHATSYNC_HOME", raising=False)
    monkeypatch.setattr(config_module, "load_config", lambda: Config)

    result = CliRunner().invoke(
        main,
        ["endpoint", "add", "source", str(endpoint_root), "--json"],
    )

    assert result.exit_code == 0, result.output
    assert (profile_home / "state.sqlite3").is_file()


def test_endpoint_and_plan_json_are_structured(tmp_path):
    service = FakeService()
    root = tmp_path / "source"
    root.mkdir()

    added = invoke(
        ["endpoint", "add", "source", str(root), "--json"], service=service
    )
    assert added.exit_code == 0
    assert json.loads(added.output)["name"] == "source"

    planned = invoke(
        ["sync", "plan", "source", "target", "--json"], service=service
    )
    assert planned.exit_code == 0
    assert json.loads(planned.output)["actions"][0]["kind"] == "copy"
    assert ("plan", "source", "target", False) in service.calls


def test_delete_run_requires_yes_before_service_call():
    service = FakeService()

    rejected = invoke(
        ["sync", "run", "source", "target", "--delete", "--json"],
        service=service,
    )
    assert rejected.exit_code != 0
    assert not any(call[0] == "run" for call in service.calls)

    accepted = invoke(
        ["sync", "run", "source", "target", "--delete", "--yes", "--json"],
        service=service,
    )
    assert accepted.exit_code == 0
    assert json.loads(accepted.output)["status"] == "completed"
    assert ("run", "source", "target", True) in service.calls


def test_domain_errors_are_rendered_without_traceback(tmp_path):
    class FailingService(FakeService):
        def add_endpoint(self, name, path):
            raise ConflictError("endpoint root overlaps an existing endpoint")

    root = tmp_path / "root"
    root.mkdir()
    result = invoke(
        ["endpoint", "add", "duplicate", str(root)], service=FailingService()
    )

    assert result.exit_code != 0
    assert "Error: endpoint root overlaps an existing endpoint" in result.output
    assert "Traceback" not in result.output


def test_verify_and_history_map_to_service():
    service = FakeService()

    verified = invoke(["sync", "verify", "run-1", "--json"], service=service)
    history = invoke(["sync", "history", "--json"], service=service)

    assert verified.exit_code == 0
    assert json.loads(verified.output)["ok"] is True
    assert json.loads(history.output)[0]["id"] == "run-1"
