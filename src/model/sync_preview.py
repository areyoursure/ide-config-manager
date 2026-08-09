from dataclasses import dataclass


@dataclass
class SyncPreview:
    item_name: str
    category: str
    source_ide: str
    target_ide: str
    source_content: str
    target_content: str
    diff: str
    action: str
    has_conflict: bool = False