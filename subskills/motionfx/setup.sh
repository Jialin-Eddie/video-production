#!/usr/bin/env bash
# 一次性安装依赖：python 库 + ffmpeg + 中文字体（Debian/Ubuntu）
set -e
python3 -m pip install -r requirements.txt
command -v ffmpeg >/dev/null || (sudo apt-get update && sudo apt-get install -y ffmpeg)
ls /usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc >/dev/null 2>&1 || \
  (sudo apt-get update && sudo apt-get install -y fonts-noto-cjk)
python3 make.py doctor
