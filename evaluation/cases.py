from pathlib import Path
import json
tasks=[
([540,960],'dark','线路准点率（%）','东环 南站 西城 北区 机场',[91.3,94.7,90.8,96.2,93.5],'个百分点',[(0,0,None,'先看东环的准点率'),(2,3,0,'北区比东环高多少？'),(4,3,0,'差距是 4.9 个百分点'),(6,3,0,'北区准点率最高')],'gap'),
([960,540],'light','制作一份报告（分钟）','手工 自动',[48,16],'分钟',[(0,0,None,'手工做一份需要 48 分钟'),(2,1,0,'自动生成只用 16 分钟'),(4,1,0,'每份节省 32 分钟'),(6,1,0,'一个月 30 份，共省 16 小时')],'scale'),
([960,540],'dark','利润变动（万元）','期初 增收 增支 期末',[100,28,-13,115],'万元',[(0,0,None,'期初利润为 100 万元'),(2,1,None,'收入增加 28 万元'),(4,2,None,'支出也增加了 13 万元'),(6,3,0,'最终利润只增加了 15 万元')],'bridge')]
for j,(size,theme,title,labels,values,unit,steps,mode) in enumerate(tasks,1):
 c=dict(type='chart',theme=theme,dur=8,title=title,labels=labels.split(),values=values,source='模拟数据',delta_unit=unit,
        events=[dict(at=t,focus=f,compare=b,sub=s) for t,f,b,s in steps],explain=mode)
 if mode=='scale':c.update(quantity=30,divisor=60,result_unit='小时',period='月',item='份')
 Path(f'{j}.json').write_text(json.dumps(dict(size=size,fps=24,audio=False,clips=[c]),ensure_ascii=False,indent=2))
