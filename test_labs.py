import unittest
from labs import acid,heat,analyze

class LabResults(unittest.TestCase):
    def test_dilution(self):
        d=analyze(acid,acid)
        self.assertAlmostEqual(d['metrics']['Pearson r'],.999595,6)
        self.assertAlmostEqual(d['metrics']['Ka (mol/L)'],4.2416e-5,9)
    def test_reynolds(self):
        d=analyze(heat,heat)
        self.assertEqual(len(d['rows']),1209)
        self.assertAlmostEqual(d['metrics']['H (kJ/mol)'],32.86,2)
        self.assertAlmostEqual(d['metrics']['C (J/K)'],938,0)
        self.assertAlmostEqual(d['lines'][0][3],.01022971,8)
        changed=analyze(heat,dict(heat,params=dict(heat['params'],mass_g=6.695)))
        self.assertAlmostEqual(changed['metrics']['H (kJ/mol)'],16.43,2)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            analyze(heat,dict(heat,params=dict(heat['params'],AB2=24)))
        with self.assertRaises(ValueError):
            analyze(acid,dict(rows=[[0,1],[1,2],[2,3]]))

if __name__=='__main__':unittest.main()
