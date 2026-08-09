import json
from datetime import datetime
from pathlib import Path
from .base import ConfigSource
from ..model.config_item import ConfigItem


class OpenCodeSource(ConfigSource):
    def __init__(self, base_path: Path):
        super().__init__("opencode", base_path)

    @property
    def _json_path(self) -> Path:
        return self.base_path / "opencode.json"

    def list_skills(self) -> list[ConfigItem]:
        return self._scan_dir(self.base_path / "skills", "skill")

    def list_rules(self) -> list[ConfigItem]:
        data = self._load_json()
        if not data or "rules" not in data:
            return []
        rules = data["rules"]
        if not isinstance(rules, dict):
            return []
        items = []
        for name, content in rules.items():
            items.append(ConfigItem(
                name=name,
                category="rule",
                source_ide=self.ide_name,
                relative_path=f"opencode.json#rules.{name}",
                absolute_path=self._json_path,
                is_directory=False,
                size=len(str(content)),
                metadata={"json_key": name},
            ))
        return items

    def list_agents(self) -> list[ConfigItem]:
        agents_dir = self.base_path / "agents"
        if not agents_dir.exists():
            return []
        items = []
        for entry in sorted(agents_dir.iterdir()):
            if entry.is_file() and entry.suffix.lower() == ".md":
                items.append(ConfigItem(
                    name=entry.stem,
                    category="agent",
                    source_ide=self.ide_name,
                    relative_path=str(entry.relative_to(self.base_path)),
                    absolute_path=entry,
                    is_directory=False,
                    size=entry.stat().st_size,
                    modified_time=datetime.fromtimestamp(entry.stat().st_mtime),
                ))
        return items

    def read_content(self, item: ConfigItem) -> str:
        if item.category == "rule":
            data = self._load_json()
            if data and "rules" in data:
                key = item.metadata.get("json_key", item.name)
                return str(data["rules"].get(key, ""))
            return ""
        return super().read_content(item)

    def write_content(self, item: ConfigItem, content: str) -> None:
        if item.category == "rule":
            data = self._load_json() or {}
            if "rules" not in data:
                data["rules"] = {}
            key = item.metadata.get("json_key", item.name)
            data["rules"][key] = content
            raw = json.dumps(data, indent=2, ensure_ascii=False)
            self._json_path.write_text(raw, encoding="utf-8")
        else:
            super().write_content(item, content)

    def delete_item(self, item: ConfigItem) -> None:
        if item.category == "rule":
            data = self._load_json() or {}
            if "rules" in data:
                key = item.metadata.get("json_key", item.name)
                data["rules"].pop(key, None)
                raw = json.dumps(data, indent=2, ensure_ascii=False)
                self._json_path.write_text(raw, encoding="utf-8")
        else:
            super().delete_item(item)

    def _load_json(self) -> dict | None:
        if not self._json_path.exists():
            return None
        try:
            return json.loads(self._json_path.read_text(encoding="utf-8"))
        except Exception:
            return None