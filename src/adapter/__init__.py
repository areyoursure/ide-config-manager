from .base import ConfigSource
from .opencode import OpenCodeSource
from .cursor import CursorSource
from .claude import ClaudeSource
from .custom import CustomSource


def create_source(source_config: dict) -> ConfigSource | None:
    source_type = source_config.get("type", "")
    base_path = source_config.get("base_path", "")
    from pathlib import Path
    path = Path(base_path).expanduser()
    if not path.exists():
        return None

    if source_type == "opencode":
        return OpenCodeSource(path)
    elif source_type == "cursor":
        return CursorSource(path)
    elif source_type == "claude":
        return ClaudeSource(path)
    else:
        return CustomSource(source_config.get("id", source_config.get("name", "custom")), path)