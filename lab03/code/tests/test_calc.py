import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from calc import make_generator, rk4_step, solve


class RungeKuttaTests(unittest.TestCase):
    """Independent checks against the exact two-state Markov solution."""

    rates = [[0, 2], [1, 0]]

    @staticmethod
    def exact(t):
        p0 = 1 / 3 + 2 / 3 * math.exp(-3 * t)
        return [p0, 1 - p0]

    def test_fourth_order_convergence(self):
        q = make_generator(self.rates)
        errors = []
        for steps in (10, 20):
            p = [1.0, 0.0]
            for _ in range(steps):
                p = rk4_step(q, p, 1 / steps)
            errors.append(abs(p[0] - self.exact(1)[0]))
        # Halving a step should reduce a fourth-order method's error by ~16.
        self.assertGreater(errors[0] / errors[1], 14)
        self.assertLess(errors[0] / errors[1], 20)

    def test_solver_trajectory_matches_exact_solution(self):
        ts, probabilities, _, _, _ = solve(self.rates, [1.0, 0.0], 1e-3, 0.3)
        for t, p in zip(ts, probabilities):
            for actual, expected in zip(p, self.exact(t)):
                # h=0.005 gives a maximum RK4 truncation error of ~1.05e-10.
                self.assertAlmostEqual(actual, expected, delta=2e-10)
            self.assertAlmostEqual(sum(p), 1, delta=1e-12)
            self.assertGreaterEqual(min(p), 0)
            self.assertLessEqual(max(p), 1)

    def test_stationary_distribution_is_preserved(self):
        q = make_generator(self.rates)
        initial = [1 / 3, 2 / 3]
        p = initial.copy()
        for _ in range(100):
            p = rk4_step(q, p, 0.005)
        for actual, expected in zip(p, initial):
            self.assertAlmostEqual(actual, expected, delta=1e-14)


if __name__ == "__main__":
    unittest.main()
