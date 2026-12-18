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

from .core import blit
from .dynamics import spring


def dot(p,x,y,r,color):
    cv2.circle(p.a,(round(x*16),round(y*16)),max(1,round(r*16)),color,-1,cv2.LINE_AA,4)


def emblem(p,kind,x,y,r,phase,drive):
    """A single point unfolds into a woodcut, an instrument, or a moving iris."""
    pi=math.pi
    arrive=clamp(phase/.46)
    settle=clamp((phase-.54)/.38)
    if kind=='press':
        # A stack of engraved strokes lands, shears and locks in register.
        for i in range(39):
            t=i/38
            a=clamp((arrive-.44*t)/.56)
            b=clamp((settle-.32*(1-t))/.68)
            yy=1.94*t-.97
            half=r*math.sqrt(1-yy*yy)*ease(a)
            slip=r*.185*math.sin(2*pi*t+drive*pi)*(1-ease(b))
            yi=y+yy*r*(.15+.85*spring(a))
            if half>1:
                curve(p,[(x-half+slip,yi),(x+half+slip,yi)],p.accent if t<.58 else p.ink,
                      max(1,r*540/p.u*(.045 if t<.58 else .012+.026*(1-t)/.42)))
        # The knockout aligns with the register after the last stroke lands.
        cx=x+r*.32*ease(drive)
        cy=y+r*(.15-.46*spring(settle))
        dot(p,cx,cy,r*(.06+.18*ease(phase/.32)),p.bg)
        dot(p,cx,cy,r*(.15-.075*ease(phase/.36)),p.ink)
    elif kind=='play':
        # Staggered elastic petals with a shared pivot. Recoil in reverse order.
        for i in range(10):
            f=i/10
            k=spring(clamp((arrive-.35*f)/.65),damping=.54)
            b=spring(clamp((settle-.3*(1-f))/.7),damping=.63)
            a=2*pi*f+pi*(.43*drive-.17*b)
            length=.61*k+.04*b
            cx=x+length*r*math.cos(a);cy=y+length*r*math.sin(a)
            color=p.accent if i%2 else p.ink
            cv2.ellipse(p.a,(round(cx*16),round(cy*16)),
                (max(1,round(r*16*(.055+.29*k))),max(1,round(r*16*(.055+.122*k)))),
                math.degrees(a)+32*b,0,360,color,-1,cv2.LINE_AA,4)
        dot(p,x,y,r*(.19+.065*spring(settle)),p.bg)
        dot(p,x,y,r*(.105+.058*spring(settle)),p.accent)
    else:
        # An oscillating trace tightens into a reticle, its sweep damps to rest.
        for i in range(60):
            a=2*pi*i/60
            k=ease((arrive-i/120)*2)
            rad=r*(.78+.19*k)
            dr=r*(.14 if i%5==0 else .042)
            co,si=math.cos(a),math.sin(a)
            color=blend(p.hair,p.accent if i%5==0 else p.grey,k)
            curve(p,[(x+(rad-dr)*co,y+(rad-dr)*si),(x+rad*co,y+rad*si)],color,2 if i%5==0 else 1)
        for i in range(6):
            a=np.linspace(0,2*pi,95)
            q=clamp((phase-.025*i)/.78)
            s=.56-.27*ease(q)+.18*np.sin(3*a+q*2*pi+i*.22)*math.sin(q*pi)
            curve(p,np.column_stack((x+r*(s+.047*i)*np.cos(a),y+r*(s+.047*i)*np.sin(a))),
                  blend(p.accent,p.bg,.12*i),1.3)
        a=2*pi*(drive-.25)
        cx=x+r*.76*math.cos(a);cy=y+r*.76*math.sin(a)
        curve(p,[(x,y),(cx,cy)],p.accent,1.5)
        dot(p,cx,cy,r*.052,p.accent)
        dot(p,x,y,r*(.06+.1*math.sin(pi*settle)),p.accent)


def ribbon(p,x0,x1,y,q,phase,kind):
    """A travelling impulse leaves the final indicator on a fixed rail."""
    x=x0+q*(x1-x0)
    p.line(x0,y,x1,y,p.hair,2)
    if kind=='signal':
        for j in range(49):
            f=j/48
            xx=x0+f*(x1-x0)
            lift=math.exp(-((q-f)*17)**2)*math.sin(math.pi*q)
            ht=(.024 if j%6==0 else .011)+.058*lift
            p.line(xx,y-.013*p.u,xx,y-(.013+ht)*p.u,p.accent if f<=q else p.neutral,2 if j%6==0 else 1)
    elif kind=='play':
        for i in range(1,11):
            f=i/11
            d=(q-f)*5
            lift=math.sin(math.pi*clamp(d))**2
            dot(p,x0+f*(x1-x0),y-.064*p.u*lift,p.u*(.006+.008*lift),p.ink)
    p.line(x0,y,x,y,p.accent,3)
    dot(p,x,y,p.u*(.012+.009*math.sin(math.pi*clamp((phase-.63)/.27))),p.accent)


def text_lines(text,limit):
    lines=[]
    for part in text.split('\n'):
        while len(part)>limit:
            pos=max([i+1 for i,s in enumerate(part[:limit]) if s in '，。；、？！ '] or [limit])
            if part[pos] in '，。；、？！':pos+=1
            lines.append(part[:pos]);part=part[pos:]
        lines.append(part)
    return lines


def plate(ctx,t,c):
    p=Page(ctx,c)
    p.header(c)
    L,R,u,h,w=p.left,p.right,p.u,p.h,p.w
    D=c['dur']
    phase=clamp(t/D)
    kind=c.get('direction','signal' if c.get('theme')=='dark' else 'press')
    num=c['type']=='counter'
    # Press pairs a left-hand woodcut with flush right type. The scanner faces it.
    left_icon=(kind=='press') != (num and kind=='play')
    wide=p.wide
    radius=min(.205*u,.122*w) if wide else min(.128*u,.09*h)
    if wide:
        x0=L if not left_icon else L+.327*w
        x1=R if left_icon else R-.327*w
        ex=L+.145*w if left_icon else R-.145*w
        ey=.422*h
        top=.17*h
        bottom=.64*h
    else:
        ex=(L+radius if kind=='press' else R-radius if kind=='signal' else w/2)
        ey=.25*h
        top=.363*h
        bottom=.655*h
        x0,x1=L,R
    span=x1-x0
    if num:
        v=clamp(t/max(.01,min(c.get('count_dur',min(2,D*.68)),D*.9)))
        q=ease(v)
        if kind=='play':
            q=.46*ease(v/.43)+.54*ease((v-.38)/.62)
        if kind=='press':q=1-(1-v*v)**3
        start,end=c.get('from',30),c.get('to',0)
        unit=c.get('unit','')
        width=min(w*.16,ctx.font(int(.052*u)).getlength(unit)+8) if unit else 0
        right=x1-width-.024*u
        limit=right-x0
        size=min(.249,(bottom-top)*.67/u)
        while size*u>10 and max(ctx.font(int(size*u)).getlength(str(n)) for n in (start,end))+10>limit:
            size*=.95
        align='right' if left_icon else 'left'
        p.put(c.get('title'),min(.059,.061*h/u),x1 if left_icon else x0,top+.038*h,span,p.ink,align)
        y=top+(bottom-top)*.63
        p.put(str(round(start+(end-start)*q)),size,right,y,limit,p.accent,'right')
        if unit:p.put(unit,.052,x1,y+.14*size*u,width,p.ink,'right')
    else:
        lines=text_lines(c.get('text',''),10 if wide else 7)
        if len(lines)>4:
            from .editorial import feature
            return feature(ctx,t,c)
        n=len(lines)
        size=min(.19,(bottom-top)/(u*n*1.19),.98*span/(u*max(1,max(map(len,lines)))))
        sz=max(9,int(size*u))
        font=ctx.font(sz)
        tick=lambda ch:1.9 if ch in '，。；、？！' else 1
        total=sum(tick(ch) for ch in ''.join(lines))
        step=min(c.get('cps',.09),D*.56/max(1,total))
        elapsed=0
        for j,line in enumerate(lines):
            y=(top+bottom)/2+(j-(n-1)/2)*sz*1.19
            advance=sum(font.getlength(ch) for ch in line)
            x=(x1-advance if left_icon else x0) if kind!='play' else (x0+x1-advance)/2
            color=p.accent if j==n-1 and n>1 else p.ink
            # Use the font's actual baseline so punctuation does not float.
            box=font.getbbox('永')
            for i,ch in enumerate(line):
                a=clamp((t-elapsed*step)/min(.54,D*.24))
                elapsed+=tick(ch)
                if a>0 and not ch.isspace():
                    b=font.getbbox(ch)
                    layer=ctx.text(ch,sz,fill=color[::-1],stroke=0,pad=2)
                    dx=0
                    if kind=='play':
                        k=spring(a,damping=.54)
                        dy=(1-k)*.43*(-1 if i%2 else 1)
                        layer=cv2.resize(layer,None,fx=1,fy=.65+.35*k)
                    elif kind=='press':
                        dy=.32*(1-spring(a,damping=.78))
                    else:
                        dy=0
                        dx=-.29*(1-ease(a*1.55))
                    blit(p.a,layer,round(x-2+dx*sz+b[0]),round(y+dy*sz+b[1]-(box[1]+box[3])/2-2),ease(a*2))
                x+=font.getlength(ch)
        q=ease(phase/.73)
    emblem(p,kind,ex,ey,radius,phase,q)
    ribbon(p,x0,x1,.748*h,q,phase,kind)
    return p.a.astype(np.float32)
