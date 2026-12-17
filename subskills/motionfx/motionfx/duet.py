"""Folded paper cards. The bent corner repeats in the icons and the final rule."""
import cv2
import numpy as np
from .core import clamp
from .editorial import Page, blend


def _step(x):
    x = clamp(x)
    return x*x*(3-2*x)


def _spring(x):
    x = clamp(x) - 1
    return 1 + x*x*(2.36*x + 1.36)


def cards(ctx, t, clip):
    items = clip['cards']
    if not items:
        raise ValueError("cards 需要至少一项")
    n = len(items)
    dark = clip.get('theme') != 'light'
    p = Page(ctx, {'theme': 'dark' if dark else 'light'})
    w,h,u = p.w,p.h,p.u
    L,R = p.left,p.right
    accent = p.accent
    ink = (43,33,15) if dark else p.bg
    stock = (236,246,245) if dark else p.ink
    duration = max(.01,clip['dur'])
    step = min(max(0,clip.get('stagger',.28)),duration*.38/max(n-1,1))
    last = step*(n-1)
    speed = min(max(.08,clip.get('in',.75)),(duration-last)*.45)
    stack = (w < h and n >= 2) or n > 3
    gap = min(.036*u,.2*h/n)
    top = min(.36,max(.245,clip.get('y',.27)))*h
    bottom = .771*h
    pitch = (bottom-top+gap)/n if stack else (R-L+gap)/n
    cw,ch = (R-L,pitch-gap) if stack else (pitch-gap,bottom-top)
    title_y = top-.103*h
    p.put(clip.get('title',''),.094,L,title_y,(R-L)*.76,p.ink)
    # Fold marks at the head re-open when the last card lands.
    close = last+speed*1.35
    tail = max(.01,duration-close)
    for j in range(3):
        a = _spring((t-.07*j*speed)/(.68*speed))
        b = _step(((t-close)/tail-.07*(2-j))/.27)
        x = R-(2-j)*.061*u
        d = (.022+.017*b)*u
        p.line(x-d,title_y+d*a,x,title_y-d*a,
               blend(p.bg,accent,clamp(a)*(.38+.28*j)),9)
    def fill(points,color):
        pts=np.rint(np.asarray(points)*16).astype(np.int32)
        cv2.fillConvexPoly(p.a,pts,color,cv2.LINE_AA,4)

    for i,item in enumerate(items):
        phase = (t-step*i)/speed
        if phase<=0:
            continue
        land = _spring(phase)
        reveal = _step(phase/.56)
        x = L+(0 if stack else pitch*i)
        y = top+(pitch*i if stack else 0)+ch*.12*(1-land)
        # The folded edge carries the panel up from a thin crease.
        end = y+ch*clamp(land)
        a = min(cw,ch)
        turn = _step(((t-close)/tail-.14*i/max(1,n-1))/.48)
        fold = a*(.175+.095*4*turn*(1-turn))*_spring((phase-.07)/.82)
        paper = blend(p.bg,stock if i%2==0 else accent,reveal)
        spot = blend(p.bg,accent if i%2==0 else stock,reveal)
        fill([(x,y),(x+cw-fold,y),(x+cw,y+fold),(x+cw,end),(x,end)],paper)
        if fold>0:
            fill([(x+cw-fold,y),(x+cw,y+fold),(x+cw-fold,y+fold)],spot)
            fill([(x+cw-fold,y+fold),(x+cw,y+fold),(x+cw,y+fold*1.48)],
                 blend(paper,ink,.17))
        alpha = _step((phase-.31)/.4)
        if alpha<=0:
            continue
        color = blend(paper,ink,alpha)
        pad = .102*a
        size = max(10/u,min(.078,.148*ch/u) if not stack else min(.088,.216*ch/u))
        if stack:
            p.put(item['label'],size,x+a*.94,y+ch*.52,cw-1.21*a,color)
        else:
            p.put(item['label'],size,x+pad,y+.803*ch,cw-2*pad,color)
            p.line(x+pad,y+.653*ch,x+pad+_step((phase-.37)/.64)*(cw-2*pad),
                   y+.653*ch,blend(paper,color,.52))
        # Icons share one set of strips: print, stand upright, or split into cells.
        icon = item.get('icon','doc')
        scale = min(1.08,max(.75,max(.01,item.get('size',.85))**.22))
        side = min(.43*ch,.64*cw)*scale if not stack else .54*a*scale
        ox = x+pad
        base = y+(.542 if not stack else .76)*ch
        for j in range(3):
            k = _spring((phase-.29-.115*j)/.78)
            if k<=0:
                continue
            if icon=='chart':
                left = ox+j*.38*side
                right = left+.25*side
                high = base-side*(.38+.286*j)*k
                low = base
            else:
                left = ox
                right = ox+side*(.65 if j==2 and icon!='table' else 1)*k
                high = base-side*(.94-.36*j)
                low = high+.218*side
            # The opposite edge of each strip is cut at the corner's angle.
            cut = min(.096*side,(low-high)*.7,(right-left)*.7)
            fill([(left,high),(right-cut,high),(right,high+cut),
                  (right,low),(left,low)],color)
            if icon=='table':
                p.line(left+(right-left)*.42,high,left+(right-left)*.42,low,paper,3)
        # A short slash takes the fold colour to the next card.
        if not stack:
            d = .039*a
            fx = x+cw-pad-d
            fy = y+.45*ch
            for j in range(3):
                r = _step((phase-.86-j*.085)/.3)
                p.line(fx-d,fy+j*1.36*d,fx-d+r*d,fy+(j*1.36-r)*d,
                       blend(paper,color,r*.65),2.4)
    q = _step((t-close)/(.68*tail))
    if q>0:
        p.line(L,.795*h,L+(R-L)*q,.795*h,accent,2)
    return p.a.astype(np.float32)
