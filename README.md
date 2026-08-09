# IDE Config Manager

一个用于统一管理多个 AI IDE（opencode、Cursor、Claude Code 等）配置的桌面工具。它把分散在各 IDE 目录下的 **Skills / Rules / Agents** 集中到一个界面中，支持浏览、对比、同步、导入和编辑，避免重复维护与版本不一致。

## 解决的问题

- **配置分散**：同时使用多个 AI IDE 时，每个 IDE 的 skills/rules/agents 都存储在不同目录，缺乏统一管理。
- **重复维护**：同一个 skill（如"代码审查"）需要在 opencode 和 Cursor 中分别维护，修改时手动同步，容易版本不一致。
- **浏览低效**：只能通过文件管理器逐目录查看，无法快速浏览、对比差异、批量操作。
- **创建繁琐**：新建 rule 需要手动创建文件、记忆目录路径和文件格式，没有模板和可视化编辑。

## 界面预览

![IDE Config Manager 主界面](image/20260809-220052.jpg)

## 功能特性

- **统一浏览**：左侧树形结构展示各 IDE 源，按 Skills / Rules / Agents 分类，右侧预览内容。
- **质量评分**：自动对配置内容进行质量评分（⭐⭐⭐⭐⭐），并提取描述与使用说明。
- **Agent 使用介绍**：点击 agent 可查看中文使用介绍（用途、模式、手动/自动触发方式），支持通过 DeepSeek 自动翻译英文描述。
- **同步引擎**：支持在 IDE 之间同步配置，提供"覆盖 / 跳过 / 重命名"三种策略，同步前可预览差异（diff）。
- **IDE 对比**：对比两个 IDE 的 Skills 差异（仅源有 / 仅目标有 / 内容不同）。
- **导入功能**：支持从 GitHub 仓库扫描导入、本地文件导入、手动粘贴创建。
- **规则管理**：新建 / 编辑 Rule，内置多种模板（代码规范、安全审计、ABP 框架规范等）。
- **文件监控**：启用后监听配置目录变化，可自动同步到目标 IDE。
- **可扩展**：支持自定义 IDE 源，适配不同目录结构。

## 支持的 IDE

| IDE | 类型 | Skills | Rules | Agents |
|-----|------|--------|-------|--------|
| opencode | `opencode` | ✅ | ✅ (opencode.json) | ✅ |
| Cursor | `cursor` | ✅ | ✅ (.mdc) | ✅ |
| Claude Code | `claude` | ✅ | - | - |
| 自定义 | `custom` | ✅ | ✅ | ✅ |

## 环境要求

- Python 3.10+
- PySide6 >= 6.6.0
- watchdog >= 4.0.0

## 安装与运行

```bash
# 安装依赖
pip install -r requirements.txt

# 启动
python main.py
```

Windows 下也可以直接双击 `启动.bat`。

## 配置

配置文件位于 `%APPDATA%\ide-config-manager\config.json`，包含：

- `sources`：各 IDE 源的路径、类型、启用的分类
- `default_target`：默认同步目标 IDE
- `default_strategy`：默认同步策略（overwrite / skip / rename）
- `watch_enabled` / `auto_sync_enabled`：文件监控与自动同步开关

### 翻译功能（可选）

Agent 使用介绍的中文翻译通过 DeepSeek API 实现。设置环境变量 `DEEPSEEK_API_KEY` 即可启用；未设置时自动回退显示原文。

## 项目结构

```
ide-config-manager/
├── main.py                  # 程序入口
├── requirements.txt
├── src/
│   ├── adapter/             # 各 IDE 适配器（opencode/cursor/claude/custom）
│   ├── model/               # 数据模型（配置、配置项、同步策略等）
│   ├── service/             # 业务服务（同步引擎、文件监控、翻译）
│   └── ui/                  # PySide6 界面
├── prototypes/              # HTML 原型
├── PRD.md                   # 产品需求文档
├── 概要设计文档.md
├── 详细设计文档.md
└── 测试用例文档.md
```

## 相关文档

- [PRD.md](PRD.md) — 产品需求文档
- [概要设计文档.md](概要设计文档.md)
- [详细设计文档.md](详细设计文档.md)
- [测试用例文档.md](测试用例文档.md)

## License

本项目使用 [MIT License](LICENSE) 开源。
