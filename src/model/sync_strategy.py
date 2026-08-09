from enum import Enum


class SyncStrategy(Enum):
    OVERWRITE = "overwrite"
    SKIP = "skip"
    RENAME = "rename"

    def description(self) -> str:
        return {
            SyncStrategy.OVERWRITE: "覆盖",
            SyncStrategy.SKIP: "跳过",
            SyncStrategy.RENAME: "重命名",
        }[self]