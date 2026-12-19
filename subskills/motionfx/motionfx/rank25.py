"""Ranked bars. Width is always a projection onto the common linear axis.
Animate registration marks and thickness, never overshoot measured values.
"""
import math
import cv2
from .core import clamp, ease_io
from .dynamics import spring
from .editorial import blend, fold, relay


def registration(p, zero, x, y, half, color, arrival):
    # Three cuts echo the header. Reverse their direction for negative data.
    sign = 1 if x >= zero else -1
    width = abs(x-zero)
    size = min(half, width*.19)
    if size < 2:
        return
    for j in range(3):
        d = size*(.35+j*1.23)
        depth = size*(1.05+.46*arrival)
        p.line(x-sign*(d+depth), y+depth/2, x-sign*d, y-depth/2,
               blend(color, p.bg, .76-.12*j), 2.2)


def ranked(p,c,t,vals,labels,focus,fade,prior,strings):
    study=c['study']
    full=study in ('combined','creative','revision')
    layout=full or study=='layout'
    motion=full or study=='motion'
    shape=full or study=='shape'
    palette=full or study=='color'
    track=study=='creative'
    n=len(vals)
    u,w,h=p.u,p.w,p.h
    lo,hi=min(0,min(vals)),max(0,max(vals))
    span=hi-lo or 1
    top=.33*h
    step=.451*h/n
    L,R=w*.32,w*.718
    if layout:
        top=h*(.323 if c.get('_split') else .254)
        step=(h*.778-top)/n
        small=min(.049,step*.64/u)
        font=p.ctx.font(max(9,int(u*small)))
        width=min(.236*w,max(.08*w,max(font.getlength(str(a)) for a in labels)+9))
        font=p.ctx.font(max(9,int(.059*u)))
        gap=.019*u
        reserve=min(.18*w,max(font.getlength(a) for a in strings)+9+gap)
        L=p.left+width+.025*u+(reserve if lo<0 else 0)
        R=p.right-reserve
    zero=L+(R-L)*(-lo/span)
    p.line(zero,top+.005*h,zero,top+step*n-.004*h,p.grey)
    first=min([e['at'] for e in c.get('events',[]) if e['at']>0]+[c['dur']])
    duration=min(1.40,max(.45,first*.92),c['dur']*.65)
    base=c.get('compare')
    if base is not None and study=='revision':
        from decimal import Decimal
        delta=Decimal(str(vals[focus]))-Decimal(str(vals[base]))
        x1,x2=[zero+(R-L)*vals[i]/span for i in (base,focus)]
        # Keep the bracket when a subtitle repeats the same comparison.
        since=c.get('_at',-1)
        for event in reversed(c.get('events',[])):
            if event['at']>t:continue
            if 'focus' not in event and 'compare' not in event:continue
            if (event.get('focus',focus),event.get('compare'))!=(focus,base):break
            since=event['at']
        k=ease_io(clamp((t-since-.18)/.32))
        mid=max(p.left+w*.16,min((x1+x2)/2,p.right-w*.16))
        if k:
            end=x1+(x2-x1)*k
            p.line(x1,.296*h,end,.296*h,p.accent,2)
            for x,j in ((x1,base),(end,focus)):
                p.line(x,h*.289,x,h*.303,p.accent,2)
                if k>.95:
                    for y in range(round(h*.308),round(top+step*(j+.5)),9):p.line(x,y,x,y+3,p.grey)
            p.put(f'{delta:+f} '+c.get('delta_unit',''),.052,mid,h*.25,.32*w,p.accent,'center',k)
    for i,v in enumerate(vals):
        y=top+(i+.5)*step
        k=(1-fade)*(prior==i)+fade*(focus==i)
        if motion:
            # The first mark starts the wave. The last has a shorter run-up.
            delay=.36*i/max(1,n-1)
            phase=clamp((t/duration-delay)/(.90-delay*.55))
            prog=ease_io(clamp(phase*1.22))
            pulse=math.sin(math.pi*clamp((phase-.57)/.43))
            pressure=.61+.39*spring(phase,damping=.48)+.20*pulse
        else:
            prog=ease_io(clamp((t/min(1,c['dur']*.42)-i*.085)/.63))
            pressure=.72+.28*spring(clamp((t-i*.085)/.8))
        x=zero+(R-L)*v*prog/span
        thick=max(2,round((min(u*.034,step*.22) if shape else min(u*.021,step*.205))*pressure))
        tint=p.neutral
        if palette and focus is not None:
            tint=blend(p.neutral,p.bg,.22)
            if i==base:
                tint=blend(tint,p.ink,fade*.72)
        color=blend(tint,p.accent,k)
        if c.get('colors') and focus is None:
            color=tuple(c['colors'][i%len(c['colors'])])
        if not layout or track:
            p.line(L,y,R,y,p.hair,1)
        if round(x)!=round(zero):
            if track:
                # A single travelling ring leaves a solid trace up to its centre.
                p.line(zero,y,x,y,color,max(2,thick*.72*540/u))
                radius=max(2,round(thick*(.66+.22*k)))
                cv2.circle(p.a,(round(x),round(y)),radius,color,-1,cv2.LINE_AA)
                cv2.circle(p.a,(round(x),round(y)),max(1,round(radius*.50)),p.bg,-1,cv2.LINE_AA)
            else:
                cv2.rectangle(p.a,(round(zero),round(y)-thick),(round(x),round(y)+thick),color,-1)
                if shape:
                    registration(p,zero,x,y,thick,color,prog)
                else:
                    fold(p,zero,y-thick,x,y+thick,color,prog)
        label=blend(p.ink if palette else p.grey,p.accent,k)
        number=blend(p.ink,p.accent,k)
        if layout:
            p.put(labels[i],small,p.left+width,y,width,label,'right')
            pad=gap+(thick if track else 0)
            tip=x+(pad if v>=0 else -pad)
            if track:
                a,b=(tip,tip+reserve-pad) if v>=0 else (tip-reserve+pad,tip)
                p.line(a,y,b,y,p.bg,3)
            p.put(strings[i],min(.048+.011*k,step*.67/u),tip,y,reserve-pad,
                  number,'left' if v>=0 else 'right',clamp((prog-.67)/.33) if motion else prog)
        else:
            p.put(labels[i],min(.042,step*.64/u),p.left,y,w*.23,label)
            p.put(strings[i],min(.047+.018*k,step*.76/u),p.right,y,w*.20,number,'right',prog)
    relay(p,c,t,focus,prior,top,step,p.left-.024*u if layout else w*.759,True)
