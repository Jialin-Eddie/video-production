from pathlib import Path
import random,json,sys,math
from fractions import Fraction as F
import cv2,numpy as np
sys.path.insert(0,sys.argv[1])
from motionfx.core import Ctx
from motionfx.render import frame_image
r=random.Random(int(Path('seed').read_text()))
res=[]
def num(v):return f'{v:g}'
for i in range(20):
 j=i%3+1
 s=json.loads(Path(str(j)+'.json').read_text())
 c=s['clips'][0];c.pop('events')
 w,h=r.choice([(640,800),(540,960),(960,540),(640,640)])
 c['theme']=r.choice(['light','dark'])
 if j==1:
  vals=[a/10 for a in r.sample(range(802,989),5)]
  a,b=r.sample(range(5),2)
  c['pair']=[a,b]
  c['values']=vals
  d=round(vals[b]-vals[a],1)
  test=[num(v)+'%' for v in vals]+[f'{d:+g} 个百分点']
 elif j==2:
  old=r.randint(22,90);new=r.randint(4,old-3);q=r.randint(3,48)
  c.update(values=[old,new],quantity=q)
  total=(old-new)*q
  v=F(total,60)
  test=[f'{q} 份 × {old-new} 分钟 = {total} 分钟',f'{total} ÷ 60 '+('=' if round(v,2)==v else '≈')+f' {num(float(round(v,2)))} 小时']
 else:
  a=r.randint(80,500);b=r.randint(8,75);d=-r.randint(8,71)
  c['values']=[a,b,d,a+b+d]
  test=[str(a),f'{b:+}',str(d),str(a+b+d),f'{b} {d:+} = {b+d:+} 万元']
 ctx=Ctx(w,h,24);seen=[]
 base=ctx.text
 def capture(x,*par,**kw):
  seen.append(x)
  return base(x,*par,**kw)
 ctx.text=capture
 arr=frame_image(ctx,s,7.25)
 res.append(dict(mode=c['explain'],size=[w,h],values=c['values'],expected=test,drawn=seen,ok=bool(arr.shape==(h,w,3) and np.isfinite(arr).all() and all(t in seen for t in test))))
Path('variants.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
print(sum(row['ok'] for row in res),len(res))
for row in res:
 if not row['ok']:print(row)
