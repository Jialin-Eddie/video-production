"""Alternatives for material continuity, evaluated against the 2.3 renderer."""
from decimal import Decimal as D
import math
from .core import clamp, ease_io
from .editorial import blend, fold, baton
from .dynamics import spring
from .explain import fmt, box, dot


def switches(c):
    mode=c['study']
    all_on=mode in ('combined','creative','revision')
    return [all_on or mode==k for k in ('layout','color','motion','shape')]+[mode=='creative']


def stamp(p,l,t,r,b,color,k,creative):
    # Print a return stripe and a bright crease inside each ribbon.
    t,b=sorted((t,b))
    w=min((r-l)*.27,(b-t)*.76,p.u*.047)*k
    if w<3:return
    for j in range(3):
        x=r-1-w*(.24+.30*j)
        y=min(b-1,t+1+w*.5)
        p.line(x,t+1,x+w*.19,y,blend(color,p.bg,.70),1.8)
    if creative:
        box(p,l,t,l+max(1,w*.26),b,blend(color,p.ink,.39))
    else:
        box(p,l,b-1-w*.18,r-1,b-1,blend(color,p.bg,.35))


def scale(p,c):
    w,h,u,L,R=p.w,p.h,p.u,p.left,p.right
    layout,tint,move,shape,creative=switches(c)
    revision=c['study']=='revision'
    s,v=p.step,p.v
    q=c['quantity']; divisor=D(str(c['divisor']))
    if len(v)!=2 or not v[0]>v[1]>=0 or not isinstance(q,int) or not 1<=q<=60 or divisor<=0:
        raise ValueError('节省量要求原值 > 新值 ≥ 0，数量 1–60，换算除数为正')
    saved=v[0]-v[1]; total=q*saved
    exact=total/divisor
    res=round(exact,2)
    eq='=' if res==exact else '≈'
    unit,item=p.unit,c.get('item','份')
    creative=creative or revision
    if move and s in (1,3):p.k=ease_io(clamp(p.progress*1.5))
    cut=L+(R-L)*float(v[1]/v[0])
    p.put(p.names[0]+'   '+fmt(v[0])+' '+unit,.047,L,h*.195,.42*w)
    if s:p.put(p.names[1]+'   '+fmt(v[1])+' '+unit,.047,R,h*.195,.42*w,p.ink,'right')
    head=L+(R-L)*(p.k if not s else 1)
    box(p,L,h*.265,head,h*.328,p.neutral)
    if shape:stamp(p,L,h*.265,head if not s else min(head,cut),h*.328,p.neutral,1,creative)
    if not s:baton(p,head,.296*h,head,.296*h,p.progress)
    if s:
        frac=p.k if s==1 else 1
        x=R+(cut-R)*frac
        box(p,x,h*.265,R,h*.328,p.accent)
        if shape:stamp(p,x,h*.265,R,h*.328,p.accent,frac,creative)
        else:fold(p,x,h*.265,R,h*.328,p.accent,frac)
        p.line(x,h*.25,x,h*.35,p.bg,3)
        label_cut=min(R-.26*w,max(L+.22*w,cut))
        p.put('仍需用时',.034,(L+label_cut)/2,h*.383,label_cut-L,p.grey,'center',frac)
        p.put('每'+item+'省 '+fmt(saved)+' '+unit,.044,(label_cut+R)/2,h*.383,R-label_cut,p.accent,'center',frac)
    if layout and s<2:
        p.put('每'+item+'用时' if not s else fmt(v[0])+' − '+fmt(v[1])+' =',.051,L,h*.569,w*.34,p.grey)
        p.put(fmt(v[0] if not s else saved)+' '+unit,.137,R,h*.569,w*.488,p.ink if not s else p.accent,'right',p.k if move else 1)
        return
    if s<2:
        p.put(('每'+item+'用时') if not s else (fmt(v[0])+' − '+fmt(v[1])+' ='),.053,L,h*.568,w*.4,p.grey)
        p.put(fmt(v[0] if not s else saved)+' '+unit,.104,R,h*.568,w*.44,p.ink if not s else p.accent,'right')
        return
    # Each repeated segment stands for one saved block, never an arbitrary count.
    cols=min(10,q) if p.wide else min(6,q)
    if layout:
        # Prefer complete rows unless they need too many columns.
        cols=min(range(max(1,cols-3),cols+1),key=lambda a:((-q)%a,-a))
    rows=math.ceil(q/cols)
    width=(R-L)*(.42 if p.wide else 1)
    dx=width/cols;dy=(.22 if p.wide else .139)*h/rows
    for i in range(q):
        row,col=divmod(i,cols)
        # Each block inherits the upper segment's right-to-left reveal.
        lag=.56*(row+(col+.5)/cols)/rows
        if move:
            offset=cols-col-.5 if not creative or row%2==0 else col+.5
            lag=.53*(row+offset/cols)/rows
        if revision:lag=.45*(cols-1-col)/max(1,cols-1)+.09*row/max(1,rows-1)
        phase=clamp((p.progress-lag)/.44) if s==2 else 1
        k=ease_io(clamp(phase*1.35))
        if not k:continue
        x=L+col*dx;y=h*(.478 if p.wide else .433)+row*dy
        color=blend(p.accent,p.ink,.32*math.sin(math.pi*clamp((p.progress-.6*i/q)/.4))) if s==3 else p.accent
        if tint and s==3:color=blend(color,p.neutral,p.k*.64)
        if move:
            # Cast a fan from the colored interval, then lock to a regular grid.
            start=L if creative else R-dx*.82
            home=ease_io(clamp(phase/.70))
            if not revision:x=x*home+start*(1-home)
            if not revision:y=y*home+.431*h*(1-home)
            y+=dy*.16*math.sin(math.pi*clamp((phase-.7)/.3))
        left=x+dx*.82*(1-k)
        bottom=y+dy*.69*spring(phase,damping=.55)
        box(p,left,y,x+dx*.82,bottom,color)
        if shape:stamp(p,left,y,x+dx*.82,bottom,color,k,creative)
        else:fold(p,left,y,x+dx*.82,bottom,color,.64*k)
    x=L+width+w*.045 if p.wide else L
    width2=R-x
    p.put(f'{q} {item} × {fmt(saved)} {unit} = {fmt(total)} {unit}',.050 if layout else .044,x,h*(.507 if p.wide else .614),width2,p.grey if tint and s==3 else p.ink,opacity=ease_io(clamp((p.progress-.39)/.49)) if move and s==2 else 1)
    if s==3:
        y=h*(.729 if p.wide else .765)
        p.line(x,y,x+(R-x)*p.k,y,p.accent,2)
        baton(p,x+(R-x)*p.k,y,x+(R-x)*p.k,y,p.progress)
        p.put(f'{fmt(total)} ÷ {fmt(divisor)} {eq} {fmt(res)} '+c['result_unit'],.075 if layout else .065,x,h*(.646 if p.wide else .709),width2,p.accent,opacity=p.k)
    else:p.put('每格代表一'+item+'节省的时间',.037,x,h*(.646 if p.wide else .709),width2,p.grey)

def bridge(p,c):
    w,h,u,L,R=p.w,p.h,p.u,p.left,p.right
    layout,tint,move,shape,creative=switches(c)
    revision=c['study']=='revision'
    s,v=p.step,p.v
    if len(v)!=4 or sum(v[:3])!=v[-1]:raise ValueError('桥接图要求期初 + 两个带符号贡献 = 期末')
    cum=[v[0],v[0]+v[1],v[3],v[3]]
    bottom=min([D(0)]+cum);top=max([D(0)]+cum)
    Y=lambda n:h*(.658-.306*float((n-bottom)/(top-bottom or 1)))
    edgeR=R-(.105*w if revision else 0)
    X=lambda i:L+(edgeR-L)*(i+.5)/4
    half=(edgeR-L)*(.078 if layout else .062)
    net=v[-1]-v[0]
    p.put([p.names[0],p.names[1]+'后',p.names[2]+'后','净变化'][s],.049,L,.197*h,.25*w)
    expr=[fmt(v[0]),f'{fmt(v[0])} {v[1]:+f} = {fmt(cum[1])}',f'{fmt(cum[1])} {v[2]:+f} = {fmt(cum[2])}',f'{fmt(v[1])} {v[2]:+f} = {net:+f}'][s]
    p.put(expr+' '+p.unit,.063,R,.197*h,.584*w,p.accent,'right')
    p.line(L,Y(0),R,Y(0),p.grey)
    if s>0 and not move:
        baton(p,X(s-1),h*.698,X(s),h*.698,p.progress)
    for i in range(4):
        x=X(i)
        p.put(p.names[i],.04,x,h*.75,(edgeR-L)*.235,p.ink if i<=s else p.grey,'center')
        if i>s:continue
        a=Y(0 if i in (0,3) else cum[i-1]);b=Y(cum[i])
        k=ease_io(clamp((p.progress-.24)/.76)) if i==s and i else p.k if i==s else 1
        if move and i==3:a,b=b,a
        if move and i==s:
            k=ease_io(clamp((p.progress-(.23 if i else 0))/(.48 if i==3 else .62)))
        y=a+(b-a)*k
        color=p.neutral if i==0 else p.hot if v[i]<0 else p.accent
        if tint and i<s:color=blend(color,p.neutral,.33 if i!=0 else .10)
        if i:
            yy=Y(cum[i-1])
            left=X(i-1)+half
            link=clamp(p.progress/(.23 if move else .29)) if i==s else 1
            end=left+(x-half-left)*ease_io(link)
            p.line(left,yy,end,yy,p.grey,1.6)
            if i==s and link<1:dot(p,end,yy,.009*u,color)
        if round(a)!=round(y):box(p,x-half,min(a,y),x+half,max(a,y),color)
        if shape:stamp(p,x-half,a,x+half,y,color,k,creative)
        else:fold(p,x-half,a,x+half,y,color,k)
        if move and i==s and k:
            # Carry the leading edge along the bar to the next connection.
            edge=x-half+2*half*k
            pulse=math.sin(math.pi*k)
            dot(p,edge,y,.013*u*(1+.5*pulse),color)
            dot(p,edge,y,.006*u,p.bg)
        p.put(f'{v[i]:+f}' if i in (1,2) else fmt(v[i]),(.067 if i==s else .053) if layout else .048,x,min(a,b)-u*(.051 if layout else .044),(edgeR-L)*.228,p.ink if not tint or i==s else p.grey,'center',(ease_io(clamp((p.progress-.25)/.45)) if move else p.k) if s==i else 1)
    if s==3:
        a,b=Y(v[0]),Y(v[-1])
        if revision:
            k=ease_io(clamp((p.progress-.62)/.38))
            x=edgeR+.015*w
            end=a+(b-a)*k
            if k:
                p.line(X(0)+half,a,X(1)-half,a,p.grey)
                p.line(x,a,x,end,p.accent,2)
                for y in (a,end):p.line(x-.01*w,y,x+.01*w,y,p.accent,2)
                p.put(f'{net:+f}',.054,x+.014*w,(a+b)/2,R-x-.014*w,p.accent,'left',k)
            return
        # Draw the net bracket outside the bars to avoid crossing labels.
        for x in range(int(X(0)+half),int(X(0)+half+(R-X(0)-half)*p.k) if move else int(R),10):
            if all(abs(x-X(j))>half+.01*u for j in (1,2,3)):
                p.line(x,a,x+5,a,p.ink)
        for y in (a,b):p.line(R-u*.022,y,R,y,p.ink,2)
        p.line(R-u*.011,a,R-u*.011,b,p.ink,2)
