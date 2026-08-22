#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author ygw

"""
从本机 Cursor.app 提取官方图标到项目 assets/ 目录。
"""

import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from icon_assets import extract_icons_to_project


def main():
    """命令行入口。 @author ygw"""
    icns_path, tray_png, tray_png_2x = extract_icons_to_project()
    print(f"原始图标: {icns_path}")
    print(f"托盘 1x: {tray_png}")
    print(f"托盘 2x: {tray_png_2x}")
    from icon_assets import PROJECT_NOTIFICATION_PNG
    print(f"通知图标: {PROJECT_NOTIFICATION_PNG}")


if __name__ == "__main__":
    main()
