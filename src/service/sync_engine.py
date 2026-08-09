import difflib
from pathlib import Path
from ..model.sync_preview import SyncPreview
from ..model.sync_strategy import SyncStrategy
from ..model.config_item import ConfigItem
from ..adapter.base import ConfigSource


class SyncEngine:
    def preview_sync(
        self,
        source: ConfigSource,
        target: ConfigSource,
        items: list[ConfigItem],
    ) -> list[SyncPreview]:
        previews = []
        for item in items:
            source_content = source.read_content(item)
            try:
                target_items = self._find_items(target, item.category, item.name)
            except Exception:
                target_items = []

            if not target_items:
                previews.append(SyncPreview(
                    item_name=item.name,
                    category=item.category,
                    source_ide=source.ide_name,
                    target_ide=target.ide_name,
                    source_content=source_content,
                    target_content="",
                    diff="",
                    action="新建",
                    has_conflict=False,
                ))
                continue

            target_item = target_items[0]
            target_content = target.read_content(target_item)

            if source_content == target_content:
                previews.append(SyncPreview(
                    item_name=item.name,
                    category=item.category,
                    source_ide=source.ide_name,
                    target_ide=target.ide_name,
                    source_content=source_content,
                    target_content=target_content,
                    diff="",
                    action="跳过(内容相同)",
                    has_conflict=False,
                ))
                continue

            diff_lines = list(difflib.unified_diff(
                target_content.splitlines(keepends=True),
                source_content.splitlines(keepends=True),
                fromfile=f"{target.ide_name}/{item.name}",
                tofile=f"{source.ide_name}/{item.name}",
                lineterm="",
            ))
            previews.append(SyncPreview(
                item_name=item.name,
                category=item.category,
                source_ide=source.ide_name,
                target_ide=target.ide_name,
                source_content=source_content,
                target_content=target_content,
                diff="".join(diff_lines),
                action="覆盖",
                has_conflict=True,
            ))

        return previews

    def sync_batch(
        self,
        source: ConfigSource,
        target: ConfigSource,
        items: list[ConfigItem],
        strategy: SyncStrategy,
    ) -> tuple[int, int, int]:
        success = 0
        skipped = 0
        failed = 0
        for item in items:
            try:
                result = self.sync_item(source, target, item, strategy)
                if result == "success":
                    success += 1
                elif result == "skipped":
                    skipped += 1
                else:
                    failed += 1
            except Exception:
                failed += 1
        return success, skipped, failed

    def sync_item(
        self,
        source: ConfigSource,
        target: ConfigSource,
        item: ConfigItem,
        strategy: SyncStrategy,
    ) -> str:
        source_content = source.read_content(item)
        target_items = self._find_items(target, item.category, item.name)

        if not target_items:
            target_item = self._make_target_item(target, item)
            target.write_content(target_item, source_content)
            return "success"

        target_item = target_items[0]
        target_content = target.read_content(target_item)

        if source_content == target_content:
            return "skipped"

        if strategy == SyncStrategy.SKIP:
            return "skipped"

        if strategy == SyncStrategy.RENAME:
            backup_path = target_item.absolute_path.with_name(
                target_item.absolute_path.name + "_bak"
            )
            if backup_path.exists():
                import shutil
                if target_item.is_directory:
                    shutil.rmtree(backup_path)
                else:
                    backup_path.unlink()
            target_item.absolute_path.rename(backup_path)

        target.write_content(target_item, source_content)
        return "success"

    def _find_items(self, source: ConfigSource, category: str, name: str) -> list[ConfigItem]:
        if category == "skill":
            all_items = source.list_skills()
        elif category == "rule":
            all_items = source.list_rules()
        elif category == "agent":
            all_items = source.list_agents()
        else:
            return []
        return [i for i in all_items if i.name == name]

    def _make_target_item(self, target: ConfigSource, source_item: ConfigItem) -> ConfigItem:
        if source_item.category == "skill":
            target_path = target.base_path / "skills" / source_item.name
            return ConfigItem(
                name=source_item.name,
                category=source_item.category,
                source_ide=target.ide_name,
                relative_path=str(target_path.relative_to(target.base_path)),
                absolute_path=target_path,
                is_directory=True,
            )
        elif source_item.category == "rule":
            target_path = target.base_path / "rules" / (source_item.name + ".mdc")
            return ConfigItem(
                name=source_item.name,
                category=source_item.category,
                source_ide=target.ide_name,
                relative_path=str(target_path.relative_to(target.base_path)),
                absolute_path=target_path,
                is_directory=False,
            )
        else:
            target_path = target.base_path / "agents" / source_item.name
            return ConfigItem(
                name=source_item.name,
                category=source_item.category,
                source_ide=target.ide_name,
                relative_path=str(target_path.relative_to(target.base_path)),
                absolute_path=target_path,
                is_directory=True,
            )