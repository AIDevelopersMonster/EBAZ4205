import unittest
from unittest.mock import patch
import clock_tree as t
import ebaz_dt
import ebaz_ssh

class Clock18(unittest.TestCase):
    def setUp(self):
        self.s,self.n,_=t.demo()
        self.a=t.analyze(self.s,self.n)
        self.r=self.a['rows']

    def test_numbers(self):
        self.assertEqual(len(self.r),48)
        for i,mhz in [(3,666.666),(7,355.5552),(8,533.3328),(9,10.15872),(15,124.999875),(16,24.999975),(30,111.111)]:
            self.assertAlmostEqual(self.r[i]['mhz'],mhz)
        self.assertEqual(self.r[30]['state'],'ON')
        self.assertEqual(self.r[31]['state'],'OFF')
        self.assertEqual(self.r[13]['parent'],'EMIO')
        self.assertIsNone(self.r[13]['mhz'])

    def test_links(self):
        self.assertEqual([(l['id'],l['pin']) for l in self.a['links'] if l['path'].endswith('ethernet@e000b000')],[(30,'pclk'),(30,'hclk'),(13,'tx_clk')])
        self.assertIn('cpu_6or4x',ebaz_dt.decode(self.n,'/cpus/cpu@0','clocks'))
        self.assertIn('666.665',self.a['opp'])
        self.assertFalse(self.a['warnings'])

    def test_bad(self):
        self.n['/cpus/cpu@0']['clocks']='00000001'
        self.assertTrue(t.analyze(self.s,self.n)['warnings'])
        self.n[t.CLK]['reg']='00000000'
        with self.assertRaises(ValueError):t.profile(self.n)

    def test_ssh(self):
        raw=''.join(a+' '+v+'\n' for a,v in self.s['registers'].items())
        with patch.object(ebaz_dt,'capture',return_value={'nodes':self.n}),patch.object(ebaz_ssh,'run',return_value=raw.encode()) as run:
            s,n,_=t.capture(('host','root','file'))
            self.assertEqual(s['ps_clk_hz'],33333300)
            self.assertEqual(self.r,t.analyze(s,n)['rows'])
            run.return_value=b''
            with self.assertRaises(ValueError):t.capture(('host','root','file'))
