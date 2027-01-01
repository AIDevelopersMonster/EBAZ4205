import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
import json
from hashlib import sha256

from ebaz_clock import load_snapshot, HERE, raw_values, snapshot
from ebaz_experiment import Experiment, register_comparison, comparison_report, unique_text
from ebaz_clock_gui import ClockWindow

REF=load_snapshot(HERE/"clock_reference.json")
RAW=raw_values(REF)


def snap(mode="Live U-Boot",values=None):
    return snapshot(RAW if values is None else values, source=mode)


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.e=Experiment(self.root)

    def test_portable_layout_and_unique_runs(self):
        a,b=self.e,Experiment(self.root)
        self.assertNotEqual(a.path,b.path)
        self.assertEqual(a.path.parent,self.root/"experiments")
        self.assertEqual(a.bit_dir,self.root/"bit")
        self.assertTrue(a.log_path.is_file())
        self.assertTrue((a.path/"manifest.json").is_file())
        self.assertTrue((a.reports/"experiment-report.txt").is_file())

    def test_four_stage_sequence_and_crc(self):
        e=self.e
        a=snap(values={**RAW,0xf8000140:0x00100141})
        b=snap()
        e.event("connect")
        p1,base=e.capture(a);self.assertIsNone(base)
        e.event("ddr_loaded",transport="TFTP",file="test.bit",size=2083878,crc32="F43B51FE")
        p2,base=e.capture(b);self.assertEqual(base,a)
        e.event("pcap_done",file="test.bit",size=2083878,crc32="F43B51FE")
        p3,base=e.capture(b);self.assertEqual(base,b)
        e.event("linux_boot_started")
        p4,base=e.capture(snap("Live Linux root"));self.assertEqual(base,b)
        self.assertEqual([p.name for p in (p1,p2,p3,p4)],["01-uboot-initial.json","02-uboot-after-ddr.json","03-uboot-after-pcap.json","04-linux-after-boot.json"])
        m=json.loads((e.path/"manifest.json").read_text())
        self.assertEqual(len(m["captures"]),4)
        for entry in m["captures"]:
            self.assertEqual(sha256((e.path/entry["snapshot"]).read_bytes()).hexdigest(),entry["sha256"])
            self.assertTrue((e.path/entry["report"]).is_file())
        rpt=(e.reports/"experiment-report.txt").read_text()
        self.assertIn("DIVISOR1[25:20]: 1 → 20",rpt)
        self.assertIn("DIVISOR[13:8]: 1 → 2",rpt)
        self.assertIn("Изменено 1/44; совпадает 43/44",rpt)
        self.assertIn("Изменено 0/44; совпадает 44/44",rpt)
        self.assertIn("F43B51FE",rpt)

    def test_repeat_no_overwrite(self):
        p,_=self.e.capture(snap())
        raw=p.read_bytes()
        q,_=self.e.capture(snap())
        self.assertNotEqual(p,q);self.assertEqual(raw,p.read_bytes())

    def test_log_append_and_events(self):
        e=self.e
        e.append_uart("one\r\n");e.append_uart("two")
        self.assertEqual(e.log_path.read_bytes(),b"one\r\ntwo")
        e.event("pcap_done",crc32="F43B51FE")
        e.event("reboot")
        self.assertEqual(e.label("Live U-Boot"),"uboot-initial")
        e.event("linux_boot_started")
        self.assertEqual(e.label("Live Linux root"),"linux-after-boot")
        e.event("disconnect")
        self.assertEqual(e.label("Live Linux root"),"linux-root")
        self.assertEqual(len(e.events_path.read_text().splitlines()),4)

    def test_bad_and_offline_snapshot_not_saved(self):
        e=self.e
        with self.assertRaises(ValueError):e.capture(REF)
        broken=snap();broken["registers"].pop(next(iter(broken["registers"])))
        with self.assertRaises(ValueError):e.capture(broken)
        self.assertEqual(list(e.snapshots.iterdir()),[])
        self.assertIsNone(e.last_snapshot)

    def test_report_failure_preserves_raw(self):
        e=self.e
        with patch.object(e,"_summaries",side_effect=OSError("disk full")):
            with self.assertRaises(OSError):e.capture(snap())
        files=list(e.snapshots.glob("*.json"))
        self.assertEqual(len(files),1)
        self.assertEqual(raw_values(load_snapshot(files[0])),RAW)
        self.assertEqual(e.last_snapshot["source"],"Live U-Boot")
        e.refresh_report()
        self.assertEqual(len(json.loads((e.path/"manifest.json").read_text())["captures"]),1)

    def test_report_detects_modified_json(self):
        p,_=self.e.capture(snap())
        p.write_text("{}")
        with self.assertRaises(ValueError):self.e.refresh_report()

    def test_manual_export_unique(self):
        p=unique_text(self.e.reports,"copy",".txt","one")
        q=unique_text(self.e.reports,"copy",".txt","two")
        self.assertNotEqual(p,q)
        self.assertEqual(p.read_text(),"one")

    def test_previous_persists_on_reopening(self):
        a=snap(values={**RAW,0xf8000140:0x00100141});b=snap()
        self.e.capture(a);self.e.capture(b)
        self.assertEqual(self.e.previous_snapshot,a)
        self.assertEqual(self.e.last_snapshot,b)

    def test_register_diffs(self):
        a=snap(values={**RAW,0xf8000140:0x00100141})
        b=snap()
        rows=register_comparison(a,b)
        self.assertEqual(len(rows),44)
        changed=[r for r in rows if r["xor"]]
        self.assertEqual(len(changed),1)
        self.assertEqual(changed[0]["xor"],0x01500300)
        self.assertEqual({f["field"]:(f["before"],f["after"]) for f in changed[0]["fields"]},{"DIVISOR1[25:20]":(1,20),"DIVISOR[13:8]":(1,2)})
        self.assertIn("Совпадают.",comparison_report(a,b))

    def test_reserved_changes(self):
        a=snap();b=snap(values={**RAW,0xf8000100:RAW[0xf8000100]|4})
        r=next(r for r in register_comparison(a,b) if r["xor"])
        self.assertIn("other reserved",r["fields"][0]["field"])
        self.assertEqual(r["fields"][0]["after"],4)

    def test_live_gui_handler_auto_baseline(self):
        w=ClockWindow.__new__(ClockWindow)
        w.app=Mock();w.app.experiment=self.e
        w.auto_base=Mock();w.auto_base.get.return_value=True
        w.status=Mock();w.status.get.return_value="44/44"
        w.tabs=Mock();w.show_snapshot=Mock()
        a=snap(values={**RAW,0xf8000140:0x00100141});b=snap()
        w.live_snapshot(a);self.assertEqual(w.baseline,a)
        w.live_snapshot(b);self.assertEqual(w.baseline,a)
        self.assertEqual(self.e.last_snapshot,b)
        self.assertEqual(len(self.e.entries),2)
        w.show_snapshot.assert_called_with(b)
        self.assertIn("Автосохранено",w.status.set.call_args.args[0])

    def test_live_gui_handler_failed_storage_visible(self):
        w=ClockWindow.__new__(ClockWindow)
        w.app=Mock();w.app.experiment=self.e
        w.auto_base=Mock();w.auto_base.get.return_value=True
        w.status=Mock();w.status.get.return_value="44/44"
        w.tabs=Mock();w.show_snapshot=Mock()
        with patch.object(self.e,"capture",side_effect=OSError("disk full")):
            w.live_snapshot(snap())
        w.app.storage_error.assert_called_once()
        self.assertIn("ОШИБКА",w.status.set.call_args.args[0])


if __name__=="__main__":unittest.main()
