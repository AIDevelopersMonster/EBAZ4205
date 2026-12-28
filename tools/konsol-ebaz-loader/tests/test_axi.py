import unittest, tempfile, json, subprocess,re
from pathlib import Path
from unittest.mock import Mock, patch
import ebaz_axi as a
from ebaz_experiment import Experiment
from ebaz_loader import LoaderError, Board

def dt(ranges=""):
    return "\n".join([
        "N|/","P|/|#address-cells|00000001","P|/|#size-cells|00000001",
        "N|/amba","P|/amba|#address-cells|00000001","P|/amba|#size-cells|00000001","P|/amba|ranges|"+ranges,
        "N|/amba/gpio@41200000","P|/amba/gpio@41200000|reg|4120000000010000",
        "P|/amba/gpio@41200000|compatible|786c6e782c6178692d6770696f2d312e303000"])
def linux(d=None,io="41200000-4120ffff : gpio\n",dr="D|41200000.gpio|gpio-xilinx\n"):
    return a.snapshot({"dt":dt() if d is None else d,"iomem":io,"drivers":dr},"Live Linux root")
def ub():
    return a.snapshot({"bdinfo":"DRAM bank = 0x00000000\n-> start = 0x00000000\n-> size = 0x10000000"},"Live U-Boot")
class AxiTests(unittest.TestCase):
    def test_identity_and_inventory(self):
        s=linux();rows,err=a.decode_reg(s)
        self.assertEqual(err,[]);self.assertEqual(rows[0][3],0x41200000)
        self.assertIn("gpio-xilinx",a.expected_assessment(s))
        self.assertEqual(a.iomem(s)[0][:2],(0x41200000,0x4120ffff))
    def test_nonidentity(self):
        rows,err=a.decode_reg(linux(dt("410000008000000004000000")))
        self.assertEqual(rows[0][3],0x80200000)
    def test_missing_ranges(self):
        d=dt().replace("P|/amba|ranges|\n","")
        self.assertIsNone(a.decode_reg(linux(d))[0][0][3])
    def test_bad_ranges(self):
        self.assertTrue(a.decode_reg(linux(dt("01")))[1])
    def test_unavailable(self):
        s=linux("UNAVAILABLE","UNAVAILABLE","UNAVAILABLE")
        self.assertEqual(a.iomem(s),[]);self.assertIn("UNAVAILABLE",a.report(s))
        self.assertIn("DT UNAVAILABLE",a.expected_assessment(s))
    def test_cross_mode(self):
        self.assertIn("different observation layers",a.comparison_report(ub(),linux()))
    def test_same_mode(self):
        self.assertIn("unchanged",a.comparison_report(linux(),linux()))
        self.assertIn("+ D|41200000.gpio|UNBOUND",a.comparison_report(linux(),linux(dr="D|41200000.gpio|UNBOUND")))
    def test_bdinfo(self):
        b=Mock();b.command.return_value=ub()["raw"]["bdinfo"].encode()
        self.assertEqual(a.read_uboot(b),ub()["raw"]);b.command.assert_called_once_with("bdinfo")
        b.command.return_value=b"Unknown command";self.assertRaises(LoaderError,a.read_uboot,b)
    def test_marker(self):
        b=Mock()
        def response(*args,**kwargs):
            t=re.search(rb"KA[0-9a-f]+",b.port.write.call_args.args[0])[0]
            return t+b"_BEGIN\r\nabc\r\n"+t+b"_END\r\nroot@zedboard-zynq7:~#"
        b.wait_buffered.side_effect=response
        self.assertEqual(a.linux_section(b,"cat /proc/iomem"),"abc")
    def test_shell_syntax_and_safety(self):
        for script in (a.DT_SCRIPT,a.DRIVER_SCRIPT):
            self.assertEqual(subprocess.run(["sh","-n","-c",script]).returncode,0)
            self.assertNotRegex(script,r"\b(devmem|md\.l|mw\.l|saveenv|nand)\b")
    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            e=Experiment(Path(d));p,_=e.capture_axi(ub());q,prev=e.capture_axi(linux())
            self.assertEqual(prev["source"],"Live U-Boot");self.assertNotEqual(p,q)
            m=json.loads((e.path/"manifest.json").read_text());self.assertEqual(len(m["axi_captures"]),2)
            self.assertTrue((e.path/m["axi_report"]).exists())
    def test_timeout_preserves_previous_sections(self):
        b=Mock()
        with patch.object(a,"linux_section",side_effect=["io","tree",LoaderError("timeout")]) as read:
            with self.assertRaises(a.PartialCapture) as cm:a.read_linux(b)
        self.assertEqual(read.call_count,3)
        self.assertEqual(cm.exception.raw["iomem"],"io")
        self.assertEqual(cm.exception.raw["dt"],"tree")
        self.assertIn("UNAVAILABLE",cm.exception.raw["drivers"])
    def test_first_timeout_stops_further_commands(self):
        b=Mock()
        with patch.object(a,"linux_section",side_effect=LoaderError("timeout")) as read:
            with self.assertRaises(a.PartialCapture) as cm:a.read_linux(b)
        self.assertEqual(read.call_count,1)
        self.assertEqual(cm.exception.raw["dt"],"UNAVAILABLE: not attempted")
    def test_bounded_timeout(self):
        b=Mock();b.wait_buffered.return_value=b""
        with self.assertRaises(LoaderError):a.linux_section(b,"cat /proc/iomem")
        self.assertEqual(b.wait_buffered.call_args.kwargs["timeout"],60)
    def test_buffered_reader_drains_chunks_and_preserves_bytes(self):
        class BufferedPort:
            def __init__(self):
                self.chunks=[b"marker_BEGIN\r\nD|f8001",b"000.timer|UNBOUND\r\nmarker_",b"END\r\nroot@zedboard-zynq7:~#"]
                self.polled=False
            @property
            def in_waiting(self):
                self.polled=True
                return len(self.chunks[0]) if self.chunks else 0
            def read(self,n):
                assert self.polled, "must query RX queue before read"
                assert n==len(self.chunks[0]), "read entire queue in chunk"
                self.polled=False
                return self.chunks.pop(0)
        port=BufferedPort();all_bytes=b"".join(port.chunks);seen=[]
        b=Board(port,lambda _:self.fail("duplicate log output"))
        result=b.wait_buffered(rb"marker_END[\r\n]+root@zedboard-zynq7:~#",timeout=1,on_chunk=seen.append)
        self.assertEqual(result,all_bytes);self.assertEqual(b"".join(seen),all_bytes)
    def test_buffered_timeout_keeps_streamed_bytes(self):
        class Port:
            data=b"partial"
            @property
            def in_waiting(self):return len(self.data)
            def read(self,n):
                r=self.data[:n];self.data=self.data[n:];return r
        seen=[];b=Board(Port(),lambda _:None)
        with self.assertRaises(LoaderError):b.wait_buffered(b"END",timeout=.03,on_chunk=seen.append)
        self.assertEqual(seen,[b"partial"])
    def test_partial_comparison(self):
        self.assertIn("no inference",a.comparison_report(linux(),linux(dr="UNAVAILABLE: timeout")))
    def test_schema(self):
        self.assertRaises(ValueError,a.snapshot,{"dt":"x"},"Live Linux root")
if __name__=="__main__":unittest.main()
