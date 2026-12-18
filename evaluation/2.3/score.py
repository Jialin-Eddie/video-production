import json,numpy as np,csv
from pathlib import Path
pairs=json.load(open('key.json'))
def read(i):
 a=json.load(open(f'raw/{i}.json'))
 b=Path(f'raw/{i}.txt').read_text().split()
 assert len(b)==12 and all(k in v+['-'] for k,v in zip(b,pairs))
 assert set(a)==set(sum(pairs,[]))
 return a,b
rr=list(map(read,[1,2,3]))
def get(v):
 assert len(v['b'])==len(v['e'])==6 and type(v['fatal'])==bool
 return v['b']+v['e']
mat=np.array([[[get(a[k]) for k in v] for v in pairs] for a,b in rr])
assert mat.shape==(3,12,2,12) and np.isin(mat,range(5)).all()
med=np.median(mat,axis=0)
fatal=np.array([[[a[k]['fatal'] for k in v] for v in pairs] for a,b in rr]).sum(axis=0)>=2
wins=np.array([[b[i]==v[1] for i,v in enumerate(pairs)] for a,b in rr]).sum(axis=0)
def calc(x):
 z=x.reshape(12,2,4,3).mean(-1)*25
 return np.stack([z[:,:,:2].mean(2),z[:,:,2:].mean(2),z[:,:,2],z[:,:,3],z[:,:,0],z[:,:,1]],axis=2)
z=calc(med);avg=z.mean(0);diff=avg[1]-avg[0]
basic=(z[:,:,0]>=75)&(med[:,:,:6].min(-1)>=2)&~fatal
excellent=basic&(z[:,:,1]>=75)&((med[:,:,6:9]>=3).sum(-1)>=2)&((med[:,:,9:]>=3).sum(-1)>=2)
e4=med[:,:,9].mean(0)*25
passes=[avg[1,0]>=85,avg[1,1]>=75,e4[1]>=80,excellent[:,1].sum()>=6,(wins>=2).sum()>=10]
print('basic',basic.sum(0),'excellent',excellent.sum(0),'E4',e4,'safety',diff[0]>=0 and diff[1]>0 and not np.any(fatal[:,1]&~fatal[:,0]))
print(avg,diff,'votes',wins,'pass',passes,'large differences',np.sum(np.ptp(mat,axis=0)>=2))
for i,m in enumerate(mat):print(i,calc(m).mean(0))
print(med.mean(axis=0));print('fatal',fatal)
with open('scores.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['题号','版本','代号','基础','设计','设计视觉','设计运动','基础视觉','基础运动','硬伤','新版票数']+['B'+str(i+1) for i in range(6)]+['E'+str(i+1) for i in range(6)])
 for i,v in enumerate(pairs):
  for j,k in enumerate(v):w.writerow([i+1,['2.2','2.3'][j],k,*z[i,j].round(3),fatal[i,j],wins[i],*med[i,j]])
