import unittest
import ebaz_explorer as x
from ebaz_gui import App

class ExplorerTest(unittest.TestCase):
    def setUp(self):
        self.s=x.dt.read_snapshot(x.SAMPLE)
        self.nodes=self.s["nodes"]
        self.h=x.dt.phandles(self.nodes)[0]

    def test_snapshot(self):
        self.assertTrue(hasattr(App,"open_explorer"))
        self.assertEqual(len(self.nodes),60)
        self.assertEqual(sum(map(len,self.nodes.values())),418)
        for p in self.nodes:
            for k in self.nodes[p]:
                v,refs=x.display(self.nodes,p,k,self.h)
                self.assertTrue(all(t in self.nodes for t in refs))
                x.dump(x.dt.raw(self.nodes,p,k))
    def test_pmu(self):
        v,refs=x.display(self.nodes,"/pmu","interrupts",self.h)
        self.assertIn("INTID 37",v)
        self.assertIn("INTID 38",v)
        self.assertEqual(refs,["/amba/interrupt-controller@f8f01000"])
        self.assertEqual(x.dt.bindings(self.s)["/pmu"][0]["driver"],"armv7-pmu")
    def test_navigation(self):
        for p,k,end in [("/pmu","interrupt-parent","interrupt-controller@f8f01000"),("/cpus/cpu@0","cpu0-supply","fixedregulator@0"),("/cpus/cpu@1","clocks","clkc@100"),("/aliases","serial0","serial@e0001000")]:
            self.assertTrue(x.links(self.nodes,p,k,self.h)[0].endswith(end))
        self.assertFalse(x.links(self.nodes,"/pmu","interrupt-parent",{}))
    def test_incomplete(self):
        self.s["nodes"]["/pmu"]["reg"]="00"
        with self.assertRaises(ValueError):x.dt.validate(self.s)
    def test_search(self):
        self.assertIn(("/pmu",None),list(x.search(self.nodes,"PMU")))
        self.assertIn(("/fixedregulator@0","regulator-name"),list(x.search(self.nodes,"vccpint")))
