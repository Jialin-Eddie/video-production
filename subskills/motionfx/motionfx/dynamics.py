"""Closed form damped step with zero initial velocity; frame-order independent."""
from math import sqrt,cos,sin,exp

def spring(x,mass=1,damping=.68,stiffness=130):
    """Damping is a ratio, not a force. Settle residual vibration near the end."""
    if mass<=0 or stiffness<=0 or damping<0:
        raise ValueError('Invalid spring')
    if x<=0:return 0.
    if x>=1:return 1.
    t=x*sqrt(stiffness/mass)
    z=damping
    if abs(z-1)<1e-6:
        remainder=exp(-t)*(1+t)
    elif z>1:
        a=z+sqrt(z*z-1)
        remainder=(a*exp(-t/a)-exp(-a*t)/a)/(a-1/a)
    else:
        b=sqrt(1-z*z)
        remainder=exp(-z*t)*(cos(t*b)+z/b*sin(t*b))
    f=max(0,(x-.72)/.28)
    return 1-remainder*(1-f*f*(3-2*f))
