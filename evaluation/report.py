import json,base64,html,numpy as np
from pathlib import Path
get=lambda f:Path(f).read_text()
def image(f):
 return '<img loading="lazy" src="data:image/png;base64,'+base64.b64encode(Path(f).read_bytes()).decode()+'">'
def det(t,s):return '<details><summary>'+t+'</summary><pre>'+html.escape(s)+'</pre></details>'
def table(cols,rows):
 return '<table><tr>'+''.join('<th>'+n+'</th>' for n in cols)+'</tr>'+''.join('<tr>'+''.join('<td>'+str(y)+'</td>' for y in x)+'</tr>' for x in rows)+'</table>'
def fmt(a):return f'{a:.1f}'
scores=['32222 22231 32232 32222 22232 32233','32232 22231 32232 32232 22232 32233','44334 34333 44434 44343 34333 44334']
a=np.array([[[int(c) for c in word] for word in row.split()] for row in scores]).reshape(3,2,3,5)
titles=['原版 2.0','仅改排版','最终版 2.1']
tasks=['准点率差距','节省工时','利润归因']
dims=['论点与取舍','图形论证','时间编排','构图与工艺','题材专属性']
s='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>视觉解释力评测｜Video Production 2.1</title><style>
body{max-width:970px;margin:auto;padding:4vw;color:#162d3d;background:#f8f7f2;font:16px/1.75 system-ui,sans-serif}h1{font-size:clamp(29px,4.5vw,46px);line-height:1.25;margin:16px 0}header,summary,b,a{font-weight:700;color:#006956}h2{border-top:1px solid #bdcdc8;padding-top:18px;margin-top:36px}h3{margin-bottom:4px}p{margin-top:6px}table{width:100%;border-collapse:collapse;background:white}th,td{padding:9px;text-align:left;border-bottom:1px solid #dfe6e3}th{background:#143442;color:white}tr td:last-child{color:#006956;font-weight:bold}aside,details{background:#e6f1eb;margin:14px 0;padding:14px}summary{cursor:pointer}img{width:100%;display:block;margin:8px auto 18px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.6 system-ui}section{display:grid;grid-template-columns:1fr 1fr;gap:8px}small{color:#4a6370}@media(max-width:660px){td,th{padding:5px;font-size:12px}}</style>
<header>VIDEO PRODUCTION　 /　视觉解释力　 /　2026.12.17</header>
<h1>画面能把答案推导出来吗？</h1>
<p>原版 56.7 分，仅改排版 58.3 分，加入针对问题的视觉推导后 87.5 分。三题中，增减归因提升最大。结果限于模拟数据短片、固定开发题和 AI 评审，不能据此推断真人理解率或泛化到其他视频类型。</p>
'''
s+=table(['固定任务']+titles,[[tasks[i]]+[fmt(x) for x in a[:,:,i,:].sum(-1).mean(1)*5] for i in range(3)]+[['综合分']+[fmt(x) for x in a.sum(-1).mean((1,2))*5]])
s+='''<h2>01　把合格与优秀分开</h2>
<p>上一轮把安全区、颜色和画面变化都当成加分项，导致只改排版就能拿到满分。新量表在第二次迭代前冻结，把可靠性单列为门槛。五项各 0–4 档，相加乘 5。每题两份独立评分，再对三题等权平均。所有版本均未触发硬伤封顶。</p>
<p><a href="https://pudding.cool/pitch/">The Pudding</a> 要求明确论点与视觉表达的必要性。<a href="https://service-manual.ons.gov.uk/data-visualisation/guidance/annotations">英国国家统计局</a> 强调把注释放在对象附近。<a href="https://idl.uw.edu/papers/animated-transitions">Heer 与 Robertson</a> 研究统计图形的动画过渡。<a href="https://www.gapminder.org/fw/world-health-chart/">Gapminder</a> 的时间演示提供了追踪同一对象的实例。<a href="https://www.datawrapper.de/docs/why-our-column-and-bar-charts-start-at-zero">Datawrapper</a> 的柱图基线说明和<a href="https://www.storytellingwithdata.com/blog/2020/11/16/what-is-a-waterfall">瀑布图案例</a>用于选择比较和归因方法。具体分值与门槛为本项目设定。</p>'''
s+=table(['维度 / 满分 4']+titles,[[dims[i]]+[f'{x:.2f}' for x in a[:,:,:,i].mean((1,2))] for i in range(5)])
s+='<aside>预设通过条件为最终版 ≥70，净增 ≥12，图形论证和时间编排各增加 ≥0.5 档，盲选 ≥6/9 且没有硬伤。实测净增 30.8 分，图形论证 2.00 → 4.00，时间编排 2.00 → 3.17。四帧只能判断步骤顺序，无法代表连续动作的流畅度。</aside>'
s+=det('展开完整评分锚点、反例及预设门槛',get('rubric.md'))+det('冻结文件的 SHA-256',get('frozen.sha256'))
s+='<h2>02　同题对照与失分原因</h2><p>每题 8 秒。按从左到右、再从上到下的顺序阅读第 1.25、3.25、5.25、7.25 秒。三版共用输入、字幕和时长。旧引擎忽略不支持的参数。首轮排版版是中间实验版本。</p>'
for j,(t,desc) in enumerate(zip(tasks,[
'旧版五根柱子几乎一样高。排版版换成横条，仍要靠文字报差额。最终版让两点向同一把标尺投影，保留原值和单位，能核对 96.2% − 91.3% = 4.9 个百分点。末帧算式仍偏小。',
'原版和排版版的图像都停在单份耗时。最终版从 48 分钟切出节省的 32 分钟，再重复 30 份得到 960 分钟，折合 16 小时。月度口径只见于字幕，格阵出现比口播提示早，单位转换主要靠算式，因此只得 80 分。',
'原来的四根柱子把余额和增减量并列。最终版把每一步接到前一个余额上，先从 100 增至 128，再回落到 115。净增 15、增收 28 和期末 115 得以区分。右侧括线小，仍须回看顶部数值。']),1):
 s+=f'<h3>{j}　{t}</h3><p>{desc}</p>'+image(f'new/{j}.png')+'<details><summary>展开 2.0 与排版版的同题画面</summary>2.0'+image(f'old/{j}.png')+'仅改排版'+image(f'draft/{j}.png')+'</details>'+det('查看同题分镜',get(str(j)+'.json'))
s+='<h2>03　独立评分与匿名选择</h2><p>编码依次对应 A 论点、B 论证、C 编排、D 构图、E 专属性。基线和排版版共用两名 AI 评审，最终版另用两名，分数存在尺度偏差。另三名评审不看版本号，在每道题中同时比较三种方案，顺序轮换。</p>'
s+=table(['对象','评审组内编号']+tasks,[[titles[j],i+1]+scores[j].split()[3*i:3*i+3] for j in range(3) for i in range(2)])
s+=table(['盲选评审','题一','题二','题三','选中新版'],[['甲','C','B','A','3/3'],['乙','A','C','B','3/3'],['丙','B','A','C','3/3']])
s+='<p>题一的 A/B/C 顺序，甲为原版、排版、最终，乙为最终、原版、排版，丙为排版、最终、原版。每到下一题循环左移一位。9 次选择全部为最终版。评审共享模型能力且题目重复，不能当作 9 名真人的独立样本。</p>'
s+='<h2>04　四组复核</h2>'
s+=table(['验证','结果','范围'],[['随机变体','20/20','校验绘制字符串、画面尺寸及有限像素，未检查所有遮挡'],['匿名三选一','9/9','三名 AI × 三道固定题'],['旧效果','16/16','各抽 3 帧检查尺寸与有限像素，另有工程 25/25'],['独立库存题','两版均算对','8 秒 / 640×800 / 24fps / 192 帧，无声']])
s+='<p>新任务由两个独立执行者按相同需求自由分镜，因此不是同分镜实验。左图原版开场就给出期末值，右图新版把期初 360、入库 45、出库 72 连接起来。新题沿用增减结构，只能证明在不同题材、画幅和负净变化下可用。小差额括号仍需放大。</p><section>'+image('stocks.png')+image('warehouse.png')+'</section>'
s+=det('库存题两份分镜',get('stock-old.json')+'\n'+get('stock-new.json'))+det('随机测试原始记录，种子 '+get('seed'),get('variants.json'))+det('16 种效果及缓存测试',get('effects.log'))+det('工程评分',get('compat/scores.json'))
s+='''<h2>05　复跑与下一轮</h2><p>准备 <a href="https://github.com/Jialin-Eddie/video-production/tree/57d326bbab784fd0af7b269101770dbb55e0014a">2.0 源码</a>和个人版 2.1 的根目录，均包含 subskills。按项目依赖准备 Python、FFmpeg、ffprobe 和 Noto CJK 字体。运行器生成原版和最终版四帧图、库存片及自动检查记录；不会复现评审本身或中间实验版本。请重新随机隐藏版本再判断。</p><pre>python visual-eval.py 旧版目录 新版目录 新输出目录</pre>
<p>下一轮优先测未参与开发的任务，例如缺失值、不等时间间隔和复杂分母。真人首次静音观看后，分别记录答对比较对象、差额与口径的比例和答题用时。相同受试者不要重复看同题另一版。把运动节奏另放在连续播放中评估。</p></html>'''
Path('visual-review.html').write_text(s)
print(a.sum(-1).mean((1,2))*5,a.mean((1,2)))
