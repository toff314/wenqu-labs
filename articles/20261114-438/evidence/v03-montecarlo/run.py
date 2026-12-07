"""
Monte Carlo: on-target efficiency vs off-target risk at population scale.

Model
-----
A therapeutic edit is applied to N cells. Each cell:
  * is edited on-target with probability p_on (efficiency);
  * independently suffers an off-target edit with probability p_off.
We ask: at realistic N, how many cells carry an unintended edit?
This is a counting argument, not a biological model -- it shows why
"99.9% specific" is not a reassuring number at 1e11 cells.
"""
import random

random.seed(42)


def simulate(n_cells, p_on, p_off, trials=5):
    on_hits = 0
    off_hits = 0
    any_off = 0
    for _ in range(trials):
        on = sum(1 for _ in range(n_cells) if random.random() < p_on)
        off = sum(1 for _ in range(n_cells) if random.random() < p_off)
        on_hits += on
        off_hits += off
        any_off += 1 if off > 0 else 0
    return on_hits / trials, off_hits / trials, any_off / trials


def analytic(n_cells, p_on, p_off):
    return n_cells * p_on, n_cells * p_off


def main():
    print("=" * 68)
    print("EDIT A POPULATION: on-target vs off-target at scale")
    print("=" * 68)
    scenarios = [
        ("1e6  cells, p_on=0.90, p_off=1e-5", 1_000_000, 0.90, 1e-5),
        ("1e8  cells, p_on=0.90, p_off=1e-5", 100_000_000, 0.90, 1e-5),
        ("1e11 cells, p_on=0.90, p_off=1e-5", 100_000_000_000, 0.90, 1e-5),
        ("1e11 cells, p_on=0.90, p_off=1e-7", 100_000_000_000, 0.90, 1e-7),
    ]
    for label, n, p_on, p_off in scenarios:
        on, off = analytic(n, p_on, p_off)
        print("%s" % label)
        print("  expected on-target cells : %.3e" % on)
        print("  expected off-target cells: %.3e" % off)
        print("  ratio off/on             : %.3e" % (off / on))
        print()

    # Small-N Monte Carlo sanity check of the analytic expectation.
    on, off, any_off = simulate(200_000, 0.90, 1e-5, trials=3)
    print("Monte Carlo (200k cells, 0.90, 1e-5), mean over 3 trials:")
    print("  on-target  = %.0f (analytic %.0f)" % (on, 200_000 * 0.90))
    print("  off-target = %.1f (analytic %.1f)" % (off, 200_000 * 1e-5))
    print("  trials with >=1 off-target cell: %.2f/3" % any_off)


if __name__ == "__main__":
    main()
