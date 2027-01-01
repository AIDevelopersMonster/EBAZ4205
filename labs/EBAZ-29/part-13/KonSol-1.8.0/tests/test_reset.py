import json,re,tempfile,unittest
from pathlib import Path
from hashlib import sha256
from unittest.mock import Mock,patch
import ebaz_reset as r
from ebaz_experiment import Experiment
from ebaz_clock import load_snapshot,HERE
from ebaz_loader import LoaderError

RAW={a:0 for a in r.ADDRESSES}
RAW.update({0xf8000240:0x01f33f0f,0xf8000258:0x00400000,0xf800025c:4})

class ResetTests(unittest.TestCase):
    def sample(self,**kwargs):return r.snapshot(RAW,**kwargs)
    def test_map(self):
        self.assertEqual(r.ADDRESSES,tuple(range(0xf8000200,0xf800023c,4))+(0xf8000240,0xf8000244,0xf800024c,0xf8000258,0xf800025c))
        for reg in r.REGISTERS:
            mask=0;por=0
            for f in reg["fields"]+reg["reserved"]:
                m=((1<<(f["hi"]-f["lo"]+1))-1)<<f["lo"]
                self.assertFalse(mask&m);mask|=m
                por|=(f["reset"] or 0)<<f["lo"]
            self.assertEqual(mask,0xffffffff)
            if reg["reset"]:self.assertEqual(por,int(reg["reset"],16),reg["name"])
    def test_reserved_por(self):
        ds=r.details(self.sample())
        self.assertFalse(any(x["warnings"] for x in ds))
        altered=r.snapshot({**RAW,0xf8000240:0x80000000})
        self.assertTrue(next(x for x in r.details(altered) if x["name"]=="FPGA_RST_CTRL")["warnings"])
    def test_semantics(self):
        ds={x["name"]:x for x in r.details(self.sample())}
        self.assertTrue(all(f["state"].startswith("ASSERTED") for f in ds["FPGA_RST_CTRL"]["fields"]))
        self.assertIn("NAND",ds["BOOT_MODE"]["fields"][1]["state"])
        self.assertTrue(any(f["name"]=="POR" and f["value"]==1 for f in ds["REBOOT_STATUS"]["fields"]))
        self.assertEqual(r.interpret({"kind":"route","name":"CTRL0"},1),"CPU only")
        self.assertIn("Pulse",r.interpret({"kind":"pulse","name":"SOFT_RST"},1))
        self.assertIn("STOP",r.interpret({"kind":"clock_stop","name":"A9_CLKSTOP0"},1))
    def test_diff(self):
        s=r.snapshot({**RAW,0xf8000240:0})
        self.assertEqual(len(r.changes(self.sample(),s)),1)
        report=r.comparison_report(self.sample(),s)
        self.assertIn("Изменено 1/20",report);self.assertIn("FPGA0_OUT_RST",report);self.assertIn("reserved",report)
    def test_raw_validation(self):
        for v in ({}, {**RAW,0xf8000248:0}, {**RAW,0xf8000240:True}):
            with self.assertRaises(ValueError):r.snapshot(v)
        s=self.sample();s["registers"]["0xf8000240"]="0x00000000"
        with self.assertRaises(ValueError):r.raw_values(s)
    def test_import(self):
        text="\n".join(f"0x{a:08X} = 0x{v:08X}" for a,v in RAW.items())
        self.assertEqual(r.raw_values(r.parse_text(text)),RAW)
        for t in (text+"\n"+text.splitlines()[0],text+"\nf8000248: 00000000",text.split("\n",1)[1]):
            with self.assertRaises(ValueError):r.parse_text(t)
    def test_uboot_fixed_allowlist(self):
        board=Mock()
        def response(cmd):
            a=int(cmd.split()[1],16)
            return f"\r\n{a:08x}: {RAW[a]:08x}   ....\r\n".encode()
        board.command.side_effect=response
        self.assertEqual(r.read_uboot(board),RAW)
        self.assertEqual([x.args[0] for x in board.command.call_args_list],[f"md.l 0x{a:08x} 1" for a in r.ADDRESSES])
        board.command.side_effect=None;board.command.return_value=b"error"
        with self.assertRaises(LoaderError):r.read_uboot(board)
    def test_linux_fixed_allowlist(self):
        board=Mock()
        def reply(*args,**kwargs):
            cmd=board.port.write.call_args.args[0].decode()
            token=re.search(r"KR[0-9a-f]{12}",cmd).group()
            self.assertEqual(re.findall(r"0x[0-9A-F]{8}",cmd),[f"0x{a:08X}" for a in r.ADDRESSES])
            self.assertIn('devmem "$a" 32)',cmd)
            return ("\r\n".join(f"{token} 0x{a:08X} 0x{v:08X}" for a,v in RAW.items())+"\r\n").encode()
        board.wait.side_effect=reply
        self.assertEqual(r.read_linux(board),RAW)
        board.wait.side_effect=None;board.wait.return_value=b""
        with self.assertRaises(ValueError):r.read_linux(board)
    def test_mixed_archive(self):
        with tempfile.TemporaryDirectory() as d:
            e=Experiment(d)
            c=load_snapshot(HERE/"clock_reference.json")
            c["source"]="Live U-Boot";e.capture(c)
            a,_=e.capture_reset(self.sample(source="Live U-Boot"))
            e.event("pcap_done")
            b,_=e.capture_reset(r.snapshot({**RAW,0xf8000240:0},"Live U-Boot"))
            m=json.loads((e.path/"manifest.json").read_text())
            self.assertEqual(len(m["captures"]),1);self.assertEqual(len(m["reset_captures"]),2)
            for item in m["reset_captures"]:self.assertEqual(sha256((e.path/item["snapshot"]).read_bytes()).hexdigest(),item["sha256"])
            self.assertIn("Изменено 1/20",(e.reports/"reset-experiment-report.txt").read_text())
            a.write_text("tampered")
            with self.assertRaises(ValueError):e.refresh_report()
    def test_offline_not_archived(self):
        with tempfile.TemporaryDirectory() as d:
            e=Experiment(d)
            with self.assertRaises(ValueError):e.capture_reset(self.sample())
    def test_json_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.json";p.write_text('{"schema":"a","schema":"b"}')
            with self.assertRaises(ValueError):r.load_snapshot(p)
