import unittest
from pathlib import Path
from queue import Empty
from tempfile import TemporaryDirectory
import binascii
from ebaz_loader import Board, Kermit, LoaderError
from ebaz_session import Session
from test_loader import Receiver, make_bit

class ConnectedReceiver(Receiver):
    def __init__(self):
        super().__init__(retry=False)
        self.closed=False
    @property
    def in_waiting(self):
        return len(self.rx)
    def close(self):
        self.closed=True

class Version2(unittest.TestCase):
    def test_program_rechecks_crc(self):
        r=Receiver(corrupt=True)
        r.image.extend(make_bit())
        with self.assertRaisesRegex(LoaderError,"CRC mismatch"):
            Board(r,lambda _:None).program(make_bit())
        self.assertFalse(any(c.startswith("fpga") for c in r.commands))

    def test_program_no_retransmit(self):
        r=Receiver()
        r.image.extend(make_bit())
        b=Board(r,lambda _:None)
        b.probe()
        b.program(make_bit())
        self.assertEqual(r.commands[0],"version")
        self.assertFalse(any(c.startswith("loadb") for c in r.commands))
        self.assertTrue(any(c.startswith("crc32") for c in r.commands))
        self.assertTrue(any(c.startswith("fpga loadb") for c in r.commands))

    def test_stale_prompt_and_crc(self):
        r=Receiver()
        r.image.extend(b"abc")
        r.rx.extend(b"crc32 for old ==> 00000000\r\nzynq-uboot> ")
        b=Board(r,lambda _:None)
        self.assertEqual(b.verify_ddr(b"abc"),binascii.crc32(b"abc"))

    def test_cancel_before_packet(self):
        r=Receiver()
        r.receiving=True
        with self.assertRaisesRegex(LoaderError,"cancelled"):
            Kermit(r,cancelled=lambda:True).send(b"abc")
        self.assertEqual(r.kinds,[])

    def test_session_full_workflow(self):
        r=ConnectedReceiver()
        s=Session(opener=lambda _:r)
        def run(action,*args):
            s.submit(action,*args)
            events=[]
            while True:
                k,v=s.events.get(timeout=5)
                events.append((k,v))
                if (k,v)==("done",action):
                    break
            self.assertFalse(any(k=="error" for k,v in events),events)
            return events
        try:
            with TemporaryDirectory() as td:
                p=Path(td)/"test.bit"
                p.write_bytes(make_bit())
                run("connect","COM4")
                run("probe")
                ev=run("upload",p)
                self.assertEqual(r.image,make_bit())
                self.assertTrue(any(k=="progress" for k,v in ev))
                run("verify",p)
                run("program",p)
                self.assertEqual(sum(cmd.startswith("loadb") for cmd in r.commands),1)
                run("send",b"version\r")
                run("disconnect")
                self.assertTrue(r.closed)
        finally:
            s.submit("shutdown")
            s.thread.join(3)

    def test_session_crc_failure_no_fpga(self):
        r=ConnectedReceiver()
        r.image.extend(b"wrong")
        s=Session(opener=lambda _:r)
        try:
            with TemporaryDirectory() as td:
                p=Path(td)/"test.bit"
                p.write_bytes(make_bit())
                s.submit("connect","COM4")
                while s.events.get(timeout=3)!=("done","connect"):
                    pass
                s.submit("program",p)
                errors=[]
                while True:
                    k,v=s.events.get(timeout=3)
                    if k=="error": errors.append(v)
                    if (k,v)==("done","program"): break
                self.assertTrue(any("CRC mismatch" in e for e in errors))
                self.assertFalse(any(cmd.startswith("fpga") for cmd in r.commands))
        finally:
            s.submit("shutdown")
            s.thread.join(3)

if __name__=="__main__":
    unittest.main()
