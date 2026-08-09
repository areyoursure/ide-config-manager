from pathlib import Path
from .base import ConfigSource
from ..model.config_item import ConfigItem


class ClaudeSource(ConfigSource):
    def __init__(self, base_path: Path):
        super().__init__("claude", base_path)

    def list_skills(self) -> list[ConfigItem]:
        return self._scan_dir(self.base_path / "skills", "skill")

    def list_rules(self) -> list[ConfigItem]:
        return []

    def list_agents(self) -> list[ConfigItem]:
        return []