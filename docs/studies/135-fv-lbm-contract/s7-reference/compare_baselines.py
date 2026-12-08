#!/usr/bin/env python3
"""Serial synthetic local comparison. No trajectory, CFD or learned model.

Two distinct feasible sets are reported separately: positivity only, and
positivity plus H(new)<=H(baseline). Same inputs/targets within each set.
Objective families differ intentionally; their target error is a diagnostic,
not a claim that one objective is a universal physical accuracy criterion.
"""
import csv
import json
import math
import os
from pathlib import Path
import statistics
import time

import numpy as np
import s7_reference as s

ROOT=Path(__file__).resolve().parent


def cases(stencil):
    rng=np.random.default_rng(735 if stencil.name=='D2Q9' else 7327)
    for i in range(8):
        f=rng.uniform(.03,.25,len(stencil.weights)); f/=math.fsum(f)
        raw=rng.normal(0,.1,stencil.N.shape[1]); delta=stencil.N@raw
        maximum=min([1.]+[float((f[j]-1e-7)/-v) for j,v in enumerate(delta) if v<0])
        witness=f+.6*maximum*delta
        target=stencil.B@witness
        kind='reachable'
        if i%2:
            target[0]=-.2-.05*i; kind='incompatible_second_moment'
        yield {'id':f'{stencil.name}-{i:02d}','kind':kind,'f':f,'target':target,'eps':1e-7,
               'witness':witness if kind=='reachable' else None}


def methods(panel):
    budget=0. if panel=='nonincreasing_entropy' else None
    out=[('S7.0',lambda st,f,t,eps:s.baseline_control(st,f,eps=eps)),
         ('S7.1',lambda st,f,t,eps:s.reconstruct(st,f,t,eps=eps,entropy_budget=budget)),
         ('S7.2',lambda st,f,t,eps:s.entropy_minimum(st,f,eps=eps)),
         ('S7.3-L2',lambda st,f,t,eps:s.reconstruct(st,f,t,eps=eps,regularization=.1,entropy_budget=budget)),
         ('S7.3-H-L2',lambda st,f,t,eps:s.reconstruct(st,f,t,eps=eps,regularization=.1,
                                                   entropy_weight=.02,entropy_budget=budget))]
    return out


def metric_row(st,case,panel,name,result,times,cpus):
    f=case['f']; g=result.populations; S=math.fsum(f)
    inv=max(abs(s.invariant_vector(st,g)-s.invariant_vector(st,f)))
    dh=s.entropy_difference(g,f,st.weights)
    kkt=result.diagnostics.get('kkt',{})
    return {'stencil':st.name,'case':case['id'],'kind':case['kind'],'constraints':panel,'method':name,
            'status':result.status,'reason':result.reason,
            'normalized_target_error':math.hypot(*((st.B@g-case['target'])/S)),
            'entropy_change':dh,'entropy_budget_violation':max(0.,dh) if panel=='nonincreasing_entropy' else None,
            'min_population':float(min(g)),'invariant_residual':float(inv),
            'invariant_residual_ulps':float(inv/math.ulp(S)),
            'kkt_stationarity':kkt.get('stationarity'),
            'kkt_complementarity':kkt.get('complementarity'),
            'median_wall_us':statistics.median(times)/1000,
            'median_cpu_us':statistics.median(cpus)/1000,
            'physical_flow_error':None,'target_estimation_error':None,'inference_time':None,
            'amplitudes':result.amplitudes.tolist(),'populations':g.tolist()}


def worked_examples():
    f=np.array([.12,.03,.02]); target=np.array([.08]); rows=[]
    for name,fn in methods('positivity'):
        r=fn(s.D2,f,target,0.)
        rows.append({'method':name,'a':float(r.amplitudes[0]),'populations':r.populations.tolist(),
                     'moment':float((s.D2.B@r.populations)[0]),'error':float((s.D2.B@r.populations-target)[0]),
                     'entropy_change':s.entropy_difference(r.populations,f,s.D2.weights),'status':r.status})
    r=s.reconstruct(s.D2,f,target,entropy_budget=0.)
    rows.append({'method':'S7.1 + H<=H0','a':float(r.amplitudes[0]),'populations':r.populations.tolist(),
                 'moment':float((s.D2.B@r.populations)[0]),'error':float((s.D2.B@r.populations-target)[0]),
                 'entropy_change':s.entropy_difference(r.populations,f,s.D2.weights),'status':r.status})
    f27=np.ones(9); raw=np.array([1.,1.,0.,0.,0.,0.]); r=s.reconstruct(s.D27,f27,s.D27.B@f27+raw)
    return {'D2':{'baseline':f.tolist(),'incoming_target':target.tolist(),'rows':rows},
            'D27_projection':{'baseline':f27.tolist(),'raw_amplitude':raw.tolist(),
                              'optimal_amplitude':r.amplitudes.tolist(),'population':r.populations.tolist(),
                              'diagnostics':r.diagnostics}}


def main():
    os.chdir(ROOT); (ROOT/'results').mkdir(exist_ok=True)
    rows=[]; inputs=[]; repetitions=5
    for st in (s.D2,s.D27):
        for case in cases(st):
            inputs.append({'stencil':st.name,**{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in case.items()}})
            for panel in ('positivity','nonincreasing_entropy'):
                for name,fn in methods(panel):
                    # First call warms the path and is not included in timing.
                    warm=fn(st,case['f'],case['target'],case['eps'])
                    times=[]; cpus=[]
                    for _ in range(repetitions):
                        cpu=time.process_time_ns(); start=time.perf_counter_ns()
                        result=fn(st,case['f'],case['target'],case['eps'])
                        times.append(time.perf_counter_ns()-start); cpus.append(time.process_time_ns()-cpu)
                        if result.status!=warm.status or not np.array_equal(result.populations,warm.populations):
                            raise AssertionError('nondeterministic repeated output')
                    row=metric_row(st,case,panel,name,result,times,cpus)
                    if row['min_population']<case['eps'] or row['invariant_residual_ulps']>128:
                        raise AssertionError('delivered state failed invariant/floor checks')
                    if panel=='nonincreasing_entropy' and row['entropy_change']>max(5e-14,result.diagnostics.get('entropy_budget_tolerance',0.)):
                        raise AssertionError('common entropy constraint violated')
                    rows.append(row)
    aggregates=[]
    for st in ('D2Q9','D3Q27'):
        for panel in ('positivity','nonincreasing_entropy'):
            for name,_ in methods(panel):
                group=[r for r in rows if r['stencil']==st and r['constraints']==panel and r['method']==name]
                aggregates.append({'stencil':st,'constraints':panel,'method':name,'cases':len(group),
                    'mean_target_error':statistics.mean(r['normalized_target_error'] for r in group),
                    'max_target_error':max(r['normalized_target_error'] for r in group),
                    'mean_entropy_change':statistics.mean(r['entropy_change'] for r in group),
                    'max_entropy_change':max(r['entropy_change'] for r in group),
                    'fallbacks':sum(r['status']=='FALLBACK' for r in group),
                    'optimized':sum(r['status'].startswith('OPTIMAL') for r in group),
                    'median_wall_us':statistics.median(r['median_wall_us'] for r in group),
                    'median_cpu_us':statistics.median(r['median_cpu_us'] for r in group),
                    'max_invariant_ulps':max(r['invariant_residual_ulps'] for r in group),
                    'max_kkt_stationarity':max([r['kkt_stationarity'] for r in group if r['kkt_stationarity'] is not None] or [0.])})
    output={'scope':'16 manufactured local states, 160 method/constraint comparisons; no physical CFD errors',
            'repetitions':repetitions,'threads':{'OPENBLAS_NUM_THREADS':os.environ.get('OPENBLAS_NUM_THREADS'),
            'OMP_NUM_THREADS':os.environ.get('OMP_NUM_THREADS')},'inputs':inputs,'rows':rows,'aggregates':aggregates,
            'notes':['Timing is this Python reference on one shared-host session, not a production or NO speed benchmark.',
                     'Positivity-only and entropy-constrained panels have different admissible sets; do not pool them.',
                     'All methods in each panel receive identical states/targets/floors and meet the same panel constraints.',
                     'S7.2 minimizes entropy, not target mismatch; S7.3 adds stated penalties.',
                     'Fallback returns baseline and is counted, never promoted to an optimizer success.',
                     'Physical flow error, target estimation quality, future NO inference and training cost are not measured.']}
    (ROOT/'results/baseline_comparison.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    scalar_keys=[k for k in rows[0] if k not in ('amplitudes','populations')]
    with (ROOT/'results/baseline_comparison.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=scalar_keys); writer.writeheader()
        writer.writerows({k:r[k] for k in scalar_keys} for r in rows)
    with (ROOT/'results/baseline_summary.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(aggregates[0])); writer.writeheader(); writer.writerows(aggregates)
    examples=worked_examples()
    (ROOT/'results/worked_examples.json').write_text(json.dumps(examples,indent=2,allow_nan=False)+'\n')
    print(json.dumps(aggregates,indent=2)); print(json.dumps(examples,indent=2))


if __name__=='__main__':
    main()
