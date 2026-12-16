"""Editorial charts. Keep numerical position separate from animation emphasis."""
from decimal import Decimal
import math
import cv2
import numpy as np
from .core import blit, ease_out, clamp

INK=(48,40,24)
TEAL=(109,111,0)
MUTED=(101,89,70)
PAPER=(241,247,249)

def state(clip,t):
    current=dict(clip)
    for ev in clip.get('events',[]):
        if ev['at']>t: break
        if 'focus' in ev:
            current['_old']=current.get('focus')
            current['_at']=ev['at']
            current.pop('compare',None)
        current.update({k:v for k,v in ev.items() if k!='at'})
    return current

def lettering(ctx,img,s,size,x,y,width,color,center=False,opacity=1):
    if not s:return
    size=int(size)
    while size>=9:
        layer=ctx.text(str(s),size,fill=color[::-1],stroke=0,pad=1)
        h,w=layer.shape[:2]
        if w<=width:break
        size=min(size-1,int(size*width/w))
    else:raise ValueError('文字过密，请缩短或拆镜：'+str(s))
    blit(img,layer,round(x-w/2 if center else x),round(y-h/2),opacity)

def caption(ctx,img,txt,size=None,light=False):
    W,H=ctx.w,ctx.h
    size=int(size or min(H*.055,W*.057))
    while size>=max(10,int(min(W,H)*.027)):
        font=ctx.font(size)
        lines=['']
        for ch in txt:
            if ch=='\n' or font.getlength(lines[-1]+ch)>W*.86:
                lines.append('')
            if ch!='\n':lines[-1]+=ch
        if len(lines)<=2 and len(lines)*size*1.28<=H*.15:break
        size-=1
    else:raise ValueError('字幕超出两行，按语义分为多个 sub 事件')
    if not light:
        y=int(.802*H)
        img[y:]=img[y:]*.22+np.array([31,24,17])*.78
    for j,s in enumerate(lines):
        lettering(ctx,img,s,size,W/2,.879*H+(j-(len(lines)-1)/2)*size*1.26,
                  W*.88,INK if light else (255,255,255),True)

def chart(ctx,t,c):
    w,h=ctx.w,ctx.h
    a=np.full((h,w,3),PAPER,np.uint8)
    vals=c.get('values',[30,12,2])
    n=len(vals)
    labels=c.get('labels',['手动','半自动','工作台'] if n==3 else [str(i+1) for i in range(n)])
    if not 1<=n<=8 or n!=len(labels) or not all(math.isfinite(v) for v in vals):
        raise ValueError('每镜需 1–8 个有限数值，与标签等长')
    focus,prev,compare=c.get('focus'),c.get('_old'),c.get('compare')
    for k in (focus,compare,prev):
        if k is not None and (not isinstance(k,int) or not 0<=k<n):raise ValueError('图表索引越界')
    if compare is not None and focus is None:raise ValueError('compare 需要 focus')
    fade=ease_out(clamp((t-c.get('_at',-1))/.27))
    u=min(w,h)
    left,right=round(w*.075),round(w*.925)
    cv2.rectangle(a,(left,int(h*.062)),(left+max(3,u//95),int(h*.13)),TEAL,-1)
    lettering(ctx,a,c.get('title',''),u*.064,left+u*.035,h*.096,w*.63,INK)
    lettering(ctx,a,c.get('source') or c.get('label',''),u*.031,w*.735,h*.097,w*.19,MUTED)
    if compare is not None:
        delta=Decimal(str(vals[focus]))-Decimal(str(vals[compare]))
        hint=f'{labels[focus]} 较 {labels[compare]}   {delta:+f}'+c.get('delta_unit','')
        lettering(ctx,a,hint,u*.043,left,h*.185,.84*w,TEAL,False,fade)
    # Domain always includes zero. The label bands do not intersect the plot.
    lo=min([0]+vals)
    hi=max([0]+vals)
    span=hi-lo or 1
    top,bot=int(h*.31),int(h*.61)
    axis=round(top+hi/span*(bot-top)) if lo!=hi else bot
    step=(right-left)/n
    for y in np.linspace(top,bot,4):
        cv2.line(a,(left,int(y)),(right,int(y)),(224,228,225),1)
    cv2.line(a,(left,axis),(right,axis),(151,152,142),max(1,u//450))
    speed=min(1,c['dur']*.62/(.72+.13*(n-1)))
    for i,v in enumerate(vals):
        x=round(left+step*(i+.5))
        p=ease_out(clamp((t/speed-i*.13)/.72))
        y=axis-round(v/span*(bot-top)*p)
        half=max(1,int(step*.225))
        def tone(k):
            if k==i:return TEAL
            return (137,122,95) if k is None else (197,189,171)
        color=tuple(round(l+(r-l)*fade) for l,r in zip(tone(prev),tone(focus)))
        if c.get('colors') and focus is None:color=tuple(c['colors'][i%len(c['colors'])])
        if y!=axis:cv2.rectangle(a,(x-half,y),(x+half,axis),color,-1)
        label=str(v)
        if 'decimals' in c:
            label=f"{Decimal(str(v)):.{int(c['decimals'])}f}"
            if Decimal(label)!=Decimal(str(v)):raise ValueError('decimals 会丢失精度')
        lettering(ctx,a,label,u*.056,x,y+(-1 if v>=0 else 1)*u*.042,step*.91,
                  TEAL if i==focus else INK,True,clamp((p-.65)/.35))
        lettering(ctx,a,labels[i],u*.042,x,h*.734,step*.93,TEAL if i==focus else MUTED,True)
    cv2.line(a,(left,int(h*.797)),(right,int(h*.797)),(201,206,201),1)
    return a.astype(np.float32)
