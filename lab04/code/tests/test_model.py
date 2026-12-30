import sys
import unittest
from dataclasses import replace
from math import exp
from pathlib import Path
from statistics import mean, pvariance
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import Params, Sim, collect_max_queues, percentile, simulate_delta_t, simulate_event


METHODS = (simulate_delta_t, simulate_event)


class ModelTests(unittest.TestCase):
    def test_direct_service_never_counts_as_waiting(self):
        p = Params(a=2, b=2, T=5, dt=.25, ret=0)
        with patch.object(Sim, "poisson", return_value=1):
            for simulate in METHODS:
                r = simulate(p)
                self.assertEqual((r.generated, r.processed, r.max_queue, r.avg_wait), (2, 2, 0, 0))
                self.assertEqual(r.util, .4)

    def test_last_partial_step_and_horizon_shorter_than_step(self):
        for dt in (.5, 2):
            p = Params(a=1.2, b=1.2, T=1.25, dt=dt, ret=0)
            with patch.object(Sim, "poisson", return_value=10):
                r = simulate_delta_t(p)
                self.assertEqual((r.generated, r.processed, r.max_queue, r.util), (1, 0, 0, 0))
                self.assertAlmostEqual(simulate_event(p).util, .05 / 1.25)

    def test_step_utilization_includes_rounding_and_clips_active_service(self):
        p = Params(a=2, b=2, T=4.75, dt=.9, ret=0)
        with patch.object(Sim, "poisson", return_value=1):
            self.assertAlmostEqual(simulate_delta_t(p).util, 2.05 / 4.75)
            self.assertAlmostEqual(simulate_event(p).util, 1.75 / 4.75)

    def test_fifo_feedback_and_ties_at_full_buffer(self):
        p = Params(a=1, b=1, cap=1, ret=1, T=3, dt=1)
        with patch.object(Sim, "poisson", return_value=2):
            for simulate in METHODS:
                # t=1: обслуживание; t=2: ожидание; t=3: возврат теряется,
                # первый ожидающий идёт в аппарат, новое поступление занимает место.
                r = simulate(p)
                self.assertEqual((r.generated, r.processed, r.returned, r.lost), (3, 1, 1, 1))
                self.assertEqual((r.max_queue, r.avg_wait), (1, .5))
                self.assertAlmostEqual(r.util, 2/3)

    def test_zero_duration_repeats_complete_at_the_same_time(self):
        p = Params(a=1, b=1, cap=1, ret=1, T=2, dt=1)
        for simulate in METHODS:
            with self.subTest(method=simulate.__name__), patch.object(
                Sim, "poisson", side_effect=[0, 1, 0, 1]
            ):
                r = simulate(p)
                self.assertEqual((r.generated, r.processed, r.returned, r.lost), (2, 3, 3, 0))
                self.assertEqual((r.max_queue, r.avg_wait, r.util), (1, 0, .5))

    def test_service_past_fractional_horizon_does_not_finish(self):
        p = Params(a=.4, b=.4, lam=100, T=1.4, dt=.2, ret=0)
        for simulate in METHODS:
            r = simulate(p)
            self.assertEqual((r.generated, r.processed, r.max_queue), (3, 0, 2))
            self.assertAlmostEqual(r.util, (1.4 - .4) / 1.4)

    def test_same_arrival_stream_and_small_step_convergence(self):
        p = Params(T=100, ret=.35, seed=9)
        exact = simulate_event(p)
        grid = simulate_delta_t(replace(p, dt=.0001))
        self.assertEqual((grid.generated, grid.processed, grid.returned, grid.max_queue),
                         (exact.generated, exact.processed, exact.returned, exact.max_queue))
        self.assertAlmostEqual(grid.avg_wait, exact.avg_wait, delta=.003)
        self.assertAlmostEqual(grid.util, exact.util, delta=.001)
        self.assertEqual(simulate_delta_t(replace(p, dt=7)).generated, exact.generated)

    def test_capacity_observed_in_unbounded_runs_is_necessary_and_sufficient(self):
        p = Params(a=2, b=4, lam=2.7, ret=.2, dt=.05)
        for simulate in METHODS:
            maxima = collect_max_queues(simulate, p, 12)
            limit = max(maxima)
            for i in range(len(maxima)):
                self.assertEqual(simulate(replace(p, cap=limit, seed=i)).lost, 0)
            i = maxima.index(limit)
            self.assertGreater(simulate(replace(p, cap=limit-1, seed=i)).lost, 0)

    def test_poisson_moments_and_zero_probability(self):
        p = Params(lam=4)
        sim = Sim(p)
        sample = [sim.poisson() for _ in range(20000)]
        self.assertAlmostEqual(mean(sample), p.lam, delta=.05)
        self.assertAlmostEqual(pvariance(sample), p.lam, delta=.12)
        self.assertAlmostEqual(sample.count(0) / len(sample), exp(-p.lam), delta=.004)

    def test_invalid_parameters_and_percentile(self):
        for args in (dict(a=0, b=0), dict(a=3, b=1), dict(lam=-1), dict(lam=0),
                     dict(dt=0), dict(T=-1), dict(ret=1.01), dict(cap=-1)):
            with self.assertRaises(ValueError):
                Params(**args)
        self.assertEqual(percentile([8, 4, 6, 6], 75), 6)
        self.assertEqual(percentile([8, 4, 6, 6], 100), 8)


if __name__ == "__main__":
    unittest.main()
