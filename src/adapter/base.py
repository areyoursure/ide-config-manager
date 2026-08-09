from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from ..model.config_item import ConfigItem


class ConfigSource(ABC):
    def __init__(self, ide_name: str, base_path: Path):
        self.ide_name = ide_name
        self.base_path = base_path

    @abstractmethod
    def list_skills(self) -> list[ConfigItem]:
        ...

    @abstractmethod
    def list_rules(self) -> list[ConfigItem]:
        ...

    @abstractmethod
    def list_agents(self) -> list[ConfigItem]:
        ...

    def read_content(self, item: ConfigItem) -> str:
        if item.is_directory:
            skill_md = item.absolute_path / "SKILL.md"
            if skill_md.exists():
                return self._read_file(skill_md)
            return ""
        return self._read_file(item.absolute_path)

    def write_content(self, item: ConfigItem, content: str) -> None:
        if item.is_directory:
            skill_md = item.absolute_path / "SKILL.md"
            item.absolute_path.mkdir(parents=True, exist_ok=True)
            skill_md.write_text(content, encoding="utf-8")
        else:
            item.absolute_path.parent.mkdir(parents=True, exist_ok=True)
            item.absolute_path.write_text(content, encoding="utf-8")

    def delete_item(self, item: ConfigItem) -> None:
        import shutil
        if item.absolute_path.exists():
            if item.is_directory:
                shutil.rmtree(item.absolute_path)
            else:
                item.absolute_path.unlink()

    def _read_file(self, path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            try:
                return path.read_text(encoding="latin-1")
            except Exception:
                return ""

    def _scan_dir(self, path: Path, category: str) -> list[ConfigItem]:
        if not path.exists() or not path.is_dir():
            return []
        items = []
        for entry in sorted(path.iterdir()):
            stat = entry.stat()
            items.append(ConfigItem(
                name=entry.name,
                category=category,
                source_ide=self.ide_name,
                relative_path=str(entry.relative_to(self.base_path)),
                absolute_path=entry,
                is_directory=entry.is_dir(),
                size=stat.st_size,
                modified_time=datetime.fromtimestamp(stat.st_mtime),
            ))
        return items