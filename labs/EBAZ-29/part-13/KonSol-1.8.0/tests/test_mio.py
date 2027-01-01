import json, re, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock
from hashlib import sha256
import ebaz_mio as m
from ebaz_loader import LoaderError
from ebaz_experiment import Experiment

BASE={a:0x601 for a in m.PINS}
BASE.update({m.TRI[0]:0xffffffff,m.TRI[1]:0x3fffff,m.GATE:0,m.RESET:0})
ON={**BASE,m.GATE:1<<22,**{a:0 for a in m.GPIO}}
class MioTests(unittest.TestCase):
    def test_full_mux_matrix(self):
        self.assertEqual(set(m.BOARD),set(range(54)))
        self.assertEqual(m.PINS[-1],0xf80007d4)
        for i in range(54):
            for k,n in enumerate((2,2,4,8)):
                self.assertEqual(set(m.MUX[str(i)][str(k)]),{str(j) for j in range(n)})
            self.assertTrue(m.MUX[str(i)]["3"]["0"].startswith(f"GPIO {i} "))
        self.assertEqual(len(m.ADDRESSES),66)
    def test_priority_and_special_pins(self):
        self.assertIn("NAND",m.pins(m.snapshot({**BASE,m.PINS[0]:0x610}))[0]["function"])
        self.assertIn("Quad SPI",m.pins(m.snapshot({**BASE,m.PINS[0]:0x616}))[0]["function"])
        r=m.pins(m.snapshot({**BASE,m.PINS[24]:0x6e0,m.PINS[25]:0x6e0}))
        self.assertIn("UART 1 TxD",r[24]["function"]);self.assertIn("UART 1 RxD",r[25]["function"])
        self.assertIn("OUT only",r[7]["function"])
        self.assertEqual((r[15]["io_bank"],r[16]["io_bank"],r[31]["gpio_bank"],r[32]["gpio_bank"]),(500,501,0,1))
    def test_electrical(self):
        r=m.pins(m.snapshot({**BASE,m.PINS[20]:0x3f01}))[20]
        self.assertEqual(r["io"],"RESERVED")
        self.assertEqual(r["speed"],"N/A")
        self.assertIn("IO_Type reserved",r["warnings"])
        self.assertIn("DisableRcvr only for HSTL",r["warnings"])
        r=m.pins(m.snapshot(BASE))[20];self.assertEqual(r["io"],"LVCMOS33")
        self.assertFalse(r["warnings"])
    def test_emio_direction(self):
        s=m.snapshot({**ON,0xe000a284:1,0xe000a288:1,0xe000a048:1,0xe000a06c:0x80000000})
        rows=m.emio(s)
        self.assertEqual(len(rows),64)
        self.assertEqual(rows[0][:8],(0,54,2,0,1,1,1,0))
        self.assertIn("EMIOGPIOTN=1",rows[0][-1])
        self.assertEqual(rows[63][:8],(63,117,3,31,0,0,0,1))
        self.assertEqual(m.emio(m.snapshot(BASE)),[])
        self.assertIn("gated",m.emio_status(m.snapshot(BASE)))
    def test_validation(self):
        for raw in ({}, {**BASE,0xf8000804:0}, {**BASE,m.PINS[0]:True}, {**BASE,0xe000a284:0}, {**ON,m.GATE:0}, {**ON,m.RESET:1}):
            with self.assertRaises(ValueError):m.snapshot(raw)
    def test_text_and_compare(self):
        text="\n".join(f"{a:08x}: {v:08x} ...." for a,v in ON.items())
        self.assertEqual(m.raw_values(m.parse_text(text)),ON)
        with self.assertRaises(ValueError):m.parse_text(text+"\n"+text.splitlines()[0])
        diff=m.comparison_report(m.snapshot(BASE),m.snapshot(ON))
        self.assertIn("Изменено 1/58",diff);self.assertIn("недоступен",diff)
    def test_uboot_gate(self):
        for raw in (BASE,ON,{**BASE,m.GATE:1<<22,m.RESET:1}):
            board=Mock()
            def response(cmd):
                a=int(cmd.split()[1],16)
                return f"\r\n{a:08x}: {raw[a]:08x}   ....\r\n".encode()
            board.command.side_effect=response
            self.assertEqual(m.read_uboot(board),raw)
            cmds=[c.args[0] for c in board.command.call_args_list]
            expected=m.BASE+((m.GATE,m.RESET)+tuple(m.GPIO) if raw is ON else ())
            self.assertEqual(cmds,[f"md.l 0x{a:08x} 1" for a in expected])
    def test_uboot_invalid(self):
        board=Mock();board.command.return_value=b"error"
        with self.assertRaises(LoaderError):m.read_uboot(board)
    def test_linux_gate(self):
        for raw in (BASE,ON):
            board=Mock()
            def reply(*args,**kwargs):
                cmd=board.port.write.call_args.args[0].decode()
                token=re.search(r"KM[0-9a-f]{12}",cmd).group()
                self.assertIn('devmem "$a" 32)',cmd)
                addresses=[int(a,16) for a in re.findall(r"0x[0-9A-F]{8}",cmd)]
                return ("\r\n".join(f"{token} 0x{a:08X} 0x{raw[a]:08X}" for a in addresses)+"\r\n").encode()
            board.wait.side_effect=reply
            self.assertEqual(m.read_linux(board),raw)
            self.assertEqual(board.port.write.call_count,3 if raw is ON else 1)
        with self.assertRaises(ValueError):m.linux_request("KM"+"a"*12,(0xf8000000,))
    def test_linux_incomplete(self):
        board=Mock();board.wait.return_value=b""
        with self.assertRaises(LoaderError):m.read_linux(board)
    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            e=Experiment(d)
            p,_=e.capture_mio(m.snapshot(BASE,"Live U-Boot"))
            e.capture_mio(m.snapshot(ON,"Live Linux root"))
            manifest=json.loads((e.path/"manifest.json").read_text())
            self.assertEqual(len(manifest["mio_captures"]),2)
            self.assertEqual(manifest["mio_captures"][0]["sha256"],sha256(p.read_bytes()).hexdigest())
            self.assertIn("Изменено 1/58",(e.reports/"mio-experiment-report.txt").read_text())
            p.write_text("tampered")
            with self.assertRaises(ValueError):e.refresh_report()
if __name__=="__main__":unittest.main()
