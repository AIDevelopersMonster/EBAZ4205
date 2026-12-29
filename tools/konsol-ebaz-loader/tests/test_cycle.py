import unittest,tempfile,json
from ebaz_cycle import Cycle,readiness,c
from ebaz_experiment import Experiment

class CycleTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.e=Experiment(temp.name)
        self.s={k:f(c.HERE/'samples'/'contract-history'/(k+'.json')) for k,f in c.LOADERS.items()}
        self.seq=Cycle(self.e,('host','root','key'),c.reference(),c.clock.DEFAULT_HZ)
    def test_six(self):
        for k in c.LOADERS:
            cmd=self.seq.command()
            self.assertEqual(cmd[0],k+('_ssh' if k in ('axi','dt','driver') else '')+'_capture')
            getattr(self.e,'capture' if k=='clock' else 'capture_'+k)(self.s[k])
            r=self.seq.finish_step(cmd[0])
            self.assertEqual(bool(r),k=='driver')
        p,q=self.e.save_contract(r)
        self.assertEqual(c.verify(c.read_json(p))['inputs'],self.s)
        self.assertTrue(q.is_file())
    def test_stale(self):
        self.e.capture(self.s['clock'])
        seq=Cycle(self.e,(),c.reference(),c.clock.DEFAULT_HZ)
        with self.assertRaises(ValueError):seq.finish_step('clock_capture')
    def test_stop(self):
        self.seq.cancelled=True
        with self.assertRaises(ValueError):self.seq.finish_step('clock_capture')
    def test_failure_with_snapshot(self):
        self.e.capture(self.s['clock'])
        self.seq.failed=True
        with self.assertRaises(ValueError):self.seq.finish_step('clock_capture')
    def test_wrong_action(self):
        with self.assertRaises(ValueError):self.seq.finish_step('send')
    def test_hash(self):
        p,_=self.e.capture(self.s['clock']);p.write_text('{}')
        with self.assertRaises(ValueError):self.seq.finish_step('clock_capture')
    def test_uart_hint(self):
        self.assertIn('войдите',readiness(True,'linux-login'))
        self.assertIn('Enter',readiness(True,'unknown'))
        self.assertNotIn('Enter',readiness(True,'uboot'))
        self.assertIn('отключён',readiness(False,'linux-root'))

    def check_cancel(self,n):
        for i,k in enumerate(self.seq.keys[:n],1):
            cmd=self.seq.command()[0]
            getattr(self.e,'capture' if k=='clock' else 'capture_'+k)(self.s[k])
            if i==n:
                self.seq.cancelled=True
                with self.assertRaisesRegex(ValueError,f"{n}/6"):
                    self.seq.finish_step(cmd)
            else:
                self.assertIsNone(self.seq.finish_step(cmd))
        self.assertEqual(self.seq.step,n)
        self.assertEqual(len(self.seq.inputs),n)

    def test_stop_after_axi(self):
        self.check_cancel(4)

    def test_stop_after_driver(self):
        self.check_cancel(6)

    def test_console_log(self):
        self.e.append_uart("[SSH] test")
        self.assertEqual(self.e.log_path.name,"console.txt")
        self.assertIn("[SSH] test",self.e.log_path.read_text())

    def test_compare_empty(self):
        from unittest.mock import Mock
        from ebaz_contract_gui import ContractWindow
        w=Mock()
        w.base={'inputs':self.s}
        w.inputs={}
        ContractWindow.update_compare(w)
        self.assertIn("Снимки эксперимента",w.display.call_args.args[1])
        w.base={'inputs':{}}
        w.inputs=self.s
        ContractWindow.update_compare(w)
        self.assertIn("Пустая база",w.display.call_args.args[1])
