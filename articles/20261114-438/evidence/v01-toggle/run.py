"""
Genetic toggle switch (Gardner, Cantor & Collins, Nature 2000) -- ODE model.

Two repressors u and v mutually inhibit each other:
    du/dt = alpha1 / (1 + v**n) - u
    dv/dt = alpha2 / (1 + u**n) - v

Claim under test: mutual repression alone does NOT guarantee bistability.
The Hill coefficient n (cooperativity) must exceed a threshold.
We report the number of stable fixed points for n = 1, 2, 3 at alpha1 = alpha2 = 5.
"""
import numpy as np
from scipy.optimize import fsolve

ALPHA = 5.0


def rhs_vec(z, n):
    x, y = z
    return np.array([
        ALPHA / (1.0 + y ** n) - x,
        ALPHA / (1.0 + x ** n) - y,
    ])


def rhs(x, y, n):
    return rhs_vec([x, y], n)


def jac(x, y, n):
    # derivatives of the two rhs components
    d1dx = -1.0
    d1dy = -ALPHA * n * y ** (n - 1) / (1.0 + y ** n) ** 2
    d2dx = -ALPHA * n * x ** (n - 1) / (1.0 + x ** n) ** 2
    d2dy = -1.0
    return np.array([[d1dx, d1dy], [d2dx, d2dy]])


def stable(x, y, n):
    J = jac(x, y, n)
    eig = np.linalg.eigvals(J)
    return np.all(np.real(eig) < 0), eig


def find_fixed_points(n, grid=25):
    """Scan a grid of initial guesses, collect unique fixed points."""
    pts = []
    for x0 in np.linspace(0.01, 6.0, grid):
        for y0 in np.linspace(0.01, 6.0, grid):
            sol, info, ier, _ = fsolve(rhs_vec, [x0, y0], args=(n,), full_output=True)
            if ier == 1 and np.all(np.abs(rhs(sol[0], sol[1], n)) < 1e-9):
                if sol[0] > -1e-6 and sol[1] > -1e-6:
                    if not any(np.allclose(sol, p, atol=1e-5) for p in pts):
                        pts.append(sol)
    return [p for p in pts if p[0] >= 0 and p[1] >= 0]


def main():
    print("=" * 64)
    print("GENETIC TOGGLE SWITCH -- bistability vs Hill coefficient n")
    print("alpha1 = alpha2 = %.1f" % ALPHA)
    print("=" * 64)
    for n in (1, 2, 3, 4):
        pts = find_fixed_points(n)
        stable_pts = []
        for p in sorted(pts, key=lambda z: z[0]):
            ok, eig = stable(p[0], p[1], n)
            tag = "STABLE" if ok else "unstable"
            print("n=%d fixed point (u=%.4f, v=%.4f) %s eig=%s"
                  % (n, p[0], p[1], tag, np.round(eig, 3)))
            if ok:
                stable_pts.append(p)
        print("  -> stable fixed points: %d  %s\n"
              % (len(stable_pts), "BISTABLE" if len(stable_pts) >= 2 else "MONOSTABLE"))


if __name__ == "__main__":
    main()
