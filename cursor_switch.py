#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Cursor Account Switcher (Cursor 账号快速切换管理器)
功能：
1. 安全读取并展示当前登录的 Cursor 账号信息 (Email, Pro/Free 状态, Token 等)
2. 将当前登录态保存为指定名称的 Profile (包括 Token 与可选的硬件指纹)
3. 秒级切换至任意保存的 Profile，并支持自动重启 Cursor
4. 退出当前账号/清理认证以便登录全新账号
5. 自动备份与恢复，防止数据意外丢失
"""

import os
import sys
import json
import sqlite3
import time
import uuid
import hashlib
import platform
import argparse
import subprocess
from datetime import datetime
from pathlib import Path

from i18n import (
    LANGUAGE_NAMES,
    SUPPORTED_LANGUAGES,
    get_language,
    get_language_name,
    reload_language,
    set_language,
    t,
)

# ==================== 终端颜色与样式 ====================
class Color:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

def cprint(text, color=Color.WHITE, bold=False, end="\n"):
    prefix = Color.BOLD if bold else ""
    print(f"{prefix}{color}{text}{Color.RESET}", end=end)


def human_size(num_bytes):
    """把字节数格式化为易读字符串。

    @param num_bytes: 字节数
    @return: 如 "0 B"、"12.3 KB"、"1.6 GB"
    """
    size = float(num_bytes)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024 or unit == "TB":
            return f"{int(size)} B" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024


def dir_size(path):
    """递归统计目录体积。

    @param path: 目录路径
    @return: 目录内所有文件的字节数之和
    """
    total = 0
    try:
        for item in Path(path).rglob("*"):
            if item.is_file():
                total += item.stat().st_size
    except Exception:
        pass
    return total


# ==================== 路径与系统管理 ====================
class CursorPath:
    @staticmethod
    def get_system():
        return platform.system().lower()

    @staticmethod
    def get_global_storage_dir():
        home = Path.home()
        sys_name = CursorPath.get_system()
        if "darwin" in sys_name:  # macOS
            return home / "Library" / "Application Support" / "Cursor" / "User" / "globalStorage"
        elif "windows" in sys_name:  # Windows
            appdata = os.getenv("APPDATA")
            if appdata:
                return Path(appdata) / "Cursor" / "User" / "globalStorage"
            return home / "AppData" / "Roaming" / "Cursor" / "User" / "globalStorage"
        else:  # Linux
            return home / ".config" / "Cursor" / "User" / "globalStorage"

    @staticmethod
    def get_state_db():
        return CursorPath.get_global_storage_dir() / "state.vscdb"

    @staticmethod
    def get_storage_json():
        return CursorPath.get_global_storage_dir() / "storage.json"

    @staticmethod
    def get_app_data_dir():
        app_dir = Path.home() / ".cursor_switch"
        app_dir.mkdir(parents=True, exist_ok=True)
        (app_dir / "backups").mkdir(parents=True, exist_ok=True)
        return app_dir

    @staticmethod
    def get_profiles_file():
        return CursorPath.get_app_data_dir() / "profiles.json"


# ==================== 进程管理 (检测/退出/启动) ====================
class CursorProcess:
    @staticmethod
    def is_running():
        sys_name = CursorPath.get_system()
        try:
            if "darwin" in sys_name:
                res = subprocess.run(["pgrep", "-f", "/Cursor.app/"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                return res.returncode == 0
            elif "windows" in sys_name:
                res = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Cursor.exe"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                return "Cursor.exe" in res.stdout
            else:
                res = subprocess.run(["pgrep", "-f", "cursor"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                return res.returncode == 0
        except Exception:
            return False

    @staticmethod
    def close():
        if not CursorProcess.is_running():
            return True

        cprint(t("closing_cursor"), Color.YELLOW)
        sys_name = CursorPath.get_system()
        try:
            if "darwin" in sys_name:
                # 优雅退出
                subprocess.run(["osascript", "-e", 'tell application "Cursor" to quit'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for _ in range(12):
                    time.sleep(0.3)
                    if not CursorProcess.is_running():
                        break
                # 若仍有 helper 残留则强杀
                if CursorProcess.is_running():
                    subprocess.run(["pkill", "-9", "-f", "/Cursor.app/"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif "windows" in sys_name:
                subprocess.run(["taskkill", "/IM", "Cursor.exe", "/T"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(1)
                if CursorProcess.is_running():
                    subprocess.run(["taskkill", "/F", "/IM", "Cursor.exe", "/T"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.run(["pkill", "-f", "cursor"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(1)
                if CursorProcess.is_running():
                    subprocess.run(["pkill", "-9", "-f", "cursor"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            # 等待文件锁彻底释放
            time.sleep(0.6)
            cprint(t("cursor_closed"), Color.GREEN)
            return True
        except Exception as e:
            cprint(t("close_failed", error=e), Color.RED)
            return False

    @staticmethod
    def launch():
        cprint(t("launching_cursor"), Color.CYAN)
        sys_name = CursorPath.get_system()
        try:
            if "darwin" in sys_name:
                subprocess.Popen(["open", "-a", "Cursor"])
            elif "windows" in sys_name:
                subprocess.Popen(["cmd", "/c", "start", "cursor"], shell=True)
            else:
                subprocess.Popen(["cursor"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            cprint(t("cursor_launched"), Color.GREEN)
            return True
        except Exception as e:
            cprint(t("launch_failed", error=e), Color.RED)
            return False


# ==================== 认证数据层 ====================
class CursorAuth:
    AUTH_KEYS = [
        "cursorAuth/accessToken",
        "cursorAuth/refreshToken",
        "cursorAuth/cachedEmail",
        "cursorAuth/cachedSignUpType",
        "cursorAuth/cachedScopedProfile",
        "cursorAuth/stripeMembershipType",
        "cursorAuth/stripeMembershipAuthId",
        "cursorAuth/stripeSubscriptionStatus",
        "adminSettings.cachedAuthId",
        "glass.lastSignedInAuthId",
        "cursor.update.sendAuthHeaders"
    ]

    TELEMETRY_KEYS = [
        "telemetry.macMachineId",
        "telemetry.machineId",
        "telemetry.devDeviceId",
        "telemetry.sqmId"
    ]

    #: 切换账号时需要清除的键（含 UI/会话状态，避免跨账号残留）
    MANAGED_KEY_COND = (
        "key LIKE 'cursorAuth/%' "
        "OR key IN ('adminSettings.cachedAuthId', 'glass.lastSignedInAuthId', 'cursor.update.sendAuthHeaders') "
        "OR key LIKE 'cursor/glass.%' "
        "OR key LIKE 'cloudAgentRepository.agents.%' "
        "OR key LIKE 'cursor/localLastActivity%'"
    )

    #: 真正的登录账号信息，也是备份与恢复的唯一范围
    AUTH_KEY_COND = (
        "key LIKE 'cursorAuth/%' "
        "OR key IN ('adminSettings.cachedAuthId', 'glass.lastSignedInAuthId', 'cursor.update.sendAuthHeaders')"
    )

    #: 精准备份格式版本号
    BACKUP_VERSION = 2

    @staticmethod
    def _new_backup_dir():
        """生成唯一的备份目录，避免同一秒内重复备份互相覆盖。

        @return: 新建的备份目录 Path
        """
        base = CursorPath.get_app_data_dir() / "backups"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = base / f"backup_{stamp}"
        if backup_dir.exists():
            backup_dir = base / f"backup_{stamp}_{uuid.uuid4().hex[:6]}"
        backup_dir.mkdir(parents=True, exist_ok=True)
        return backup_dir

    @staticmethod
    def _read_auth_rows(db_path):
        """以只读方式读取指定数据库中的登录账号键。

        @param db_path: state.vscdb 路径（实时库或旧版整库备份均可）
        @return: {key: value} 字典；读取失败时返回空字典
        """
        db_path = Path(db_path)
        if not db_path.exists():
            return {}

        # WAL 模式且缺少 -shm 的库（例如静态备份副本）无法以 mode=ro 打开，
        # 此时退回 immutable=1 只读；实时库有 -shm/-wal，第一种方式即可命中。
        uri = db_path.resolve().as_uri()
        last_err = None
        for suffix in ("?mode=ro", "?immutable=1"):
            rows = {}
            try:
                conn = sqlite3.connect(f"{uri}{suffix}", uri=True, timeout=15)
                cursor = conn.cursor()
                cursor.execute(f"SELECT key, value FROM ItemTable WHERE {CursorAuth.AUTH_KEY_COND}")
                for k, v in cursor.fetchall():
                    rows[k] = v
                conn.close()
                return rows
            except Exception as e:
                last_err = e

        cprint(t("warn_state_db", error=last_err), Color.YELLOW)
        return {}

    @staticmethod
    def _read_telemetry(storage_json=None):
        """读取设备指纹键（telemetry.*）。

        @param storage_json: storage.json 路径，默认取实时文件
        @return: {key: value} 字典
        """
        path = Path(storage_json) if storage_json else CursorPath.get_storage_json()
        telemetry = {}
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    s_data = json.load(f)
                for k in CursorAuth.TELEMETRY_KEYS:
                    if k in s_data:
                        telemetry[k] = s_data[k]
            except Exception:
                pass
        return telemetry

    @staticmethod
    def _cleanup_wal(state_db):
        """清理社区版 SQLite 可能残留的 -wal / -shm 临时文件。

        @param state_db: state.vscdb 路径
        """
        for extra_ext in ["-wal", "-shm"]:
            extra_file = Path(f"{state_db}{extra_ext}")
            if extra_file.exists():
                try:
                    extra_file.unlink()
                except Exception:
                    pass

    @staticmethod
    def _write_telemetry(telemetry_data):
        """把设备指纹合并写回 storage.json。

        @param telemetry_data: {key: value} 设备指纹，空则跳过
        """
        if not telemetry_data:
            return
        storage_json = CursorPath.get_storage_json()
        s_data = {}
        if storage_json.exists():
            try:
                with open(storage_json, "r", encoding="utf-8") as f:
                    s_data = json.load(f)
            except Exception:
                s_data = {}
        for k, v in telemetry_data.items():
            s_data[k] = v
        try:
            with open(storage_json, "w", encoding="utf-8") as f:
                json.dump(s_data, f, indent=4)
        except Exception as e:
            cprint(t("warn_storage_json", error=e), Color.YELLOW)

    @staticmethod
    def backup():
        """精准备份当前登录账号信息。

        只导出登录账号键与设备指纹（KB 级 JSON），不复制整个 state.vscdb，
        也不包含标签页/活动记录等非登录数据。

        @return: 备份目录 Path
        """
        backup_dir = CursorAuth._new_backup_dir()
        payload = {
            "version": CursorAuth.BACKUP_VERSION,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "auth_rows": CursorAuth._read_auth_rows(CursorPath.get_state_db()),
            "telemetry": CursorAuth._read_telemetry()
        }
        with open(backup_dir / "auth.json", "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return backup_dir

    @staticmethod
    def apply_snapshot(auth_rows, telemetry_data=None):
        """把一份登录账号快照写回 state.vscdb 与 storage.json。

        只覆盖登录账号键，标签页、活动记录等其他数据保持不动。

        @param auth_rows: {key: value} 登录账号键快照
        @param telemetry_data: {key: value} 设备指纹，可选
        """
        state_db = CursorPath.get_state_db()
        if not state_db.parent.exists():
            state_db.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(state_db, timeout=15)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS ItemTable (key TEXT PRIMARY KEY, value TEXT)")
        cursor.execute(f"DELETE FROM ItemTable WHERE {CursorAuth.AUTH_KEY_COND}")
        for k, v in (auth_rows or {}).items():
            if v is not None:
                cursor.execute("INSERT OR REPLACE INTO ItemTable (key, value) VALUES (?, ?)", (k, str(v)))
        conn.commit()

        # 强制将 WAL 日志刷入主库并截断
        try:
            cursor.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            conn.commit()
        except Exception:
            pass

        conn.close()
        CursorAuth._cleanup_wal(state_db)
        CursorAuth._write_telemetry(telemetry_data)

    @staticmethod
    def restore(backup_dir):
        """按备份快照精确恢复认证数据。

        兼容两种备份格式：
        - 新版 auth.json 精准备份；
        - 旧版整库 state.vscdb 备份（仅从中抽取认证键，不会覆盖实时库）。

        @param backup_dir: 备份目录 Path
        @return: 是否恢复成功
        """
        backup_dir = Path(backup_dir)
        auth_file = backup_dir / "auth.json"
        legacy_db = backup_dir / "state.vscdb"

        if auth_file.exists():
            try:
                with open(auth_file, "r", encoding="utf-8") as f:
                    payload = json.load(f)
            except Exception:
                return False
            rows = payload.get("auth_rows", {})
            telemetry = payload.get("telemetry", {})
        elif legacy_db.exists():
            rows = CursorAuth._read_auth_rows(legacy_db)
            telemetry = CursorAuth._read_telemetry(backup_dir / "storage.json")
        else:
            return False

        # 恢复前先给当前状态留一份快照，便于回退
        CursorAuth.backup()
        CursorAuth.apply_snapshot(rows, telemetry)
        return True

    @staticmethod
    def get_current_auth():
        """读取当前登录账号信息（仅登录键，不含标签页等活动数据）。

        @return: 含 email/plan/has_token/auth_data/telemetry 的字典；无库时返回 None
        """
        state_db = CursorPath.get_state_db()
        if not state_db.exists():
            return None

        data = CursorAuth._read_auth_rows(state_db)
        telemetry = CursorAuth._read_telemetry()

        email = data.get("cursorAuth/cachedEmail", "")
        access_token = data.get("cursorAuth/accessToken", "")
        plan = data.get("cursorAuth/stripeMembershipType", "Free / Standard")

        return {
            "email": email,
            "plan": plan,
            "has_token": bool(access_token),
            "auth_data": data,
            "telemetry": telemetry
        }

    @staticmethod
    def apply_auth(auth_data, telemetry_data=None, generate_new_ids=False):
        """把一份凭据写入 Cursor，并可选地重置设备指纹。

        @param auth_data: {key: value} 认证键
        @param telemetry_data: {key: value} 要还原的设备指纹
        @param generate_new_ids: 为 True 时生成全新的随机设备指纹
        """
        CursorAuth.backup()

        state_db = CursorPath.get_state_db()
        if not state_db.parent.exists():
            state_db.parent.mkdir(parents=True, exist_ok=True)

        # 1. 更新 SQLite（清除旧认证键后写入新凭据，保留聊天历史等其他数据）
        conn = sqlite3.connect(state_db, timeout=15)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS ItemTable (key TEXT PRIMARY KEY, value TEXT)")
        cursor.execute(f"DELETE FROM ItemTable WHERE {CursorAuth.MANAGED_KEY_COND}")
        for k, v in auth_data.items():
            if v is not None:
                cursor.execute("INSERT OR REPLACE INTO ItemTable (key, value) VALUES (?, ?)", (k, str(v)))
        conn.commit()

        # 强制将 WAL 日志刷入主库并截断
        try:
            cursor.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            conn.commit()
        except Exception:
            pass

        conn.close()
        CursorAuth._cleanup_wal(state_db)

        # 2. 更新 storage.json (硬件/遥测指纹)
        if generate_new_ids:
            CursorAuth._write_telemetry(CursorAuth.generate_fingerprint())
        elif telemetry_data:
            CursorAuth._write_telemetry(telemetry_data)

    @staticmethod
    def generate_fingerprint():
        """生成一套全新的随机设备指纹。

        @return: {key: value} 设备指纹字典
        """
        return {
            "telemetry.macMachineId": hashlib.sha256(os.urandom(32)).hexdigest(),
            "telemetry.machineId": hashlib.sha256(os.urandom(32)).hexdigest(),
            "telemetry.devDeviceId": str(uuid.uuid4()),
            "telemetry.sqmId": f"{{{str(uuid.uuid4()).upper()}}}"
        }

    @staticmethod
    def clear_auth(generate_new_ids=True):
        """清空当前登录态，回到未登录初始状态。

        @param generate_new_ids: 是否同时重置设备指纹
        """
        CursorAuth.backup()
        state_db = CursorPath.get_state_db()
        if state_db.exists():
            conn = sqlite3.connect(state_db, timeout=15)
            cursor = conn.cursor()
            cursor.execute(f"DELETE FROM ItemTable WHERE {CursorAuth.MANAGED_KEY_COND}")
            conn.commit()
            try:
                cursor.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                conn.commit()
            except Exception:
                pass
            conn.close()
            CursorAuth._cleanup_wal(state_db)

        if generate_new_ids:
            CursorAuth._write_telemetry(CursorAuth.generate_fingerprint())


# ==================== Profile 配置文件管理 ====================
class ProfileManager:
    @staticmethod
    def load_profiles():
        p_file = CursorPath.get_profiles_file()
        if not p_file.exists():
            return {}
        try:
            with open(p_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    @staticmethod
    def save_profiles(profiles):
        p_file = CursorPath.get_profiles_file()
        with open(p_file, "w", encoding="utf-8") as f:
            json.dump(profiles, f, ensure_ascii=False, indent=2)

    @staticmethod
    def save_current_as_profile(profile_name, remark=""):
        current = CursorAuth.get_current_auth()
        if not current or not current.get("has_token"):
            cprint(t("not_logged_in_cannot_save"), Color.RED)
            return False

        profiles = ProfileManager.load_profiles()
        profiles[profile_name] = {
            "email": current.get("email") or t("unknown_email"),
            "plan": current.get("plan") or "Free / Pro",
            "remark": remark,
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "auth_data": current.get("auth_data", {}),
            "telemetry": current.get("telemetry", {})
        }
        ProfileManager.save_profiles(profiles)
        cprint(t("profile_saved", name=profile_name, email=current.get('email')), Color.GREEN, bold=True)
        return True

    @staticmethod
    def switch_to_profile(profile_name, restart=True):
        profiles = ProfileManager.load_profiles()
        if profile_name not in profiles:
            cprint(t("profile_not_found", name=profile_name), Color.RED)
            return False

        target = profiles[profile_name]
        cprint(t("switching_to", name=profile_name), Color.CYAN, bold=True)
        cprint(t("switch_email", email=target.get('email', t('unknown_email_short'))), Color.CYAN)
        cprint(t("switch_remark", remark=target.get('remark') or t('remark_none')), Color.CYAN)

        # 1. 安全关闭 Cursor
        CursorProcess.close()

        # 2. 写入目标凭据
        CursorAuth.apply_auth(
            auth_data=target.get("auth_data", {}),
            telemetry_data=target.get("telemetry", {})
        )

        cprint(t("credentials_written"), Color.GREEN)

        # 3. 重启 Cursor
        if restart:
            CursorProcess.launch()

        cprint(t("switch_done", email=target.get('email')), Color.GREEN, bold=True)
        return True

    @staticmethod
    def rename_profile(old_name, new_name, new_remark=None):
        profiles = ProfileManager.load_profiles()
        if old_name not in profiles:
            cprint(t("profile_not_found", name=old_name), Color.RED)
            return False

        if old_name != new_name and new_name in profiles:
            cprint(t("profile_exists", name=new_name), Color.RED)
            return False

        data = profiles.pop(old_name)
        if new_remark is not None and new_remark != "":
            data["remark"] = new_remark
        profiles[new_name] = data
        ProfileManager.save_profiles(profiles)
        cprint(t("profile_renamed", old=old_name, new=new_name), Color.GREEN, bold=True)
        return True

    @staticmethod
    def delete_profile(profile_name):
        profiles = ProfileManager.load_profiles()
        if profile_name not in profiles:
            cprint(t("profile_not_found", name=profile_name), Color.RED)
            return False

        del profiles[profile_name]
        ProfileManager.save_profiles(profiles)
        cprint(t("profile_deleted", name=profile_name), Color.GREEN)
        return True


# ==================== 终端 UI 与交互 ====================
def print_banner():
    print(f"{Color.CYAN}{Color.BOLD}")
    print("┌────────────────────────────────────────────────────────┐")
    print(f"│         ⚡ {t('banner_title')}         │")
    print(f"│             {t('banner_subtitle')}              │")
    print("└────────────────────────────────────────────────────────┘")
    print(f"{Color.RESET}")

def print_current_status():
    curr = CursorAuth.get_current_auth()
    print("-" * 58)
    if curr and curr.get("has_token"):
        email = curr.get("email") or t("email_unknown")
        plan = curr.get("plan") or t("plan_unknown")
        cprint(t("status_logged_in", email=email), Color.GREEN, bold=True)
        cprint(t("status_plan", plan=plan), Color.WHITE)
    else:
        cprint(t("status_not_logged_in"), Color.YELLOW, bold=True)
    print("-" * 58)

def list_profiles_ui():
    profiles = ProfileManager.load_profiles()
    curr = CursorAuth.get_current_auth()
    curr_email = curr.get("email", "") if curr else ""

    print("\n" + "=" * 58)
    cprint(t("profiles_title"), Color.CYAN, bold=True)
    print("=" * 58)

    if not profiles:
        cprint(t("no_profiles"), Color.DIM)
        print("=" * 58 + "\n")
        return

    for idx, (name, p) in enumerate(profiles.items(), 1):
        email = p.get("email", t("unknown_email_short"))
        plan = p.get("plan", t("plan_standard"))
        remark = f" ({p.get('remark')})" if p.get("remark") else ""
        saved_at = p.get("saved_at", "")

        is_active = (email == curr_email and bool(curr_email))
        active_badge = f"{Color.GREEN}{t('active_badge')}{Color.RESET}" if is_active else ""
        user_logo = "👑" if "pro" in str(plan).lower() else "👤"

        cprint(f"  [{idx}] {user_logo} {Color.BOLD}{name}{Color.RESET}{active_badge}")
        cprint(t("profile_line", email=email, plan=plan, remark=remark))
        print(f"      {t('saved_at_line', saved_at=saved_at)}")
    print("=" * 58 + "\n")

def interactive_menu():
    while True:
        print_banner()
        print_current_status()

        print(f"{Color.BOLD}{t('menu_prompt')}{Color.RESET}")
        print(f"  {Color.CYAN}1.{Color.RESET} {t('menu_switch')}")
        print(f"  {Color.CYAN}2.{Color.RESET} {t('menu_save')}")
        print(f"  {Color.CYAN}3.{Color.RESET} {t('menu_list')}")
        print(f"  {Color.CYAN}4.{Color.RESET} {t('menu_new')}")
        print(f"  {Color.CYAN}5.{Color.RESET} {t('menu_rename')}")
        print(f"  {Color.CYAN}6.{Color.RESET} {t('menu_delete')}")
        print(f"  {Color.CYAN}7.{Color.RESET} {t('menu_backup')}")
        print(f"  {Color.CYAN}8.{Color.RESET} {t('menu_tray')}")
        print(f"  {Color.CYAN}9.{Color.RESET} {t('menu_lang')}")
        print(f"  {Color.CYAN}0.{Color.RESET} {t('menu_exit')}")
        print("-" * 58)

        choice = input(f"{Color.BOLD}{t('input_choice')}{Color.RESET}").strip()

        if choice == "1":
            profiles = ProfileManager.load_profiles()
            if not profiles:
                cprint(t("no_profile_to_switch"), Color.YELLOW)
                input(t("press_enter"))
                continue

            list_profiles_ui()
            keys = list(profiles.keys())
            val = input(f"{Color.BOLD}{t('input_switch_target')}{Color.RESET}").strip()
            if val.lower() == "q" or not val:
                continue

            target_name = None
            if val.isdigit() and 1 <= int(val) <= len(keys):
                target_name = keys[int(val) - 1]
            elif val in profiles:
                target_name = val
            else:
                cprint(t("invalid_choice", value=val), Color.RED)
                input(t("press_enter"))
                continue

            ProfileManager.switch_to_profile(target_name, restart=True)
            input(t("press_enter"))

        elif choice == "2":
            curr = CursorAuth.get_current_auth()
            if not curr or not curr.get("has_token"):
                cprint(t("not_logged_in_prompt"), Color.RED)
                input(t("press_enter"))
                continue

            suggest_name = curr.get("email", "").split("@")[0] or "account1"
            name = input(f"{Color.BOLD}{t('input_profile_name', name=suggest_name)}{Color.RESET}").strip() or suggest_name
            remark = input(f"{Color.BOLD}{t('input_remark')}{Color.RESET}").strip()

            ProfileManager.save_current_as_profile(name, remark)
            input(t("press_enter"))

        elif choice == "3":
            list_profiles_ui()
            input(t("press_enter"))

        elif choice == "4":
            cprint(t("new_account_hint"), Color.YELLOW)
            confirm = input(f"{Color.BOLD}{t('confirm_prompt')}{Color.RESET}").strip().lower()
            if confirm == "y":
                CursorProcess.close()
                CursorAuth.clear_auth(generate_new_ids=True)
                cprint(t("auth_reset_done"), Color.GREEN)
                CursorProcess.launch()
                cprint(t("login_in_cursor"), Color.CYAN, bold=True)
                cprint(t("save_after_login"), Color.CYAN)
            input(t("press_enter"))

        elif choice == "5":
            list_profiles_ui()
            profiles = ProfileManager.load_profiles()
            if not profiles:
                input(t("press_enter"))
                continue

            keys = list(profiles.keys())
            val = input(f"{Color.BOLD}{t('input_rename_target')}{Color.RESET}").strip()
            if val.lower() == "q" or not val:
                continue

            old_name = None
            if val.isdigit() and 1 <= int(val) <= len(keys):
                old_name = keys[int(val) - 1]
            elif val in profiles:
                old_name = val
            else:
                cprint(t("invalid_choice", value=val), Color.RED)
                input(t("press_enter"))
                continue

            old_remark = profiles[old_name].get("remark", "")
            new_name = input(f"{Color.BOLD}{t('input_new_name', name=old_name)}{Color.RESET}").strip() or old_name
            new_remark = input(f"{Color.BOLD}{t('input_new_remark', remark=old_remark or t('remark_none'))}{Color.RESET}").strip()
            if new_remark == "":
                new_remark = old_remark

            ProfileManager.rename_profile(old_name, new_name, new_remark)
            input(t("press_enter"))

        elif choice == "6":
            list_profiles_ui()
            profiles = ProfileManager.load_profiles()
            if not profiles:
                input(t("press_enter"))
                continue

            keys = list(profiles.keys())
            val = input(f"{Color.BOLD}{t('input_delete_target')}{Color.RESET}").strip()
            if val.lower() == "q" or not val:
                continue

            target_name = None
            if val.isdigit() and 1 <= int(val) <= len(keys):
                target_name = keys[int(val) - 1]
            elif val in profiles:
                target_name = val
            else:
                cprint(t("invalid_choice", value=val), Color.RED)
                input(t("press_enter"))
                continue

            confirm = input(f"{t('confirm_delete', name=target_name)}").strip().lower()
            if confirm == "y":
                ProfileManager.delete_profile(target_name)
            input(t("press_enter"))

        elif choice == "7":
            backups_dir = CursorPath.get_app_data_dir() / "backups"
            backups = sorted([d for d in backups_dir.iterdir() if d.is_dir()], reverse=True)
            print("\n" + "=" * 58)
            cprint(t("backup_history"), Color.CYAN, bold=True)
            print("=" * 58)
            if not backups:
                cprint(t("no_backups"), Color.DIM)
            else:
                for idx, b in enumerate(backups[:10], 1):
                    print(f"  [{idx}] {b.name}  {Color.DIM}({human_size(dir_size(b))}){Color.RESET}")
            cprint(t("backup_scope_hint"), Color.DIM)
            print("-" * 58)
            print(t("backup_new"))
            print(t("backup_restore"))
            print(t("backup_back"))
            sub = input(f"{Color.BOLD}{t('input_select')}{Color.RESET}").strip().lower()
            if sub == "b":
                b_dir = CursorAuth.backup()
                cprint(t("backup_ok", name=b_dir.name), Color.GREEN)
            elif sub == "r" and backups:
                r_idx = input(f"{t('input_restore_index')}").strip()
                if r_idx.isdigit() and 1 <= int(r_idx) <= min(10, len(backups)):
                    target_b = backups[int(r_idx) - 1]
                    CursorProcess.close()
                    if CursorAuth.restore(target_b):
                        cprint(t("restore_ok", name=target_b.name), Color.GREEN)
                        CursorProcess.launch()
                    else:
                        cprint(t("restore_failed", name=target_b.name), Color.RED)
            input(t("press_enter"))

        elif choice == "8":
            tray_script = Path(__file__).parent / "menu_bar.py"
            cprint(t("tray_starting"), Color.CYAN, bold=True)
            subprocess.Popen([sys.executable, str(tray_script)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            cprint(t("tray_started"), Color.GREEN)
            input(t("press_enter"))

        elif choice == "9":
            cprint(t("lang_title"), Color.CYAN, bold=True)
            cprint(t("lang_current", name=get_language_name()), Color.WHITE)
            print(f"  {t('lang_choice')}")
            sub = input(f"{Color.BOLD}{t('input_select')}{Color.RESET}").strip().lower()
            if sub == "1":
                if set_language("en"):
                    reload_language()
                    cprint(t("lang_changed", name=get_language_name()), Color.GREEN, bold=True)
            elif sub == "2":
                if set_language("zh"):
                    reload_language()
                    cprint(t("lang_changed", name=get_language_name()), Color.GREEN, bold=True)
            input(t("press_enter"))

        elif choice == "0":
            cprint(t("goodbye"), Color.CYAN)
            break
        else:
            cprint(t("invalid_input"), Color.RED)
            time.sleep(0.5)


# ==================== CLI 命令行参数解析 ====================
def main():
    parser = argparse.ArgumentParser(
        description=t("cli_description"),
        formatter_class=argparse.RawTextHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="subcommand")

    # current
    subparsers.add_parser("current", help=t("cmd_current_help"))

    # list
    subparsers.add_parser("list", help=t("cmd_list_help"))

    # save
    p_save = subparsers.add_parser("save", help=t("cmd_save_help"))
    p_save.add_argument("name", help=t("cmd_save_name_help"))
    p_save.add_argument("-m", "--remark", default="", help=t("cmd_save_remark_help"))

    # use / switch
    p_use = subparsers.add_parser("use", aliases=["switch"], help=t("cmd_use_help"))
    p_use.add_argument("name", help=t("cmd_use_name_help"))
    p_use.add_argument("--no-restart", action="store_true", help=t("cmd_use_norestart_help"))

    # rename / mv
    p_ren = subparsers.add_parser("rename", aliases=["mv"], help=t("cmd_rename_help"))
    p_ren.add_argument("old_name", help=t("cmd_rename_old_help"))
    p_ren.add_argument("new_name", help=t("cmd_rename_new_help"))
    p_ren.add_argument("-m", "--remark", default=None, help=t("cmd_rename_remark_help"))

    # delete / rm
    p_del = subparsers.add_parser("delete", aliases=["rm"], help=t("cmd_delete_help"))
    p_del.add_argument("name", help=t("cmd_delete_name_help"))

    # new / clear
    p_new = subparsers.add_parser("new", help=t("cmd_new_help"))

    # backup
    subparsers.add_parser("backup", help=t("cmd_backup_help"))

    # tray / gui
    p_tray = subparsers.add_parser("tray", aliases=["gui", "bar"], help=t("cmd_tray_help"))
    p_tray.add_argument("-d", "--daemon", action="store_true", help=t("cmd_tray_daemon_help"))

    # lang
    p_lang = subparsers.add_parser("lang", help=t("cmd_lang_help"))
    p_lang.add_argument("target", nargs="?", default=None, help=t("cmd_lang_target_help"))

    args = parser.parse_args()

    if not args.command:
        # 无参数时进入交互式菜单
        interactive_menu()
        return

    cmd = args.command
    if cmd == "current":
        print_banner()
        print_current_status()
    elif cmd == "list":
        list_profiles_ui()
    elif cmd == "save":
        ProfileManager.save_current_as_profile(args.name, args.remark)
    elif cmd in ("use", "switch"):
        ProfileManager.switch_to_profile(args.name, restart=not args.no_restart)
    elif cmd in ("rename", "mv"):
        ProfileManager.rename_profile(args.old_name, args.new_name, args.remark)
    elif cmd in ("delete", "rm"):
        ProfileManager.delete_profile(args.name)
    elif cmd == "new":
        CursorProcess.close()
        CursorAuth.clear_auth(generate_new_ids=True)
        cprint(t("auth_reset_done"), Color.GREEN)
        CursorProcess.launch()
        cprint(t("cli_login_after_new"), Color.CYAN)
    elif cmd == "backup":
        b_dir = CursorAuth.backup()
        cprint(t("backup_ok", name=b_dir.name), Color.GREEN)
    elif cmd == "lang":
        if args.target:
            if set_language(args.target):
                reload_language()
                cprint(t("lang_changed", name=get_language_name()), Color.GREEN, bold=True)
            else:
                cprint(t("lang_unsupported", lang=args.target, available=", ".join(SUPPORTED_LANGUAGES)), Color.RED)
        else:
            cprint(t("lang_current", name=get_language_name()), Color.WHITE, bold=True)
            print(t("lang_usage"))
            print(t("lang_list"))
            for code in SUPPORTED_LANGUAGES:
                marker = " *" if code == get_language() else ""
                print(f"  - {code}: {LANGUAGE_NAMES.get(code, code)}{marker}")
    elif cmd in ("tray", "gui", "bar"):
        tray_script = Path(__file__).parent / "menu_bar.py"
        if args.daemon:
            subprocess.Popen([sys.executable, str(tray_script)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            cprint(t("tray_daemon_started"), Color.GREEN, bold=True)
            cprint(t("tray_icon_hint"), Color.CYAN)
        else:
            cprint(t("tray_launch_hint"), Color.CYAN)
            subprocess.run([sys.executable, str(tray_script)])


if __name__ == "__main__":
    main()
