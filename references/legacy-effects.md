---
name: motion-effects-engine
description: 代码化视频动效引擎。当需要给知识/种草类解说视频制作金属字入场、故障转场、伪3D透视面板、信息卡弹入、数据图表生长、数字滚动计数、遮罩擦除、逐字打字、b-roll推镜等动效，或要按分镜表批量稳定产出同风格包装镜头时使用。输入一份 spec.json（镜头类型+时长+字幕+参数），输出带字幕与音效的 mp4。含确定性渲染校验、素材库引用（lib:id）与批量队列。纯本地渲染，不依赖剪辑软件。
version: 1.5
requires: python3.10+, numpy, opencv-python-headless, pillow, scipy, ffmpeg, fonts-noto-cjk
---

# 动效引擎（motionfx）

## 它解决什么

把"动效"从手工操作变成**可复现的代码**：一条 spec 描述每个镜头用什么动效、多长、什么字幕、哪些参数，引擎逐帧渲染并合成音效，输出 1080p30 成片。同样的 spec 在任何装好依赖的机器上跑出来是同一帧同一帧的结果。

## 三步用起来

```bash
cd subskills/motionfx
python make.py doctor     # 自检，全部 OK 才能离线渲染
python make.py render specs/demo.json demo_out.mp4
```

完整片：`python tools/make_film.py --outdir out_film`（见下文"一条完整片"）。

`WORKERS=4` 可加速（每帧独立，按 CPU 核数并行）。

## 四个进阶子命令（v1.2）

```bash
python make.py verify specs/smoke.json              # 确定性校验：两次渲染对像素
python make.py verify specs/smoke.json --update     # 改过效果后重建基线
python tools/library.py list                        # 素材库索引
python tools/library.py add 新素材.png --kind broll --tags office,night --license own
python tools/batch.py batches/queue_sample.json --dry-run   # 队列校验，生成各条 spec
python tools/batch.py batches/queue_sample.json --workers 8 # 批量渲染，已出片自动跳过
```

- **verify**：每个镜头取 15%/50%/85% 三帧，用两个全新 Ctx 各渲染一遍比 sha1，再和基线逐像素比；退出码 0 通过 / 1 有差异 / 2 结构问题。改了效果流程后先 `--update` 刷基线，之后每次改动都能看出"这帧是不是被我不小心改了"。
- **library**：spec 里写 `"src": "lib:bg_office"` 即可，不用记长路径；`index.json` 记录 kind/tags/license，商用前查授权来源。`lib:` 始终按 skill 自带的 `assets/library/index.json` 解析，spec 放在哪个目录都不影响。
- **batch**：`batches/queue.json` 写多条片子的 clips，`defaults` 统一尺寸/crf；输出 `<outdir>/<id>/{spec.json, <id>.mp4}`，`manifest.csv` 汇总状态；中断后重跑会跳过已完成的片子。
- **timeline / easing**：`motionfx/timeline.py` 负责展开时长、统计总长、结构体检（未知类型、时长过短、字幕超 14 字、缺 src）；`motionfx/easing.py` 提供 10 条命名曲线，spec 里加 `"ease": "outElastic"` 就能换缓动（当前 text3d / cards / panel 已接）。

## 名字标注与总览片

任意 clip 加两个字段，左上角就出现效果名徽标（滑入 + 淡入，底部带镜内进度线），没写这两个字段的镜头完全不受影响：

```json
{"type": "kenburns", "dur": 3.2, "src": "../assets/bg_keyboard.jpg",
 "label": "03 / KENBURNS", "label_sub": "b-roll 缓推镜", "sub": "第三种：实拍缓推镜"}
```

十种动效各一镜的现成总览片就是 `specs/showcase.json`（31s，1080p30，带音效）：

```bash
python make.py render specs/showcase.json out_showcase.mp4
```

## 一条完整片：tools/make_film.py

不是只出包装镜头，而是"文案 → 配音 → spec → 渲染 → 混音"一条龙：

```bash
python tools/make_film.py --outdir out_film --workers 8      # 有网：自动 TTS
python tools/make_film.py --outdir out_film \
    --no-tts --vo vo.wav --durs durs.json                    # 无网：复用别处的配音
```

- 8 句文案写在脚本顶部 `LINES`，改这里就是换选题；镜头类型固定为一条完整的叙事线
- 镜头时长按配音实测长度自动算（`max(2.2, 语音 + 0.3s)`），不用手填
- 产物：`film.json`（可再手改）、`vo.wav`、`film_silent.mp4`、`film.mp4`（带字幕 + 音效 + 口播）
- 沙箱里 TTS 常因 DNS 被拦，此时走 `--no-tts`；配音在另一台机器上用同一份 `LINES` 生成即可，时长对得上

## spec 结构

```json
{
  "size": [1920, 1080], "fps": 30, "out": "out.mp4",
  "clips": [
    {"type": "text3d", "dur": 2.8, "src": "assets/2tian.png",
     "size": 0.62, "sub": "字幕一行不超过十四字", "sfx": "whoosh"},
    {"type": "glitch", "dur": 2.4, "src": "assets/bg.jpg", "burst": 1.1, "sfx": "glitch"},
    {"type": "panel", "dur": 3.4, "src": "assets/ui.png", "width": 0.38,
     "yaw_from": -17, "yaw_to": -4, "reflect": true, "motion_blur": true},
    {"type": "cards", "dur": 3.0, "title": "一句话，两件事",
     "cards": [{"label": "扒财报", "icon": "doc"}, {"label": "整数据", "icon": "chart"}]},
    {"type": "chart", "dur": 2.8, "title": "整理耗时（小时）",
     "values": [30, 12, 2], "labels": ["手动", "半自动", "工作台"]},
    {"type": "counter", "dur": 2.4, "from": 30, "to": 0, "unit": "份年报",
     "chime": true, "chime_at": 2.2, "fade_out": true}
  ]
}
```

`sub` 是镜头级字幕，字号从画面高度 7.2% 起算；若整行超过画布宽度 92%（竖屏常见）会自动缩字号，不需要手算字数。要钉死字号可写 `sub_size`。

## 十种动效与关键参数

| type | 用途 | 关键参数 |
|---|---|---|
| `text3d` | 3D 金属大字弹入 + 光扫 | `src`（黑底金属字 png）、`size`、`in`、`blur_from`、`sweep`、`aberration` |
| `glitch` | 故障转场切入 b-roll | `src`、`burst`（强故障时长）、`aberr`、`zoom_to` |
| `panel` | 截图做伪 3D 透视面板 | `width`（半宽比例，**不写＝0.33 保持素材原始比例**，要更大用 `scale`）、`yaw_from/to`、`depth`（整体错位强度）、`skew`（远端上下收缩，决定"看没看出转过去"）、`crop_h`（源图只露多少，0.72 起滚动）、`crop_y0`（从源图哪个高度开始取窗）、`scroll`（面板内滚动量）、`sheen`（掠光）、`parallax`（背景反向漂移）、`yaw_wave`（持续摆动幅度）、`reflect`、`motion_blur` |
| `cards` | 信息卡弹性入场 + 扫光 | `cards[{label,icon}]`（icon: doc/chart/table）、`stagger`、`y` |
| `chart` | 柱状图生长 + 数字滚动 | `values`、`labels`、`colors`、`title`、`title_x/title_y`（标题位置，给左上徽标让位）、`base_y`（基线高度）、`push`（全程推镜幅度）、`sweep`（扫描光带）、`pulse`（末柱脉冲） |
| `counter` | 计数归零 + 进度条 + 勾选粒子 | `from`、`to`、`unit`、`chime` |
| `wipe` | 遮罩擦除转场 | `src`、`wipe_dur`、`feather`、`dir`（`in` 图像擦入 / `out` 擦出） |
| `typing` | 文字逐字打出 | `text`、`cps`（字/秒） |
| `kenburns` | b-roll 缓慢推镜 | `src`、`z0`、`z1`、`dur` |
| `demo_click` | 界面交互演示：光标移入、hover 脉冲、点击三环涟漪、按压白闪 | `width`（半宽比例，**不写＝0.33 保持素材原始比例**）、`scale`（整体等比缩放，竖屏素材可 1.2 左右放大）、`crop_w`/`crop_x`（横向取哪一段）、`crop_h`/`crop_y`（纵向取哪一段）、`hotspot`（源图归一化坐标）、`cursor_from`、`move_start`、`move_dur`、`click_at`、`ripples` |

## 依赖是硬前提，别当成 skill 自带

Skill 只是"配方 + 代码 + 参数"，真正干活的是下面三层，缺一层就跑不动：

1. **Python 库**：numpy、opencv-python-headless、pillow、scipy（图形、透视、模糊、音频滤波）
2. **系统二进制**：ffmpeg（编码、mux）、fonts-noto-cjk（中文字形，缺了字幕全是方框）
3. **模型服务（可选）**：b-roll 生成、TTS 配音、数字人——这些本地做不了，只能走 API 或商用平台

前两层可以完全离线自包含；第三层必须在联网服务里完成，引擎只负责把它们产出的素材合成进时间轴。

## 移植与稳定性

- 新机器：`./setup.sh` → `make.py doctor`，两分钟恢复
- 不一致风险：字体缺 fallback 会变成方块；opencv 版本差异影响透视插值（可接受）
- 容器化：见 `Dockerfile`，`docker build -t motionfx .`，镜像内自带 ffmpeg 与字体，跨机器一致
- 云端固定环境：把整个目录放进云主机镜像，spec 与素材走对象存储，渲染结果即产物

## 加新效果

在 `motionfx/effects.py` 写一个 `def xxx(ctx, t, clip)` 纯函数（返回 BGR 浮点图），然后注册进文件末尾的 `EFFECTS` 字典即可，spec 里就能用 `"type": "xxx"`。不需要改渲染器。

## 质检清单

- [ ] `doctor` 全绿
- [ ] 每句字幕 ≤14 字，没有压到卡片/图表
- [ ] 快速动效镜头开 `motion_blur`
- [ ] 计数/图表的最终数值与文案一致
- [ ] 音效起点与镜头切换对齐（由 `sfx` 字段自动对齐，手改 spec 后需复核）
- [ ] 输出前抽 5 帧看构图（`ffmpeg -vf select` 抽帧）

## 边界

能做：二维合成、透视变换、遮罩、粒子、文字排版、音效合成、编码。
不能做：写实数字人、真实三维建模与流体、真实产品界面（必须真机录屏）。这三类走生成模型或商用平台，引擎只接素材。
