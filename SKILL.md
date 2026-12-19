---
name: video-production
description: 拆解参考视频的镜头节奏，将中文口播、数据、图表、素材或分镜制作成带字幕的横竖版动效视频。用于财经科普、数据比较、动效包装、批量短片、镜头拆解、视频回归检查和逐句高亮、差距度量、节时换算、利润桥接、图表美化、横竖版重排、数据特写与视觉设计。
---

# 视频制作 2.5.1

数据图表先读 [图表设计与两轮选片](references/charts.md)。需要探索设计、优化成片或选优时，按同一脚本生成五支完整候选（含原版），独立评审后做第二轮对照。保留原胜者，记录未解决的缺陷。

在输出工作目录操作，先定位本技能根目录并用绝对路径代入下列变量。禁止在已安装目录内写输出。要求 Python 3.10+、FFmpeg 和 ffprobe、Noto CJK 字体。先运行 `python "$ROOT/check_env.py"`，缺依赖时在当前运行环境安装 `python -m pip install -r "$ROOT/subskills/motionfx/requirements.txt"`。用 MOTIONFX_FONT 指定本地中文字体。自动识别语音另外需要 faster-whisper 和模型。

## 先明确观众要看懂什么

- 列每镜的口播、证据来源、单位、起止秒、关注对象、引导动作和阅读停留时间。用户已有准确数据或分镜就直接采用。缺数据时要求来源，演示数据标明模拟。
- 逐句判断该保持哪个对象。一个比较过程用同一坐标轴和多个事件，避免每次切换字幕都重新长柱。按词的真实时间戳定位事件，只有文本时标成估时。先核对差值和单位；百分比之间的算术差用百分点。
- 给定参考片时先执行拆解，再审查切点。只分析可用素材；使用自己或有权使用的素材生成新片。不要把启发式分类、草图占位或估时说成实测。
- 没有指定技术时先用内置离线图表和字幕。需要其他特效时查 [旧版特效字段](references/legacy-effects.md)，仅沿用其非图表特效参数。旧版示例含未附的素材，旧版时长、字幕、缓存、图表和基线说明由下文取代。

## 用一条可验证的论点选图

先读 [视觉编排](references/design.md) 的「让图形承担解释」。先问观众需要对比、累计还是解释增减。小差距用 gap 标尺，重复单次节省用 scale，期初到期末的两个贡献用 bridge。向用户交代基准、单位和关键假设。让每一步画面提供上一帧没有的证据，勿用字幕报出图中未曾演示的换算。标签高亮本身不等于完成解释。

## 先设计样张，再渲染全片

- 先阅读 [美术指导](references/direction.md)。对未指定风格的动态图形先出三套样张，检查构图、动作和衔接，明确选用方向及舍弃理由。使用选定的分镜渲染，若有越界或遮挡应修复后再交付。

- 阅读 [视觉编排](references/design.md)。按用户用途选明暗风格，把 theme 写进分镜，不要只在文字里描述。未指定时，知识解释优先 light，暗场演示优先 dark。一个段落保持同一色板，用一个强调色引导阅读。要求还原旧版时用 classic。
- 先写一句观众看完应知道的结论，定主角和单位。引句用 typing，整数特写用 counter，多项比较用 chart。拆比较、找峰值、给结论三步应有顺序，不能为了动而反复切镜。优先让主角出现在词义对应的那一拍。
- 逐镜检查入场、焦点变更后 0.35 秒和停留帧。看缩小到手机尺寸是否读得清，核对负号、单位、零轴、比较基准、来源和字幕边距。重排长标签或拆镜，不把整张横图等比缩进竖屏。报告实际检查过的画幅和仍需人看的地方。

## 工作命令

设 `M="$ROOT/subskills/motionfx"`。渲染前将示例复制到工作区，避免覆盖用户已有文件。直接渲染全程离线，示例含合成音效，无旁白。

```bash
cp "$M/specs/quarterly.json" story.json
python "$M/make.py" render story.json preview.mp4
python "$M/tools/make_film.py" --script story.json --outdir output
python "$M/tools/make_film.py" --script story.json --vo narration.wav --outdir voiced
python "$ROOT/subskills/teardown/scripts/teardown.py" input.mp4 --outdir analysis --graphics
```

- 根据 [分镜与验收](references/story.md) 编辑 story.json。外部脚本生成 film.json、film.mp4 与 probe.json。传入音轨就是最终声音，会按实际总长成比例重排镜头和事件，不自动识别逐词位置。要精确同步，先准备逐句时长与事件，合计匹配音频。无脚本的旧八镜案例需要另外补素材，避免作为默认入口。
- 拆片用 FFmpeg 检测大幅转场。固定背景图文片可加 --graphics 复查局部突变，查 supplemental_cuts 和 sheet.jpg 避免把光闪、换字当成切镜。实拍片默认省略此选项。spec_source.json 保留检测到的全部时间段，默认仅前 60 镜做图像统计，详见 [拆片参数](references/legacy-teardown.md)。逐镜替换占位文字或图片后再出片。
- 批处理用 `python "$M/make.py" batch queue.json`，参考 [队列示例](references/queue.json)。相对路径以队列目录为准。只有配置、素材、字体、渲染源码与成片指纹吻合，且媒体探测通过，才可跳过。更换运行库、系统或编码器后加 --force。
- 审片通过后才用 `python "$M/make.py" verify story.json --update` 建立同环境帧基线。以后去掉 --update 比对，新增或删除镜头都会报告变化。抽样不能覆盖音频和所有画面。交付前检查媒体轨、整片时长、横竖版边缘、每次触发前后和最后一帧，并提供可编辑分镜。

## 运动设计与复核

制作无声动态图形时，先确定一个能在下一镜改变形态的元素。先画入场、中间、收尾三态，再选择合适的运动。轻重对照用时间和间距完成。剪辑时保留主角的落点，检查第一次进位、最大宽度、换行和切镜前后各三帧。按 [运动设计量表](references/am1.md) 分别检查完成度与设计表现。不要把停留时间、特效数量或自动检测当成美感得分。具体分镜参见 [视觉编排](references/design.md) 的 2.2 节。
