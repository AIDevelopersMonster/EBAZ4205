from audit import *
from copy import deepcopy
import unittest

class Checks(unittest.TestCase):
    def setUp(self):
        self.n=parse_blob((SRC/(ORDER[-1]+'.dtb')).read_bytes())[0]
    def rejects(self,p,k,v):
        self.n[p][k]=v
        with self.assertRaises((KeyError,ValueError)):
            links(self.n)
    def test_clock(self): self.rejects('/cpus/cpu@0','clocks','0000000100000030')
    def test_provider(self): self.rejects('/cpus/cpu@0','clocks','0000000300000003')
    def test_short(self): self.rejects('/cpus/cpu@0','clocks','00000001')
    def test_legacy(self): self.rejects(GIC,'linux,phandle','00000002')
    def test_alias(self): self.rejects('/aliases','serial0',b'/missing\0'.hex())
    def test_syscon(self): self.rejects(SLCR+'/rstc@200','syscon','00000001')
    def test_interrupt(self): self.rejects(MAC[0],'interrupts','00000000')
    def test_duplicate(self): self.rejects('/chosen','phandle','00000001')
    def test_supply(self): self.rejects('/cpus/cpu@0','cpu0-supply','00000004')
    def test_valid_but_changed(self):
        x=deepcopy(self.n)
        x['/cpus/cpu@0']['clocks']='0000000100000004'
        with self.assertRaises(ValueError): live(self.n,{'nodes':x})
if __name__=='__main__': unittest.main()
