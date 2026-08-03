# HTTP API and Web

!!! info "Status: interface contract defined; service pending"
    Version `0.1.0` will provide a small HTTP API and a read-only lifecycle dashboard. The current `0.0.1` release has no Web-serving command.

## Entry Model

<div class="grid cards" markdown>

- **Health check**

    `GET /health` returns version and service status without endpoint paths, tokens, or job details.

- **Structured API**

    `/api/v1` uses the same endpoint, plan, run, and verification result shapes as the Python service.

- **Web dashboard**

    `/` shows endpoint counts, recent runs, action counts, verification state, and sanitized failures.

- **Safe defaults**

    Bind to `127.0.0.1` by default. A non-loopback bind requires the sensitive `CHATSYNC_API_KEY` setting.

</div>

## Planned Resources

| Method | Path | Purpose | Mutates state |
| --- | --- | --- | --- |
| `GET` | `/health` | Service health | No |
| `GET` | `/api/v1/endpoints` | List endpoints | No |
| `POST` | `/api/v1/endpoints` | Register an endpoint | Yes |
| `POST` | `/api/v1/plans` | Build and persist a plan | Yes |
| `GET` | `/api/v1/runs` | Read history | No |
| `POST` | `/api/v1/runs` | Execute a reviewed sync | Yes |
| `POST` | `/api/v1/runs/{run_id}/verify` | Verify independently | Yes |
| `GET` | `/` | Human-readable dashboard | No |

## Authentication Boundary

- Send tokens in request headers, never URLs, logs, or HTML.
- When a token is configured, every write API validates it with constant-time comparison.
- Loopback is the default development and daily-use entry; public exposure is not a `0.1.0` default.
- The first dashboard is read-only so a browser page does not gain arbitrary directory write access.

## Planned Serve Entry

```text
chatsync web serve --host 127.0.0.1 --port 8765
```

The CLI Tree marks this entry implemented only after the command, application factory, security tests, and browser smoke all exist.
