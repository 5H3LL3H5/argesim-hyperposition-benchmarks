# Blind Algorithm Specification: II_11
Source Chapter: book/canonical/band2/ch21_pde_lbm_solver.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Ein Zeitschritt eines D2Q9-BGK-Solvers mit Push-Streaming und Randbehandlung]
\label{alg:II_11_d2q9_step}
\begin{lstlisting}[language=C++, basicstyle=\ttfamily\small]
// Layout SoA oder AoS; f[idx(x, y, k)] und f_next[...] getrennt (Double-Buffering)
// Konstanten: kCx[9], kCy[9], kOpp[9], kW[9]

for (int y = 0; y < N; ++y) {
  for (int x = 0; x < N; ++x) {
    // 1. Makroskopische Momente aus f(x, y, :)
    double rho = 0.0, ux = 0.0, uy = 0.0;
    for (int k = 0; k < 9; ++k) {
      const double fk = f[idx(x, y, k)];
      rho += fk;
      ux  += fk * kCx[k];
      uy  += fk * kCy[k];
    }
    const double inv_rho = 1.0 / rho;
    ux *= inv_rho;
    uy *= inv_rho;
    const double u2 = ux * ux + uy * uy;

    // 2. BGK-Kollision und Push-Streaming ins Innere
    for (int k = 0; k < 9; ++k) {
      const double cu   = kCx[k] * ux + kCy[k] * uy;
      const double feq  = kW[k] * rho * (1.0 + 3.0*cu + 4.5*cu*cu - 1.5*u2);
      const double fpost = f[idx(x, y, k)] + omega * (feq - f[idx(x, y, k)]);
      const int nx = x + kCx[k];
      const int ny = y + kCy[k];
      if (nx >= 0 && nx < N && ny >= 0 && ny < N) {
        f_next[idx(nx, ny, k)] = fpost;
      } else {
        // Halbweg-Bounce-Back + Ladd fuer Deckel (ny == N)
        const double lid_corr = (ny == N) ? 6.0 * kW[k] * rho * kCx[k] * u_lid : 0.0;
        f_next[idx(x, y, kOpp[k])] = fpost - lid_corr;
      }
    }
  }
}
std::swap(f, f_next);
\end{lstlisting}
\end{algorithmus}
```

