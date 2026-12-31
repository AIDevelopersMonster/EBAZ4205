import unittest,tempfile,zipfile,json
from copy import deepcopy
import ebaz_editor as e
from pathlib import Path
d=e.d

class EditorTests(unittest.TestCase):
    def setUp(self):
        self.n,self.r,self.c=d.load(d.SAMPLE)[0]
    def test_sample(self):
        self.assertEqual(len(self.n),60)
        self.assertEqual(self.r,[[0xf2fe000,12288]])
        self.assertEqual(self.n['/pmu']['interrupt-parent'],'00000003')
    def test_roundtrip(self):
        self.assertEqual(d.parse_blob(e.build(self.n,self.r,self.c)),(self.n,self.r,self.c))
        self.assertEqual(d.parse_dts(d.source(self.n,self.r,self.c)),(self.n,self.r,self.c))
    def test_change(self):
        n=deepcopy(self.n)
        n['/']['model']=b'KonSol EBAZ4205\0'.hex()
        a,r,c=d.parse_blob(e.build(n,self.r,self.c))
        self.assertEqual(len(d.changes(self.n,a)),1)
        self.assertEqual((a,r,c),(n,self.r,self.c))
    def test_bad_reference(self):
        for p in ('/fixedregulator@0','/amba/interrupt-controller@f8f01000'):
            n=deepcopy(self.n);del n[p]
            with self.assertRaises(ValueError):e.build(n,self.r,self.c)
    def test_alias(self):
        del self.n['/amba_pl/serial@42c00000']
        with self.assertRaises(ValueError):e.build(self.n,self.r,self.c)
    def test_zip(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'dt.zip'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('devicetree/base/compatible',b'abc\0')
                z.writestr('devicetree/base/pmu/name',b'pmu\0')
                z.writestr('devicetree/base/pmu/flag',b'')
            self.assertEqual(d.load(p)[0][0]['/pmu'],{'flag':''})
            with zipfile.ZipFile(p,'a') as z:z.writestr('devicetree/base/../bad',b'x')
            with self.assertRaises(ValueError):d.load(p)
    def test_json(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.json'
            p.write_text(json.dumps(dict(schema='konsol-editor-1',nodes=self.n,base=self.n,reserve=self.r,cpu=0,origin='DTS')))
            self.assertEqual(d.load(p),((self.n,self.r,0),self.n,'DTS'))
    def test_malformed(self):
        b=e.build(self.n,self.r,self.c)
        for s in [b[:39],b[:-1],bytes(len(b))]:
            with self.assertRaises(ValueError):d.parse_blob(s)
        for s in ['/dts-v1/; / { x = <&missing>; };','/dts-v1/; / { x = <0x100000000>; };']:
            with self.assertRaises(ValueError):d.parse_dts(s)
    def test_forms(self):
        n={'/':{'flag':'','bytes':'010203','number':'00000002','strings':'41004200'}}
        self.assertEqual(d.parse_dts(d.source(n,[],0))[0],n)
