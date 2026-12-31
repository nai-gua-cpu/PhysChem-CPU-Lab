import unittest
from glycine import analyze, sample


class GlycineTests(unittest.TestCase):
    def test_example(self):
        result = analyze(dict(sample, scale=0.9))
        self.assertEqual(len(result['rows']), 24)
        self.assertEqual(result['relative'][0], [0, 0])
        self.assertAlmostEqual(result['relative'][2][1], 104.329, places=3)
        self.assertAlmostEqual(result['rows'][0]['scaled_cm1'], sample['peaks'][0][0]*0.9)

    def test_invalid_data(self):
        for changes in [dict(scale=0), dict(peaks=[[-1, 2]]), dict(energies=[])]:
            with self.assertRaises(ValueError):
                analyze(dict(sample, **changes))
