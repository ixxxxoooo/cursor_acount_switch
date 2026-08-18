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
            title="👤 Cursor",
            quit_button=None  # 自定义退出按钮
        )
        self.current_email = ""
        self.current_profile_name = ""
        self.build_menu()

    def build_menu(self):
        """重新构建下拉菜单结构"""
        self.menu.clear()

        # 1. 获取当前登录状态与 Profiles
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

            status_title = f"● 当前登录: {self.current_email} [{plan}]"
            # 托盘顶部图标：显示用户图标与当前账号别名
            if matched_name:
                bar_title = f"👤 {matched_name}"
            else:
                user_prefix = self.current_email.split("@")[0] if "@" in self.current_email else "已登录"
                bar_title = f"👤 {user_prefix}"
        else:
            self.current_email = ""
            self.current_profile_name = ""
            status_title = "○ 当前状态: 未登录"
            bar_title = "👤 未登录"

        self.title = bar_title

        # 添加状态栏信息项 (点击可手动刷新状态)
        status_item = rumps.MenuItem(status_title, callback=self.on_refresh)
        self.menu.add(status_item)
        self.menu.add(rumps.separator)

        # 2. 账号 Profiles 列表
        self.menu.add(rumps.MenuItem("--- 账号列表 (点击切换) ---"))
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
                item_title = f"{prefix}👤 {p_name}: {p_email}{p_remark}"
                
                # 创建带二级子菜单的 Profile 项
                profile_menu = rumps.MenuItem(item_title)
                if is_active:
                    profile_menu.state = 1

                # 二级子菜单：立即切换
                switch_sub = rumps.MenuItem(
                    f"👉 切换至此账号 ({p_name})",
                    callback=self.make_switch_callback(p_name)
                )
                profile_menu.add(switch_sub)

                # 二级子菜单：重命名别名与备注
                rename_sub = rumps.MenuItem(
                    f"✏️ 重命名 / 修改备注...",
                    callback=self.make_rename_callback(p_name)
                )
                profile_menu.add(rename_sub)

                # 二级子菜单：删除该 Profile
                delete_sub = rumps.MenuItem(
                    f"🗑️ 删除此 Profile",
                    callback=self.make_delete_callback(p_name)
                )
                profile_menu.add(delete_sub)

                self.menu.add(profile_menu)

        self.menu.add(rumps.separator)

        # 3. 常用操作
        self.menu.add(rumps.MenuItem("💾 保存当前登录态为新 Profile...", callback=self.on_save_current))
        if self.current_profile_name:
            self.menu.add(rumps.MenuItem(f"🔄 同步更新当前 [{self.current_profile_name}] 凭据", callback=self.on_sync_current_profile))
        
        self.menu.add(rumps.MenuItem("🆕 准备登录全新账号...", callback=self.on_login_new))
        self.menu.add(rumps.MenuItem("🚀 启动 / 唤醒 Cursor", callback=self.on_launch_cursor))
        self.menu.add(rumps.MenuItem("🔄 重启 Cursor 客户端", callback=self.on_restart_cursor))
        self.menu.add(rumps.MenuItem("📁 打开配置与备份目录", callback=self.on_open_config_dir))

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
                rumps.alert(title="切换失败", message=f"无法切换至 [{profile_name}]，请查看终端日志。")
        return callback

    def make_rename_callback(self, old_name):
        """生成针对特定 Profile 的重命名回调"""
        def callback(sender):
            profiles = ProfileManager.load_profiles()
            if old_name not in profiles:
                rumps.alert(title="错误", message=f"Profile [{old_name}] 不存在！")
                return

            p_data = profiles[old_name]
            old_remark = p_data.get("remark", "")
            
            # 弹窗 1：新名称
            win_name = rumps.Window(
                message=f"当前账号邮箱: {p_data.get('email')}\n请输入新的 Profile 名称:",
                title=f"重命名 [{old_name}]",
                default_text=old_name,
                ok="下一步",
                cancel="取消",
                dimensions=(300, 24)
            )
            res_name = win_name.run()
            if not res_name.clicked:
                return

            new_name = res_name.text.strip()
            if not new_name:
                rumps.alert(title="错误", message="名称不能为空！")
                return

            # 弹窗 2：新备注
            win_remark = rumps.Window(
                message=f"请输入备注说明 (例如: 公司号/个人号):",
                title=f"修改备注",
                default_text=old_remark,
                ok="保存修改",
                cancel="跳过",
                dimensions=(300, 24)
            )
            res_remark = win_remark.run()
            new_remark = res_remark.text.strip() if res_remark.clicked else old_remark

            success = ProfileManager.rename_profile(old_name, new_name, new_remark)
            if success:
                rumps.notification(
                    title="修改成功",
                    subtitle=f"Profile [{new_name}] 已更新",
                    message=f"备注: {new_remark or '无'}"
                )
                self.build_menu()
            else:
                rumps.alert(title="修改失败", message="新名称已存在或修改异常！")

        return callback

    def make_delete_callback(self, profile_name):
        """生成删除 Profile 的回调"""
        def callback(sender):
            res = rumps.alert(
                title="删除确认",
                message=f"确定要删除 Profile [{profile_name}] 吗？\n删除后无法通过托盘快速切换到该账号。",
                ok="删除",
                cancel="取消"
            )
            if res == 1:
                ProfileManager.delete_profile(profile_name)
                rumps.notification(
                    title="删除成功",
                    subtitle=f"Profile [{profile_name}] 已移除",
                    message=""
                )
                self.build_menu()
        return callback

    def on_refresh(self, sender):
        """刷新状态"""
        self.build_menu()
        rumps.notification(
            title="状态已刷新",
            subtitle="",
            message="已同步最新的 Cursor 登录状态与 Profile 列表"
        )

    def on_sync_current_profile(self, sender):
        """将当前活跃的凭据同步覆盖到当前绑定的 Profile"""
        if not self.current_profile_name:
            return
        ProfileManager.save_current_as_profile(self.current_profile_name)
        rumps.notification(
            title="凭据同步成功",
            subtitle=f"已更新 [{self.current_profile_name}] 的最新凭据",
            message=""
        )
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

    def on_launch_cursor(self, sender):
        """唤起/打开 Cursor"""
        CursorProcess.launch()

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
