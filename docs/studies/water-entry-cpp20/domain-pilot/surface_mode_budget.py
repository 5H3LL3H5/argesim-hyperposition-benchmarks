"""Linear capillary/gravity surrogate for finite-domain sensitivities only."""
import json
from pathlib import Path
import numpy as np
profile=json.loads((Path(__file__).parent.parent/"fallmatrix/B-I_B-II-SI.v1.json").read_text())["profiles"]["B-I"]["inputs_SI"]
D=float(profile["diameter"]);U=float(profile["impact_speed_nominal"])
rho=float(profile["water_density"]);sig=float(profile["surface_tension"]);g=float(profile["gravity"])
time=np.linspace(0.,8.*D/U,81)
sigma_xy=.75*D
# Centered disturbance is mirror-even at all axes of the chosen square;
# the periodic FFT even solution equals a rigid sidewall reflection
# surrogate for this particular disturbance. No absorbing boundary.
def modes(width_D,depth_D,per_D=8):
    n=width_D*per_D
    length=width_D*D
    depth=depth_D*D
    x=(np.arange(n)+.5)*length/n-length/2.
    H=np.exp(-(x[:,None]**2+x[None,:]**2)/(2*sigma_xy*sigma_xy))
    k=2*np.pi*np.fft.fftfreq(n,d=length/n)
    K=np.hypot(k[:,None],k[None,:])
    wg=np.sqrt((g*K+(sig/rho)*K**3)*np.tanh(K*depth))
    amp=np.fft.fft2(np.fft.ifftshift(H))/(n*n)
    # Evaluation with the Fourier formula at three common locations
    # rather than changing the probe point when the grid is refined.
    p=[]
    for rr in (0.,D,2*D):
        phase=np.exp(1j*k*(rr-.5*length/n))[:,None]*np.exp(-1j*k*.5*length/n)[None,:]
        p.append((amp*phase).real)
    return np.array([[np.sum(q*np.cos(wg*t)) for q in p] for t in time])
ref=modes(24,12)
fine=modes(24,12,12)
err=float(np.max(abs(ref-fine)))
if err>1e-4:raise RuntimeError("unresolved numerical reference")
print(f"linear surrogate: stop={time[-1]:.6g} s convergence_reference_bound={err:.6g}")
outer=float(np.max(abs(modes(32,16)-fine)))
print(f"outer_domain_sensitivity_24D_to_32D={outer:.6g}")
for width in (6,10,14,18,24):
    for depth in (2,4,8,12):
        deltas=np.max(abs(modes(width,depth)-fine),axis=0)
        print(f"L/D={width} H/D={depth} peak_difference_over_initial_amplitude={deltas.round(7).tolist()}")
print("M53 pilot ONLY: finite-wall/depth effects measured for linear surface waves; no tank dimensions inferred or impact domain admitted")
