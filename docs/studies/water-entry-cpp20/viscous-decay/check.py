"""Isolated viscous decay, with separate physical and implicit-step ledgers."""
import math
import numpy as np
NU=0.002
L=0.30
T=.02*L*L/NU
AMPLITUDE=.05
def trial(n,steps):
    dx=L/n
    dt=T/steps
    x=(np.arange(n)+.5)*dx
    mode=np.sin(2*np.pi*x/L)
    u=AMPLITUDE*mode
    lambda_h=4*NU/dx**2*np.sin(np.pi*np.fft.fftfreq(n))**2
    exact=AMPLITUDE*math.exp(-NU*(2*math.pi/L)**2*T)
    semi=AMPLITUDE*math.exp(-lambda_h[1]*T)
    energy=lambda u:.5*dx*float(np.dot(u,u))
    initial=energy(u)
    physical,numeric,max_res=0.,0.,0.
    for _ in range(steps):
        new=np.fft.ifft(np.fft.fft(u)/(1+dt*lambda_h)).real
        dissipated=dt*NU/dx*float(np.dot(new-np.roll(new,1),new-np.roll(new,1)))
        backward=.5*dx*float(np.dot(new-u,new-u))
        max_res=max(max_res,abs(energy(new)-energy(u)+dissipated+backward))
        physical+=dissipated
        numeric+=backward
        u=new
    a=float(np.dot(u,mode)/np.dot(mode,mode))
    gain=AMPLITUDE*(1+dt*lambda_h[1])**(-steps)
    if abs(a-gain)>1e-14 or max_res>1e-15 or abs(initial-energy(u)-physical-numeric)>1e-15:
        raise RuntimeError("viscous/implicit energy terms do not close")
    if physical<=0 or numeric<=0:
        raise RuntimeError("non-physical dissipation or missing numerical term")
    return abs(a-exact),abs(a-semi),physical,numeric,max_res
if __name__=="__main__":
    old=[]
    for n,steps in [(24,64),(48,64),(48,128)]:
        row=trial(n,steps)
        old.append(row)
        print(f"N={n} steps={steps} continuum_amp_error={row[0]:.10g} "
              f"temporal_amp_error={row[1]:.10g} viscous_energy_per_rho_area={row[2]:.10g} "
              f"BE_energy_per_rho_area={row[3]:.10g} closure={row[4]:.3g}")
    if not(old[1][0]<old[0][0] and old[2][1]<.55*old[1][1] and old[2][3]<.55*old[1][3]):
        raise RuntimeError("space or time refinement did not reduce its own term")
    print("Viscous control PASS: no surface tension, pressure work, or two-phase curvature")
