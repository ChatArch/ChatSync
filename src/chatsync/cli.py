"""CLI entrypoint for ChatSync."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
import json
from pathlib import Path
from typing import Any, Mapping

import click

from chatsync import __version__
from chatsync.models import ChatSyncError


def _json_value(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def _emit(value: Any, *, as_json: bool) -> None:
    data = _json_value(value)
    if as_json:
        click.echo(json.dumps(data, ensure_ascii=False, sort_keys=True))
        return
    if isinstance(data, list):
        if not data:
            click.echo("No records.")
            return
        for item in data:
            click.echo(json.dumps(item, ensure_ascii=False, sort_keys=True))
        return
    click.echo(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))


def _service(ctx: click.Context) -> Any:
    ctx.ensure_object(dict)
    service = ctx.obj.get("service")
    if service is None:
        from chatsync.service import ChatSyncService

        service = ChatSyncService(home=ctx.obj.get("home"))
        ctx.obj["service"] = service
        ctx.call_on_close(service.close)
    return service


class ChatSyncGroup(click.Group):
    """Render safe domain errors through Click's normal error surface."""

    def invoke(self, ctx: click.Context) -> Any:
        try:
            return super().invoke(ctx)
        except ChatSyncError as exc:
            raise click.ClickException(str(exc)) from exc


@click.group(cls=ChatSyncGroup)
@click.version_option(__version__, prog_name="chatsync")
@click.option(
    "--home",
    type=click.Path(path_type=Path, file_okay=False),
    envvar="CHATSYNC_HOME",
    help="ChatSync state directory.",
)
@click.pass_context
def main(ctx: click.Context, home: Path | None) -> None:
    """Plan, run, verify, and inspect safe directory synchronization."""

    ctx.ensure_object(dict)
    if home is None and "service" not in ctx.obj:
        from chatsync.config import load_config

        configured_home = load_config().CHATSYNC_HOME.value
        if configured_home not in (None, ""):
            home = Path(str(configured_home)).expanduser()
    if home is not None:
        ctx.obj["home"] = home


@main.group()
def endpoint() -> None:
    """Register and inspect named filesystem endpoints."""


@endpoint.command("add")
@click.argument("name")
@click.argument("path", type=click.Path(path_type=Path, file_okay=False))
@click.option("--json", "as_json", is_flag=True, help="Emit structured JSON.")
@click.pass_context
def endpoint_add(ctx: click.Context, name: str, path: Path, as_json: bool) -> None:
    """Register NAME for an existing directory PATH."""

    _emit(_service(ctx).add_endpoint(name, path), as_json=as_json)


@endpoint.command("list")
@click.option("--json", "as_json", is_flag=True, help="Emit structured JSON.")
@click.pass_context
def endpoint_list(ctx: click.Context, as_json: bool) -> None:
    """List registered endpoints."""

    _emit(_service(ctx).list_endpoints(), as_json=as_json)


@endpoint.command("show")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, help="Emit structured JSON.")
@click.pass_context
def endpoint_show(ctx: click.Context, name: str, as_json: bool) -> None:
    """Show one endpoint."""

    _emit(_service(ctx).get_endpoint(name), as_json=as_json)


@endpoint.command("remove")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, help="Emit structured JSON.")
@click.pass_context
def endpoint_remove(ctx: click.Context, name: str, as_json: bool) -> None:
    """Remove endpoint metadata without deleting its files."""

    _emit(_service(ctx).remove_endpoint(name), as_json=as_json)


@main.group("sync")
def sync_group() -> None:
    """Plan, execute, verify, and inspect sync runs."""


@sync_group.command("plan")
@click.argument("source")
@click.argument("target")
@click.option("--delete", is_flag=True, help="Include target-only files as deletes.")
@click.option("--json", "as_json", is_flag=True, help="Emit structured JSON.")
@click.pass_context
def sync_plan(
    ctx: click.Context, source: str, target: str, delete: bool, as_json: bool
) -> None:
    """Build and persist a deterministic sync plan."""

    _emit(_service(ctx).plan(source, target, delete=delete), as_json=as_json)


@sync_group.command("run")
@click.argument("source")
@click.argument("target")
@click.option("--delete", is_flag=True, help="Delete target-only files.")
@click.option("--yes", is_flag=True, help="Confirm destructive deletion.")
@click.option("--json", "as_json", is_flag=True, help="Emit structured JSON.")
@click.pass_context
def sync_run(
    ctx: click.Context,
    source: str,
    target: str,
    delete: bool,
    yes: bool,
    as_json: bool,
) -> None:
    """Plan and execute one synchronization run."""

    if delete and not yes:
        raise click.UsageError("--delete requires explicit --yes confirmation")
    _emit(_service(ctx).run(source, target, delete=delete), as_json=as_json)


@sync_group.command("verify")
@click.argument("run_id")
@click.option("--json", "as_json", is_flag=True, help="Emit structured JSON.")
@click.pass_context
def sync_verify(ctx: click.Context, run_id: str, as_json: bool) -> None:
    """Verify a completed run through a fresh target scan."""

    _emit(_service(ctx).verify(run_id), as_json=as_json)


@sync_group.command("history")
@click.option("--json", "as_json", is_flag=True, help="Emit structured JSON.")
@click.pass_context
def sync_history(ctx: click.Context, as_json: bool) -> None:
    """List durable sync history."""

    _emit(_service(ctx).history(), as_json=as_json)


@main.group()
def web() -> None:
    """Serve the local HTTP API and read-only dashboard."""


@web.command("serve")
@click.option("--host", default=None, help="Bind host; defaults to loopback.")
@click.option("--port", type=click.IntRange(1, 65535), default=None)
@click.pass_context
def web_serve(ctx: click.Context, host: str | None, port: int | None) -> None:
    """Start the ChatSync Web application."""

    from chatsync.config import load_config
    from chatsync.web import serve_web

    config = load_config()
    bind_host = host or str(config.CHATSYNC_WEB_HOST.value)
    bind_port = port or int(config.CHATSYNC_WEB_PORT.value)
    api_key_value = config.CHATSYNC_API_KEY.value
    api_key = None if api_key_value in (None, "") else str(api_key_value)
    serve_web(
        service=_service(ctx),
        host=bind_host,
        port=bind_port,
        api_key=api_key,
    )


if __name__ == "__main__":
    main()
