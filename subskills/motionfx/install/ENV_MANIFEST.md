# 环境清单（动效引擎专用，2026-12 实测）

| 组件 | 版本 | 用途 | Linux | macOS | Windows | 必需 |
|---|---|---|---|---|---|---|
| Python | 3.12.11（≥3.10） | 运行时 | apt install python3 | brew install python | winget install Python.Python.3.12 | ✅ |
| numpy | 1.26.4 | 矩阵/帧运算 | pip | pip | pip | ✅ |
| opencv-python-headless | 4.11.0.86 | 透视、模糊、混合 | pip | pip | pip | ✅ |
| pillow | 10.4.0 | 文字、卡片、字体 | pip | pip | pip | ✅ |
| scipy | 1.17.1 | 音频滤波（音效） | pip | pip | pip | ✅ |
| ffmpeg | 4.4.2（≥4.4） | 编码、封装 | apt install ffmpeg | brew install ffmpeg | winget install Gyan.FFmpeg | ✅ |
| Noto Sans CJK Black | 20220127 | 中文字形 | apt install fonts-noto-cjk | brew install --cask font-noto-sans-cjk | 系统自带微软雅黑 msyhbd.ttc | ✅ |
| edge-tts | 7.4.2 | 免费配音（上游脚本用） | pip | pip | pip | 可选 |
| mediakit-cli | 平台工具 | 视频 ASR / 字幕识别 | 由云端提供，不公开安装 | — | — | 可选 |
| ffmpeg 滤镜 | 内置 | 抽帧核验、转码 | 随 ffmpeg | 随 ffmpeg | 随 ffmpeg | ✅ |

## 说明

- **npm 不需要**：这条链路是 Python + ffmpeg，没有 Node 依赖。将来若接 Remotion 再补 `npm i remotion`。
- **brew / apt 只装二进制**：ffmpeg 与字体。Python 库全部走 pip，版本锁在 `requirements-lock.txt`。
- **GPU 不需要**：1080p 纯 CPU 渲染，2 核约 1–2 秒/帧；4K 建议 4 核以上。
- **字体是唯一的“玄学”依赖**：Linux 缺 Noto 会出方块，脚本里已做跨平台探测与明确报错，可用 `MOTIONFX_FONT` 指定任意中文字体。
- **mediakit-cli** 属于云平台能力，无法 pip 安装；没有它也能渲染，只是少了 ASR 转字幕那一步。

## 一键重建

- Linux / macOS：`bash install/install_env.sh`
- Windows：`powershell -ExecutionPolicy Bypass -File install\install_env.ps1`
- 只检查不安装：加 `check`（bash）或 `-CheckOnly`（PowerShell）
- 容器：`docker build -t motionfx . && docker run --rm -v %cd%/specs:/app/specs motionfx render specs/demo.json /app/out.mp4`
