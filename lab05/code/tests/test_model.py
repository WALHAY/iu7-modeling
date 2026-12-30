import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import Interval, Params, simulate


class CenterTests(unittest.TestCase):
    def test_single_request_goes_straight_to_free_resources_and_finishes(self):
        p = Params(clients=1, arrival=Interval(3), operators=(Interval(5),) * 3,
                   computers=(7, 7))
        r = simulate(p, (0, 0))
        self.assertEqual((r.by_operator, r.completed, r.end_time), ((1, 0, 0), (1, 0), 15))
        self.assertEqual((r.peak_waiting, r.overflow), ((0, 0), (0, 0)))

    def test_operator_priority_and_refusal(self):
        p = Params(clients=4, arrival=Interval(1), operators=(Interval(10),) * 3,
                   computers=(1, 1))
        r = simulate(p)
        self.assertEqual(r.refused, 1)
        self.assertEqual((r.by_operator, r.completed), ((1, 1, 1), (2, 1)))
        fast_third = replace(p, clients=1, operators=(Interval(5), Interval(5), Interval(2)))
        self.assertEqual(simulate(fast_third).by_operator, (0, 0, 1))

    def test_operator_and_computer_release_before_arrival_at_same_time(self):
        p = Params(clients=3, arrival=Interval(5), operators=(Interval(5),) * 3,
                   computers=(5, 5))
        r = simulate(p, (0, 0))
        self.assertEqual((r.by_operator, r.completed, r.refused), ((3, 0, 0), (3, 0), 0))
        self.assertEqual((r.peak_waiting, r.overflow, r.end_time), ((0, 0), (0, 0), 25))

    def test_waiting_excludes_request_in_service(self):
        p = Params(clients=3, arrival=Interval(1), operators=(Interval(1),) * 3,
                   computers=(10, 10))
        self.assertEqual(simulate(p).peak_waiting, (2, 0))
        limited = simulate(p, (1, 0))
        self.assertEqual((limited.completed, limited.overflow, limited.refused), ((2, 0), (1, 0), 0))

    def test_peaks_are_sufficient_and_minimal_for_each_observed_run(self):
        for seed in range(20):
            p = Params(seed=seed)
            baseline = simulate(p)
            self.assertEqual(baseline, simulate(p, baseline.peak_waiting))
            self.assertEqual(baseline.arrived, baseline.refused + sum(baseline.completed))
            self.assertEqual(baseline.completed, (sum(baseline.by_operator[:2]), baseline.by_operator[2]))
            for i, peak in enumerate(baseline.peak_waiting):
                if peak:
                    caps = list(baseline.peak_waiting)
                    caps[i] -= 1
                    limited = simulate(p, caps)
                    self.assertGreater(limited.overflow[i], 0)
                    self.assertEqual(limited.refused, baseline.refused)
                    self.assertEqual(sum(limited.completed) + sum(limited.overflow) + limited.refused, p.clients)


if __name__ == "__main__":
    unittest.main()
