#!/usr/bin/env python3
"""Export exact local objectives and measured aggregate results; no CFD."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import s7_reference as s

ROOT=Path(__file__).resolve().parent
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,
                     'svg.fonttype':'none','savefig.facecolor':'white'})


def main():
    out=ROOT/'results'; data=json.loads((out/'worked_examples.json').read_text())
    rows=data['D2']['rows']; f=np.array(data['D2']['baseline']); target=data['D2']['incoming_target'][0]
    L=-min(f[1:]); U=f[0]/2
    a=np.linspace(np.nextafter(L,0),np.nextafter(U,0),700)
    populations=f[None,:]+a[:,None]*s.D2.N[:,0]
    error=(populations[:,1]+populations[:,2]-target)**2
    dh=np.array([s.entropy_difference(g,f,s.D2.weights) for g in populations])
    fig,axes=plt.subplots(2,1,figsize=(10,7.8),sharex=True,layout='constrained')
    axes[0].plot(a,error,color='#1f536e',lw=2)
    axes[1].plot(a,dh,color='#1f536e',lw=2)
    axes[1].axhline(0,color='#202020',lw=1,ls='--',label='Entropiebudget 0')
    selected=[(rows[0],'#555555','S7.0: Basis'),(rows[1],'#bd4d28','S7.1: Zielmoment'),
              (rows[2],'#33785a','S7.2: Entropieminimum'),(rows[-1],'#7a4b9e','Zielmoment mit H <= H0')]
    for row,color,label in selected:
        for ax in axes:
            ax.axvline(row['a'],color=color,alpha=.55,lw=1,ls=':')
        axes[0].scatter(row['a'],row['error']**2,color=color,s=55,zorder=3,label=label)
        axes[1].scatter(row['a'],row['entropy_change'],color=color,s=55,zorder=3)
    axes[0].legend(loc='upper right',fontsize=10)
    axes[0].set_ylabel('Quadratischer Zielmomentfehler')
    axes[1].set_ylabel('H(f neu) - H(f Basis)')
    axes[1].set_xlabel('Zulässige D2Q9-Amplitude a')
    axes[0].set_title('S7: Zieltreue und Entropie sind unterschiedliche lokale Ziele',loc='left',fontweight='bold',pad=14)
    for ax in axes:
        ax.grid(alpha=.18); ax.set_xlim(L,U)
    fig.suptitle('Synthetisches Beispiel: f* = (0,12; 0,03; 0,02), Ziel Pi_yy = 0,08, eps = 0',fontsize=10)
    fig.savefig(out/'s7_scalar_tradeoff.png',dpi=180)
    fig.savefig(out/'s7_scalar_tradeoff.svg')
    plt.close(fig)

    comp=json.loads((out/'baseline_comparison.json').read_text())
    fig,axes=plt.subplots(1,2,figsize=(12,5.3),sharey=True,layout='constrained')
    methods=['S7.0','S7.1','S7.2','S7.3-L2','S7.3-H-L2']; x=np.arange(len(methods))
    for ax,st in zip(axes,('D2Q9','D3Q27')):
        for offset,panel,color,label in ((-.18,'positivity','#356585','Positivität'),
                                        (.18,'nonincreasing_entropy','#7d9d65','Positivität und H <= H0')):
            vals=[next(r['mean_target_error'] for r in comp['aggregates']
                       if r['stencil']==st and r['method']==m and r['constraints']==panel) for m in methods]
            ax.bar(x+offset,vals,width=.34,color=color,label=label)
        ax.set_title(st+' · 8 synthetische Zustände',loc='left',fontweight='bold')
        ax.set_xticks(x,methods,rotation=25,ha='right'); ax.grid(axis='y',alpha=.18); ax.set_axisbelow(True)
    axes[0].set_ylabel('Mittlerer normierter Zielmomentfehler')
    axes[1].legend(fontsize=10)
    fig.suptitle('Lokaler Baselinevergleich · getrennte zulässige Mengen · keine CFD-Genauigkeitsaussage',fontsize=11)
    fig.savefig(out/'s7_baseline_comparison.png',dpi=180)
    fig.savefig(out/'s7_baseline_comparison.svg')
    plt.close(fig)
    print('Wrote four PNG/SVG plot files.')


if __name__=='__main__':
    main()
