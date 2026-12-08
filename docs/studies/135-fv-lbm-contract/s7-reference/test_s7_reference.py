"""KIN-27 / OPT regression tests for the isolated S7 reference.

Oracles: Fraction inequalities, closed forms, polytope vertices, and an
independent population-space constrained optimizer. Fixed seeds; no CFD.
"""
from fractions import Fraction as F
from itertools import combinations
import math
import unittest
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
from scipy.optimize import minimize

import s7_reference as s


F27 = np.array([.03, .12, .02, .08, .28, .09, .08, .16, .14])
TARGET27 = np.array([.8, .7, .2, .1, -.05, .5])


def population_oracle(stencil, f, target, W, mu=0., lam=0., eps=0., budget=None, radius=None):
    """Independent variables: all populations, with explicit equality rows.

    Uses the complete invertible moment matrix to recover amplitudes rather
    than the runtime nullspace solver. No runtime solve/gradient routines.
    """
    f = np.array(f, dtype=float); S = math.fsum(f); p = f/S
    C, B = stencil.C, stencil.B
    if stencil.name == "D3Q27":
        R = B
    else:
        R = B/2
    w = stencil.weights
    def fun(g):
        r = B@g-target/S; a = R@(g-p)
        terms = np.where(g > 0, g*np.log(np.maximum(g, 1e-300)/w), 0.)
        return float(r@W@r+mu*(a@a)+lam*np.sum(terms))
    def jac(g):
        out = 2*B.T@W@(B@g-target/S)+2*mu*R.T@R@(g-p)
        if lam:
            out += lam*(np.log(np.maximum(g, 1e-300)/w)+1)
        return out
    cons = [{"type": "eq", "fun": lambda g: C@(g-p), "jac": lambda g: C}]
    if budget is not None:
        H0 = s.entropy(p, w)
        cons.append({"type": "ineq", "fun": lambda g: H0+budget/S-s.entropy(g, w),
                     "jac": lambda g: -(np.log(np.maximum(g, 1e-300)/w)+1)})
    if radius is not None:
        cons.append({"type": "ineq", "fun": lambda g: (radius/S)**2-np.dot(g-p, g-p),
                     "jac": lambda g: -2*(g-p)})
    ans = minimize(fun, p, jac=jac, constraints=cons,
                   bounds=[(eps/S, None)]*len(p), method="SLSQP",
                   options={"ftol": 2e-14, "maxiter": 700})
    if not ans.success:
        raise AssertionError(f"population oracle failed: {ans.message}")
    return S*ans.x, fun(ans.x)


def vertices(stencil, f, eps=0.):
    C = stencil.C; r = C.shape[0]; n = len(f)
    rhs = C@(f-eps)
    for cols in combinations(range(n), r):
        A = C[:, cols]
        if abs(np.linalg.det(A)) < 1e-12:
            continue
        v = np.linalg.solve(A, rhs)
        if np.min(v) >= -1e-12:
            out = np.full(n, eps); out[list(cols)] += v
            yield out


def external_kkt(stencil, f, result, target, W, mu=0., lam=0., eps=0., budget=None, radius=None):
    """Recompute stationarity independently in the original amplitude basis."""
    S = math.fsum(f); p = result.populations/S
    a = result.amplitudes/S; D = stencil.B@stencil.N
    grad = 2*D.T@W@(stencil.B@p-target/S)+2*mu*a
    if lam:
        grad += lam*stencil.N.T@(np.log(p/stencil.weights)+1)
    mult = result.diagnostics["kkt"]["multipliers"]
    dual = np.array([mult[f"population_{i}"] for i in range(len(f))])
    grad -= stencil.N.T@dual
    if budget is not None:
        grad += mult["entropy"]*stencil.N.T@(np.log(p/stencil.weights)+1)
    if radius is not None:
        grad += mult["trust"]*2*stencil.N.T@(p-np.array(f)/S)
    return float(np.linalg.norm(grad, ord=np.inf)), dual


class ReferenceTests(unittest.TestCase):
    def optimal(self, r):
        self.assertTrue(r.is_optimal, (r.status, r.reason, r.diagnostics))

    def admissible(self, st, f, r, eps=0.):
        self.assertEqual(r.populations.dtype, np.dtype("float64"))
        self.assertTrue(np.all(np.isfinite(r.populations)))
        self.assertGreaterEqual(float(min(r.populations)), eps)
        tol = 128*math.ulp(math.fsum(f))
        self.assertLessEqual(float(np.max(np.abs(s.invariant_vector(st, r.populations)-s.invariant_vector(st, f)))), tol)

    def test_KIN_27_01_fp64_duality_and_rank(self):
        assert_array_equal(s.D27.C@s.D27.N, np.zeros((3, 6)))
        assert_array_equal(s.D27.B@s.D27.N, np.eye(6))
        self.assertEqual(np.linalg.matrix_rank(s.D27.C), 3)
        self.assertEqual(np.linalg.matrix_rank(s.D27.N), 6)

    def test_KIN_27_01_all_normal_fluxes_and_frozen_outgoing(self):
        f = F27; target = s.D27.B@f+np.array([.02, -.03, .01, .005, -.002, .004])
        r = s.reconstruct(s.D27, f, target); self.optimal(r)
        fixed_flux = np.array([-.7, 1.3, .11, -.09])
        for c in (.25, 1., 7.):
            assert_allclose(s.normal_flux(s.D27, f, c)+fixed_flux,
                            s.normal_flux(s.D27, r.populations, c)+fixed_flux, rtol=2e-14, atol=2e-14)
        assert_allclose(s.D27.B@(r.populations-f), r.amplitudes, atol=2e-16, rtol=0)

    def test_KIN_27_02_corner_construction_and_floor(self):
        for eps in (0., .125):
            for S in (9*eps, 9*eps+1., 9*eps+2.):
                t = S-9*eps
                for y, z in ((-1,-1), (-1,1), (1,-1), (1,1), (.4,-.7), (0,0)):
                    f = s.construct_d27(S, y*t, z*t, eps)
                    self.assertGreaterEqual(min(f), eps)
                    assert_allclose(s.invariant_vector(s.D27, f), [S, y*t, z*t], rtol=1e-14, atol=1e-14)

    def test_KIN_27_02_infeasible_first_moments_rejected(self):
        for args in ((1,1.01,0,0), (1,0,-1.01,0), (.1,0,0,.02), (-1,0,0,0), (1,0,0,-1)):
            with self.assertRaises(s.ContractError):
                s.construct_d27(*args)

    def test_KIN_27_02_joint_projection_exact_counterexample(self):
        f = np.ones(9); raw = np.array([1.,1.,0.,0.,0.,0.])
        self.assertLess(min(f+s.D27.N@raw), 0)
        r = s.reconstruct(s.D27, f, s.D27.B@f+raw); self.optimal(r)
        expected = np.array([2/3,2/3,0,0,0,1/3])
        assert_allclose(r.amplitudes, expected, rtol=0, atol=2e-14)
        for v in vertices(s.D27, f):
            av = s.D27.B@(v-f)
            self.assertLessEqual(np.dot(raw-r.amplitudes, av-r.amplitudes), 3e-13)

    def test_KIN_27_02_projection_idempotence(self):
        f = F27
        r = s.reconstruct(s.D27, f, TARGET27); self.optimal(r)
        again = s.reconstruct(s.D27, f, s.D27.B@r.populations); self.optimal(again)
        assert_allclose(again.populations, r.populations, rtol=0, atol=2e-13)

    def test_KIN_27_02_incompatible_higher_target_is_logged(self):
        f = F27
        r = s.reconstruct(s.D27, f, np.array([-1.,.5,0,0,0,0])); self.optimal(r)
        self.assertGreater(r.diagnostics["target_error_norm"], .999)
        self.admissible(s.D27, f, r)

    def test_KIN_27_02_singleton_polytope(self):
        for f, eps in ((np.full(9,.125),.125), (s.construct_d27(1,1,1),0)):
            r = s.reconstruct(s.D27, f, TARGET27, eps=eps)
            self.assertEqual(r.status,"SINGLETON"); assert_array_equal(r.populations, f)

    def test_KIN_27_02_reduced_edge_entropy(self):
        f = np.zeros(9); f[6:9] = [.1,.2,.7]
        r = s.entropy_minimum(s.D27, f); self.optimal(r)
        assert_array_equal(r.populations[:6], np.zeros(6))
        self.assertEqual(r.diagnostics["effective_dimension"], 1)
        self.admissible(s.D27, f, r)
        self.assertLess(r.diagnostics["entropy_change"], 0)

    def test_OPT_01_analytic_target_interior(self):
        f = [.12,.03,.02]
        r = s.target_stress_d2(f,.08); self.optimal(r)
        self.assertAlmostEqual(r.amplitudes[0],.015,places=15)
        self.assertAlmostEqual(sum(r.populations[1:]),.08,places=15)

    def test_OPT_01_both_endpoints_and_irreducible_loss(self):
        f = [.12,.03,.02]
        for target, a, miss in ((-.2,-.02,.21), (1.,.06,-.83)):
            r = s.target_stress_d2(f,target); self.optimal(r)
            self.assertAlmostEqual(r.amplitudes[0],a,places=15)
            self.assertAlmostEqual(r.diagnostics["target_residual"][0],miss,places=14)
            self.admissible(s.D2,f,r)

    def test_OPT_01_floor_and_zero_width(self):
        r = s.target_stress_d2([.1,.1,.4],1,eps=.1)
        self.assertEqual(r.status,"SINGLETON")
        assert_array_equal(r.populations,[.1,.1,.4])
        r = s.target_stress_d2([.12,.03,.02],-.2,eps=.01); self.optimal(r)
        self.assertAlmostEqual(r.amplitudes[0],-.01,places=15)
        self.admissible(s.D2,[.12,.03,.02],r,.01)

    def test_OPT_01_total_target_and_physical_scaling(self):
        f = [.12,.03,.02]
        for c in (.25, 1., 3., 12.):
            r = s.target_stress_d2(f,c*c*(.08+.31),fixed_other=c*c*.31,lattice_speed=c)
            self.optimal(r); self.assertAlmostEqual(r.amplitudes[0],.015,places=14)

    def test_OPT_01_global_minimality_exact_variational_certificate(self):
        f = [F(12,100),F(3,100),F(2,100)]
        L,U = -min(f[1:]),f[0]/2
        for delta in map(F,(-2,-1,0,1,2)):
            a = max(L,min(U,delta/2))
            # Convex derivative times displacement nonnegative at both
            # vertices implies it for every point of the feasible interval.
            grad = 4*(2*a-delta)
            self.assertGreaterEqual(grad*(L-a),0)
            self.assertGreaterEqual(grad*(U-a),0)
            r = s.target_stress_d2(list(map(float,f)),float(sum(f[1:])+delta)); self.optimal(r)
            self.assertAlmostEqual(r.amplitudes[0],float(a),places=14)

    def test_OPT_02_weighted_regularized_closed_form(self):
        f = [.12,.03,.02]; Delta=.03
        for w,mu in ((.1,0), (2,3), (10,.1)):
            r = s.target_stress_d2(f,.08,weight=w,regularization=mu); self.optimal(r)
            self.assertAlmostEqual(r.amplitudes[0],2*w*Delta/(4*w+mu),places=15)

    def test_OPT_02_physical_regularization_transforms(self):
        f = [.12,.03,.02]; c=3.; w=2.; mu=17.; Delta=.27
        r = s.target_stress_d2(f,c*c*.05+Delta,lattice_speed=c,weight=w,regularization=mu)
        self.optimal(r)
        self.assertAlmostEqual(r.amplitudes[0],2*w*c*c*Delta/(4*w*c**4+mu),places=15)

    def test_OPT_02_entropy_derivative_hessian_and_convexity(self):
        f = np.array([.12,.03,.02]); w=s.D2.weights; a=.013
        g=f+s.D2.N[:,0]*a
        derivative=-2*math.log(g[0]/w[0])+math.log(g[1]/w[1])+math.log(g[2]/w[2])
        hessian=4/g[0]+1/g[1]+1/g[2]
        h=1e-6
        fun=lambda x:s.entropy(f+s.D2.N[:,0]*x,w)
        self.assertAlmostEqual((fun(a+h)-fun(a-h))/(2*h),derivative,places=8)
        self.assertLess(abs((fun(a+h)-2*fun(a)+fun(a-h))/h**2-hessian),3e-5)
        self.assertGreater(hessian,0)
        self.assertLessEqual(fun(.5*(a-.01)),.5*(fun(a)+fun(-.01)))

    def test_OPT_02_entropy_zero_boundary_closed_form(self):
        f=[4.,0.,2.]; r=s.entropy_minimum(s.D2,f); self.optimal(r)
        self.assertAlmostEqual(r.amplitudes[0],-2+4*math.sqrt(3)/3,places=14)
        self.assertLess(s.entropy(r.populations,s.D2.weights),s.entropy(f,s.D2.weights))
        self.assertEqual(s.entropy([0.,0.,0.],s.D2.weights),0.)

    def test_OPT_02_entropy_floor_endpoint(self):
        f=[1.,1.,1.]
        r=s.entropy_minimum(s.D2,f,eps=.9); self.optimal(r)
        self.assertAlmostEqual(r.amplitudes[0],-.1,places=14)
        self.admissible(s.D2,f,r,.9)

    def test_OPT_02_entropy_penalty_is_not_a_budget(self):
        f=s.D2.weights.copy()
        r=s.reconstruct(s.D2,f,[.14],entropy_weight=.01); self.optimal(r)
        self.assertGreater(r.diagnostics["entropy_change"],1e-4)

    def test_OPT_02_scalar_entropy_budget_active_and_kkt(self):
        f=np.array([.12,.03,.02]); target=np.array([.14]); budget=.0005
        r=s.reconstruct(s.D2,f,target,entropy_budget=budget); self.optimal(r)
        self.assertLessEqual(r.diagnostics["entropy_change"],budget+2e-15)
        self.assertAlmostEqual(r.diagnostics["entropy_change"],budget,places=13)
        resid,dual=external_kkt(s.D2,f,r,target,np.eye(1),budget=budget)
        self.assertLess(resid,2e-10); self.assertGreaterEqual(min(dual),0)
        self.assertGreater(r.diagnostics["kkt"]["multipliers"]["entropy"],0)

    def test_OPT_02_entropy_zero_budget_constraint_qualification(self):
        for st in (s.D2,s.D27):
            f=st.weights.copy()
            r=s.reconstruct(st,f,st.B@f+.3,entropy_budget=0.)
            self.assertEqual(r.status,"ENTROPY_STATIONARY_BASELINE",r.reason)
            assert_array_equal(r.populations,f)
            self.assertEqual(r.diagnostics["kkt"]["status"],"NOT_APPLICABLE")

    def test_OPT_02_d27_projection_population_oracle_and_kkt(self):
        rng=np.random.default_rng(2702)
        for _ in range(16):
            f=rng.uniform(.02,.2,9); target=s.D27.B@f+rng.normal(0,.15,6)
            W=np.diag(rng.uniform(.5,2,6)); mu=.03
            r=s.reconstruct(s.D27,f,target,W=W,regularization=mu,eps=1e-7); self.optimal(r)
            g,obj=population_oracle(s.D27,f,target,W,mu=mu,eps=1e-7)
            assert_allclose(r.populations,g,rtol=0,atol=2e-7)
            self.assertLess(abs(r.diagnostics["objective"]-obj),3e-12)
            stat,dual=external_kkt(s.D27,f,r,target,W,mu=mu)
            self.assertLess(stat,2e-10); self.assertGreaterEqual(min(dual),0)
            self.admissible(s.D27,f,r,1e-7)

    def test_OPT_02_d27_entropy_product_oracle(self):
        f=F27; r=s.entropy_minimum(s.D27,f); self.optimal(r)
        S,Ty,Tz=s.invariant_vector(s.D27,f)
        def q(m):
            sign=1 if m>=0 else -1; m=abs(m)
            x=(2*m+math.sqrt(1+3*m*m))/(1-m)
            out=np.array([1,4*x,x*x])/(1+4*x+x*x)
            return out if sign>0 else out[::-1]
        expected=S*np.kron(q(Ty/S),q(Tz/S))
        assert_allclose(r.populations,expected,rtol=0,atol=2e-12)
        stat,_=external_kkt(s.D27,f,r,s.D27.B@f,np.zeros((6,6)),lam=1)
        self.assertLess(stat,2e-10)

    def test_OPT_02_d27_entropy_positive_floor_oracle(self):
        f=np.ones(9)/9; eps=.055
        r=s.entropy_minimum(s.D27,f,eps=eps); self.optimal(r)
        g,obj=population_oracle(s.D27,f,s.D27.B@f,np.zeros((6,6)),lam=1,eps=eps)
        # Exact symmetry/KKT oracle: corners eps, center four times each
        # edge midpoint. The population-space optimizer's stopping test
        # bounds its objective more tightly than its state in this case.
        edge=(1-4*eps)/8
        exact=np.array([eps,edge,eps,edge,4*edge,edge,eps,edge,eps])
        assert_allclose(r.populations,exact,rtol=0,atol=2e-13)
        self.assertAlmostEqual(r.diagnostics["objective"],obj,places=11)
        self.admissible(s.D27,f,r,eps)

    def test_OPT_02_d27_combined_entropy_penalty(self):
        W=np.diag([1.,2.,.5,1.5,.7,.9]); mu=.03; lam=.04
        r=s.reconstruct(s.D27,F27,TARGET27,W=W,regularization=mu,entropy_weight=lam,eps=1e-7)
        self.optimal(r)
        g,obj=population_oracle(s.D27,F27,TARGET27,W,mu=mu,lam=lam,eps=1e-7)
        assert_allclose(r.populations,g,rtol=0,atol=2e-7)
        self.assertAlmostEqual(r.diagnostics["objective"],obj,places=10)
        stat,_=external_kkt(s.D27,F27,r,TARGET27,W,mu=mu,lam=lam)
        self.assertLess(stat,2e-8)

    def test_OPT_02_d27_entropy_budget_population_oracle(self):
        W=np.eye(6); mu=.01; budget=.003
        r=s.reconstruct(s.D27,F27,TARGET27,W=W,regularization=mu,entropy_budget=budget,eps=1e-8)
        self.optimal(r)
        g,obj=population_oracle(s.D27,F27,TARGET27,W,mu=mu,budget=budget,eps=1e-8)
        assert_allclose(r.populations,g,rtol=0,atol=2e-7)
        self.assertAlmostEqual(r.diagnostics["objective"],obj,places=10)
        self.assertLessEqual(r.diagnostics["entropy_change"],budget+2e-14)
        stat,_=external_kkt(s.D27,F27,r,TARGET27,W,mu=mu,budget=budget)
        self.assertLess(stat,2e-8)

    def test_OPT_02_trust_region_oracle_and_kkt(self):
        radius=.04; W=np.eye(6); mu=.01
        r=s.reconstruct(s.D27,F27,TARGET27,regularization=mu,trust_radius=radius,eps=1e-8)
        self.optimal(r)
        g,obj=population_oracle(s.D27,F27,TARGET27,W,mu=mu,radius=radius,eps=1e-8)
        assert_allclose(r.populations,g,rtol=0,atol=2e-7)
        self.assertLessEqual(np.linalg.norm(r.populations-F27),radius+2e-13)
        stat,_=external_kkt(s.D27,F27,r,TARGET27,W,mu=mu,radius=radius)
        self.assertLess(stat,2e-8)

    def test_OPT_02_entropy_budget_and_trust_joint(self):
        r=s.reconstruct(s.D27,F27,TARGET27,regularization=.01,entropy_budget=.001,
                        trust_radius=.045,eps=1e-8)
        self.optimal(r); self.admissible(s.D27,F27,r,1e-8)
        self.assertLessEqual(r.diagnostics["entropy_change"],.001+3e-14)
        self.assertLessEqual(np.linalg.norm(r.populations-F27),.045+3e-14)

    def test_OPT_02_population_floor_roundoff_uses_joint_ray_retreat(self):
        from compare_baselines import cases
        case=list(cases(s.D27))[3]
        r=s.reconstruct(s.D27,case['f'],case['target'],eps=case['eps'],entropy_budget=0.)
        self.optimal(r)
        self.admissible(s.D27,case['f'],r,case['eps'])
        self.assertLessEqual(r.diagnostics['entropy_change'],r.diagnostics['entropy_budget_tolerance'])
        assert_allclose(r.populations-case['f'],s.D27.N@r.amplitudes,rtol=0,atol=2e-16)

    def test_OPT_02_deterministic_flat_objective_tie(self):
        for _ in range(3):
            r=s.reconstruct(s.D27,F27,TARGET27,W=np.zeros((6,6)))
            self.optimal(r); assert_array_equal(r.populations,F27)

    def test_OPT_03_nonfinite_proposal_fallback(self):
        for st,f in ((s.D2,[.12,.03,.02]),(s.D27,F27)):
            for v in (math.nan, math.inf, -math.inf):
                target=st.B@f; target[0]=v
                r=s.reconstruct(st,f,target)
                self.assertEqual(r.status,"FALLBACK"); assert_array_equal(r.populations,f)
                assert_array_equal(r.amplitudes,np.zeros(st.N.shape[1]))

    def test_OPT_03_invalid_baselines_reject(self):
        for f in ([1.,-.1,1.],[1.,math.nan,1.],[1.,math.inf,1.],[1e308]*3):
            with self.assertRaises(s.ContractError):s.reconstruct(s.D2,f,[1.])
        for eps in (-1, math.nan, math.inf,.04):
            with self.assertRaises(s.ContractError):s.reconstruct(s.D2,[.12,.03,.02],[1.],eps=eps)

    def test_OPT_03_metric_and_constraint_configuration(self):
        for kw in ({"W":np.array([[-1.]])},{"regularization":-1},{"entropy_weight":math.nan},
                   {"entropy_budget":-.01},{"trust_radius":-.1}):
            with self.assertRaises(s.ContractError):s.reconstruct(s.D2,[.12,.03,.02],[.1],**kw)

    def test_OPT_03_pressure_force_time_gauge_rejection(self):
        good=s.Convention()
        for bad in (s.Convention(pressure_gauge="zero_mean"),s.Convention(force_scheme="Guo_half_step"),
                    s.Convention(time_location="next_time"),s.Convention(units="SI"),
                    s.Convention(equation_of_state="different_cs2")):
            with self.assertRaises(s.ContractError):
                s.reconstruct(s.D2,[.12,.03,.02],[.1],convention=bad,expected_convention=good)

    def test_OPT_03_flux_reconciliation_required_before_correction(self):
        f=np.array([.12,.03,.02]); fixed=np.array([-.2,.3,.04]); c=2.
        expected=s.normal_flux(s.D2,f,c)+fixed
        r=s.reconstruct(s.D2,f,[.1],expected_flux=expected,fixed_flux=fixed,lattice_speed=c)
        self.optimal(r)
        expected[1]+=.001
        with self.assertRaises(s.ContractError):
            s.reconstruct(s.D2,f,[.1],expected_flux=expected,fixed_flux=fixed,lattice_speed=c)

    def test_OPT_03_equilibrium_fixed_point_all_objectives(self):
        for st in (s.D2,s.D27):
            f=st.weights.copy()
            for kw in ({},{"entropy_weight":.1},{"regularization":1.},
                       {"entropy_budget":.001},{"trust_radius":.1}):
                r=s.reconstruct(st,f,st.B@f+100.,accepted_equilibrium=f,**kw)
                self.assertEqual(r.status,"EQUILIBRIUM"); assert_array_equal(r.populations,f)
                self.assertEqual(r.diagnostics["kkt"]["status"],"NOT_APPLICABLE")

    def test_OPT_03_near_equilibrium_is_not_silently_bypassed(self):
        eq=s.D2.weights.copy(); f=eq+s.D2.N[:,0]*1e-7
        r=s.reconstruct(s.D2,f,[.09],accepted_equilibrium=eq)
        self.optimal(r); self.assertNotEqual(r.status,"EQUILIBRIUM")

    def test_OPT_03_deterministic_solver_failure(self):
        f=F27
        for _ in range(3):
            r=s.reconstruct(s.D27,f,TARGET27,maxiter=0)
            self.assertEqual(r.status,"FALLBACK"); assert_array_equal(r.populations,f)
        with patch("s7_reference.minimize",side_effect=RuntimeError("injected candidate failure")):
            r=s.entropy_minimum(s.D27,f)
            self.assertEqual(r.status,"FALLBACK"); assert_array_equal(r.populations,f)

    def test_OPT_03_false_solver_success_is_rejected(self):
        class BadResult:
            success=True; x=np.full(6,math.nan); message="false success"; nit=1
        with patch("s7_reference.minimize",return_value=BadResult()):
            r=s.entropy_minimum(s.D27,F27)
            self.assertEqual(r.status,"FALLBACK"); assert_array_equal(r.populations,F27)

    def test_OPT_03_zero_trust_and_zero_mass(self):
        r=s.reconstruct(s.D27,F27,TARGET27,trust_radius=0)
        self.assertEqual(r.status,"SINGLETON"); assert_array_equal(r.populations,F27)
        r=s.reconstruct(s.D2,[0,0,0],[1])
        self.assertEqual(r.status,"SINGLETON"); assert_array_equal(r.populations,[0,0,0])

    def test_OPT_03_fp64_seeded_scale_invariants_d2(self):
        rng=np.random.default_rng(6402); accepted=0
        for _ in range(300):
            scale=10.**int(rng.integers(-250,251))
            f=rng.uniform(.05,.5,3)*scale
            r=s.reconstruct(s.D2,f,[float(rng.uniform(-.3,1.)*scale)])
            self.admissible(s.D2,f,r)
            accepted+=r.is_optimal
        self.assertGreaterEqual(accepted,295)

    def test_OPT_03_fp64_seeded_scale_invariants_d27(self):
        rng=np.random.default_rng(6427); accepted=0
        for exponent in (-250,-150,-25,0,25,150,250):
            for _ in range(4):
                f=rng.uniform(.03,.2,9)*10.**exponent
                target=s.D27.B@f+rng.normal(0,.12,6)*10.**exponent
                r=s.reconstruct(s.D27,f,target,regularization=.01)
                self.admissible(s.D27,f,r); accepted+=r.is_optimal
        self.assertGreaterEqual(accepted,27)

    def test_OPT_03_fp64_subnormal_fail_closed(self):
        for st in (s.D2,s.D27):
            f=np.full(len(st.weights),math.ulp(0.))
            r=s.reconstruct(st,f,st.B@f)
            self.admissible(st,f,r)

    def test_OPT_03_tiny_positive_entropy_budget_is_not_singleton(self):
        for st in (s.D2,s.D27):
            f=st.weights.copy()
            for budget in (1e-16,1e-30):
                r=s.reconstruct(st,f,st.B@f+.3,entropy_budget=budget)
                self.assertNotEqual(r.status,"ENTROPY_STATIONARY_BASELINE")
                self.admissible(st,f,r)
                if r.is_optimal:
                    self.assertLessEqual(s.entropy_difference(r.populations,f,st.weights),budget+r.diagnostics["entropy_budget_tolerance"])

    def test_OPT_03_underflow_does_not_invent_exposed_face(self):
        f=np.full(9,1e-100); f[0]=1e300
        r=s.reconstruct(s.D27,f,s.D27.B@f)
        self.assertEqual(r.status,"FALLBACK")
        self.assertIn("normalization",r.reason)
        assert_array_equal(r.populations,f)

    def test_OPT_03_normalization_does_not_collapse_positive_floor_slack(self):
        eps=1e-249; f=np.array([np.nextafter(eps,math.inf),eps,eps])
        self.assertGreater((f[0]-eps)/2,0.)
        r=s.reconstruct(s.D2,f,[sum(f)],eps=eps)
        self.assertEqual(r.status,"FALLBACK")
        self.assertIn("normalization",r.reason)
        assert_array_equal(r.populations,f)

    def test_OPT_03_exact_entropy_derivative_below_extension_threshold(self):
        # The candidate generator may use an extension, its final certificate
        # must retain the actual logarithm at every positive population.
        f=np.full(9,.1); f[0]=1e-150; S=math.fsum(f); p=f/S
        K,T,allowed=s._directions(s.D27,f,0.)
        prob=s._Problem(s.D27,f,S,0.,p,K,T,allowed,s.D27.B,s.D27.B@p,
                        np.zeros((6,6)),1.,0.,None,None,False)
        exact=K.T@(np.log(p)-np.log(s.D27.weights)+1)
        assert_allclose(prob.exact_entropy_grad(p),exact,rtol=0,atol=1e-13)
        self.assertGreater(np.linalg.norm(prob.entropy_grad_hess(np.zeros(6))[0]-exact),1.)

    def test_OPT_03_entropy_difference_tracks_mass_drift(self):
        old=np.array([1e150,2e150,3e150]); new=old.copy(); new[0]=np.nextafter(new[0],math.inf)
        delta=s.entropy_difference(new,old,s.D2.weights)
        self.assertGreater(delta,0.)
        # First-order formula is exact within O(delta^2/f), far below FP64
        # resolution here. This catches omitted log(S)*mass-drift terms.
        expected=(new[0]-old[0])*(math.log(old[0])-math.log(s.D2.weights[0])+1)
        self.assertLess(abs(delta/expected-1),2e-15)

    def test_OPT_03_float32_inputs_compute_in_float64(self):
        f=np.array([.12,.03,.02],dtype=np.float32)
        r=s.reconstruct(s.D2,f,[.08]); self.optimal(r)
        self.assertEqual(r.populations.dtype,np.dtype("float64"))
        self.admissible(s.D2,f,r)

    def test_OPT_03_immutable_conserved_target_cannot_be_repaired(self):
        f=F27; B=np.vstack([s.D27.C[0],s.D27.B]); target=B@f; target[0]+=.5
        r=s.reconstruct(s.D27,f,target,B=B); self.optimal(r)
        self.assertAlmostEqual(r.diagnostics["target_residual"][0],-.5,places=14)
        assert_allclose(r.populations,f,atol=3e-15,rtol=0)

    def test_OPT_04_positive_conservative_smooth_amplification(self):
        eq=np.ones(9); delta=1e-6; n=s.D27.N[:,0]
        f=eq+delta*n; target=s.D27.B@f+np.array([3*delta,0,0,0,0,0])
        r=s.reconstruct(s.D27,f,target,accepted_equilibrium=eq); self.optimal(r)
        self.admissible(s.D27,f,r)
        self.assertAlmostEqual(np.linalg.norm(r.populations-eq)/np.linalg.norm(f-eq),4.,places=8)
        zero=s.reconstruct(s.D27,eq,s.D27.B@eq,accepted_equilibrium=eq)
        assert_array_equal(zero.populations,eq)

    def test_OPT_04_entropy_bound_not_energy_norm_bound(self):
        # A local H budget is checked; this test asserts no global stability
        # certificate is present in any Result.
        r=s.reconstruct(s.D27,F27,TARGET27,entropy_budget=0.,eps=1e-8)
        self.optimal(r)
        self.assertLessEqual(r.diagnostics["entropy_change"],3e-14)
        self.assertEqual(r.diagnostics["scope"],"isolated_algebra")
        self.assertNotIn("coupled_stability",r.diagnostics)


if __name__ == "__main__":
    unittest.main(verbosity=2)
