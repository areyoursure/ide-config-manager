from pathlib import Path
from .base import ConfigSource
from ..model.config_item import ConfigItem


class CursorSource(ConfigSource):
    def __init__(self, base_path: Path):
        super().__init__("cursor", base_path)

    @property
    def _skills_dir(self) -> Path:
        return self.base_path / "skills"

    @property
    def _skills_cursor_dir(self) -> Path:
        return self.base_path / "skills-cursor"

    @property
    def _rules_dir(self) -> Path:
        return self.base_path / "rules"

    @property
    def _agents_dir(self) -> Path:
        return self.base_path / "agents"

    def list_skills(self) -> list[ConfigItem]:
        items = self._scan_dir(self._skills_dir, "skill")
        if self._skills_cursor_dir.exists():
            for entry in sorted(self._skills_cursor_dir.iterdir()):
                if entry.is_dir():
                    items.append(ConfigItem(
                        name=entry.name,
                        category="skill",
                        source_ide=self.ide_name,
                        relative_path=str(entry.relative_to(self.base_path)),
                        absolute_path=entry,
                        is_directory=True,
                        size=entry.stat().st_size,
                    ))
        return items

    def list_rules(self) -> list[ConfigItem]:
        if not self._rules_dir.exists():
            return []
        items = []
        for entry in sorted(self._rules_dir.iterdir()):
            if entry.is_file() and entry.suffix == ".mdc":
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
        return self._scan_dir(self._agents_dir, "agent")