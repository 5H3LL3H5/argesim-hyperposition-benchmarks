"""Event-driven QSS1, centered CQSS1 and QSS2 integration."""

from __future__ import annotations

import math
import sys
from collections.abc import Sequence
from decimal import Decimal, localcontext
from fractions import Fraction

from ..ivp import (
    InitialValueProblem,
    IntegrationError,
    IntegrationResult,
    SolverStats,
)
from ._clock import _on_elapsed_clock


def _quantum_vector(
    quantum: float | Sequence[float],
    dimension: int,
    *,
    allow_zero: bool = False,
) -> tuple[float, ...]:
    if isinstance(quantum, bool):
        raise TypeError("quantum must be a real number or numeric sequence")
    if isinstance(quantum, (int, float)):
        values = (float(quantum),) * dimension
    else:
        raw_values = tuple(quantum)
        if any(isinstance(value, bool) for value in raw_values):
            raise TypeError("quantum values must be real numbers, not bool")
        values = tuple(float(value) for value in raw_values)
        if len(values) != dimension:
            raise ValueError("quantum dimension does not match the problem")
    if allow_zero:
        if not all(math.isfinite(value) and value >= 0.0 for value in values):
            raise ValueError("relative_quantum must be non-negative and finite")
    elif not all(math.isfinite(value) and value > 0.0 for value in values):
        raise ValueError("all quantum values must be positive and finite")
    return values


def _local_quantum(floor: float, fraction: float, state: float) -> float:
    width = max(floor, fraction * abs(state))
    if not math.isfinite(width):
        raise IntegrationError("relative quantization width overflowed")
    return width


def _initial_quanta(
    problem: InitialValueProblem,
    quantum: float | Sequence[float],
    relative_quantum: float | Sequence[float] | None,
) -> tuple[tuple[float, ...], tuple[float, ...] | None, list[float]]:
    floors = _quantum_vector(quantum, problem.dimension)
    relative = None if relative_quantum is None else _quantum_vector(
        relative_quantum, problem.dimension, allow_zero=True,
    )
    if relative is not None and not any(relative):
        relative = None
    quanta = list(floors) if relative is None else [
        _local_quantum(floor, fraction, value)
        for floor, fraction, value in zip(floors, relative, problem.y0)
    ]
    return floors, relative, quanta


def _positive_integer(value: int, *, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} must be an integer")
    if value <= 0:
        raise ValueError(f"{name} must be positive")
    return value


def _finite_state(values: Sequence[float], *, method: str) -> list[float]:
    result = [float(value) for value in values]
    if not all(math.isfinite(value) for value in result):
        raise IntegrationError(f"{method} produced a non-finite state")
    return result


def _same_linear_hit(
    crossing: float, elapsed: float, time_slack: float,
    slope: float, state: float, quantum: float,
) -> bool:
    """Group time ties only if the linear state is also at its own boundary."""
    if crossing == elapsed:
        return True
    delay = abs(crossing - elapsed)
    if delay > time_slack:
        return False
    space_slack = min(1e-8 * quantum, 8.0 * max(math.ulp(state), math.ulp(quantum)))
    return delay * abs(slope) <= space_slack


def _same_boundary_hit(
    crossing: float,
    elapsed: float,
    time_slack: float,
    state: float,
    quantized: float,
    slope_error: float,
    quantum: float,
    time: float,
) -> bool:
    """Group near-simultaneous events only when the state is at its band."""
    if crossing == elapsed:
        return True
    if abs(crossing - elapsed) > time_slack:
        return False
    gap = max(0.0, quantum - abs(state - quantized))
    space_roundoff = max(
        8.0 * max(math.ulp(state), math.ulp(quantized), math.ulp(quantum)),
        2.0 * math.ulp(time) * abs(slope_error),
    )
    space_slack = min(1.0e-8 * quantum, space_roundoff)
    return gap <= space_slack


def _smallest_nonnegative_root(
    a: float,
    b: float,
    c: float,
    tolerance: float,
) -> float:
    """Return the earliest non-negative root of ``a*t**2 + b*t + c``."""

    if not all(math.isfinite(value) for value in (a, b, c)):
        raise IntegrationError("qss2 produced non-finite event coefficients")
    if a == 0.0:
        if b == 0.0:
            return 0.0 if c == 0.0 else math.inf
        root = -c / b
        return root if root >= 0.0 else math.inf

    if c == 0.0:
        return 0.0
    scale = max(abs(a), abs(b), abs(c))
    scaled_a = a / scale
    scaled_b = b / scale
    scaled_c = c / scale
    square_term = scaled_b * scaled_b
    product_term = (4.0 * scaled_a) * scaled_c
    # The relative error bound assumes normal intermediates. In the
    # subnormal range even a nonzero term can have lost most of its digits.
    # Test before using the discriminant's sign, including terms rounded to
    # zero that arise from nonzero coefficients.
    normal_min = sys.float_info.min
    uncertain_scale = (
        abs(scaled_a) < normal_min
        or (b != 0.0 and abs(scaled_b) < normal_min)
        or abs(scaled_c) < normal_min
        or (b != 0.0 and square_term < normal_min)
        or abs(product_term) < normal_min
    )
    discriminant = square_term - product_term
    roundoff = 16.0 * sys.float_info.epsilon * (square_term + abs(product_term))
    if uncertain_scale or abs(discriminant) <= roundoff:
        # Decide existence from the actual binary coefficients before taking
        # a rounded square root. The stable product avoids cancellation.
        exact = Fraction(b)**2 - 4 * Fraction(a) * Fraction(c)
        if exact < 0:
            return math.inf
        with localcontext() as context:
            context.prec = 64
            sqrt_d = (Decimal(exact.numerator) / Decimal(exact.denominator)).sqrt()
            db = Decimal(b)
            product = -(db + sqrt_d.copy_sign(db)) / 2
            candidates = (product / Decimal(a), Decimal(c) / product)
            return float(min((r for r in candidates if r >= 0), default=math.inf))
    if discriminant < 0.0:
        return math.inf
    square_root = math.sqrt(discriminant)
    root_product = -0.5 * (
        scaled_b + math.copysign(square_root, scaled_b)
    )
    candidates: list[float] = []
    if root_product != 0.0:
        candidates.extend(
            (root_product / scaled_a, scaled_c / root_product)
        )
    else:
        candidates.append(-scaled_b / (2.0 * scaled_a))
    eligible = [root for root in candidates if root >= 0.0]
    return min(eligible, default=math.inf)


@_on_elapsed_clock
def qss1(
    problem: InitialValueProblem,
    quantum: float | Sequence[float],
    *,
    relative_quantum: float | Sequence[float] | None = None,
    max_events: int = 1_000_000,
    simultaneous_tolerance: float = 1e-12,
) -> IntegrationResult:
    """Integrate an autonomous ODE with classical first-order QSS.

    The continuous state evolves linearly under ``f(q)`` between quantization
    events. Every component of ``q`` changes only when ``|x_i-q_i|`` reaches
    its configured quantum. Non-autonomous systems need explicit input-event
    scheduling and are rejected by this reference implementation.
    With relative_quantum, each component latches
    max(quantum[i], relative_quantum[i] * abs(x[i])) at its own updates.
    """

    if not problem.autonomous:
        raise ValueError("qss1 requires problem.autonomous=True")
    event_limit = _positive_integer(max_events, name="max_events")
    if isinstance(simultaneous_tolerance, bool):
        raise TypeError("simultaneous_tolerance must be a real number")
    tolerance = float(simultaneous_tolerance)
    if not math.isfinite(tolerance) or tolerance < 0.0:
        raise ValueError("simultaneous_tolerance must be finite and non-negative")

    floors, relative, quanta = _initial_quanta(problem, quantum, relative_quantum)
    t = problem.t0
    x = list(problem.y0)
    q = list(problem.y0)
    times = [t]
    states = [tuple(x)]
    events = 0
    evaluations = 0
    zero_time_due: set[int] = set()

    while t < problem.t_bound:
        if events >= event_limit:
            raise IntegrationError("qss1 exceeded max_events")
        derivative = problem.evaluate(t, q)
        evaluations += 1
        crossings: list[float] = []
        for state, quantized, slope, delta in zip(x, q, derivative, quanta):
            if slope > 0.0:
                crossing = (quantized + delta - state) / slope
            elif slope < 0.0:
                crossing = (quantized - delta - state) / slope
            else:
                crossing = math.inf
            if crossing < 0.0 and crossing > -tolerance:
                crossing = 0.0
            if crossing < 0.0:
                raise IntegrationError("qss1 quantizer invariant was violated")
            crossings.append(crossing)

        elapsed = min(crossings)
        remaining = problem.t_bound - t
        if math.isinf(elapsed) or elapsed >= remaining:
            x = _finite_state(
                [value + slope * remaining for value, slope in zip(x, derivative)],
                method="qss1",
            )
            t = problem.t_bound
            problem._record_step(times, states, t, tuple(x))
            break

        x = _finite_state(
            [value + slope * elapsed for value, slope in zip(x, derivative)],
            method="qss1",
        )
        if relative is not None and t + elapsed == t:
            raise IntegrationError("qss1 quantum cannot advance the clock")
        previous_time = t
        t += elapsed
        threshold = tolerance * max(1.0, abs(t), abs(elapsed))
        due = [
            index
            for index, crossing in enumerate(crossings)
            if _same_linear_hit(crossing, elapsed, threshold, derivative[index], x[index], quanta[index])
        ]
        if not due:
            raise IntegrationError("qss1 failed to identify the imminent quantizer")
        if t == previous_time:
            if any(index in zero_time_due for index in due):
                raise IntegrationError("qss1 quantum cannot advance the clock")
            zero_time_due.update(due)
        else:
            zero_time_due = set(due)
        if events + len(due) > event_limit:
            raise IntegrationError("qss1 exceeded max_events")
        for index in due:
            direction = 1.0 if derivative[index] > 0.0 else -1.0
            if relative is not None and relative[index]:
                q[index] = x[index]
                quanta[index] = _local_quantum(floors[index], relative[index], x[index])
            else:
                q[index] += direction * quanta[index]
                x[index] = q[index]
        q = _finite_state(q, method="qss1 quantizer")
        events += len(due)
        if problem._record_step(times, states, t, tuple(x)):
            break

    return IntegrationResult(
        method="qss1",
        times=tuple(times),
        states=tuple(states),
        stats=SolverStats(events, 0, evaluations),
    )


@_on_elapsed_clock
def cqss1(
    problem: InitialValueProblem,
    quantum: float | Sequence[float],
    *,
    max_events: int = 1_000_000,
    simultaneous_tolerance: float = 1e-12,
) -> IntegrationResult:
    """Integrate a Hamiltonian IVP with published first-order Centered QSS.

    CQSS replaces every state by the centre of its fixed quantum cell.  Unlike
    QSS1, the quantizer is memoryless and has no hysteresis.  The latter is a
    defining property of the method, but it also means that a general ODE can
    enter an infinitely fast cell-switching cycle.  This implementation
    detects an exact zero-time cycle and reports it instead of exhausting the
    event budget.

    The caller remains responsible for using CQSS only where its geometric
    assumptions are meaningful.  In particular, the strongest conservation
    result in the defining paper applies to suitable Hamiltonian systems.
    """

    if not problem.autonomous:
        raise ValueError("cqss1 requires problem.autonomous=True")
    event_limit = _positive_integer(max_events, name="max_events")
    if isinstance(simultaneous_tolerance, bool):
        raise TypeError("simultaneous_tolerance must be a real number")
    tolerance = float(simultaneous_tolerance)
    if not math.isfinite(tolerance) or tolerance < 0.0:
        raise ValueError("simultaneous_tolerance must be finite and non-negative")

    quanta = _quantum_vector(quantum, problem.dimension)
    t = problem.t0
    x = list(problem.y0)
    cells = [math.floor(value / delta) for value, delta in zip(x, quanta)]
    for index, (value, delta) in enumerate(zip(x, quanta)):
        while cells[index] * delta > value:
            cells[index] -= 1
        while (cells[index] + 1) * delta < value:
            cells[index] += 1
    q = [
        (cell + 0.5) * delta
        for cell, delta in zip(cells, quanta)
    ]
    q = _finite_state(q, method="cqss1 quantizer")
    times = [t]
    states = [tuple(x)]
    events = 0
    evaluations = 0
    zero_time_signatures: set[tuple[int, ...]] = {tuple(cells)}

    while t < problem.t_bound:
        if events >= event_limit:
            raise IntegrationError("cqss1 exceeded max_events")
        derivative = problem.evaluate(t, q)
        evaluations += 1
        crossings: list[float] = []
        for index, (state, slope, delta) in enumerate(
            zip(x, derivative, quanta)
        ):
            lower = cells[index] * delta
            upper = lower + delta
            invariant_tolerance = tolerance * max(
                1.0, abs(state), abs(lower), abs(upper)
            )
            if (
                state < lower - invariant_tolerance
                or state > upper + invariant_tolerance
            ):
                raise IntegrationError("cqss1 quantizer invariant was violated")
            if slope > 0.0:
                crossing = (upper - state) / slope
            elif slope < 0.0:
                crossing = (lower - state) / slope
            else:
                crossing = math.inf
            if crossing < 0.0 and crossing >= -invariant_tolerance:
                crossing = 0.0
            if crossing < 0.0:
                raise IntegrationError("cqss1 quantizer invariant was violated")
            crossings.append(crossing)

        elapsed = min(crossings)
        remaining = problem.t_bound - t
        if math.isinf(elapsed) or elapsed >= remaining:
            x = _finite_state(
                [value + slope * remaining for value, slope in zip(x, derivative)],
                method="cqss1",
            )
            t = problem.t_bound
            problem._record_step(times, states, t, tuple(x))
            break

        x = _finite_state(
            [value + slope * elapsed for value, slope in zip(x, derivative)],
            method="cqss1",
        )
        previous_time = t
        t += elapsed
        threshold = tolerance * max(1.0, abs(t), abs(elapsed))
        due = [
            index
            for index, crossing in enumerate(crossings)
            if _same_linear_hit(crossing, elapsed, threshold, derivative[index], x[index], quanta[index])
        ]
        if not due:
            raise IntegrationError("cqss1 failed to identify the imminent quantizer")
        if events + len(due) > event_limit:
            raise IntegrationError("cqss1 exceeded max_events")

        for index in due:
            boundary = (
                (cells[index] + 1) * quanta[index]
                if derivative[index] > 0.0
                else cells[index] * quanta[index]
            )
            # Coalesced simultaneous events may differ by a few ulps.  The
            # exact trajectory is on the shared cell boundary, so project the
            # continuous state onto that boundary before changing cells.
            x[index] = boundary
            cells[index] += 1 if derivative[index] > 0.0 else -1
            q[index] = (cells[index] + 0.5) * quanta[index]
        q = _finite_state(q, method="cqss1 quantizer")

        if t == previous_time:
            signature = tuple(cells)
            if signature in zero_time_signatures:
                raise IntegrationError(
                    "cqss1 encountered a zero-time quantizer cycle; "
                    "Centered QSS has no hysteresis"
                )
            zero_time_signatures.add(signature)
        else:
            zero_time_signatures = {tuple(cells)}

        events += len(due)
        if problem._record_step(times, states, t, tuple(x)):
            break

    return IntegrationResult(
        method="cqss1",
        times=tuple(times),
        states=tuple(states),
        stats=SolverStats(events, 0, evaluations),
    )


cqss = cqss1


@_on_elapsed_clock
def qss2(
    problem: InitialValueProblem,
    quantum: float | Sequence[float],
    *,
    relative_quantum: float | Sequence[float] | None = None,
    max_events: int = 1_000_000,
    simultaneous_tolerance: float = 1e-12,
) -> IntegrationResult:
    """Integrate an autonomous ODE with classical second-order QSS.

    The quantized trajectory ``q`` tracks the state ``x`` with piecewise linear
    segments. The state ``x`` evolves quadratically. An event occurs when
    ``|x_i(t) - q_i(t)| = quantum``.
    At an event for component ``i``, ``q_i`` is updated to ``x_i`` and its slope is
    updated to the current derivative ``x_i'``.

    Since the problem defines a black-box RHS, the second derivative ``x_i''`` is
    estimated using forward finite differences with a scaled step size.
    With relative_quantum, each component latches
    max(quantum[i], relative_quantum[i] * abs(x[i])) at its own updates.
    """

    if not problem.autonomous:
        raise ValueError("qss2 requires problem.autonomous=True")
    event_limit = _positive_integer(max_events, name="max_events")
    if isinstance(simultaneous_tolerance, bool):
        raise TypeError("simultaneous_tolerance must be a real number")
    tolerance = float(simultaneous_tolerance)
    if not math.isfinite(tolerance) or tolerance < 0.0:
        raise ValueError("simultaneous_tolerance must be finite and non-negative")

    floors, relative, quanta = _initial_quanta(problem, quantum, relative_quantum)
    t = problem.t0
    x = list(problem.y0)
    q = list(problem.y0)
    # q_slope represents the slope of the piecewise linear q(t)
    q_slope = list(problem.evaluate(t, q))
    evaluations = 1

    times = [t]
    states = [tuple(x)]
    events = 0
    zero_time_due: set[int] = set()

    eps_sqrt = math.sqrt(sys.float_info.epsilon)

    while t < problem.t_bound:
        if events >= event_limit:
            raise IntegrationError("qss2 exceeded max_events")

        derivative = problem.evaluate(t, q)
        evaluations += 1

        # Approximate J_f(q) @ q_slope while keeping the perturbation of q at
        # sqrt(machine epsilon) times the state scale. Scaling the step in the
        # same direction as q_slope would catastrophically over-perturb fast
        # nonlinear systems.
        state_scale = max(1.0, max(abs(value) for value in q))
        slope_scale = max(1.0, max(abs(value) for value in q_slope))
        dt_fd = eps_sqrt * state_scale / slope_scale

        q_fd = _finite_state(
            [qv + qs * dt_fd for qv, qs in zip(q, q_slope)],
            method="qss2 finite difference",
        )
        derivative_fd = problem.evaluate(t, q_fd)
        evaluations += 1

        x_second_deriv = _finite_state(
            [(dfd - d) / dt_fd for d, dfd in zip(derivative, derivative_fd)],
            method="qss2 second derivative",
        )

        crossings: list[float] = []
        coefficients = zip(
            x,
            q,
            q_slope,
            derivative,
            x_second_deriv,
            quanta,
        )
        for state, q_val, qs_val, dx, ddx, delta in coefficients:
            c = state - q_val
            if abs(c) >= delta:
                crossings.append(0.0)
                continue
            b = dx - qs_val
            a = 0.5 * ddx

            crossings.append(
                min(
                    _smallest_nonnegative_root(a, b, c - delta, tolerance),
                    _smallest_nonnegative_root(a, b, c + delta, tolerance),
                )
            )

        elapsed = min(crossings)
        remaining = problem.t_bound - t
        if math.isinf(elapsed) or elapsed >= remaining:
            x = _finite_state(
                [
                    state + dx * remaining + 0.5 * ddx * remaining**2
                    for state, dx, ddx in zip(x, derivative, x_second_deriv)
                ],
                method="qss2",
            )
            t = problem.t_bound
            problem._record_step(times, states, t, tuple(x))
            break

        x = _finite_state(
            [
                state + dx * elapsed + 0.5 * ddx * elapsed**2
                for state, dx, ddx in zip(x, derivative, x_second_deriv)
            ],
            method="qss2",
        )
        q = _finite_state(
            [qv + qs * elapsed for qv, qs in zip(q, q_slope)],
            method="qss2 quantizer",
        )
        previous_time = t
        t += elapsed

        threshold = tolerance * max(1.0, abs(t), abs(elapsed))
        due = [
            index
            for index, crossing in enumerate(crossings)
            if _same_boundary_hit(
                crossing,
                elapsed,
                threshold,
                x[index],
                q[index],
                derivative[index] - q_slope[index] + x_second_deriv[index] * elapsed,
                quanta[index],
                t,
            )
        ]

        if not due:
            raise IntegrationError("qss2 failed to identify the imminent quantizer")
        if t == previous_time:
            if any(index in zero_time_due for index in due):
                raise IntegrationError("qss2 quantum cannot advance the clock")
            zero_time_due.update(due)
        else:
            zero_time_due = set(due)
        if events + len(due) > event_limit:
            raise IntegrationError("qss2 exceeded max_events")

        events += len(due)
        if problem._record_step(times, states, t, tuple(x)):
            break
        for index in due:
            q[index] = x[index]
            if relative is not None:
                quanta[index] = _local_quantum(floors[index], relative[index], x[index])

        new_derivative = problem.evaluate(t, q)
        evaluations += 1

        for index in due:
            q_slope[index] = new_derivative[index]

    return IntegrationResult(
        method="qss2",
        times=tuple(times),
        states=tuple(states),
        stats=SolverStats(events, 0, evaluations),
    )
