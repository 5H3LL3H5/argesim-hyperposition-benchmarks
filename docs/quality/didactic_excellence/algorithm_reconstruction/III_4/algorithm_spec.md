# Blind Algorithm Specification: III_4
Source Chapter: book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Konservative 2D-TVD-Linienmethode f\"ur C19R]
\label{alg:III_4_tvd_c19r}
\begin{enumerate}
  \item \textbf{Gitteraufbau}: W\"ahle \emph{fixed centers} mit ungeraden Gitterzahlen $(N_x, N_y)$ so, dass $(0, 0)$ und $(5, 0)$ exakt auf Zellzentren liegen.
  \item \textbf{Quellbelegung}: Weise die Injektionsrate $\dot{m}/(\eta b \dx \dy)$ der Quellzelle (oder dem glatten $(1/4, 1/2, 1/4)$-Querprofil) zu.
  \item \textbf{TVD-Advektionsfl\"usse}: Berechne f\"ur jede Innenkante $i + 1/2$ den Verh\"altnisindikator $r_i = (c_i - c_{i-1}) / (c_{i+1} - c_i + \varepsilon)$ und den begrenzten Kantenwert $c_{i+1/2} = c_i + \frac{1}{2}\psi(r_i)(c_{i+1} - c_i)$ mit $\psi(r) = \max(0, \min(1, r))$ (Minmod).
  \item \textbf{Dispersionsfl\"usse}: Bilde zentrale 2.-Ordnungs-Fl\"usse $D_x (c_{i+1} - c_i)/\dx$ und $D_y (c_{j+1} - c_j)/\dy$.
  \item \textbf{Zeitintegration}: Bestimme $h \le h_{\max}$ nach \glref{eq:III_4_positivity} f\"ur explizites SSP-RK3 / Euler oder \"ubergebe das halbdiskrete System an BDF/Radau.
\end{enumerate}
\end{algorithmus}
```

