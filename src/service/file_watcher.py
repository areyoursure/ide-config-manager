from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from PySide6.QtCore import QObject, Signal
from pathlib import Path


class FileWatcherService(QObject):
    file_changed = Signal(str, str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._observer: Observer | None = None
        self._sources: dict[str, Path] = {}
        self._debounce_timers: dict[str, int] = {}
        self._debounce_ms = 500

    def start(self, sources: dict[str, Path]) -> None:
        self.stop()
        self._sources = sources
        self._observer = Observer()
        for ide_name, base_path in sources.items():
            if base_path.exists():
                handler = _WatchHandler(self, ide_name)
                self._observer.schedule(handler, str(base_path), recursive=True)
        self._observer.start()

    def stop(self) -> None:
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=2)
            self._observer = None
        self._sources.clear()

    def _emit(self, ide_name: str, path: str) -> None:
        for name, base in self._sources.items():
            if name == ide_name:
                try:
                    rel = str(Path(path).relative_to(base))
                    parts = Path(rel).parts
                    category = "skill"
                    if parts and parts[0] in ("rules", "skills", "agents", "skills-cursor"):
                        cat_map = {"rules": "rule", "skills": "skill", "skills-cursor": "skill", "agents": "agent"}
                        category = cat_map.get(parts[0], "skill")
                    item_name = Path(rel).name if len(parts) <= 1 else parts[1] if len(parts) >= 2 else Path(rel).stem
                    self.file_changed.emit(ide_name, category, item_name)
                    break
                except ValueError:
                    pass


class _WatchHandler(FileSystemEventHandler):
    def __init__(self, service: FileWatcherService, ide_name: str):
        self._service = service
        self._ide_name = ide_name

    def on_modified(self, event):
        if not event.is_directory:
            self._service._emit(self._ide_name, event.src_path)

    def on_created(self, event):
        self._service._emit(self._ide_name, event.src_path)

    def on_deleted(self, event):
        self._service._emit(self._ide_name, event.src_path)