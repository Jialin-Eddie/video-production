# Video Production · 2.5.1

用 JSON 编排中文数据动画，生成带字幕和音效的 MP4。可作为 AI Agent 的 Skill 使用，也可以直接用 Python 和 FFmpeg 在本地运行。

**[分镜示例](subskills/motionfx/specs/quarterly.json) · [参数说明](references/story.md) · [Agent 入口](SKILL.md) · [评测标准](tests/rubric.md)**

## 2.5.1 图表设计与五候选评审

[下载 2.5.1 安装包](video-production-2.5.1.zip) · [两轮选片指南](references/charts.md) · [评测与复跑](evaluation/2.5/) · [72 秒同题对比](evaluation/2.5/Motion-2.5.mp4)

新增原版、布局、运动、组合和创意五种候选，支持单独比较配色与形态。排名图就近标数，差距图用投影带关联两点，桥接图从累计高度展开末柱，换算图按列展开单元。2.5.1 修复了只切换字幕时比较标注重复入场的问题。

12 道新题的同源 AI 盲评中，2.5 相对 2.3 的基础完成度提高 10.42 分，优秀设计提高 13.54 分，图表阅读提高 16.15 分。2 道题达到优秀标准。2.5.1 补丁单独做了逐帧检查与工程回归，未重新盲评。真人校准待完成。

## 2.3 美术指导与运动质感

[下载 2.3 安装包](video-production-2.3.zip) · [美术指导与样张生成](references/direction.md) · [评测与复跑](evaluation/2.3/) · [同题对比视频](evaluation/2.3/Motion-2.3.mp4)

提供 press、signal、play 三种美术方向，以及阻尼运动、跨镜章节标记和样张检查工具。12 组同题对比中，设计分从 53.1 提升到 58.0，新版在 10 组获得多数票。四道纯图表的设计均分下降 4.2 分，优秀作品仍为 1 支。完整评测保留失分项和失败输入。

## 2.2 视觉与运动设计

[完整评测与回放指南](evaluation/2.2/) · [两版同题对比视频](evaluation/2.2/Motion-2.2.mp4) · [AM-1 量表](references/am1.md) · [三平台创作评分表](rubrics/)

新增逐字编排、数字定锚、折页双卡和图表动作衔接。第二轮 12 道新题中，基础完成度从 74.3 提升到 78.8，优秀设计表现从 41.7 提升到 58.3。三位同源 AI 评审共 34/36 票选择新版，1 支达到优秀标准。评测目录保留第一轮未达标记录。

## 2.1 新增视觉解释

[完整评测与复跑指南](evaluation/) · [离线报告](evaluation/visual-review.html) · [新旧版对照视频](evaluation/visual-comparison.mp4) · [设计指南](references/design.md)

| 要回答的问题 | 分镜示例 |
|---|---|
| 接近的数值相差多少？ | [差距标尺 gap](subskills/motionfx/specs/gap.json) |
| 一次节省的时间如何折算成月度工时？ | [数量累计 scale](subskills/motionfx/specs/scale.json) |
| 增减项如何形成期末结果？ | [变化桥接 bridge](subskills/motionfx/specs/bridge.json) |

三道固定题的 AI 视觉评分从 56.7 提高到 87.5。可在评测目录查看评分锚点、分镜和画面。下方为 2.0 的季度图表示例，2.1 可在镜头中设置 `"theme": "classic"` 沿用旧样式。

![季度增速模拟数据。第二季度为 1.4%，比第一季度高 0.2 个百分点。](docs/quarterly.jpg)

示例全长 12 秒，所有数字均为模拟数据。第 2 秒高亮二季度，显示与一季度的差额。第 5 秒把关注点切换到三季度。事件复用同一个坐标轴，便于跟踪变化。

## 生成第一条视频

需要 Python 3.10+、FFmpeg、ffprobe 和中文字体。Debian 或 Ubuntu 可先安装 `ffmpeg fonts-noto-cjk python3-venv`。其他系统可用环境变量 `MOTIONFX_FONT` 指定中文字体文件。

```bash
git clone https://github.com/Jialin-Eddie/video-production.git
cd video-production
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r subskills/motionfx/requirements.txt
python check_env.py
python subskills/motionfx/make.py render subskills/motionfx/specs/quarterly.json preview.mp4
```

以上示例不依赖外部素材、云端接口或 GPU。自检中语音识别和语音合成是可选项。Windows PowerShell 可用 `.venv\\Scripts\\Activate.ps1` 激活环境。将仓库作为 Skill 安装时，保留根目录的 SKILL.md 及其子目录结构。

## 编排镜头

复制分镜示例，在自己的工作目录编辑。每个镜头指定类型和时长，事件时间以镜头开始为零点。下列镜头可以放进 `clips` 数组。

```json
{
  "type": "chart",
  "dur": 5,
  "title": "季度增速（%）",
  "source": "模拟数据",
  "labels": ["一季度", "二季度", "三季度"],
  "values": [1.2, 1.4, 1.1],
  "sub": "哪一季增速最高？",
  "delta_unit": " 个百分点",
  "events": [
    {"at": 2, "focus": 1, "compare": 0, "sub": "二季度比一季度高零点二个百分点"}
  ]
}
```

`focus` 和 `compare` 使用从 0 开始的索引。差额由原始数据计算。图表支持 1–8 个数值，竖屏建议每镜 3–4 项。更换画幅后请检查标题、单位、标签和字幕。

## 制作与拆片

在仓库根目录运行。使用自有或获准使用的素材。

```bash
cp subskills/motionfx/specs/quarterly.json story.json
python subskills/motionfx/tools/make_film.py --script story.json --outdir output
python subskills/motionfx/tools/make_film.py --script story.json --vo narration.wav --outdir voiced
python subskills/teardown/scripts/teardown.py input.mp4 --graphics --outdir analysis
```

- 外部音轨替换合成声音。镜长和事件按音轨总长等比例调整。逐词同步需要提供时间戳。
- 固定背景的图文片可用 `--graphics` 补查局部突变。实拍视频可省略此选项。检查 `sheet.jpg` 和 `spec_source.json`，确认切点并替换占位镜头。
- 支持计数、图表、照片横带、信息卡片、打字等 16 种效果。旧版演示中的图片、音乐及录屏未随附。首次运行请使用上面的季度示例。
- 批处理参见 [队列样例](references/queue.json)。配置、素材、字体或渲染代码变化会让缓存失效。切换编码器或运行环境后加 `--force`。
- 只对可信分镜运行命令，输出路径由调用者指定。公开前请核对素材授权和数据来源。

## 如何复测

只检验当前版本时，先确认样片正确，再用以下命令建立和比对本机的帧基线。

```bash
python subskills/motionfx/make.py verify story.json --update
python subskills/motionfx/make.py verify story.json
```

比较两个版本时，准备各自包含 subskills 的根目录。结果目录须尚不存在。

```bash
python tests/video-eval.py /path/to/video-production-1.5 . video-eval-results
```

固定工程测试覆盖数值、字幕、定时事件、切点传递、交付与重复性。1.5.0 通过 9/25 项，2.0 通过 25/25 项。该测试集针对已知故障，未评价真实观众偏好。20 组随机数据及 16 种效果的抽帧检查单独报告。详见[评测说明](tests/rubric.md)。

## 许可

本项目采用 [MIT License](LICENSE)。外部依赖、字体和用户提供的素材各自遵循其许可。
