"""Run from lab24, supplying independent completed human score files."""
from pathlib import Path
import json,sys,numpy as np,csv
def read(p):return json.loads(Path(p).read_text())
pairs=read('key.json');refs=read('refkey.json');keys=sum(pairs,[])+list(refs)
def load(p):
 d=read(p);assert set(d)==set(keys)
 for r in d.values():
  assert all(len(r[k])==n and all(type(x)==int and 0<=x<=4 for x in r[k]) for k,n in zip('bec',[6,6,4]))
  assert type(r['fatal'])==bool and r['note'].strip()
 return np.array([d[k]['b']+d[k]['e']+d[k]['c'] for k in keys])
paths=sys.argv[1:]
if not paths:sys.exit('请提供真人评审导出的 JSON 文件')
assert len(set(json.dumps(read(p),sort_keys=True) for p in paths))==len(paths),'重复提交'
ai=np.median([load(f'raw/{i}.json') for i in (1,2,3)],0)
h=np.array(list(map(load,paths)));m=np.median(h,0)
def scores(x):return np.stack([x[:,:6].mean(1),x[:,6:12].mean(1),x[:,12:].mean(1)],1)*25
print(len(paths),'人','样本不足，只作试评' if len(paths)<3 else '请确认评审相互独立')
print('真人减AI平均偏差 B E C', (scores(m)-scores(ai)).mean(0))
print('真人与AI平均绝对误差',abs(scores(m)-scores(ai)).mean(0))
print('真人新版减旧版',np.diff(scores(m[:24]).reshape(12,2,3),axis=1).mean(0))
with open('human-comparison.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['影片','来源','真人B','真人E','真人C','AI B','AI E','AI C','真人极差至少2的项数','真人硬伤票'])
 for j,k in enumerate(keys):w.writerow([k,refs.get(k,['2.3','2.5'][j%2]),*scores(m)[j],*scores(ai)[j],sum(np.ptp(h[:,j],axis=0)>=2),sum(read(p)[k]['fatal'] for p in paths)])
