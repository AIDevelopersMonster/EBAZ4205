import copy
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
import ebaz_contract as c
from ebaz_experiment import Experiment

SAMPLE=c.HERE/"samples"/"contract-history"
def history():return {k:f(SAMPLE/(k+".json")) for k,f in c.LOADERS.items()}
def rows(r):return {x["id"]:x for x in r["rows"]}
def hwh(base="0x41200000",high="0x4120FFFF",gp="M_AXI_GP0"):
    return f'<SYSTEM><MODULE MODTYPE="processing_system7"><MEMRANGE INSTANCE="gpio0" MASTERBUSINTERFACE="{gp}" BASEVALUE="{base}" HIGHVALUE="{high}"/></MODULE></SYSTEM>'
class TestContract(unittest.TestCase):
    def test_reference_historical(self):
        r=c.evaluate(history());x=rows(r)
        for k in ("shared-aper","shared-gpio-reset","fclk0","gem0-clock","fclk0-reset","gem0-reset","iomem","dt-links","registered","axi-dt"):
            self.assertEqual(x[k]["status"],"MATCH",k)
        self.assertIn("35/35",x["dt-links"]["observed"])
        self.assertIn("121/121",x["axi-dt"]["observed"])
        self.assertEqual(x["identity"]["status"],"UNKNOWN")
        self.assertEqual(x["design-0"]["status"],"UNKNOWN")
        self.assertEqual(x["resource-0"]["status"],"UNKNOWN")
        self.assertEqual(sum(a["status"]=="REVIEW" for a in x.values()),2)
        self.assertEqual(c.verify(r),r)
    def test_empty(self):
        x=rows(c.evaluate({}));self.assertFalse(any(r["status"]=="MATCH" for r in x.values()))
    def test_mismatch_register(self):
        h=history();h["mio"]["registers"]["0xF800012C"]="0x00000000"
        self.assertEqual(rows(c.evaluate(h))["shared-aper"]["status"],"DIFFERENCE")
    def test_reset_mismatch(self):
        h=history();h["reset"]["registers"]["0xF8000240"]="0x00000001"
        self.assertEqual(rows(c.evaluate(h))["fclk0-reset"]["status"],"DIFFERENCE")
    def test_missing_mio(self):
        h=history();h.pop("mio")
        self.assertEqual(rows(c.evaluate(h))["shared-aper"]["status"],"UNKNOWN")
    def test_nonlinux(self):
        h=history();h["clock"]["source"]="Live U-Boot"
        self.assertEqual(rows(c.evaluate(h))["fclk0"]["status"],"UNKNOWN")
    def test_frequency_mismatch(self):
        d=c.reference();d["fclk0_hz"]=50000000
        self.assertEqual(rows(c.evaluate(history(),d))["fclk0"]["status"],"DIFFERENCE")
    def test_axi_partial(self):
        h=history();h["axi"]["raw"]["iomem"]="UNAVAILABLE: failed"
        x=rows(c.evaluate(h));self.assertEqual(x["iomem"]["status"],"UNKNOWN");self.assertEqual(x["resource-0"]["status"],"UNKNOWN")
    def test_iomem_mismatch(self):
        h=history();h["axi"]["raw"]["iomem"]+="\n00000000-00000001 : changed"
        self.assertEqual(rows(c.evaluate(h))["iomem"]["status"],"DIFFERENCE")
    def test_axidt_property_drift(self):
        h=history();h["axi"]["raw"]["dt"]=h["axi"]["raw"]["dt"].replace("e000b00000001000","e000b00000002000")
        self.assertEqual(rows(c.evaluate(h))["axi-dt"]["status"],"DIFFERENCE")
    def test_tampering(self):
        r=c.evaluate(history());r["rows"][0]["status"]="MATCH"
        with self.assertRaises(ValueError):c.verify(r)
    def test_tampered_source(self):
        h=history();h["dt"]["nodes"]["/"]["model"]="ff"
        with self.assertRaises(ValueError):c.evaluate(h)
    def test_comparison(self):
        h=history();a=c.evaluate(h);self.assertIn("unchanged",c.comparison(a,a))
        h=copy.deepcopy(h);h["reset"]["registers"]["0xF8000240"]="0x00000001"
        self.assertIn("fclk0-reset",c.comparison(a,c.evaluate(h)))
    def test_baseline_immutable(self):
        h=history();d=c.reference();a=c.evaluate(h,d)
        h.pop("clock");d["fclk0_hz"]=50e6
        self.assertEqual(c.verify(a),a);self.assertIn("clock",a["inputs"])
        self.assertEqual(a["design"]["fclk0_hz"],125e6)
    def test_design_changed(self):
        a=c.evaluate(history());d=c.reference();d["fclk0_hz"]=50e6
        self.assertIn("DESIGN CHANGED",c.comparison(a,c.evaluate(history(),d)))
    def test_hwh(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x.hwh";p.write_text(hwh())
            d=c.read_design(p);self.assertEqual(d["regions"][0]["size"],0x10000);self.assertNotIn("fclk0_hz",d)
    def test_xsa(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x.xsa"
            with zipfile.ZipFile(p,"w") as z:z.writestr("hardware/x.hwh",hwh())
            self.assertEqual(c.read_design(p)["regions"][0]["base"],0x41200000)
    def test_xsa_ambiguity(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x.xsa"
            with zipfile.ZipFile(p,"w") as z:z.writestr("x.hwh",hwh());z.writestr("y.hwh",hwh())
            with self.assertRaises(ValueError):c.read_design(p)
    def test_hwh_invalid_gp(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x.hwh";p.write_text(hwh(gp="M_AXI_GP1"))
            with self.assertRaises(ValueError):c.read_design(p)
    def test_hwh_dtd(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x.hwh";p.write_text("<!DOCTYPE SYSTEM>"+hwh())
            with self.assertRaises(ValueError):c.read_design(p)
    def test_hwh_unsupported(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x.hwh";p.write_text("<SYSTEM><MODULE MODTYPE='axi_gpio'/></SYSTEM>")
            with self.assertRaises(ValueError):c.read_design(p)
    def test_design_bounds(self):
        d=c.reference();d["regions"][0]["size"]=-1
        with self.assertRaises(ValueError):c.validate_design(d)
    def test_archive(self):
        with tempfile.TemporaryDirectory() as t:
            e=Experiment(t);p,q=e.save_contract(c.evaluate(history()));m=json.loads((e.path/"manifest.json").read_text())
            self.assertEqual(m["contracts"][0]["sha256"],hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertEqual(m["contracts"][0]["report_sha256"],hashlib.sha256(q.read_bytes()).hexdigest())
            self.assertEqual(c.verify(c.read_json(p)),c.evaluate(history()))
    def test_experiment_selection(self):
        with tempfile.TemporaryDirectory() as t:
            e=Experiment(t);h=history();e.capture(h["clock"]);e.capture_reset(h["reset"])
            self.assertEqual(set(c.experiment_inputs(e)),{"clock","reset"})
            e.event("reboot")
            self.assertEqual(c.experiment_inputs(e),{})
    def test_experiment_integrity(self):
        with tempfile.TemporaryDirectory() as t:
            e=Experiment(t);p,_=e.capture(history()["clock"]);p.write_text("{}")
            with self.assertRaises(ValueError):c.experiment_inputs(e)
    def test_snapshot_schema_validation(self):
        with self.assertRaises(ValueError):c.evaluate({"driver":history()["clock"]})
if __name__=="__main__":unittest.main()
