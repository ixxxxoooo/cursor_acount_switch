# 👤 Cursor Account Switcher (Cursor 多账号快速切换管理器)

一个专为 Cursor 打造的**轻量、安全、无损热切换、零感知**的多账号管理工具。

支持通过 **macOS 顶部常驻托盘**、**终端彩色交互菜单** 与 **CLI 极速指令** 三种形态随时秒级切换多个 Cursor 账号。

---

## 🌟 核心亮点

- 🎯 **精准 Token 级热切换**：仅安全读写 `state.vscdb` 中的认证键（`cursorAuth/*`）及设备指纹，**完全保留**您的聊天历史、插件扩展、快捷键与工作区偏好设置。
- ⚡ **秒级自动流转**：切换时自动安全关闭 Cursor 进程 -> 写入目标凭据并执行 WAL Checkpoint 事务截断 -> 重新拉起 Cursor，实现真正的“一键秒切”。
- 👤 **专属用户身份 Logo**：每个账号均配有尊贵专属标识（👑 Pro 黄金皇冠、👤 个人/企业用户徽标、绿色 `[当前生效]` 徽章），杜绝任何歧义符号。
- 🖥 **三模一体交互**：
  - **🖥️ macOS 顶部常驻托盘**：屏幕右上角点开即切，支持二级子菜单独立改名、删除、一键同步凭据与唤醒 Cursor。
  - **💻 终端彩色交互菜单**：纯键盘回车选择，新手友好。
  - **⚡ CLI 极速指令**：支持 `cs use <name>`、`cs rename`、`cs list` 一行命令完成全部操作。
- 🛡 **数据安全与自动备份**：每次写操作自动在 `~/.cursor_switch/backups/` 建立快照，支持一键还原。
- 📦 **低资源开箱即用**：基于 Python 3 原生标准库与 macOS 原生 Cocoa 状态栏构建，托盘常驻仅占 ~15MB 内存，CPU 0%。

---

## 🚀 启动与使用方式

### 方式 1：🖥️ macOS 菜单栏托盘模式（最直观、一键秒切）

在终端中执行以下命令（后台守护进程运行）：

```bash
cs tray -d
```
*(或在终端交互菜单中输入 `8`)*

执行后您的 Mac 屏幕右上角状态栏将常驻 **`👤 [当前账号]`** 图标：

```text
[👤 work] (屏幕右上角状态栏)
├── ● 当前登录: liwenjiao@zuoyebang.com [enterprise]
├─────────────────────────────────────────────────
├── --- 账号列表 (点击直接切换) ---
├── ✓ 👤 work: liwenjiao@zuoyebang.com (公司账号)
│     ├── 👉 切换至此账号 (work)
│     ├── ✏️ 重命名 / 修改备注...
│     └── 🗑️ 删除此 Profile
├──   👑 lwj: 393787391@qq.com (个人账号)
│     ├── 👉 切换至此账号 (lwj)
│     ├── ✏️ 重命名 / 修改备注...
│     └── 🗑️ 删除此 Profile
├─────────────────────────────────────────────────
├── 💾 保存当前登录态为新 Profile...
├── 🔄 同步更新当前 [work] 凭据
├── 🆕 准备登录全新账号...
├── 🚀 启动 / 唤醒 Cursor
├── 🔄 重启 Cursor 客户端
├── 📁 打开配置与备份目录
├─────────────────────────────────────────────────
└── 🚪 退出托盘程序
```

- **一键切换**：在菜单中点击目标账号即可秒切，并在 Mac 右上角弹出原生系统通知。
- **独立改名/删除**：展开任意账号的二级子菜单，即可单独重命名或删除。
- **同步凭据**：当在 Cursor 中续费了 Pro 或更新了 Token，点击「同步更新当前凭据」即可直接覆盖保存。

---

### 方式 2：⚡ CLI 极速命令行模式

| 指令 | 作用说明 | 示例 |
| :--- | :--- | :--- |
| **`cs current`** | 查看当前正在登录的账号及会员订阅 | `cs current` |
| **`cs list`** | 列出所有保存的账号及当前生效标记 | `cs list` |
| **`cs use <名称>`** | **一键秒切指定账号并自动重启 Cursor** | `cs use lwj` 或 `cs use work` |
| **`cs save <名称>`** | 将当前登录态保存为新 Profile | `cs save work -m "公司账号"` |
| **`cs rename <旧名> <新名>`** | **重命名已有 Profile 或修改备注** | `cs rename account2 work -m "新备注"` |
| **`cs new`** | 清理当前登录态并重启 Cursor 供登录新账号 | `cs new` |
| **`cs tray -d`** | 在后台启动 macOS 顶部菜单栏托盘应用 | `cs tray -d` |
| **`cs delete <名称>`** | 删除指定的 Profile | `cs delete old_acc` |
| **`cs backup`** | 手动备份当前认证数据库 | `cs backup` |

---

### 方式 3：💻 终端彩色交互菜单

在终端中直接输入：

```bash
cs
```

控制台将呈现高亮选项菜单：

```text
┌────────────────────────────────────────────────────────┐
│         ⚡ Cursor Account Switcher (账号快速切换)        │
│             安全 · 极速 · 随时切换 · 状态无损           │
└────────────────────────────────────────────────────────┘
----------------------------------------------------------
  ● 当前已登录账号: liwenjiao@zuoyebang.com
  ● 会员订阅类型  : enterprise
----------------------------------------------------------
请选择操作选项:
  1. 🔄 快速切换账号 (Switch Account)
  2. 💾 保存当前登录态为新 Profile (Save Current)
  3. 📋 查看所有已保存 Profile (List Profiles)
  4. 🆕 准备登录全新账号 (Clear & Login New)
  5. ✏️  重命名 Profile 或修改备注 (Rename / Edit)
  6. 🗑  删除指定 Profile (Delete Profile)
  7. 📦 备份与恢复管理 (Backups & Restore)
  8. 🖥  启动顶部菜单栏托盘 (Start Menu Bar Tray)
  0. 🚪 退出 (Exit)
----------------------------------------------------------
```

---

## 💡 典型使用流程（3步走）

### 1. 保存当前的主账号
确保 Cursor 已登录账号 A，运行：
```bash
cs save lwj -m "个人Pro账号"
```

### 2. 录入第二个账号（仅需一次）
运行：
```bash
cs new
```
Cursor 会自动重置凭据并重新拉起。在 Cursor 中登录账号 B，登录完成后回到终端运行：
```bash
cs save work -m "公司企业号"
```

### 3. 日常随时极速秒切
- 切到公司号：`cs use work`
- 切回个人号：`cs use lwj`
- 或者直接在 Mac 右上角托盘图标中鼠标点击切换！

---

## 🛠️ 安装与全局命令配置

本项目自带一键安装脚本，自动为您配置 PATH 与全局别名 `cs`：

```bash
chmod +x install.sh && ./install.sh
source ~/.zshrc
```

配置后，在系统的任何终端目录下均可直接输入 `cs` 或 `cursor-switch`。

---

## 🔒 存储与数据位置

- **Profile 配置文件**：`~/.cursor_switch/profiles.json`
- **自动备份快照目录**：`~/.cursor_switch/backups/`
- **Cursor 认证数据库 (macOS)**：`~/Library/Application Support/Cursor/User/globalStorage/state.vscdb`
- **硬件指纹配置文件**：`~/Library/Application Support/Cursor/User/globalStorage/storage.json`
