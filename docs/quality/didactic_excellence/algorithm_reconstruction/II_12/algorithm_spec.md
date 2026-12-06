# Blind Algorithm Specification: II_12
Source Chapter: book/canonical/band2/ch22_speicher_parallel_performance.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Skalierungsmetriken aus Laufzeitmessungen (Vertrags-API \texttt{argesim\_benchmarks/parallel.py})]
\label{alg:II_12_scaling_metrics}
\begin{lstlisting}[language=Python, basicstyle=\ttfamily\small]
def compute_scaling_metrics(
    serial_seconds: float,
    parallel_seconds: float,
    workers: int,
    *,
    scaling_type: str = "strong",
    topology: HostTopology | None = None,
) -> ScalingMetrics:
    worker_count = _positive_integer(workers, name="workers")
    if scaling_type not in {"strong", "weak"}:
        raise ValueError("scaling_type must be 'strong' or 'weak'")
    t1, tp = float(serial_seconds), float(parallel_seconds)
    if not math.isfinite(t1) or t1 < 0.0 or not math.isfinite(tp) or tp < 0.0:
        raise ValueError("Laufzeiten muessen endlich und >= 0 sein")
    worker_mode = classify_worker_mode(worker_count, topology)
    if tp == 0.0:
        speedup, efficiency = math.inf, math.inf
    elif scaling_type == "strong":
        speedup = t1 / tp
        efficiency = speedup / worker_count
    else:
        # Weak scaling: E(p) = T(1)/T(p), skaliertes S(p) = p * E(p).
        efficiency = t1 / tp
        speedup = worker_count * efficiency
    if worker_count == 1 or t1 == 0.0 or not math.isfinite(speedup) or speedup == 0.0:
        karp_flatt_fe = None
    elif scaling_type == "strong":
        karp_flatt_fe = (worker_count * tp - t1) / ((worker_count - 1) * t1)
    else:
        karp_flatt_fe = (tp / t1 - 1.0) / (worker_count - 1)
    negative_speedup = bool(
        worker_count > 1 and (tp > worker_count * t1 if scaling_type == "weak" else tp > t1)
    )
    return ScalingMetrics(
        workers=worker_count, worker_mode=worker_mode, scaling_type=scaling_type,
        serial_seconds=t1, parallel_seconds=tp, speedup=speedup,
        efficiency=efficiency, karp_flatt_fe=karp_flatt_fe,
        negative_speedup=negative_speedup,
    )
\end{lstlisting}
\end{algorithmus}
```

