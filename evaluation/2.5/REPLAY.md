# 2.5 设计实验复核

在解压目录执行 sha256sum -c manifest.sha256。建议复制后复跑，避免覆盖原始影像。依赖 Python 3.10+、FFmpeg、ffprobe、Noto CJK 和 v25/subskills/motionfx/requirements.txt。此轮使用 OpenCV 5.1。字体和编解码器版本可能影响像素哈希。

## 证据位置
- lab25/protocol.md 和 rubric.md 为事先约定。lock、locked、inputs 分别验证协议、冻结源文件和独立命题。
- dev 内 A–E 为首轮五个匿名方案，F 和 G 为配色及形态消融，X–Z 是独立复评。原版与 2.3 的解码图像校验见 parity.log。devkey.json、secondkey.json 是映射。first.json、second.json 为两个独立评审选片和返工记录。ablation.json 为另一名评审独立给出的 28 份评分。组合含多项改变，单项是渲染器的干预维度，视觉效果可能互相影响。
- blind 内为时间表和完整无声片。key.json 每行依次为基线、新版；refkey.json 是技术样例。raw 中每名评审先保存 JSON，再按 pairs 序列写选票。metrics 的曲线为相邻帧灰度差至少 16 的像素比例，用于定位运动峰，不能替代观众研究。scores.csv 为逐题中位数，ablation.csv 为开发集汇总。
- 工程证据见 regression.log、recheck25。smoke 日志是产品两轮命令的另一次试运行，随机编号与开发实验不同。技术样例的原件、署名、来源和许可在 refs。示例不用于版本选择。
- 向至少三名未见结果的独立真人评审单独提供 Human-2.5.html。下载后离线打开，原速观看再查细节，每片填写 16 项与时间证据。另存三份导出 JSON，在 lab25 运行 python calibrate.py a.json b.json c.json。复核 human-comparison.csv，检查评分偏差和意见分散的项目，不将试填数据算作真人反馈。

## 重建

在副本根目录用 Bash 执行。命令重算已有评审结果，无法自动重建人的审美判断。已揭盲题仅用于回归。

```bash
set -e
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
(cd lab25 && sha256sum -c lock && sha256sum -c inputs)
(cd v25 && sha256sum -c ../lab25/locked)
python visual-eval.py v23 v25 new-regression >lab25/regression.log
cp -R v25 initial25
cp lab25/draft/*.py initial25/subskills/motionfx/motionfx/
(cd lab25 && sed 's|../v25|../initial25|g' design.py > replay.py && python replay.py && python parity.py && python redo.py && python sheets.py)
(cd lab25 && python run.py && python evidence.py && python analyze_dev.py && python score.py)
python report25.py
python human25.py
python screen25.py
```

## 冻结后补丁 2.5.1

v25 为冻结的 2.5，所有盲评均来自此版。v251 仅改变版本标题和排名比较标注计时。运行以下命令可验证两者的原始渲染像素差异，测试对象为全部 12 题各 144 帧。核验变更是否严格限于相同对象重复比较时的标注带及其两条投影虚线，且末 36 帧的标注保持稳定。此项不追加到盲评分。

```bash
(cd v251 && sha256sum -c ../lab25/release.lock)
(cd lab25 && python check_replay.py && python verify_patch.py)
python visual-eval.py v23 v251 patch-regression
```
