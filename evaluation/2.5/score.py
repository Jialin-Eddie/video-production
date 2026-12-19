import json,numpy as np,csv
from pathlib import Path
pairs=json.load(open('key.json'))
def read(i):
 a=json.load(open(f'raw/{i}.json'))
 b=Path(f'raw/{i}.txt').read_text().split()
 assert len(b)==12 and all(k in v+['-'] for k,v in zip(b,pairs))
 assert set(a)==set(sum(pairs,[])+list(refs))
 return a,b
refs=json.load(open("refkey.json"))
rr=list(map(read,[1,2,3]))
def get(v):
 assert len(v['b'])==len(v['e'])==6 and type(v['fatal'])==bool
 assert len(v['c'])==4
 return v['b']+v['e']+v['c']
mat=np.array([[[get(a[k]) for k in v] for v in pairs] for a,b in rr])
assert mat.shape==(3,12,2,16) and np.isin(mat,range(5)).all()
med=np.median(mat,axis=0)
fatal=np.array([[[a[k]['fatal'] for k in v] for v in pairs] for a,b in rr]).sum(axis=0)>=2
wins=np.array([[b[i]==v[1] for i,v in enumerate(pairs)] for a,b in rr]).sum(axis=0)
def calc(x):
 z=x[:,:,:12].reshape(12,2,4,3).mean(-1)*25
 return np.stack([z[:,:,:2].mean(2),z[:,:,2:].mean(2),z[:,:,2],z[:,:,3],z[:,:,0],z[:,:,1],x[:,:,12:].mean(2)*25],axis=2)
z=calc(med);avg=z.mean(0);diff=avg[1]-avg[0]
basic=(z[:,:,0]>=75)&(med[:,:,:6].min(-1)>=2)&~fatal
excellent=basic&(z[:,:,1]>=75)&((med[:,:,6:9]>=3).sum(-1)>=2)&((med[:,:,9:12]>=3).sum(-1)>=2)
e4=med[:,:,9].mean(0)*25
axis=(med[:,1,7:10]-med[:,0,7:10]).mean(0)*25
kinds=np.array([json.load(open(f'spec/{i:02}.json'))['clips'][0].get('explain','rank') for i in range(1,13)])
groups={k:(z[kinds==k,1]-z[kinds==k,0]).mean(0)[[0,1,6]] for k in sorted(set(kinds))}
log=Path('regression.log').read_text()
passes=[diff[0]>=-1e-8,diff[1]>=5-1e-8,diff[6]>=-1e-8,*(axis>=-1e-8),not np.any(fatal[:,1]&~fatal[:,0]),(wins>=2).sum()>=9,'Engineering 25 of 25 Random 20 of 20' in log and sum(line.endswith(' True') for line in log.splitlines())>=16,min(np.min(d) for d in groups.values())>-5+1e-8]
print('E2 E3 E4',axis,groups)
anchor={}
for k,n in refs.items():
 v=np.median([get(a[k]) for a,b in rr],axis=0)
 anchor[n]=[v[:6].mean()*25,v[6:12].mean()*25,v[12:].mean()*25]
print('anchors',anchor)
print('basic',basic.sum(0),'excellent',excellent.sum(0),'E4',e4,'release',all(passes))
print(avg,diff,'votes',wins,'pass',passes,'large differences',np.sum(np.ptp(mat,axis=0)>=2))
for i,m in enumerate(mat):print(i,calc(m).mean(0))
print(med.mean(axis=0));print('fatal',fatal)
with open('scores.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['题号','版本','代号','基础','设计','设计视觉','设计运动','基础视觉','基础运动','图表C','硬伤','新版票数']+['B'+str(i+1) for i in range(6)]+['E'+str(i+1) for i in range(6)]+['C'+str(i+1) for i in range(4)])
 for i,v in enumerate(pairs):
  for j,k in enumerate(v):w.writerow([i+1,['2.3','2.5'][j],k,*z[i,j].round(3),fatal[i,j],wins[i],*med[i,j]])
