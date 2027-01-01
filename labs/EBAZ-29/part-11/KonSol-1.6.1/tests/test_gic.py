import unittest, tempfile, subprocess, os
from pathlib import Path
import ebaz_gic as g

sample=(g.ROOT/'samples/gic.txt').read_text('ascii')
class GicTest(unittest.TestCase):
    def test_route(self):
        self.assertIn("ID  96",g.describe(sample))
        self.assertTrue(g.verdict(g.parse(sample)).startswith('PASS'))
    def test_bad_return(self):
        self.assertIn('ВНИМАНИЕ',g.verdict(g.parse(sample.replace('RESTORED 148 3','RESTORED 148 2'))))
    def test_missing(self):
        with self.assertRaises(ValueError):g.parse(sample.split('FRAME RESTORED')[0])
    def test_mixed(self):
        self.assertIn('REVIEW',g.verdict(g.parse(sample.replace('102 44','103 44'))))
    def test_na(self):
        self.assertIsNone(g.parse(sample.split('FRAME CPU1')[0].replace('0x01010101','NA'))[0]['target'])
    @unittest.skipUnless(os.name=='posix','shell integration')
    def test_shell(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            a='/sys/firmware/devicetree/base/amba/'
            n=a+'ethernet@e000b000'
            c=a+'interrupt-controller@f8f01000/'
            def put(path,data):
                p=root/path[1:]
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(data)
                return p
            for k,v in [(c+'compatible',b'arm,cortex-a9-gic\0'),(c+'reg',bytes.fromhex('f8f0100000001000f8f0010000000100')),
                        (c+'#interrupt-cells',(3).to_bytes(4,'big')),(c+'phandle',b'1234'),(a+'interrupt-parent',b'1234'),
                        (a+'ranges',b''),(n+'/interrupts',bytes.fromhex('000000000000001600000004')),
                        ('/sys/devices/system/cpu/online',b'0-1'),('/proc/interrupts',b'170: 10 8 GIC-0 54 Level eth0\n')]:
                put(k,v)
            put('/sys/class/net/eth0/device/of_node',b'').unlink()
            (root/'sys/class/net/eth0/device/of_node').symlink_to(root/n[1:])
            f=put('/proc/irq/170/smp_affinity',b'3')
            def run(test,fail=False,deny=False):
                body=g.script(test).replace('/sys/',td+'/sys/').replace('/proc/',td+'/proc/')
                mock='sleep(){ :; }\ndevmem(){ if [ "$(cat "$F")" = 2 ]; then echo 0x01020101; else echo 0x01010101; fi; }\n'
                if deny: mock='devmem(){ echo DENIED >&2; return 1; }\n'
                if fail:mock=mock.replace('01020101','01010101')
                return subprocess.run(['sh'],input=mock+body,text=True,capture_output=True)
            self.assertEqual(g.parse(run(False).stdout)[0]['irq'],170)
            denied=run(False,deny=True)
            self.assertIn('detail=DENIED',denied.stdout)
            self.assertIn('MMIO',g.verdict(g.parse(denied.stdout)))
            self.assertIn('BASELINE',run(True,deny=True).stderr)
            r=run(True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual([i['target'] for i in g.parse(r.stdout)],[1,2,2,1])
            self.assertEqual(f.read_text().strip(),'3')
            self.assertIn('TARGET',run(True,True).stderr)
            self.assertEqual(f.read_text().strip(),'3')
