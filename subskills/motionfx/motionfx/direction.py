"""Direct the sequence once. Timing and geometry depend only on the playhead."""
from math import sin,pi
import cv2
from .dynamics import spring

def choose(spec):
    name=spec.get('direction','auto')
    if name=='auto':
        kinds={c['type'] for c in spec['clips']}
        if 'chart' in kinds:return 'signal'
        if kinds.intersection(('scan_text','slam_text')):return 'press'
        if 'cards' in kinds or (len(kinds)==1 and 'typing' in kinds):return 'play'
        return 'signal'
    if name not in ('press','play','signal'):raise ValueError('direction: press, play, signal, auto')
    return name

def handoff(img,ctx,spec,c,t,now):
    """A chapter index whose moving point compresses at each cut, then releases."""
    from .editorial import palette
    bg,ink,_,accent,_,hair=palette(c)
    h,w=ctx.h,ctx.w
    unit=min(w,h)
    y=round(.803*h)
    width=.862*w
    durations=[row['dur'] for row in spec['clips']]
    total=sum(durations)
    def x(time):return round(.069*w+width*time/total)
    def stroke(a,b,col,weight=1):
        cv2.line(img,(a,y),(b,y),col,max(1,round(weight*unit/540)),cv2.LINE_AA)
    stroke(x(0),x(total),bg,7)
    stroke(x(0),x(total),hair,2)
    stroke(x(0),x(now),accent,2)
    passed=0
    for d in durations[:-1]:
        passed+=d
        cv2.circle(img,(x(passed),y),max(2,round(unit*.005)),ink if passed<=now else hair,-1,cv2.LINE_AA)
    window=min(.37,c['dur']*.24)
    before=max(0,1-(c['dur']-t)/window)
    compression=before**2 if before else 1-spring(t/window,.85,.49)
    r=unit*.010
    rx=max(1,round(r*(1+1.45*compression)))
    ry=max(1,round(r*(1-.47*compression)))
    cv2.ellipse(img,(x(now),y),(rx,ry),0,0,360,accent,-1,cv2.LINE_AA)
    if c['direction']=='play':
        for j in (-1,1):
            offset=round(unit*.026*sin(pi*min(1,t/window)))
            cv2.circle(img,(x(now)+j*offset,y),max(1,round(unit*.003)),accent,-1,cv2.LINE_AA)
