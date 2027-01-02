import unittest,hashlib,tempfile
from unittest.mock import patch
import regression as g
from regression import r

class Board(unittest.TestCase):
    def setUp(self):
        self.b=b=r.demo()
        b['dt']['source']=b['reset']['source']='Live Linux root'
        for p,d in [(r.ROOT,'reset_zynq'),('/pmu@f8891000','armv7-pmu'),('/amba/ethernet@e000b000','macb'),('/amba/serial@e0001000','xuartps'),('/amba/dmac@f8003000','dma-pl330')]:
            b['dt']['drivers'].append(dict(path=p,bus='platform',device=d,driver=d))
        b['linux']=dict(online='0-1',ram='00000000-0fffffff',root='jffs2',console='ttyPS0',carrier='1',speed='100',duplex='full',irq='54')
        self.sign()
    def sign(self):
        s=self.b['dt']
        s['content_sha256']=hashlib.sha256(r.dt.canonical_bytes(s['nodes'],s['drivers'])).hexdigest()
    def test_pass(self):
        self.assertEqual(g.evaluate(self.b),[])
    def test_drift(self):
        self.b['dt']['nodes']['/memory@0']['reg']='0000000008000000'
        self.b['dt']['drivers'].pop()
        self.b['linux']['online']='0'
        self.b['reset']['registers']['0xF8000214']='0x00000001'
        self.sign()
        self.assertEqual(len(g.evaluate(self.b)),4)
    def test_history(self):
        self.b['reset']['registers']['0xF8000258']='0x00400000'
        self.assertEqual(g.evaluate(self.b),[])
    def test_failure(self):
        with tempfile.TemporaryDirectory() as tmp,patch('reset_links.capture',side_effect=ValueError('SSH')):
            self.assertEqual(g.run(('localhost',),tmp)[0],'ERROR')
    def test_demo(self):
        self.assertTrue(g.evaluate(r.demo()))
