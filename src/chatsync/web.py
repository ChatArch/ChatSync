"""Web serving safety helpers for ChatSync."""

from __future__ import annotations

from collections.abc import Callable
from html import escape
from ipaddress import ip_address
from typing import Any, Mapping, Sequence


class WebConfigurationError(ValueError):
    """Raised when the Web server configuration is unsafe."""


def is_loopback_host(host: str) -> bool:
    """Return whether *host* is an explicit loopback address."""

    normalized = host.strip().lower()
    if normalized == "localhost":
        return True
    try:
        return ip_address(normalized).is_loopback
    except ValueError:
        return False


def validate_web_bind(host: str, *, api_key: str | None) -> None:
    """Reject non-loopback serving without an API key."""

    if not is_loopback_host(host) and not api_key:
        raise WebConfigurationError(
            "CHATSYNC_API_KEY is required for a non-loopback Web bind"
        )


def _text(value: object) -> str:
    return escape("" if value is None else str(value), quote=True)


def render_dashboard(
    *,
    endpoints: Sequence[Mapping[str, object]],
    runs: Sequence[Mapping[str, object]],
    version: str,
) -> str:
    """Render the read-only lifecycle dashboard with escaped values."""

    endpoint_cards = "".join(
        f"""
        <article class="record endpoint" style="--i:{index}">
          <p class="eyebrow">ENDPOINT {index:02d}</p>
          <h3>{_text(item.get('name'))}</h3>
          <code>{_text(item.get('root'))}</code>
          <p class="muted">registered {_text(item.get('created_at'))}</p>
        </article>
        """
        for index, item in enumerate(endpoints, start=1)
    ) or '<p class="empty">No endpoints registered.</p>'

    run_cards = "".join(
        f"""
        <article class="record run" data-status="{_text(item.get('status'))}" style="--i:{index}">
          <div class="record-head">
            <p class="eyebrow">{_text(item.get('id'))}</p>
            <span class="status">{_text(item.get('status'))}</span>
          </div>
          <h3>{_text(item.get('source'))} <span aria-hidden="true">→</span> {_text(item.get('target'))}</h3>
          <p><strong>{_text(item.get('action_count', 0))}</strong> planned actions</p>
          <p class="muted">{_text(item.get('created_at'))}</p>
          {f'<p class="error">{_text(item.get("error"))}</p>' if item.get('error') else ''}
        </article>
        """
        for index, item in enumerate(runs, start=1)
    ) or '<p class="empty">No sync runs yet.</p>'

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%23d8552f'/%3E%3Cpath d='M18 22h28M18 32h20M18 42h28' stroke='%23fffdf5' stroke-width='6'/%3E%3C/svg%3E">
  <title>ChatSync · Sync Console</title>
  <style>
    :root {{ --paper:#f4f0e6; --ink:#18211c; --rust:#d8552f; --moss:#55705a; --line:#c8c1af; --card:#fffdf5; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; color:var(--ink); background:
      radial-gradient(circle at 8% 4%, #ffd8b8 0, transparent 25rem),
      linear-gradient(90deg, rgba(24,33,28,.045) 1px, transparent 1px),
      linear-gradient(rgba(24,33,28,.045) 1px, transparent 1px), var(--paper);
      background-size:auto, 28px 28px, 28px 28px, auto;
      font-family:"Avenir Next", "Gill Sans", sans-serif; min-height:100vh; }}
    main {{ width:min(1180px, calc(100% - 2rem)); margin:auto; padding:3rem 0 5rem; }}
    header {{ display:grid; grid-template-columns:1fr auto; gap:2rem; align-items:end; border-bottom:3px solid var(--ink); padding-bottom:1.5rem; }}
    .kicker,.eyebrow {{ font:700 .72rem/1.3 "IBM Plex Mono", "Courier New", monospace; letter-spacing:.15em; text-transform:uppercase; }}
    h1 {{ font:800 clamp(3.5rem, 11vw, 8.5rem)/.82 "Avenir Next Condensed", Impact, sans-serif; letter-spacing:-.065em; margin:.25rem 0 0; }}
    h1 em {{ color:var(--rust); font-style:normal; }}
    h2 {{ font:700 clamp(1.65rem, 4vw, 2.7rem)/1 "Avenir Next Condensed", sans-serif; margin:0; }}
    h3 {{ margin:.5rem 0; font-size:1.08rem; }}
    .version {{ border:1px solid var(--ink); padding:.55rem .75rem; font-family:"IBM Plex Mono", monospace; background:var(--card); }}
    .metrics {{ display:grid; grid-template-columns:repeat(3,1fr); gap:1px; background:var(--ink); border:1px solid var(--ink); margin:1.5rem 0 3rem; }}
    .metric {{ background:var(--card); padding:1rem 1.2rem; }}
    .metric strong {{ display:block; font-size:2rem; }}
    section {{ margin-top:2.75rem; }}
    .section-head {{ display:flex; align-items:baseline; justify-content:space-between; gap:1rem; border-bottom:1px solid var(--line); padding-bottom:.8rem; margin-bottom:1rem; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:1rem; }}
    .record {{ background:var(--card); border:1px solid var(--line); border-left:5px solid var(--moss); padding:1.2rem; box-shadow:5px 5px 0 rgba(24,33,28,.08); animation:rise .45s both; animation-delay:calc(var(--i) * 55ms); min-width:0; }}
    .run[data-status="failed"],.run[data-status="verification_failed"] {{ border-left-color:var(--rust); }}
    .run[data-status="verified"] {{ border-left-color:#2f8061; }}
    .record-head {{ display:flex; justify-content:space-between; gap:1rem; }}
    .status {{ font:700 .68rem/1 "IBM Plex Mono", monospace; text-transform:uppercase; border:1px solid currentColor; padding:.35rem .5rem; }}
    code {{ display:block; overflow-wrap:anywhere; color:var(--moss); }}
    .muted {{ color:#64685e; font-size:.86rem; }}
    .error {{ color:#9f2f1d; border-top:1px solid #e5b5a7; padding-top:.7rem; overflow-wrap:anywhere; }}
    .empty {{ border:1px dashed var(--line); padding:1.5rem; color:#64685e; background:rgba(255,253,245,.55); }}
    footer {{ margin-top:4rem; padding-top:1rem; border-top:1px solid var(--ink); font-family:"IBM Plex Mono", monospace; font-size:.78rem; }}
    @keyframes rise {{ from {{ opacity:0; transform:translateY(12px); }} to {{ opacity:1; transform:none; }} }}
    @media (max-width:640px) {{ main {{ width:min(100% - 1.2rem,1180px); padding-top:1.5rem; }} header {{ grid-template-columns:1fr; }} .metrics {{ grid-template-columns:1fr; }} h1 {{ font-size:4.2rem; }} }}
    @media (prefers-reduced-motion:reduce) {{ *,*::before,*::after {{ animation-duration:.01ms!important; animation-iteration-count:1!important; scroll-behavior:auto!important; }} }}
  </style>
</head>
<body>
<main>
  <header><div><p class="kicker">LOCAL-FIRST · READ-ONLY VIEW</p><h1>CHAT<em>SYNC</em></h1></div><span class="version">v{_text(version)}</span></header>
  <div class="metrics"><div class="metric"><span class="eyebrow">Endpoints</span><strong>{len(endpoints)}</strong></div><div class="metric"><span class="eyebrow">Runs</span><strong>{len(runs)}</strong></div><div class="metric"><span class="eyebrow">Mode</span><strong>LOCAL</strong></div></div>
  <section><div class="section-head"><h2>Registered endpoints</h2><span class="eyebrow">filesystem roots</span></div><div class="grid">{endpoint_cards}</div></section>
  <section><div class="section-head"><h2>Recent sync runs</h2><span class="eyebrow">lifecycle history</span></div><div class="grid">{run_cards}</div></section>
  <footer>ChatSync dashboard · mutation stays in authenticated API and CLI surfaces</footer>
</main>
</body>
</html>"""


def serve_web(
    *,
    service: object,
    host: str,
    port: int,
    api_key: str | None,
    runner: Callable[..., Any] | None = None,
) -> None:
    """Validate configuration and run the injected ChatSync application."""

    validate_web_bind(host, api_key=api_key)
    from chatsync.api import create_app

    app = create_app(service=service, api_key=api_key)
    if runner is None:
        from uvicorn import run as runner
    runner(app, host=host, port=port)


__all__ = [
    "WebConfigurationError",
    "is_loopback_host",
    "render_dashboard",
    "serve_web",
    "validate_web_bind",
]
