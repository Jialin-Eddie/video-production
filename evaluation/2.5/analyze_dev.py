import json,numpy as np,csv
key=json.load(open('devkey.json'))
votes=json.load(open('ablation.json'))
assert set(key)==set(votes)
def score(d):
 assert [len(d[k]) for k in 'bec']==[6,6,4]
 return np.array([np.mean(d[k])*25 for k in 'bec']+[d['e'][i]*25 for i in (1,2,3)])
variants=['original','layout','color','motion','shape','combined','creative']
trial={v:np.array([score(votes[k]) for k in sorted(key) if key[k]==v]) for v in variants}
with open('ablation.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['variant','B','E','C','E2','E3','E4','ΔB','ΔE','ΔC','ΔE2','ΔE3','ΔE4'])
 for v in variants:
  a=trial[v].mean(0);d=a-trial['original'].mean(0)
  print(v,d.round(2));w.writerow([v,*a.round(3),*d.round(3)])
