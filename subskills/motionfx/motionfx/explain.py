"""Four-beat explanatory scenes. All geometry derives from numeric operands."""
from decimal import Decimal as D
import math
import cv2
import numpy as np
from .core import ease_out,clamp
from .editorial import Page,blend,fold,tab
from .core import ease_io

def fmt(v):
    return format(v.normalize(),'f') if v else '0'

def box(p,x,y,r,b,color):
    cv2.rectangle(p.a,(round(x),round(y)),(round(r),round(b)),color,-1)

def dot(p,x,y,r,color):
    cv2.circle(p.a,(round(x),round(y)),max(1,round(r)),color,-1,cv2.LINE_AA)

def scene(ctx,t,c):
    p=Page(ctx,c)
    p.header(dict(c,kicker=c.get('kicker') or c.get('title')))
    p.unit=c.get('delta_unit','').strip()
    p.v=[D(str(x)) for x in c['values']]
    p.names=list(map(str,c['labels']))
    if not all(v.is_finite() for v in p.v) or len(p.names)!=len(p.v):
        raise ValueError('数值与标签不匹配')
    beats=c.get('beats',[c['dur']*i/4 for i in range(4)])
    if len(beats)!=4 or beats[0]!=0 or any(x>=y for x,y in zip(beats,beats[1:]+[c['dur']])):
        raise ValueError('beats 需四个递增秒数，从 0 开始，小于镜长')
    p.step=max(i for i,b in enumerate(beats) if b<=t)
    end=(beats+[c['dur']])[p.step+1]
    p.progress=clamp((t-beats[p.step])/min(1.05,(end-beats[p.step])*.68))
    p.hot=(101,148,255) if c.get('theme')=='dark' else (46,65,180)
    p.k=ease_io(p.progress)
    # A continuous four-stop rule carries emphasis across beats.
    y=.803*p.h
    step=(p.right-p.left)/4
    head=p.left+step*(p.step+p.k)
    p.line(p.left,y,p.right,y,p.hair,4)
    p.line(p.left,y,head,y,p.accent,3)
    for i in range(5):
        x=p.left+step*i
        p.line(x,y-.008*p.u,x,y+.008*p.u,p.ink,2)
    tab(p,head,y,1)
    {'gap':gap,'scale':scale,'bridge':bridge}[c['explain']](p,c)
    return p.a.astype(np.float32)

def gap(p,c):
    w,h,u,L,R=p.w,p.h,p.u,p.left,p.right
    names,v,s=p.names,p.v,p.step
    if not 2<=len(v)<=7:raise ValueError('差距比较支持 2–7 项')
    pair=c.get('pair') or next(([e['compare'],e['focus']] for e in c.get('events',[]) if e.get('compare') is not None),None)
    if not pair or len(pair)!=2 or pair[0]==pair[1] or any(not isinstance(i,int) or not 0<=i<len(v) for i in pair):
        raise ValueError('pair 请写 [基准索引,目标索引]')
    a,b=pair
    delta=v[b]-v[a]
    unit=c.get('value_unit','%' if p.unit=='个百分点' else p.unit)
    start=min(v);end=max(v)
    tick=D(10)**(end-start).adjusted() if end>start else D(1)
    lo=(start/tick).to_integral_value(rounding='ROUND_FLOOR')*tick
    hi=(end/tick).to_integral_value(rounding='ROUND_CEILING')*tick
    if hi==lo:lo-=tick;hi+=tick
    X=lambda j:w*(.32+.415*float((v[j]-lo)/(hi-lo)))
    headline=[names[a]+'作为基准',names[b]+'的读数',names[b]+' 较 '+names[a],names[b]+' 较 '+names[a]][s]
    result=[fmt(v[a])+unit,fmt(v[b])+unit,('+' if delta>0 else '')+fmt(delta)+' '+p.unit,('+' if delta>0 else '')+fmt(delta)+' '+p.unit][s]
    p.put(headline,.050,L,h*.194,.408*w)
    p.put(result,.068,R,h*.194,.448*w,p.accent,'right')
    xa,xb=X(a),X(b)
    for xx,lab in [(w*.32,lo),(w*.735,hi)]:
        p.put(fmt(lab)+unit,.034,xx,h*.355,w*.18,p.grey,'center')
        p.line(xx,h*.385,xx,h*.76)
    for i,x in enumerate([xa,xb]):
        if i>s:continue
        row=a if i==0 else b
        cy=h*(.385+.378*(row+.5)/len(v))
        k=p.k if i==s else 1
        p.line(x,cy,x,cy+(.311*h-cy)*k,p.neutral,1.4)
        p.line(x,cy,x,cy+(.76*h-cy)*k,p.neutral,1.4)
    if s>=2:
        target=xa+(xb-xa)*(p.k if s==2 else 1)
        p.line(xa,h*.307,target,h*.307,p.accent,3)
        if abs(target-xa)>u*.09:
            for j in range(1,10):
                tx=xa+(target-xa)*j/10
                p.line(tx,h*.307,tx,h*(.316 if j==5 else .312),p.accent)
        for x in (xa,target):p.line(x,h*.294,x,h*.318,p.accent,3)
        if s==3:
            p.put(f'{fmt(v[b])} − {fmt(v[a])} = {fmt(delta)}',.033,w*.5,h*.266,w*.78,p.ink,'center',p.k)
    step=h*.378/len(v)
    for i,num in enumerate(v):
        y=h*.385+step*(i+.5)
        k=ease_io(clamp((p.progress-.45*i/len(v))/.55)) if s==0 else 1
        x=X(i)
        col=p.accent if i==b and s else p.ink if i==a else p.grey
        p.line(w*.32,y,w*.735,y,p.hair)
        p.put(names[i],min(.046,step*.63/u),L,y,w*.232,col)
        p.put(fmt(num)+unit,min(.046,step*.63/u),R,y,w*.168,col,'right',k)
        if i==a or (i==b and s):
            dot(p,x,y,u*.017*k,col);dot(p,x,y,u*.008*k,p.bg)
        else:dot(p,x,y,.009*u*k,p.neutral)
        if i==b and s==1:
            if p.k<1:
                cv2.circle(p.a,(round(x),round(y)),round(u*(.018+.025*p.k)),blend(p.accent,p.bg,p.k),2,cv2.LINE_AA)

def scale(p,c):
    w,h,u,L,R=p.w,p.h,p.u,p.left,p.right
    s,v=p.step,p.v
    q=c['quantity']; divisor=D(str(c['divisor']))
    if len(v)!=2 or not v[0]>v[1]>=0 or not isinstance(q,int) or not 1<=q<=60 or divisor<=0:
        raise ValueError('节省量要求原值 > 新值 ≥ 0，数量 1–60，换算除数为正')
    saved=v[0]-v[1]; total=q*saved
    exact=total/divisor
    res=round(exact,2)
    eq='=' if res==exact else '≈'
    unit,item=p.unit,c.get('item','份')
    cut=L+(R-L)*float(v[1]/v[0])
    p.put(p.names[0]+'   '+fmt(v[0])+' '+unit,.047,L,h*.195,.42*w)
    if s:p.put(p.names[1]+'   '+fmt(v[1])+' '+unit,.047,R,h*.195,.42*w,p.ink,'right')
    box(p,L,h*.265,L+(R-L)*(p.k if not s else 1),h*.328,p.neutral)
    if s:
        frac=p.k if s==1 else 1
        x=R+(cut-R)*frac
        box(p,x,h*.265,R,h*.328,p.accent)
        fold(p,x,h*.265,R,h*.328,p.accent,frac)
        p.line(x,h*.25,x,h*.35,p.bg,3)
        p.put('仍需用时',.034,(L+cut)/2,h*.383,max(.12*w,cut-L),p.grey,'center',frac)
        p.put('每'+item+'省 '+fmt(saved)+' '+unit,.044,(cut+R)/2,h*.383,max(.14*w,R-cut),p.accent,'center',frac)
    if s<2:
        p.put(('每'+item+'用时') if not s else (fmt(v[0])+' − '+fmt(v[1])+' ='),.053,L,h*.568,w*.4,p.grey)
        p.put(fmt(v[0] if not s else saved)+' '+unit,.104,R,h*.568,w*.44,p.ink if not s else p.accent,'right')
        return
    # Each repeated segment stands for one saved block, never an arbitrary count.
    cols=min(10,q) if p.wide else min(6,q)
    rows=math.ceil(q/cols)
    width=(R-L)*(.42 if p.wide else 1)
    dx=width/cols;dy=(.22 if p.wide else .139)*h/rows
    for i in range(q):
        row,col=divmod(i,cols)
        k=ease_out(clamp((p.progress-.63*i/q)/.34)) if s==2 else 1
        if not k:continue
        x=L+col*dx;y=h*(.478 if p.wide else .433)+row*dy
        color=blend(p.accent,p.ink,.32*math.sin(math.pi*clamp((p.progress-.6*i/q)/.4))) if s==3 else p.accent
        box(p,x,y,x+dx*.82*k,y+dy*.69,color)
        fold(p,x,y,x+dx*.82*k,y+dy*.69,color,.64*k)
    x=L+width+w*.045 if p.wide else L
    width2=R-x
    p.put(f'{q} {item} × {fmt(saved)} {unit} = {fmt(total)} {unit}',.044,x,h*(.507 if p.wide else .614),width2)
    if s==3:
        p.put(f'{fmt(total)} ÷ {fmt(divisor)} {eq} {fmt(res)} '+c['result_unit'],.065,x,h*(.646 if p.wide else .709),width2,p.accent,opacity=p.k)
    else:p.put('每格代表一'+item+'节省的时间',.037,x,h*(.646 if p.wide else .709),width2,p.grey)

def bridge(p,c):
    w,h,u,L,R=p.w,p.h,p.u,p.left,p.right
    s,v=p.step,p.v
    if len(v)!=4 or sum(v[:3])!=v[-1]:raise ValueError('桥接图要求期初 + 两个带符号贡献 = 期末')
    cum=[v[0],v[0]+v[1],v[3],v[3]]
    bottom=min([D(0)]+cum);top=max([D(0)]+cum)
    Y=lambda n:h*(.658-.306*float((n-bottom)/(top-bottom or 1)))
    X=lambda i:L+(R-L)*(i+.5)/4
    half=(R-L)*.062
    net=v[-1]-v[0]
    p.put([p.names[0],p.names[1]+'后',p.names[2]+'后','净变化'][s],.049,L,.197*h,.25*w)
    expr=[fmt(v[0]),f'{fmt(v[0])} {v[1]:+f} = {fmt(cum[1])}',f'{fmt(cum[1])} {v[2]:+f} = {fmt(cum[2])}',f'{fmt(v[1])} {v[2]:+f} = {net:+f}'][s]
    p.put(expr+' '+p.unit,.063,R,.197*h,.584*w,p.accent,'right')
    p.line(L,Y(0),R,Y(0),p.grey)
    for i in range(4):
        x=X(i)
        p.put(p.names[i],.04,x,h*.75,(R-L)*.235,p.ink if i<=s else p.grey,'center')
        if i>s:continue
        a=Y(0 if i in (0,3) else cum[i-1]);b=Y(cum[i])
        k=ease_io(clamp((p.progress-.24)/.76)) if i==s and i else p.k if i==s else 1
        y=a+(b-a)*k
        color=p.neutral if i==0 else p.hot if v[i]<0 else p.accent
        if i:
            yy=Y(cum[i-1])
            left=X(i-1)+half
            p.line(left,yy,left+(x-half-left)*(ease_io(clamp(p.progress/.29)) if i==s else 1),yy,p.grey,1.6)
        if round(a)!=round(y):box(p,x-half,min(a,y),x+half,max(a,y),color)
        fold(p,x-half,a,x+half,y,color,k)
        p.put(f'{v[i]:+f}' if i in (1,2) else fmt(v[i]),.048,x,min(a,b)-u*.044,(R-L)*.228,p.ink,'center',p.k if s==i else 1)
    if s==3:
        a,b=Y(v[0]),Y(v[-1])
        for x in range(int(X(0)+half),int(R),10):p.line(x,a,x+5,a,p.ink)
        for y in (a,b):p.line(R-u*.022,y,R,y,p.ink,2)
        p.line(R-u*.011,a,R-u*.011,b,p.ink,2)
