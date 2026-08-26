# Cursor Account Switcher (Cursor 多账号快速切换管理器)

A **lightweight, safe, lossless hot-swap** multi-account manager built for Cursor.

Switch between multiple Cursor accounts in seconds via three interfaces: the **macOS menu bar tray**, the **terminal interactive color menu**, and the **CLI fast commands**.

轻量、安全、无损热切换的多账号管理工具，支持通过 macOS 菜单栏托盘、终端彩色交互菜单与 CLI 极速指令三种方式秒级切换账号。

---

## Key Features / 核心亮点

- **Precise token-level hot switching** (精准 Token 级热切换): only reads/writes the auth keys (`cursorAuth/*`) and device fingerprint in `state.vscdb`, fully preserving chat history, extensions, keybindings and workspace settings. 仅读写认证键与设备指纹，完全保留聊天历史、插件、快捷键与工作区设置。
- **Fast automatic flow** (秒级自动流转): automatically quits Cursor → writes the target credentials and runs a WAL Checkpoint → relaunches Cursor. 切换时自动关闭 Cursor → 写入目标凭据并执行 WAL Checkpoint → 重新拉起 Cursor。
- **Native menu bar experience** (原生菜单栏体验): the tray uses the official Cursor icon, and menu items use macOS SF Symbols vector icons. 托盘使用 Cursor 官方图标，菜单项采用 macOS SF Symbols 矢量图标。
- **Three-in-one interaction** (三模一体交互):
  - macOS menu bar tray: open from the top-right corner, with support for renaming, deleting and syncing credentials. macOS 顶部菜单栏托盘，支持子菜单改名、删除、同步凭据。
  - Terminal interactive color menu: pure keyboard operation, beginner friendly. 终端彩色交互菜单，纯键盘操作，新手友好。
  - CLI fast commands: `cs use`, `cs rename`, `cs list` — one line to finish. CLI 极速指令，一行完成操作。
- **Data safety & auto backup** (数据安全与自动备份): every write operation is snapshotted automatically to `~/.cursor_switch/backups/`, with restore support. 每次写操作自动快照并支持还原。
- **Low resource usage** (低资源占用): built on Python 3 + macOS Cocoa status bar, the tray stays resident at ~70–90MB memory. 基于 Python 3 + macOS Cocoa 状态栏，托盘常驻约 70–90MB 内存。
- **Multilingual UI** (多语言界面): English (default) and Simplified Chinese are fully supported across the CLI, interactive menu and tray. 支持英文（默认）与简体中文，覆盖 CLI、交互菜单与托盘全部界面。

---

## Launch & Usage / 启动与使用方式

### Method 1: macOS Menu Bar Tray (Recommended) / 方式 1：macOS 菜单栏托盘（推荐）

Run in the terminal (background):

在终端执行（后台运行）：

```bash
cs tray -d
```

Or enter `8` in the interactive menu. 或在交互菜单中输入 `8`。

A **Cursor icon + current account name** will appear in the **top-right menu bar** (not in the Dock):

执行后，屏幕右上角菜单栏会出现 **Cursor 图标 + 当前账号名**（不会出现在 Dock）：

```text
[Cursor icon | Company]  (top-right corner)
├── Current: liwenjiao@zuoyebang.com [enterprise]
├────────────────────────────────────────
├── Account list
├── Personal: 393787391@qq.com
│     ├── Switch to this account
│     ├── Rename
│     └── Delete this account
├── ✓ Company: liwenjiao@zuoyebang.com   ← checkmark marks the current account
│     ├── Switch to this account
│     ├── Rename
│     └── Delete this account
├────────────────────────────────────────
├── Save current account
├── Sync [Company] credentials
├── Log in with a new account
├── Launch Cursor
├── Restart Cursor
├── Open config directory
├────────────────────────────────────────
└── Quit
```

- **Switch account**: expand the account submenu and click "Switch to this account". 切换账号：展开账号子菜单，点击「切换至此账号」。
- **Current account marker**: the active Profile is marked with a ✓ checkmark (SF Symbol `checkmark.circle.fill`). 当前账号标识：当前生效的 Profile 左侧显示 ✓ 勾选图标。
- **Rename**: click "Rename" in the submenu to change only the Profile name. 重命名：仅修改 Profile 名称。
- **Sync credentials**: after renewing or updating the token in Cursor, click "Sync credentials" to overwrite-save. 同步凭据：续费或更新 Token 后点击覆盖保存。
- **System notification**: a notification with the Cursor icon pops up after a successful switch (requires `terminal-notifier`). 系统通知：切换成功后弹出带 Cursor 图标的通知（需 `terminal-notifier`）。

---

### Method 2: CLI Fast Commands / 方式 2：CLI 极速命令行

| Command / 指令 | Description / 作用说明 | Example / 示例 |
| :--- | :--- | :--- |
| `cs current` | Show the current account and subscription type / 查看当前登录账号及订阅类型 | `cs current` |
| `cs list` | List all saved accounts / 列出所有已保存账号 | `cs list` |
| `cs use <name>` | Switch to the given account and auto-restart Cursor / 切换指定账号并自动重启 Cursor | `cs use Company` |
| `cs save <name>` | Save the current login state as a Profile / 将当前登录态保存为 Profile | `cs save Company` |
| `cs rename <old> <new>` | Rename a Profile / 重命名 Profile | `cs rename old new` |
| `cs new` | Clear the login state and restart Cursor to log in a new account / 清理登录态并重启 Cursor，用于登录新账号 | `cs new` |
| `cs tray -d` | Launch the menu bar tray in the background / 后台启动菜单栏托盘 | `cs tray -d` |
| `cs delete <name>` | Delete a Profile / 删除指定 Profile | `cs delete old` |
| `cs backup` | Manually back up the current auth database / 手动备份当前认证数据库 | `cs backup` |
| `cs lang [en\|zh]` | View or switch the display language / 查看或切换显示语言 | `cs lang zh` |

---

### Method 3: Terminal Interactive Color Menu / 方式 3：终端彩色交互菜单

```bash
cs
```

Enter a highlighted option menu and pick an operation by number. 进入高亮选项菜单，按数字选择操作。

---

## Typical Workflow / 典型使用流程

### 1. Save Your Main Account / 保存当前主账号

```bash
cs save Personal
```

### 2. Add a Second Account (One-Time Setup) / 录入第二个账号（仅需一次）

```bash
cs new
```

After logging into the second account in Cursor:

在 Cursor 中登录第二个账号后：

```bash
cs save Company
```

### 3. Daily Switching / 日常切换

```bash
cs use Company   # switch to the company account / 切到公司号
cs use Personal  # switch back to the personal account / 切回个人号
```

Or operate from the menu bar tray icon. 或在菜单栏托盘图标中操作。

---

## Multilingual Support / 多语言支持

The UI supports **English (default)** and **Simplified Chinese**. The language applies to the CLI, the interactive menu and the menu bar tray.

界面支持 **英文（默认）** 与 **简体中文**，涵盖 CLI、交互菜单与菜单栏托盘。

Set the language in three ways (priority: env var > config file > default English):

通过三种方式设置语言（优先级：环境变量 > 配置文件 > 默认英文）：

```bash
# 1. CLI command / 命令行设置（写入 ~/.cursor_switch/config.json）
cs lang zh        # switch to 简体中文 / 切换为中文
cs lang en        # switch back to English / 切回英文
cs lang           # show the current language / 查看当前语言

# 2. Environment variable / 环境变量（临时覆盖，无需改配置）
CURSOR_SWITCH_LANG=en cs current

# 3. Config file / 配置文件
# ~/.cursor_switch/config.json  →  { "language": "zh" }
```

- Interactive menu: choose option `9` (🌐 Language settings). 交互菜单：选择选项 `9`（🌐 语言设置）。
- Tray: open the 🌐 Language menu and pick English or 简体中文. 托盘：打开 🌐 语言菜单选择语言。
- Language is applied instantly; no restart required. 语言即时生效，无需重启。

---

## Installation & Global Command / 安装与全局命令

```bash
chmod +x install.sh && ./install.sh
source ~/.zshrc
```

The installer automatically:

安装脚本会自动：

- Configures the global commands `cs` / `cursor-switch` (配置全局命令)
- Installs `rumps` (menu bar tray)（菜单栏托盘）
- Installs `terminal-notifier` (to show the Cursor icon in notifications, requires Homebrew)（通知显示 Cursor 图标，需 Homebrew）
- Extracts icons from the local Cursor.app into the `assets/` directory (从本机 Cursor.app 提取图标)

Launch the tray: 启动托盘：

```bash
cs tray -d
```

Stop the tray: 停止托盘：

```bash
pkill -f "menu_bar.py"
```

---

## Icon Assets / 图标资源

The project bundles the official Cursor icons (extracted from local `/Applications/Cursor.app`):

项目内置 Cursor 官方图标（从本机 `/Applications/Cursor.app` 提取）：

```text
assets/
├── cursor-app.icns          # Cursor original app icon / Cursor 原始应用图标
├── cursor-tray.png          # Menu bar tray 1x / 菜单栏托盘 1x
├── cursor-tray@2x.png       # Menu bar tray 2x / 菜单栏托盘 2x
└── notification-icon.png    # Colored icon for system notifications / 系统通知用彩色图标
```

Re-extract the icons: 重新提取图标：

```bash
python3 scripts/extract_icons.py
```

---

## Activity Monitor / 活动监视器

The tray is launched from the terminal; the process name is usually:

托盘通过终端启动，进程名一般为：

- `python3 .../menu_bar.py`

Search for `menu_bar` or `python3` in Activity Monitor. Memory is around 70–90MB.

在活动监视器中搜索 `menu_bar` 或 `python3` 即可找到，内存约 70–90MB。

---

## Storage & Data Locations / 存储与数据位置

| Path / 路径 | Description / 说明 |
| :--- | :--- |
| `~/.cursor_switch/profiles.json` | Profile configuration / Profile 配置 |
| `~/.cursor_switch/backups/` | Automatic backup snapshots / 自动备份快照 |
| `~/Library/Application Support/Cursor/User/globalStorage/state.vscdb` | Cursor auth database / Cursor 认证数据库 |
| `~/Library/Application Support/Cursor/User/globalStorage/storage.json` | Device fingerprint config / 设备指纹配置 |

---

## Dependencies / 依赖说明

| Dependency / 依赖 | Purpose / 用途 | Installation / 安装方式 |
| :--- | :--- | :--- |
| Python 3.8+ | Runs the main program / 运行主程序 | System built-in or pyenv |
| rumps | macOS menu bar tray / macOS 菜单栏托盘 | Installed automatically by `install.sh` |
| terminal-notifier | Shows the Cursor icon in notifications / 通知显示 Cursor 图标 | `brew install terminal-notifier` |

If `terminal-notifier` is not installed, notifications still work but show the default system icon on the left.

未安装 `terminal-notifier` 时，通知仍可弹出，但左侧为系统默认图标。