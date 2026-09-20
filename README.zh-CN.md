# Cursor Account Switcher（Cursor 多账号快速切换管理器）

> [**English**](README.md)

一个专为 Cursor 打造的**轻量、安全、无损热切换**多账号管理工具。

支持通过 **macOS 菜单栏托盘**、**终端彩色交互菜单** 与 **CLI 极速指令** 三种方式秒级切换多个 Cursor 账号。

![Cursor Account Switcher 菜单栏托盘](assets/tray-menu.png)

---

## 核心亮点

- **精准 Token 级热切换**：仅读写 `state.vscdb` 中的认证键（`cursorAuth/*`）及设备指纹，完全保留聊天历史、插件、快捷键与工作区设置。
- **秒级自动流转**：切换时自动关闭 Cursor → 写入目标凭据并执行 WAL Checkpoint → 重新拉起 Cursor。
- **原生菜单栏体验**：托盘使用 Cursor 官方图标，菜单项采用 macOS SF Symbols 矢量图标。
- **三模一体交互**：
  - macOS 顶部菜单栏托盘：右上角点开即切，支持子菜单改名、删除、同步凭据。
  - 终端彩色交互菜单：纯键盘操作，新手友好。
  - CLI 极速指令：`cs use`、`cs rename`、`cs list` 一行完成操作。
- **数据安全与精准备份**：每次写操作只把登录账号信息（约 KB 级 `auth.json`）快照到 `~/.cursor_switch/backups/`，支持还原。不再复制整个 `state.vscdb`，也不包含标签页、聊天记录与活动记录。
- **低资源占用**：基于 Python 3 + macOS Cocoa 状态栏，托盘常驻约 70–90MB 内存。
- **多语言界面**：支持英文（默认）与简体中文，覆盖 CLI、交互菜单与托盘全部界面。

---

## 启动与使用方式

### 方式 1：macOS 菜单栏托盘（推荐）

在终端执行（后台运行）：

```bash
cs tray -d
```

或在交互菜单中输入 `8`。

执行后，屏幕**右上角菜单栏**会出现 **Cursor 图标 + 当前账号名**（不会出现在 Dock）：

```text
[Cursor 图标 | 公司]  (屏幕右上角)
├── 当前: work@corp.com [enterprise]
├────────────────────────────────────────
├── 账号列表
├── 个人: me@qq.com
│     ├── 切换至此账号
│     ├── 重命名
│     └── 删除此账号
├── ✓ 公司: work@corp.com   ← 勾选图标标识当前账号
│     ├── 切换至此账号
│     ├── 重命名
│     └── 删除此账号
├────────────────────────────────────────
├── 保存当前账号
├── 同步 [公司] 凭据
├── 登录新账号
├── 启动 Cursor
├── 重启 Cursor
├── 打开配置目录
├────────────────────────────────────────
└── 退出
```

- **切换账号**：展开账号子菜单，点击「切换至此账号」。
- **当前账号标识**：账号列表中当前生效的 Profile 左侧显示 ✓ 勾选图标（SF Symbol `checkmark.circle.fill`）。
- **重命名**：子菜单中点击「重命名」，仅修改 Profile 名称。
- **同步凭据**：在 Cursor 中续费或更新 Token 后，点击「同步凭据」覆盖保存。
- **系统通知**：切换成功后会弹出通知，显示 Cursor 彩色图标（需 `terminal-notifier`）。

---

### 方式 2：CLI 极速命令行

| 指令 | 作用说明 | 示例 |
| :--- | :--- | :--- |
| `cs current` | 查看当前登录账号及订阅类型 | `cs current` |
| `cs list` | 列出所有已保存账号 | `cs list` |
| `cs use <名称>` | 切换指定账号并自动重启 Cursor | `cs use 公司` |
| `cs save <名称>` | 将当前登录态保存为 Profile | `cs save 公司` |
| `cs rename <旧名> <新名>` | 重命名 Profile | `cs rename 旧名 新名` |
| `cs new` | 清理登录态并重启 Cursor，用于登录新账号 | `cs new` |
| `cs tray -d` | 后台启动菜单栏托盘 | `cs tray -d` |
| `cs delete <名称>` | 删除指定 Profile | `cs delete 旧账号` |
| `cs backup` | 手动备份当前登录账号信息（约 KB） | `cs backup` |
| `cs lang [en\|zh]` | 查看或切换显示语言 | `cs lang zh` |

---

### 方式 3：终端彩色交互菜单

```bash
cs
```

进入高亮选项菜单，按数字选择操作。

---

## 典型使用流程

### 1. 保存当前主账号

```bash
cs save 个人
```

### 2. 录入第二个账号（仅需一次）

```bash
cs new
```

在 Cursor 中登录第二个账号后：

```bash
cs save 公司
```

### 3. 日常切换

```bash
cs use 公司    # 切到公司号
cs use 个人    # 切回个人号
```

或在菜单栏托盘图标中操作。

---

## 多语言支持

界面支持 **英文（默认）** 与 **简体中文**，涵盖 CLI、交互菜单与菜单栏托盘。

通过三种方式设置语言（优先级：环境变量 > 配置文件 > 默认英文）：

```bash
# 1. 命令行设置（写入 ~/.cursor_switch/config.json）
cs lang zh        # 切换为简体中文
cs lang en        # 切回英文
cs lang           # 查看当前语言

# 2. 环境变量（临时覆盖，无需改配置）
CURSOR_SWITCH_LANG=en cs current

# 3. 配置文件
# ~/.cursor_switch/config.json  →  { "language": "zh" }
```

- 交互菜单：选择选项 `9`（🌐 语言设置）。
- 托盘：打开 🌐 语言菜单选择语言。
- 语言即时生效，无需重启。

---

## 安装与全局命令

```bash
chmod +x install.sh && ./install.sh
source ~/.zshrc
```

安装脚本会自动：

- 配置全局命令 `cs` / `cursor-switch`
- 安装 `rumps`（菜单栏托盘）
- 安装 `terminal-notifier`（通知显示 Cursor 图标，需 Homebrew）
- 从本机 Cursor.app 提取图标到项目 `assets/` 目录

启动托盘：

```bash
cs tray -d
```

停止托盘：

```bash
pkill -f "menu_bar.py"
```

---

## 图标资源

项目内置 Cursor 官方图标（从本机 `/Applications/Cursor.app` 提取）：

```text
assets/
├── cursor-app.icns          # Cursor 原始应用图标
├── cursor-tray.png          # 菜单栏托盘 1x
├── cursor-tray@2x.png       # 菜单栏托盘 2x
└── notification-icon.png    # 系统通知用彩色图标
```

重新提取图标：

```bash
python3 scripts/extract_icons.py
```

---

## 活动监视器

托盘通过终端启动，进程名一般为：

- `python3 .../menu_bar.py`

在活动监视器中搜索 `menu_bar` 或 `python3` 即可找到，内存约 70–90MB。

---

## 备份与数据安全

每次写操作——切换账号、清空登录态或执行 `cs backup`——都会先对当前状态做一次快照。

**备份包含什么**

- 只包含**登录账号信息**：`cursorAuth/*` 系列键，以及 `adminSettings.cachedAuthId`、`glass.lastSignedInAuthId`、`cursor.update.sendAuthHeaders`，合计约 2 KB。
- 设备指纹（`storage.json` 中的 `telemetry.*`）。

**备份不含什么**

- `state.vscdb` 数据库本体（聊天记录、插件、快捷键、工作区设置都在里面）。
- 标签页/项目状态（`cursor/glass.*`）、活动记录（`cursor/localLastActivity*`）、Agent 状态（`cloudAgentRepository.agents.*`）。

**恢复**

进入交互菜单选择 `7`（备份与恢复管理）：

```bash
cs          # 然后选 7 → R
```

恢复时**只写回登录键**，标签页、聊天记录等其他设置不受影响。恢复前会自动为当前状态再存一份快照，因此恢复本身也可以回退。

> 旧版本创建的备份是整库拷贝（1.6 GB 以上），现在依然可以还原：工具只会从中抽取登录键，不会用旧库覆盖你当前的数据库。

---

## 存储与数据位置

| 路径 | 说明 |
| :--- | :--- |
| `~/.cursor_switch/profiles.json` | 已保存的账号——仅登录账号信息 |
| `~/.cursor_switch/backups/` | 登录信息快照（`auth.json`，每份约 KB）；旧版整库备份仍可还原 |
| `~/Library/Application Support/Cursor/User/globalStorage/state.vscdb` | Cursor 认证数据库 |
| `~/Library/Application Support/Cursor/User/globalStorage/storage.json` | 设备指纹配置 |

---

## 依赖说明

| 依赖 | 用途 | 安装方式 |
| :--- | :--- | :--- |
| Python 3.8+ | 运行主程序 | 系统自带或 pyenv |
| rumps | macOS 菜单栏托盘 | `install.sh` 自动安装 |
| terminal-notifier | 通知显示 Cursor 图标 | `brew install terminal-notifier` |

未安装 `terminal-notifier` 时，通知仍可弹出，但左侧为系统默认图标。