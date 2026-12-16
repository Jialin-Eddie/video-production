---
name: video-production
description: 拆解参考视频的镜头节奏，将中文口播、数据、图表、素材或分镜制作成带字幕的横竖版动效视频。用于财经科普、数据比较、动效包装、批量短片、镜头拆解、视频回归检查和逐句高亮。
---

# 视频制作 2.0

在输出工作目录操作，先定位本技能根目录并用绝对路径代入下列变量。禁止在已安装目录内写输出。要求 Python 3.10+、FFmpeg 和 ffprobe、Noto CJK 字体。先运行 `python "$ROOT/check_env.py"`，缺依赖时在当前运行环境安装 `python -m pip install -r "$ROOT/subskills/motionfx/requirements.txt"`。用 MOTIONFX_FONT 指定本地中文字体。自动识别语音另外需要 faster-whisper 和模型。

## 先明确观众要看懂什么

- 列每镜的口播、证据来源、单位、起止秒、关注对象、引导动作和阅读停留时间。用户已有准确数据或分镜就直接采用。缺数据时要求来源，演示数据标明模拟。
- 逐句判断该保持哪个对象。一个比较过程用同一坐标轴和多个事件，避免每次切换字幕都重新长柱。按词的真实时间戳定位事件，只有文本时标成估时。先核对差值和单位；百分比之间的算术差用百分点。
- 给定参考片时先执行拆解，再审查切点。只分析可用素材；使用自己或有权使用的素材生成新片。不要把启发式分类、草图占位或估时说成实测。
- 没有指定技术时先用内置离线图表和字幕。需要其他特效时查 [旧版特效字段](references/legacy-effects.md)，仅沿用其非图表特效参数。旧版示例含未附的素材，旧版时长、字幕、缓存、图表和基线说明由下文取代。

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
