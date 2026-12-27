import json
import re
import tempfile
import unittest
from pathlib import Path
from queue import Empty
from time import monotonic
from unittest.mock import patch
from ebaz_clock import (ADDRESSES, GAPS, HERE, DEFAULT_HZ, load_snapshot, register_details,
    raw_values, reference_hz, parse_text, snapshot, clocks, compare, read_uboot, read_linux,
    linux_request)
from ebaz_loader import Board, LoaderError
from ebaz_session import Session

REF=load_snapshot(HERE/"clock_reference.json")
RAW=raw_values(REF)

class ClockTests(unittest.TestCase):
    def altered(self,a,v):
        return snapshot({**RAW,a:v})
    def row(self,s,n):
        return {r.name:r for r in clocks(s)}[n]

    def test_all_registers_fields(self):
        self.assertEqual(len(ADDRESSES),44)
        self.assertFalse(set(ADDRESSES)&GAPS)
        self.assertEqual(set(ADDRESSES)|GAPS,set(range(0xF8000100,0xF80001C8,4)))
        for r in register_details(REF):
            mask=int(r["reserved_mask"],16)
            for f in r["fields"]:
                fm=((1<<(f["hi"]-f["lo"]+1))-1)<<f["lo"]
                self.assertFalse(mask&fm)
                mask|=fm
            self.assertEqual(mask,0xffffffff)
            self.assertEqual(r["warnings"],[])
        self.assertEqual(sum(len(r["fields"]) for r in register_details(REF)),162)

    def test_reference_frequencies(self):
        rows={r.name:r for r in clocks(REF)}
        expect={"ARM PLL":4000/3,"DDR PLL":3200/3,"IO PLL":1000,"CPU_6OR4X":2000/3,
        "CPU_3OR2X":1000/3,"CPU_2X":2000/9,"CPU_1X":1000/9,"DDR_3X":1600/3,
        "DDR_2X":3200/9,"DCI":3200/315,"FCLK0":125,"FCLK1":25,"FCLK2":1000/24,
        "FCLK3":1000/24,"PCAP_2X":200,"PCAP":100,"Debug trace":1000/15,"TPIU":1000/30,
        "SMC ref":100,"QSPI ref":100/3,"SDIO0 ref":50,"UART1 ref":50,"SPI1 ref":1000/6,"CAN0 ref":8}
        for n,v in expect.items():self.assertAlmostEqual(rows[n].mhz,v,places=6,msg=n)
        for n in ("FCLK0","FCLK1"):self.assertEqual(rows[n].state,"CONTINUOUS")
        for n in ("FCLK2","FCLK3"):self.assertEqual(rows[n].state,"STOPPED")
        for n in ("GEM0 TX/ref","GEM0 RX","USB0 ULPI"):
            self.assertIsNone(rows[n].mhz);self.assertEqual(rows[n].state,"EXTERNAL")
        self.assertEqual(rows["GEM1 TX/ref"].state,"OFF")
        self.assertIsNone(rows["GEM1 TX/ref"].mhz)

    def test_alt_cpu_mode_and_source(self):
        s=self.altered(0xF80001C4,0)
        self.assertAlmostEqual(self.row(s,"CPU_2X").mhz,1000/3)
        self.assertAlmostEqual(self.row(s,"CPU_1X").mhz,500/3)
        s=self.altered(0xF8000120,RAW[0xF8000120]|0x30)
        self.assertAlmostEqual(self.row(s,"CPU_6OR4X").mhz,500)

    def test_pll_bypass_qual_unlocked(self):
        s=self.altered(0xF8000100,RAW[0xF8000100]|0x10)
        self.assertEqual(self.row(s,"ARM PLL").state,"BYPASS")
        self.assertAlmostEqual(self.row(s,"CPU_6OR4X").mhz,DEFAULT_HZ/2e6)
        s=self.altered(0xF8000100,RAW[0xF8000100]|8)
        self.assertIsNone(self.row(s,"CPU_6OR4X").mhz)
        self.assertEqual(self.row(s,"CPU_6OR4X").state,"UNKNOWN")
        s=self.altered(0xF800010C,0)
        self.assertEqual(self.row(s,"FCLK0").state,"UNKNOWN")
        self.assertEqual(self.row(s,"IO PLL").state,"UNLOCKED")

    def test_zero_and_throttle(self):
        s=self.altered(0xF8000170,0)
        self.assertIsNone(self.row(s,"FCLK0").mhz)
        self.assertEqual(self.row(s,"FCLK0").state,"UNKNOWN")
        self.assertEqual(self.row(self.altered(0xF8000174,4),"FCLK0").state,"THROTTLE/UNKNOWN")
        self.assertEqual(self.row(self.altered(0xF8000178,1),"FCLK0").state,"STOPPED")

    def test_gem_different_mux(self):
        s=self.altered(0xF8000140,RAW[0xF8000140]&~0x70)
        self.assertAlmostEqual(self.row(s,"GEM0 TX/ref").mhz,25)

    def test_reserved_and_cfg(self):
        s=self.altered(0xF8000130,0)
        self.assertGreater(len(next(r for r in register_details(s) if r["name"]=="USB0_CLK_CTRL")["warnings"]),0)
        s=self.altered(0xF8000100,RAW[0xF8000100]|4)
        self.assertTrue(register_details(s)[0]["warnings"])
        s=self.altered(0xF8000110,0)
        self.assertIn("mismatch",self.row(s,"ARM PLL").note)

    def test_comparison(self):
        s=self.altered(0xF8000170,0x00200800)
        self.assertEqual(compare(REF,s),[("FPGA0_CLK_CTRL","0xF8000170",0x00200400,0x00200800)])
        self.assertAlmostEqual(self.row(s,"FCLK0").mhz,62.5)
        self.assertEqual(compare(REF,REF),[])

    def test_import_and_gaps(self):
        text="\n".join(f"0x{a:08X} = 0x{v:08X}" for a,v in RAW.items())
        self.assertEqual(raw_values(parse_text(text+"\n0xF800011C = 0x00000000")),RAW)
        with self.assertRaises(ValueError):parse_text(text+"\n"+text.splitlines()[0])
        with self.assertRaises(ValueError):parse_text("\n".join(text.splitlines()[1:]))
        with self.assertRaises(ValueError):parse_text(text+"\nf8000200: 00000000")
        with self.assertRaises(ValueError):parse_text(text+"\nf8000100: 00028000 00020000")
        uboot="\n".join(f"{a:08x}: {v:08x}    ...." for a,v in RAW.items())
        self.assertEqual(raw_values(parse_text(uboot)),RAW)

    def test_json_validation_and_reference_input(self):
        self.assertEqual(reference_hz("100000000/3"),DEFAULT_HZ)
        for bad in ("nan","inf","0","1/0","33.333","abcd",True):
            with self.assertRaises(ValueError):reference_hz(bad)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.json";p.write_text('{"schema":"x","schema":"y"}')
            with self.assertRaises(ValueError):load_snapshot(p)

class FakePort:
    def __init__(self,fail=None):
        self.rx=bytearray()
        self.writes=[]
        self.fail=fail
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):
        b=bytes(self.rx[:n]);del self.rx[:n];return b
    def write(self,b):
        self.writes.append(b)
        if b==b"version\r":
            self.rx.extend(b"version\r\nU-Boot 2015.07\r\nzynq-uboot>")
        elif b.startswith(b"md.l "):
            a=int(b.split()[1],16)
            assert b.endswith(b" 1\r") and a in RAW
            self.rx.extend(b.rstrip()+b"\r\n")
            if self.fail!=a:self.rx.extend(f"{a:08x}: {RAW[a]:08x}    ....\r\n".encode())
            self.rx.extend(b"zynq-uboot>")
        elif b.startswith(b"for a in "):
            token=re.search(rb"printf '(KC[0-9a-f]+) %s",b)[1]
            addresses=[int(a,16) for a in b.split(b";")[0].split()[3:]]
            assert addresses==list(ADDRESSES) and b"devmem \"$a\" 32" in b
            self.rx.extend(b"root@zedboard-zynq7:~# "+b+b"\r\n")
            for a in addresses:
                if a==self.fail:break
                self.rx.extend(token+f" 0x{a:08X} 0x{RAW[a]:08X}\r\n".encode())
            self.rx.extend(token+b"_END\r\nroot@zedboard-zynq7:~# ")
        else:raise AssertionError(b)
        return len(b)
    def flush(self):pass
    def close(self):pass

class CaptureTests(unittest.TestCase):
    def test_uboot_commands(self):
        p=FakePort();self.assertEqual(read_uboot(Board(p,lambda _:None)),RAW)
        self.assertEqual(p.writes,[b"version\r"]+[f"md.l 0x{a:08x} 1\r".encode() for a in ADDRESSES])
    def test_uboot_incomplete_stops(self):
        p=FakePort(fail=ADDRESSES[1])
        with self.assertRaises(LoaderError):read_uboot(Board(p,lambda _:None))
        self.assertEqual(len(p.writes),3)
    def test_linux_commands(self):
        p=FakePort();self.assertEqual(read_linux(Board(p,lambda _:None)),RAW)
        self.assertEqual(len(p.writes),1)
    def test_linux_partial(self):
        p=FakePort(fail=ADDRESSES[2])
        with self.assertRaises(ValueError):read_linux(Board(p,lambda _:None))
        self.assertEqual(len(p.writes),1)

    def run_session(self,p,initial,mode):
        s=Session(opener=lambda _:p)
        def collect(action):
            events=[]
            end=monotonic()+3
            while monotonic()<end:
                pair=s.events.get(timeout=max(.001,end-monotonic()))
                events.append(pair)
                if pair==("done",action):return events
            self.fail("Timed out")
        try:
            s.submit("connect","TEST");collect("connect")
            if initial:p.rx.extend(initial)
            # _clock_capture itself must drain and verify pending bytes.
            s.submit("clock_capture",mode,DEFAULT_HZ)
            return collect("clock_capture")
        finally:s.submit("shutdown");s.thread.join(2)
    def test_session_both_modes(self):
        for prompt,mode in ((b"zynq-uboot>","uboot"),(b"root@zedboard-zynq7:~#","linux-root")):
            p=FakePort();events=self.run_session(p,prompt,mode)
            snaps=[v for k,v in events if k=="clock_snapshot"]
            self.assertEqual(len(snaps),1)
            self.assertEqual(raw_values(snaps[0]),RAW)
    def test_session_refuses_login_unknown_changed(self):
        for prompt,mode in ((b"zedboard-zynq7 login:","linux-root"),(b"","uboot"),(b"zynq-uboot>\r\nU-Boot 2015.07","uboot")):
            p=FakePort();events=self.run_session(p,prompt,mode)
            self.assertFalse(p.writes)
            self.assertTrue(any(k=="error" for k,v in events))
            self.assertFalse(any(k=="clock_snapshot" for k,v in events))
    def test_session_does_not_publish_partial(self):
        p=FakePort(fail=ADDRESSES[3]);events=self.run_session(p,b"zynq-uboot>","uboot")
        self.assertTrue(any(k=="error" for k,v in events))
        self.assertFalse(any(k=="clock_snapshot" for k,v in events))

if __name__=="__main__":unittest.main()
