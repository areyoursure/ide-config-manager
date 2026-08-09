from pathlib import Path
from .base import ConfigSource
from ..model.config_item import ConfigItem


class CustomSource(ConfigSource):
    def __init__(self, ide_name: str, base_path: Path):
        super().__init__(ide_name, base_path)

    def list_skills(self) -> list[ConfigItem]:
        return self._scan_dir(self.base_path / "skills", "skill")

    def list_rules(self) -> list[ConfigItem]:
        rules_dir = self.base_path / "rules"
        if not rules_dir.exists():
            return []
        items = []
        for entry in sorted(rules_dir.iterdir()):
            if entry.is_file():
                items.append(ConfigItem(
                    name=entry.stem,
                    category="rule",
                    source_ide=self.ide_name,
                    relative_path=str(entry.relative_to(self.base_path)),
                    absolute_path=entry,
                    is_directory=False,
                    size=entry.stat().st_size,
                ))
        return items

    def list_agents(self) -> list[ConfigItem]:
        return self._scan_dir(self.base_path / "agents", "agent")