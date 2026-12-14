#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author ygw

"""
Cursor Account Switcher - i18n 国际化支持模块

支持英文（en，默认）与简体中文（zh）两种语言。
语言优先级：环境变量 CURSOR_SWITCH_LANG > 配置文件 ~/.cursor_switch/config.json 的 language 字段 > 默认 en。
"""

import json
import os
from pathlib import Path

#: 支持的语言代码
SUPPORTED_LANGUAGES = ("en", "zh")
#: 默认语言（英文，开源项目主语言）
DEFAULT_LANGUAGE = "en"
#: 语言显示名称
LANGUAGE_NAMES = {"en": "English", "zh": "简体中文"}

TRANSLATIONS = {
    "en": {
        # ---------- 通用 ----------
        "app_name": "Cursor Account Switcher",
        "press_enter": "Press Enter to continue...",
        "invalid_input": "❌ Invalid input. Please try again!",
        # ---------- 横幅 ----------
        "banner_title": "Cursor Account Switcher (Multi-Account Switcher)",
        "banner_subtitle": "Safe · Fast · Lossless Switching",
        # ---------- 进程管理 ----------
        "closing_cursor": "⏳ Cursor is running. Closing Cursor and waiting for it to fully quit...",
        "cursor_closed": "✔ Cursor and its background processes have been fully closed",
        "close_failed": "❌ Failed to close Cursor: {error}",
        "close_force_kill": "⚠ Cursor did not quit within {seconds}s, force-killing it...",
        "close_still_running": "❌ Cursor is still running and could not be closed. Switch aborted so no data is damaged. Please quit Cursor manually and retry.",
        "detached_notice": "ℹ Running inside Cursor: the switch continues in the background (Cursor will quit and restart by itself). Log: {log}",
        "profile_auto_synced": "🔁 Synced the latest login of [{name}] back to its Profile before switching",
        "launching_cursor": "🚀 Restarting Cursor...",
        "cursor_launched": "✔ Cursor has been launched",
        "launch_failed": "❌ Failed to launch Cursor: {error}",
        # ---------- 认证数据 ----------
        "warn_state_db": "⚠ Warning reading state.vscdb: {error}",
        "warn_storage_json": "⚠ Error writing storage.json: {error}",
        # ---------- Profile 管理 ----------
        "not_logged_in_cannot_save": "❌ Current Cursor is not logged in to any account. Cannot save!",
        "unknown_email": "unknown email",
        "profile_saved": "✔ Successfully saved current account to Profile: [{name}] ({email})",
        "profile_not_found": "❌ Profile [{name}] not found!",
        "switching_to": "\n🔄 Preparing to switch to Profile: [{name}]",
        "switch_email": "   👤 Account email: {email}",
        "switch_remark": "   🏷 Remark: {remark}",
        "remark_none": "none",
        "credentials_written": "✔ Account credentials written to the database!",
        "switch_done": "🎉 Switch complete! Now logged in as: {email}\n",
        "profile_exists": "❌ A Profile named [{name}] already exists. Please use another name!",
        "profile_renamed": "✔ Successfully renamed Profile [{old}] to [{new}]!",
        "profile_deleted": "✔ Profile [{name}] deleted",
        # ---------- 状态展示 ----------
        "email_unknown": "(email not synced)",
        "plan_unknown": "unknown plan",
        "status_logged_in": "  ● Current logged-in account: {email}",
        "status_plan": "  ● Subscription type: {plan}",
        "status_not_logged_in": "  ○ Not logged in to any account",
        # ---------- Profile 列表 UI ----------
        "profiles_title": "  📁 Saved accounts (Profiles)",
        "no_profiles": "  (No saved Profiles yet. Save or add an account first.)",
        "unknown_email_short": "unknown",
        "plan_standard": "standard",
        "active_badge": " [ACTIVE] ",
        "profile_line": "      ✉ Email: {email} | Plan: {plan}{remark}",
        "saved_at_line": "      🕒 Saved at: {saved_at}",
        # ---------- 交互菜单 ----------
        "menu_prompt": "Please choose an action:",
        "menu_switch": "🔄 Quick switch account (Switch Account)",
        "menu_save": "💾 Save current login as new Profile (Save Current)",
        "menu_list": "📋 View all saved Profiles (List Profiles)",
        "menu_new": "🆕 Prepare to log in a new account (Clear & Login New)",
        "menu_rename": "✏️  Rename Profile or edit remark (Rename / Edit)",
        "menu_delete": "🗑  Delete a Profile (Delete Profile)",
        "menu_backup": "📦 Backup & restore management (Backups & Restore)",
        "menu_tray": "🖥  Launch the menu bar tray (Start Menu Bar Tray)",
        "menu_lang": "🌐 Language settings (Language)",
        "menu_exit": "🚪 Quit (Exit)",
        "input_choice": "Enter option number [0-9]: ",
        # ---------- 交互菜单逻辑 ----------
        "no_profile_to_switch": "\n⚠ No Profiles to switch to yet. Use option [2] to save the current account first!\n",
        "input_switch_target": "Enter the Profile number or name to switch to (q to return): ",
        "invalid_choice": "❌ Invalid choice: {value}",
        "not_logged_in_prompt": "\n❌ Current Cursor is not logged in. Please log in in Cursor first.\n",
        "input_profile_name": "Enter a name for this Profile (default: {name}): ",
        "input_remark": "Enter a remark (optional, e.g. work/personal): ",
        "new_account_hint": "\n💡 This will clear the current login credentials and auto-restart Cursor so you can log in to a new account.",
        "confirm_prompt": "Continue? (y/N): ",
        "auth_reset_done": "✔ Login state and device fingerprint have been reset!",
        "login_in_cursor": "\n👉 Please log in to your new account in the launched Cursor.",
        "save_after_login": "👉 After logging in, return here and use option [2] to save the new account as a Profile!\n",
        "input_rename_target": "Enter the Profile number or old name to rename (q to return): ",
        "input_new_name": "Enter a new name (current: {name}): ",
        "input_new_remark": "Enter a new remark (current: {remark}; press Enter to keep): ",
        "input_delete_target": "Enter the Profile number or name to delete (q to return): ",
        "confirm_delete": "Delete Profile [{name}]? (y/N): ",
        "backup_history": "  📦 Backup history (last 10)",
        "no_backups": "  (No backups yet)",
        "backup_new": "  [B] Create a manual backup now",
        "backup_restore": "  [R] Restore from backup",
        "backup_back": "  [Q] Back to main menu",
        "input_select": "Select: ",
        "backup_ok": "✔ Backup succeeded: {name}",
        "input_restore_index": "Enter the backup number to restore [1-10]: ",
        "restore_ok": "✔ Successfully restored from backup [{name}]!",
        "restore_failed": "❌ Failed to restore from backup [{name}]!",
        "backup_scope_hint": "  ℹ Backups keep only login credentials (≈KB); tabs, chat and activity are never included.",
        "tray_starting": "\n🖥 Launching the macOS menu bar tray...",
        "tray_started": "✔ Launched in the background! Look for the ⚡ Cursor icon in the top-right menu bar.\n",
        "goodbye": "\n👋 Thank you for using Cursor Account Switcher. Goodbye!\n",
        # ---------- 语言设置 ----------
        "lang_title": "🌐 Language settings",
        "lang_current": "Current language: {name}",
        "lang_choice": "1. English   2. 简体中文   q. Back to main menu",
        "lang_changed": "✔ Language set to {name}",
        "lang_usage": "Usage: cs lang [en|zh]",
        "lang_list": "Supported languages:",
        "lang_unsupported": "❌ Unsupported language: {lang}. Choose from: {available}",
        "lang_name_label": "{name}",
        # ---------- CLI ----------
        "cli_description": "Cursor Account Switcher - a fast, safe multi-account switcher for Cursor",
        "cmd_current_help": "Show the current account info",
        "cmd_list_help": "List all saved Profiles",
        "cmd_save_help": "Save the current login as a Profile",
        "cmd_save_name_help": "Profile name (e.g. work, personal)",
        "cmd_save_remark_help": "Remark",
        "cmd_use_help": "Switch to the given Profile",
        "cmd_use_name_help": "Profile name",
        "cmd_use_norestart_help": "Do not auto-restart Cursor after switching",
        "cmd_rename_help": "Rename a Profile or edit its remark",
        "cmd_rename_old_help": "Old Profile name",
        "cmd_rename_new_help": "New Profile name",
        "cmd_rename_remark_help": "New remark",
        "cmd_delete_help": "Delete the given Profile",
        "cmd_delete_name_help": "Profile name",
        "cmd_new_help": "Clear the login state and restart Cursor to log in a new account",
        "cmd_backup_help": "Manually create a precise snapshot of auth credentials (KB-sized)",
        "cmd_tray_help": "Launch the macOS menu bar tray",
        "cmd_tray_daemon_help": "Run the tray in the background as a daemon",
        "cmd_lang_help": "View or set the display language",
        "cmd_lang_target_help": "Target language: en or zh",
        "cli_login_after_new": "👉 Log in to the new account in the opened Cursor window, then use 'cursor-switch save <name>' to save it!",
        "tray_daemon_started": "✔ The macOS menu bar tray is running in the background!",
        "tray_icon_hint": "👉 Look for the 👤 Cursor icon in the top-right menu bar.",
        "tray_launch_hint": "👤 Launching the macOS menu bar tray (press Ctrl+C to stop, or use 'cs tray -d' to run in the background)...",
        # ---------- 托盘菜单 ----------
        "missing_rumps": "Missing rumps library, attempting auto-install...",
        "tray_current": "Current: {email} [{plan}]",
        "tray_current_not_logged": "Current: Not logged in",
        "tray_not_logged": "Not logged in",
        "tray_logged_in": "logged in",
        "tray_accounts_header": "Accounts",
        "tray_no_accounts": "No saved accounts",
        "tray_switch": "Switch to this account",
        "tray_rename": "Rename",
        "tray_delete": "Delete this account",
        "tray_save_current": "Save current account",
        "tray_sync": "Sync [{name}] credentials",
        "tray_login_new": "Log in with a new account",
        "tray_launch": "Launch Cursor",
        "tray_restart": "Restart Cursor",
        "tray_open_config": "Open config directory",
        "tray_lang": "Language settings (Language)",
        "tray_quit": "Quit",
        # ---------- 托盘弹窗与通知 ----------
        "dlg_ok": "OK",
        "dlg_cancel": "Cancel",
        "notif_already_active": "Already active on [{name}]",
        "notif_switched_title": "Account switched",
        "notif_switched_body": "Switched to [{name}]",
        "notif_switched_msg": "Cursor is restarting with the new account",
        "alert_switch_failed": "Switch failed",
        "alert_switch_failed_msg": "Unable to switch to [{name}]. Check the terminal log.",
        "dlg_rename_title": "Rename [{name}]",
        "dlg_rename_msg": "Current email: {email}\nEnter a new name:",
        "dlg_save": "Save",
        "alert_error": "Error",
        "alert_profile_not_exist": "Profile [{name}] does not exist",
        "alert_name_empty": "Name cannot be empty",
        "notif_rename_title": "Rename successful",
        "notif_rename_body": "[{old}] changed to [{new}]",
        "alert_rename_failed": "Rename failed",
        "alert_rename_failed_msg": "The new name already exists or the operation failed",
        "dlg_delete_title": "Confirm deletion",
        "dlg_delete_msg": "Delete [{name}]?\nAfter deletion you cannot switch to this account from the tray.",
        "dlg_delete_btn": "Delete",
        "notif_delete_title": "Deletion successful",
        "notif_delete_body": "[{name}] removed",
        "notif_status_refreshed": "Status refreshed",
        "notif_sync_title": "Credentials synced",
        "notif_sync_body": "Updated [{name}]",
        "alert_save_failed": "Cannot save",
        "alert_save_failed_msg": "No valid login detected in Cursor. Please log in first.",
        "dlg_save_title": "Save current account",
        "dlg_save_msg": "Current account: {email}\nEnter a Profile alias:",
        "notif_save_title": "Saved",
        "notif_save_body": "[{name}] saved",
        "notif_save_msg": "Email: {email}",
        "dlg_login_title": "Log in with a new account",
        "dlg_login_msg": "This will clear the current login credentials and restart Cursor so you can log in a new account.\n\nContinue?",
        "dlg_login_continue": "Continue",
        "notif_reset_title": "Login state reset",
        "notif_reset_body": "Cursor has been restarted",
        "notif_reset_msg": "Log in to your new account in Cursor, then return to the tray to save.",
        "notif_cursor_restarted": "Cursor has been restarted",
    },
    "zh": {
        # ---------- 通用 ----------
        "app_name": "Cursor Account Switcher（Cursor 账号快速切换管理器）",
        "press_enter": "按回车键继续...",
        "invalid_input": "❌ 无效的输入，请重新输入！",
        # ---------- 横幅 ----------
        "banner_title": "Cursor Account Switcher（账号快速切换）",
        "banner_subtitle": "安全 · 极速 · 随时切换 · 状态无损",
        # ---------- 进程管理 ----------
        "closing_cursor": "⏳ 检测到 Cursor 正在运行，正在关闭 Cursor 并等待完全退出...",
        "cursor_closed": "✔ Cursor 及后台子进程已完全关闭",
        "close_failed": "❌ 关闭 Cursor 失败: {error}",
        "close_force_kill": "⚠ Cursor 在 {seconds} 秒内未正常退出，正在强制结束...",
        "close_still_running": "❌ Cursor 仍在运行且无法关闭，已中止切换以免损坏数据。请手动退出 Cursor 后重试。",
        "detached_notice": "ℹ 检测到在 Cursor 内运行：切换将转入后台继续执行（Cursor 会自行退出并重启）。日志: {log}",
        "profile_auto_synced": "🔁 切换前已把 [{name}] 的最新登录态同步回其 Profile",
        "launching_cursor": "🚀 正在重新启动 Cursor...",
        "cursor_launched": "✔ Cursor 已启动",
        "launch_failed": "❌ 启动 Cursor 失败: {error}",
        # ---------- 认证数据 ----------
        "warn_state_db": "⚠ 读取 state.vscdb 警告: {error}",
        "warn_storage_json": "⚠ 写入 storage.json 异常: {error}",
        # ---------- Profile 管理 ----------
        "not_logged_in_cannot_save": "❌ 当前 Cursor 尚未登录任何账号，无法保存！",
        "unknown_email": "未知邮箱",
        "profile_saved": "✔ 成功保存当前账号至 Profile: [{name}] ({email})",
        "profile_not_found": "❌ 找不到名为 [{name}] 的 Profile！",
        "switching_to": "\n🔄 正在准备切换至 Profile: [{name}]",
        "switch_email": "   👤 账号邮箱: {email}",
        "switch_remark": "   🏷 备注说明: {remark}",
        "remark_none": "无",
        "credentials_written": "✔ 账号凭据已成功写入数据库！",
        "switch_done": "🎉 切换完成！当前已登录为: {email}\n",
        "profile_exists": "❌ 已存在名为 [{name}] 的 Profile，请使用其他名称！",
        "profile_renamed": "✔ 成功将 Profile [{old}] 重命名为 [{new}]！",
        "profile_deleted": "✔ 已删除 Profile: [{name}]",
        # ---------- 状态展示 ----------
        "email_unknown": "（未同步邮箱）",
        "plan_unknown": "未知套餐",
        "status_logged_in": "  ● 当前已登录账号: {email}",
        "status_plan": "  ● 会员订阅类型  : {plan}",
        "status_not_logged_in": "  ○ 当前状态: 未登录任何账号",
        # ---------- Profile 列表 UI ----------
        "profiles_title": "  📁 已保存的账号列表 (Profiles)",
        "no_profiles": "  (暂无已保存的 Profile，请先保存或添加新账号)",
        "unknown_email_short": "未知",
        "plan_standard": "标准",
        "active_badge": " [当前生效] ",
        "profile_line": "      ✉ 邮箱: {email} | 订阅: {plan}{remark}",
        "saved_at_line": "      🕒 保存时间: {saved_at}",
        # ---------- 交互菜单 ----------
        "menu_prompt": "请选择操作选项:",
        "menu_switch": "🔄 快速切换账号 (Switch Account)",
        "menu_save": "💾 保存当前登录态为新 Profile (Save Current)",
        "menu_list": "📋 查看所有已保存 Profile (List Profiles)",
        "menu_new": "🆕 准备登录全新账号 (Clear & Login New)",
        "menu_rename": "✏️  重命名 Profile 或修改备注 (Rename / Edit)",
        "menu_delete": "🗑  删除指定 Profile (Delete Profile)",
        "menu_backup": "📦 备份与恢复管理 (Backups & Restore)",
        "menu_tray": "🖥  启动顶部菜单栏托盘 (Start Menu Bar Tray)",
        "menu_lang": "🌐 语言设置 (Language)",
        "menu_exit": "🚪 退出 (Exit)",
        "input_choice": "请输入选项编号 [0-9]: ",
        # ---------- 交互菜单逻辑 ----------
        "no_profile_to_switch": "\n⚠ 暂无可切换的 Profile，请先使用选项 [2] 保存当前登录账号！\n",
        "input_switch_target": "请输入要切换的 Profile 序号或名称 (输入 q 返回): ",
        "invalid_choice": "❌ 无效的选择: {value}",
        "not_logged_in_prompt": "\n❌ 当前 Cursor 未登录任何账号，无法保存！请先在 Cursor 中登录账号。\n",
        "input_profile_name": "请输入该 Profile 的名称 (默认: {name}): ",
        "input_remark": "请输入备注说明 (选填，如: 公司号/个人号): ",
        "new_account_hint": "\n💡 提示：该操作将清空当前的登录凭据并自动重启 Cursor，以便您在弹出的 Cursor 窗口中登录新账号。",
        "confirm_prompt": "是否继续？(y/N): ",
        "auth_reset_done": "✔ 已重置登录态与设备指纹！",
        "login_in_cursor": "\n👉 请在已启动的 Cursor 中登录您的新账号。",
        "save_after_login": "👉 登录成功后，回到本工具使用选项 [2] 即可将新账号保存为 Profile！\n",
        "input_rename_target": "请输入要重命名的 Profile 序号或旧名称 (输入 q 返回): ",
        "input_new_name": "请输入新名称 (当前: {name}): ",
        "input_new_remark": "请输入新备注 (当前: {remark}，直接回车保持不变): ",
        "input_delete_target": "请输入要删除的 Profile 序号或名称 (输入 q 返回): ",
        "confirm_delete": "确认删除 Profile [{name}] 吗？(y/N): ",
        "backup_history": "  📦 历史备份列表 (最近 10 次)",
        "no_backups": "  (暂无备份记录)",
        "backup_new": "  [B] 立即新建手动备份",
        "backup_restore": "  [R] 从备份恢复",
        "backup_back": "  [Q] 返回主菜单",
        "input_select": "请选择: ",
        "backup_ok": "✔ 备份成功: {name}",
        "input_restore_index": "请输入要恢复的备份编号 [1-10]: ",
        "restore_ok": "✔ 已从备份 [{name}] 成功恢复！",
        "restore_failed": "❌ 从备份 [{name}] 恢复失败！",
        "backup_scope_hint": "  ℹ 备份仅保存登录账号信息（约 KB 级）；标签页、聊天与活动记录不包含在内。",
        "tray_starting": "\n🖥 正在启动 macOS 顶部菜单栏托盘应用...",
        "tray_started": "✔ 已在后台启动！请查看屏幕右上角状态栏中的 ⚡ Cursor 图标。\n",
        "goodbye": "\n👋 感谢使用，再见！\n",
        # ---------- 语言设置 ----------
        "lang_title": "🌐 语言设置",
        "lang_current": "当前语言: {name}",
        "lang_choice": "1. English   2. 简体中文   q. 返回主菜单",
        "lang_changed": "✔ 语言已切换为 {name}",
        "lang_usage": "用法: cs lang [en|zh]",
        "lang_list": "支持的语言:",
        "lang_unsupported": "❌ 不支持的语言: {lang}。可选: {available}",
        "lang_name_label": "{name}",
        # ---------- CLI ----------
        "cli_description": "Cursor Account Switcher - 极速安全的 Cursor 多账号切换工具",
        "cmd_current_help": "查看当前登录的账号信息",
        "cmd_list_help": "列出所有已保存的 Profile",
        "cmd_save_help": "将当前登录态保存为 Profile",
        "cmd_save_name_help": "Profile 名称 (例如 work, personal)",
        "cmd_save_remark_help": "备注说明",
        "cmd_use_help": "切换至指定的 Profile",
        "cmd_use_name_help": "Profile 名称",
        "cmd_use_norestart_help": "切换后不自动重启 Cursor",
        "cmd_rename_help": "重命名指定的 Profile 或修改备注",
        "cmd_rename_old_help": "原 Profile 名称",
        "cmd_rename_new_help": "新 Profile 名称",
        "cmd_rename_remark_help": "新备注说明",
        "cmd_delete_help": "删除指定的 Profile",
        "cmd_delete_name_help": "Profile 名称",
        "cmd_new_help": "清理当前登录态并重启 Cursor 以便登录新账号",
        "cmd_backup_help": "手动创建认证凭据精准备份（KB 级）",
        "cmd_tray_help": "启动 macOS 菜单栏托盘应用",
        "cmd_tray_daemon_help": "在后台守护进程运行托盘程序",
        "cmd_lang_help": "查看或设置显示语言",
        "cmd_lang_target_help": "目标语言：en 或 zh",
        "cli_login_after_new": "👉 请在打开的 Cursor 窗口中登录新账号，登录完成后使用 'cursor-switch save <name>' 保存！",
        "tray_daemon_started": "✔ macOS 顶部菜单栏托盘程序已在后台启动！",
        "tray_icon_hint": "👉 请查看屏幕右上角状态栏中的 👤 Cursor 图标。",
        "tray_launch_hint": "👤 正在启动 macOS 顶部菜单栏托盘应用（按 Ctrl+C 可停止，或使用 'cs tray -d' 后台启动）...",
        # ---------- 托盘菜单 ----------
        "missing_rumps": "缺少 rumps 库，正在尝试自动安装...",
        "tray_current": "当前: {email} [{plan}]",
        "tray_current_not_logged": "当前: 未登录",
        "tray_not_logged": "未登录",
        "tray_logged_in": "已登录",
        "tray_accounts_header": "账号列表",
        "tray_no_accounts": "暂无保存的账号",
        "tray_switch": "切换至此账号",
        "tray_rename": "重命名",
        "tray_delete": "删除此账号",
        "tray_save_current": "保存当前账号",
        "tray_sync": "同步 [{name}] 凭据",
        "tray_login_new": "登录新账号",
        "tray_launch": "启动 Cursor",
        "tray_restart": "重启 Cursor",
        "tray_open_config": "打开配置目录",
        "tray_lang": "语言设置 (Language)",
        "tray_quit": "退出",
        # ---------- 托盘弹窗与通知 ----------
        "dlg_ok": "确定",
        "dlg_cancel": "取消",
        "notif_already_active": "当前已处于 [{name}]",
        "notif_switched_title": "账号已切换",
        "notif_switched_body": "已切换至 [{name}]",
        "notif_switched_msg": "Cursor 正在以新账号重新启动",
        "alert_switch_failed": "切换失败",
        "alert_switch_failed_msg": "无法切换至 [{name}]，请检查终端日志。",
        "dlg_rename_title": "重命名 [{name}]",
        "dlg_rename_msg": "当前邮箱: {email}\n请输入新名称:",
        "dlg_save": "保存",
        "alert_error": "错误",
        "alert_profile_not_exist": "Profile [{name}] 不存在",
        "alert_name_empty": "名称不能为空",
        "notif_rename_title": "重命名成功",
        "notif_rename_body": "[{old}] 已改为 [{new}]",
        "alert_rename_failed": "修改失败",
        "alert_rename_failed_msg": "新名称已存在或操作异常",
        "dlg_delete_title": "删除确认",
        "dlg_delete_msg": "确定删除 [{name}] 吗？\n删除后无法通过托盘切换到该账号。",
        "dlg_delete_btn": "删除",
        "notif_delete_title": "删除成功",
        "notif_delete_body": "[{name}] 已移除",
        "notif_status_refreshed": "状态已刷新",
        "notif_sync_title": "凭据同步成功",
        "notif_sync_body": "已更新 [{name}]",
        "alert_save_failed": "无法保存",
        "alert_save_failed_msg": "当前 Cursor 未检测到有效登录态，请先在 Cursor 中登录。",
        "dlg_save_title": "保存当前账号",
        "dlg_save_msg": "当前账号: {email}\n请输入 Profile 别名:",
        "notif_save_title": "保存成功",
        "notif_save_body": "[{name}] 已保存",
        "notif_save_msg": "邮箱: {email}",
        "dlg_login_title": "登录新账号",
        "dlg_login_msg": "该操作将清理当前登录凭据并重启 Cursor，以便登录新账号。\n\n是否继续？",
        "dlg_login_continue": "继续",
        "notif_reset_title": "已重置登录状态",
        "notif_reset_body": "Cursor 已重新启动",
        "notif_reset_msg": "请在 Cursor 中登录新账号，完成后回到托盘保存。",
        "notif_cursor_restarted": "Cursor 已重启",
    },
}

_cached_lang = None


def get_config_path():
    """
    返回语言配置文件路径。

    @author ygw
    @return: ~/.cursor_switch/config.json 的 Path 对象
    """
    return Path.home() / ".cursor_switch" / "config.json"


def get_language() -> str:
    """
    解析当前生效的语言代码。

    优先级：环境变量 CURSOR_SWITCH_LANG > 配置文件 language 字段 > 默认 en。
    结果会缓存，切换语言时通过 set_language() 主动刷新缓存。

    @author ygw
    @return: 语言代码 (en / zh)
    """
    global _cached_lang
    if _cached_lang:
        return _cached_lang

    env_lang = os.getenv("CURSOR_SWITCH_LANG")
    if env_lang in SUPPORTED_LANGUAGES:
        _cached_lang = env_lang
        return _cached_lang

    config = get_config_path()
    if config.exists():
        try:
            with open(config, "r", encoding="utf-8") as f:
                data = json.load(f)
            lang = data.get("language")
            if lang in SUPPORTED_LANGUAGES:
                _cached_lang = lang
                return _cached_lang
        except Exception:
            pass

    _cached_lang = DEFAULT_LANGUAGE
    return _cached_lang


def reload_language():
    """
    清除缓存并重新解析语言，用于语言切换后刷新。

    @author ygw
    @return: 当前语言代码
    """
    global _cached_lang
    _cached_lang = None
    return get_language()


def set_language(lang):
    """
    将语言偏好写入配置文件并刷新缓存。

    @author ygw
    @param lang: 目标语言代码 (en / zh)
    @return: 成功返回 True，非法语言返回 False
    """
    global _cached_lang
    if lang not in SUPPORTED_LANGUAGES:
        return False
    config = get_config_path()
    config.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if config.exists():
        try:
            with open(config, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    data["language"] = lang
    with open(config, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    _cached_lang = lang
    return True


def get_language_name():
    """
    返回当前语言的显示名称。

    @author ygw
    @return: 语言显示名称，如 English / 简体中文
    """
    return LANGUAGE_NAMES.get(get_language(), get_language())


def t(key, **kwargs) -> str:
    """
    翻译指定键并格式化参数。

    @author ygw
    @param key: 翻译键
    @param kwargs: 格式化参数（支持 {name} 占位符）
    @return: 翻译后的文本；键不存在时原样返回键名
    """
    lang = get_language()
    table = TRANSLATIONS.get(lang, TRANSLATIONS.get(DEFAULT_LANGUAGE, {}))
    text = table.get(key, TRANSLATIONS.get(DEFAULT_LANGUAGE, {}).get(key, key))
    text = str(text)
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError):
            return text
    return text