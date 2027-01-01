import unittest
from time import monotonic
from ebaz_session import PromptDetector, Session

class Fake:
    def __init__(self):
        self.rx=bytearray()
        self.writes=[]
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):
        b=bytes(self.rx[:n]);del self.rx[:n];return b
    def write(self,data):
        self.writes.append(data);return len(data)
    def flush(self):pass
    def close(self):pass

class RebootTests(unittest.TestCase):
    def setUp(self):
        self.p=Fake()
        self.s=Session(opener=lambda _:self.p)
        self.s.submit("connect","COM4")
        self.wait("done","connect")
    def tearDown(self):
        self.s.submit("shutdown")
        self.s.thread.join(2)
    def wait(self,kind,value):
        end=monotonic()+2
        while monotonic()<end:
            if self.s.events.get(timeout=max(.001,end-monotonic()))==(kind,value):return
        self.fail(f"Missing {kind} {value}")
    def input(self,prompt,mode):
        self.p.rx.extend(prompt)
        self.wait("mode",mode)
    def test_fragmented_prompts(self):
        for prompt,mode in ((b"zynq-uboot>","uboot"),(b"root@zedboard-zynq7:~#","linux-root"),(b"zedboard-zynq7 login:","linux-login")):
            for i in range(len(prompt)+1):
                d=PromptDetector()
                results=[d.feed(prompt[:i]),d.feed(prompt[i:])]
                self.assertIn(mode,results,(prompt,i))
        self.assertIsNone(PromptDetector().feed(b"zynq-uboot> reset\r\n"))
        self.assertEqual(PromptDetector().feed(b"zynq-uboot>\r\nU-Boot 2015.07"),"unknown")
    def test_uboot_restart_and_auto(self):
        self.input(b"zynq-uboot>","uboot")
        self.s.auto_break.set()
        self.s.submit("reboot","uboot")
        self.wait("done","reboot")
        self.assertEqual(self.p.writes,[b"reset\r"])
        self.p.rx.extend(b"U-Boot 2015.07\r\nHit 'd' to stop autoboot")
        self.wait("log","\n[AUTOBOOT] marker detected; sent d (once). Waiting for U-Boot prompt.")
        self.input(b"\r\nzynq-uboot>","uboot")
        self.assertEqual(self.p.writes,[b"reset\r",b"d"])
    def test_linux_restart(self):
        self.input(b"root@zedboard-zynq7:~#","linux-root")
        self.s.submit("reboot","linux-root")
        self.wait("done","reboot")
        self.assertEqual(self.p.writes,[b"reboot\r"])
        self.p.rx.extend(b"U-Boot 2015.07\r\nHit 'd' to stop autoboot")
        self.wait("raw",b"U-Boot 2015.07\r\nHit 'd' to stop autoboot")
        self.input(b"\r\nzedboard-zynq7 login:","linux-login")
        self.assertEqual(self.p.writes,[b"reboot\r"])
    def test_refuse_unknown(self):
        self.s.submit("reboot","uboot");self.wait("done","reboot")
        self.assertEqual(self.p.writes,[])
    def test_refuse_login(self):
        self.input(b"zedboard-zynq7 login:","linux-login")
        self.s.submit("reboot","linux-login");self.wait("done","reboot")
        self.assertEqual(self.p.writes,[])
    def test_refuse_changed_mode(self):
        self.input(b"root@zedboard-zynq7:~#","linux-root")
        self.p.rx.extend(b"\r\nU-Boot 2015.07\r\n")
        self.s.submit("reboot","linux-root");self.wait("done","reboot")
        self.assertEqual(self.p.writes,[])
    def test_no_repeat(self):
        self.input(b"zynq-uboot>","uboot")
        for _ in range(2):
            self.s.submit("reboot","uboot");self.wait("done","reboot")
        self.assertEqual(self.p.writes,[b"reset\r"])

if __name__=="__main__":unittest.main()
