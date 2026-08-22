#!/usr/bin/env bash
set -e

# 获取当前脚本所在物理目录
SOURCE="${BASH_SOURCE[0]}"
while [ -L "$SOURCE" ]; do
  DIR="$( cd -P "$( dirname "$SOURCE" )" >/dev/null 2>&1 && pwd )"
  SOURCE="$(readlink "$SOURCE")"
  [[ $SOURCE != /* ]] && SOURCE="$DIR/$SOURCE"
done
PROJECT_DIR="$( cd -P "$( dirname "$SOURCE" )" >/dev/null 2>&1 && pwd )"

echo "⚡ 正在安装 Cursor Account Switcher 全局命令与托盘组件..."

# 确保项目内图标资源存在
if [ ! -f "$PROJECT_DIR/assets/cursor-app.icns" ] || [ ! -f "$PROJECT_DIR/assets/cursor-tray.png" ] || [ ! -f "$PROJECT_DIR/assets/cursor-tray@2x.png" ] || [ ! -f "$PROJECT_DIR/assets/notification-icon.png" ]; then
    echo "📦 正在从本机 Cursor.app 提取原始图标到 assets/ ..."
    python3 "$PROJECT_DIR/scripts/extract_icons.py" || true
fi

# 安装 terminal-notifier（系统通知自定义图标）
if ! command -v terminal-notifier >/dev/null 2>&1; then
    if command -v brew >/dev/null 2>&1; then
        echo "📦 正在安装 terminal-notifier（通知显示 Cursor 图标）..."
        brew install terminal-notifier >/dev/null 2>&1 || true
    else
        echo "⚠ 未安装 terminal-notifier，通知将显示默认图标。可执行: brew install terminal-notifier"
    fi
fi

# 安装菜单栏所需轻量依赖 rumps
if ! python3 -c "import rumps" >/dev/null 2>&1; then
    echo "📦 正在安装 macOS 菜单栏支持库 rumps..."
    pip3 install rumps >/dev/null 2>&1 || true
fi

# 确保脚本有执行权限
chmod +x "$PROJECT_DIR/cursor_switch.py"
chmod +x "$PROJECT_DIR/cursor-switch"

# 创建 local bin 软链接
LOCAL_BIN="$HOME/.local/bin"
mkdir -p "$LOCAL_BIN"
ln -sf "$PROJECT_DIR/cursor-switch" "$LOCAL_BIN/cursor-switch"
ln -sf "$PROJECT_DIR/cursor-switch" "$LOCAL_BIN/cs"

# 检查 PATH 和 shell 配置
SHELL_RC=""
if [ -n "$ZSH_VERSION" ] || [ "$SHELL" = "/bin/zsh" ]; then
    SHELL_RC="$HOME/.zshrc"
elif [ -n "$BASH_VERSION" ] || [ "$SHELL" = "/bin/bash" ]; then
    SHELL_RC="$HOME/.bashrc"
fi

if [ -n "$SHELL_RC" ] && [ -f "$SHELL_RC" ]; then
    if ! grep -q "cursor-switch" "$SHELL_RC"; then
        echo "" >> "$SHELL_RC"
        echo "# Cursor Account Switcher" >> "$SHELL_RC"
        echo "export PATH=\"$LOCAL_BIN:\$PATH\"" >> "$SHELL_RC"
        echo "alias cursor-switch=\"$PROJECT_DIR/cursor-switch\"" >> "$SHELL_RC"
        echo "alias cs=\"$PROJECT_DIR/cursor-switch\"" >> "$SHELL_RC"
    fi
fi

echo "✔ 安装成功！"
echo "👉 请运行 'source $SHELL_RC' 或重启终端以生效。"
echo "👉 之后可在任意路径下使用 'cs' 或 'cursor-switch' 命令。"
echo "👉 启动托盘: cs tray -d"
