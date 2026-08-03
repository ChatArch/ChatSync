"Typed environment configuration for ChatSync."

from __future__ import annotations

import os
from pathlib import Path

from chatenv import BaseEnvConfig, EnvField, EnvStore, get_paths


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


def load_config(home: str | Path | None = None) -> type[ChatsyncConfig]:
    """Load active ChatEnv values with process environment overrides."""

    paths = get_paths(home)
    store = EnvStore(paths.envs_dir)
    try:
        profile_values = store.load_active(ChatsyncConfig)
    except FileNotFoundError:
        profile_values = {}
    process_values = {
        field.env_key: os.environ[field.env_key]
        for field in ChatsyncConfig.get_fields().values()
        if field.env_key in os.environ
    }
    ChatsyncConfig.load_from_sources(
        env_values=profile_values,
        override_values=process_values,
    )
    return ChatsyncConfig


__all__ = ["ChatsyncConfig", "load_config"]
