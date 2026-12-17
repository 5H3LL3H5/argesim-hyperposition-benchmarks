"""One-coordinate geometric VOF of a translating periodic slab (no impact)."""
import json
import numpy as np
N=32
C=3/16
RHO_A=1.204/998.2
def exact(step):
    # Right-moving exact periodic slab in cell coordinates; boundaries start at 5 and 13.
    lo=5+step*C; hi=13+step*C
    a=np.zeros(N)
    for i in range(N):
        for k in range(-2,3):
            a[i]+=max(0.,min(i+1,hi+k*N)-max(i,lo+k*N))
    return a
def flux(a):
    result=np.empty_like(a)
    for i,v in enumerate(a):
        if v==0 or v==1:
            result[i]=C*v
        else:
            left,right=a[(i-1)%N],a[(i+1)%N]
            # With a sharp slab separated by >=1 full/empty cell on both sides,
            # these neighboring states identify the orientation exactly.
            assert {left,right}=={0,1}, (i,v,left,right)
            result[i]=min(C,v) if left==0 else max(0.,v-(1-C))
    return result
def one(sign):
    v=sign*.25
    a=exact(0)
    probe=18
    if sign<0:
        a=a[::-1].copy();probe=N-1-probe
    rho=RHO_A+(1-RHO_A)*a
    m=rho*v
    first=None;err=0.;ledger=0.;uniform=0.
    for i in range(1,257):
        b=flux(a if sign>0 else a[::-1])
        f=b-np.roll(b,1)
        rm=RHO_A*C+(1-RHO_A)*b
        dm=(rm-np.roll(rm,1))*v
        if sign<0: f=f[::-1];dm=dm[::-1]
        a=a-f
        m=m-dm
        rho=RHO_A+(1-RHO_A)*a
        ref=exact(i)
        if sign<0: ref=ref[::-1]
        assert a.sum()==8. and min(a)>=0 and max(a)<=1
        err=max(err,float(np.max(abs(a-ref))))
        ledger=max(ledger,abs(float(m.sum()-v*(8+(N-8)*RHO_A))))
        uniform=max(uniform,float(np.max(abs(m/rho-v))))
        if first is None and a[probe]>=.5:
            first=i
    expected=30  # ceil((18 + .5 - 13)/(3/16)) right-going, mirror for left-going
    assert first==expected and err==0 and ledger<1e-13 and uniform<1e-12
    return {'direction':sign,'phase_volume_LU':float(a.sum()),'max_alpha_error_vs_exact':err,
        'max_global_momentum_error':ledger,'max_uniform_velocity_error':uniform,
        'probe_first_half_fill_step':first,'probe_expected_step':expected}
print(json.dumps({'scope':'manufactured constant-velocity translated slab; fixed shape, no deforming interface impact/wetting; one-coordinate exact reconstruction; conservative water and density-consistent momentum flux','courant':C,'simulated_steps':256,'cases':[one(1),one(-1)]},indent=2))
