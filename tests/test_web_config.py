import pytest

from chatsync.config import ChatsyncConfig


def test_web_config_fields_have_safe_defaults():
    fields = ChatsyncConfig.get_fields()

    assert fields["CHATSYNC_HOME"].env_key == "CHATSYNC_HOME"
    assert fields["CHATSYNC_WEB_HOST"].default == "127.0.0.1"
    assert fields["CHATSYNC_WEB_PORT"].default == "8765"
    assert fields["CHATSYNC_API_KEY"].is_sensitive is True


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
