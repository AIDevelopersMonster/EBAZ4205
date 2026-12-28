"""Verify public KonSol v0.9.0 evidence. Python standard library + repository parsers."""
import hashlib,json,sys
from pathlib import Path
from datetime import datetime

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[2]/"tools/konsol-ebaz-loader"))
import ebaz_driver as dr
import ebaz_dt as dt
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    b=(root/p).read_bytes()
    assert sha(b)==h,p
    return b
m=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
drivers=[];d=None;axi=None
for e in m["snapshots"]:
    s=json.loads(checked(e["path"],e["sha256"]))
    checked(e["report"],e["report_sha256"])
    assert e["captured_at"]==s["captured_at"]
    if e["kind"]=="driver":
        dr.validate(s)
        assert s["content_sha256"]==e["structural_sha256"]==m["driver_structural_sha256"]
        assert dr.counts(s)==m["counts"]
        assert s["wire_bytes"]==e["source_wire_bytes"]==26880
        assert s["wire_sha256"]==e["source_wire_sha256"]
        assert "02:00:00:00:00:00" in dr.section_text(s,"dmesg")
        assert "<build-host>" in dr.section_text(s,"dmesg")
        for k,v in s["sections"].items():
            if k!="dmesg":assert v["sha256"]==e["source_section_sha256"][k]
        drivers.append(s)
    elif e["kind"]=="dt":
        d=dt.validate(s);assert d["content_sha256"]==e["public_content_sha256"]==m["prior_dt_public_sha256"]
        assert d["nodes"]["/amba/ethernet@e000b000"]["local-mac-address"]=="020000000000"
        assert d["wire_sha256"]==e["source_wire_sha256"]
    elif e["kind"]=="axi":
        axi=s;assert s["ssh_transport"]["mode"]=="DIRECT"
        for k,v in s["raw"].items():
            b=(v+"\n").encode("ascii");pr=s["ssh_transport"]["sections"][k]
            assert len(b)==pr["bytes"] and sha(b)==pr["sha256"]
assert len(drivers)==3 and d and axi
assert all(dr.content(s)==dr.content(drivers[0]) for s in drivers)
assert all(dr.section_text(s,"iomem")==axi["raw"]["iomem"]+"\n" for s in drivers)
rootpath=d["dt_root"]
links={(x["bus"],x["device"],x["driver"],x["of_node"][len(rootpath):] or "/") for x in drivers[0]["inventory"]["devices"] if x["of_node"].startswith(rootpath)}
expected={(x["bus"],x["device"],x["driver"],x["path"]) for x in d["drivers"]}
assert links==expected and len(links)==m["dt_driver_matching_links"]==35
regs={(x["bus"],x["driver"]) for x in drivers[0]["inventory"]["registered"]}
bound=[x for x in drivers[0]["inventory"]["devices"] if x["driver"]!="UNBOUND"]
assert len(bound)==25 and all((x["bus"],x["driver"]) in regs for x in bound)
assert json.loads(json.dumps([dr.irq_deltas(a,b) for a,b in zip(drivers,drivers[1:])]))==m["irq_deltas"]
comparison=checked("comparison.txt",m["comparison_sha256"]).decode()
assert comparison=="\n".join(dr.comparison_report(a,b) for a,b in zip(drivers,drivers[1:]))
actions=json.loads(checked("actions.json",m["actions_sha256"]))
start=None;dur=[]
for a in actions:
    if a["action"]!="driver_ssh_capture":continue
    t=datetime.fromisoformat(a["time"])
    if a["kind"]=="action":assert start is None;start=t
    elif a["kind"]=="done":assert start is not None;dur.append((t-start).total_seconds());start=None
assert start is None and dur==m["driver_capture_duration_seconds"]==[2,3,3]
print("PASS: all 5 public snapshots, file/report/section SHA256")
print("PASS: 3 identical structural snapshots; 41 devices, 124 registered drivers, 96 class devices")
print("PASS: 35/35 DT driver links, 25/25 bound drivers registered, AXI iomem equality; IRQ deltas verified")
print("PASS: durations 2/3/3 s. Source/wire hashes are provenance only.")
