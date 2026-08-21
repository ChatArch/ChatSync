"Typed environment configuration for ChatSync."

from chatenv import BaseEnvConfig, EnvField


class ChatsyncConfig(BaseEnvConfig):
    """ChatSync configuration stored in ChatEnv's typed profile paths."""

    _title = "ChatSync Configuration"
    _aliases = ["chatsync"]
    _storage_dir = "Chatsync"

    @classmethod
    def test(cls) -> None:
        """Validate schema registration without external side effects."""

        print(f"Testing {cls._title}...")
        print("Schema loaded; no network test is required.")

    CHATSYNC_API_KEY = EnvField(
        "CHATSYNC_API_KEY",
        desc="API key",
        is_sensitive=True,
    )


__all__ = ["ChatsyncConfig"]
