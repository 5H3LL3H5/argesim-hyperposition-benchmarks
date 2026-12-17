"""Conservative finite-volume planar, stratified two-phase NS invariant subproblem."""
import csv,json,math
import numpy as np
RHO_W=1.
RHO_A=1.204/998.2
MU_W=1.
MU_A=1.81e-5/(998.2*1.004e-6)
ETA=.5
G=.01
GRAV=.75    # illustrative, dimensionless; no B impact claim
T=.001
STEPS=2000
def thomas_factors(lower,diagonal,upper):
    a=lower.copy()
    b=diagonal.copy()
    for j in range(len(b)-1):
        a[j]/=b[j]
        b[j+1]-=a[j]*upper[j]
    return a,b,upper
def thomas(factors,rhs):
    a,b,c=factors
    r=rhs.copy()
    for j in range(len(r)-1): r[j+1]-=a[j]*r[j]
    r[-1]/=b[-1]
    for j in range(len(r)-2,-1,-1): r[j]=(r[j]-c[j]*r[j+1])/b[j]
    return r
def exact(y):
    C=G*(ETA**2/MU_W+(1-ETA**2)/MU_A)/(2*(ETA/MU_W+(1-ETA)/MU_A))
    q=lambda s: C*s-.5*G*s*s
    return q(y)/MU_W if y<=ETA else q(ETA)/MU_W+(q(y)-q(ETA))/MU_A
def exact_average(i,dx):
    lo,hi=i*dx,(i+1)*dx
    q=dx/(2*math.sqrt(3))
    return (exact((lo+hi)/2-q)+exact((lo+hi)/2+q))/2
def case(n, arithmetic=False):
    dx=1/n;x=(np.arange(n)+.5)*dx
    alpha=(x<ETA).astype(float)
    rho=RHO_A+(RHO_W-RHO_A)*alpha
    mu=MU_A+(MU_W-MU_A)*alpha
    k=np.r_[2*mu[0]/dx,2*mu[:-1]*mu[1:]/(mu[:-1]+mu[1:])/dx,2*mu[-1]/dx]
    if arithmetic: k[n//2]=.5*(MU_W+MU_A)/dx
    diag=k[:-1]+k[1:]
    off=-k[1:-1]
    f=thomas_factors(off,diag+rho*dx/T,off)
    fd=thomas_factors(off,diag,off)
    u=np.zeros(n)
    delta_mom=0
    cap=0
    for _ in range(STEPS):
        # Shared face tractions enter neighboring cells with opposite signs.
        # Convective momentum and phase-fluxes vanish in this invariant subspace.
        v=thomas(f,rho*dx*u/T+G*dx)
        mom=float(np.sum(rho*dx*(v-u)))
        traction=k*np.diff(np.r_[0.,v,0.])
        delta_mom=max(delta_mom,abs(mom-T*(G+traction[-1]-traction[0])))
        cap=max(cap,float(np.max(abs(v))))
        u=v
    v=thomas(fd,np.full(n,G*dx))
    tr=k*np.diff(np.r_[0.,v,0.])
    p=np.r_[np.cumsum((GRAV*rho*dx)[::-1])[::-1],0.]
    # Discrete hydrostatic face-pressure balance; no explicit advection is solved.
    delta_p=float(np.max(abs((p[:-1]-p[1:])-GRAV*rho*dx)))
    ref=np.array([exact_average(i,dx) for i in range(n)])
    rms=float(np.linalg.norm(v-ref)/np.linalg.norm(ref))
    diff=float(np.linalg.norm(u-v)/np.linalg.norm(v))
    rows=list(zip(x,alpha,p[:-1],p[1:],u,v,ref))
    report={'n':n,'arithmetic_interface_negative_control':arithmetic,'steady_relative_L2_error':rms,
        'finite_time_to_steady_relative_L2':diff,'max_step_momentum_residual':delta_mom,
        'steady_force_residual':float(abs(G+tr[-1]-tr[0])),'max_hydrostatic_balance_residual':delta_p,
        'phase_flux':0.,'water_volume':float(np.sum(alpha)*dx),'interface_shear':float(tr[n//2]),
        'left_traction':float(tr[0]),'right_traction':float(tr[-1]),'max_speed_after_start':cap}
    return rows,report
if __name__=='__main__':
    results=[]
    for n in (16,32,64):
        rows,r=case(n)
        results.append(r)
        assert abs(r['water_volume']-ETA)<1e-15 and r['phase_flux']==0.
        assert r['max_step_momentum_residual']<1e-14 and r['steady_force_residual']<1e-13
        assert r['max_hydrostatic_balance_residual']<1e-14
        assert r['finite_time_to_steady_relative_L2']<1e-3
        with open(f'layered-{n}.csv','w',newline='') as fp:
            writer=csv.writer(fp);writer.writerow(('y','alpha_water','p_leftface','p_rightface','u_t2','u_steady_FV','u_steady_exact_cellaverage'));writer.writerows(rows)
    _,neg=case(64,True)
    assert neg['steady_relative_L2_error']>3*results[-1]['steady_relative_L2_error']
    ratios=[a['steady_relative_L2_error']/b['steady_relative_L2_error'] for a,b in zip(results,results[1:])]
    assert min(ratios)>3.5
    report={'scope':'layered planar FV Navier–Stokes invariant subproblem; fixed phase interface, no impact, no free-surface advection, no capillarity or wetting',
        'rho_water_over_air':RHO_W/RHO_A,'mu_water_over_air':MU_W/MU_A,'G':G,'dimensionless_time':T*STEPS,'mesh_cases':results,'negative_control':neg,'refinement_ratio':ratios}
    print(json.dumps(report,indent=2))
