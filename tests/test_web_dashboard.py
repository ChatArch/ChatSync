from chatsync.web import render_dashboard


def test_dashboard_renders_read_only_empty_state():
    page = render_dashboard(endpoints=[], runs=[], version="0.1.0")

    assert "ChatSync" in page
    assert "No endpoints registered" in page
    assert "No sync runs yet" in page
    assert "prefers-reduced-motion" in page
    assert 'name="viewport"' in page
    assert 'rel="icon"' in page
    assert "<form" not in page.lower()


def test_dashboard_escapes_endpoint_and_failure_text():
    page = render_dashboard(
        endpoints=[
            {
                "name": "source<script>",
                "root": "/data/<private>",
                "created_at": "2026-08-03T00:00:00Z",
            }
        ],
        runs=[
            {
                "id": "run-1",
                "source": "source<script>",
                "target": "target",
                "status": "failed",
                "action_count": 3,
                "error": "<img src=x onerror=alert(1)>",
                "created_at": "2026-08-03T00:01:00Z",
            }
        ],
        version="0.1.0",
    )

    assert "source<script>" not in page
    assert "<img src=x" not in page
    assert "source&lt;script&gt;" in page
    assert "/data/&lt;private&gt;" in page
    assert "&lt;img src=x onerror=alert(1)&gt;" in page
    assert 'data-status="failed"' in page
