"""Editorial charts. Keep numerical position separate from animation emphasis."""
from decimal import Decimal
import math
import cv2
import numpy as np
from .core import blit, ease_out, clamp, ease_io
from .dynamics import spring

INK=(48,40,24)
TEAL=(109,111,0)
MUTED=(101,89,70)
PAPER=(241,247,249)

def state(clip,t):
    current=dict(clip)
    current["_split"]=clip.get("compare") is not None or any(ev.get("compare") is not None for ev in clip.get("events",[]))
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

def caption(ctx,img,txt,size=None,light=False,ink=INK):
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
                  W*.88,ink if light else (255,255,255),True)

def classic_chart(ctx,t,c):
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

# BGR palettes. Keep text, data accents and secondary fills independent.
THEMES={
 'light':((242,246,249),(46,34,23),(109,89,67),(193,73,28),(180,155,119),(217,218,210)),
 'dark':((36,25,15),(251,248,238),(202,184,161),(186,231,98),(142,107,75),(73,54,35))
}

# Each row maps background, body, caption, emphasis, muted marks and rules.
_PALETTES={
    'signal': THEMES,
    'press': {
        'light': ((226,240,248),(27,30,35),(66,76,86),(33,51,181),(100,126,146),(185,203,213)),
        'dark': ((25,26,33),(218,237,252),(175,193,213),(102,129,255),(78,100,129),(54,58,75))
    },
    'play': {
        'light': ((247,240,255),(74,20,35),(108,61,81),(220,37,98),(47,118,240),(216,191,221)),
        'dark': ((69,17,36),(247,248,255),(216,197,216),(59,144,255),(229,90,132),(108,50,76))
    }
}

def palette(c):
    pair=_PALETTES.get(c.get('direction'),THEMES)
    return pair.get(c.get('theme'),pair['light'])

def blend(a,b,x):
    return tuple(round(i+(j-i)*x) for i,j in zip(a,b))

class Page:
    def __init__(self,ctx,c):
        self.ctx=ctx
        self.w,self.h=ctx.w,ctx.h
        self.u=min(ctx.w,ctx.h)
        self.wide=ctx.w/ctx.h>1.42
        self.bg,self.ink,self.grey,self.accent,self.neutral,self.hair=palette(c)
        self.direction=c.get('direction','signal')
        self.a=np.full((ctx.h,ctx.w,3),self.bg,np.uint8)
        self.left=int(self.w*.068)
        self.right=self.w-self.left

    def line(self,x1,y1,x2,y2,color=None,weight=1):
        cv2.line(self.a,(round(x1),round(y1)),(round(x2),round(y2)),color or self.hair,
                 max(1,round(weight*self.u/540)),cv2.LINE_AA)

    def put(self,s,size,x,y,width,color=None,align='left',opacity=1):
        if s is None or s=='':return 0
        size=int(self.u*size)
        while size>=9:
            layer=self.ctx.text(str(s),size,fill=(color or self.ink)[::-1],stroke=0,pad=2)
            hh,ww=layer.shape[:2]
            if ww<=width:break
            size=min(size-1,int(size*width/ww))
        else:raise ValueError('文字过密，请缩短或拆镜：'+str(s))
        pos=x-ww*{'left':0,'center':.5,'right':1}[align]
        blit(self.a,layer,round(pos),round(y-hh/2),opacity)
        return ww

    def header(self,c):
        h,u,L,R=self.h,self.u,self.left,self.right
        y=h*.077
        for i in range(3):
            x=L+i*.016*u
            self.line(x,y+.015*u,x+.011*u,y-.015*u,self.accent,4)
        self.put(c.get('kicker',''),.032,L+.078*u,y,.45*self.w,self.grey)
        self.put(c.get('source') or c.get('label'),.032,R,y,.34*self.w,self.grey,'right')
        if c.get("kicker"):
            self.line(L,h*.117,R,h*.117)
        else:
            width=min(.34*self.w,self.ctx.font(int(.032*u)).getlength(c.get('source') or c.get('label') or ''))
            self.line(L+.08*u,y,R-width-.04*u,y)
        self.line(L,.803*h,R,.803*h)
        self.line(L,.803*h,L+u*.11,.803*h,self.accent,3)

def baton(p,x0,y0,x1,y1,q,weight=1):
    """A tracking dot stretches in flight and compresses on landing."""
    head=ease_io(clamp(q/.83))
    tail=ease_io(clamp((q-.18)/.82))
    dx,dy=x1-x0,y1-y0
    x,y=x0+dx*head,y0+dy*head
    p.line(x0+dx*tail,y0+dy*tail,x,y,p.accent,4*weight)
    k=clamp((q-.68)/.32)
    pulse=math.sin(math.pi*k)*(1-k)*.82
    radius=p.u*.009*weight
    cv2.circle(p.a,(round(x),round(y)),max(1,round(radius*(1+pulse))),p.accent,-1,cv2.LINE_AA)


def relay(p,c,t,focus,prior,start,step,base,horizontal=False):
    if focus is None:return
    src=prior if prior is not None else 0
    a=start+(src+.5)*step
    b=start+(focus+.5)*step
    q=clamp((t-c.get('_at',0))/.48)
    if horizontal:
        baton(p,base,a,base,b,q)
    else:
        baton(p,a,base,b,base,q)


def vertical(p,c,t,vals,labels,focus,fade,prior,strings):
    u,w,h=p.u,p.w,p.h
    n=len(vals)
    L,R=p.left,p.right
    if p.wide and n<=4:L=round(.419*w)
    lo,hi=min(0,min(vals)),max(0,max(vals))
    span=hi-lo or 1
    top=int(h*(.24 if p.wide and n<=4 else .393))
    bot=int(h*(.581 if lo<0 else .656))
    axis=round(top+hi/span*(bot-top)) if hi!=lo else bot
    step=(R-L)/n
    for y in np.linspace(top,bot,4):
        if abs(y-axis)>3:p.line(L,y,R,y)
    speed=min(1,c['dur']*.57/(.76+.115*(n-1)))
    for i,v in enumerate(vals):
        x=round(L+step*(i+.5))
        prog=ease_io(clamp((t/speed-i*.115)/.76))
        y=axis-round(v/span*(bot-top)*prog)
        half=round(min(step*.26,u*.105)*(.72+.28*spring(clamp((t/speed-i*.115)/.86))))
        amount=(1-fade)*(prior==i)+fade*(focus==i)
        col=blend(p.neutral,p.accent,amount)
        if c.get('colors') and focus is None:col=tuple(c['colors'][i%len(c['colors'])])
        if axis!=y:
            cv2.rectangle(p.a,(x-half,y),(x+half,axis),col,-1)
            fold(p,x-half,axis,x+half,y,col,prog)
            if abs(y-axis)>u*.018:
                p.line(x-half,y,x+half,y,blend(col,p.ink,.18),2)
        textcolor=blend(p.ink,p.accent,amount)
        p.put(strings[i],.048+.022*amount,x,y+(-1 if v>=0 else 1)*u*.052,step*.957,
              textcolor,'center',clamp((prog-.65)/.35))

        p.put(labels[i],.04,x,h*.74,step*.957,blend(p.grey,p.accent,amount),'center')
    p.line(L,axis,R,axis,p.grey,1.35)
    relay(p,c,t,focus,prior,L,step,h*.695 if lo<0 else h*.687)

def ranked(p,c,t,vals,labels,focus,fade,prior,strings):
    u,w,h=p.u,p.w,p.h
    lo,hi=min(0,min(vals)),max(0,max(vals))
    span=hi-lo or 1
    L,R=w*.32,w*.718
    zero=L+(R-L)*(-lo/span)
    step=.451*h/len(vals)
    p.line(zero,h*.335,zero,h*.777,p.grey)
    for i,v in enumerate(vals):
        y=h*.33+(i+.5)*step
        k=(1-fade)*(prior==i)+fade*(focus==i)
        prog=ease_io(clamp((t/min(1,c['dur']*.42)-i*.085)/.63))
        x=zero+(R-L)*v*prog/span
        thick=max(2,round(min(u*.021,step*.205)*(.72+.28*spring(clamp((t-i*.085)/.8)))))
        color=blend(p.neutral,p.accent,k)
        if c.get('colors') and focus is None:color=tuple(c['colors'][i%len(c['colors'])])
        p.line(L,y,R,y,p.hair,1)
        if round(x)!=round(zero):
            cv2.rectangle(p.a,(round(zero),round(y)-thick),(round(x),round(y)+thick),color,-1)
            fold(p,zero,y-thick,x,y+thick,color,prog)

        p.put(labels[i],min(.042,step*.64/u),p.left,y,w*.23,blend(p.grey,p.accent,k))
        p.put(strings[i],min(.047+.018*k,step*.76/u),p.right,y,w*.20,blend(p.ink,p.accent,k),'right',prog)

    relay(p,c,t,focus,prior,h*.33,step,w*.759,True)

def chart(ctx,t,c):
    if c.get("explain"):
        from .explain import scene
        return scene(ctx,t,c)
    if c.get('theme')=='classic':return classic_chart(ctx,t,c)
    vals=c.get('values',[30,12,2])
    n=len(vals)
    labels=c.get('labels',['手动','半自动','工作台'] if n==3 else [str(i+1) for i in range(n)])
    if not 1<=n<=8 or n!=len(labels) or not all(math.isfinite(v) for v in vals):
        raise ValueError('每镜需 1–8 个有限数值，与标签等长')
    focus,prior,compare=c.get('focus'),c.get('_old'),c.get('compare')
    for k in (focus,compare,prior):
        if k is not None and (not isinstance(k,int) or not 0<=k<n):raise ValueError('图表索引越界')
    if compare is not None and focus is None:raise ValueError('compare 需要 focus')
    fade=ease_io(clamp((t-c.get('_at',-1))/.36))
    p=Page(ctx,c)
    p.wide=p.wide and c.get('_split',False)
    p.header(c)
    L,R,h,w,u=p.left,p.right,p.h,p.w,p.u
    strings=[str(v) for v in vals]
    if 'decimals' in c:
        strings=[f"{Decimal(str(v)):.{int(c['decimals'])}f}" for v in vals]
        if any(Decimal(s)!=Decimal(str(v)) for s,v in zip(strings,vals)):
            raise ValueError('decimals 会丢失精度')
    if n>4:
        from .choices import choose
        c=choose(c,'rank')
    wide=p.wide and n<=4
    if wide:
        p.put(c.get('title'),.061,L,.227*h,.324*w)
        # Narrow rule unfolds into the comparison panel. Leave the number clear.
        y=h*.707
        right=L+.274*w
        p.line(L,y,right,y,p.hair,1.5)
        if focus is not None:
            for i in range(n):
                xx=L+(i+.5)*(right-L)/n
                p.line(xx,y-u*.01,xx,y+u*.01,p.grey)
            relay(p,c,t,focus,prior,L,(right-L)/n,y)
        p.line(.393*w,h*.16,.393*w,h*(.16+.583*ease_io(clamp(t/.7))))
    else:p.put(c.get('title'),.071,L,.173*h,R-L)
    if compare is not None:
        delta=Decimal(str(vals[focus]))-Decimal(str(vals[compare]))
        unit=c.get('delta_unit','').strip()
        label=f'{labels[focus]} 较 {labels[compare]}'
        if wide:
            p.put(label,.038,L,h*.361,.302*w,p.grey,opacity=fade)
            suffix=min(.143*w,ctx.font(int(u*.039)).getlength(unit)+5) if unit else 0
            numwidth=p.put(f'{delta:+f}',.138,L,h*(.53+.018*(1-fade)),.319*w-suffix-.016*u,p.accent,opacity=fade)
            if unit:p.put(unit,.039,L+numwidth+.016*u,h*.55,suffix,p.accent,opacity=fade)
        elif n<=4 or c.get('study')!='revision':
            p.put(label,.038,L,h*.266,w*.435,p.grey,opacity=fade)
            p.put(f'{delta:+f} '+unit,.051,R,h*.266,w*.405,p.accent,'right',fade)
    elif wide:
        j=focus if focus is not None else None
        if j is not None:
            p.put(labels[j],.04,L,h*.38,w*.31,p.grey,opacity=fade)
            p.put(strings[j],.137,L,h*.55,w*.305,p.accent,opacity=fade)
        else:
            p.put(c.get('intro',''),.044,L,h*.45,w*.31,p.grey)
    horizontal=n>4 or (not wide and n>=4 and w<h)
    draw=ranked if horizontal else vertical
    if n>4:
        if c['study']!='original':
            from .rank25 import ranked as draw
    draw(p,c,t,vals,labels,focus,fade,prior,strings)
    return p.a.astype(np.float32)

def feature(ctx,t,c):
    p=Page(ctx,c)
    p.header(c)
    L,R,u,h,w=p.left,p.right,p.u,p.h,p.w
    if c['type']=='counter':
        from .core import ease_io
        v=clamp(t/max(.01,c.get('count_dur',min(2,c['dur']*.68))))
        start=c.get('from',30)
        num=round(start+(c.get('to',0)-start)*ease_io(v))
        p.put(c.get('title'),.061,L,h*.235,R-L)
        unit=c.get('unit','')
        ww=p.put(str(num),.232,L,h*.452,(R-L)*(.8 if unit else 1),p.accent)
        p.put(unit,.058,L+ww+u*.025,h*.485,.155*w,p.ink)
        p.line(L,h*.66,R,h*.66,p.hair,5)
        p.line(L,h*.66,L+(R-L)*v,h*.66,p.accent,5)
        cv2.circle(p.a,(round(L+(R-L)*v),round(h*.66)),max(3,int(.013*u)),p.accent,-1,cv2.LINE_AA)
    else:
        text=c.get('text','')
        cps=max(.001,min(c.get('cps',.09),c['dur']*.68/max(1,len(text))))
        lines=[]
        for part in text.split('\n'):
            while len(part)> (13 if p.wide else 8):
                limit=13 if p.wide else 8
                pos=max([i+1 for i,s in enumerate(part[:limit]) if s in '，。；、？！ '] or [limit])
                lines.append(part[:pos])
                part=part[pos:]
            lines.append(part)
        if len(lines)>4:raise ValueError('引句过长，请拆镜')
        size=min(.129,.48*h/(u*len(lines)*1.24),.826*w/(u*max(1,max(map(len,lines)))))
        offset=0
        for j,line in enumerate(lines):
            count=int(t/cps)-offset
            y=h*.451+(j-(len(lines)-1)/2)*size*u*1.27
            ww=p.put(line[:max(0,count)],size,L,y,R-L,p.accent if j==len(lines)-1 and j>0 else p.ink)
            if 0<=count<len(line):
                p.line(L+ww+.009*u,y-.46*size*u,L+ww+.009*u,y+.46*size*u,p.accent,3)
            offset+=len(line)
        if len(lines)<=2:
            # Closing editorial mark. No illustrative curve that could imply data.
            for j in range(3):
                x=R-u*(.055*j+.027)
                p.line(x-u*.029,h*.723,x,h*.643,blend(p.accent,p.bg,.22*j),13)
    return p.a.astype(np.float32)

def fold(p,x0,y0,x1,y1,color,k=1):
    """A diagonal fold grows *inside* the measured rectangle. Never alter its ends."""
    l,r=sorted([round(x0),round(x1)])
    t,b=sorted([round(y0),round(y1)])
    if min(r-l,b-t)<4:return
    size=min((r-l)*.68,(b-t)*.72,p.u*.054)*k
    if size<2:return
    if p.direction=='press':
        # Fine registration lines, set wholly inside the measured end.
        for j in range(3):
            y=t+size*(.15+.31*j)
            p.line(l+1,y,r-1,y,blend(color,p.bg,.58))
        return
    if p.direction=='play':
        rad=int(size*.46)
        if rad>1:
            cv2.circle(p.a,(r-rad-1,t+rad+1),rad,blend(color,p.bg,.56),-1,cv2.LINE_AA)
        return
    corner=np.int32([[r-size,t],[r,t],[r,t+size]])
    cv2.fillConvexPoly(p.a,corner,blend(color,p.bg,.53),cv2.LINE_AA)
    p.line(r-size,t,r,t+size,blend(color,p.bg,.75))
    for j in range(1,4):
        d=size*(1+j*.32)
        if d<min(r-l,b-t)-1:p.line(r-d,t+1,r-1,t+d,blend(color,p.bg,.32))

def tab(p,x,y,amount):
    for j in range(3):
        left=x+(j-1)*.011*p.u
        k=clamp(1.45*amount-j*.225)
        p.line(left,y+.013*p.u*k,left+.009*p.u*k,y-.013*p.u*k,blend(p.hair,p.accent,k),2.6)
