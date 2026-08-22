#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author ygw

"""
Cursor 图标资源管理。
原始图标存放在项目 assets/ 目录，供菜单栏托盘使用。

assets/
  cursor-app.icns      - 从 Cursor.app 提取的原始应用图标
  cursor-tray.png      - 官方托盘图标 1x（trayTemplate.png）
  cursor-tray@2x.png   - 官方托盘图标 2x（trayTemplate@2x.png）
"""

import shutil
from pathlib import Path

import AppKit
from Foundation import NSMakeSize


PROJECT_ROOT = Path(__file__).resolve().parent
ASSETS_DIR = PROJECT_ROOT / "assets"
PROJECT_ICNS = ASSETS_DIR / "cursor-app.icns"
PROJECT_TRAY_PNG = ASSETS_DIR / "cursor-tray.png"
PROJECT_TRAY_PNG_2X = ASSETS_DIR / "cursor-tray@2x.png"
PROJECT_NOTIFICATION_PNG = ASSETS_DIR / "notification-icon.png"

CURSOR_ICNS_NAME = "Cursor.icns"
CURSOR_TRAY_TEMPLATE = "trayTemplate.png"
CURSOR_TRAY_TEMPLATE_2X = "trayTemplate@2x.png"
NOTIFICATION_ICON_SIZE = 128


def find_cursor_app_root():
    """
    查找本机 Cursor.app 根目录。

    @author ygw
    @return: Cursor.app 路径，未找到返回 None
    """
    search_roots = [
        Path("/Applications"),
        Path.home() / "Applications",
    ]
    for root in search_roots:
        app_path = root / "Cursor.app"
        if app_path.exists():
            return app_path
    return None


def find_cursor_icns():
    """
    查找本机 Cursor 应用图标路径。

    @author ygw
    @return: Cursor.icns 路径，未找到返回 None
    """
    app_root = find_cursor_app_root()
    if not app_root:
        return None
    icns_path = app_root / "Contents" / "Resources" / CURSOR_ICNS_NAME
    return icns_path if icns_path.exists() else None


def find_cursor_tray_template():
    """
    查找 Cursor 官方菜单栏托盘图标（trayTemplate）。

    @author ygw
    @return: (1x路径, 2x路径)，未找到返回 (None, None)
    """
    app_root = find_cursor_app_root()
    if not app_root:
        return None, None

    tray_dir = app_root / "Contents" / "Resources" / "app" / "resources" / "darwin"
    tray_1x = tray_dir / CURSOR_TRAY_TEMPLATE
    tray_2x = tray_dir / CURSOR_TRAY_TEMPLATE_2X

    if tray_1x.exists() and tray_2x.exists():
        return tray_1x, tray_2x
    return None, None


def load_image_from_path(path, size=None):
    """
    从文件路径加载 NSImage。

    @author ygw
    @param path: 图片路径
    @param size: 可选缩放尺寸
    @return: NSImage 或 None
    """
    image = AppKit.NSImage.alloc().initWithContentsOfFile_(str(path))
    if not image:
        return None
    if size:
        image = image.copy()
        image.setSize_(NSMakeSize(size, size))
    return image


def load_cursor_logo_image(size=None):
    """
    加载 Cursor 彩色应用图标。

    @author ygw
    @param size: 可选缩放尺寸
    @return: NSImage 或 None
    """
    if PROJECT_ICNS.exists():
        image = load_image_from_path(PROJECT_ICNS, size)
        if image:
            return image

    icns_path = find_cursor_icns()
    if not icns_path:
        return None

    return load_image_from_path(icns_path, size)


def save_png(image, output_path):
    """
    将 NSImage 保存为 PNG 文件。

    @author ygw
    @param image: NSImage 对象
    @param output_path: 输出路径
    @return: 输出路径
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    tiff = image.TIFFRepresentation()
    bitmap = AppKit.NSBitmapImageRep.imageRepWithData_(tiff)
    png_data = bitmap.representationUsingType_properties_(AppKit.NSPNGFileType, None)
    png_data.writeToFile_atomically_(str(output_path), True)
    return output_path


def create_notification_png(output_path):
    """
    生成通知横幅用 Cursor 彩色图标。

    @author ygw
    @param output_path: 输出路径
    @return: 输出路径
    """
    logo = load_cursor_logo_image(NOTIFICATION_ICON_SIZE)
    if not logo:
        raise RuntimeError("无法从图标文件生成通知图标。")
    return save_png(logo, output_path)


def extract_icons_to_project():
    """
    从本机 Cursor.app 提取官方图标到项目 assets/ 目录。

    @author ygw
    @return: (icns_path, tray_png_path, tray_png_2x_path)
    """
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    source_icns = find_cursor_icns()
    if not source_icns:
        raise FileNotFoundError("未找到本机 Cursor.app，请先安装 Cursor 编辑器。")

    tray_1x, tray_2x = find_cursor_tray_template()
    if not tray_1x or not tray_2x:
        raise FileNotFoundError("未找到 Cursor 官方托盘图标 trayTemplate.png。")

    shutil.copy2(tray_1x, PROJECT_TRAY_PNG)
    shutil.copy2(tray_2x, PROJECT_TRAY_PNG_2X)
    PROJECT_ICNS.write_bytes(source_icns.read_bytes())
    create_notification_png(PROJECT_NOTIFICATION_PNG)

    return PROJECT_ICNS, PROJECT_TRAY_PNG, PROJECT_TRAY_PNG_2X


def resolve_tray_icon_path():
    """
    解析菜单栏托盘图标路径，优先使用 @2x 高清版本。

    @author ygw
    @return: 图标路径字符串，失败返回 None
    """
    if PROJECT_TRAY_PNG_2X.exists():
        return str(PROJECT_TRAY_PNG_2X)
    if PROJECT_TRAY_PNG.exists():
        return str(PROJECT_TRAY_PNG)
    return None


def resolve_notification_icon_path():
    """
    解析系统通知图标路径。

    @author ygw
    @return: PNG 路径，失败返回 None
    """
    if PROJECT_NOTIFICATION_PNG.exists():
        return str(PROJECT_NOTIFICATION_PNG)
    if PROJECT_ICNS.exists():
        return str(PROJECT_ICNS)
    return None
