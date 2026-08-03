"""HTTP API application factory for ChatSync."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from secrets import compare_digest
from typing import Any, Mapping

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from chatsync import __version__
from chatsync.models import (
    ChatSyncError,
    ConflictError,
    ExecutionError,
    NotFoundError,
    StateError,
    ValidationError,
)
from chatsync.web import render_dashboard


class EndpointRequest(BaseModel):
    name: str
    path: str


class SyncRequest(BaseModel):
    source: str
    target: str
    delete: bool = False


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


def _run_value(service: Any, value: Any) -> dict[str, Any]:
    data = dict(_json_value(value))
    counts = data.get("counts")
    if isinstance(counts, Mapping):
        data["action_count"] = sum(int(item) for item in counts.values())
    data.setdefault("action_count", 0)
    plan_id = data.get("plan_id")
    if plan_id and (not data.get("source") or not data.get("target")):
        plan = _json_value(service.get_plan(str(plan_id)))
        if isinstance(plan, Mapping):
            data.setdefault("source", plan.get("source_endpoint"))
            data.setdefault("target", plan.get("target_endpoint"))
    return data


def _run_values(service: Any) -> list[dict[str, Any]]:
    return [_run_value(service, item) for item in service.history()]


def create_app(*, service: Any, api_key: str | None = None) -> FastAPI:
    """Create an API bound to one injected ChatSync service."""

    app = FastAPI(title="ChatSync", version=__version__)

    @app.exception_handler(ChatSyncError)
    async def handle_domain_error(
        request: Request, exc: ChatSyncError
    ) -> JSONResponse:
        del request
        if isinstance(exc, NotFoundError):
            status_code = status.HTTP_404_NOT_FOUND
        elif isinstance(exc, (ConflictError, StateError, ExecutionError)):
            status_code = status.HTTP_409_CONFLICT
        elif isinstance(exc, ValidationError):
            status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
        else:
            status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return JSONResponse(
            status_code=status_code,
            content={"error": exc.__class__.__name__, "detail": str(exc)},
        )

    def require_write_key(
        x_chat_sync_key: str | None = Header(default=None, alias="X-ChatSync-Key"),
    ) -> None:
        if api_key and (
            x_chat_sync_key is None or not compare_digest(x_chat_sync_key, api_key)
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="A valid X-ChatSync-Key header is required",
            )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/api/v1/endpoints")
    def list_endpoints() -> Any:
        return _json_value(service.list_endpoints())

    @app.post(
        "/api/v1/endpoints",
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_write_key)],
    )
    def add_endpoint(request: EndpointRequest) -> Any:
        return _json_value(service.add_endpoint(request.name, request.path))

    @app.post(
        "/api/v1/plans",
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_write_key)],
    )
    def create_plan(request: SyncRequest) -> Any:
        return _json_value(
            service.plan(request.source, request.target, delete=request.delete)
        )

    @app.get("/api/v1/runs")
    def list_runs() -> Any:
        return _run_values(service)

    @app.post(
        "/api/v1/runs",
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_write_key)],
    )
    def run_sync(request: SyncRequest) -> Any:
        return _run_value(
            service,
            service.run(request.source, request.target, delete=request.delete),
        )

    @app.post(
        "/api/v1/runs/{run_id}/verify",
        dependencies=[Depends(require_write_key)],
    )
    def verify_run(run_id: str) -> Any:
        return _json_value(service.verify(run_id))

    @app.get("/", response_class=HTMLResponse)
    def dashboard() -> str:
        endpoints = _json_value(service.list_endpoints())
        runs = _run_values(service)
        return render_dashboard(endpoints=endpoints, runs=runs, version=__version__)

    return app


__all__ = ["EndpointRequest", "SyncRequest", "create_app"]
