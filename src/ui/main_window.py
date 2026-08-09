from PySide6.QtWidgets import (
    QMainWindow, QTreeView, QTableView, QPlainTextEdit, QTabWidget,
    QComboBox, QPushButton, QCheckBox, QStatusBar, QSplitter,
    QHeaderView, QMenu, QMessageBox, QVBoxLayout, QHBoxLayout,
    QWidget, QLabel, QGroupBox, QDialog, QLineEdit, QTextEdit, QFileDialog,
    QApplication, QStyleFactory, QScrollArea, QFrame, QProgressBar,
)
from PySide6.QtCore import (
    Qt, QAbstractTableModel, QModelIndex, Signal, QTimer,
    QSortFilterProxyModel, QThread,
)
from PySide6.QtGui import QStandardItemModel, QStandardItem, QAction, QFont, QColor
from pathlib import Path
import os, re, json, urllib.request, urllib.error

from ..model.app_config import AppConfig
from ..model.config_item import ConfigItem
from ..model.sync_preview import SyncPreview
from ..model.sync_strategy import SyncStrategy
from ..adapter import create_source
from ..adapter.base import ConfigSource
from ..service.sync_engine import SyncEngine
from ..service.file_watcher import FileWatcherService


CATEGORY_ICONS = {"skill": "📁", "rule": "📄", "agent": "🤖"}
CATEGORY_NAMES = {"skill": "Skills", "rule": "Rules", "agent": "Agents"}
CATEGORIES = ["skill", "rule", "agent"]

RULE_FORMAT_INFO = {
    "opencode": ("opencode Rule 格式", "规则存储在 opencode.json 的 rules 字段中（JSON 内嵌），编辑时需写回 JSON 文件。"),
    "cursor": ("Cursor Rule 格式", "规则以独立 .mdc 文件存储于 rules/ 目录，默认使用 Markdown 格式。"),
    "claude": ("Claude Rule 格式", "Claude Code 不直接支持 rules 目录，规则通过 CLAUDE.md 或项目配置生效。"),
    "default": ("自定义 Rule 格式", "默认按独立文件存储于 rules/ 目录。"),
}

RECOMMENDATIONS = {
    "skill": [
        ("代码审查", "全面的代码审核工具，从架构、规范、安全等维度审查代码质量"),
        ("单元测试生成", "自动生成单元测试、边界测试和集成测试用例"),
        ("数据库设计审查", "专业级数据库设计审查，检查表结构、索引、关系"),
        ("API设计", "设计 REST/API 接口，含请求响应和版本管理"),
        ("需求文档生成", "自动生成符合规范的专业需求文档(PRD)"),
        ("架构设计", "设计系统架构，含分层、模式和 PlantUML 图"),
        ("性能分析", "代码性能分析，识别瓶颈并提供优化方案"),
    ],
    "rule": [
        ("代码规范", "定义命名规范、缩进、行宽等编码风格"),
        ("安全审计", "SQL注入、XSS、硬编码密钥等安全检查"),
        ("ABP框架规范", "DDD分层、实体设计、仓储模式等ABP约束"),
        ("Git提交规范", "Conventional Commits 格式规范"),
        ("API设计规范", "RESTful 接口设计约定"),
    ],
    "agent": [
        ("代码审查Agent", "自动审查 PR 代码并生成审查报告"),
        ("文档生成Agent", "根据代码变更自动更新文档"),
        ("测试Agent", "自动运行测试并分析失败原因"),
    ],
}

IDE_GITHUB_RECS = {
    "opencode": [
        ("https://github.com/anomalyco/opencode", "opencode 官方仓库，含内置 skills 和文档"),
        ("https://github.com/anthropics/skills", "Anthropic 官方 skills 集合（Claude 兼容）"),
        ("https://github.com/continuedev/continue", "Continue 开源 IDE 插件，含丰富的 rules 示例"),
    ],
    "cursor": [
        ("https://github.com/getcursor/cursor", "Cursor 官方仓库"),
        ("https://github.com/anthropics/courses", "Anthropic 官方 skill 开发教程"),
        ("https://github.com/pontusab/cursor.directory", "Cursor Rules 社区目录"),
    ],
    "claude": [
        ("https://github.com/anthropics/claude-code", "Claude Code 官方仓库"),
        ("https://github.com/anthropics/skills", "Anthropic 官方 skills 集合"),
        ("https://github.com/anthropics/courses", "Anthropic 官方 skill 开发教程"),
    ],
    "default": [
        ("https://github.com/anthropics/skills", "Anthropic 官方 skills 集合"),
        ("https://github.com/continuedev/continue", "Continue 开源 IDE 插件"),
    ],
}


SKILL_CATEGORIES = {
    "API设计": ["API", "api", "接口", "interface", "REST"],
    "原型设计": ["原型", "prototype", "线框图", "wireframe", "交互"],
    "AI辅助": ["follow-builders", "skill-creator", "archify", "canvas"],
    "需求文档": ["需求", "requirement", "PRD", "prd", "文档生成", "document"],
    "代码审查": ["审查", "review", "审核", "audit", "反模式", "anti-pattern", "检测", "detector"],
    "测试相关": ["测试", "test", "单元测试", "unit-test", "验收", "acceptance"],
    "架构设计": ["架构", "architecture", "详细设计", "detailed-design", "概要设计"],
    "数据库": ["数据库", "database", "DB", "db"],
    "性能优化": ["性能", "performance", "优化", "optimization"],
    "安全": ["安全", "security", "hardening", "加固"],
    "部署运维": ["部署", "deployment", "运维", "operations", "SOP", "CI/CD", "ci-cd", "自动化"],
    "开发流程": ["开发", "develop", "重构", "refactor", "提交", "commit", "git", "迭代", "iteration", "sprint", "站会", "standup", "日报", "daily"],
    "日志系统": ["日志", "log", "logging"],
    "缓存": ["缓存", "cache", "caching"],
    "事件驱动": ["事件", "event", "event-driven"],
    "后台任务": ["后台", "background", "worker", "定时", "schedule"],
    "协议通信": ["PLC", "plc", "协议", "protocol", "通信", "command"],
    "业务方案": ["方案", "solution", "业务", "business", "仓储", "warehouse", "WMS", "wms", "家具", "furniture"],
    "用户手册": ["用户手册", "user-manual", "使用手册", "操作手册"],
    "头脑风暴": ["头脑风暴", "brainstorm", "决策", "decision"],
    "竞品分析": ["竞品", "competitive", "竞争", "分析"],
    "Bug分析": ["Bug", "bug", "故障", "troubleshoot", "问题排查", "根因"],
    "依赖管理": ["依赖", "dependency", "NuGet", "nuget", "包管理"],
    "团队协作": ["团队", "team", "协作", "周总结", "周报", "weekly"],
    "其他": [],
}

def _classify_item(name: str, description: str) -> str:
    text = (name + " " + description).lower()
    for cat, keywords in SKILL_CATEGORIES.items():
        if cat == "其他":
            continue
        for kw in keywords:
            if kw.lower() in text:
                return cat
    return "其他"


def _parse_frontmatter(content: str) -> dict:
    """解析 YAML frontmatter（--- 包裹的头部），返回字段字典。"""
    result: dict = {}
    if not content.startswith("---"):
        return result
    lines = content.split("\n")
    if len(lines) < 2:
        return result
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return result
    for line in lines[1:end]:
        if ":" in line:
            key, _, val = line.partition(":")
            result[key.strip()] = val.strip()
    return result


def _extract_agent_usage(content: str, agent_name: str = "") -> str:
    """从 agent 文件提取使用介绍：frontmatter 的 description/mode + 触发方式。"""
    fm = _parse_frontmatter(content)
    parts = []
    desc = fm.get("description", "")
    if desc:
        parts.append(f"用途: {_translate(desc)}")
    mode = fm.get("mode", "")
    if mode:
        parts.append(f"模式: {mode}")
    if agent_name:
        parts.append(f"手动触发: 在 opencode 中输入 @{agent_name} 即可调用")
    trigger = ""
    low = desc.lower()
    if "use when" in low:
        idx = low.index("use when")
        trigger = desc[idx + len("use when"):].strip()
        trigger = re.sub(r"^user asks for\s*", "", trigger, flags=re.IGNORECASE)
    if trigger:
        parts.append(f"自动触发: 当用户请求 {_translate(trigger)} 时，主 agent 会自动调用")
    return "\n".join(parts)


_translator = None


def _translate(text: str) -> str:
    """使用 DeepSeek 将英文翻译为中文；不可用时返回原文。"""
    global _translator
    if _translator is None:
        from ..service.translator import Translator
        _translator = Translator()
    return _translator.translate(text)


def _extract_description(source: ConfigSource, item: ConfigItem) -> str:
    try:
        content = source.read_content(item)
        for line in content.split("\n"):
            stripped = line.strip()
            if stripped.startswith("# ") and len(stripped) > 2:
                return stripped[2:].strip()
            if stripped.startswith("## ") and len(stripped) > 3:
                return stripped[3:].strip()
            if stripped.startswith("description:") and len(stripped) > 12:
                return stripped[12:].strip().strip('"').strip("'")
    except Exception:
        pass
    return ""


def _score_quality(content: str) -> tuple[int, str, list[str]]:
    if not content or len(content) < 30:
        return 0, "⭐", ["内容过短（<30字符）"]
    score = 0
    details = []
    clen = len(content)
    if clen >= 200:
        score += 10; details.append(f"内容长度 {clen}字符 ≥200 (+10)")
    if clen >= 500:
        score += 10; details.append(f"内容长度 {clen}字符 ≥500 (+10)")
    if clen >= 1000:
        score += 10; details.append(f"内容长度 {clen}字符 ≥1000 (+10)")
    if clen >= 3000:
        score += 10; details.append(f"内容长度 {clen}字符 ≥3000 (+10)")
    if clen < 200:
        details.append(f"内容长度 {clen}字符 <200 (未加分)")
    if re.search(r'^#\s+', content, re.MULTILINE):
        score += 15; details.append("含一级标题 # (+15)")
    else:
        details.append("缺少一级标题 # (未加分)")
    if re.search(r'^##\s+', content, re.MULTILINE):
        score += 10; details.append("含二级标题 ## (+10)")
    if re.search(r'^###\s+', content, re.MULTILINE):
        score += 5; details.append("含三级标题 ### (+5)")
    if re.search(r'```', content):
        score += 10; details.append("含代码块 (+10)")
    if re.search(r'^\s*[-*+]\s', content, re.MULTILINE):
        score += 5; details.append("含无序列表 (+5)")
    if re.search(r'^\s*\d+\.\s', content, re.MULTILINE):
        score += 5; details.append("含有序列表 (+5)")
    if re.search(r'(示例|example|用法|usage)', content, re.IGNORECASE):
        score += 5; details.append("含示例/用法 (+5)")
    if re.search(r'(前置条件|precondition|触发|trigger)', content, re.IGNORECASE):
        score += 5; details.append("含前置条件/触发 (+5)")
    score = min(score, 100)
    if score >= 80:
        stars = "⭐⭐⭐⭐⭐"
    elif score >= 60:
        stars = "⭐⭐⭐⭐"
    elif score >= 40:
        stars = "⭐⭐⭐"
    elif score >= 20:
        stars = "⭐⭐"
    else:
        stars = "⭐"
    details.insert(0, f"总分: {score}/100 {stars}")
    return score, stars, details


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IDE Config Manager")
        self.setMinimumSize(1200, 700)
        self.resize(1340, 760)

        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        self._config_path = appdata / "ide-config-manager" / "config.json"
        self._config = AppConfig.load(self._config_path)

        self._sources: dict[str, ConfigSource] = {}
        self._current_items: list[ConfigItem] = []
        self._current_category = "skill"
        self._current_source_id = ""
        self._target_ide: str = self._config.default_target

        self._sync_engine = SyncEngine()
        self._watcher = FileWatcherService(self)
        self._watcher.file_changed.connect(self._on_file_changed)

        self._setup_ui()
        self._load_sources()
        self._apply_geometry()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)

        self._setup_left_panel(splitter)
        self._setup_center_panel(splitter)
        self._setup_right_panel(splitter)

        splitter.setSizes([260, 740, 280])

        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)
        self._update_status()

    def _setup_left_panel(self, parent):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        label = QLabel("IDE 配置源")
        label.setStyleSheet("font-size:11px;color:#888;font-weight:bold;padding:2px 6px;")
        layout.addWidget(label)

        self._tree = QTreeView()
        self._tree.setHeaderHidden(True)
        self._tree.setIndentation(16)
        self._tree.setEditTriggers(QTreeView.NoEditTriggers)
        self._tree_model = QStandardItemModel()
        self._tree.setModel(self._tree_model)
        self._tree.clicked.connect(self._on_tree_clicked)
        self._tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self._tree.customContextMenuRequested.connect(self._on_tree_context_menu)
        layout.addWidget(self._tree, stretch=3)

        summary_widget = QWidget()
        summary_widget.setStyleSheet("QWidget{background:#e3f2fd;border:1px solid #bbdefb;border-radius:4px;}")
        summary_layout = QVBoxLayout(summary_widget)
        summary_layout.setContentsMargins(4, 4, 4, 4)
        summary_layout.setSpacing(2)
        summary_title = QLabel("IDE 概要")
        summary_title.setStyleSheet("font-size:11px;color:#1565c0;font-weight:bold;padding:2px 4px;border:none;background:transparent;")
        summary_layout.addWidget(summary_title)
        self._ide_summary_label = QLabel("请点击左侧 IDE 源")
        self._ide_summary_label.setWordWrap(True)
        self._ide_summary_label.setStyleSheet("font-size:12px;color:#333;padding:4px;line-height:1.7;border:none;background:transparent;")
        summary_layout.addWidget(self._ide_summary_label, stretch=1)
        layout.addWidget(summary_widget, stretch=1)

        compare_btn = QPushButton("📊 比较 IDE 差异")
        compare_btn.clicked.connect(self._on_compare_ides)
        compare_btn.setStyleSheet("font-size:11px;padding:4px;")
        layout.addWidget(compare_btn)

        import_btn = QPushButton("📥 导入 Skill/Rule")
        import_btn.clicked.connect(self._on_import_item)
        import_btn.setStyleSheet("font-size:11px;padding:4px;")
        layout.addWidget(import_btn)

        add_btn = QPushButton("+ 添加源")
        add_btn.clicked.connect(self._on_add_source)
        layout.addWidget(add_btn)

        parent.addWidget(container)

    def _setup_center_panel(self, parent):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        search_bar = QHBoxLayout()
        search_bar.setContentsMargins(6, 4, 6, 4)
        search_label = QLabel("🔍")
        search_bar.addWidget(search_label)
        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("搜索名称或描述...")
        self._search_edit.textChanged.connect(self._on_search_changed)
        search_bar.addWidget(self._search_edit)
        layout.addLayout(search_bar)

        self._tab_widget = QTabWidget()
        self._tab_widget.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(self._tab_widget)

        for cat in CATEGORIES:
            tab = QWidget()
            tab_layout = QVBoxLayout(tab)
            tab_layout.setContentsMargins(0, 0, 0, 0)
            tab_layout.setSpacing(0)

            table = QTableView()
            table.setSelectionBehavior(QTableView.SelectRows)
            table.setSelectionMode(QTableView.ExtendedSelection)
            table.horizontalHeader().setStretchLastSection(True)
            table.verticalHeader().setVisible(False)
            table.setShowGrid(False)
            table.setAlternatingRowColors(True)
            table.setSortingEnabled(True)
            table.setContextMenuPolicy(Qt.CustomContextMenu)
            table.clicked.connect(self._on_item_clicked)
            table.doubleClicked.connect(self._on_item_double_clicked)

            tab_layout.addWidget(table)
            self._tab_widget.addTab(tab, CATEGORY_NAMES[cat])

        self._preview = QPlainTextEdit()
        self._preview.setReadOnly(True)
        self._preview.setFont(QFont("Consolas", 10))
        self._preview.setPlaceholderText("选择一个配置项以预览内容")
        layout.addWidget(self._preview)

        parent.addWidget(container)

    def _setup_right_panel(self, parent):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        fmt_group = QGroupBox("Rule 格式说明")
        fmt_layout = QVBoxLayout(fmt_group)
        self._rule_fmt_label = QLabel("")
        self._rule_fmt_label.setWordWrap(True)
        self._rule_fmt_label.setStyleSheet("font-size:11px;color:#666;background:#f5f7fa;padding:6px;border-radius:4px;")
        fmt_layout.addWidget(self._rule_fmt_label)
        layout.addWidget(fmt_group)

        sync_group = QGroupBox("同步操作")
        sync_layout = QVBoxLayout(sync_group)
        sync_layout.addWidget(QLabel("目标 IDE"))
        self._target_combo = QComboBox()
        self._target_combo.currentTextChanged.connect(self._on_target_changed)
        sync_layout.addWidget(self._target_combo)
        sync_layout.addWidget(QLabel("同步策略"))
        self._strategy_combo = QComboBox()
        self._strategy_combo.addItems(["覆盖", "跳过", "重命名"])
        idx = self._strategy_combo.findText(self._config.get_strategy().description())
        self._strategy_combo.setCurrentIndex(idx if idx >= 0 else 0)
        sync_layout.addWidget(self._strategy_combo)
        self._selected_label = QLabel("未选中任何项")
        self._selected_label.setStyleSheet("color:#888;font-size:11px;")
        sync_layout.addWidget(self._selected_label)
        preview_btn = QPushButton("🔍 同步预览")
        preview_btn.clicked.connect(self._on_sync_preview)
        sync_layout.addWidget(preview_btn)
        sync_btn = QPushButton("▶ 开始同步")
        sync_btn.clicked.connect(self._on_sync_execute)
        sync_layout.addWidget(sync_btn)
        layout.addWidget(sync_group)

        rule_group = QGroupBox("规则管理")
        rule_layout = QVBoxLayout(rule_group)
        new_btn = QPushButton("+ 新建 Rule")
        new_btn.clicked.connect(self._on_new_rule)
        rule_layout.addWidget(new_btn)
        edit_btn = QPushButton("✎ 编辑选中")
        edit_btn.clicked.connect(self._on_edit_rule)
        rule_layout.addWidget(edit_btn)
        layout.addWidget(rule_group)

        watch_group = QGroupBox("监控设置")
        watch_layout = QVBoxLayout(watch_group)
        self._watch_cb = QCheckBox("启用文件监控")
        self._watch_cb.toggled.connect(self._on_watch_toggled)
        watch_layout.addWidget(self._watch_cb)
        self._auto_sync_cb = QCheckBox("自动同步到目标")
        self._auto_sync_cb.setChecked(self._config.auto_sync_enabled)
        self._auto_sync_cb.toggled.connect(self._on_auto_sync_toggled)
        watch_layout.addWidget(self._auto_sync_cb)
        layout.addWidget(watch_group)

        rec_group = QGroupBox("推荐资源")
        rec_layout = QVBoxLayout(rec_group)
        self._rec_label = QLabel("")
        self._rec_label.setWordWrap(True)
        self._rec_label.setStyleSheet("font-size:11px;color:#555;line-height:1.6;")
        rec_layout.addWidget(self._rec_label)
        layout.addWidget(rec_group)

        gh_group = QGroupBox("GitHub 推荐")
        gh_layout = QVBoxLayout(gh_group)
        self._gh_label = QLabel("")
        self._gh_label.setWordWrap(True)
        self._gh_label.setOpenExternalLinks(True)
        self._gh_label.setStyleSheet("font-size:11px;color:#555;line-height:1.6;")
        self._gh_label.linkActivated.connect(self._on_gh_link_clicked)
        gh_layout.addWidget(self._gh_label)
        layout.addWidget(gh_group)

        layout.addStretch()
        scroll.setWidget(container)
        parent.addWidget(scroll)

    def _load_sources(self):
        self._tree_model.clear()
        self._sources.clear()
        self._target_combo.clear()

        for src_config in self._config.sources:
            if not src_config.get("enabled", True):
                continue
            source = create_source(src_config)
            if source is None:
                continue
            self._sources[src_config["id"]] = source
            self._target_combo.addItem(src_config["name"], src_config["id"])

            root = QStandardItem(f"🏠 {src_config['name']}")
            root.setData(src_config["id"], Qt.UserRole)
            root.setEditable(False)
            self._tree_model.appendRow(root)

            for cat in src_config.get("categories", CATEGORIES):
                icon = CATEGORY_ICONS.get(cat, "📁")
                child = QStandardItem(f"  {icon} {cat}")
                child.setData(f"{src_config['id']}/{cat}", Qt.UserRole)
                child.setEditable(False)
                root.appendRow(child)

        if self._target_combo.count() == 0:
            self._target_combo.addItem("(无可用目标)")

        idx = self._target_combo.findData(self._config.default_target)
        if idx >= 0:
            self._target_combo.setCurrentIndex(idx)

        self._tree.expandAll()

    def _on_tree_clicked(self, index):
        data = index.data(Qt.UserRole)
        if not data or "/" in data:
            return
        ide_id = data
        source = self._sources.get(ide_id)
        if not source:
            return
        self._current_source_id = ide_id
        self._update_ide_summary(ide_id, source)
        self._refresh_items(source)
        self._update_rule_fmt(ide_id)
        self._update_github_recs(ide_id)

    def _on_tab_changed(self, index):
        self._current_category = CATEGORIES[index]
        self._update_recommendations()
        if self._current_source_id:
            source = self._sources.get(self._current_source_id)
            if source:
                self._refresh_items(source)
                self._update_rule_fmt(self._current_source_id)
        elif self._sources:
            source = next(iter(self._sources.values()))
            first_id = next(iter(self._sources.keys()))
            self._current_source_id = first_id
            self._refresh_items(source)
            self._update_rule_fmt(first_id)

    def _update_rule_fmt(self, ide_id: str):
        info = RULE_FORMAT_INFO.get(ide_id, RULE_FORMAT_INFO["default"])
        self._rule_fmt_label.setText(f"<b>{info[0]}</b><br>{info[1]}")

    def _update_recommendations(self):
        if not hasattr(self, '_rec_label'):
            return
        recs = RECOMMENDATIONS.get(self._current_category, [])
        if not recs:
            self._rec_label.setText("")
            return
        lines = ["<b>推荐的线上资源:</b><br>"]
        for name, desc in recs:
            lines.append(f"• <b>{name}</b> — {desc}<br>")
        self._rec_label.setText("".join(lines))

    def _update_github_recs(self, ide_id: str):
        if not hasattr(self, '_gh_label'):
            return
        recs = IDE_GITHUB_RECS.get(ide_id, IDE_GITHUB_RECS["default"])
        lines = [f"<b>{ide_id} GitHub 推荐:</b><br>"]
        for url, desc in recs:
            lines.append(f'• <a href="{url}">{url.split("/")[-1]}</a> — {desc}<br>')
        self._gh_label.setText("".join(lines))

    def _update_ide_summary(self, ide_id: str, source: ConfigSource):
        if not hasattr(self, '_ide_summary_label'):
            return
        skills = source.list_skills()
        rules = source.list_rules()
        agents = source.list_agents()

        def _category_stats(items: list[ConfigItem]) -> dict[str, int]:
            stats: dict[str, int] = {}
            for item in items:
                cat = _classify_item(item.name, "")
                stats[cat] = stats.get(cat, 0) + 1
            return dict(sorted(stats.items(), key=lambda x: -x[1]))

        skill_stats = _category_stats(skills)
        agent_stats = _category_stats(agents)

        lines = [f"<b>{source.ide_name}</b> | {source.base_path}<br>"]
        lines.append(f"📁 Skills: <b>{len(skills)}</b> 个<br>")
        for cat, cnt in skill_stats.items():
            lines.append(f"  ├ {cat}: {cnt}<br>")
        if agents:
            lines.append(f"🤖 Agents: <b>{len(agents)}</b> 个<br>")
            for cat, cnt in agent_stats.items():
                lines.append(f"  ├ {cat}: {cnt}<br>")
        if rules:
            lines.append(f"📄 Rules: <b>{len(rules)}</b> 个<br>")
        self._ide_summary_label.setText("".join(lines))

    def _on_gh_link_clicked(self, url: str):
        os.startfile(url)

    def _on_search_changed(self, text: str):
        table = self._current_table
        if not table:
            return
        proxy = table.model()
        if isinstance(proxy, QSortFilterProxyModel):
            proxy.setFilterFixedString(text)

    def _refresh_items(self, source: ConfigSource):
        cat = self._current_category
        if cat == "skill":
            items = source.list_skills()
        elif cat == "rule":
            items = source.list_rules()
        elif cat == "agent":
            items = source.list_agents()
        else:
            items = []
        self._current_items = items
        self._update_table()

    @property
    def _current_table(self) -> QTableView:
        return self._tab_widget.currentWidget().findChild(QTableView)

    def _update_table(self):
        table = self._current_table
        source = self._sources.get(self._current_source_id)
        base_model = _ItemTableModel(self._current_items, source)

        proxy = QSortFilterProxyModel()
        proxy.setSourceModel(base_model)
        proxy.setFilterKeyColumn(-1)
        proxy.setFilterCaseSensitivity(Qt.CaseInsensitive)
        table.setModel(proxy)
        table.setSortingEnabled(True)

        if base_model.rowCount() > 0:
            table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)

        if self._search_edit.text():
            proxy.setFilterFixedString(self._search_edit.text())

    def _on_item_clicked(self, index):
        proxy = self._current_table.model()
        if isinstance(proxy, QSortFilterProxyModel):
            source_idx = proxy.mapToSource(index)
            row = source_idx.row()
        else:
            row = index.row()
        if row < len(self._current_items):
            item = self._current_items[row]
            self._preview_content(item)
            self._update_selected_count()

    def _on_item_double_clicked(self, index):
        proxy = self._current_table.model()
        if isinstance(proxy, QSortFilterProxyModel):
            source_idx = proxy.mapToSource(index)
            row = source_idx.row()
        else:
            row = index.row()
        if row < len(self._current_items):
            item = self._current_items[row]
            os.startfile(str(item.absolute_path.parent if item.is_directory else item.absolute_path))

    def _preview_content(self, item: ConfigItem):
        source = self._sources.get(item.source_ide)
        if not source:
            return
        try:
            content = source.read_content(item)
            score, stars, details = _score_quality(content)
            desc = _extract_description(source, item)

            header = f"=== {item.name} ({item.category}) ===\n"
            header += f"来源: {item.source_ide}  |  路径: {item.relative_path}\n"
            header += f"评分: {score}/100 {stars}\n"

            header += "\n--- 评分明细 ---\n"
            for d in details:
                header += f"  {d}\n"

            if desc:
                header += f"\n--- 描述 ---\n  {desc}\n"

            if item.category == "agent":
                usage = _extract_agent_usage(content, item.name)
                if usage:
                    header += "\n--- 使用介绍 ---\n"
                    for line in usage.split("\n"):
                        header += f"  {line}\n"

            usage_lines = []
            for line in content.split("\n"):
                s = line.strip()
                if s.startswith("## ") and ("使用" in s or "用法" in s or "Usage" in s or "触发" in s or "Trigger" in s or "执行" in s or "Execute" in s):
                    usage_lines.append(s)
                elif s.startswith("## ") and usage_lines:
                    break
                elif usage_lines:
                    usage_lines.append(s)
            if usage_lines:
                header += "\n--- 使用说明 ---\n"
                header += "\n".join(usage_lines[:15]) + "\n"

            header += "\n" + "=" * 50 + "\n\n"

            if len(content) > 100 * 1024:
                content = content[:100 * 1024] + "\n\n... (内容已截断，双击打开完整文件)"
            self._preview.setPlainText(header + content)
        except Exception as e:
            self._preview.setPlainText(f"读取失败: {e}")

    def _selected_items(self) -> list[ConfigItem]:
        table = self._current_table
        if not table or not table.selectionModel():
            return []
        rows = set()
        proxy = table.model()
        for idx in table.selectionModel().selectedRows():
            if isinstance(proxy, QSortFilterProxyModel):
                source_idx = proxy.mapToSource(idx)
                rows.add(source_idx.row())
            else:
                rows.add(idx.row())
        return [self._current_items[r] for r in sorted(rows) if r < len(self._current_items)]

    def _update_selected_count(self):
        count = len(self._selected_items())
        if count > 0:
            self._selected_label.setText(f"◉ 已选中 {count} 项")
            self._selected_label.setStyleSheet("color:#1565c0;font-size:11px;font-weight:500;")
        else:
            self._selected_label.setText("未选中任何项")
            self._selected_label.setStyleSheet("color:#888;font-size:11px;")

    def _on_target_changed(self, text):
        data = self._target_combo.currentData()
        if data:
            self._target_ide = data

    def _on_compare_ides(self):
        if len(self._sources) < 2:
            QMessageBox.warning(self, "提示", "至少需要 2 个 IDE 源才能比较")
            return
        dlg = CompareDialog(self, self._sources, self._sync_engine)
        dlg.exec()

    def _on_import_item(self):
        source = self._get_active_source()
        if not source:
            QMessageBox.warning(self, "提示", "请先在左侧选择一个 IDE 源")
            return
        dlg = ImportDialog(self, source, self._current_category)
        if dlg.exec() == QDialog.Accepted:
            self._refresh_items(source)
            self._statusbar.showMessage("导入成功")

    def _on_sync_preview(self):
        items = self._selected_items()
        if not items:
            QMessageBox.warning(self, "提示", "请先选择要同步的配置项")
            return
        source = self._sources.get(items[0].source_ide)
        target = self._sources.get(self._target_ide)
        if not source or not target:
            QMessageBox.warning(self, "提示", "请确保源和目标 IDE 都已加载")
            return
        if source.ide_name == target.ide_name:
            QMessageBox.warning(self, "提示", "源和目标不能相同")
            return
        previews = self._sync_engine.preview_sync(source, target, items)
        dlg = SyncPreviewDialog(self, previews, source.ide_name, target.ide_name)
        if dlg.exec() == QDialog.Accepted:
            strategy = self._current_strategy()
            success, skipped, failed = self._sync_engine.sync_batch(source, target, items, strategy)
            self._statusbar.showMessage(f"同步完成: 成功 {success}, 跳过 {skipped}, 失败 {failed}")
            self._refresh_items(source)

    def _on_sync_execute(self):
        items = self._selected_items()
        if not items:
            QMessageBox.warning(self, "提示", "请先选择要同步的配置项")
            return
        source = self._sources.get(items[0].source_ide)
        target = self._sources.get(self._target_ide)
        if not source or not target:
            return
        if source.ide_name == target.ide_name:
            QMessageBox.warning(self, "提示", "源和目标不能相同")
            return
        reply = QMessageBox.question(
            self, "确认同步",
            f"将 {len(items)} 项从 {source.ide_name} 同步到 {target.ide_name}？\n建议先使用'同步预览'查看差异。",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        strategy = self._current_strategy()
        success, skipped, failed = self._sync_engine.sync_batch(source, target, items, strategy)
        self._statusbar.showMessage(f"同步完成: 成功 {success}, 跳过 {skipped}, 失败 {failed}")
        self._refresh_items(source)

    def _current_strategy(self) -> SyncStrategy:
        text = self._strategy_combo.currentText()
        for s in SyncStrategy:
            if s.description() == text:
                return s
        return SyncStrategy.OVERWRITE

    def _on_new_rule(self):
        source = self._get_active_source()
        if not source:
            QMessageBox.warning(self, "提示", "请先在左侧选择一个 IDE 源")
            return
        dlg = RuleEditorDialog(self, source, None)
        if dlg.exec() == QDialog.Accepted:
            name, content = dlg.result()
            self._save_rule(source, name, content)
            self._refresh_items(source)
            self._statusbar.showMessage(f"规则已保存: {name}")

    def _on_edit_rule(self):
        items = self._selected_items()
        if not items or items[0].category != "rule":
            QMessageBox.warning(self, "提示", "请选择一个 Rule 进行编辑")
            return
        source = self._sources.get(items[0].source_ide)
        if not source:
            return
        item = items[0]
        content = source.read_content(item)
        dlg = RuleEditorDialog(self, source, item)
        if dlg.exec() == QDialog.Accepted:
            name, new_content = dlg.result()
            self._save_rule(source, name, new_content)
            self._refresh_items(source)
            self._statusbar.showMessage(f"规则已更新: {name}")

    def _save_rule(self, source: ConfigSource, name: str, content: str):
        from ..adapter.opencode import OpenCodeSource
        from ..model.config_item import ConfigItem
        if isinstance(source, OpenCodeSource):
            item = ConfigItem(
                name=name, category="rule", source_ide=source.ide_name,
                relative_path=f"opencode.json#rules.{name}",
                absolute_path=source._json_path,
                metadata={"json_key": name},
            )
        else:
            item = ConfigItem(
                name=name, category="rule", source_ide=source.ide_name,
                relative_path=f"rules/{name}.mdc",
                absolute_path=source.base_path / "rules" / f"{name}.mdc",
            )
        source.write_content(item, content)

    def _get_active_source(self) -> ConfigSource | None:
        if self._current_items:
            return self._sources.get(self._current_items[0].source_ide)
        if self._sources:
            return next(iter(self._sources.values()))
        return None

    def _on_add_source(self):
        dlg = AddSourceDialog(self)
        if dlg.exec() == QDialog.Accepted:
            name, path_str = dlg.result()
            src_id = name.lower().replace(" ", "-")
            self._config.sources.append({
                "id": src_id, "name": name, "type": "custom",
                "base_path": path_str, "enabled": True,
                "categories": ["skill", "rule", "agent"],
            })
            self._config.save(self._config_path)
            self._load_sources()
            self._statusbar.showMessage(f"已添加 IDE 源: {name}")

    def _on_tree_context_menu(self, pos):
        index = self._tree.indexAt(pos)
        if not index.isValid():
            return
        data = index.data(Qt.UserRole)
        if not data or "/" in data:
            return
        menu = QMenu(self)
        remove_action = menu.addAction("移除源")
        open_action = menu.addAction("打开目录")
        action = menu.exec(self._tree.viewport().mapToGlobal(pos))
        if action == remove_action:
            self._config.sources = [s for s in self._config.sources if s["id"] != data]
            self._config.save(self._config_path)
            self._load_sources()
        elif action == open_action:
            source = self._sources.get(data)
            if source:
                os.startfile(str(source.base_path))

    def _on_watch_toggled(self, checked):
        self._config.watch_enabled = checked
        self._config.save(self._config_path)
        if checked:
            watch_sources = {sid: s.base_path for sid, s in self._sources.items()}
            self._watcher.start(watch_sources)
            self._statusbar.showMessage("监控: 运行中")
        else:
            self._watcher.stop()
            self._statusbar.showMessage("监控: 关闭")

    def _on_auto_sync_toggled(self, checked):
        self._config.auto_sync_enabled = checked
        self._config.save(self._config_path)

    def _on_file_changed(self, ide_name: str, category: str, item_name: str):
        self._statusbar.showMessage(f"检测到变更: [{ide_name}] {category}/{item_name}")
        if self._config.auto_sync_enabled and self._config.watch_enabled:
            source = self._sources.get(ide_name)
            target = self._sources.get(self._target_ide)
            if source and target and source.ide_name != target.ide_name:
                items = self._find_items_by_name(source, category, item_name)
                if items:
                    self._sync_engine.sync_batch(source, target, items, SyncStrategy.OVERWRITE)
                    self._statusbar.showMessage(f"已自动同步: {item_name} → {target.ide_name}")

    def _find_items_by_name(self, source: ConfigSource, category: str, name: str) -> list[ConfigItem]:
        if category == "skill":
            all_items = source.list_skills()
        elif category == "rule":
            all_items = source.list_rules()
        elif category == "agent":
            all_items = source.list_agents()
        else:
            return []
        return [i for i in all_items if i.name == name]

    def _update_status(self):
        parts = ["● 就绪"]
        for sid, s in self._sources.items():
            skills = len(s.list_skills())
            if skills > 0:
                parts.append(f"{sid}: {skills} Skills")
        self._statusbar.showMessage(" | ".join(parts))

    def _apply_geometry(self):
        if self._config.window_geometry:
            try:
                parts = [int(x) for x in self._config.window_geometry.split(",")]
                if len(parts) == 4:
                    self.setGeometry(parts[0], parts[1], parts[2], parts[3])
            except Exception:
                pass

    def closeEvent(self, event):
        self._config.window_geometry = f"{self.x()},{self.y()},{self.width()},{self.height()}"
        self._watcher.stop()
        self._config.save(self._config_path)
        super().closeEvent(event)


class _ItemTableModel(QAbstractTableModel):
    def __init__(self, items: list[ConfigItem], source: ConfigSource | None = None, parent=None):
        super().__init__(parent)
        self._items = items
        self._source = source
        self._descriptions: dict[int, str] = {}
        self._scores: dict[int, tuple[int, str, list[str]]] = {}

    def rowCount(self, parent=QModelIndex()):
        return len(self._items)

    def columnCount(self, parent=QModelIndex()):
        return 5

    def _get_description(self, row: int) -> str:
        if row not in self._descriptions:
            if self._source and row < len(self._items):
                self._descriptions[row] = _extract_description(self._source, self._items[row])
            else:
                self._descriptions[row] = ""
        return self._descriptions[row]

    def _get_score(self, row: int) -> tuple[int, str, list[str]]:
        if row not in self._scores:
            if self._source and row < len(self._items):
                content = self._source.read_content(self._items[row])
                self._scores[row] = _score_quality(content)
            else:
                self._scores[row] = (0, "⭐", [])
        return self._scores[row]

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        item = self._items[index.row()]
        if role == Qt.DisplayRole:
            if index.column() == 0:
                return item.name
            elif index.column() == 1:
                return self._get_description(index.row())
            elif index.column() == 2:
                score, stars, _ = self._get_score(index.row())
                return stars
            elif index.column() == 3:
                return self._format_size(item.size)
            elif index.column() == 4:
                return item.modified_time.strftime("%Y-%m-%d %H:%M") if hasattr(item.modified_time, 'strftime') else str(item.modified_time)
        if role == Qt.ToolTipRole:
            if index.column() == 1:
                desc = self._get_description(index.row())
                return desc if desc else "无描述"
            if index.column() == 2:
                score, stars, details = self._get_score(index.row())
                detail_text = "\n".join(details) if details else "无评分详情"
                return f"质量评分: {score}/100 {stars}\n\n评分明细:\n{detail_text}"
        if role == Qt.TextAlignmentRole and index.column() == 2:
            return Qt.AlignCenter
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return ["名称", "描述", "评分", "大小", "修改时间"][section]

    @staticmethod
    def _format_size(size: int) -> str:
        if size >= 1024:
            return f"{size / 1024:.1f} KB"
        return f"{size} B"


class CompareDialog(QDialog):
    def __init__(self, parent, sources: dict[str, ConfigSource], sync_engine: SyncEngine):
        super().__init__(parent)
        self.setWindowTitle("IDE 差异比较")
        self.resize(750, 520)
        self.setModal(True)
        self._sources = sources
        self._engine = sync_engine

        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("源 IDE:"))
        self._src_combo = QComboBox()
        for sid, s in sources.items():
            self._src_combo.addItem(s.ide_name, sid)
        top.addWidget(self._src_combo)
        top.addWidget(QLabel("目标 IDE:"))
        self._tgt_combo = QComboBox()
        for sid, s in sources.items():
            self._tgt_combo.addItem(s.ide_name, sid)
        if self._tgt_combo.count() > 1:
            self._tgt_combo.setCurrentIndex(1)
        top.addWidget(self._tgt_combo)
        compare_btn = QPushButton("开始比较")
        compare_btn.clicked.connect(self._on_compare)
        compare_btn.setStyleSheet("background:#1565c0;color:#fff;")
        top.addWidget(compare_btn)
        layout.addLayout(top)

        self._summary = QLabel("")
        self._summary.setStyleSheet("font-size:12px;color:#333;padding:4px;")
        layout.addWidget(self._summary)

        self._table = QTableView()
        self._table.setSelectionBehavior(QTableView.SelectRows)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.setAlternatingRowColors(True)
        layout.addWidget(self._table)

        btn_layout = QHBoxLayout()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

    def _on_compare(self):
        src_id = self._src_combo.currentData()
        tgt_id = self._tgt_combo.currentData()
        if src_id == tgt_id:
            self._summary.setText("源和目标不能相同")
            return
        src = self._sources.get(src_id)
        tgt = self._sources.get(tgt_id)
        if not src or not tgt:
            return
        src_skills = {s.name for s in src.list_skills()}
        tgt_skills = {s.name for s in tgt.list_skills()}
        only_src = sorted(src_skills - tgt_skills)
        only_tgt = sorted(tgt_skills - src_skills)
        common = sorted(src_skills & tgt_skills)
        diff_items = []
        for name in common:
            src_items = [s for s in src.list_skills() if s.name == name]
            tgt_items = [s for s in tgt.list_skills() if s.name == name]
            if src_items and tgt_items:
                sc = src.read_content(src_items[0])
                tc = tgt.read_content(tgt_items[0])
                if sc != tc:
                    diff_items.append((name, "内容不同", src.ide_name, tgt.ide_name))
        rows = []
        for name in only_src:
            rows.append((name, f"仅 {src.ide_name} 有", src.ide_name, ""))
        for name in only_tgt:
            rows.append((name, f"仅 {tgt.ide_name} 有", "", tgt.ide_name))
        for name, status, s, t in diff_items:
            rows.append((name, status, s, t))
        self._summary.setText(
            f"仅 {src.ide_name}: {len(only_src)} | "
            f"仅 {tgt.ide_name}: {len(only_tgt)} | "
            f"共有: {len(common)} | "
            f"内容不同: {len(diff_items)}"
        )
        model = _CompareTableModel(rows)
        self._table.setModel(model)
        model.layoutChanged.emit()


class _CompareTableModel(QAbstractTableModel):
    def __init__(self, rows: list, parent=None):
        super().__init__(parent)
        self._rows = rows

    def rowCount(self, parent=QModelIndex()):
        return len(self._rows)

    def columnCount(self, parent=QModelIndex()):
        return 4

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = self._rows[index.row()]
        if role == Qt.DisplayRole:
            return ["", row[0], row[1], ""][index.column()]
        if role == Qt.ForegroundRole:
            status = row[1]
            if "仅" in status:
                return QColor("#e65100")
            if "不同" in status:
                return QColor("#d32f2f")
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return ["", "名称", "状态", ""][section]


class ImportDialog(QDialog):
    def __init__(self, parent, source: ConfigSource, category: str):
        super().__init__(parent)
        self.setWindowTitle(f"导入 {CATEGORY_NAMES.get(category, '')} 到 {source.ide_name}")
        self.resize(660, 500)
        self.setModal(True)
        self._source = source
        self._category = category
        self._found_items: list[dict] = []

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("导入方式"))
        self._mode_combo = QComboBox()
        self._mode_combo.addItems(["GitHub URL（自动扫描）", "本地文件/目录", "手动粘贴内容"])
        self._mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        layout.addWidget(self._mode_combo)

        self._url_stack = QWidget()
        url_layout = QVBoxLayout(self._url_stack)
        url_layout.setContentsMargins(0, 0, 0, 0)
        url_layout.addWidget(QLabel("GitHub 仓库 URL（自动扫描 skills/rules/agents）"))
        url_input = QHBoxLayout()
        self._url_edit = QLineEdit()
        self._url_edit.setPlaceholderText("https://github.com/user/repo 或 https://github.com/user/repo/tree/main/skills")
        url_input.addWidget(self._url_edit)
        scan_btn = QPushButton("🔍 扫描")
        scan_btn.clicked.connect(self._on_scan_github)
        url_input.addWidget(scan_btn)
        url_layout.addLayout(url_input)
        layout.addWidget(self._url_stack)

        self._scan_result = QTableView()
        self._scan_result.setSelectionBehavior(QTableView.SelectRows)
        self._scan_result.setSelectionMode(QTableView.ExtendedSelection)
        self._scan_result.horizontalHeader().setStretchLastSection(True)
        self._scan_result.verticalHeader().setVisible(False)
        self._scan_result.setShowGrid(False)
        self._scan_result.setAlternatingRowColors(True)
        self._scan_result.setMaximumHeight(200)
        layout.addWidget(self._scan_result)

        self._local_stack = QWidget()
        local_layout = QVBoxLayout(self._local_stack)
        local_layout.setContentsMargins(0, 0, 0, 0)
        local_layout.addWidget(QLabel("本地路径"))
        local_input = QHBoxLayout()
        self._local_edit = QLineEdit()
        self._local_edit.setPlaceholderText("选择文件或目录...")
        local_input.addWidget(self._local_edit)
        browse_btn = QPushButton("📂")
        browse_btn.clicked.connect(self._on_browse_local)
        local_input.addWidget(browse_btn)
        local_layout.addLayout(local_input)
        layout.addWidget(self._local_stack)
        self._local_stack.hide()

        self._manual_stack = QWidget()
        manual_layout = QVBoxLayout(self._manual_stack)
        manual_layout.setContentsMargins(0, 0, 0, 0)
        manual_layout.addWidget(QLabel("名称"))
        self._manual_name = QLineEdit()
        self._manual_name.setPlaceholderText("输入名称")
        manual_layout.addWidget(self._manual_name)
        manual_layout.addWidget(QLabel("内容"))
        self._manual_content = QTextEdit()
        self._manual_content.setFont(QFont("Consolas", 10))
        manual_layout.addWidget(self._manual_content)
        layout.addWidget(self._manual_stack)
        self._manual_stack.hide()

        self._status_label = QLabel("")
        self._status_label.setStyleSheet("color:#888;font-size:11px;")
        layout.addWidget(self._status_label)

        layout.addStretch()
        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        import_btn = QPushButton("导入选中项")
        import_btn.clicked.connect(self._on_import)
        import_btn.setStyleSheet("background:#1565c0;color:#fff;")
        btn_layout.addStretch()
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(import_btn)
        layout.addLayout(btn_layout)

    def _on_mode_changed(self, idx):
        self._url_stack.setVisible(idx == 0)
        self._scan_result.setVisible(idx == 0)
        self._local_stack.setVisible(idx == 1)
        self._manual_stack.setVisible(idx == 2)
        self._found_items = []
        self._scan_result.setModel(None)

    def _on_scan_github(self):
        url = self._url_edit.text().strip()
        if not url:
            return
        self._status_label.setText(f"正在扫描: {url}...")
        self._found_items = []
        try:
            items = self._scan_github_repo(url)
            self._found_items = items
            model = _GitHubScanModel(items)
            self._scan_result.setModel(model)
            self._status_label.setText(f"扫描完成，发现 {len(items)} 个可用项，请勾选后导入")
        except Exception as e:
            self._status_label.setText(f"扫描失败: {e}")

    def _scan_github_repo(self, url: str) -> list[dict]:
        api_base = "https://api.github.com/repos"
        parts = url.replace("https://github.com/", "").strip("/").split("/")
        if len(parts) < 2:
            raise ValueError("无效的 GitHub URL")

        owner, repo = parts[0], parts[1]
        subpath = "/".join(parts[4:]) if len(parts) > 4 and parts[2] == "tree" else ""

        found = []

        def _fetch_dir(path: str):
            api_url = f"{api_base}/{owner}/{repo}/contents/{path}"
            headers = {"User-Agent": "IDE-Config-Manager", "Accept": "application/vnd.github.v3+json"}
            req = urllib.request.Request(api_url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                return []
            except Exception:
                return []

        scan_dirs = []
        if subpath:
            scan_dirs = [subpath]
        else:
            scan_dirs = ["skills", "rules", "agents"]

        for scan_dir in scan_dirs:
            entries = _fetch_dir(scan_dir)
            for entry in entries:
                etype = entry.get("type", "")
                ename = entry.get("name", "")
                if etype == "dir":
                    if scan_dir == "skills" or "skill" in scan_dir.lower():
                        found.append({"name": ename, "category": "skill", "url": entry.get("html_url", ""), "type": "目录"})
                    elif scan_dir == "agents" or "agent" in scan_dir.lower():
                        found.append({"name": ename, "category": "agent", "url": entry.get("html_url", ""), "type": "目录"})
                elif etype == "file":
                    ext = ename.lower()
                    if ext.endswith(".mdc") or ext.endswith(".md") or ext.endswith(".yaml") or ext.endswith(".yml"):
                        cat = "rule" if (scan_dir == "rules" or "rule" in scan_dir.lower()) else "skill"
                        found.append({"name": ename.rsplit(".", 1)[0], "category": cat, "url": entry.get("html_url", ""), "type": "文件"})

        return found

    def _on_browse_local(self):
        path = QFileDialog.getOpenFileName(self, "选择文件", "", "Markdown/Skill 文件 (*.md *.mdc *.yaml *.yml *.json);;所有文件 (*.*)")
        if path[0]:
            self._local_edit.setText(path[0])

    def _on_import(self):
        mode = self._mode_combo.currentIndex()
        if mode == 0:
            if not self._found_items:
                QMessageBox.warning(self, "提示", "请先扫描 GitHub 仓库")
                return
            table = self._scan_result
            if not table or not table.selectionModel():
                QMessageBox.warning(self, "提示", "请选择要导入的项")
                return
            rows = set()
            for idx in table.selectionModel().selectedRows():
                rows.add(idx.row())
            selected = [self._found_items[r] for r in sorted(rows) if r < len(self._found_items)]
            if not selected:
                QMessageBox.warning(self, "提示", "请选择要导入的项")
                return
            for item in selected:
                self._do_import(item["name"], f"# {item['name']}\n\n来源: {item.get('url', '')}\n\n请编辑此内容。")
            self.accept()
        elif mode == 1:
            path_str = self._local_edit.text().strip()
            if not path_str:
                QMessageBox.warning(self, "提示", "请选择文件")
                return
            local_path = Path(path_str)
            if not local_path.exists():
                QMessageBox.warning(self, "提示", "文件不存在")
                return
            try:
                content = local_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                try:
                    content = local_path.read_text(encoding="latin-1")
                except Exception as e:
                    QMessageBox.warning(self, "提示", f"读取失败: {e}")
                    return
            self._do_import(local_path.stem, content)
            self.accept()
        elif mode == 2:
            name = self._manual_name.text().strip()
            content = self._manual_content.toPlainText()
            if not name:
                QMessageBox.warning(self, "提示", "名称不能为空")
                return
            if not content:
                QMessageBox.warning(self, "提示", "内容不能为空")
                return
            self._do_import(name, content)
            self.accept()

    def _do_import(self, name: str, content: str):
        from ..adapter.opencode import OpenCodeSource
        if self._category == "skill":
            target_path = self._source.base_path / "skills" / name
            item = ConfigItem(
                name=name, category="skill", source_ide=self._source.ide_name,
                relative_path=f"skills/{name}", absolute_path=target_path, is_directory=True,
            )
        elif self._category == "rule":
            if isinstance(self._source, OpenCodeSource):
                item = ConfigItem(
                    name=name, category="rule", source_ide=self._source.ide_name,
                    relative_path=f"opencode.json#rules.{name}",
                    absolute_path=self._source._json_path,
                    metadata={"json_key": name},
                )
            else:
                target_path = self._source.base_path / "rules" / f"{name}.mdc"
                item = ConfigItem(
                    name=name, category="rule", source_ide=self._source.ide_name,
                    relative_path=f"rules/{name}.mdc", absolute_path=target_path,
                )
        else:
            target_path = self._source.base_path / "agents" / name
            item = ConfigItem(
                name=name, category="agent", source_ide=self._source.ide_name,
                relative_path=f"agents/{name}", absolute_path=target_path, is_directory=True,
            )
        self._source.write_content(item, content)


class _GitHubScanModel(QAbstractTableModel):
    def __init__(self, items: list[dict], parent=None):
        super().__init__(parent)
        self._items = items

    def rowCount(self, parent=QModelIndex()):
        return len(self._items)

    def columnCount(self, parent=QModelIndex()):
        return 4

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        item = self._items[index.row()]
        if role == Qt.DisplayRole:
            return [item["name"], item["category"], item["type"], item.get("url", "")][index.column()]
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return ["名称", "分类", "类型", "URL"][section]


class SyncPreviewDialog(QDialog):
    def __init__(self, parent, previews: list[SyncPreview], source_name: str, target_name: str):
        super().__init__(parent)
        self.setWindowTitle("同步预览")
        self.resize(700, 500)
        self.setModal(True)
        layout = QVBoxLayout(self)
        info = QLabel(f"源: <b>{source_name}</b> → 目标: <b>{target_name}</b> | 共 {len(previews)} 项")
        layout.addWidget(info)
        table = QTableView()
        table.setSelectionBehavior(QTableView.SelectRows)
        table.horizontalHeader().setStretchLastSection(True)
        table.verticalHeader().setVisible(False)
        table.setShowGrid(False)
        model = _PreviewTableModel(previews)
        table.setModel(model)
        table.clicked.connect(lambda idx: self._show_diff(previews, idx.row()))
        layout.addWidget(table)
        self._diff_view = QPlainTextEdit()
        self._diff_view.setReadOnly(True)
        self._diff_view.setFont(QFont("Consolas", 10))
        self._diff_view.setMaximumHeight(150)
        layout.addWidget(self._diff_view)
        stats = QLabel()
        new_count = sum(1 for p in previews if p.action == "新建")
        conflict_count = sum(1 for p in previews if p.has_conflict)
        skip_count = sum(1 for p in previews if p.action.startswith("跳过"))
        stats.setText(f"🟢 新建: {new_count}  |  🟡 冲突: {conflict_count}  |  ⚪ 跳过: {skip_count}")
        layout.addWidget(stats)
        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        confirm_btn = QPushButton(f"确认同步 ({len(previews)} 项)")
        confirm_btn.clicked.connect(self.accept)
        confirm_btn.setStyleSheet("background:#1565c0;color:#fff;")
        btn_layout.addStretch()
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(confirm_btn)
        layout.addLayout(btn_layout)

    def _show_diff(self, previews, row):
        if row < len(previews):
            p = previews[row]
            self._diff_view.setPlainText(p.diff if p.diff else "(无差异)")


class _PreviewTableModel(QAbstractTableModel):
    def __init__(self, previews: list[SyncPreview], parent=None):
        super().__init__(parent)
        self._previews = previews

    def rowCount(self, parent=QModelIndex()):
        return len(self._previews)

    def columnCount(self, parent=QModelIndex()):
        return 4

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        p = self._previews[index.row()]
        if role == Qt.DisplayRole:
            if index.column() == 0:
                return p.action
            elif index.column() == 1:
                return p.item_name
            elif index.column() == 2:
                return p.category
            elif index.column() == 3:
                return "冲突" if p.has_conflict else ("新建" if p.action == "新建" else "跳过")
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return ["操作", "名称", "分类", "状态"][section]


class RuleEditorDialog(QDialog):
    def __init__(self, parent, source: ConfigSource, item: ConfigItem | None = None):
        super().__init__(parent)
        title = "编辑 Rule" if item else "新建 Rule"
        ide_name = source.ide_name if source else ""
        self.setWindowTitle(f"{title} — {ide_name}")
        self.resize(600, 480)
        self.setModal(True)
        self._source = source
        self._item = item
        layout = QVBoxLayout(self)
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("名称 *"))
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("只能包含字母、数字、下划线、连字符")
        if item:
            self._name_edit.setText(item.name)
        name_layout.addWidget(self._name_edit)
        layout.addLayout(name_layout)
        layout.addWidget(QLabel("模板"))
        self._template_combo = QComboBox()
        self._template_combo.addItems(["基础规则", "代码规范", "安全规则", "空白模板"])
        self._template_combo.currentTextChanged.connect(self._on_template_changed)
        layout.addWidget(self._template_combo)
        layout.addWidget(QLabel("内容"))
        self._content_edit = QTextEdit()
        self._content_edit.setFont(QFont("Consolas", 10))
        if item:
            content = source.read_content(item) if source else ""
            self._content_edit.setPlainText(content)
        else:
            self._on_template_changed("基础规则")
        layout.addWidget(self._content_edit)
        if ide_name == "opencode":
            loc = "~/.config/opencode/opencode.json → rules 字段"
        else:
            loc = f"~/.{ide_name}/rules/{{name}}.mdc" if ide_name else ""
        info = QLabel(f"IDE: {ide_name}  |  保存位置: {loc}")
        info.setStyleSheet("color:#888;font-size:11px;")
        layout.addWidget(info)
        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self._on_save)
        save_btn.setStyleSheet("background:#1565c0;color:#fff;")
        btn_layout.addStretch()
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)
        self._result_name = ""
        self._result_content = ""

    def _on_template_changed(self, name):
        if self._item:
            return
        templates = {
            "基础规则": "# {name}\n\n## 规则描述\n描述此规则的用途和适用场景\n\n## 规则内容\n1. 规则要点一\n2. 规则要点二\n\n## 示例\n正确示例和错误示例的对比",
            "代码规范": "# {name}\n\n## 适用语言\nC#\n\n## 规则内容\n1. **命名规范** — PascalCase 类名，camelCase 变量\n2. **缩进** — 4 空格\n3. **行宽** — 不超过 120 字符\n\n## 示例\n✅ 正确 / ❌ 错误",
            "安全规则": "# {name}\n\n## 漏洞类型\n\n## 检测条件\n\n## 修复建议\n\n## 参考",
            "空白模板": "",
        }
        self._content_edit.setPlainText(templates.get(name, ""))

    def _on_save(self):
        name = self._name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "名称不能为空")
            return
        forbidden = '<>:"/\\|?*'
        if any(c in name for c in forbidden):
            QMessageBox.warning(self, "提示", f"名称不能包含以下字符: {forbidden}")
            return
        self._result_name = name
        self._result_content = self._content_edit.toPlainText()
        self.accept()

    def result(self) -> tuple[str, str]:
        return self._result_name, self._result_content


class AddSourceDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("添加 IDE 源")
        self.resize(480, 320)
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("名称 *"))
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("例如: MyIDE")
        layout.addWidget(self._name_edit)
        layout.addWidget(QLabel("路径 *"))
        path_layout = QHBoxLayout()
        self._path_edit = QLineEdit()
        self._path_edit.setPlaceholderText("选择 IDE 的配置根目录")
        path_layout.addWidget(self._path_edit)
        browse_btn = QPushButton("📂")
        browse_btn.clicked.connect(self._on_browse)
        path_layout.addWidget(browse_btn)
        layout.addLayout(path_layout)
        hint = QLabel("路径结构要求:\n  {path}/\n    ├── skills/  (可选)\n    ├── rules/   (可选)\n    └── agents/  (可选)")
        hint.setStyleSheet("color:#888;font-size:11px;background:#f5f7fa;padding:8px;border-radius:4px;")
        layout.addWidget(hint)
        layout.addStretch()
        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        add_btn = QPushButton("添加")
        add_btn.clicked.connect(self._on_add)
        add_btn.setStyleSheet("background:#1565c0;color:#fff;")
        btn_layout.addStretch()
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(add_btn)
        layout.addLayout(btn_layout)
        self._result_name = ""
        self._result_path = ""

    def _on_browse(self):
        path = QFileDialog.getExistingDirectory(self, "选择 IDE 配置目录")
        if path:
            self._path_edit.setText(path)

    def _on_add(self):
        name = self._name_edit.text().strip()
        path_str = self._path_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "名称不能为空")
            return
        if not path_str:
            QMessageBox.warning(self, "提示", "请选择路径")
            return
        if not Path(path_str).exists():
            QMessageBox.warning(self, "提示", "所选路径不存在")
            return
        self._result_name = name
        self._result_path = path_str
        self.accept()

    def result(self) -> tuple[str, str]:
        return self._result_name, self._result_path