import hashlib,json,subprocess,tempfile,unittest,shutil
from pathlib import Path
from unittest.mock import patch
from ebaz_loader import LoaderError
import ebaz_dt as d
from ebaz_experiment import Experiment
from ebaz_session import Session

def c(*x):return b"".join(v.to_bytes(4,"big") for v in x)
def st(*x):return b"\0".join(x.encode("ascii") for x in x)+b"\0"
NODES={
    "/":{"#address-cells":c(1),"#size-cells":c(1),"compatible":st("synthetic,fixture","xlnx,zynq-7000")},
    "/amba":{"#address-cells":c(1),"#size-cells":c(1),"ranges":b"","interrupt-parent":c(2)},
    "/amba/clk@0":{"phandle":c(1),"#clock-cells":c(1),"compatible":st("fixture,clock")},
    "/amba/intc@1000":{"phandle":c(2),"#interrupt-cells":c(3),"interrupt-controller":b""},
    "/amba/gpio@2000":{"phandle":c(3),"#gpio-cells":c(2),"gpio-controller":b""},
    "/amba/reset@3000":{"linux,phandle":c(4),"#reset-cells":c(1)},
    "/amba/serial@e0001000":{"reg":c(0xe0001000,0x1000),"status":st("okay"),"compatible":st("cdns,uart-r1p8"),
        "clocks":c(1,17,1,18),"resets":c(4,2),"interrupts":c(0,50,4),
        "interrupts-extended":c(2,0,50,4),"reset-gpios":c(3,5,1),"binary-test":b"\x00\xff\x00"},
    "/amba_pl":{"#address-cells":c(2),"#size-cells":c(1),"ranges":c(0,0,0x40000000,0x10000000)},
    "/amba_pl/gpio@0":{"reg":c(0,0x1200000,0x10000),"status":st("disabled")},
    "/aliases":{"serial0":st("/amba/serial@e0001000")},
    "/chosen":{"bootargs":st("console=ttyPS0,115200"),"empty":b""},
}
DRIVERS=[{"path":"/amba/serial@e0001000","bus":"platform","device":"e0001000.serial","driver":"xuartps"},
         {"path":"/amba/gpio@2000","bus":"platform","device":"2000.gpio","driver":"UNBOUND"}]
T="KDtest"
def wire(nodes=NODES,drivers=DRIVERS):
    lines=[T+"|BEGIN|/sys/firmware/devicetree/base"]
    for p,props in nodes.items():
        lines.append("N|"+p)
        for k,b in props.items():
            lines.append("P|"+p+"|"+k)
            for i in range(0,len(b),16):lines.append(" "+b[i:i+16].hex(" "))
            lines.append("E")
    lines.append(T+"|DRIVERS")
    lines.extend("D|"+"|".join(d[k] for k in ("path","bus","device","driver")) for d in drivers)
    lines.append(T+"|DONE")
    return ("\n".join(lines)+"\n").encode()
def snap():return d.parse_capture(wire(),T)

class DTTests(unittest.TestCase):
    def test_full_lossless(self):
        s=snap()
        self.assertEqual(set(s["nodes"]),set(NODES))
        self.assertEqual(s["drivers"],DRIVERS)
        for p,props in NODES.items():
            self.assertEqual({k:bytes.fromhex(v) for k,v in s["nodes"][p].items()},props)
    def test_sha_stable_order(self):
        a=snap();b=d.parse_capture(wire(dict(reversed(list(NODES.items()))),DRIVERS[::-1]),T)
        self.assertEqual(a["content_sha256"],b["content_sha256"])
        self.assertEqual(d.diff(a,b),[])
    def test_truncation(self):
        for b in (wire()[:-1],wire()[:-20],wire().replace((T+"|DRIVERS\n").encode(),b""),wire().replace(b"\nE\n",b"\n",1)):
            with self.subTest(b=b[-20:]),self.assertRaises(LoaderError):d.parse_capture(b,T)
    def test_duplicate_and_unknown_parent(self):
        for b in (wire().replace(b"N|/\n",b"N|/\nN|/\n",1),wire().replace(b"N|/amba/clk@0",b"N|/missing/clk@0"),wire().replace(b"P|/chosen|empty",b"P|/chosen|bootargs")):
            with self.assertRaises(LoaderError):d.parse_capture(b,T)
    def test_invalid_hex(self):
        with self.assertRaises(LoaderError):d.parse_capture(wire().replace(b"00 00 00 01",b"00 00 00 ZZ",1),T)
    def test_sha_mismatch(self):
        s=snap();s["nodes"]["/"]["compatible"]="00"
        with self.assertRaises(ValueError):d.validate(s)
    def test_sysfs_phy_driver_name(self):
        # Linux PHY kobjects may include spaces; slash can be encoded as !.
        drivers=[{**DRIVERS[0],"driver":"ICPlus IP101A!G"}]
        self.assertEqual(d.parse_capture(wire(drivers=drivers),T)["drivers"],drivers)
    def test_sysfs_driver_punctuation(self):
        drivers=[{**DRIVERS[0],"driver":"PHY driver (rev. 2) [MII]"}]
        self.assertEqual(d.parse_capture(wire(drivers=drivers),T)["drivers"],drivers)
    def test_driver_control_character_rejected(self):
        with self.assertRaisesRegex(LoaderError,"Invalid driver record: driver"):
            d.parse_capture(wire(drivers=[{**DRIVERS[0],"driver":"PHY\tbad"}]),T)
    def test_bad_driver_path(self):
        with self.assertRaises(LoaderError):d.parse_capture(wire(drivers=[{**DRIVERS[0],"path":"/nope"}]),T)
    def test_reg_ranges(self):
        n=snap()["nodes"]
        self.assertEqual(d.describe_reg(n,"/amba/serial@e0001000"),"bus address 0xE0001000; size 0x1000")
        self.assertIn("0x1200000",d.describe_reg(n,"/amba_pl/gpio@0"))
        self.assertIn("0x40000000",d.decode(n,"/amba_pl","ranges"))
        self.assertIn("identity",d.decode(n,"/amba","ranges"))
    def test_reference_translation(self):
        s=snap();rows,unknown=d.eth125_reference(s)
        self.assertEqual(d.translated_regs(s["nodes"],"/amba_pl/gpio@0"),[(0x41200000,0x10000)])
        self.assertEqual(rows[0][2],"/amba_pl/gpio@0")
        self.assertEqual(rows[0][4],"disabled")
        self.assertIn("no translated overlap",rows[1][2])
    def test_missing_ranges_never_guessed(self):
        n=snap()["nodes"];del n["/amba_pl"]["ranges"]
        self.assertEqual(d.translated_regs(n,"/amba_pl/gpio@0"),[])
    def test_bus_address_no_size(self):
        n={"/":{"#address-cells":c(1).hex(),"#size-cells":c(0).hex()},"/x":{"reg":c(0x50).hex()}}
        self.assertIn("size not encoded",d.describe_reg(n,"/x"))
    def test_dependencies(self):
        n=snap()["nodes"];p="/amba/serial@e0001000"
        self.assertEqual(d.decode(n,p,"clocks"),"/amba/clk@0 [0x11]; /amba/clk@0 [0x12]")
        self.assertEqual(d.decode(n,p,"resets"),"/amba/reset@3000 [0x2]")
        self.assertIn("/amba/intc@1000",d.decode(n,p,"interrupts"))
        self.assertIn("not Linux IRQ",d.decode(n,p,"interrupts"))
        self.assertIn("/amba/intc@1000",d.decode(n,p,"interrupts-extended"))
        self.assertIn("/amba/gpio@2000",d.decode(n,p,"reset-gpios"))
    def test_invalid_phandle(self):
        n=snap()["nodes"];n["/amba/serial@e0001000"]["clocks"]=c(99,0).hex()
        self.assertIn("UNRESOLVED",d.decode(n,"/amba/serial@e0001000","clocks"))
        n["/amba/gpio@2000"]["phandle"]=c(1).hex()
        hs,warning=d.phandles(n)
        self.assertNotIn(1,hs);self.assertTrue(warning)
    def test_invalid_args(self):
        n=snap()["nodes"];n["/amba/serial@e0001000"]["clocks"]=c(1).hex()
        self.assertIn("truncated",d.decode(n,"/amba/serial@e0001000","clocks"))
    def test_strings_flags_and_status(self):
        n=snap()["nodes"]
        self.assertIn("fixture",d.decode(n,"/","compatible"))
        self.assertEqual(d.decode(n,"/chosen","empty"),"flag (zero bytes)")
        self.assertEqual(d.status(n,"/amba_pl/gpio@0"),"disabled")
        self.assertEqual(d.status(n,"/"),"okay (implicit)")
    def test_diff(self):
        n={p:dict(v) for p,v in NODES.items()}
        n["/chosen"]["bootargs"]=st("new")
        n["/chosen"].pop("empty")
        n["/new"]={"foo":b""}
        b=d.parse_capture(wire(n,[{**DRIVERS[0],"driver":"UNBOUND"},DRIVERS[1]]),T)
        self.assertEqual(len(d.diff(snap(),b)),4)
    def test_snapshot_import_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            e=Experiment(tmp);s=snap();p,_=e.capture_dt(s);q,prev=e.capture_dt(s)
            self.assertEqual(s,prev);self.assertNotEqual(p,q);self.assertEqual(s,d.read_snapshot(p))
            m=json.loads((e.path/"manifest.json").read_text())
            for ent in m["dt_captures"]:
                self.assertEqual(ent["sha256"],hashlib.sha256((e.path/ent["snapshot"]).read_bytes()).hexdigest())
            self.assertIn("DT changes: 0",(e.reports/"dt-experiment-report.txt").read_text())
            p.write_text("{}")
            with self.assertRaises(ValueError):e.refresh_report()
    def test_bad_json_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.json";p.write_text('{"schema":1,"schema":2}')
            with self.assertRaises(ValueError):d.read_snapshot(p)
    @unittest.skipUnless(all(shutil.which(x) for x in ("sh","od","readlink")) and __import__("os").name!="nt","POSIX shell fixture requires Linux/WSL")
    def test_shell_capture_real_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"tree";root.mkdir()
            for path,props in NODES.items():
                dr=root/path.lstrip("/");dr.mkdir(parents=True,exist_ok=True)
                for k,b in props.items():(dr/k).write_bytes(b)
            bus=Path(tmp)/"bus"
            drivers=[{**DRIVERS[0],"driver":"ICPlus IP101A!G"},DRIVERS[1]]
            for rec in drivers:
                dev=bus/rec["bus"]/"devices"/rec["device"];dev.mkdir(parents=True)
                (dev/"of_node").symlink_to(root/rec["path"].lstrip("/"))
                if rec["driver"]!="UNBOUND":(dev/"driver").symlink_to(Path(tmp)/rec["driver"])
            script=d.capture_script(T).replace('[ "$(id -u)" = 0 ]','true').replace("/sys/firmware/devicetree/base",str(root)).replace("/sys/bus",str(bus))
            r=subprocess.run(["sh","-s"],input=script.encode(),capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            s=d.parse_capture(r.stdout.replace(str(root).encode(),b"/sys/firmware/devicetree/base"),T)
            self.assertEqual(s["nodes"],snap()["nodes"])
            self.assertEqual(s["content_sha256"],d.parse_capture(wire(drivers=drivers),T)["content_sha256"])
    def test_ssh_capture_timeout_and_bound(self):
        with patch("ebaz_dt.uuid.uuid4") as uid,patch("ebaz_ssh.run",return_value=wire()) as run:
            uid.return_value.hex="test"
            d.capture("host","root","key")
            self.assertEqual(run.call_args.kwargs,{"timeout":180,"max_output":d.MAX_WIRE})
    def test_session_ssh_without_serial(self):
        session=Session()
        try:
            with patch("ebaz_dt.capture",return_value=snap()):
                session.submit("dt_ssh_capture","host","root","key")
                events=[]
                for _ in range(10):
                    kind,val=session.events.get(timeout=3);events.append(kind)
                    if kind=="done":break
                self.assertIn("dt_snapshot",events);self.assertNotIn("error",events);self.assertIsNone(session.port)
        finally:session.submit("shutdown")
    def test_remote_readonly(self):
        script=d.capture_script(T)
        if shutil.which("sh"):self.assertEqual(subprocess.run(["sh","-n"],input=script.encode()).returncode,0)
        for forbidden in ("devmem","nand write","dd if=","mktemp","mount ","/dev/mtd"):
            self.assertNotIn(forbidden,script)
        self.assertNotIn("PRIVATE",script)

if __name__=="__main__":unittest.main()
