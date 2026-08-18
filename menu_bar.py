#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Cursor Account Switcher - macOS 菜单栏托盘应用
常驻 Mac 顶部状态栏，提供一键查看、保存、重命名、切换 Cursor 账号体验。
"""

import sys
import os
import subprocess
from pathlib import Path

# 引入核心业务逻辑
from cursor_switch import (
    CursorAuth,
    ProfileManager,
    CursorProcess,
    CursorPath
)

try:
    import rumps
except ImportError:
    print("❌ 缺少 rumps 库，正在尝试自动安装...")
    subprocess.run([sys.executable, "-m", "pip", "install", "rumps"])
    import rumps


class CursorTrayApp(rumps.App):
    def __init__(self):
        super(CursorTrayApp, self).__init__(
            name="Cursor Switcher",
            title="⚡ Cursor",
            quit_button=None  # 自定义退出按钮
        )
        self.current_email = ""
        self.current_profile_name = ""
        self.build_menu()

    def build_menu(self):
        """重新构建下拉菜单结构"""
        self.menu.clear()

        # 1. 获取当前登录状态
        curr = CursorAuth.get_current_auth()
        profiles = ProfileManager.load_profiles()

        if curr and curr.get("has_token"):
            self.current_email = curr.get("email") or "已登录"
            plan = curr.get("plan") or "标准"
            
            # 找到匹配的 profile 名字
            matched_name = ""
            for p_name, p_data in profiles.items():
                if p_data.get("email") == self.current_email:
                    matched_name = p_name
                    break
            self.current_profile_name = matched_name

            status_title = f"● 当前: {self.current_email} [{plan}]"
            bar_title = f"⚡ {matched_name}" if matched_name else f"⚡ {self.current_email.split('@')[0]}"
        else:
            self.current_email = ""
            self.current_profile_name = ""
            status_title = "○ 当前状态: 未登录"
            bar_title = "⚡ 未登录"

        self.title = bar_title

        # 添加状态栏信息项 (点击可重新检查)
        status_item = rumps.MenuItem(status_title, callback=self.on_refresh)
        self.menu.add(status_item)
        self.menu.add(rumps.separator)

        # 2. 账号 Profiles 列表
        self.menu.add(rumps.MenuItem("--- 账号列表 (点击直接切换) ---"))
        if not profiles:
            empty_item = rumps.MenuItem("  (暂无保存的账号，请先保存)")
            self.menu.add(empty_item)
        else:
            for p_name, p_data in profiles.items():
                p_email = p_data.get("email", "")
                p_plan = p_data.get("plan", "")
                p_remark = f" ({p_data.get('remark')})" if p_data.get("remark") else ""
                is_active = (p_name == self.current_profile_name or (p_email == self.current_email and bool(p_email)))
                
                prefix = "✓ " if is_active else "  "
                user_logo = "👑" if "pro" in str(p_plan).lower() else "👤"
                item_title = f"{prefix}{user_logo} {p_name}: {p_email}{p_remark}"
                
                # 绑定切换回调函数
                item = rumps.MenuItem(item_title, callback=self.make_switch_callback(p_name))
                if is_active:
                    item.state = 1
                self.menu.add(item)

        self.menu.add(rumps.separator)

        # 3. 常用操作
        self.menu.add(rumps.MenuItem("💾 保存当前登录态为 Profile...", callback=self.on_save_current))
        self.menu.add(rumps.MenuItem("✏️ 重命名/修改 Profile 别名...", callback=self.on_rename_profile))
        self.menu.add(rumps.MenuItem("🆕 准备登录新账号...", callback=self.on_login_new))
        self.menu.add(rumps.MenuItem("🔄 重启 Cursor", callback=self.on_restart_cursor))
        self.menu.add(rumps.MenuItem("📂 打开配置目录", callback=self.on_open_config_dir))

        self.menu.add(rumps.separator)
        self.menu.add(rumps.MenuItem("🚪 退出托盘程序", callback=self.on_quit))

    def make_switch_callback(self, profile_name):
        """生成切换账号的回调函数"""
        def callback(sender):
            if profile_name == self.current_profile_name:
                rumps.notification(
                    title="Cursor Account Switcher",
                    subtitle="无需切换",
                    message=f"当前已处于 [{profile_name}] 账号"
                )
                return

            # 执行切换
            success = ProfileManager.switch_to_profile(profile_name, restart=True)
            if success:
                rumps.notification(
                    title="Cursor 账号已切换",
                    subtitle=f"已成功切换至 [{profile_name}]",
                    message="Cursor 正在以新账号重新启动..."
                )
                self.build_menu()
            else:
                rumps.alert(title="切换失败", message=f"无法切换至 [{profile_name}]，请查看日志。")
        return callback

    def on_refresh(self, sender):
        """刷新状态"""
        self.build_menu()

    def on_save_current(self, sender):
        """保存当前登录态"""
        curr = CursorAuth.get_current_auth()
        if not curr or not curr.get("has_token"):
            rumps.alert(title="无法保存", message="当前 Cursor 未检测到有效登录态，请先在 Cursor 中登录账号！")
            return

        default_name = curr.get("email", "").split("@")[0] or "account"
        window = rumps.Window(
            message=f"当前账号: {curr.get('email')}\n请输入要保存的 Profile 别名:",
            title="保存当前 Cursor 账号",
            default_text=default_name,
            ok="保存",
            cancel="取消",
            dimensions=(300, 24)
        )
        response = window.run()
        if response.clicked:
            p_name = response.text.strip()
            if not p_name:
                rumps.alert(title="错误", message="Profile 名称不能为空！")
                return

            ProfileManager.save_current_as_profile(p_name)
            rumps.notification(
                title="保存成功",
                subtitle=f"Profile [{p_name}] 已保存",
                message=f"绑定邮箱: {curr.get('email')}"
            )
            self.build_menu()

    def on_rename_profile(self, sender):
        """重命名已保存的 Profile"""
        profiles = ProfileManager.load_profiles()
        if not profiles:
            rumps.alert(title="提示", message="暂无已保存的 Profile，请先保存账号！")
            return

        names_list = "\n".join([f"• {k} ({v.get('email')})" for k, v in profiles.items()])
        window = rumps.Window(
            message=f"当前已有的 Profile 列表:\n{names_list}\n\n请输入【原名称 -> 新名称】(例如: {list(profiles.keys())[0]} -> new_name):",
            title="重命名 Profile",
            default_text=f"{list(profiles.keys())[0]} -> ",
            ok="确定修改",
            cancel="取消",
            dimensions=(320, 24)
        )
        response = window.run()
        if response.clicked:
            text = response.text.strip()
            if "->" in text:
                parts = [p.strip() for p in text.split("->")]
                old_name, new_name = parts[0], parts[1]
            elif " " in text:
                parts = text.split()
                old_name, new_name = parts[0], parts[1]
            else:
                rumps.alert(title="格式错误", message="请输入类似 '旧名称 -> 新名称' 的格式！")
                return

            if not old_name or not new_name:
                rumps.alert(title="错误", message="原名称和新名称不能为空！")
                return

            if old_name not in profiles:
                rumps.alert(title="错误", message=f"未找到原名称 [{old_name}]！")
                return

            success = ProfileManager.rename_profile(old_name, new_name)
            if success:
                rumps.notification(
                    title="重命名成功",
                    subtitle=f"[{old_name}] 已更名为 [{new_name}]",
                    message="Profile 列表已刷新"
                )
                self.build_menu()
            else:
                rumps.alert(title="修改失败", message="重命名失败，请检查名称是否重复。")

    def on_login_new(self, sender):
        """重置凭据准备登录新账号"""
        response = rumps.alert(
            title="准备登录全新账号",
            message="该操作将清理当前 Cursor 登录凭据并自动重启 Cursor，以便您登录新账号。\n\n是否继续？",
            ok="继续",
            cancel="取消"
        )
        if response == 1:
            CursorProcess.close()
            CursorAuth.clear_auth(generate_new_ids=True)
            CursorProcess.launch()
            rumps.notification(
                title="已重置登录状态",
                subtitle="Cursor 已重新拉起",
                message="请在打开的 Cursor 中登录新账号，登录后在托盘点击「保存当前登录态」即可！"
            )
            self.build_menu()

    def on_restart_cursor(self, sender):
        """重启 Cursor"""
        CursorProcess.close()
        CursorProcess.launch()
        rumps.notification(
            title="Cursor 已重启",
            subtitle="",
            message="Cursor 客户端已重新启动"
        )
        self.build_menu()

    def on_open_config_dir(self, sender):
        """在 Finder 中打开数据目录"""
        app_dir = str(CursorPath.get_app_data_dir())
        subprocess.run(["open", app_dir])

    @rumps.timer(4)
    def auto_refresh_timer(self, _):
        """定时检测认证变更并静默刷新"""
        curr = CursorAuth.get_current_auth()
        email = curr.get("email", "") if curr else ""
        if email != self.current_email:
            self.build_menu()

    def on_quit(self, sender):
        """退出托盘应用"""
        rumps.quit_application()


def main():
    app = CursorTrayApp()
    app.run()


if __name__ == "__main__":
    main()
