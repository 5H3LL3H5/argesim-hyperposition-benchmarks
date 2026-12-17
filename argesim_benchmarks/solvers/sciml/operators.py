"""Pure-PyTorch Neural Operator family + optional neuralop 2.0.0 wrappers."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import math
from collections.abc import Callable, Hashable, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

import numpy as np

TORCH_AVAILABLE = importlib.util.find_spec("torch") is not None
NEURALOP_AVAILABLE = (
    TORCH_AVAILABLE and importlib.util.find_spec("neuralop") is not None
)

if TORCH_AVAILABLE:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
else:  # pragma: no cover - minimal numpy-only CI fallback
    torch = None  # type: ignore[assignment]
    nn = None  # type: ignore[assignment]
    F = None  # type: ignore[assignment]


def _require_torch() -> None:
    if not TORCH_AVAILABLE:
        raise RuntimeError(
            "PyTorch is required for SciML Neural Operators; "
            "run with the SciML Python environment (ops-venv312)"
        )


def count_parameters(model: Any) -> int:
    """Count real scalar parameters (complex parameters count as 2)."""
    _require_torch()
    total = 0
    for p in model.parameters():
        total += p.numel() * (2 if p.is_complex() else 1)
    return int(total)


def estimate_forward_flops(
    model: Any, input_shape: tuple[int, ...]
) -> float:
    """Estimate multiply-add FLOPs of one forward pass analytically."""
    _require_torch()
    # Conservative analytical estimate based on parameter count and spatial points.
    spatial = 1
    for dim in input_shape[2:]:
        spatial *= max(1, int(dim))
    return float(2 * count_parameters(model) * max(1, spatial // 2))


if TORCH_AVAILABLE:

    def _complex_mul1d(
        x_ft: torch.Tensor, weights_ri: torch.Tensor
    ) -> torch.Tensor:
        w = torch.view_as_complex(weights_ri.contiguous())
        return torch.einsum("bim,iom->bom", x_ft, w)

    def _complex_mul2d(
        x_ft: torch.Tensor, weights_ri: torch.Tensor
    ) -> torch.Tensor:
        w = torch.view_as_complex(weights_ri.contiguous())
        return torch.einsum("bixy,ioxy->boxy", x_ft, w)

    class SpectralConv1d(nn.Module):
        def __init__(self, in_channels: int, out_channels: int, modes: int) -> None:
            super().__init__()
            self.in_channels = int(in_channels)
            self.out_channels = int(out_channels)
            self.modes = int(modes)
            scale = 1.0 / max(1.0, math.sqrt(in_channels * out_channels))
            self.weights = nn.Parameter(
                scale
                * torch.randn(self.in_channels, self.out_channels, self.modes, 2)
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            n = x.shape[-1]
            x_ft = torch.fft.rfft(x, dim=-1, norm="ortho")
            m = min(self.modes, x_ft.shape[-1])
            out_ft = torch.zeros(
                x.shape[0],
                self.out_channels,
                x_ft.shape[-1],
                dtype=torch.cfloat,
                device=x.device,
            )
            out_ft[:, :, :m] = _complex_mul1d(x_ft[:, :, :m], self.weights[:, :, :m])
            return torch.fft.irfft(out_ft, n=n, dim=-1, norm="ortho")

    class SpectralConv2d(nn.Module):
        def __init__(
            self,
            in_channels: int,
            out_channels: int,
            modes1: int,
            modes2: int,
        ) -> None:
            super().__init__()
            self.in_channels = int(in_channels)
            self.out_channels = int(out_channels)
            self.modes1 = int(modes1)
            self.modes2 = int(modes2)
            scale = 1.0 / max(1.0, math.sqrt(in_channels * out_channels))
            self.weights1 = nn.Parameter(
                scale
                * torch.randn(
                    self.in_channels, self.out_channels, self.modes1, self.modes2, 2
                )
            )
            self.weights2 = nn.Parameter(
                scale
                * torch.randn(
                    self.in_channels, self.out_channels, self.modes1, self.modes2, 2
                )
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h, w = x.shape[-2], x.shape[-1]
            x_ft = torch.fft.rfft2(x, dim=(-2, -1), norm="ortho")
            m1 = min(self.modes1, h // 2 if h > 2 else h)
            m2 = min(self.modes2, x_ft.shape[-1])
            out_ft = torch.zeros(
                x.shape[0],
                self.out_channels,
                x_ft.shape[-2],
                x_ft.shape[-1],
                dtype=torch.cfloat,
                device=x.device,
            )
            if m1 > 0 and m2 > 0:
                out_ft[:, :, :m1, :m2] = _complex_mul2d(
                    x_ft[:, :, :m1, :m2], self.weights1[:, :, :m1, :m2]
                )
                out_ft[:, :, -m1:, :m2] = _complex_mul2d(
                    x_ft[:, :, -m1:, :m2], self.weights2[:, :, :m1, :m2]
                )
            return torch.fft.irfft2(out_ft, s=(h, w), dim=(-2, -1), norm="ortho")

    class TuckerSpectralConv2d(nn.Module):
        """Tucker-factorized 2D Fourier integral kernel."""

        def __init__(
            self,
            in_channels: int,
            out_channels: int,
            modes1: int,
            modes2: int,
            rank_ratio: float = 0.4,
        ) -> None:
            super().__init__()
            self.in_channels = int(in_channels)
            self.out_channels = int(out_channels)
            self.modes1 = int(modes1)
            self.modes2 = int(modes2)
            r_in = max(2, int(round(rank_ratio * self.in_channels)))
            r_out = max(2, int(round(rank_ratio * self.out_channels)))
            r_m1 = max(2, int(round(rank_ratio * self.modes1)))
            r_m2 = max(2, int(round(rank_ratio * self.modes2)))
            scale = 1.0 / max(1.0, math.sqrt(r_in * r_out))
            self.core1 = nn.Parameter(scale * torch.randn(r_in, r_out, r_m1, r_m2, 2))
            self.core2 = nn.Parameter(scale * torch.randn(r_in, r_out, r_m1, r_m2, 2))
            self.u_in = nn.Parameter(torch.randn(self.in_channels, r_in) / math.sqrt(self.in_channels))
            self.u_out = nn.Parameter(torch.randn(self.out_channels, r_out) / math.sqrt(self.out_channels))
            self.u_m1 = nn.Parameter(torch.randn(self.modes1, r_m1) / math.sqrt(self.modes1))
            self.u_m2 = nn.Parameter(torch.randn(self.modes2, r_m2) / math.sqrt(self.modes2))

        def _reconstruct_weight(
            self, core: torch.Tensor, m1: int, m2: int
        ) -> torch.Tensor:
            w_c = torch.view_as_complex(core.contiguous())
            u_in = self.u_in.to(torch.cfloat)
            u_out = self.u_out.to(torch.cfloat)
            u_m1 = self.u_m1[:m1].to(torch.cfloat)
            u_m2 = self.u_m2[:m2].to(torch.cfloat)
            return torch.einsum(
                "abcd,ia,ob,xc,yd->ioxy", w_c, u_in, u_out, u_m1, u_m2
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h, w = x.shape[-2], x.shape[-1]
            x_ft = torch.fft.rfft2(x, dim=(-2, -1), norm="ortho")
            m1 = min(self.modes1, h // 2 if h > 2 else h)
            m2 = min(self.modes2, x_ft.shape[-1])
            out_ft = torch.zeros(
                x.shape[0],
                self.out_channels,
                x_ft.shape[-2],
                x_ft.shape[-1],
                dtype=torch.cfloat,
                device=x.device,
            )
            if m1 > 0 and m2 > 0:
                w1 = self._reconstruct_weight(self.core1, m1, m2)
                w2 = self._reconstruct_weight(self.core2, m1, m2)
                out_ft[:, :, :m1, :m2] = torch.einsum(
                    "bixy,ioxy->boxy", x_ft[:, :, :m1, :m2], w1
                )
                out_ft[:, :, -m1:, :m2] = torch.einsum(
                    "bixy,ioxy->boxy", x_ft[:, :, -m1:, :m2], w2
                )
            return torch.fft.irfft2(out_ft, s=(h, w), dim=(-2, -1), norm="ortho")

    class _FNOBlock2d(nn.Module):
        def __init__(
            self,
            width: int,
            spectral_layer: nn.Module,
            use_mlp: bool = True,
        ) -> None:
            super().__init__()
            self.spectral = spectral_layer
            self.skip = nn.Conv2d(width, width, kernel_size=1)
            self.mlp = (
                nn.Sequential(
                    nn.Conv2d(width, width, kernel_size=1),
                    nn.GELU(),
                    nn.Conv2d(width, width, kernel_size=1),
                )
                if use_mlp
                else nn.Identity()
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            y = self.spectral(x) + self.skip(x)
            return F.gelu(self.mlp(y) + y)

    class FNO1d(nn.Module):
        """1D Fourier Neural Operator."""

        def __init__(
            self,
            in_channels: int = 1,
            out_channels: int = 1,
            hidden_channels: int = 16,
            modes: int = 12,
            n_layers: int = 3,
        ) -> None:
            super().__init__()
            self.lift = nn.Conv1d(in_channels, hidden_channels, kernel_size=1)
            self.spectral = nn.ModuleList(
                [
                    SpectralConv1d(hidden_channels, hidden_channels, modes)
                    for _ in range(n_layers)
                ]
            )
            self.skips = nn.ModuleList(
                [
                    nn.Conv1d(hidden_channels, hidden_channels, kernel_size=1)
                    for _ in range(n_layers)
                ]
            )
            self.proj = nn.Sequential(
                nn.Conv1d(hidden_channels, hidden_channels * 2, kernel_size=1),
                nn.GELU(),
                nn.Conv1d(hidden_channels * 2, out_channels, kernel_size=1),
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h = self.lift(x)
            for spec, skip in zip(self.spectral, self.skips):
                h = F.gelu(spec(h) + skip(h))
            return self.proj(h)

    class FNO2d(nn.Module):
        """2D Fourier Neural Operator."""

        def __init__(
            self,
            in_channels: int = 2,
            out_channels: int = 2,
            hidden_channels: int = 16,
            modes: tuple[int, int] = (8, 8),
            n_layers: int = 3,
        ) -> None:
            super().__init__()
            self.lift = nn.Conv2d(in_channels, hidden_channels, kernel_size=1)
            self.blocks = nn.ModuleList(
                [
                    _FNOBlock2d(
                        hidden_channels,
                        SpectralConv2d(
                            hidden_channels, hidden_channels, modes[0], modes[1]
                        ),
                    )
                    for _ in range(n_layers)
                ]
            )
            self.proj = nn.Sequential(
                nn.Conv2d(hidden_channels, hidden_channels * 2, kernel_size=1),
                nn.GELU(),
                nn.Conv2d(hidden_channels * 2, out_channels, kernel_size=1),
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h = self.lift(x)
            for blk in self.blocks:
                h = blk(h)
            return self.proj(h)

    class TFNO2d(nn.Module):
        """Tucker-factorized Tensorized Fourier Neural Operator."""

        def __init__(
            self,
            in_channels: int = 2,
            out_channels: int = 2,
            hidden_channels: int = 16,
            modes: tuple[int, int] = (8, 8),
            n_layers: int = 3,
            rank_ratio: float = 0.4,
        ) -> None:
            super().__init__()
            self.lift = nn.Conv2d(in_channels, hidden_channels, kernel_size=1)
            self.blocks = nn.ModuleList(
                [
                    _FNOBlock2d(
                        hidden_channels,
                        TuckerSpectralConv2d(
                            hidden_channels,
                            hidden_channels,
                            modes[0],
                            modes[1],
                            rank_ratio=rank_ratio,
                        ),
                    )
                    for _ in range(n_layers)
                ]
            )
            self.proj = nn.Sequential(
                nn.Conv2d(hidden_channels, hidden_channels * 2, kernel_size=1),
                nn.GELU(),
                nn.Conv2d(hidden_channels * 2, out_channels, kernel_size=1),
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h = self.lift(x)
            for blk in self.blocks:
                h = blk(h)
            return self.proj(h)

    class SphericalHarmonicConv2d(nn.Module):
        """Pure-PyTorch prototype separated Legendre-Fourier spectral convolution.

        Prototype approximation notes:
        - Uses m-independent ordinary Legendre polynomials P_ell(cos(theta)) rather than
          associated Legendre polynomials P_ell^m(cos(theta)).
        - Uses an equispaced interior-node composite trapezoidal rule on theta_j = j*pi/(H+1)
          with zero endpoint weights (sin(0) = sin(pi) = 0), yielding e.g.
          2*pi*sum(w) = 12.150207593466057 != 4*pi at H=4 (NOT Gauss-Legendre or Clenshaw-Curtis).
        - Because basis rows are not mutually orthogonal under this quadrature and lack P_ell^m
          coupling, the layer is not exact SHT and is NOT rotationally equivariant on S^2; in
          multi-layer blocks, pointwise activations also re-excite higher modes so anti-aliasing
          is not unconditionally guaranteed.
        """

        def __init__(
            self,
            in_channels: int,
            out_channels: int,
            l_max: int = 8,
            m_max: int = 8,
        ) -> None:
            super().__init__()
            self.in_channels = int(in_channels)
            self.out_channels = int(out_channels)
            self.l_max = int(l_max)
            self.m_max = int(m_max)
            scale = 1.0 / max(1.0, math.sqrt(in_channels * out_channels))
            self.weights = nn.Parameter(
                scale
                * torch.randn(self.in_channels, self.out_channels, self.l_max, self.m_max, 2)
            )
            self._basis_cache: dict[tuple[int, int, str], tuple[torch.Tensor, torch.Tensor]] = {}

        def _legendre_basis(
            self, n_lat: int, l_eff: int, device: torch.device
        ) -> tuple[torch.Tensor, torch.Tensor]:
            key = (n_lat, l_eff, str(device))
            if key in self._basis_cache:
                return self._basis_cache[key]
            # Equispaced interior-node composite trapezoidal rule on theta_j = j*pi/(n_lat + 1)
            # with zero endpoint weights (sin(0) = sin(pi) = 0), NOT Gauss-Legendre or Chebyshev
            # Clenshaw-Curtis quadrature (at n_lat=4: 2*pi*sum(w) = 12.150207593466057 != 4*pi).
            theta = np.linspace(0.0, np.pi, n_lat + 2)[1:-1]
            cos_t = np.cos(theta)
            sin_t = np.sin(theta)
            d_theta = np.pi / (n_lat + 1)
            w_quad = sin_t * d_theta
            polys = np.zeros((l_eff, n_lat), dtype=np.float64)
            polys[0] = 1.0
            if l_eff > 1:
                polys[1] = cos_t
            for ell in range(1, l_eff - 1):
                polys[ell + 1] = (
                    (2 * ell + 1) * cos_t * polys[ell] - ell * polys[ell - 1]
                ) / (ell + 1)
            # Normalize each row in weighted L2; rows are generally not mutually orthogonal
            norms = np.sqrt(np.maximum(np.sum((polys**2) * w_quad[None, :], axis=1), 1e-12))
            polys_norm = polys / norms[:, None]
            fwd = torch.tensor(polys_norm * w_quad[None, :], dtype=torch.float32, device=device)
            inv = torch.tensor(polys_norm.T, dtype=torch.float32, device=device)
            self._basis_cache[key] = (fwd, inv)
            return fwd, inv

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            n_lat, n_lon = x.shape[-2], x.shape[-1]
            l_eff = min(self.l_max, n_lat)
            x_lon = torch.fft.rfft(x, dim=-1, norm="ortho")
            m_eff = min(self.m_max, x_lon.shape[-1])
            fwd_lat, inv_lat = self._legendre_basis(n_lat, l_eff, x.device)
            # Project latitude into Legendre modes -> (B, C_in, L, M_lon)
            coeffs = torch.einsum("lh,bchm->bclm", fwd_lat.to(torch.cfloat), x_lon)
            out_coeffs = torch.zeros(
                coeffs.shape[0],
                self.out_channels,
                coeffs.shape[2],
                coeffs.shape[3],
                dtype=coeffs.dtype,
                device=coeffs.device,
            )
            w_c = torch.view_as_complex(self.weights[:, :, :l_eff, :m_eff].contiguous())
            out_coeffs[:, :, :l_eff, :m_eff] = torch.einsum(
                "bilm,iolm->bolm", coeffs[:, :, :l_eff, :m_eff], w_c
            )
            # Inverse Legendre + inverse longitude FFT
            y_lon = torch.einsum("hl,bolm->bohm", inv_lat.to(torch.cfloat), out_coeffs)
            return torch.fft.irfft(y_lon, n=n_lon, dim=-1, norm="ortho")

    class SFNO2d(nn.Module):
        """Pure-PyTorch prototype Spherical-like Neural Operator using SphericalHarmonicConv2d.

        Uses separated ordinary Legendre projection on the interior-node composite trapezoidal
        rule with zero endpoint weights; neither exact S^2 rotational equivariance nor
        unconditional anti-aliasing across pointwise GELU activations holds.
        """

        def __init__(
            self,
            in_channels: int = 2,
            out_channels: int = 2,
            hidden_channels: int = 16,
            modes: tuple[int, int] = (8, 8),
            n_layers: int = 3,
        ) -> None:
            super().__init__()
            self.lift = nn.Conv2d(in_channels, hidden_channels, kernel_size=1)
            self.blocks = nn.ModuleList(
                [
                    _FNOBlock2d(
                        hidden_channels,
                        SphericalHarmonicConv2d(
                            hidden_channels, hidden_channels, modes[0], modes[1]
                        ),
                    )
                    for _ in range(n_layers)
                ]
            )
            self.proj = nn.Sequential(
                nn.Conv2d(hidden_channels, hidden_channels * 2, kernel_size=1),
                nn.GELU(),
                nn.Conv2d(hidden_channels * 2, out_channels, kernel_size=1),
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h = self.lift(x)
            for blk in self.blocks:
                h = blk(h)
            return self.proj(h)

    class UNO2d(nn.Module):
        """U-shaped multi-scale Neural Operator with spectral bottleneck."""

        def __init__(
            self,
            in_channels: int = 2,
            out_channels: int = 2,
            hidden_channels: int = 16,
            modes: tuple[int, int] = (8, 8),
        ) -> None:
            super().__init__()
            c1 = int(hidden_channels)
            c2 = int(hidden_channels) * 2
            m1, m2 = modes
            self.lift = nn.Conv2d(in_channels, c1, kernel_size=1)
            self.enc1 = _FNOBlock2d(c1, SpectralConv2d(c1, c1, m1, m2), use_mlp=False)
            self.down_proj = nn.Conv2d(c1, c2, kernel_size=1)
            self.bottleneck = _FNOBlock2d(
                c2,
                SpectralConv2d(c2, c2, max(2, m1 // 2), max(2, m2 // 2)),
                use_mlp=True,
            )
            self.up_proj = nn.Conv2d(c2 + c1, c1, kernel_size=1)
            self.dec1 = _FNOBlock2d(c1, SpectralConv2d(c1, c1, m1, m2), use_mlp=False)
            self.proj = nn.Sequential(
                nn.Conv2d(c1, c1 * 2, kernel_size=1),
                nn.GELU(),
                nn.Conv2d(c1 * 2, out_channels, kernel_size=1),
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h0 = self.lift(x)
            h_enc = self.enc1(h0)
            coarse_h = max(4, h_enc.shape[-2] // 2)
            coarse_w = max(4, h_enc.shape[-1] // 2)
            h_down = F.interpolate(
                h_enc, size=(coarse_h, coarse_w), mode="bilinear", align_corners=False
            )
            h_bot = self.bottleneck(self.down_proj(h_down))
            h_up = F.interpolate(
                h_bot,
                size=(h_enc.shape[-2], h_enc.shape[-1]),
                mode="bilinear",
                align_corners=False,
            )
            h_dec = self.dec1(self.up_proj(torch.cat((h_up, h_enc), dim=1)))
            return self.proj(h_dec)

    class UQNO2d(nn.Module):
        """Uncertainty-Quantifying Neural Operator predicting mean + scale."""

        def __init__(
            self,
            in_channels: int = 2,
            out_channels: int = 2,
            hidden_channels: int = 16,
            modes: tuple[int, int] = (8, 8),
            n_layers: int = 3,
        ) -> None:
            super().__init__()
            self.backbone = FNO2d(
                in_channels=in_channels,
                out_channels=hidden_channels,
                hidden_channels=hidden_channels,
                modes=modes,
                n_layers=n_layers,
            )
            self.mean_head = nn.Conv2d(hidden_channels, out_channels, kernel_size=1)
            self.scale_head = nn.Conv2d(hidden_channels, out_channels, kernel_size=1)

        def forward_with_uncertainty(
            self, x: torch.Tensor
        ) -> tuple[torch.Tensor, torch.Tensor]:
            feats = F.gelu(self.backbone(x))
            mean = self.mean_head(feats)
            scale = F.softplus(self.scale_head(feats)) + 1e-4
            return mean, scale

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            mean, _ = self.forward_with_uncertainty(x)
            return mean

    @dataclass
    class ConformalUQCalibrator:
        """Split-conformal calibration over exchangeable calibration objects.

        ``fit`` counts one object per first-axis entry. In ``sample_max`` mode
        that entry can already hold a complete trajectory, including a time axis.
        ``fit_trajectories`` groups first-axis rows explicitly, then calibrates
        simultaneous coverage over all supplied observations in a trajectory.
        Group IDs describe membership. The caller must establish exchangeability
        of whole objects and match the observation rule at calibration and test.
        """

        alpha: float = 0.1
        mode: str = "sample_max"
        quantile: float | np.ndarray = 1.0
        n_cal: int = 0
        calibration_metadata: dict[str, str | int | None] = field(
            default_factory=dict, init=False, repr=False
        )
        _fit_shape: tuple[int, ...] | None = field(default=None, init=False, repr=False)
        _fit_mode: str | None = field(default=None, init=False, repr=False)
        _unbounded: bool = field(default=False, init=False, repr=False)

        def fit(
            self,
            preds_mean: torch.Tensor | np.ndarray,
            preds_scale: torch.Tensor | np.ndarray,
            targets: torch.Tensor | np.ndarray,
            *,
            allow_insufficient: bool = False,
        ) -> float:
            """Calibrate with one exchangeable object per first-axis entry.

            ``sample_max`` covers the entries of one sample simultaneously.
            ``pixel_wise`` calibrates separate pointwise bands on a fixed shape.
            """
            return self._fit(
                preds_mean, preds_scale, targets, allow_insufficient=allow_insufficient
            )

        def fit_trajectories(
            self,
            preds_mean: torch.Tensor | np.ndarray,
            preds_scale: torch.Tensor | np.ndarray,
            targets: torch.Tensor | np.ndarray,
            *,
            trajectory_ids: Sequence[Hashable] | np.ndarray | torch.Tensor,
            allow_insufficient: bool = False,
        ) -> float:
            """Calibrate one maximum score per trajectory, using ``sample_max``.

            Supply one ID per first-axis row. Equal IDs can be interleaved or
            occur in unequal numbers. IDs are nonempty strings, finite real
            numbers other than booleans, or tuples of valid IDs. An array or
            tensor of IDs must be one-dimensional. Time axes retained within
            a row are included in its maximum.
            """
            if self.mode != "sample_max":
                raise ValueError("trajectory calibration requires mode='sample_max'")
            if trajectory_ids is None:
                raise ValueError("trajectory_ids must provide one valid ID per calibration row")
            return self._fit(
                preds_mean, preds_scale, targets,
                trajectory_ids=trajectory_ids, allow_insufficient=allow_insufficient,
            )

        @staticmethod
        def _valid_trajectory_id(key: object) -> bool:
            if isinstance(key, tuple):
                return bool(key) and all(ConformalUQCalibrator._valid_trajectory_id(item) for item in key)
            if isinstance(key, str):
                return bool(key.strip())
            if isinstance(key, (bool, np.bool_)):
                return False
            if isinstance(key, (int, np.integer)):
                return True
            return isinstance(key, (float, np.floating)) and bool(np.isfinite(key))

        @staticmethod
        def _trajectory_indices(
            ids: Sequence[Hashable] | np.ndarray | torch.Tensor, raw_count: int,
        ) -> tuple[np.ndarray, int]:
            if torch.is_tensor(ids) or isinstance(ids, np.ndarray):
                if ids.ndim != 1:
                    raise ValueError("trajectory_ids must be one-dimensional")
                ids = ids.tolist()
            if not isinstance(ids, Sequence) or isinstance(ids, (str, bytes)) or len(ids) != raw_count:
                raise ValueError("trajectory_ids must provide one valid ID per calibration row")
            groups: dict[Hashable, int] = {}
            indices = np.empty(raw_count, dtype=np.intp)
            for i, key in enumerate(ids):
                if not ConformalUQCalibrator._valid_trajectory_id(key):
                    raise ValueError(f"invalid trajectory ID at calibration row {i}")
                indices[i] = groups.setdefault(key, len(groups))
            return indices, len(groups)

        def _fit(
            self,
            preds_mean: torch.Tensor | np.ndarray,
            preds_scale: torch.Tensor | np.ndarray,
            targets: torch.Tensor | np.ndarray,
            *,
            allow_insufficient: bool,
            trajectory_ids: Sequence[Hashable] | np.ndarray | torch.Tensor | None = None,
        ) -> float:
            if not (0.0 < self.alpha < 1.0):
                raise ValueError("alpha must lie in (0, 1)")
            if self.mode not in ("sample_max", "pixel_wise"):
                raise ValueError("mode must be 'sample_max' or 'pixel_wise'")
            mu, sig, y = (
                values.detach().cpu().numpy() if torch.is_tensor(values) else np.asarray(values)
                for values in (preds_mean, preds_scale, targets)
            )
            if mu.shape != y.shape or sig.shape != y.shape or y.ndim < 1:
                raise ValueError(
                    f"shape mismatch: mu={mu.shape}, sig={sig.shape}, y={y.shape}"
                )
            if y.size == 0:
                raise ValueError("calibration set and each sample must be non-empty")
            if not all(np.isfinite(values).all() for values in (mu, sig, y)):
                raise ValueError("calibration mean, scale and targets must be finite")

            raw_count = int(y.shape[0])
            group_indices = None
            unit = "sample"
            n = raw_count
            if trajectory_ids is not None:
                group_indices, n = self._trajectory_indices(trajectory_ids, raw_count)
                unit = "trajectory"
            # Use alpha's decimal spelling at rank boundaries. Binary subtraction
            # can erase a just-below-boundary alpha or add a spurious rank.
            alpha = Fraction(str(self.alpha))
            k = math.ceil((n + 1) * (1 - alpha))
            if k > n and not allow_insufficient:
                raise ValueError(
                    f"insufficient calibration units ({unit}): N_cal={n}, rank={k} "
                    f"for alpha={self.alpha}; set allow_insufficient=True for unbounded bands"
                )

            # Promote before subtraction so integer inputs cannot wrap.
            dtype = np.result_type(mu, sig, y, np.float64)
            with np.errstate(over="ignore", invalid="ignore"):
                scores = np.abs(y.astype(dtype) - mu.astype(dtype)) / np.maximum(
                    sig.astype(dtype), 1e-6
                )
            if not np.isfinite(scores).all():
                raise ValueError("calibration scores must be finite")

            if self.mode == "sample_max":
                scores = np.max(scores.reshape(raw_count, -1), axis=1)
                if group_indices is not None:
                    group_scores = np.full(n, -np.inf, dtype=scores.dtype)
                    np.maximum.at(group_scores, group_indices, scores)
                    scores = group_scores

            if k > n:
                quantile = result = float("inf")
            else:
                quantile = np.sort(scores, axis=0)[k - 1]
                if self.mode == "sample_max":
                    quantile = result = float(quantile)
                else:
                    result = float(np.mean(quantile))
                if not math.isfinite(result):
                    raise ValueError("calibration quantile must be finite")

            if unit == "trajectory":
                coverage_target = "simultaneous_trajectory"
                observation_rule = "all_supplied_entries_per_trajectory_id"
            elif self.mode == "sample_max":
                coverage_target = "simultaneous_sample"
                observation_rule = "all_supplied_entries_per_sample"
            else:
                coverage_target = "pointwise"
                observation_rule = "each_coordinate_across_samples"
            metadata = {
                "calibration_unit": unit,
                "coverage_target": coverage_target,
                "raw_sample_count": raw_count,
                "trajectory_count": n if group_indices is not None else None,
                "rank_unit_count": n,
                "rank": k,
                "observation_rule": observation_rule,
            }
            self.quantile = quantile
            self.n_cal = n
            self.calibration_metadata = metadata
            self._fit_shape = y.shape[1:]
            self._fit_mode = self.mode
            self._unbounded = k > n
            return result

        def intervals(
            self,
            preds_mean: torch.Tensor | np.ndarray,
            preds_scale: torch.Tensor | np.ndarray,
        ) -> tuple[np.ndarray, np.ndarray]:
            if self._fit_shape is None:
                raise ValueError("fit must succeed before intervals can be computed")
            mu = (
                preds_mean.detach().cpu().numpy()
                if torch.is_tensor(preds_mean)
                else np.asarray(preds_mean)
            )
            sig = (
                preds_scale.detach().cpu().numpy()
                if torch.is_tensor(preds_scale)
                else np.asarray(preds_scale)
            )
            if mu.shape != sig.shape or mu.ndim < 1:
                raise ValueError(f"shape mismatch: mean={mu.shape}, scale={sig.shape}")
            if self._fit_mode == "pixel_wise" and mu.shape[1:] != self._fit_shape:
                raise ValueError(
                    f"shape mismatch: expected sample shape {self._fit_shape}, "
                    f"received {mu.shape[1:]}"
                )
            if not np.isfinite(mu).all() or not np.isfinite(sig).all():
                raise ValueError("prediction mean and scale must be finite")
            dtype = np.result_type(mu, sig, self.quantile, np.float64)
            if self._unbounded:
                return np.full(mu.shape, -np.inf, dtype), np.full(mu.shape, np.inf, dtype)

            mean = mu.astype(dtype, copy=False)
            scale = np.maximum(sig.astype(dtype, copy=False), 1e-6)
            with np.errstate(over="ignore", invalid="ignore"):
                half_width = self.quantile * scale
                if not np.isfinite(half_width).all():
                    raise ValueError("prediction interval half-width is not finite")
                lower, upper = mean - half_width, mean + half_width
            if not np.isfinite(lower).all() or not np.isfinite(upper).all():
                raise ValueError("prediction interval endpoints are not finite")
            return lower, upper

    class RadiusGraphKernelLayer(nn.Module):
        """Pure-PyTorch radius-graph kernel integration bridging point clouds & grids."""

        def __init__(
            self,
            in_channels: int,
            out_channels: int,
            coord_dim: int = 2,
            radius: float = 0.35,
            hidden_dim: int = 32,
        ) -> None:
            super().__init__()
            self.radius = float(radius)
            self.in_channels = int(in_channels)
            self.out_channels = int(out_channels)
            self.edge_net = nn.Sequential(
                nn.Linear(2 * coord_dim + in_channels, hidden_dim),
                nn.GELU(),
                nn.Linear(hidden_dim, out_channels),
            )
            self.self_proj = nn.Linear(in_channels, out_channels)

        def forward(
            self,
            src_coords: torch.Tensor,
            src_features: torch.Tensor,
            tgt_coords: torch.Tensor,
            tgt_features: torch.Tensor | None = None,
        ) -> torch.Tensor:
            # src_coords: (B, Ns, D), src_features: (B, Ns, Cin), tgt_coords: (B, Nt, D)
            dist = torch.cdist(tgt_coords, src_coords)  # (B, Nt, Ns)
            weights = torch.clamp(1.0 - dist / max(1e-6, self.radius), min=0.0)
            # Fallback to nearest neighbor for isolated query points
            empty = weights.sum(dim=-1, keepdim=True) <= 1e-8
            if empty.any():
                nearest = dist.argmin(dim=-1, keepdim=True)
                one_hot = torch.zeros_like(weights).scatter_(-1, nearest, 1.0)
                weights = torch.where(empty, one_hot, weights)
            weights = weights / torch.clamp(weights.sum(dim=-1, keepdim=True), min=1e-8)

            rel = tgt_coords.unsqueeze(2) - src_coords.unsqueeze(1)  # (B, Nt, Ns, D)
            src_exp = src_coords.unsqueeze(1).expand(-1, tgt_coords.shape[1], -1, -1)
            feat_exp = src_features.unsqueeze(1).expand(-1, tgt_coords.shape[1], -1, -1)
            edge_in = torch.cat((src_exp, rel, feat_exp), dim=-1)
            msg = self.edge_net(edge_in)  # (B, Nt, Ns, Cout)
            agg = torch.einsum("btn,btnc->btc", weights, msg)
            if tgt_features is not None and tgt_features.shape[-1] == self.in_channels:
                agg = agg + self.self_proj(tgt_features)
            return agg

    class FNOGNO(nn.Module):
        """Graph-to-Grid-to-Graph / FNO-GNO operator on irregular point clouds."""

        def __init__(
            self,
            in_channels: int = 2,
            out_channels: int = 2,
            hidden_channels: int = 16,
            latent_grid_size: int = 12,
            modes: tuple[int, int] = (6, 6),
            radius: float = 0.35,
            coord_dim: int = 2,
        ) -> None:
            super().__init__()
            self.latent_grid_size = int(latent_grid_size)
            self.coord_dim = int(coord_dim)
            self.encoder = RadiusGraphKernelLayer(
                in_channels, hidden_channels, coord_dim=coord_dim, radius=radius
            )
            self.fno = FNO2d(
                in_channels=hidden_channels,
                out_channels=hidden_channels,
                hidden_channels=hidden_channels,
                modes=modes,
                n_layers=2,
            )
            self.decoder = RadiusGraphKernelLayer(
                hidden_channels, out_channels, coord_dim=coord_dim, radius=radius
            )
            g = torch.linspace(0.0, 1.0, self.latent_grid_size)
            gy, gx = torch.meshgrid(g, g, indexing="ij")
            grid_pts = torch.stack((gx.reshape(-1), gy.reshape(-1)), dim=-1)
            self.register_buffer("latent_coords", grid_pts.unsqueeze(0))

        def forward(
            self,
            src_coords: torch.Tensor,
            src_features: torch.Tensor,
            query_coords: torch.Tensor | None = None,
        ) -> torch.Tensor:
            b = src_coords.shape[0]
            grid_pts = self.latent_coords.expand(b, -1, -1)
            latent = self.encoder(src_coords, src_features, grid_pts)
            n = self.latent_grid_size
            latent_2d = latent.transpose(1, 2).reshape(b, -1, n, n)
            fno_out = self.fno(latent_2d)
            out_pts = src_coords if query_coords is None else query_coords
            fno_flat = fno_out.reshape(b, -1, n * n).transpose(1, 2)
            return self.decoder(grid_pts, fno_flat, out_pts)

    class GINO(nn.Module):
        """Geometry-Informed Neural Operator (point cloud + geometry -> latent FNO -> query)."""

        def __init__(
            self,
            in_channels: int = 2,
            out_channels: int = 2,
            hidden_channels: int = 16,
            latent_grid_size: int = 12,
            modes: tuple[int, int] = (6, 6),
            radius: float = 0.35,
            coord_dim: int = 2,
        ) -> None:
            super().__init__()
            self.latent_grid_size = int(latent_grid_size)
            self.encoder = RadiusGraphKernelLayer(
                in_channels + coord_dim,
                hidden_channels,
                coord_dim=coord_dim,
                radius=radius,
            )
            self.fno = FNO2d(
                in_channels=hidden_channels + 1,
                out_channels=hidden_channels,
                hidden_channels=hidden_channels,
                modes=modes,
                n_layers=2,
            )
            self.decoder = RadiusGraphKernelLayer(
                hidden_channels, out_channels, coord_dim=coord_dim, radius=radius
            )
            g = torch.linspace(0.0, 1.0, self.latent_grid_size)
            gy, gx = torch.meshgrid(g, g, indexing="ij")
            grid_pts = torch.stack((gx.reshape(-1), gy.reshape(-1)), dim=-1)
            self.register_buffer("latent_coords", grid_pts.unsqueeze(0))

        def forward(
            self,
            src_coords: torch.Tensor,
            src_features: torch.Tensor,
            query_coords: torch.Tensor | None = None,
        ) -> torch.Tensor:
            b = src_coords.shape[0]
            grid_pts = self.latent_coords.expand(b, -1, -1)
            geom_in = torch.cat((src_features, src_coords), dim=-1)
            latent = self.encoder(src_coords, geom_in, grid_pts)
            # Distance-to-boundary / geometry proxy channel on latent grid
            min_dist = torch.cdist(grid_pts, src_coords).min(dim=-1, keepdim=True).values
            n = self.latent_grid_size
            latent_2d = torch.cat((latent, min_dist), dim=-1).transpose(1, 2).reshape(b, -1, n, n)
            fno_out = self.fno(latent_2d)
            out_pts = src_coords if query_coords is None else query_coords
            fno_flat = fno_out.reshape(b, -1, n * n).transpose(1, 2)
            return self.decoder(grid_pts, fno_flat, out_pts)

    class LocalNO2d(nn.Module):
        """Local differential-stencil + global spectral integral Neural Operator."""

        def __init__(
            self,
            in_channels: int = 2,
            out_channels: int = 2,
            hidden_channels: int = 16,
            modes: tuple[int, int] = (8, 8),
            n_layers: int = 3,
        ) -> None:
            super().__init__()
            self.lift = nn.Conv2d(in_channels, hidden_channels, kernel_size=1)
            self.spectral = nn.ModuleList(
                [
                    SpectralConv2d(hidden_channels, hidden_channels, modes[0], modes[1])
                    for _ in range(n_layers)
                ]
            )
            self.local_stencils = nn.ModuleList(
                [
                    nn.Conv2d(
                        hidden_channels,
                        hidden_channels,
                        kernel_size=3,
                        padding=1,
                        padding_mode="replicate",
                    )
                    for _ in range(n_layers)
                ]
            )
            self.skips = nn.ModuleList(
                [
                    nn.Conv2d(hidden_channels, hidden_channels, kernel_size=1)
                    for _ in range(n_layers)
                ]
            )
            self.proj = nn.Sequential(
                nn.Conv2d(hidden_channels, hidden_channels * 2, kernel_size=1),
                nn.GELU(),
                nn.Conv2d(hidden_channels * 2, out_channels, kernel_size=1),
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h = self.lift(x)
            for spec, loc, skip in zip(self.spectral, self.local_stencils, self.skips):
                h = F.gelu(spec(h) + loc(h) + skip(h))
            return self.proj(h)

    class CoDANO2d(nn.Module):
        """Co-domain Attention Neural Operator across coupled physical variables."""

        def __init__(
            self,
            n_variables: int = 2,
            codim: int = 8,
            modes: tuple[int, int] = (8, 8),
            n_layers: int = 2,
            n_heads: int = 2,
        ) -> None:
            super().__init__()
            self.n_variables = int(n_variables)
            self.codim = int(codim)
            self.n_heads = int(n_heads)
            self.lift = nn.Conv2d(1, codim, kernel_size=1)
            self.var_embed = nn.Parameter(
                0.05 * torch.randn(1, n_variables, codim, 1, 1)
            )
            self.spectral = nn.ModuleList(
                [
                    SpectralConv2d(codim, codim, modes[0], modes[1])
                    for _ in range(n_layers)
                ]
            )
            self.attn = nn.ModuleList(
                [
                    nn.MultiheadAttention(
                        embed_dim=codim, num_heads=n_heads, batch_first=True
                    )
                    for _ in range(n_layers)
                ]
            )
            self.norms = nn.ModuleList(
                [nn.LayerNorm(codim) for _ in range(n_layers)]
            )
            self.proj = nn.Sequential(
                nn.Conv2d(codim, codim, kernel_size=1),
                nn.GELU(),
                nn.Conv2d(codim, 1, kernel_size=1),
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            b, v, h_dim, w_dim = x.shape
            if v != self.n_variables:
                raise ValueError(f"expected {self.n_variables} variables, got {v}")
            # Lift each physical field independently to codomain embedding
            flat = x.reshape(b * v, 1, h_dim, w_dim)
            tokens = self.lift(flat).reshape(b, v, self.codim, h_dim, w_dim)
            tokens = tokens + self.var_embed

            for spec, mha, norm in zip(self.spectral, self.attn, self.norms):
                # Co-domain attention across variables at each spatial location
                seq = tokens.permute(0, 3, 4, 1, 2).reshape(b * h_dim * w_dim, v, self.codim)
                attn_out, _ = mha(seq, seq, seq, need_weights=False)
                seq = norm(seq + attn_out)
                tokens_attn = seq.reshape(b, h_dim, w_dim, v, self.codim).permute(0, 3, 4, 1, 2)
                spec_in = tokens_attn.reshape(b * v, self.codim, h_dim, w_dim)
                tokens = F.gelu(spec(spec_in) + spec_in).reshape(b, v, self.codim, h_dim, w_dim)

            out = self.proj(tokens.reshape(b * v, self.codim, h_dim, w_dim))
            return out.reshape(b, v, h_dim, w_dim)

    class ModalPhysicsOperator(nn.Module):
        """Physics-structured modal propagator on Dirichlet sine modes (DST-I)."""

        def __init__(
            self,
            n_channels: int = 2,
            modes: tuple[tuple[int, int], ...] = (
                (1, 1),
                (2, 1),
                (1, 2),
                (2, 2),
                (3, 1),
                (1, 3),
            ),
            init_diffusivities: tuple[float, ...] = (0.03, 0.06),
            init_rate: float = 1.25,
            horizon: float = 0.4,
        ) -> None:
            super().__init__()
            self.n_channels = int(n_channels)
            self.modes = tuple(modes)
            self.horizon = float(horizon)
            if self.n_channels < 1 or len(init_diffusivities) != self.n_channels:
                raise ValueError("one diffusivity is required per positive channel count")
            if (not self.modes or len(set(self.modes)) != len(self.modes)
                    or any(len(mode) != 2 or any(isinstance(k, bool) or not isinstance(k, int) or k < 1 for k in mode)
                           for mode in self.modes)):
                raise ValueError("DST modes must be distinct pairs of positive integers")
            if (not math.isfinite(self.horizon) or self.horizon < 0.0
                    or not math.isfinite(init_rate) or init_rate < 0.0
                    or any(not math.isfinite(d) or d < 0.0 for d in init_diffusivities)):
                raise ValueError("horizon, rate, and diffusivities must be finite and nonnegative")
            self.diffusivities = nn.Parameter(
                torch.tensor(init_diffusivities, dtype=torch.float32)
            )
            self.coupling_rate = nn.Parameter(
                torch.tensor(float(init_rate), dtype=torch.float32)
            )
            self._basis_cache: dict[tuple[int, str], torch.Tensor] = {}

        def _basis(self, n: int, device: torch.device) -> torch.Tensor:
            key = (n, str(device))
            if key in self._basis_cache:
                return self._basis_cache[key]
            grid = np.linspace(0.0, 1.0, n)
            cols = []
            for kx, ky in self.modes:
                sx = np.sin(np.pi * kx * grid)
                sy = np.sin(np.pi * ky * grid)
                sx[[0, -1]] = 0.0
                sy[[0, -1]] = 0.0
                cols.append(np.outer(sx, sy).reshape(-1))
            b_mat = torch.tensor(np.stack(cols), dtype=torch.float32, device=device)
            self._basis_cache[key] = b_mat
            return b_mat

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            b, c, h, w = x.shape
            if h != w or c != self.n_channels:
                raise ValueError(f"expected square grid with {self.n_channels} channels")
            if h < 3 or any(max(mode) > h - 2 for mode in self.modes):
                raise ValueError("DST-I modes must satisfy 1 <= k <= grid_size - 2")
            if (not torch.isfinite(self.diffusivities).all()
                    or not torch.isfinite(self.coupling_rate).all()
                    or (self.diffusivities < 0).any() or self.coupling_rate < 0):
                raise ValueError("physical diffusivities and rate must remain finite and nonnegative")
            basis = self._basis(h, x.device)  # (K, H*W)
            scale = 4.0 / ((h - 1) ** 2)
            coeffs = torch.einsum("bcn,kn->bck", x.reshape(b, c, h * w), basis) * scale
            k_arr = torch.tensor(self.modes, dtype=torch.float32, device=x.device)
            lam = (math.pi**2) * (k_arr**2).sum(dim=1)  # (K,)
            # Parameters are physical values, including in archived state_dicts.
            # Invalid values are rejected instead of transforming all parameters
            # whenever just one crosses zero.
            diff = self.diffusivities
            rate = self.coupling_rate

            # Build (K, C, C) generator matrices and propagate via torch.matrix_exp
            k_len = len(self.modes)
            gen = torch.zeros((k_len, c, c), dtype=torch.float32, device=x.device)
            for idx in range(c):
                gen[:, idx, idx] = -diff[idx] * lam
                if c == 2:
                    gen[:, idx, idx] = gen[:, idx, idx] - rate
                    gen[:, idx, 1 - idx] = rate
            prop = torch.linalg.matrix_exp(self.horizon * gen)
            future_coeffs = torch.einsum("kij,bjk->bik", prop, coeffs)
            recon = torch.einsum("bck,kn->bcn", future_coeffs, basis)
            return recon.reshape(b, c, h, w)

    class HybridCorrectedSolver(nn.Module):
        """Physics base and learned residual with optional heuristic OOD fallback.

        The input score and finite-output check do not bound solution error.
        Invalid inputs are rejected. Without a fallback, a nonfinite model
        output raises an error. A finite output still needs an accuracy check.
        """

        def __init__(
            self,
            physics_op: nn.Module | Callable[[torch.Tensor], torch.Tensor],
            residual_op: nn.Module,
            *,
            residual_scale: float = 1.0,
            fallback_fn: Callable[[torch.Tensor], torch.Tensor] | None = None,
            ood_threshold: float = 0.25,
            hard_switch_threshold: float = 0.6,
        ) -> None:
            super().__init__()
            self.physics_op = physics_op
            self.residual_op = residual_op
            self.residual_scale = float(residual_scale)
            self.fallback_fn = fallback_fn
            self.ood_threshold = float(ood_threshold)
            self.hard_switch_threshold = float(hard_switch_threshold)
            if not math.isfinite(self.residual_scale):
                raise ValueError("residual_scale must be finite")
            if not (
                math.isfinite(self.ood_threshold)
                and math.isfinite(self.hard_switch_threshold)
                and 0.0 < self.ood_threshold < self.hard_switch_threshold
            ):
                raise ValueError("OOD thresholds must be finite and satisfy 0 < soft < hard")
            self.register_buffer("train_energy_mean", torch.tensor(1.0))
            self.register_buffer("train_hf_ratio", torch.tensor(0.05))
            self.calibrated = False

        def calibrate_ood_baseline(self, train_inputs: torch.Tensor) -> None:
            with torch.no_grad():
                if len(train_inputs) == 0 or not torch.isfinite(train_inputs).all():
                    raise ValueError("OOD calibration inputs must be nonempty and finite")
                # Double accumulation prevents ordinary finite float32 inputs
                # from overflowing merely when squared for the monitor.
                monitor_input = train_inputs.to(dtype=torch.float64)
                flat = monitor_input.reshape(len(train_inputs), -1)
                self.train_energy_mean.copy_(flat.square().mean().sqrt())
                spec = torch.fft.rfft2(monitor_input, dim=(-2, -1)).abs().square()
                half = max(1, spec.shape[-1] // 2)
                hf = spec[..., half:].sum() / torch.clamp(spec.sum(), min=1e-12)
                self.train_hf_ratio.copy_(hf)
                if (not torch.isfinite(self.train_energy_mean)
                        or not torch.isfinite(self.train_hf_ratio)):
                    self.calibrated = False
                    raise ValueError("OOD calibration statistics must be finite")
                self.calibrated = True

        def ood_score(self, x: torch.Tensor) -> torch.Tensor:
            if not self.calibrated:
                return torch.zeros(len(x), device=x.device)
            monitor_input = x.to(dtype=torch.float64)
            flat = monitor_input.reshape(len(x), -1)
            energy = flat.square().mean(dim=1).sqrt()
            e_shift = torch.abs(energy - self.train_energy_mean) / torch.clamp(
                self.train_energy_mean, min=1e-6
            )
            spec = torch.fft.rfft2(monitor_input, dim=(-2, -1)).abs().square()
            half = max(1, spec.shape[-1] // 2)
            hf = spec[..., half:].sum(dim=(-3, -2, -1)) / torch.clamp(
                spec.sum(dim=(-3, -2, -1)), min=1e-12
            )
            hf_shift = torch.abs(hf - self.train_hf_ratio)
            return e_shift + 4.0 * hf_shift

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            pred, _ = self.forward_with_diagnostics(x)
            return pred

        def forward_with_diagnostics(
            self, x: torch.Tensor
        ) -> tuple[torch.Tensor, dict[str, Any]]:
            if len(x) == 0 or not torch.isfinite(x).all():
                raise ValueError("hybrid inputs must be nonempty and finite")
            score = self.ood_score(x)
            if not self.calibrated:
                alpha_pre = torch.ones_like(score)
            else:
                alpha_pre = torch.where(
                    score > self.hard_switch_threshold,
                    torch.zeros_like(score),
                    torch.where(
                        score <= self.ood_threshold,
                        torch.ones_like(score),
                        torch.exp(
                            -(
                                (score - self.ood_threshold)
                                / max(1e-6, self.ood_threshold)
                            )
                            ** 2
                        ),
                    ),
                )

            valid_weight = torch.isfinite(score) & torch.isfinite(alpha_pre)
            alpha_pre = torch.where(valid_weight, alpha_pre, torch.zeros_like(alpha_pre))

            if self.fallback_fn is None:
                hybrid_raw = self.physics_op(x) + self.residual_scale * self.residual_op(x)
                if not valid_weight.all() or not torch.isfinite(hybrid_raw).all():
                    raise RuntimeError("invalid hybrid prediction or weight without fallback")
                return hybrid_raw, {
                    "ood_score": score.detach().cpu().tolist(),
                    "blend_alpha": [1.0] * len(x),
                    "fallback_triggered": False,
                    "fallback_evaluated_count": 0,
                }

            # A hard monitor decision bypasses both learned and physical base
            # calls. Only the configured fallback is evaluated for those rows.
            active = alpha_pre > 1e-6
            finite_hybrid = torch.zeros_like(active)
            output = None
            model_error = None
            if active.any():
                try:
                    hybrid_sub = self.physics_op(x[active]) + self.residual_scale * self.residual_op(x[active])
                    reduce_dims = tuple(range(1, hybrid_sub.ndim))
                    finite_hybrid[active] = torch.isfinite(hybrid_sub).all(dim=reduce_dims)
                    output = hybrid_sub.new_zeros((len(x),) + tuple(hybrid_sub.shape[1:]))
                    output[active] = hybrid_sub
                except (RuntimeError, ValueError) as exc:
                    model_error = str(exc)
                    finite_hybrid.zero_()
                    output = None
            alpha = torch.where(finite_hybrid, alpha_pre, torch.zeros_like(alpha_pre))
            need_fb = (~finite_hybrid) | (alpha < 0.999)
            if need_fb.any():
                fb_sub = self.fallback_fn(x[need_fb])
                if len(fb_sub) != int(need_fb.sum().item()) or not torch.isfinite(fb_sub).all():
                    raise RuntimeError("hybrid fallback returned invalid batch size or non-finite values")
                if output is None:
                    output = fb_sub.new_zeros((len(x),) + tuple(fb_sub.shape[1:]))
                if fb_sub.shape[1:] != output.shape[1:]:
                    raise ValueError("hybrid and fallback output shapes differ")
                alpha_sub = alpha[need_fb].to(dtype=fb_sub.dtype).reshape((-1,) + (1,) * (output.ndim - 1))
                hyb_sub = output[need_fb]
                hyb_safe = torch.where(torch.isfinite(hyb_sub), hyb_sub, fb_sub)
                blend_sub = alpha_sub * hyb_safe + (1.0 - alpha_sub) * fb_sub
                output[need_fb] = torch.where(alpha_sub <= 1e-6, fb_sub, blend_sub)
            assert output is not None
            return output, {
                "ood_score": score.detach().cpu().tolist(),
                "blend_alpha": alpha.detach().cpu().tolist(),
                "fallback_triggered": bool(need_fb.any().item()),
                "fallback_evaluated_count": int(need_fb.sum().item()),
                "hybrid_evaluated_count": int(active.sum().item()),
                "hybrid_model_error": model_error,
            }


def build_operator(family: str, **kwargs: Any) -> Any:
    """Factory constructing any supported pure-PyTorch operator family."""
    _require_torch()
    registry = {
        "FNO1d": FNO1d,
        "FNO2d": FNO2d,
        "TFNO2d": TFNO2d,
        "SFNO2d": SFNO2d,
        "UNO2d": UNO2d,
        "UQNO2d": UQNO2d,
        "FNOGNO": FNOGNO,
        "GINO": GINO,
        "LocalNO2d": LocalNO2d,
        "CoDANO2d": CoDANO2d,
        "ModalPhysicsOperator": ModalPhysicsOperator,
    }
    if family not in registry:
        raise ValueError(
            f"unknown operator family {family!r}; expected one of {sorted(registry)}"
        )
    return registry[family](**kwargs)


def build_neuralop_reference(
    family: str,
    *,
    in_channels: int = 2,
    out_channels: int = 2,
    hidden_channels: int = 8,
    modes: tuple[int, int] = (8, 8),
    n_layers: int = 2,
) -> Any | None:
    """Build optional ``neuralop 2.0.0`` model when available and supported."""
    if not NEURALOP_AVAILABLE:
        return None
    with contextlib.redirect_stdout(io.StringIO()):
        from neuralop.models import FNO, TFNO, UNO

        if family == "FNO":
            return FNO(
                n_modes=modes,
                in_channels=in_channels,
                out_channels=out_channels,
                hidden_channels=hidden_channels,
                n_layers=n_layers,
                positional_embedding=None,
            )
        if family == "TFNO":
            return TFNO(
                n_modes=modes,
                in_channels=in_channels,
                out_channels=out_channels,
                hidden_channels=hidden_channels,
                n_layers=n_layers,
                factorization="tucker",
                rank=0.4,
                positional_embedding=None,
            )
        if family == "UNO":
            return UNO(
                in_channels=in_channels,
                out_channels=out_channels,
                hidden_channels=max(2, hidden_channels // 2),
                n_layers=2,
                uno_out_channels=[
                    max(2, hidden_channels // 2),
                    max(2, hidden_channels // 2),
                ],
                uno_n_modes=[list(modes), list(modes)],
                uno_scalings=[[0.5, 0.5], [2, 2]],
                lifting_channels=hidden_channels,
                projection_channels=hidden_channels,
                positional_embedding=None,
                horizontal_skips_map={},
            )
    return None
