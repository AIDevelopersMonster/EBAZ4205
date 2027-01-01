import base64,copy,hashlib,json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from ebaz_loader import LoaderError
from ebaz_experiment import Experiment
from ebaz_session import Session
import ebaz_driver as dr

T="KRtest"
def inv(extra=(),driver="macb",order=False):
    out=[]
    for b in dr.BUSES:
        out.append("B|"+b+"|"+("AVAILABLE" if b in ("platform","mdio_bus") else "UNAVAILABLE"))
        if b=="platform":
            rs=["R|platform|macb|-","R|platform|uartlite|uartlite",
                f"D|platform|e000b000.ethernet|{driver}|-|/sys/firmware/devicetree/base/amba/ethernet@e000b000|/sys/devices/platform/e000b000.ethernet",
                "D|platform|40000000.axi_bram_ctrl|UNBOUND|-|-|/sys/devices/platform/40000000.axi_bram_ctrl"]
            out.extend(reversed(rs) if order else rs)
            out.extend(extra)
        if b=="mdio_bus":
            out.extend(["R|mdio_bus|ICPlus IP101A!G|-","D|mdio_bus|e000b000.etherne:00|ICPlus IP101A!G|-|-|/sys/devices/phy"])
    for c in dr.CLASSES:
        out.append("C|"+c+"|"+("AVAILABLE" if c=="net" else "UNAVAILABLE"))
        if c=="net":out.append("L|net|eth0|/sys/devices/platform/e000b000.ethernet/net/eth0|/sys/devices/platform/e000b000.ethernet")
    return ("\n".join(out)+"\n").encode()
def wire(inventory=None,mods=b"uartlite 4096 1 - Live 0x00000000\n",irq=b" CPU0 CPU1\n 32: 1 2 GIC  serial\n",log=b"[0.1] macb: warning\n",iomem=b"e000b000-e000bfff : macb\n",unavailable=()):
    data={"inventory":inv() if inventory is None else inventory,"kernel":b"4.6.0-xilinx\n","modules":mods,"devices":b"Character devices:\n 4 tty\n","iomem":iomem,"interrupts":irq,"dmesg":log}
    ret=b""
    for k in dr.SECTIONS:
        flag="UNAVAILABLE" if k in unavailable else "AVAILABLE"
        ret+=f"{T}|{k}|BEGIN|{flag}\n".encode()+ (b"" if k in unavailable else data[k])+f"\n{T}|{k}|END\n".encode()
    return ret+f"{T}|DONE\n".encode()
def snap(**kw):return dr.parse_capture(wire(**kw),T)

class DriverTests(unittest.TestCase):
    def test_inventory(self):
        s=snap();self.assertEqual(dr.counts(s),dict(devices=3,bound=2,unbound=1,registered=3,class_devices=1,of_node=1,modules=1))
        self.assertIn("ICPlus IP101A!G",[d["driver"] for d in s["inventory"]["devices"]])
        self.assertEqual(s["inventory"]["classes"]["gpio"],"UNAVAILABLE")
    def test_raw_roundtrip(self):
        w=wire(log=b"log \xff\x00\n")
        s=dr.parse_capture(w,T)
        self.assertEqual(dr.section_bytes(s,"dmesg"),b"log \xff\x00\n")
        self.assertEqual(s["wire_sha256"],hashlib.sha256(w).hexdigest())
    def test_optional_unavailable_distinct_from_empty(self):
        a=snap(mods=b"");b=snap(unavailable=("modules","dmesg"))
        self.assertEqual(dr.module_rows(a),[]);self.assertIsNone(dr.module_rows(b));self.assertNotEqual(a["content_sha256"],b["content_sha256"])
        self.assertFalse(dr.available(b,"dmesg"))
    def test_required_unavailable(self):
        for k in ("inventory","kernel"):
            with self.assertRaises(LoaderError):snap(unavailable=(k,))
    def test_stable_order(self):
        self.assertEqual(snap()["content_sha256"],snap(inventory=inv(order=True))["content_sha256"])
    def test_dynamic_stats_separate(self):
        a=snap();b=snap(mods=b"uartlite 4096 2 - Live 0x00000000\n",irq=b" CPU0 CPU1\n 32: 5 6 GIC serial\n",log=b"new log\n")
        self.assertEqual(a["content_sha256"],b["content_sha256"])
        x=dr.comparison_report(a,b);self.assertIn("Структурные изменения: 0",x);self.assertIn("modules, interrupts, dmesg",x)
    def test_irq_delta(self):
        a=snap();b=snap(irq=b" CPU0 CPU1\n 32: 5 7 GIC serial\n")
        self.assertEqual(dr.irq_deltas(a,b),[("32",9,"GIC serial")])
        self.assertIn("IRQ 32: +9",dr.comparison_report(a,b))
    def test_irq_no_inference_when_incompatible(self):
        a=snap()
        for text in (b" CPU0 CPU1\n 32: 0 2 GIC serial\n",b" CPU1 CPU0\n 32: 5 6 GIC serial\n",b" CPU0 CPU1\n 32: 5 6 other\n",b"invalid"):
            self.assertEqual(dr.irq_deltas(a,snap(irq=text)),[])
    def test_binding_change(self):
        a=snap();b=snap(inventory=inv(driver="UNBOUND"))
        self.assertNotEqual(a["content_sha256"],b["content_sha256"])
        self.assertIn("devices/platform/e000b000.ethernet",dr.comparison_report(a,b))
    def test_module_and_iomem_structural(self):
        a=snap();b=snap(mods=b"",iomem=b"")
        r=dr.comparison_report(a,b);self.assertIn("module_inventory: changed",r);self.assertIn("iomem: changed",r)
    def test_truncated_frame(self):
        for b in (wire()[:-1],wire()[:-20],wire().replace(b"KRtest|iomem|END",b"KRtest|wrong|END"),wire()+b"extra"):
            with self.assertRaises(LoaderError):dr.parse_capture(b,T)
    def test_bad_inventory_fields(self):
        for x in ("D|platform|bad|wrong|mod|not/path|/sys/devices/x","D|platform|bad|UNBOUND|mod|-|/sys/devices/x","D|platform|bad|name/with/slash|-|-|/sys/devices/x","R|platform|macb|-","R|platform|bad\tname|-"):
            with self.subTest(x=x),self.assertRaises(LoaderError):snap(inventory=inv((x,)))
    def test_missing_bus_class_and_unknown(self):
        for v in (inv().replace(b"B|pci|UNAVAILABLE\n",b""),inv().replace(b"C|watchdog|UNAVAILABLE\n",b""),inv()+b"R|ghost|x|-\n"):
            with self.assertRaises(LoaderError):snap(inventory=v)
    def test_invalid_module_row(self):
        with self.assertRaises(LoaderError):snap(mods=b"bad invalid line\n")
    def test_hash_tamper(self):
        for mode in ("bytes","raw","inventory","content"):
            s=snap()
            if mode=="bytes":s["sections"]["modules"]["bytes"]+=1
            if mode=="raw":s["sections"]["dmesg"]["base64"]=base64.b64encode(b"wrong").decode()
            if mode=="inventory":s["inventory"]["devices"][0]["driver"]="fake"
            if mode=="content":s["content_sha256"]="0"*64
            with self.assertRaises(ValueError):dr.validate(s)
    def test_reports_and_warning_filter(self):
        s=snap(log=b"macb: unable to generate target frequency\nnormal link up\n")
        self.assertEqual(dr.warning_lines(s),["macb: unable to generate target frequency"])
        self.assertIn("ICPlus IP101A!G",dr.report(s))
        self.assertIn("not proof of built-in",dr.report(s))
    def test_experiment_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            e=Experiment(temp);a=snap();p,_=e.capture_driver(a);b=snap();q,prev=e.capture_driver(b)
            self.assertNotEqual(p,q);self.assertEqual(a,prev);self.assertEqual(dr.read_snapshot(q),b)
            m=json.loads((e.path/"manifest.json").read_text())
            self.assertEqual(m["version"],"1.7.0")
            for row in m["driver_captures"]:
                self.assertEqual(hashlib.sha256((e.path/row["snapshot"]).read_bytes()).hexdigest(),row["sha256"])
            self.assertIn("Структурные изменения: 0",(e.path/m["driver_report"]).read_text())
    def test_invalid_snapshot_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"bad.json";p.write_text('{"schema":"x","schema":"y"}')
            with self.assertRaises(ValueError):dr.read_snapshot(p)
    def test_ssh_direct_no_com(self):
        session=Session()
        try:
            with patch("ebaz_driver.capture",return_value=snap()):
                session.submit("driver_ssh_capture","host","root","key")
                events=[]
                for _ in range(10):
                    k,v=session.events.get(timeout=3);events.append(k)
                    if k=="done":break
                self.assertIn("driver_snapshot",events);self.assertNotIn("error",events);self.assertIsNone(session.port)
        finally:session.submit("shutdown")
    def test_session_rejection_no_snapshot(self):
        session=Session()
        try:
            with patch("ebaz_driver.capture",side_effect=LoaderError("timeout")):
                session.submit("driver_ssh_capture","host","root","key")
                events=[]
                for _ in range(10):
                    k,v=session.events.get(timeout=3);events.append(k)
                    if k=="done":break
                self.assertIn("error",events);self.assertNotIn("driver_snapshot",events)
        finally:session.submit("shutdown")
    def test_capture_transport(self):
        with patch("ebaz_driver.uuid.uuid4") as uid,patch("ebaz_ssh.run",return_value=wire()) as run:
            uid.return_value.hex="test";dr.capture("host","root","key")
            self.assertEqual(run.call_args.kwargs,{"timeout":180,"max_output":dr.MAX_WIRE})
    def test_script_read_only(self):
        script=dr.capture_script(T)
        for x in ("devmem","nand write","modprobe","insmod","rmmod","/unbind","/bind","dmesg -c","mktemp","/dev/mtd","mount ","echo >"):
            self.assertNotIn(x,script)
        if shutil.which("sh"):self.assertEqual(subprocess.run(["sh","-n"],input=script.encode()).returncode,0)
    @unittest.skipUnless(shutil.which("sh") and shutil.which("readlink"),"POSIX shell needed")
    def test_real_posix_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);bus=root/"bus";cls=root/"class";proc=root/"proc";proc.mkdir()
            for k,v in (("modules","uartlite 4096 1 - Live 0x00000000\n"),("devices","Character devices:\n"),("iomem","e000b000-e000bfff : macb\n"),("interrupts"," CPU0\n  32:  1 GIC serial\n")):(proc/k).write_text(v)
            phy=bus/"mdio_bus"/"drivers"/"ICPlus IP101A!G";phy.mkdir(parents=True)
            r=bus/"platform"/"drivers"/"macb";r.mkdir(parents=True)
            module=root/"module"/"macb";module.mkdir(parents=True);(r/"module").symlink_to(module)
            node=root/"dt"/"ethernet";node.mkdir(parents=True)
            for b,n,drv in (("platform","e000b000.ethernet",r),("platform","40000000.bram",None),("mdio_bus","phy",phy)):
                d=bus/b/"devices"/n;d.mkdir(parents=True)
                if drv:(d/"driver").symlink_to(drv);(d/"of_node").symlink_to(node)
            net=cls/"net"/"eth0";net.mkdir(parents=True);(net/"device").symlink_to(bus/"platform"/"devices"/"e000b000.ethernet")
            script=dr.capture_script(T).replace('[ "$(id -u)" = 0 ]','true').replace("/sys/bus",str(bus)).replace("/sys/class",str(cls)).replace("/proc/",str(proc)+"/").replace("command -v dmesg >/dev/null && log=$(dmesg 2>/dev/null)","false")
            result=subprocess.run(["sh","-s"],input=script.encode(),capture_output=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            s=dr.parse_capture(result.stdout,T)
            self.assertEqual(dr.counts(s)["devices"],3)
            self.assertEqual(dr.counts(s)["bound"],2)
            self.assertFalse(dr.available(s,"dmesg"))
            self.assertTrue(any(d["module"]=="macb" for d in s["inventory"]["devices"]))
            self.assertIn("ICPlus IP101A!G",[d["driver"] for d in s["inventory"]["devices"]])

if __name__=="__main__":unittest.main()
