#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author ygw

"""
Cursor Account Switcher - macOS 菜单栏托盘应用
常驻 Mac 顶部状态栏，提供一键查看、保存、重命名、切换 Cursor 账号体验。
"""

import shutil
import subprocess
import sys
import threading
from pathlib import Path

from cursor_switch import (
    CursorAuth,
    ProfileManager,
    CursorProcess,
    CursorPath
)
from icon_assets import resolve_tray_icon_path, resolve_notification_icon_path

try:
    from rumps.rumps import _nsimage_from_file
except ImportError:
    _nsimage_from_file = None

try:
    import rumps
except ImportError:
    print("缺少 rumps 库，正在尝试自动安装...")
    subprocess.run([sys.executable, "-m", "pip", "install", "rumps"])
    import rumps

import AppKit


# ---------------------------------------------------------------------------
#  macOS 原生 SF Symbols 图标工具
# ---------------------------------------------------------------------------

def sf_symbol(name, size=16):
    """
    加载 macOS SF Symbols 图标并返回 NSImage 对象。
    适配 macOS 11+ 系统，旧系统自动降级为 None。

    @author ygw
    @param name: SF Symbols 图标名称
    @param size: 图标尺寸
    @return: NSImage 对象或 None
    """
    img = AppKit.NSImage.imageWithSystemSymbolName_accessibilityDescription_(name, None)
    if img:
        img = img.copy()
        img.setSize_((size, size))
        img.setTemplate_(True)
    return img


def set_menu_icon(menu_item, symbol_name, size=16):
    """
    为 rumps.MenuItem 设置 SF Symbols 图标。

    @author ygw
    @param menu_item: rumps.MenuItem 对象
    @param symbol_name: SF Symbols 名称
    @param size: 图标尺寸
    """
    icon = sf_symbol(symbol_name, size)
    if icon:
        menu_item._menuitem.setImage_(icon)


# ---------------------------------------------------------------------------
#  macOS 原生输入弹窗（替代 rumps.Window，解决键盘输入问题）
# ---------------------------------------------------------------------------

class InputResponse:
    """输入弹窗返回结果。"""

    def __init__(self, clicked, text):
        self.clicked = clicked
        self.text = text


def show_input_dialog(title, message, default_text="", ok="确定", cancel="取消"):
    """
    通过 macOS 原生 AppleScript 弹窗获取文本输入。
    解决 pyenv 等非 framework 版 Python 下 rumps.Window 无法键盘输入的问题。
    使用 NSRunningApplication.activateWithOptions_ 确保弹窗获得前台焦点。

    @author ygw
    @param title: 弹窗标题
    @param message: 提示信息
    @param default_text: 输入框默认文本
    @param ok: 确认按钮文案
    @param cancel: 取消按钮文案
    @return: InputResponse 对象
    """
    escaped_msg = message.replace("\\", "\\\\").replace('"', '\\"')
    escaped_default = default_text.replace("\\", "\\\\").replace('"', '\\"')
    escaped_title = title.replace("\\", "\\\\").replace('"', '\\"')
    escaped_ok = ok.replace("\\", "\\\\").replace('"', '\\"')
    escaped_cancel = cancel.replace("\\", "\\\\").replace('"', '\\"')

    script = f'''
tell application "System Events"
    activate
    set theResult to display dialog "{escaped_msg}" default answer "{escaped_default}" with title "{escaped_title}" buttons {{"{escaped_cancel}", "{escaped_ok}"}} default button "{escaped_ok}"
    return theResult
end tell
'''
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            return InputResponse(False, "")

        button = ""
        text = ""
        for part in result.stdout.strip().split(", "):
            if part.startswith("button returned:"):
                button = part[len("button returned:"):]
            elif part.startswith("text returned:"):
                text = part[len("text returned:"):]

        return InputResponse(button == ok, text)
    except Exception:
        return InputResponse(False, "")


def show_confirm_dialog(title, message, ok="确定", cancel="取消"):
    """
    通过 macOS 原生 AppleScript 弹出确认对话框（无输入框）。

    @author ygw
    @param title: 弹窗标题
    @param message: 提示信息
    @param ok: 确认按钮文案
    @param cancel: 取消按钮文案
    @return: True 表示点击了确认按钮
    """
    escaped_msg = message.replace("\\", "\\\\").replace('"', '\\"')
    escaped_title = title.replace("\\", "\\\\").replace('"', '\\"')
    escaped_ok = ok.replace("\\", "\\\\").replace('"', '\\"')
    escaped_cancel = cancel.replace("\\", "\\\\").replace('"', '\\"')

    script = f'''
tell application "System Events"
    activate
    display dialog "{escaped_msg}" with title "{escaped_title}" buttons {{"{escaped_cancel}", "{escaped_ok}"}} default button "{escaped_ok}"
end tell
'''
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=120,
        )
        return result.returncode == 0 and f"button returned:{ok}" in result.stdout
    except Exception:
        return False


def show_alert(title, message):
    """
    通过 macOS 原生 AppleScript 弹出提示框（仅一个确定按钮）。

    @author ygw
    @param title: 弹窗标题
    @param message: 提示信息
    """
    escaped_msg = message.replace("\\", "\\\\").replace('"', '\\"')
    escaped_title = title.replace("\\", "\\\\").replace('"', '\\"')

    script = f'''
tell application "System Events"
    activate
    display dialog "{escaped_msg}" with title "{escaped_title}" buttons {{"确定"}} default button "确定"
end tell
'''
    try:
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception:
        pass


def show_notification(title, subtitle="", message=""):
    """
    发送系统通知，优先使用 terminal-notifier 显示 Cursor 图标。

    @author ygw
    @param title: 通知标题
    @param subtitle: 通知副标题
    @param message: 通知正文
    """
    parts = [p for p in (subtitle, message) if p]
    body = "\n".join(parts)

    icon_path = resolve_notification_icon_path()
    notifier = shutil.which("terminal-notifier")
    if notifier and icon_path:
        try:
            subprocess.run(
                [
                    notifier,
                    "-title", title,
                    "-message", body,
                    "-appIcon", icon_path,
                    "-group", "cursor-switcher",
                ],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            return
        except Exception:
            pass

    escaped_title = title.replace("\\", "\\\\").replace('"', '\\"')
    escaped_body = body.replace("\\", "\\\\").replace('"', '\\"')
    script = f'display notification "{escaped_body}" with title "{escaped_title}"'
    try:
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except Exception:
        pass


# ---------------------------------------------------------------------------
#  托盘应用主体
# ---------------------------------------------------------------------------

class CursorTrayApp(rumps.App):
    """
    Cursor 账号切换器 macOS 菜单栏应用。
    采用扁平菜单结构避免 rumps 子菜单回调失效问题。

    @author ygw
    """

    def __init__(self):
        icon_path = resolve_tray_icon_path()
        super(CursorTrayApp, self).__init__(
            name="Cursor Switcher",
            title="",
            icon=icon_path,
            template=True,
            quit_button=None
        )
        self.current_email = ""
        self.current_profile_name = ""
        self.build_menu()
        self.refresh_status_bar()

    def refresh_status_bar(self):
        """
        刷新菜单栏图标与标题，确保托盘可见。

        @author ygw
        """
        icon_path = resolve_tray_icon_path()
        if icon_path and Path(icon_path).exists() and _nsimage_from_file:
            self._icon = icon_path
            self._icon_nsimage = _nsimage_from_file(
                icon_path, dimensions=(18, 18), template=True
            )

        if not self.title:
            self.title = ""

        try:
            self._nsapp.setStatusBarIcon()
            self._nsapp.setStatusBarTitle()
        except AttributeError:
            pass

    def build_menu(self):
        """
        重新构建下拉菜单结构。
        采用扁平结构，每个 Profile 直接点击切换，操作项通过子菜单展开。

        @author ygw
        """
        self.menu.clear()

        curr = CursorAuth.get_current_auth()
        profiles = ProfileManager.load_profiles()

        # ---- 当前状态 ----
        if curr and curr.get("has_token"):
            self.current_email = curr.get("email") or "已登录"
            plan = curr.get("plan") or "标准"

            matched_name = ""
            for p_name, p_data in profiles.items():
                if p_data.get("email") == self.current_email:
                    matched_name = p_name
                    break
            self.current_profile_name = matched_name

            if matched_name:
                self.title = matched_name
            else:
                user_prefix = self.current_email.split("@")[0] if "@" in self.current_email else "已登录"
                self.title = user_prefix

            status_title = f"当前: {self.current_email} [{plan}]"
        else:
            self.current_email = ""
            self.current_profile_name = ""
            status_title = "当前: 未登录"
            self.title = "未登录"

        status_item = rumps.MenuItem(status_title, callback=self.on_refresh)
        set_menu_icon(status_item, "person.circle.fill")
        self.menu.add(status_item)
        self.menu.add(rumps.separator)

        # ---- 账号列表区 ----
        header = rumps.MenuItem("账号列表")
        header.set_callback(None)
        set_menu_icon(header, "person.2")
        self.menu.add(header)

        if not profiles:
            empty_item = rumps.MenuItem("暂无保存的账号")
            empty_item.set_callback(None)
            self.menu.add(empty_item)
        else:
            for p_name, p_data in profiles.items():
                p_email = p_data.get("email", "")
                is_active = (
                    p_name == self.current_profile_name
                    or (p_email == self.current_email and bool(p_email))
                )

                if is_active:
                    item_title = f"{p_name}: {p_email} (当前)"
                else:
                    item_title = f"{p_name}: {p_email}"

                profile_menu = rumps.MenuItem(item_title)

                # 子菜单项：切换
                switch_item = rumps.MenuItem("切换至此账号")
                switch_item.set_callback(self._make_switch_cb(p_name))
                set_menu_icon(switch_item, "arrow.right.circle")

                # 子菜单项：重命名
                rename_item = rumps.MenuItem("重命名")
                rename_item.set_callback(self._make_rename_cb(p_name))
                set_menu_icon(rename_item, "pencil")

                # 子菜单项：删除
                delete_item = rumps.MenuItem("删除此账号")
                delete_item.set_callback(self._make_delete_cb(p_name))
                set_menu_icon(delete_item, "trash")

                profile_menu.add(switch_item)
                profile_menu.add(rename_item)
                profile_menu.add(delete_item)

                self.menu.add(profile_menu)

        self.menu.add(rumps.separator)

        # ---- 操作区 ----
        save_item = rumps.MenuItem("保存当前账号", callback=self.on_save_current)
        set_menu_icon(save_item, "square.and.arrow.down")
        self.menu.add(save_item)

        if self.current_profile_name:
            sync_item = rumps.MenuItem(
                f"同步 [{self.current_profile_name}] 凭据",
                callback=self.on_sync_current_profile
            )
            set_menu_icon(sync_item, "arrow.triangle.2.circlepath")
            self.menu.add(sync_item)

        login_item = rumps.MenuItem("登录新账号", callback=self.on_login_new)
        set_menu_icon(login_item, "person.badge.plus")
        self.menu.add(login_item)

        self.menu.add(rumps.separator)

        launch_item = rumps.MenuItem("启动 Cursor", callback=self.on_launch_cursor)
        set_menu_icon(launch_item, "power")
        self.menu.add(launch_item)

        restart_item = rumps.MenuItem("重启 Cursor", callback=self.on_restart_cursor)
        set_menu_icon(restart_item, "arrow.clockwise")
        self.menu.add(restart_item)

        config_item = rumps.MenuItem("打开配置目录", callback=self.on_open_config_dir)
        set_menu_icon(config_item, "folder")
        self.menu.add(config_item)

        self.menu.add(rumps.separator)

        quit_item = rumps.MenuItem("退出", callback=self.on_quit)
        set_menu_icon(quit_item, "xmark.circle")
        self.menu.add(quit_item)

        self.refresh_status_bar()

    # ------------------------------------------------------------------
    #  回调工厂方法：使用 set_callback 确保 rumps 正确注册 action
    # ------------------------------------------------------------------

    def _make_switch_cb(self, profile_name):
        """
        生成切换账号的回调函数。

        @author ygw
        @param profile_name: 目标 Profile 名称
        @return: 回调函数
        """
        def callback(sender):
            if profile_name == self.current_profile_name:
                show_notification(
                    "Cursor Switcher",
                    f"当前已处于 [{profile_name}]",
                )
                return

            success = ProfileManager.switch_to_profile(profile_name, restart=True)
            if success:
                show_notification(
                    "账号已切换",
                    f"已切换至 [{profile_name}]",
                    "Cursor 正在以新账号重新启动",
                )
                self.build_menu()
            else:
                show_alert("切换失败", f"无法切换至 [{profile_name}]，请检查终端日志。")
        return callback

    def _make_rename_cb(self, old_name):
        """
        生成重命名 Profile 的回调函数。
        弹窗操作放到子线程中执行，避免阻塞 rumps 主线程导致弹窗不显示。

        @author ygw
        @param old_name: 当前 Profile 名称
        @return: 回调函数
        """
        def callback(sender):
            threading.Thread(
                target=self._do_rename, args=(old_name,), daemon=True
            ).start()
        return callback

    def _do_rename(self, old_name):
        """
        实际执行重命名的逻辑（在子线程中调用 AppleScript 弹窗）。

        @author ygw
        @param old_name: 当前 Profile 名称
        """
        profiles = ProfileManager.load_profiles()
        if old_name not in profiles:
            show_alert("错误", f"Profile [{old_name}] 不存在")
            return

        p_data = profiles[old_name]

        res_name = show_input_dialog(
            title=f"重命名 [{old_name}]",
            message=f"当前邮箱: {p_data.get('email')}\n请输入新名称:",
            default_text=old_name,
            ok="保存",
            cancel="取消",
        )
        if not res_name.clicked:
            return

        new_name = res_name.text.strip()
        if not new_name:
            show_alert("错误", "名称不能为空")
            return

        success = ProfileManager.rename_profile(old_name, new_name)
        if success:
            show_notification("重命名成功", f"[{old_name}] 已改为 [{new_name}]")
            self.build_menu()
        else:
            show_alert("修改失败", "新名称已存在或操作异常")

    def _make_delete_cb(self, profile_name):
        """
        生成删除 Profile 的回调函数。

        @author ygw
        @param profile_name: 待删除的 Profile 名称
        @return: 回调函数
        """
        def callback(sender):
            threading.Thread(
                target=self._do_delete, args=(profile_name,), daemon=True
            ).start()
        return callback

    def _do_delete(self, profile_name):
        """
        实际执行删除的逻辑。

        @author ygw
        @param profile_name: 待删除的 Profile 名称
        """
        confirmed = show_confirm_dialog(
            title="删除确认",
            message=f"确定删除 [{profile_name}] 吗？\n删除后无法通过托盘切换到该账号。",
            ok="删除",
            cancel="取消"
        )
        if confirmed:
            ProfileManager.delete_profile(profile_name)
            show_notification("删除成功", f"[{profile_name}] 已移除")
            self.build_menu()

    # ------------------------------------------------------------------
    #  顶级菜单回调
    # ------------------------------------------------------------------

    def on_refresh(self, sender):
        """刷新菜单状态。 @author ygw"""
        self.build_menu()
        show_notification("Cursor Switcher", "状态已刷新")

    def on_sync_current_profile(self, sender):
        """同步当前凭据到已绑定的 Profile。 @author ygw"""
        if not self.current_profile_name:
            return
        ProfileManager.save_current_as_profile(self.current_profile_name)
        show_notification("凭据同步成功", f"已更新 [{self.current_profile_name}]")
        self.build_menu()

    def on_save_current(self, sender):
        """保存当前登录态为新 Profile。 @author ygw"""
        threading.Thread(target=self._do_save_current, daemon=True).start()

    def _do_save_current(self):
        """实际执行保存操作（子线程）。 @author ygw"""
        curr = CursorAuth.get_current_auth()
        if not curr or not curr.get("has_token"):
            show_alert("无法保存", "当前 Cursor 未检测到有效登录态，请先在 Cursor 中登录。")
            return

        default_name = curr.get("email", "").split("@")[0] or "account"
        response = show_input_dialog(
            title="保存当前账号",
            message=f"当前账号: {curr.get('email')}\n请输入 Profile 别名:",
            default_text=default_name,
            ok="保存",
            cancel="取消",
        )
        if response.clicked:
            p_name = response.text.strip()
            if not p_name:
                show_alert("错误", "名称不能为空")
                return

            ProfileManager.save_current_as_profile(p_name)
            show_notification("保存成功", f"[{p_name}] 已保存", f"邮箱: {curr.get('email')}")
            self.build_menu()

    def on_login_new(self, sender):
        """重置凭据以登录新账号。 @author ygw"""
        threading.Thread(target=self._do_login_new, daemon=True).start()

    def _do_login_new(self):
        """实际执行登录新账号的操作（子线程）。 @author ygw"""
        confirmed = show_confirm_dialog(
            title="登录新账号",
            message="该操作将清理当前登录凭据并重启 Cursor，以便登录新账号。\n\n是否继续？",
            ok="继续",
            cancel="取消"
        )
        if confirmed:
            CursorProcess.close()
            CursorAuth.clear_auth(generate_new_ids=True)
            CursorProcess.launch()
            show_notification(
                "已重置登录状态",
                "Cursor 已重新启动",
                "请在 Cursor 中登录新账号，完成后回到托盘保存。",
            )
            self.build_menu()

    def on_launch_cursor(self, sender):
        """启动 Cursor 客户端。 @author ygw"""
        CursorProcess.launch()

    def on_restart_cursor(self, sender):
        """重启 Cursor 客户端。 @author ygw"""
        CursorProcess.close()
        CursorProcess.launch()
        show_notification("Cursor Switcher", "Cursor 已重启")
        self.build_menu()

    def on_open_config_dir(self, sender):
        """在 Finder 中打开数据目录。 @author ygw"""
        app_dir = str(CursorPath.get_app_data_dir())
        subprocess.run(["open", app_dir])

    @rumps.timer(4)
    def auto_refresh_timer(self, _):
        """定时检测认证变更并静默刷新。 @author ygw"""
        curr = CursorAuth.get_current_auth()
        email = curr.get("email", "") if curr else ""
        if email != self.current_email:
            self.build_menu()

    def on_quit(self, sender):
        """退出托盘应用。 @author ygw"""
        rumps.quit_application()


def main():
    app = CursorTrayApp()
    app.run()


if __name__ == "__main__":
    main()
