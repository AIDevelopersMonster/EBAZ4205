import unittest
from threading import Event
from ebaz_session import AutoBootDetector, Session

MARKER=b"Hit 'd' to stop autoboot"
class AutoBootTests(unittest.TestCase):
    def test_fragment_at_every_offset(self):
        for i in range(len(MARKER)+1):
            d=AutoBootDetector()
            results=[d.feed(b"U-Boot 2015.07\r\n"+MARKER[:i]),d.feed(MARKER[i:])]
            self.assertEqual(results.count(True),1,i)
            self.assertFalse(d.feed(b"(eric):  2\r"))
    def test_linux_not_matched(self):
        d=AutoBootDetector()
        self.assertFalse(d.feed(b"root@zedboard-zynq7:~# random: nonblocking pool is initialized\r\n"))
        self.assertFalse(d.feed(b"echo Hit 'd' to stop autoboot\r\n"))
    def test_one_per_boot_and_rearm(self):
        d=AutoBootDetector()
        self.assertTrue(d.feed(MARKER))
        self.assertFalse(d.feed(b"\r\n"+MARKER))
        self.assertFalse(d.feed(b"\r\nU-Boot 2015.07\r\n"))
        self.assertTrue(d.feed(MARKER))
    def test_already_past_window(self):
        for trailer in (b"\r\nzynq-uboot>",b"\r\nStarting kernel ..."):
            self.assertFalse(AutoBootDetector().feed(MARKER+trailer))
    def test_manual_break(self):
        d=AutoBootDetector()
        d.manual_break()
        self.assertFalse(d.feed(MARKER))

    def test_worker_enabled(self):
        class Fake:
            def __init__(self):
                self.rx=bytearray()
                self.writes=[]
                self.sent=Event()
            @property
            def in_waiting(self):return len(self.rx)
            def read(self,n):
                b=bytes(self.rx[:n]);del self.rx[:n];return b
            def write(self,data):
                self.writes.append(data);self.sent.set();return len(data)
            def flush(self):pass
            def close(self):pass
        p=Fake()
        s=Session(opener=lambda _:p)
        try:
            s.auto_break.set()
            s.submit("connect","COM4")
            while s.events.get(timeout=2)!=("done","connect"):pass
            p.rx.extend(b"U-Boot 2015.07\r\n"+MARKER)
            self.assertTrue(p.sent.wait(2))
            self.assertEqual(p.writes,[b"d"])
            p.rx.extend(b"\r\n"+MARKER)
            # Barrier: wait until idle output consumed.
            while True:
                k,v=s.events.get(timeout=2)
                if k=="raw" and v.startswith(b"\r\n"+MARKER):break
            self.assertEqual(p.writes,[b"d"])
        finally:
            s.submit("shutdown");s.thread.join(2)

if __name__=="__main__":
    unittest.main()
