"""Controllers, disturbance observer, and closed-loop benchmark for ARGESIM C13."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ...models.c13_crane import (
    C13_INITIAL_STATE,
    C13Parameters,
    c13_nonlinear_rhs,
)
from .estimators import KalmanFilter, LuenbergerObserver, observability_diagnostics
from .mpc import (
    InfeasibleConstraintsError,
    MPCConstraints,
    MPCController,
    NeuralOperatorMPC,
    SurrogatePredictionError,
    _project_box_and_rate,
    discretize_zoh,
    dlqr,
)


def c13_linear_matrices(
    params: C13Parameters | None = None,
    *,
    include_actuator: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return continuous ``(A, B_control, B_disturbance)`` matching ``c13_linear_rhs``."""
    p = params or C13Parameters()
    a4 = np.array(
        [
            [0.0, 1.0, 0.0, 0.0],
            [0.0, -p.dc / p.mc, p.g * p.ml / p.mc, 0.0],
            [0.0, 0.0, 0.0, 1.0],
            [
                0.0,
                (p.dc / p.mc - p.dl / p.ml) / p.r,
                -p.g * (1.0 + p.ml / p.mc) / p.r,
                -(p.dl / p.ml),
            ],
        ],
        dtype=np.float64,
    )
    b_force = np.array([[0.0], [1.0 / p.mc], [0.0], [-1.0 / (p.r * p.mc)]], dtype=np.float64)
    b_dist4 = np.array([[0.0], [0.0], [0.0], [1.0 / (p.r * p.ml)]], dtype=np.float64)
    if not include_actuator:
        return a4, b_force, b_dist4

    a5 = np.zeros((5, 5), dtype=np.float64)
    a5[:4, :4] = a4
    a5[:4, 4] = b_force[:, 0]
    a5[4, 4] = -4.0
    b5 = np.array([[0.0], [0.0], [0.0], [0.0], [4.0]], dtype=np.float64)
    b_dist5 = np.vstack((b_dist4, [[0.0]]))
    return a5, b5, b_dist5


@dataclass(frozen=True)
class C13ClosedLoopMetrics:
    settling_time_s: float | None
    max_abs_sway_rad: float
    terminal_sway_rad: float
    steady_state_offset_m: float
    tracking_rmse_m: float
    max_abs_control_n: float
    max_abs_rate_n_per_step: float
    constraints_satisfied: bool
    fallback_count: int


@dataclass(frozen=True)
class C13ClosedLoopResult:
    name: str
    times: np.ndarray
    states: np.ndarray
    controls: np.ndarray
    load_position: np.ndarray
    references: np.ndarray
    disturbances: np.ndarray
    estimated_disturbances: np.ndarray
    metrics: C13ClosedLoopMetrics


class C13AntiSwayLQR:
    """Discrete LQR + Kalman/Luenberger anti-sway state-feedback controller for C13."""

    def __init__(
        self,
        params: C13Parameters | None = None,
        *,
        dt: float = 0.1,
        f_max: float = 160.0,
        du_max: float | None = None,
        measure_angle: bool = True,
    ) -> None:
        self.params = params or C13Parameters()
        self.dt = float(dt)
        self.f_max = float(f_max)
        self.du_max = float(du_max) if du_max is not None else math.inf

        a_c, b_c, _ = c13_linear_matrices(self.params, include_actuator=True)
        self.a_d, self.b_d = discretize_zoh(a_c, b_c, self.dt)
        q_lqr = np.diag([450.0, 25.0, 1200.0, 150.0, 0.01])
        r_lqr = np.array([[0.005]], dtype=np.float64)
        self.k_lqr, _, _ = dlqr(self.a_d, self.b_d, q_lqr, r_lqr)

        if measure_angle:
            self.c_obs = np.array(
                [[1.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0, 0.0]],
                dtype=np.float64,
            )
        else:
            self.c_obs = np.array([[1.0, 0.0, 0.0, 0.0, 0.0]], dtype=np.float64)
        self.observer = LuenbergerObserver.synthesize(
            self.a_d, self.b_d, self.c_obs, mode="discrete", q_weight=25.0, r_weight=0.1
        )
        # Current-estimator gain L_c = A^{-1} L_pred aligns innovation (y_k - C x_{k|k-1})
        # with measurement time k before predicting forward with the actual u_k.
        self._l_curr = np.linalg.solve(self.a_d, self.observer.gain)
        self._u_prev = 0.0

    def reset(self) -> None:
        self.observer.reset()
        self._u_prev = 0.0

    def step(self, y_meas: np.ndarray | float, x_target: float) -> tuple[float, np.ndarray]:
        y_vec = np.asarray(y_meas, dtype=np.float64).reshape(self.c_obs.shape[0])
        assert self.observer.x_hat is not None
        x_prior = self.observer.x_hat
        innovation = y_vec - self.c_obs @ x_prior
        x_hat = x_prior + self._l_curr @ innovation
        x_ref = np.array([float(x_target), 0.0, 0.0, 0.0, 0.0], dtype=np.float64)
        u_raw = float((-self.k_lqr @ (x_hat - x_ref))[0])
        u_clipped = max(-self.f_max, min(self.f_max, u_raw))
        if math.isfinite(self.du_max):
            u_clipped = max(
                self._u_prev - self.du_max, min(self._u_prev + self.du_max, u_clipped)
            )
        self.observer.x_hat = self.a_d @ x_hat + self.b_d[:, 0] * u_clipped
        self._u_prev = u_clipped
        return u_clipped, x_hat


class C13OffsetFreeMPC:
    """Constrained Offset-Free MPC with Kalman disturbance estimation for C13."""

    def __init__(
        self,
        params: C13Parameters | None = None,
        *,
        dt: float = 0.1,
        horizon: int = 25,
        f_max: float = 160.0,
        du_max: float = 40.0,
        measure_angle: bool = True,
        track_load: bool = False,
    ) -> None:
        self.params = params or C13Parameters()
        self.dt = float(dt)
        self.horizon = int(horizon)
        self.f_max = float(f_max)
        self.du_max = float(du_max)
        self.track_load = bool(track_load)

        a_c, b_c, bd_c = c13_linear_matrices(self.params, include_actuator=True)
        b_comb = np.hstack((b_c, bd_c))
        self.a_d, b_both = discretize_zoh(a_c, b_comb, self.dt)
        self.b_d = b_both[:, :1]
        self.b_dist = b_both[:, 1:2]

        if measure_angle:
            self.c_obs = np.array(
                [[1.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0, 0.0]],
                dtype=np.float64,
            )
        else:
            self.c_obs = np.array([[1.0, 0.0, 0.0, 0.0, 0.0]], dtype=np.float64)

        if track_load:
            self.c_track = np.array([[1.0, 0.0, self.params.r, 0.0, 0.0]], dtype=np.float64)
        else:
            self.c_track = np.array([[1.0, 0.0, 0.0, 0.0, 0.0]], dtype=np.float64)

        n = 5
        n_d = 1
        p_obs = self.c_obs.shape[0]
        a_aug = np.block([[self.a_d, self.b_dist], [np.zeros((n_d, n)), np.eye(n_d)]])
        b_aug = np.vstack((self.b_d, np.zeros((n_d, 1))))
        c_aug = np.hstack((self.c_obs, np.zeros((p_obs, n_d))))
        diag = observability_diagnostics(a_aug, c_aug)
        if not diag["is_observable"]:
            raise ValueError("C13 disturbance-augmented model is not observable")

        q_kf = np.diag([1e-4, 1e-3, 1e-4, 1e-3, 1e-4, 2500.0])
        r_kf = np.diag([1e-5] * p_obs)
        self.observer = KalmanFilter(a_aug, b_aug, c_aug, q_kf, r_kf)

        q_state = np.diag([120.0, 10.0, 800.0, 90.0, 0.005])
        q_out = np.array([[150.0]], dtype=np.float64)
        r_u = np.array([[0.01]], dtype=np.float64)
        r_du = np.array([[0.05]], dtype=np.float64)
        constraints = MPCConstraints(
            u_min=-self.f_max,
            u_max=self.f_max,
            du_min=-self.du_max,
            du_max=self.du_max,
        )
        self.mpc = MPCController(
            self.a_d,
            self.b_d,
            c_mat=self.c_track,
            horizon=self.horizon,
            q_state=q_state,
            q_output=q_out,
            r_u=r_u,
            r_du=r_du,
            constraints=constraints,
            max_qp_iters=40,
            qp_tol=1e-5,
        )
        self._u_prev = np.zeros(1, dtype=np.float64)

    def reset(self) -> None:
        self.observer.x.fill(0.0)
        self.observer.p = np.eye(6, dtype=np.float64)
        self.mpc.reset()
        self._u_prev.fill(0.0)

    def steady_state_targets(
        self, y_ref: float, d_hat: float
    ) -> tuple[np.ndarray, np.ndarray]:
        lhs = np.block(
            [
                [np.eye(5) - self.a_d, -self.b_d],
                [self.c_track, np.zeros((1, 1))],
            ]
        )
        rhs = np.concatenate((self.b_dist[:, 0] * d_hat, [float(y_ref)]))
        sol = np.linalg.solve(lhs, rhs)
        x_ss = sol[:5]
        u_ss = sol[5:]
        if (not np.isfinite(sol).all()
                or np.linalg.norm(lhs @ sol - rhs, ord=np.inf) > 1e-8 * max(1.0, float(np.linalg.norm(rhs, ord=np.inf)))
                or np.any(np.abs(u_ss) > self.f_max + 1e-10)):
            raise InfeasibleConstraintsError("requested C13 steady-state target is infeasible")
        return x_ss, u_ss

    def observe_only(
        self,
        y_meas: np.ndarray | float,
        u_applied_next: np.ndarray | float | None = None,
    ) -> tuple[np.ndarray, float]:
        """Advance observer using actually applied input and sync ``_u_prev``."""
        self.observer.predict(self._u_prev)
        x_aug, _ = self.observer.update(y_meas)
        if u_applied_next is not None:
            self._u_prev = np.asarray(u_applied_next, dtype=np.float64).reshape(1).copy()
        return x_aug[:5].copy(), float(x_aug[5])

    def step(
        self, y_meas: np.ndarray | float, y_ref: float
    ) -> tuple[float, np.ndarray, float]:
        self.observer.predict(self._u_prev)
        x_aug, _ = self.observer.update(y_meas)
        x_hat = x_aug[:5]
        d_hat = float(x_aug[5])
        x_ss, u_ss = self.steady_state_targets(y_ref, d_hat)
        sol = self.mpc.solve(
            x_hat,
            x_ref=x_ss,
            u_ref=u_ss,
            u_prev=self._u_prev,
            c_aff=self.b_dist[:, 0] * d_hat,
        )
        self._u_prev = sol.u0.copy()
        return float(sol.u0[0]), x_hat.copy(), d_hat


class C13StandardMPC:
    """Constrained nominal MPC (without disturbance augmentation) as comparison baseline."""

    def __init__(
        self,
        params: C13Parameters | None = None,
        *,
        dt: float = 0.1,
        horizon: int = 25,
        f_max: float = 160.0,
        du_max: float = 40.0,
        measure_angle: bool = True,
        track_load: bool = False,
    ) -> None:
        self.params = params or C13Parameters()
        self.dt = float(dt)
        self.f_max = float(f_max)
        self.du_max = float(du_max)
        a_c, b_c, _ = c13_linear_matrices(self.params, include_actuator=True)
        self.a_d, self.b_d = discretize_zoh(a_c, b_c, self.dt)
        self.c_obs = (
            np.array([[1.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0, 0.0]])
            if measure_angle
            else np.array([[1.0, 0.0, 0.0, 0.0, 0.0]])
        )
        self.c_track = (
            np.array([[1.0, 0.0, self.params.r, 0.0, 0.0]])
            if track_load
            else np.array([[1.0, 0.0, 0.0, 0.0, 0.0]])
        )
        q_kf = np.diag([1e-4, 1e-3, 1e-4, 1e-3, 1e-4])
        r_kf = np.diag([1e-5] * self.c_obs.shape[0])
        self.observer = KalmanFilter(self.a_d, self.b_d, self.c_obs, q_kf, r_kf)
        self.mpc = MPCController(
            self.a_d,
            self.b_d,
            c_mat=self.c_track,
            horizon=horizon,
            q_state=np.diag([120.0, 10.0, 800.0, 90.0, 0.005]),
            q_output=np.array([[150.0]]),
            r_u=np.array([[0.01]]),
            r_du=np.array([[0.05]]),
            constraints=MPCConstraints(
                u_min=-self.f_max,
                u_max=self.f_max,
                du_min=-self.du_max,
                du_max=self.du_max,
            ),
            max_qp_iters=40,
            qp_tol=1e-5,
        )
        self._u_prev = np.zeros(1, dtype=np.float64)

    def reset(self) -> None:
        self.observer.x.fill(0.0)
        self.observer.p = np.eye(5, dtype=np.float64)
        self.mpc.reset()
        self._u_prev.fill(0.0)

    def step(
        self, y_meas: np.ndarray | float, y_ref: float
    ) -> tuple[float, np.ndarray]:
        self.observer.predict(self._u_prev)
        x_hat, _ = self.observer.update(y_meas)
        x_ref = np.array([float(y_ref), 0.0, 0.0, 0.0, 0.0], dtype=np.float64)
        sol = self.mpc.solve(x_hat, x_ref=x_ref, u_prev=self._u_prev)
        self._u_prev = sol.u0.copy()
        return float(sol.u0[0]), x_hat.copy()


def build_c13_surrogate_mpc(
    params: C13Parameters | None = None,
    *,
    dt: float = 0.1,
    horizon: int = 12,
    f_max: float = 160.0,
    du_max: float = 40.0,
    payload_scale_mismatch: float = 1.0,
    residual_threshold: float = 0.15,
    with_fallback: bool = True,
) -> tuple[NeuralOperatorMPC, C13OffsetFreeMPC]:
    """Construct a surrogate-model MPC for C13 (optionally with physics mismatch/fallback)."""
    true_params = params or C13Parameters()
    surrogate_params = C13Parameters(
        mc=true_params.mc,
        ml=true_params.ml * payload_scale_mismatch,
        r=true_params.r,
        g=true_params.g,
        dc=true_params.dc,
        dcBrake=true_params.dcBrake,
        dl=true_params.dl,
    )
    a_c, b_c, _ = c13_linear_matrices(surrogate_params, include_actuator=True)
    a_s, b_s = discretize_zoh(a_c, b_c, dt)

    def rollout_fn(x0: np.ndarray, u_seq: np.ndarray) -> np.ndarray:
        traj = np.zeros((horizon, 5), dtype=np.float64)
        x = x0.copy()
        for k in range(horizon):
            x = a_s @ x + b_s @ u_seq[k]
            traj[k] = x
        return traj

    def batch_rollout_fn(x0: np.ndarray, u_batch: np.ndarray) -> np.ndarray:
        b_size = u_batch.shape[0]
        traj = np.zeros((b_size, horizon, 5), dtype=np.float64)
        x = np.repeat(x0[None, :], b_size, axis=0)
        a_t = a_s.T
        b_t = b_s.T
        for k in range(horizon):
            x = x @ a_t + u_batch[:, k, :] @ b_t
            traj[:, k, :] = x
        return traj

    fallback = (
        C13OffsetFreeMPC(
            true_params, dt=dt, horizon=20, f_max=f_max, du_max=du_max, measure_angle=True
        )
        if with_fallback
        else None
    )
    surr_mpc = NeuralOperatorMPC(
        rollout_fn,
        state_dim=5,
        input_dim=1,
        horizon=horizon,
        q_state=np.diag([120.0, 10.0, 800.0, 90.0, 0.005]),
        r_u=np.array([[0.01]]),
        constraints=MPCConstraints(
            u_min=-f_max, u_max=f_max, du_min=-du_max, du_max=du_max
        ),
        fallback_controller=None,  # Managed via C13OffsetFreeMPC in closed-loop wrapper
        residual_threshold=residual_threshold,
        opt_iters=12,
        step_size=50.0,
        batch_rollout_fn=batch_rollout_fn,
    )
    # Attach fallback reference cleanly for C13 simulation wrapper
    surr_mpc.c13_fallback = fallback  # type: ignore[attr-defined]
    surr_mpc.c13_a_obs, surr_mpc.c13_b_obs = a_s, b_s  # type: ignore[attr-defined]
    return surr_mpc, fallback


def _rk4_step_nonlinear(
    state: tuple[float, ...],
    fc_desired: float,
    fd: float,
    dt: float,
    params: C13Parameters,
    substeps: int = 10,
) -> tuple[float, ...]:
    rhs = c13_nonlinear_rhs(params, fc_desired=fc_desired, fd=fd)
    h = dt / substeps
    curr = np.asarray(state, dtype=np.float64)
    for step_idx in range(substeps):
        t = step_idx * h
        k1 = np.asarray(rhs(t, curr), dtype=np.float64)
        k2 = np.asarray(rhs(t + 0.5 * h, curr + 0.5 * h * k1), dtype=np.float64)
        k3 = np.asarray(rhs(t + 0.5 * h, curr + 0.5 * h * k2), dtype=np.float64)
        k4 = np.asarray(rhs(t + h, curr + h * k3), dtype=np.float64)
        curr = curr + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
    return tuple(float(v) for v in curr)


def simulate_c13_closed_loop(
    controller: object,
    name: str,
    *,
    params: C13Parameters | None = None,
    t_end: float = 25.0,
    dt: float = 0.1,
    reference_fn=None,
    disturbance_fn=None,
    f_max: float = 160.0,
    du_max: float = 40.0,
    measure_angle: bool = True,
    track_load: bool = False,
) -> C13ClosedLoopResult:
    """Simulate closed-loop control of the true nonlinear C13 crane plant."""
    p = params or C13Parameters()
    if reference_fn is None:
        reference_fn = lambda _t: 3.0  # noqa: E731
    if disturbance_fn is None:
        disturbance_fn = lambda _t: 0.0  # noqa: E731

    steps = round(t_end / dt)
    times = np.linspace(0.0, steps * dt, steps + 1)
    states = np.zeros((steps + 1, 5), dtype=np.float64)
    controls = np.zeros(steps, dtype=np.float64)
    load_pos = np.zeros(steps + 1, dtype=np.float64)
    refs = np.zeros(steps + 1, dtype=np.float64)
    dists = np.zeros(steps, dtype=np.float64)
    est_dists = np.zeros(steps, dtype=np.float64)

    state = C13_INITIAL_STATE
    states[0] = state
    load_pos[0] = state[0] + p.r * math.sin(state[2])
    refs[0] = float(reference_fn(0.0))

    if hasattr(controller, "reset"):
        controller.reset()
    fallback_count = 0
    if isinstance(controller, NeuralOperatorMPC):
        c13_fb = getattr(controller, "c13_fallback", None)
        if c13_fb is not None:
            c13_fb.reset()
        c_obs = np.array([[1.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0, 0.0]])
        obs_kf = KalmanFilter(
            getattr(controller, "c13_a_obs"),
            getattr(controller, "c13_b_obs"),
            c_obs,
            np.diag([1e-4, 1e-3, 1e-4, 1e-3, 1e-4]),
            np.diag([1e-5, 1e-5]),
        )
        u_prev_surr = np.zeros(1, dtype=np.float64)
        fb_active = False
    else:
        obs_kf = None
        u_prev_surr = np.zeros(1, dtype=np.float64)
        fb_active = False

    for k in range(steps):
        t = float(times[k])
        y_ref = float(reference_fn(t))
        fd = float(disturbance_fn(t))
        refs[k] = y_ref
        dists[k] = fd

        y_meas = (
            np.array([state[0], state[2]], dtype=np.float64)
            if measure_angle
            else np.array([state[0]], dtype=np.float64)
        )

        if isinstance(controller, C13OffsetFreeMPC):
            u_val, _, d_hat = controller.step(y_meas, y_ref)
            est_dists[k] = d_hat
        elif isinstance(controller, C13StandardMPC):
            u_val, _ = controller.step(y_meas, y_ref)
        elif isinstance(controller, C13AntiSwayLQR):
            u_val, _ = controller.step(y_meas, y_ref)
        elif isinstance(controller, NeuralOperatorMPC):
            assert obs_kf is not None
            obs_kf.predict(u_prev_surr)
            x_est, _ = obs_kf.update(np.array([state[0], state[2]], dtype=np.float64))
            c13_fb = getattr(controller, "c13_fallback", None)
            if fb_active and c13_fb is not None:
                c13_fb._u_prev[0] = float(u_prev_surr[0])
                u_val, _, d_hat = c13_fb.step(y_meas, y_ref)
                est_dists[k] = d_hat
                fallback_count += 1
            else:
                try:
                    step_res = controller.step(
                        x_est, np.array([y_ref, 0.0, 0.0, 0.0, 0.0], dtype=np.float64)
                    )
                except SurrogatePredictionError:
                    if c13_fb is None:
                        raise
                    step_res = None
                if (
                    c13_fb is not None
                    and (step_res is None
                         or not math.isfinite(step_res.surrogate_error)
                         or step_res.surrogate_error > controller.residual_threshold)
                ):
                    fb_active = True
                    fallback_count += 1
                    c13_fb._u_prev[0] = float(u_prev_surr[0])
                    u_val, _, d_hat = c13_fb.step(y_meas, y_ref)
                    est_dists[k] = d_hat
                    u_val = float(
                        _project_box_and_rate(
                            np.array([[u_val]]),
                            u_prev_surr,
                            np.array([-f_max]),
                            np.array([f_max]),
                            np.array([-du_max]),
                            np.array([du_max]),
                        )[0, 0]
                    )
                    c13_fb._u_prev[0] = u_val
                else:
                    assert step_res is not None
                    u_val = float(step_res.u0[0])
                    if c13_fb is not None:
                        c13_fb.observe_only(y_meas, u_val)
            u_prev_surr = np.array([u_val], dtype=np.float64)
        else:
            raise TypeError(f"unsupported controller type: {type(controller)!r}")

        controls[k] = u_val
        state = _rk4_step_nonlinear(state, u_val, fd, dt, p)
        states[k + 1] = state
        load_pos[k + 1] = state[0] + p.r * math.sin(state[2])

    refs[-1] = float(reference_fn(float(times[-1])))
    tracked = load_pos if track_load else states[:, 0]
    errors = tracked - refs
    final_ref = max(1.0, abs(float(refs[-1])))
    band = 0.02 * final_ref
    outside = np.flatnonzero(np.abs(errors) > band)
    settling_time = (
        float(times[int(outside[-1]) + 1])
        if len(outside) > 0 and int(outside[-1]) + 1 < len(times)
        else (0.0 if len(outside) == 0 else None)
    )
    max_u = float(np.max(np.abs(controls))) if len(controls) else 0.0
    rates = np.abs(np.diff(np.concatenate(([0.0], controls))))
    max_rate = float(np.max(rates)) if len(rates) else 0.0
    box_ok = max_u <= f_max + 1e-9
    rate_ok = max_rate <= du_max + 1e-9 if math.isfinite(du_max) else True

    metrics = C13ClosedLoopMetrics(
        settling_time_s=settling_time,
        max_abs_sway_rad=float(np.max(np.abs(states[:, 2]))),
        terminal_sway_rad=float(abs(states[-1, 2])),
        steady_state_offset_m=float(abs(errors[-1])),
        tracking_rmse_m=float(np.sqrt(np.mean(errors**2))),
        max_abs_control_n=max_u,
        max_abs_rate_n_per_step=max_rate,
        constraints_satisfied=bool(box_ok and rate_ok),
        fallback_count=fallback_count,
    )
    return C13ClosedLoopResult(
        name=name,
        times=times,
        states=states,
        controls=controls,
        load_position=load_pos,
        references=refs,
        disturbances=dists,
        estimated_disturbances=est_dists,
        metrics=metrics,
    )
