import unittest
from check import HERE, compare

class Regression(unittest.TestCase):
    def setUp(self):
        self.n,self.b = [(HERE/(s+'-sample.dtb')).read_bytes() for s in ('nand','boot')]

    def test_reference(self):
        self.assertEqual(compare(self.n,self.b,'sample')['offsets'],[5476,5477])

    def test_changes(self):
        for i in [0,40,164,248+0x1564,9920]:
            with self.subTest(offset=i), self.assertRaises((ValueError,KeyError)):
                compare(self.n,self.b[:i]+bytes([self.b[i]^1])+self.b[i+1:],'sample')

    def test_truncated(self):
        with self.assertRaises(ValueError):
            compare(self.n[:-1],self.b,'sample')

    def test_profiles(self):
        with self.assertRaises(ValueError):
            compare(self.n,self.b,'board')

if __name__=='__main__':
    unittest.main()
