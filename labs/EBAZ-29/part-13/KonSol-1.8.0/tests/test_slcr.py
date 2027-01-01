from pathlib import Path
import gzip, tempfile, subprocess, unittest, os
import ebaz_slcr as s
from ebaz_session import PromptDetector

def fixture(root):
    d=root/'sys/firmware/devicetree/base'
    nodes=s.offline(s.ROOT/'dt/ebaz4205-v1.2.dtb')
    for name,node in nodes['nodes'].items():
        path=d/'amba'/s.PARENT
        if name!=s.PARENT:path=path/name
        path.mkdir(parents=True,exist_ok=True)
        for key,val in node.items():
            (path/key).write_bytes(bytes.fromhex(val))
        p=root/'sys/bus/platform/devices'/('.'.join(reversed(name.split('@'))))
        p.mkdir(parents=True)
        (p/'of_node').symlink_to(path)
        if name in ('rstc@200','pinctrl@700'):
            (p/'driver').symlink_to('/drivers/'+('reset_zynq' if name=='rstc@200' else 'zynq-pinctrl'))
    (d/'model').write_bytes(nodes['model'].encode()+b'\0')
    proc=root/'proc'
    (proc/'sys/kernel').mkdir(parents=True)
    (proc/'sys/kernel/hostname').write_text('zedboard-zynq7\n')
    (proc/'vmallocinfo').write_text('0xd0802000-0xd0804000    8192 of_iomap+0x2c/0x34 phys=f8000000 ioremap\n0xd0804000-0xd0806000    8192 of_syscon_register+0x90/0x1cc phys=f8000000 ioremap\n')
    (proc/'config.gz').write_bytes(gzip.compress(b'CONFIG_REGMAP=y\nCONFIG_REGMAP_MMIO=y\nCONFIG_MFD_SYSCON=y\n# CONFIG_DEBUG_FS is not set\n'))
    def run(body):
        import re
        # Redirect all absolute board paths to this temporary fixture.
        body=re.sub(r'(?<![\w/])/(sys|proc)/',lambda m:str(root)+m[0],body)
        return subprocess.check_output(['sh','-s'],input=body,text=True)
    return run

class SLCR(unittest.TestCase):
    def setUp(self):
        self.d=s.offline(s.ROOT/'dt/ebaz4205-v1.2.dtb')
    def test_ranges(self):
        a=s.analyze(self.d)
        self.assertFalse(a['warnings'])
        self.assertEqual([r['end'] for r in a['rows']],[0xf80001ff,0xf8000247,0xf80008ff])
        self.assertTrue(all(r['va'] is None for r in a['rows']))
    def test_overlap(self):
        self.d['nodes']['rstc@200']['reg']='0000018000000048'
        self.assertIn('Пересечение',' '.join(s.analyze(self.d)['warnings']))
    def test_outside(self):
        self.d['nodes']['pinctrl@700']['reg']='00000f0000000200'
        self.assertIn('границей',' '.join(s.analyze(self.d)['warnings']))
    def test_link(self):
        self.d['nodes']['rstc@200']['syscon']='00000008'
        self.assertIn('rstc@200 • syscon',s.analyze(self.d)['warnings'])
    def test_missing_ranges(self):
        del self.d['nodes'][s.PARENT]['ranges']
        self.assertTrue(s.analyze(self.d)['warnings'])
    def test_prompts(self):
        for name in s.HOSTS:
            self.assertEqual(PromptDetector().feed((name+' login:').encode()),'linux-login')
            p=PromptDetector()
            p.feed(b'root@')
            self.assertEqual(p.feed((name+':~# ').encode()),'linux-root')
    def test_bad(self):
        with self.assertRaises(ValueError):s.parse('SLCR17\nHOST x')
        with self.assertRaises(ValueError):s.hostname_script('bad;echo')
    @unittest.skipUnless(os.name=='posix','local shell integration')
    def test_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=fixture(Path(tmp))
            d=s.parse(run(s.script()))
            self.assertEqual(d['bindings']['rstc@200'][1],'reset_zynq')
            self.assertIn('# CONFIG_DEBUG_FS is not set',d['config'])
            a=s.analyze(d)
            self.assertFalse(a['warnings'])
            self.assertEqual([r['va'] for r in a['rows']],[0xd0802100,0xd0804200,0xd0804700])
            for old,new in [('zedboard-zynq7','konsol'),('konsol','zedboard-zynq7')]:
                self.assertEqual(run(s.hostname_script(old)).strip(),'HOST_OK '+new)
                self.assertEqual(s.parse(run(s.script()))['host'],new)
