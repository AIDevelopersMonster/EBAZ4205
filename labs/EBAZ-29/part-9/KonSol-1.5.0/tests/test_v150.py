import unittest,tempfile
from unittest.mock import patch
from pathlib import Path
import ebaz_dt as dt,ebaz_dtree as d,ebaz_paths as paths
from ebaz_editor import Editor,build
from ebaz_dt_gui import DtWindow
from types import SimpleNamespace as NS
R='/fixedregulator@0'
P='/cpus/cpu@0'
K='cpu0-supply'
class Release(unittest.TestCase):
 def setUp(self):
    self.n,self.r,self.c=d.load(Path(d.SAMPLE).parents[1]/'dt/ebaz4205-v1.1.dtb')[0]
 def test_dt03(self):
    n,q=d.rename_node(self.n,R,'regulator-vccpint')
    self.assertEqual(dt.supply_target(n,P,K),q)
    self.assertEqual(self.n[R],n[q])
    self.assertEqual(d.parse_blob(build(n,self.r,self.c)),(n,self.r,self.c))
    self.assertEqual(d.parse_dts(d.source(n,self.r,self.c)),(n,self.r,self.c))
 def test_undo(self):
    e=Editor.__new__(Editor);e.n=self.n;e.history=[];e.path=R;e.key=lambda:None;e.redraw=lambda *args:None
    e.commit(*d.rename_node(e.n,R,'regulator-vccpint'))
    e.undo();self.assertIn(R,e.n)
 def test_invalid(self):
    for name in ('cpus','..','a/b','x y',''):
        with self.assertRaises(ValueError):d.rename_node(self.n,R,name)
    with self.assertRaises(ValueError):d.rename_node(self.n,'/','test')
 def test_paths(self):
    n=self.n;n[R+'/sub']={}
    n['/aliases']['r']=(R+'/sub\0').encode().hex()
    n['/chosen']['stdout-path']=(R+':9600\0').encode().hex()
    m,q=d.rename_node(n,R,'new')
    self.assertIn(q+'/sub',m)
    self.assertEqual(dt.raw(m,'/aliases','r'),b'/new/sub\0')
    self.assertEqual(dt.raw(m,'/chosen','stdout-path'),b'/new:9600\0')
 def test_units(self):
    self.assertIn('VCCPINT',dt.decode(self.n,P,K))
    self.assertIn('1000000 мкВ (1 В)',dt.decode(self.n,P,K))
    self.assertIn('1.05 В',dt.voltage(1050000))
 def test_broken(self):
    self.n[P][K]='ffffffff'
    self.assertIn('UNRESOLVED',dt.decode(self.n,P,K))
    self.assertTrue(d.issues(self.n))
 def test_jump(self):
    w=DtWindow.__new__(DtWindow);w.snap=dict(nodes=self.n);w.handles=dt.phandles(self.n)[0]
    w.props=NS(focus=lambda:'a');w.prop_by_id={'a':(P,K)}
    result=[];w.tabs=NS(select=result.append);w.nodes=NS(focus_set=lambda:None);w.select_path=result.append
    w.follow(NS(widget=w.props,keysym='Return'))
    self.assertEqual(result,[0,R])
 def test_diff(self):
    a=dict(nodes=self.n,source='test',captured_at='test',drivers=[])
    b=dict(a,nodes={**self.n,'/':dict(self.n['/'],model='4100')})
    self.assertIn('ETH125',dt.comparison_report(a,b))
    self.assertIn('4100',dt.comparison_report(a,b,True))
 def test_external(self):
    with tempfile.TemporaryDirectory() as tmp,patch.object(paths,'ROOT',Path(tmp)):
        paths.remember(Path(tmp)/'internal');self.assertFalse((Path(tmp)/'links').exists())
        paths.remember(Path(tmp).parent/'private.key',True)
        self.assertTrue(all('private.key' not in f.name for f in (Path(tmp)/'links').iterdir()))
