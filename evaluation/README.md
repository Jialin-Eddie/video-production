# 视觉解释力评测 · 2.0 → 2.1

[完整报告（下载 HTML 后离线打开）](visual-review.html) · [24 秒同题对照视频](visual-comparison.mp4) · [评分锚点与门槛](rubric.md) · [复跑脚本](visual-eval.py)

每题固定 8 秒、相同画幅与字幕。两位 AI 评审按五项锚点独立评分，每项 0–4，合计乘 5。基线和排版版共用两位评审，最终版另用两位。分数针对这三道开发题，存在评审尺度差异。不是观众调查。点击下表分数可看四帧证据。

| 任务 | 原版 | 仅改排版 | 2.1 |
|---|---:|---:|---:|
| [准点率差距](1.json) | [55](old/1.png) | [60](draft/1.png) | [90](new/1.png) |
| [节时累计](2.json) | [52.5](old/2.png) | [52.5](draft/2.png) | [80](new/2.png) |
| [利润归因](3.json) | [62.5](old/3.png) | [62.5](draft/3.png) | [92.5](new/3.png) |
| 综合 | 56.7 | 58.3 | 87.5 |

![利润归因的四个阶段](new/3.png)

3 名额外 AI 评审匿名三选一，共 9 次选择均选中 2.1。原始逐项评分、盲选顺序与结果在完整报告第三节和 [report.py](report.py) 中。四帧能体现叙事顺序，不能代替连续播放体验。排版中间版保留评审图，未作为独立软件版本发布。

## 复跑

先按仓库首页安装依赖。在包含本目录的仓库根目录执行，需有 2.0 的提交历史及空闲输出路径。浅克隆可先执行 git fetch --unshallow。

```bash
git worktree add --detach ../video-baseline-2.0 57d326bbab784fd0af7b269101770dbb55e0014a
python evaluation/visual-eval.py ../video-baseline-2.0 . ../video-results
```

运行器自带题目、冻结的评分规则和测试程序。输出 old、new 四帧图、库存视频、20 组随机记录、16 种效果检查和工程检查。请同时检查控制台每种效果的结果。运行器不调用模型，不会自动生成审美分数。复评时请隐藏版本，随机排列同题图像，按量表重新判分。

- [原始冻结清单](frozen.sha256) 在 evaluation 内验证。技能文件清单 [locked.sha256](locked.sha256) 在仓库根目录验证。
- [随机变体](variants.json) 核查送入渲染器的数字与图像尺寸，不等于逐字 OCR。[工程记录](compat/scores.json) · [旧效果抽样](effects.log) · [复跑日志](rerun.log)
- 独立库存任务分别有 [原版输入](stock-old.json)、[原版视频](old/stock.mp4)、[新版输入](stock-new.json)、[新版视频](new/stock.mp4)。两版独立设计分镜，与三道固定题分开统计。
- 在 evaluation 目录执行 python report.py 可从已存证据重建 HTML。bash compare.sh 可从两版的三对 MP4 重建对照片，依赖带 drawtext 的 FFmpeg 和脚本中指定的 Noto CJK 字体。两条命令都会覆盖各自的生成文件，请在副本中运行。
