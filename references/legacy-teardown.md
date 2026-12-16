---
name: video-teardown
description: 视频拆解与动效反编译。当拿到一条别人的成片（或自己的旧片），需要把它化验成"能照着做的参数"时使用：分辨率/帧率/码率、镜头切点与节奏分布、四段结构占比、素材分层（实拍/录屏/图形动效）、逐句文案与语速、字幕规格，并直接产出 motionfx 可用的 spec 骨架。输出 report.md、shots.csv、spec_source.json、frames/、sheet.jpg、可选 SRT。
version: 1.0
requires: python3.10+, ffmpeg, numpy, opencv-python-headless, pillow; 可选 faster-whisper（本地 ASR）
---

# 视频拆解（video-teardown）

## 它解决什么

看到一条好片，人会说"这个动效不错"，但说不清时长、切点、字号、语速。这个 skill 把它们变成数字：**一条命令跑完，出一份能直接改成分镜表的报告，再交一份 spec 骨架给 `motion-effects-engine` 渲染。**

## 前置合规（先读，不可跳过）

- 只处理**你自己拍的、客户授权的、或平台公开可访问**的素材。视频号这类封闭生态抓不了也不该破解，让用户上传原片即可。
- 拆解产物是**参数与方法**（时长、字号、节奏、动效类型），不是原片本身：不切片二次分发、不逐帧复用他人画面、不搬运文案。
- 报告里必须保留来源与授权状态一行，交付前自己核一遍。

## 三条命令

```bash
# 1) 基础拆解（不装 ASR 也能跑）
python scripts/teardown.py 原片.mp4 --outdir out

# 2) 带文案与字幕统计（需 pip install faster-whisper）
python scripts/teardown.py 原片.mp4 --outdir out --asr --model small

# 3) 长片嫌抽帧多，限制数量
python scripts/teardown.py 原片.mp4 --outdir out --max-frames 40 --scene 0.30
```

跑完 out/ 里有：

| 文件 | 用途 |
|---|---|
| `report.md` | 七节报告：基础参数 / 节奏 / 素材分布 / 逐镜表 / 解说 / 动效映射 / 下一步 |
| `shots.csv` | 逐镜起止、时长、亮度、饱和、边缘密度、运动量、类型候选 |
| `spec_source.json` | 四段式 spec 骨架，改 `dur` `src` 文案就能渲染 |
| `frames/shot_XX.jpg` | 每镜代表帧 |
| `sheet.jpg` | 带镜号与时间码的缩略拼图（汇报直接用这张） |
| `sentences.json` / `subs.srt` | 逐句文案与字幕（开 `--asr`） |

## 判读方法（脚本只给数，结论靠这四条）

1. **节奏**：平均每镜 <2.5s 是快剪信息流；3–5s 是知识解说；>8s 说明靠单镜内动效撑（面板/录屏）。
2. **素材分布**：深底+文字边缘多 = 图形动效，占 15% 左右是包装合理区间；实拍 >60% 说明以画面为主、动效只是转场。
3. **解说**：>0.4s 停顿几乎没有、语速 7 字/秒上下，基本是 TTS 或剪掉换气；真人讲解会留 3–5 处呼吸口。
4. **字幕规格**：单行字数 ÷ 画面高度是硬参数，1080p 常见 14 字 / 约 80px 字高 / 底部 88%。

脚本的"类型候选"只按像素统计猜（深底、边缘密度、运动量），**必须打开 sheet.jpg 人工复核一遍**再进 spec。

## 和动效引擎怎么接

```
teardown.py  →  report.md / shots.csv  →  人工改 spec_source.json  →  make.py render  →  成片
```

- 时长：`spec_source.json` 的四段比例来自实测模板（16.6/14.8/47/21.6），逐镜对不上就以 `shots.csv` 的真实时长为准。
- 类型映射：深底大字 `text3d`、段落切换 `glitch`、截图倾斜 `panel`、界面操作 `demo_click`、汇总 `cards`、数据 `chart`/`counter`、擦除 `wipe`、实拍推拉 `kenburns`。
- 素材缺口：原片的实拍与真机录屏不能复用，用自己的素材或生成图替换；替换后重跑一次 `make.py doctor` 再渲染。

## 安装与依赖

```bash
# Windows（PowerShell）
winget install Gyan.FFmpeg
python -m pip install numpy "opencv-python-headless==4.11.0.86" pillow
# 可选 ASR
python -m pip install faster-whisper
```

- **ffmpeg 必须在 PATH**，`ffprobe` 同源；缺了第一步就报错。
- opencv 的 wheel 版本号是 `4.11.0.86`，写 `4.11.0` 会装不上。
- 读帧用 `imdecode + np.fromfile`，直接用 `cv2.imread` 在中文路径下返回 None。
- `faster-whisper` 首次会下模型（small ≈ 480MB）；离线机器就别开 `--asr`，改用平台 ASR 出 srt 再喂进来。

## 常见坑

| 现象 | 原因 | 处理 |
|---|---|---|
| 只切出 1 个镜头 | 全片渐变转场或阈值太高 | `--scene 0.25` 再跑，或改看 `sheet.jpg` 人工切 |
| 切点特别碎（几十个/10s） | 片内有强烈闪烁或抖动 | `--scene 0.4`，并只信时长达 0.5s 以上的镜头 |
| 抽帧全黑 | `-ss` 落在淡入或转场 | 取镜头中点（脚本已如此），仍黑就换 30% 处 |
| 中文字幕变成方框 | 缺 CJK 字体 | 装 Noto CJK 或指定 `C:/Windows/Fonts/msyhbd.ttc` |
| 音轨检测不到 | 视频无声或音轨在第二轨 | `ffprobe -show_streams` 看 `codec_type=audio` |

## 边界

能做：参数化验、切点、逐句文案、素材分层、spec 骨架、质检对照。
不能做：闭源平台的登录态抓取、DRM 解密、自动判断"这个动效是 AE 还是 PR 做的"——工具归属靠叠层特征推断（硬切次数、故障层是否整屏统一、b-roll 是否参数化匀速），报告里写"推断"不写"确定"。
