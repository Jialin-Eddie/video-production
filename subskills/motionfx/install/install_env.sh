#!/usr/bin/env bash
# 动效引擎环境安装（Linux / macOS），幂等，可重复执行
# 用法: ./install_env.sh          安装+自检
#       ./install_env.sh check    只自检，不安装
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
MODE="${1:-install}"
OS="$(uname -s)"

say() { printf "\033[1;36m[env]\033[0m %s\n" "$*"; }
warn() { printf "\033[1;33m[warn]\033[0m %s\n" "$*"; }

# 1) Python
PY=""
for c in python3.12 python3.11 python3.10 python3; do
  if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
done
[ -n "$PY" ] || { echo "缺少 Python 3.10+：Ubuntu 用 apt install python3 python3-pip，macOS 用 brew install python"; exit 1; }
VER=$("$PY" -c 'import sys;print(".".join(map(str,sys.version_info[:3])))')
say "Python $VER ($PY)"
"$PY" -c 'import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)' || { echo "需要 Python >= 3.10"; exit 1; }

# 2) 系统依赖
if [ "$MODE" != "check" ]; then
  if [ "$OS" = "Darwin" ]; then
    command -v brew >/dev/null || { echo "先安装 Homebrew: https://brew.sh"; exit 1; }
    brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
    if [ ! -f "/System/Library/Fonts/PingFang.ttc" ]; then
      brew install --cask font-noto-sans-cjk || warn "字体安装失败，可手动设置 MOTIONFX_FONT"
    fi
  else
    if command -v apt-get >/dev/null; then
      command -v ffmpeg >/dev/null || sudo apt-get update && sudo apt-get install -y ffmpeg
      [ -f /usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc ] || sudo apt-get install -y fonts-noto-cjk
    elif command -v dnf >/dev/null; then
      sudo dnf install -y ffmpeg google-noto-sans-cjk-fonts
    elif command -v pacman >/dev/null; then
      sudo pacman -Sy --noconfirm ffmpeg noto-fonts-cjk
    else
      warn "未识别的包管理器，请手动安装 ffmpeg 与 Noto CJK 字体"
    fi
  fi
fi

# 3) Python 依赖
if [ "$MODE" != "check" ]; then
  say "安装锁定版本的 Python 依赖"
  "$PY" -m pip install --upgrade pip >/dev/null
  "$PY" -m pip install --disable-pip-version-check -r "$HERE/requirements-lock.txt"
fi

# 4) 自检 + 冒烟
say "运行环境自检"
cd "$ROOT"
"$PY" make.py doctor
if [ "$MODE" != "check" ]; then
  say "冒烟渲染 2.8 秒测试片"
  WORKERS="${WORKERS:-2}" "$PY" make.py render specs/smoke.json smoke.mp4
  say "通过：$ROOT/smoke.mp4"
fi
say "完成。日常使用：python3 make.py render specs/<你的spec>.json out.mp4"
