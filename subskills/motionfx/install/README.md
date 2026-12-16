# 换机器三步重建

## 1. 解压 / 拷贝整个目录

保持目录结构：`make.py`、`motionfx/`、`specs/`、`assets/`、`install/` 在同一层。

## 2. 跑安装脚本

Linux / macOS：

```bash
bash install/install_env.sh
```

Windows（PowerShell）：

```powershell
powershell -ExecutionPolicy Bypass -File install\install_env.ps1
```

脚本做四件事：检查 Python ≥3.10 → 装 ffmpeg 与中文字体 → `pip install -r requirements-lock.txt` → 跑 `doctor` 并渲染一条 2.8 秒冒烟片。全部幂等，可以重复执行；加 `check` / `-CheckOnly` 只体检不安装。

## 3. 确认通过

屏幕上应出现：

```
python:numpy   OK  1.26.4
...
结论：全部就绪，可离线渲染
```

并且目录里多出 `smoke.mp4`（2.8 秒，有字、有计数、有声）。

## 日常使用

```bash
python3 make.py render specs/demo.json out.mp4          # Linux/macOS
py -3 make.py render specs\demo.json out.mp4            # Windows
WORKERS=4 python3 make.py render specs/demo.json out.mp4  # 指定并行数
```

## 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 字幕是方块 | 缺中文字体 | 装 Noto CJK，或 `export MOTIONFX_FONT=/path/字体.ttc` |
| `ffmpeg: command not found` | 未装或未进 PATH | 重开终端；Windows 装完需刷新 PATH |
| 中文目录读图失败 | 老版本无安全读写 | 本引擎已内置 `imdecode/imencode`，确认用的是本包代码 |
| 渲染很慢 | 并行数低 | `WORKERS=核数`，1080p 建议 ≥4 |
| Windows 多进程报错 | 进程模型 | 本引擎在 Windows 自动用 spawn，无需手动处理 |
