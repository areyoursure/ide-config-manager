from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class ConfigItem:
    name: str
    category: str
    source_ide: str
    relative_path: str
    absolute_path: Path
    is_directory: bool = False
    size: int = 0
    modified_time: datetime = field(default_factory=datetime.now)
    metadata: dict = field(default_factory=dict)