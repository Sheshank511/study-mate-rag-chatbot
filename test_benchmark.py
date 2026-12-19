import unittest
from benchmark import metrics


class BenchmarkTests(unittest.TestCase):
    def test_partial(self):
        self.assertEqual(metrics([7, 2, 3, 4], [2, 6]), (1, .5, .5))

    def test_cutoff(self):
        self.assertEqual(metrics([7, 2, 3, 4, 6], [6]), (0, 0, 0))

    def test_no_results(self):
        self.assertEqual(metrics([], [6]), (0, 0, 0))
