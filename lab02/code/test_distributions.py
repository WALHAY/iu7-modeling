import math
import unittest

from distributions import (
    poisson_cdf, poisson_probabilities, poisson_probability,
    uniform_cdf, uniform_density, uniform_moments,
)


class DistributionTests(unittest.TestCase):
    def test_uniform_boundaries_and_moments(self):
        for x, density, cdf in [(-1, 0, 0), (0, 0.5, 0), (1, 0.5, 0.5), (2, 0.5, 1), (3, 0, 1)]:
            self.assertEqual(uniform_density(x, 0, 2), density)
            self.assertEqual(uniform_cdf(x, 0, 2), cdf)
        self.assertEqual(uniform_cdf(-math.inf, 0, 2), 0)
        self.assertEqual(uniform_cdf(math.inf, 0, 2), 1)
        self.assertEqual(uniform_moments(-1, 3), (1, 4 / 3))
        self.assertEqual(uniform_cdf(1.5, 0, 2) - uniform_cdf(0.5, 0, 2), 0.5)
        # Нормировка и моменты независимо проверяются интегрированием.
        step = 0.001
        x = [-2 + (i + 0.5) * step for i in range(6000)]
        self.assertAlmostEqual(sum(uniform_density(t, 0, 2) * step for t in x), 1)
        self.assertAlmostEqual(sum(t * uniform_density(t, 0, 2) * step for t in x), 1)
        variance = sum((t - 1) ** 2 * uniform_density(t, 0, 2) * step for t in x)
        self.assertAlmostEqual(variance, 1 / 3, delta=1e-6)

    def test_poisson_values_and_jumps(self):
        self.assertEqual(poisson_probability(-1, 4), 0)
        self.assertAlmostEqual(poisson_probability(4, 4), 0.19536681481316454)
        self.assertAlmostEqual(poisson_cdf(4, 4), 0.6288369351798735)
        self.assertEqual(poisson_cdf(4.99, 4), poisson_cdf(4, 4))
        self.assertEqual(poisson_cdf(-0.01, 4), 0)
        self.assertEqual(poisson_cdf(math.inf, 4), 1)
        for k in range(20):
            jump = poisson_cdf(k, 4) - poisson_cdf(k - 0.001, 4)
            self.assertAlmostEqual(jump, poisson_probability(k, 4))

    def test_poisson_normalization_and_moments(self):
        for lam in (1e-300, 0.1, 1, 4, 9, 800, 1000):
            with self.subTest(lam=lam):
                p = poisson_probabilities(lam, 1500)
                self.assertTrue(all(value >= 0 and math.isfinite(value) for value in p))
                self.assertAlmostEqual(math.fsum(p), 1, delta=1e-10)
                self.assertAlmostEqual(math.fsum(k * value for k, value in enumerate(p)), lam, delta=1e-7)
                variance = math.fsum((k - lam) ** 2 * value for k, value in enumerate(p))
                self.assertAlmostEqual(variance, lam, delta=1e-7)
                self.assertAlmostEqual(poisson_cdf(1e20, lam), 1, delta=1e-10)

    def test_invalid_parameters(self):
        for a, b in [(1, 1), (2, 1), (0, math.inf), (math.nan, 1)]:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                uniform_moments(a, b)
        for lam in (0, -1, 1001, math.inf, math.nan):
            with self.subTest(lam=lam), self.assertRaises(ValueError):
                poisson_probability(0, lam)
        with self.assertRaises(ValueError):
            poisson_probabilities(4, -1)
        with self.assertRaises(ValueError):
            uniform_cdf(math.nan, 0, 1)
        with self.assertRaises(ValueError):
            poisson_cdf(math.nan, 4)


if __name__ == "__main__":
    unittest.main()
