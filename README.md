# Cursor Account Switcher

> [**简体中文**](README.zh-CN.md)

A **lightweight, safe, lossless hot-swap** multi-account manager built for Cursor.

Switch between multiple Cursor accounts in seconds via three interfaces: the **macOS menu bar tray**, the **terminal interactive color menu**, and the **CLI fast commands**.

![Cursor Account Switcher menu bar tray](assets/tray-menu.png)

---

## Key Features

- **Precise token-level hot switching**: only reads/writes the auth keys (`cursorAuth/*`) and device fingerprint in `state.vscdb`, fully preserving chat history, extensions, keybindings and workspace settings.
- **Fast automatic flow**: automatically quits Cursor → writes the target credentials and runs a WAL Checkpoint → relaunches Cursor.
- **Native menu bar experience**: the tray uses the official Cursor icon, and menu items use macOS SF Symbols vector icons.
- **Three-in-one interaction**:
  - macOS menu bar tray: open from the top-right corner, with support for renaming, deleting and syncing credentials.
  - Terminal interactive color menu: pure keyboard operation, beginner friendly.
  - CLI fast commands: `cs use`, `cs rename`, `cs list` — one line to finish.
- **Data safety & precise backup**: every write operation snapshots only the login credentials (~KB-sized `auth.json`) to `~/.cursor_switch/backups/`, with restore support. The full `state.vscdb` is never copied, and tabs, chat history and activity records are never included.
- **Low resource usage**: built on Python 3 + macOS Cocoa status bar, the tray stays resident at ~70–90MB memory.
- **Multilingual UI**: English (default) and Simplified Chinese are fully supported across the CLI, interactive menu and tray.

---

## Launch & Usage

### Method 1: macOS Menu Bar Tray (Recommended)

Run in the terminal (background):

```bash
cs tray -d
```

Or enter `8` in the interactive menu.

A **Cursor icon + current account name** will appear in the **top-right menu bar** (not in the Dock):

```text
[Cursor icon | Company]  (top-right corner)
├── Current: work@corp.com [enterprise]
├────────────────────────────────────────
├── Account list
├── Personal: me@qq.com
│     ├── Switch to this account
│     ├── Rename
│     └── Delete this account
├── ✓ Company: work@corp.com   ← checkmark marks the current account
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

- **Switch account**: expand the account submenu and click "Switch to this account".
- **Current account marker**: the active Profile is marked with a ✓ checkmark (SF Symbol `checkmark.circle.fill`).
- **Rename**: click "Rename" in the submenu to change only the Profile name.
- **Sync credentials**: after renewing or updating the token in Cursor, click "Sync credentials" to overwrite-save.
- **System notification**: a notification with the Cursor icon pops up after a successful switch (requires `terminal-notifier`).

---

### Method 2: CLI Fast Commands

| Command | Description | Example |
| :--- | :--- | :--- |
| `cs current` | Show the current account and subscription type | `cs current` |
| `cs list` | List all saved accounts | `cs list` |
| `cs use <name>` | Switch to the given account and auto-restart Cursor | `cs use Company` |
| `cs save <name>` | Save the current login state as a Profile | `cs save Company` |
| `cs rename <old> <new>` | Rename a Profile | `cs rename old new` |
| `cs new` | Clear the login state and restart Cursor to log in a new account | `cs new` |
| `cs tray -d` | Launch the menu bar tray in the background | `cs tray -d` |
| `cs delete <name>` | Delete a Profile | `cs delete old` |
| `cs backup` | Manually snapshot the current login credentials (~KB) | `cs backup` |
| `cs lang [en\|zh]` | View or switch the display language | `cs lang zh` |

---

### Method 3: Terminal Interactive Color Menu

```bash
cs
```

Enter a highlighted option menu and pick an operation by number.

---

## Typical Workflow

### 1. Save Your Main Account

```bash
cs save Personal
```

### 2. Add a Second Account (One-Time Setup)

```bash
cs new
```

After logging into the second account in Cursor:

```bash
cs save Company
```

### 3. Daily Switching

```bash
cs use Company   # switch to the company account
cs use Personal  # switch back to the personal account
```

Or operate from the menu bar tray icon.

---

## Multilingual Support

The UI supports **English (default)** and **Simplified Chinese**. The language applies to the CLI, the interactive menu and the menu bar tray.

Set the language in three ways (priority: env var > config file > default English):

```bash
# 1. CLI command (writes ~/.cursor_switch/config.json)
cs lang zh        # switch to Simplified Chinese
cs lang en        # switch back to English
cs lang           # show the current language

# 2. Environment variable (temporary override, no config change needed)
CURSOR_SWITCH_LANG=en cs current

# 3. Config file
# ~/.cursor_switch/config.json  →  { "language": "zh" }
```

- Interactive menu: choose option `9` (🌐 Language settings).
- Tray: open the 🌐 Language menu and pick English or 简体中文.
- Language is applied instantly; no restart required.

---

## Installation & Global Command

```bash
chmod +x install.sh && ./install.sh
source ~/.zshrc
```

The installer automatically:

- Configures the global commands `cs` / `cursor-switch`
- Installs `rumps` (menu bar tray)
- Installs `terminal-notifier` (to show the Cursor icon in notifications, requires Homebrew)
- Extracts icons from the local Cursor.app into the `assets/` directory

Launch the tray:

```bash
cs tray -d
```

Stop the tray:

```bash
pkill -f "menu_bar.py"
```

---

## Icon Assets

The project bundles the official Cursor icons (extracted from local `/Applications/Cursor.app`):

```text
assets/
├── cursor-app.icns          # Cursor original app icon
├── cursor-tray.png          # Menu bar tray 1x
├── cursor-tray@2x.png       # Menu bar tray 2x
└── notification-icon.png    # Colored icon for system notifications
```

Re-extract the icons:

```bash
python3 scripts/extract_icons.py
```

---

## Activity Monitor

The tray is launched from the terminal; the process name is usually:

- `python3 .../menu_bar.py`

Search for `menu_bar` or `python3` in Activity Monitor. Memory is around 70–90MB.

---

## Backups & Data Safety

Every write operation — switching accounts, clearing the login state, or `cs backup` — snapshots the current state first.

**What a backup contains**

- Only the **login credentials**: the `cursorAuth/*` keys plus `adminSettings.cachedAuthId`, `glass.lastSignedInAuthId` and `cursor.update.sendAuthHeaders` — ~2 KB in total.
- The device fingerprint (`telemetry.*` from `storage.json`).

**What a backup never contains**

- The `state.vscdb` database itself, which holds chat history, extensions, keybindings and workspace settings.
- Tab/project state (`cursor/glass.*`), activity records (`cursor/localLastActivity*`) or agent state (`cloudAgentRepository.agents.*`).

**Restoring**

Open the interactive menu and choose option `7` (Backups & Restore):

```bash
cs          # then choose 7 → R
```

Restore writes back **only the login keys**, leaving tabs, chat history and other settings untouched. The current state is snapshotted automatically before restoring, so a restore can itself be undone.

> Backups created by older versions copied the entire `state.vscdb` (1.6 GB+). They are still restorable: the tool extracts just the login keys from them instead of overwriting your live database.

---

## Storage & Data Locations

| Path | Description |
| :--- | :--- |
| `~/.cursor_switch/profiles.json` | Saved accounts — login credentials only |
| `~/.cursor_switch/backups/` | Login-credential snapshots (`auth.json`, ~KB each); legacy full-DB backups remain restorable |
| `~/Library/Application Support/Cursor/User/globalStorage/state.vscdb` | Cursor auth database |
| `~/Library/Application Support/Cursor/User/globalStorage/storage.json` | Device fingerprint config |

---

## Dependencies

| Dependency | Purpose | Installation |
| :--- | :--- | :--- |
| Python 3.8+ | Runs the main program | System built-in or pyenv |
| rumps | macOS menu bar tray | Installed automatically by `install.sh` |
| terminal-notifier | Shows the Cursor icon in notifications | `brew install terminal-notifier` |

If `terminal-notifier` is not installed, notifications still work but show the default system icon on the left.