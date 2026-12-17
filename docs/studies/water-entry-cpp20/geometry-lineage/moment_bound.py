"""Exact-rational outer enclosure of face export with one measured moment."""
from fractions import Fraction as F
from face_bounds import phase_extent


def extrema(a,q,w):
    """Extrema of the unnormalized moment toward the interior, at fixed w."""
    if any(type(x) not in (int,F) for x in (a,q,w)):
        raise ValueError("use exact values or bound uncertainty explicitly")
    a,q,w=map(F,(a,q,w))
    l,h=phase_extent(a,q)
    if not l<=w<=h:
        raise ValueError("export outside the volume-only range")
    b=a-w
    return (w*w+b*b)/2+q*b, q*w-w*w/2+b-b*b/2


def enclosure(a,q,moment=None,*,bits=48):
    """Bracket feasible export; moment=None retains the volume-only bound.

    The return bounds round outward on exact rational bisection. They are
    not a selection of physical flux, not a simultaneous face guarantee.
    """
    if any(type(x) not in (int,F) for x in (a,q)):
        raise ValueError("use exact volume data")
    if type(bits) is not int or not 1<=bits<=128:
        raise ValueError("unsupported precision")
    a,q=map(F,(a,q))
    l,h=phase_extent(a,q)
    if moment is None:
        return l,h
    if len(moment)!=2 or any(type(x) not in (int,F) for x in moment):
        raise ValueError("use a rational interval for the measured moment")
    lo,hi=moment
    if lo>hi or hi<a*a/2 or lo>a-a*a/2:
        raise ValueError("inconsistent moment")
    if l==h:
        return l,h

    def threshold(fun, target, lower_export):
        x,y=l,h
        for bx in (x,y):
            if fun(bx)==target:
                return bx
        for _ in range(bits):
            z=(x+y)/2
            f=fun(z)
            if f==target:
                return z
            if f>target:
                x=z
            else:
                y=z
        return x if lower_export else y

    mn=lambda w:extrema(a,q,w)[0]
    mx=lambda w:extrema(a,q,w)[1]
    left=l if mn(l)<=hi else threshold(mn,hi,True)
    right=h if mx(h)>=lo else threshold(mx,lo,False)
    return left,right
