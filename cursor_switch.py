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
import shutil
import time
import uuid
import hashlib
import platform
import argparse
import subprocess
from datetime import datetime
from pathlib import Path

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

        cprint("⏳ 检测到 Cursor 正在运行，正在关闭 Cursor 并等待完全退出...", Color.YELLOW)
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
            cprint("✔ Cursor 及后台子进程已完全关闭", Color.GREEN)
            return True
        except Exception as e:
            cprint(f"❌ 关闭 Cursor 失败: {e}", Color.RED)
            return False

    @staticmethod
    def launch():
        cprint("🚀 正在重新启动 Cursor...", Color.CYAN)
        sys_name = CursorPath.get_system()
        try:
            if "darwin" in sys_name:
                subprocess.Popen(["open", "-a", "Cursor"])
            elif "windows" in sys_name:
                subprocess.Popen(["cmd", "/c", "start", "cursor"], shell=True)
            else:
                subprocess.Popen(["cursor"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            cprint("✔ Cursor 已启动", Color.GREEN)
            return True
        except Exception as e:
            cprint(f"❌ 启动 Cursor 失败: {e}", Color.RED)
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

    @staticmethod
    def backup():
        state_db = CursorPath.get_state_db()
        storage_json = CursorPath.get_storage_json()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = CursorPath.get_app_data_dir() / "backups" / f"backup_{timestamp}"
        backup_dir.mkdir(parents=True, exist_ok=True)

        if state_db.exists():
            shutil.copy2(state_db, backup_dir / "state.vscdb")
        if storage_json.exists():
            shutil.copy2(storage_json, backup_dir / "storage.json")

        return backup_dir

    @staticmethod
    def get_current_auth():
        state_db = CursorPath.get_state_db()
        if not state_db.exists():
            return None

        data = {}
        try:
            conn = sqlite3.connect(str(state_db), timeout=15)
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM ItemTable WHERE key LIKE 'cursorAuth/%' OR key IN ('adminSettings.cachedAuthId', 'glass.lastSignedInAuthId', 'cursor.update.sendAuthHeaders') OR key LIKE 'cursor/glass.%' OR key LIKE 'cloudAgentRepository.agents.%'")
            rows = cursor.fetchall()
            for k, v in rows:
                data[k] = v
            conn.close()
        except Exception as e:
            cprint(f"⚠ 读取 state.vscdb 警告: {e}", Color.YELLOW)

        # 读取 storage.json 中的机器码
        storage_json = CursorPath.get_storage_json()
        telemetry = {}
        if storage_json.exists():
            try:
                with open(storage_json, "r", encoding="utf-8") as f:
                    s_data = json.load(f)
                    for k in CursorAuth.TELEMETRY_KEYS:
                        if k in s_data:
                            telemetry[k] = s_data[k]
            except Exception:
                pass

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
        CursorAuth.backup()

        state_db = CursorPath.get_state_db()
        if not state_db.parent.exists():
            state_db.parent.mkdir(parents=True, exist_ok=True)

        # 1. 更新 SQLite
        conn = sqlite3.connect(state_db, timeout=15)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS ItemTable (key TEXT PRIMARY KEY, value TEXT)")
        
        # 清除现有 auth 和旧 session 相关的键
        cursor.execute("DELETE FROM ItemTable WHERE key LIKE 'cursorAuth/%' OR key IN ('adminSettings.cachedAuthId', 'glass.lastSignedInAuthId', 'cursor.update.sendAuthHeaders') OR key LIKE 'cursor/glass.%' OR key LIKE 'cloudAgentRepository.agents.%' OR key LIKE 'cursor/localLastActivity%'")
        
        # 写入新的 auth 键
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

        # 清理可能残留的 wal / shm 临时文件
        for extra_ext in ["-wal", "-shm"]:
            extra_file = Path(f"{state_db}{extra_ext}")
            if extra_file.exists():
                try:
                    extra_file.unlink()
                except Exception:
                    pass

        # 2. 更新 storage.json (硬件/遥测指纹)
        storage_json = CursorPath.get_storage_json()
        s_data = {}
        if storage_json.exists():
            try:
                with open(storage_json, "r", encoding="utf-8") as f:
                    s_data = json.load(f)
            except Exception:
                s_data = {}

        if generate_new_ids:
            # 生成全新的随机指纹
            s_data["telemetry.macMachineId"] = hashlib.sha256(os.urandom(32)).hexdigest()
            s_data["telemetry.machineId"] = hashlib.sha256(os.urandom(32)).hexdigest()
            s_data["telemetry.devDeviceId"] = str(uuid.uuid4())
            s_data["telemetry.sqmId"] = f"{{{str(uuid.uuid4()).upper()}}}"
        elif telemetry_data:
            # 使用保存的指纹
            for k, v in telemetry_data.items():
                s_data[k] = v

        try:
            with open(storage_json, "w", encoding="utf-8") as f:
                json.dump(s_data, f, indent=4)
        except Exception as e:
            cprint(f"⚠ 写入 storage.json 异常: {e}", Color.YELLOW)

    @staticmethod
    def clear_auth(generate_new_ids=True):
        """清空当前登录态，回到未登录初始状态"""
        CursorAuth.backup()
        state_db = CursorPath.get_state_db()
        if state_db.exists():
            conn = sqlite3.connect(state_db, timeout=15)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM ItemTable WHERE key LIKE 'cursorAuth/%' OR key IN ('adminSettings.cachedAuthId', 'glass.lastSignedInAuthId', 'cursor.update.sendAuthHeaders') OR key LIKE 'cursor/glass.%' OR key LIKE 'cloudAgentRepository.agents.%' OR key LIKE 'cursor/localLastActivity%'")
            conn.commit()
            try:
                cursor.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                conn.commit()
            except Exception:
                pass
            conn.close()

            for extra_ext in ["-wal", "-shm"]:
                extra_file = Path(f"{state_db}{extra_ext}")
                if extra_file.exists():
                    try:
                        extra_file.unlink()
                    except Exception:
                        pass

        if generate_new_ids:
            storage_json = CursorPath.get_storage_json()
            if storage_json.exists():
                try:
                    with open(storage_json, "r", encoding="utf-8") as f:
                        s_data = json.load(f)
                    s_data["telemetry.macMachineId"] = hashlib.sha256(os.urandom(32)).hexdigest()
                    s_data["telemetry.machineId"] = hashlib.sha256(os.urandom(32)).hexdigest()
                    s_data["telemetry.devDeviceId"] = str(uuid.uuid4())
                    s_data["telemetry.sqmId"] = f"{{{str(uuid.uuid4()).upper()}}}"
                    with open(storage_json, "w", encoding="utf-8") as f:
                        json.dump(s_data, f, indent=4)
                except Exception:
                    pass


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
            cprint("❌ 当前 Cursor 尚未登录任何账号，无法保存！", Color.RED)
            return False

        profiles = ProfileManager.load_profiles()
        profiles[profile_name] = {
            "email": current.get("email") or "未知邮箱",
            "plan": current.get("plan") or "Free / Pro",
            "remark": remark,
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "auth_data": current.get("auth_data", {}),
            "telemetry": current.get("telemetry", {})
        }
        ProfileManager.save_profiles(profiles)
        cprint(f"✔ 成功保存当前账号至 Profile: [{profile_name}] ({current.get('email')})", Color.GREEN, bold=True)
        return True

    @staticmethod
    def switch_to_profile(profile_name, restart=True):
        profiles = ProfileManager.load_profiles()
        if profile_name not in profiles:
            cprint(f"❌ 找不到名为 [{profile_name}] 的 Profile！", Color.RED)
            return False

        target = profiles[profile_name]
        cprint(f"\n🔄 正在准备切换至 Profile: [{profile_name}]", Color.CYAN, bold=True)
        cprint(f"   👤 账号邮箱: {target.get('email', '未知')}", Color.CYAN)
        cprint(f"   🏷 备注说明: {target.get('remark') or '无'}", Color.CYAN)

        # 1. 安全关闭 Cursor
        CursorProcess.close()

        # 2. 写入目标凭据
        CursorAuth.apply_auth(
            auth_data=target.get("auth_data", {}),
            telemetry_data=target.get("telemetry", {})
        )

        cprint(f"✔ 账号凭据已成功写入数据库！", Color.GREEN)

        # 3. 重启 Cursor
        if restart:
            CursorProcess.launch()

        cprint(f"🎉 切换完成！当前已登录为: {target.get('email')}\n", Color.GREEN, bold=True)
        return True

    @staticmethod
    def rename_profile(old_name, new_name, new_remark=None):
        profiles = ProfileManager.load_profiles()
        if old_name not in profiles:
            cprint(f"❌ 找不到名为 [{old_name}] 的 Profile！", Color.RED)
            return False

        if old_name != new_name and new_name in profiles:
            cprint(f"❌ 已存在名为 [{new_name}] 的 Profile，请使用其他名称！", Color.RED)
            return False

        data = profiles.pop(old_name)
        if new_remark is not None and new_remark != "":
            data["remark"] = new_remark
        profiles[new_name] = data
        ProfileManager.save_profiles(profiles)
        cprint(f"✔ 成功将 Profile [{old_name}] 重命名为 [{new_name}]！", Color.GREEN, bold=True)
        return True

    @staticmethod
    def delete_profile(profile_name):
        profiles = ProfileManager.load_profiles()
        if profile_name not in profiles:
            cprint(f"❌ 找不到名为 [{profile_name}] 的 Profile！", Color.RED)
            return False

        del profiles[profile_name]
        ProfileManager.save_profiles(profiles)
        cprint(f"✔ 已删除 Profile: [{profile_name}]", Color.GREEN)
        return True


# ==================== 终端 UI 与交互 ====================
def print_banner():
    print(f"{Color.CYAN}{Color.BOLD}")
    print("┌────────────────────────────────────────────────────────┐")
    print("│         ⚡ Cursor Account Switcher (账号快速切换)        │")
    print("│             安全 · 极速 · 随时切换 · 状态无损           │")
    print("└────────────────────────────────────────────────────────┘")
    print(f"{Color.RESET}")

def print_current_status():
    curr = CursorAuth.get_current_auth()
    print("-" * 58)
    if curr and curr.get("has_token"):
        email = curr.get("email") or "（未同步邮箱）"
        plan = curr.get("plan") or "未知套餐"
        cprint(f"  ● 当前已登录账号: {email}", Color.GREEN, bold=True)
        cprint(f"  ● 会员订阅类型  : {plan}", Color.WHITE)
    else:
        cprint("  ○ 当前状态: 未登录任何账号", Color.YELLOW, bold=True)
    print("-" * 58)

def list_profiles_ui():
    profiles = ProfileManager.load_profiles()
    curr = CursorAuth.get_current_auth()
    curr_email = curr.get("email", "") if curr else ""

    print("\n" + "=" * 58)
    cprint("  📁 已保存的账号列表 (Profiles)", Color.CYAN, bold=True)
    print("=" * 58)

    if not profiles:
        cprint("  (暂无已保存的 Profile，请先保存或添加新账号)", Color.DIM)
        print("=" * 58 + "\n")
        return

    for idx, (name, p) in enumerate(profiles.items(), 1):
        email = p.get("email", "未知")
        plan = p.get("plan", "标准")
        remark = f" ({p.get('remark')})" if p.get("remark") else ""
        saved_at = p.get("saved_at", "")

        is_active = (email == curr_email and bool(curr_email))
        active_badge = f"{Color.GREEN} [当前生效] {Color.RESET}" if is_active else ""
        user_logo = "👑" if "pro" in str(plan).lower() else "👤"

        cprint(f"  [{idx}] {user_logo} {Color.BOLD}{name}{Color.RESET}{active_badge}")
        print(f"      ✉ 邮箱: {email} | 订阅: {plan}{remark}")
        print(f"      🕒 保存时间: {saved_at}")
    print("=" * 58 + "\n")

def interactive_menu():
    while True:
        print_banner()
        print_current_status()

        print(f"{Color.BOLD}请选择操作选项:{Color.RESET}")
        print(f"  {Color.CYAN}1.{Color.RESET} 🔄 快速切换账号 (Switch Account)")
        print(f"  {Color.CYAN}2.{Color.RESET} 💾 保存当前登录态为新 Profile (Save Current)")
        print(f"  {Color.CYAN}3.{Color.RESET} 📋 查看所有已保存 Profile (List Profiles)")
        print(f"  {Color.CYAN}4.{Color.RESET} 🆕 准备登录全新账号 (Clear & Login New)")
        print(f"  {Color.CYAN}5.{Color.RESET} ✏️  重命名 Profile 或修改备注 (Rename / Edit)")
        print(f"  {Color.CYAN}6.{Color.RESET} 🗑  删除指定 Profile (Delete Profile)")
        print(f"  {Color.CYAN}7.{Color.RESET} 📦 备份与恢复管理 (Backups & Restore)")
        print(f"  {Color.CYAN}8.{Color.RESET} 🖥  启动顶部菜单栏托盘 (Start Menu Bar Tray)")
        print(f"  {Color.CYAN}0.{Color.RESET} 🚪 退出 (Exit)")
        print("-" * 58)

        choice = input(f"{Color.BOLD}请输入选项编号 [0-8]: {Color.RESET}").strip()

        if choice == "1":
            profiles = ProfileManager.load_profiles()
            if not profiles:
                cprint("\n⚠ 暂无可切换的 Profile，请先使用选项 [2] 保存当前登录账号！\n", Color.YELLOW)
                input("按回车键继续...")
                continue

            list_profiles_ui()
            keys = list(profiles.keys())
            val = input(f"{Color.BOLD}请输入要切换的 Profile 序号或名称 (输入 q 返回): {Color.RESET}").strip()
            if val.lower() == "q" or not val:
                continue

            target_name = None
            if val.isdigit() and 1 <= int(val) <= len(keys):
                target_name = keys[int(val) - 1]
            elif val in profiles:
                target_name = val
            else:
                cprint(f"❌ 无效的选择: {val}", Color.RED)
                input("按回车键继续...")
                continue

            ProfileManager.switch_to_profile(target_name, restart=True)
            input("按回车键继续...")

        elif choice == "2":
            curr = CursorAuth.get_current_auth()
            if not curr or not curr.get("has_token"):
                cprint("\n❌ 当前 Cursor 未登录任何账号，无法保存！请先在 Cursor 中登录账号。\n", Color.RED)
                input("按回车键继续...")
                continue

            suggest_name = curr.get("email", "").split("@")[0] or "account1"
            name = input(f"{Color.BOLD}请输入该 Profile 的名称 (默认: {suggest_name}): {Color.RESET}").strip() or suggest_name
            remark = input(f"{Color.BOLD}请输入备注说明 (选填，如: 公司号/个人号): {Color.RESET}").strip()
            
            ProfileManager.save_current_as_profile(name, remark)
            input("\n按回车键继续...")

        elif choice == "3":
            list_profiles_ui()
            input("按回车键继续...")

        elif choice == "4":
            cprint("\n💡 提示：该操作将清空当前的登录凭据并自动重启 Cursor，以便您在弹出的 Cursor 窗口中登录新账号。", Color.YELLOW)
            confirm = input(f"{Color.BOLD}是否继续？(y/N): {Color.RESET}").strip().lower()
            if confirm == "y":
                CursorProcess.close()
                CursorAuth.clear_auth(generate_new_ids=True)
                cprint("✔ 已重置登录态与设备指纹！", Color.GREEN)
                CursorProcess.launch()
                cprint("\n👉 请在已启动的 Cursor 中登录您的新账号。", Color.CYAN, bold=True)
                cprint("👉 登录成功后，回到本工具使用选项 [2] 即可将新账号保存为 Profile！\n", Color.CYAN)
            input("按回车键继续...")

        elif choice == "5":
            list_profiles_ui()
            profiles = ProfileManager.load_profiles()
            if not profiles:
                input("按回车键继续...")
                continue

            keys = list(profiles.keys())
            val = input(f"{Color.BOLD}请输入要重命名的 Profile 序号或旧名称 (输入 q 返回): {Color.RESET}").strip()
            if val.lower() == "q" or not val:
                continue

            old_name = None
            if val.isdigit() and 1 <= int(val) <= len(keys):
                old_name = keys[int(val) - 1]
            elif val in profiles:
                old_name = val
            else:
                cprint(f"❌ 无效的输入: {val}", Color.RED)
                input("按回车键继续...")
                continue

            old_remark = profiles[old_name].get("remark", "")
            new_name = input(f"{Color.BOLD}请输入新名称 (当前: {old_name}): {Color.RESET}").strip() or old_name
            new_remark = input(f"{Color.BOLD}请输入新备注 (当前: {old_remark or '无'}，直接回车保持不变): {Color.RESET}").strip()
            if new_remark == "":
                new_remark = old_remark

            ProfileManager.rename_profile(old_name, new_name, new_remark)
            input("\n按回车键继续...")

        elif choice == "6":
            list_profiles_ui()
            profiles = ProfileManager.load_profiles()
            if not profiles:
                input("按回车键继续...")
                continue
            
            keys = list(profiles.keys())
            val = input(f"{Color.BOLD}请输入要删除的 Profile 序号或名称 (输入 q 返回): {Color.RESET}").strip()
            if val.lower() == "q" or not val:
                continue

            target_name = None
            if val.isdigit() and 1 <= int(val) <= len(keys):
                target_name = keys[int(val) - 1]
            elif val in profiles:
                target_name = val
            else:
                cprint(f"❌ 无效的输入: {val}", Color.RED)
                input("按回车键继续...")
                continue

            confirm = input(f"确认删除 Profile [{target_name}] 吗？(y/N): ").strip().lower()
            if confirm == "y":
                ProfileManager.delete_profile(target_name)
            input("按回车键继续...")

        elif choice == "7":
            backups_dir = CursorPath.get_app_data_dir() / "backups"
            backups = sorted([d for d in backups_dir.iterdir() if d.is_dir()], reverse=True)
            print("\n" + "=" * 58)
            cprint("  📦 历史备份列表 (最近 10 次)", Color.CYAN, bold=True)
            print("=" * 58)
            if not backups:
                cprint("  (暂无备份记录)", Color.DIM)
            else:
                for idx, b in enumerate(backups[:10], 1):
                    print(f"  [{idx}] {b.name}")
            print("-" * 58)
            print("  [B] 立即新建手动备份")
            print("  [R] 从备份恢复")
            print("  [Q] 返回主菜单")
            sub = input(f"{Color.BOLD}请选择: {Color.RESET}").strip().lower()
            if sub == "b":
                b_dir = CursorAuth.backup()
                cprint(f"✔ 备份成功: {b_dir.name}", Color.GREEN)
            elif sub == "r" and backups:
                r_idx = input("请输入要恢复的备份编号 [1-10]: ").strip()
                if r_idx.isdigit() and 1 <= int(r_idx) <= min(10, len(backups)):
                    target_b = backups[int(r_idx) - 1]
                    CursorProcess.close()
                    s_db = target_b / "state.vscdb"
                    s_json = target_b / "storage.json"
                    if s_db.exists():
                        shutil.copy2(s_db, CursorPath.get_state_db())
                    if s_json.exists():
                        shutil.copy2(s_json, CursorPath.get_storage_json())
                    cprint(f"✔ 已从备份 [{target_b.name}] 成功恢复！", Color.GREEN)
                    CursorProcess.launch()
            input("\n按回车键继续...")

        elif choice == "8":
            tray_script = Path(__file__).parent / "menu_bar.py"
            cprint("\n🖥 正在启动 macOS 顶部菜单栏托盘应用...", Color.CYAN, bold=True)
            subprocess.Popen([sys.executable, str(tray_script)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            cprint("✔ 已在后台启动！请查看屏幕右上角状态栏中的 ⚡ Cursor 图标。\n", Color.GREEN)
            input("按回车键继续...")

        elif choice == "0":
            cprint("\n👋 感谢使用，再见！\n", Color.CYAN)
            break
        else:
            cprint("❌ 无效的输入，请重新输入！", Color.RED)
            time.sleep(0.5)


# ==================== CLI 命令行参数解析 ====================
def main():
    parser = argparse.ArgumentParser(
        description="Cursor Account Switcher - 极速安全的 Cursor 多账号切换工具",
        formatter_class=argparse.RawTextHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # current
    subparsers.add_parser("current", help="查看当前登录的账号信息")

    # list
    subparsers.add_parser("list", help="列出所有已保存的 Profile")

    # save
    p_save = subparsers.add_parser("save", help="将当前登录态保存为 Profile")
    p_save.add_argument("name", help="Profile 名称 (例如 work, personal)")
    p_save.add_argument("-m", "--remark", default="", help="备注说明")

    # use / switch
    p_use = subparsers.add_parser("use", aliases=["switch"], help="切换至指定的 Profile")
    p_use.add_argument("name", help="Profile 名称")
    p_use.add_argument("--no-restart", action="store_true", help="切换后不自动重启 Cursor")

    # rename / mv
    p_ren = subparsers.add_parser("rename", aliases=["mv"], help="重命名指定的 Profile 或修改备注")
    p_ren.add_argument("old_name", help="原 Profile 名称")
    p_ren.add_argument("new_name", help="新 Profile 名称")
    p_ren.add_argument("-m", "--remark", default=None, help="新备注说明")

    # delete / rm
    p_del = subparsers.add_parser("delete", aliases=["rm"], help="删除指定的 Profile")
    p_del.add_argument("name", help="Profile 名称")

    # new / clear
    p_new = subparsers.add_parser("new", help="清理当前登录态并重启 Cursor 以便登录新账号")

    # backup
    subparsers.add_parser("backup", help="手动创建当前认证数据库备份")

    # tray / gui
    p_tray = subparsers.add_parser("tray", aliases=["gui", "bar"], help="启动 macOS 菜单栏托盘应用")
    p_tray.add_argument("-d", "--daemon", action="store_true", help="在后台守护进程运行托盘程序")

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
        cprint("✔ 已重置登录态与设备指纹！", Color.GREEN)
        CursorProcess.launch()
        cprint("👉 请在打开的 Cursor 窗口中登录新账号，登录完成后使用 'cursor-switch save <name>' 保存！", Color.CYAN)
    elif cmd == "backup":
        b_dir = CursorAuth.backup()
        cprint(f"✔ 备份成功: {b_dir}", Color.GREEN)
    elif cmd in ("tray", "gui", "bar"):
        tray_script = Path(__file__).parent / "menu_bar.py"
        if args.daemon:
            subprocess.Popen([sys.executable, str(tray_script)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            cprint("✔ macOS 顶部菜单栏托盘程序已在后台启动！", Color.GREEN, bold=True)
            cprint("👉 请查看屏幕右上角状态栏中的 👤 Cursor 图标。", Color.CYAN)
        else:
            cprint("👤 正在启动 macOS 顶部菜单栏托盘应用（按 Ctrl+C 可停止，或使用 'cs tray -d' 后台启动）...", Color.CYAN)
            subprocess.run([sys.executable, str(tray_script)])


if __name__ == "__main__":
    main()
