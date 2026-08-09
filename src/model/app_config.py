from dataclasses import dataclass, field
from pathlib import Path
from .sync_strategy import SyncStrategy


@dataclass
class AppConfig:
    version: str = "1.0.0"
    sources: list = field(default_factory=list)
    default_target: str = "cursor"
    default_strategy: str = "overwrite"
    watch_enabled: bool = False
    auto_sync_enabled: bool = False
    window_geometry: str = ""

    @staticmethod
    def default_sources() -> list:
        home = Path.home()
        return [
            {
                "id": "opencode",
                "name": "opencode",
                "type": "opencode",
                "base_path": str(home / ".config" / "opencode"),
                "enabled": True,
                "categories": ["skill", "rule"],
            },
            {
                "id": "cursor",
                "name": "Cursor",
                "type": "cursor",
                "base_path": str(home / ".cursor"),
                "enabled": True,
                "categories": ["skill", "rule", "agent"],
            },
            {
                "id": "claude",
                "name": "Claude Code",
                "type": "claude",
                "base_path": str(home / ".claude"),
                "enabled": True,
                "categories": ["skill"],
            },
        ]

    @classmethod
    def load(cls, path: Path) -> "AppConfig":
        import json
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                cfg = cls()
                cfg.version = data.get("version", "1.0.0")
                cfg.sources = data.get("sources", cls.default_sources())
                cfg.default_target = data.get("default_target", "cursor")
                cfg.default_strategy = data.get("default_strategy", "overwrite")
                cfg.watch_enabled = data.get("watch_enabled", False)
                cfg.auto_sync_enabled = data.get("auto_sync_enabled", False)
                cfg.window_geometry = data.get("window_geometry", "")
                return cfg
            except Exception:
                pass
        cfg = cls()
        cfg.sources = cls.default_sources()
        return cfg

    def save(self, path: Path) -> None:
        import json
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "version": self.version,
            "sources": self.sources,
            "default_target": self.default_target,
            "default_strategy": self.default_strategy,
            "watch_enabled": self.watch_enabled,
            "auto_sync_enabled": self.auto_sync_enabled,
            "window_geometry": self.window_geometry,
        }
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def get_strategy(self) -> SyncStrategy:
        for s in SyncStrategy:
            if s.value == self.default_strategy:
                return s
        return SyncStrategy.OVERWRITE