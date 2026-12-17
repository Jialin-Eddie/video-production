"""Typographic plates. The same engraved stroke fans out, measures and folds."""
import math
import numpy as np
import cv2
from .editorial import Page, blend, clamp
from .core import ease_io

def curve(p,xy,color,width=1):
    points=np.round(np.asarray(xy)*16).astype(np.int32)
    cv2.polylines(p.a,[points],False,color,max(1,round(width*p.u/540)),cv2.LINE_AA,4)

def ease(x):
    return ease_io(clamp(x))

def fan(p,x,y,r,q,angle,opening):
    # Each ruling accelerates out of the same spine, lags, then catches it.
    for j in range(27):
        u=j/26
        d=ease((q-.24*u)/.76)
        a=angle+opening*u*d
        co,si=math.cos(a),math.sin(a)
        end=r*(.32+.68*d)
        curve(p,[(x+r*.23*co,y+r*.23*si),(x+end*co,y+end*si)],
              blend(p.accent,p.ink,.72*u*u),1.7 if j%13 else 3)

def plate(ctx,t,c):
    p=Page(ctx,c)
    p.header(c)
    L,R,u,h,w=p.left,p.right,p.u,p.h,p.w
    D=c['dur']
    phase=t/D
    if c['type']=='counter':
        start,end=c.get('from',30),c.get('to',0)
        v=clamp(t/max(.01,min(c.get('count_dur',min(2,D*.68)),D*.91)))
        q=ease(v)
        num=round(start+(end-start)*q)
        # Fixed right anchor and constant size through every carry, including sign.
        unit=c.get('unit','')
        width=min(w*.165,ctx.font(int(.053*u)).getlength(unit)+8) if unit else 0
        right=R-width-.025*u
        wide=p.wide
        limit=(.575 if wide else .865)*w-width-.035*u
        size=.232
        while size*u>10 and max(ctx.font(int(size*u)).getlength(str(n)) for n in (start,end))+10>limit:
            size*=.95
        p.put(c.get('title'),.062,R,h*.217,w*(.56 if wide else .62),p.ink,'right')
        p.put(str(num),size,right,h*.442,limit,p.accent,'right')
        if unit:p.put(unit,.053,R,h*.478,width,p.ink,'right')
        y=h*.686
        x0=L+(.32*w if wide else 0)
        x=x0+(R-x0)*q
        p.line(x0,y,R,y,p.hair,2)
        p.line(x0,y,x,y,p.accent,4)
        for j in range(49):
            f=j/48
            xx=x0+f*(R-x0)
            lift=math.exp(-((q-f)*17)**2)*math.sin(math.pi*v)
            ht=(.027 if j%6==0 else .011)+.063*lift
            p.line(xx,y-.014*u,xx,y-(.014+ht)*u,p.accent if f<=q else p.neutral,2 if j%6==0 else 1)
        cv2.circle(p.a,(round(x),round(y)),round(.012*u),p.accent,-1,cv2.LINE_AA)
        if not wide:
            fan(p,L+.078*u,.22*h,.075*u,ease(v*2.4),-math.pi/2,math.pi*(.32+1.56*q))
        if wide:
            fan(p,L+.212*u,.442*h,.208*u,ease(v*2.2),-math.pi/2,math.pi*(.32+1.56*q))
    else:
        text=c.get('text','')
        lines=[]
        limit=10 if p.wide else 7
        for part in text.split('\n'):
            while len(part)>limit:
                pos=max([i+1 for i,s in enumerate(part[:limit]) if s in '，。；、？！ '] or [limit])
                if part[pos] in '，。；、？！':pos+=1
                lines.append(part[:pos]);part=part[pos:]
            lines.append(part)
        if len(lines)>4:
            from .editorial import feature
            return feature(ctx,t,c)
        n=len(lines)
        side=p.wide and n<=3
        span=.535*w if side else .84*w
        size=min(.163,.47*h/(u*n*1.26),span/(u*max(1,max(map(len,lines)))))
        ticks=[1.8 if ch in '，。；、？！' else 1 for ch in ''.join(lines)]
        step=min(c.get('cps',.09),D*.58/max(1,sum(ticks)))
        step=max(.001,step)
        elapsed=0
        for j,line in enumerate(lines):
            y=h*((.441 if side or n>2 else .385))+(j-(n-1)/2)*size*u*1.25
            x=L
            for ch in line:
                a=clamp((t-elapsed*step)/min(D*.21,.34))
                k=ease(a)
                dy=(1-k)*.44-.055*math.sin(math.pi*a)**2
                col=p.accent if j==n-1 and n>1 else p.ink
                p.put(ch,size,x,y+dy*u*size,u*size*1.6,blend(p.accent,col,k),opacity=k)
                x+=ctx.font(int(size*u)).getlength(ch)
                elapsed+=(1.8 if ch in '，。；、？！' else 1)
        if side:
            radius=min(.208*u,.131*w)
            fan(p,R-radius,.445*h,radius,phase*2.5,math.pi*(.5+.75*ease(phase*1.65)),math.pi*(1.79-.42*ease((phase-.59)*3.6)))
        elif n<=2:
            radius=min(.113*h,.17*u)
            fan(p,R-radius,.755*h,radius,phase*2.4,math.pi,math.pi*(.62+.38*ease((phase-.52)*3)))
        y=h*.734
        end=L+span*.86
        head=ease(phase*1.65)
        tail=ease((phase-.49)*2.6)
        p.line(L+(end-L)*tail*.85,y,L+(end-L)*head,y,p.accent,3)
        for j in range(3):
            x=L+(end-L)*head-j*.018*u
            p.line(x,y,x+.015*u,y-.04*u,p.accent,3)
    return p.a.astype(np.float32)
