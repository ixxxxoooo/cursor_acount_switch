# ⚡ Cursor Account Switcher (Cursor 账号快速切换管理器)

一个专为 Cursor 打造的**轻量、安全、随时无损热切换**的多账号管理器。

无需安装任何第三方 Python 依赖库（基于原生标准库），支持通过**可视化交互菜单**与 **CLI 快捷指令**秒级切换多个 Cursor 账号。

---

## 🌟 核心特性

- 🎯 **精准 Token 级热切换**：仅安全读写 `state.vscdb` 中的认证键（`cursorAuth/*`）及设备指纹，**完全不破坏/不回滚**您的聊天历史、插件扩展、快捷键与工作区设置。
- ⚡ **秒级自动流转**：切换时自动安全关闭 Cursor -> 写入目标账号凭据 -> 自动重新拉起 Cursor，实现真正的“一键秒切”。
- 🛡 **数据安全与备份**：每次写操作自动在 `~/.cursor_switch/backups/` 建立快照，支持一键还原。
- 🖥 **三模交互设计**：
  - **macOS 顶部菜单栏常驻托盘**：常驻右上角，点击即可直观查看当前账号并一键秒切。
  - **交互式终端菜单**：纯键盘回车选择，新手友好。
  - **CLI 命令行模式**：支持一行命令完成保存、切换、查询，适合快捷调用或脚本集成。
- 📦 **极轻量与低资源占用**：菜单栏采用 macOS Cocoa 原生接口，平时常驻仅占 ~15MB 内存，CPU 0%。

---

## 🚀 启动方式

### 方式 1：🖥️ macOS 菜单栏托盘模式（最直观、一键秒切）

在终端中执行：
```bash
cs tray -d
```
*(或运行 `cs` 后在菜单中输入 `7`)*

执行后屏幕右上角将常驻 **`⚡ [账号名]`** 图标：
- **点击图标**：直接查看当前账号、订阅状态。
- **勾选其他账号**：立即自动安全切换并重启 Cursor，无需切回终端！
- **操作项**：支持在托盘中直接「保存当前账号」、「登录新账号」、「重启 Cursor」等。

---

### 方式 2：💻 交互式菜单模式（推荐）

在当前项目目录下直接运行：

```bash
./cursor-switch
```

您将看到如下菜单界面：

```text
┌────────────────────────────────────────────────────────┐
│         ⚡ Cursor Account Switcher (账号快速切换)        │
│             安全 · 极速 · 随时切换 · 状态无损           │
└────────────────────────────────────────────────────────┘
----------------------------------------------------------
  ● 当前已登录账号: user@example.com
  ● 会员订阅类型  : pro
----------------------------------------------------------
请选择操作选项:
  1. 🔄 快速切换账号 (Switch Account)
  2. 💾 保存当前登录态为新 Profile (Save Current)
  3. 📋 查看所有已保存 Profile (List Profiles)
  4. 🆕 准备登录全新账号 (Clear & Login New)
  5. 🗑  删除指定 Profile (Delete Profile)
  6. 📦 备份与恢复管理 (Backups & Restore)
  0. 🚪 退出 (Exit)
```

输入数字即可轻松完成所有操作！

---

### 方式 2：CLI 命令行快捷模式

| 命令 | 说明 | 示例 |
| :--- | :--- | :--- |
| `./cursor-switch current` | 查看当前正在登录的 Cursor 账号 | `./cursor-switch current` |
| `./cursor-switch save <名称>` | 将当前登录态保存为指定名称的 Profile | `./cursor-switch save work -m "公司账号"` |
| `./cursor-switch rename <旧名> <新名>` | **重命名已有 Profile 或修改备注** | `./cursor-switch rename acc1 work -m "新备注"` |
| `./cursor-switch use <名称>` 或 `switch` | 一键切换至指定账号并自动重启 Cursor | `./cursor-switch use work` |
| `./cursor-switch tray -d` 或 `gui` | **在后台启动 macOS 顶部菜单栏托盘应用** | `./cursor-switch tray -d` |
| `./cursor-switch list` | 列出所有已保存的账号 Profile | `./cursor-switch list` |
| `./cursor-switch delete <名称>` 或 `rm` | 删除指定的 Profile | `./cursor-switch delete old_acc` |
| `./cursor-switch new` | 清空当前凭据并重启 Cursor 供登录新账号 | `./cursor-switch new` |
| `./cursor-switch backup` | 手动备份当前认证数据库 | `./cursor-switch backup` |

---

## 💡 典型使用场景

### 场景一：保存我当前的账号
1. 打开 Cursor 确保已登录账号 A。
2. 运行：
   ```bash
   ./cursor-switch save "main_acc" -m "主账号"
   ```

### 场景二：添加并保存一个新账号
1. 运行：
   ```bash
   ./cursor-switch new
   ```
2. 工具会自动清理凭据并拉起全新的 Cursor。
3. 在 Cursor 中登录账号 B。
4. 登录完成后，运行：
   ```bash
   ./cursor-switch save "second_acc" -m "备用账号"
   ```

### 场景三：随时无缝切换
想要切回主账号：
```bash
./cursor-switch use main_acc
```
想要切到备用账号：
```bash
./cursor-switch use second_acc
```

---

## 🛠 全局命令配置（可选）

如果您希望在系统的任意终端目录下直接敲 `cursor-switch` 使用，可添加软链接或别名：

### 选项 A：创建软链接到系统路径
```bash
sudo ln -sf /Users/liwenjiao/cursor_acount_switch/cursor-switch /usr/local/bin/cursor-switch
```

### 选项 B：在 `~/.zshrc` 中添加 alias
```bash
echo 'alias cursor-switch="/Users/liwenjiao/cursor_acount_switch/cursor-switch"' >> ~/.zshrc
source ~/.zshrc
```

配置后，您在任何地方只需输入 `cursor-switch` 即可！

---

## 🔒 存储与数据位置

- **Profile 配置文件**：`~/.cursor_switch/profiles.json`
- **自动备份目录**：`~/.cursor_switch/backups/`
- **Cursor 凭据路径 (macOS)**：`~/Library/Application Support/Cursor/User/globalStorage/state.vscdb`
