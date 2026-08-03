import pytest

from chatenv import EnvStore, get_paths
from chatsync.config import ChatsyncConfig


def test_web_config_fields_have_safe_defaults():
    fields = ChatsyncConfig.get_fields()

    assert fields["CHATSYNC_HOME"].env_key == "CHATSYNC_HOME"
    assert fields["CHATSYNC_WEB_HOST"].default == "127.0.0.1"
    assert fields["CHATSYNC_WEB_PORT"].default == "8765"
    assert fields["CHATSYNC_API_KEY"].is_sensitive is True


def test_active_profile_loads_below_process_env(tmp_path, monkeypatch):
    from chatsync.config import load_config

    store = EnvStore(get_paths(tmp_path).envs_dir)
    store.save_active(
        ChatsyncConfig,
        {
            "CHATSYNC_WEB_HOST": "0.0.0.0",
            "CHATSYNC_WEB_PORT": "9000",
            "CHATSYNC_API_KEY": "profile-key",
        },
    )
    monkeypatch.setenv("CHATSYNC_WEB_HOST", "127.0.0.2")

    config = load_config(home=tmp_path)

    assert config.CHATSYNC_WEB_HOST.value == "127.0.0.2"
    assert config.CHATSYNC_WEB_PORT.value == "9000"
    assert config.CHATSYNC_API_KEY.value == "profile-key"


def test_loopback_bind_does_not_require_api_key():
    from chatsync.web import validate_web_bind

    validate_web_bind("127.0.0.1", api_key=None)
    validate_web_bind("localhost", api_key="")
    validate_web_bind("::1", api_key=None)


def test_non_loopback_bind_requires_api_key():
    from chatsync.web import WebConfigurationError, validate_web_bind

    with pytest.raises(WebConfigurationError, match="CHATSYNC_API_KEY"):
        validate_web_bind("0.0.0.0", api_key=None)

    validate_web_bind("0.0.0.0", api_key="configured")


def test_serve_web_validates_before_starting_runner():
    from chatsync.web import WebConfigurationError, serve_web

    called = False

    def runner(*args, **kwargs):
        nonlocal called
        called = True

    with pytest.raises(WebConfigurationError):
        serve_web(
            service=object(),
            host="0.0.0.0",
            port=8765,
            api_key=None,
            runner=runner,
        )

    assert called is False


def test_serve_web_passes_application_to_runner():
    from chatsync.web import serve_web

    class Service:
        def list_endpoints(self):
            return []

        def history(self):
            return []

    captured = {}

    def runner(app, *, host, port):
        captured.update(app=app, host=host, port=port)

    serve_web(
        service=Service(),
        host="127.0.0.1",
        port=9876,
        api_key=None,
        runner=runner,
    )

    assert captured["app"].title == "ChatSync"
    assert captured["host"] == "127.0.0.1"
    assert captured["port"] == 9876
