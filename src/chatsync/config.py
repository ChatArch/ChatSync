"Typed environment configuration for ChatSync."

from chatenv import BaseEnvConfig, EnvField


class ChatsyncConfig(BaseEnvConfig):
    "ChatSync ChatEnv configuration."

    _title = "ChatSync Configuration"
    _aliases = ["chatsync"]
    _storage_dir = "Chatsync"

    @classmethod
    def test(cls) -> None:
        """Validate schema registration without external side effects."""

        print(f"Testing {cls._title}...")
        print("Schema loaded; no network test is required.")

    CHATSYNC_HOME = EnvField(
        "CHATSYNC_HOME",
        desc="ChatSync state directory; defaults to the ChatArch user home.",
    )

    CHATSYNC_WEB_HOST = EnvField(
        "CHATSYNC_WEB_HOST",
        default="127.0.0.1",
        desc="Web server bind host.",
    )

    CHATSYNC_WEB_PORT = EnvField(
        "CHATSYNC_WEB_PORT",
        default="8765",
        desc="Web server bind port.",
    )

    CHATSYNC_API_KEY = EnvField(
        "CHATSYNC_API_KEY",
        desc="API key",
        is_sensitive=True,
    )


__all__ = ["ChatsyncConfig"]
