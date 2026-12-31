import unittest
from adsorption import analyze, example, page


class ResinTests(unittest.TestCase):
    def test_origin(self):
        result = analyze(example())
        self.assertAlmostEqual(result['calibration']['slope'], 8.1903846, 6)
        for r,qe,k2,linear,kid,n in zip(result['series'], [11.0852,20.0162],
                [.00417808,.00168734],[11.0561,20.0131],[.788126,1.477914],[5,0]):
            self.assertEqual(r['time'][-1],100)
            self.assertEqual(sum(r['extrapolated']),n)
            self.assertAlmostEqual(r['nonlinear']['qe'],qe,4)
            self.assertAlmostEqual(r['nonlinear']['k2'],k2,8)
            self.assertAlmostEqual(r['linear']['qe'],linear,4)
            self.assertAlmostEqual(r['diffusion']['slope'],kid,6)

    def test_invalid_mass(self):
        data=example()
        data['params'][4]=0
        with self.assertRaises(ValueError):
            analyze(data)

    def test_assets(self):
        self.assertIn('大孔树脂',page())
