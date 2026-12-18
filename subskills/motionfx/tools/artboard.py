"""Render three art directions and audit real text bounding boxes at edit points."""
import argparse,sys,json,math
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from motionfx.core import Ctx
from motionfx.editorial import Page
from motionfx.render import frame_image

def probes(s):
    elapsed=0
    for j,c in enumerate(s['clips']):
        d=c['dur']
        times={.08*d,.34*d,.66*d,.89*d,d-1/s['fps']}
        for at in c.get('beats',[])+[e['at'] for e in c.get('events',[])]:
            times.update([at,at+.17,at+.36])
        for t in sorted(times):
            if 0<=t<d:yield j,elapsed+t
        elapsed+=d

def check(spec,base):
    ctx=Ctx(*spec['size'],spec['fps'],base=str(base))
    issues=[];original=Page.put
    def inspect(self,s,size,x,y,width,color=None,align='left',opacity=1):
        ww=original(self,s,size,x,y,width,color,align,opacity)
        if ww and opacity>.6:
            left=x-ww*dict(left=0,right=1,center=.5)[align]
            if left<-1 or left+ww>self.w+1 or not 0<=y<self.h:
                issues.append(dict(clip=j,time=round(t,3),text=str(s),problem='outside'))
        return ww
    Page.put=inspect
    try:
        for j,t in probes(spec):
            try:
                a=frame_image(ctx,spec,t)
                if not np.isfinite(a).all():issues.append(dict(clip=j,time=t,problem='nonfinite'))
            except ValueError as exc:issues.append(dict(clip=j,time=t,problem=str(exc)))
    finally:Page.put=original
    return issues

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('spec',type=Path);ap.add_argument('output',type=Path)
    args=ap.parse_args();s=json.loads(args.spec.read_text())
    out=args.output;out.mkdir(exist_ok=True,parents=True)
    base=args.spec.resolve().parent
    h=220;w=round(s['size'][0]/s['size'][1]*h)
    rows=[];audit={}
    for name in ['press','signal','play']:
        v=dict(s,direction=name)
        v['clips']=[{k:z for k,z in c.items() if k!='direction'} for c in s['clips']]
        issues=check(v,base);original=issues
        if issues:
            import copy
            attempt=copy.deepcopy(v)
            for j in {a['clip'] for a in issues}:
                c=attempt['clips'][j]
                if c['type'] in ('typing','counter'):c['style']='plain'
            retry=check(attempt,base)
            if len(retry)<len(issues):v,issues=attempt,retry
        audit[name]=dict(before=original,after=issues)
        for c in v['clips']:
            if c.get('src'):c['src']=str((base/c['src']).resolve())
        (out/(name+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2))
        ctx=Ctx(*v['size'],v['fps'],base=str(base))
        row=[];start=0
        for c in v['clips']:
            for pct in (.22,.78):
                try:a=frame_image(ctx,v,start+c['dur']*pct)
                except ValueError:
                    a=np.zeros((h,w,3),np.uint8);cv2.putText(a,'CHECK',(12,h//2),0,.6,(0,0,255),2)
                row.append(cv2.resize(np.clip(a,0,255).astype('uint8'),(w,h),interpolation=cv2.INTER_AREA))
            start+=c['dur']
        rows.append(np.hstack(row))
    (out/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    for i in range(0,len(rows[0][0]),w*6):
        if not cv2.imwrite(str(out/f'board-{i//(w*6)+1}.jpg'),np.vstack([a[:,i:i+w*6] for a in rows])):raise IOError(out)
if __name__=='__main__':main()
