"""Read-only, offline cross-layer contract. No board transport or writes."""
import argparse
import copy
import hashlib
import json
import math
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import ebaz_clock as clock
import ebaz_reset as reset
import ebaz_mio as mio
import ebaz_axi as axi
import ebaz_dt as dt
import ebaz_driver as driver

VERSION = "1.5.0"
SCHEMA = "konsol-hardware-contract-v1"
DESIGN = "konsol-design-reference-v1"
LOADERS = {"clock":clock.load_snapshot, "reset":reset.load_snapshot,
           "mio":mio.load_snapshot, "axi":axi.load_snapshot,
           "dt":dt.read_snapshot, "driver":driver.read_snapshot}
VALIDATORS = {"clock":clock.raw_values,"reset":reset.raw_values,
              "mio":mio.raw_values,"axi":axi.raw_values,
              "dt":dt.validate,"driver":driver.validate}
LIMIT = 64*1024*1024
HERE = Path(__file__).resolve().parent

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",",":"),allow_nan=False).encode("utf-8")

def read_json(path):
    p=Path(path)
    if p.stat().st_size>LIMIT:raise ValueError("JSON exceeds size limit")
    return json.loads(p.read_text(encoding="utf-8-sig"),object_pairs_hook=clock._unique_pairs)

def read_design(path):
    p=Path(path)
    if p.suffix.lower() in (".hwh",".xsa"):return hwh_design(p)
    return validate_design(read_json(p))

def integer(v):
    if type(v) is int:return v
    if isinstance(v,str) and re.fullmatch(r"0x[0-9a-fA-F]+",v):return int(v,16)
    raise ValueError("Expected integer or hexadecimal")

def validate_design(d):
    if not isinstance(d,dict) or d.get("schema")!=DESIGN or not isinstance(d.get("name"),str) or not d["name"]:
        raise ValueError("Invalid design schema")
    if not isinstance(d.get("provenance"),str) or not d["provenance"]:raise ValueError("Design provenance required")
    if not isinstance(d.get("regions"),list) or len(d["regions"])>2048:raise ValueError("Invalid design regions")
    seen=set()
    for r in d["regions"]:
        if not isinstance(r,dict) or not isinstance(r.get("name"),str) or not r["name"] or r["name"] in seen:
            raise ValueError("Invalid/duplicate region name")
        seen.add(r["name"])
        a,z=integer(r["base"]),integer(r["size"])
        if not (0x40000000<=a<a+z<=0xc0000000):raise ValueError("Not a PS GP PL aperture")
        if r.get("kind","unknown") not in ("unknown","axi_gpio","axi_bram","uartlite"):raise ValueError("Unsupported region kind")
    f=d.get("fclk0_hz")
    if f is not None and (type(f) not in (int,float) or not math.isfinite(f) or not 0<f<=500e6):raise ValueError("Invalid FCLK0 expectation")
    if d.get("gem0_route") not in (None,"EMIO","MIO"):raise ValueError("Invalid GEM0 route")
    return d

def hwh_design(path):
    """Import ONLY PS M_AXI_GP0/1 MEMRANGE records. No guessing from arbitrary IP addresses."""
    path=Path(path)
    if path.stat().st_size>128*1024*1024:raise ValueError("Design exceeds size limit")
    if path.suffix.lower()==".xsa":
        with zipfile.ZipFile(path) as z:
            hits=[i for i in z.infolist() if i.filename.lower().endswith(".hwh") and not i.is_dir()]
            if len(hits)!=1:raise ValueError("XSA must contain exactly one HWH; select HWH explicitly")
            if hits[0].file_size>LIMIT:raise ValueError("HWH exceeds size limit")
            data=z.read(hits[0])
    else:
        if path.stat().st_size>LIMIT:raise ValueError("HWH exceeds size limit")
        data=path.read_bytes()
    # Deny DTD/entities; no external metadata or extraction.
    if re.search(rb"<!\s*(?:DOCTYPE|ENTITY)",data,re.I) or b"\x00" in data:raise ValueError("Only plain XML without DTD/entities")
    root=ET.fromstring(data)
    def tag(e):return e.tag.rsplit("}",1)[-1].upper()
    ps=[e for e in root.iter() if tag(e)=="MODULE" and (e.get("MODTYPE")=="processing_system7" or ":processing_system7:" in e.get("VLNV",""))]
    if len(ps)!=1:raise ValueError("HWH must identify one Zynq-7000 processing_system7 module")
    regions=[]
    for e in ps[0].iter():
        if tag(e)!="MEMRANGE" or e.get("MASTERBUSINTERFACE") not in ("M_AXI_GP0","M_AXI_GP1"):continue
        a,z=integer(e.get("BASEVALUE")),integer(e.get("HIGHVALUE"))+1
        gp=e.get("MASTERBUSINTERFACE")
        lo,hi=(0x40000000,0x80000000) if gp=="M_AXI_GP0" else (0x80000000,0xc0000000)
        if not lo<=a<z<=hi:raise ValueError("MEMRANGE outside selected GP window")
        instance=e.get("INSTANCE") or e.get("SLAVEBUSINTERFACE")
        if not instance:raise ValueError("MEMRANGE missing instance")
        regions.append(dict(name=instance+" @ "+hex(a),base=a,size=z-a,kind="unknown"))
    if not regions:raise ValueError("No explicit PS GP MEMRANGE records in supported HWH layout; use design JSON")
    return validate_design(dict(schema=DESIGN,name=path.name,provenance="HWH metadata; no proof of loaded PL",
                                hwh_sha256=digest(data),regions=regions))

def reference():
    return read_design(HERE/"samples"/"eth125-contract-design.json")

def evaluate(snapshots,design=None,context="Selected snapshots; identity and boot continuity not established"):
    design=copy.deepcopy(validate_design(design if design is not None else reference()))
    snapshots=copy.deepcopy(snapshots)
    for k,s in snapshots.items():
        if k not in VALIDATORS:raise ValueError("Unknown input "+k)
        VALIDATORS[k](s)
    out=[]
    def row(i,group,status,observed,expected,note=""):
        out.append(dict(id=i,group=group,status=status,observed=str(observed),expected=str(expected),note=note))
    def missing(i,group,expected):
        row(i,group,"UNKNOWN","No usable evidence",expected,"Missing or non-Linux snapshot")
    def linux(k):
        s=snapshots.get(k)
        return s if s and s.get("source")=="Live Linux root" else None
    c,r,m,a,t,d=[linux(k) for k in LOADERS]
    for k in LOADERS:
        s=snapshots.get(k)
        row("input-"+k,"Inputs","INFO" if s else "UNKNOWN",
            (s["source"]+" | "+s["captured_at"]) if s else "Not selected","Linux snapshot",
            "Imported or sequential; no proof same boot")
    row("identity","Provenance","UNKNOWN","No live PL identity attestation","Bitstream / XSA identity",
        "Design/historical reference is not proof of current configuration")
    raw={k:VALIDATORS[k](s) for k,s in (("clock",c),("reset",r),("mio",m)) if s}
    # The shared APER and GPIO reset registers cross-check separate inspectors.
    for i,k1,k2,addr in (("shared-aper","clock","mio",0xf800012c),("shared-gpio-reset","reset","mio",0xf800022c)):
        if k1 not in raw or k2 not in raw:missing(i,"PS consistency",f"{k1} = {k2}");continue
        x,y=raw[k1][addr],raw[k2][addr]
        row(i,"PS consistency","MATCH" if x==y else "DIFFERENCE",f"0x{x:08X} / 0x{y:08X}",f"Same register 0x{addr:08X}","Sequential reads; difference may be a state transition")
    if c:
        cs={x.name:x for x in clock.clocks(c)}
        f=cs["FCLK0"]; hz=design.get("fclk0_hz")
        state="UNKNOWN" if hz is None else "DIFFERENCE" if f.state=="STOPPED" else "UNKNOWN" if f.mhz is None or f.state!="CONTINUOUS" else "MATCH" if abs(f.mhz*1e6-hz)<=max(1,hz*1e-6) else "DIFFERENCE"
        row("fclk0","Clock",state,f"{f.mhz:.3f} MHz / {f.state}" if f.mhz is not None else f"unknown MHz / {f.state}",f"{hz} Hz" if hz else "No design frequency","Nominal calculation; not measured")
        g=[cs["GEM0 TX/ref"],cs["GEM0 RX"]]; route=design.get("gem0_route")
        # TX internal PLL does not prove MIO pinmux. EMIO expectation requires both sources.
        state="UNKNOWN" if route!="EMIO" else "MATCH" if all(x.source=="EMIO" and x.state=="EXTERNAL" for x in g) else "DIFFERENCE"
        row("gem0-clock","Ethernet",state,"; ".join(x.name+": "+x.source+" / "+x.state for x in g),route or "Not specified","EMIO clocks external to PS divider; PHY rate not inferred")
    else:
        missing("fclk0","Clock","Design FCLK0");missing("gem0-clock","Ethernet","GEM0 clock route")
    for i,addr,mask,group in (("fclk0-reset",0xf8000240,1,"Reset"),("gem0-reset",0xf8000214,0x51,"Ethernet")):
        if not r:missing(i,group,"Reset bits clear");continue
        value=raw["reset"][addr]&mask
        row(i,group,"MATCH" if value==0 else "DIFFERENCE",hex(value),"0x0","PS reset controls only, not internal PL resets")
    if m:
        warnings=[p for p in mio.pins(m) if p["warnings"]]
        row("mio","MIO / EMIO","INFO",f"54 MIO; {len(warnings)} pin warning(s); "+mio.emio_status(m),"Mux inventory","MIO setup does not prove package/PCB routing")
    else:missing("mio","MIO / EMIO","MIO inventory")
    # Compare only complete available raw sections, not strings from partial captures.
    if a and d and driver.available(d,"iomem") and "UNAVAILABLE" not in a["raw"]["iomem"]:
        x=a["raw"]["iomem"].replace("\r","").strip();y=driver.section_text(d,"iomem").replace("\r","").strip()
        row("iomem","Linux consistency","MATCH" if x==y else "DIFFERENCE",f"AXI {len(x.splitlines())} / Driver {len(y.splitlines())} lines","Exact /proc/iomem text","No bus reads")
    else:missing("iomem","Linux consistency","AXI / Driver iomem")
    if t and d:
        links={(x["bus"],x["device"],x["path"],x["driver"]) for x in t["drivers"]}
        devices=d["inventory"]["devices"]
        # Canonical DT paths in Driver inventory may include sysfs prefix.
        prefix="/sys/firmware/devicetree/base"
        observed={(x["bus"],x["device"],x["of_node"][len(prefix):] or "/",x["driver"]) for x in devices if x["of_node"]==prefix or x["of_node"].startswith(prefix+"/")}
        comparable={x for x in links if d["inventory"]["buses"].get(x[0])=="AVAILABLE"}
        observed={x for x in observed if x[0] in ("platform","amba","i2c","spi","mdio_bus","usb","mmc","sdio")}
        matched=comparable & observed
        state="UNKNOWN" if not comparable or len(comparable)!=len(links) else "MATCH" if comparable==observed else "DIFFERENCE"
        row("dt-links","Linux consistency",state,f"{len(matched)}/{len(comparable)} exact links; {len(observed)} driver of_node links",f"{len(links)} DT links","Exact bus/device/path/driver, not device name inference")
        reg={(x["bus"],x["driver"]) for x in d["inventory"]["registered"]}
        bound=[x for x in devices if x["driver"]!="UNBOUND"]
        found=sum((x["bus"],x["driver"]) in reg for x in bound)
        row("registered","Linux consistency","UNKNOWN" if not bound else "MATCH" if found==len(bound) else "DIFFERENCE",f"{found}/{len(bound)}","Bound drivers registered on same bus","UNBOUND is not necessarily a defect")
    else:
        missing("dt-links","Linux consistency","DT / Driver links");missing("registered","Linux consistency","Bound / registered")
    regions=[]
    if t:
        for p,props in t["nodes"].items():
            if "reg" not in props:continue
            try:regions.extend((p,b,z,dt.status(t["nodes"],p)) for b,z in dt.translated_regs(t["nodes"],p))
            except ValueError:continue
    regions=list(dict.fromkeys(regions))
    if a and t and "UNAVAILABLE" not in a["raw"]["dt"]:
        an,errors=axi.dt_nodes(a)
        pairs=[(p,k,v.hex()) for p,props in an.items() for k,v in props.items()]
        diffs=[(p,k) for p,k,v in pairs if t["nodes"].get(p,{}).get(k)!=v]
        absent=[p for p in an if p not in t["nodes"]]
        state="UNKNOWN" if errors or not pairs else "DIFFERENCE" if diffs or absent else "MATCH"
        row("axi-dt","Linux consistency",state,f"{len(pairs)-len(diffs)}/{len(pairs)} projected properties; {len(absent)} absent nodes","AXI DT projection agrees with full DT","Only properties captured by AXI; not proof of full tree equality")
    else:missing("axi-dt","Linux consistency","AXI DT / full DT")
    if t:
        gems=[p for p,b,z,st in regions if b==0xe000b000 and "cdns,zynq-gem" in (dt.strings(dt.raw(t["nodes"],p,"compatible")) or [])]
        if len(gems)==1:
            p=gems[0]; mode=dt.strings(dt.raw(t["nodes"],p,"phy-mode")) or []
            bound=dt.bindings(t).get(p,[])
            row("gem0-dt","Ethernet","INFO",f"{p} | phy-mode={mode} | "+", ".join(x["driver"] for x in bound),"GEM0 DT declaration","MII interface mode distinct from EMIO routing; binding not a network test")
        else:missing("gem0-dt","Ethernet","Unique GEM0 node")
    else:missing("gem0-dt","Ethernet","GEM0 DT declaration")
    for n,e in enumerate(design["regions"]):
        b,z=integer(e["base"]),integer(e["size"]);i="design-"+str(n)
        if not t:missing(i,"Design / DT",e["name"]);continue
        hits=[(p,x,y,s) for p,x,y,s in regions if x<b+z and b<x+y]
        exact=[h for h in hits if h[1:3]==(b,z) and h[3] in ("okay","okay (implicit)","ok")]
        state="MATCH" if len(exact)==1 and len(hits)==1 else "REVIEW" if hits else "UNKNOWN"
        row(i,"Design / DT",state,"; ".join(f"{p} 0x{x:X}+0x{y:X} {s}" for p,x,y,s in hits) or "No translated overlap observed",
            f"{e['name']} 0x{b:X}+0x{z:X}","Range-only match; absence or partial overlap does not prove hardware absence")
    if t:
        for n,(p,b,z,s) in enumerate(regions):
            if not 0x40000000<=b<b+z<=0xc0000000:continue
            hits=[e for e in design["regions"] if integer(e["base"])<b+z and b<integer(e["base"])+integer(e["size"])]
            if not hits:row("legacy-"+digest(canonical([p,b,z]))[:16],"Design / DT","REVIEW",f"{p} 0x{b:X}+0x{z:X} {s}","No overlap with selected design","DT declaration not covered by known design; no MMIO probe")
    if a and a["source"]=="Live Linux root" and "UNAVAILABLE" not in a["raw"]["iomem"]:
        for n,e in enumerate(design["regions"]):
            b,z=integer(e["base"]),integer(e["size"])
            hits=[(lo,hi,name) for lo,hi,depth,name in axi.iomem(a) if lo<b+z and b<=hi]
            row("resource-"+str(n),"Design / Linux resources","INFO" if hits else "UNKNOWN",
                "; ".join(f"0x{lo:X}-0x{hi:X}: {name}" for lo,hi,name in hits) or "No overlap in /proc/iomem",
                e["name"],"Linux resource metadata, not proof of AXI response")
    else:
        for n,e in enumerate(design["regions"]):missing("resource-"+str(n),"Design / Linux resources",e["name"])
    result=dict(schema=SCHEMA,version=VERSION,context=context,design=design,inputs=snapshots,
                input_sha256={k:digest(canonical(s)) for k,s in snapshots.items()},rows=out)
    result["content_sha256"]=digest(canonical(result))
    return result

def experiment_inputs(experiment):
    """Select most recent saved Linux snapshot per kind after managed state-changing events.
    No inference about unmanaged commands or a different board on SSH.
    """
    entries={"clock":experiment.entries,**{k:getattr(experiment,k+"_entries") for k in LOADERS if k!="clock"}}
    changes=[x["time"] for x in experiment.events if x["kind"] in ("reboot","pcap_done","linux_boot_started")]
    cutoff=max(changes,default="")
    loaded={}
    for k,rows in entries.items():
        if not rows:continue
        x=rows[-1]
        if x["source"]!="Live Linux root" or x["captured_at"]<cutoff:continue
        p=experiment.path/x["snapshot"]
        if digest(p.read_bytes())!=x["sha256"]:raise ValueError("SHA256 mismatch: "+p.name)
        loaded[k]=LOADERS[k](p)
    return loaded

def verify(result):
    if result.get("schema")!=SCHEMA:raise ValueError("Invalid contract schema")
    rebuilt=evaluate(result["inputs"],result["design"],result["context"])
    if result.get("version") in ("0.10.0","1.0.0-rc1","1.0.0","1.1.0","1.2.0","1.3.0","1.3.1","1.3.2","1.3.3","1.4.0"):
        rebuilt["version"]=result["version"]
        rebuilt.pop("content_sha256")
        rebuilt["content_sha256"]=digest(canonical(rebuilt))
    if result!=rebuilt:raise ValueError("Contract data or derived checks mismatch")
    return result

def report(result):
    verify(result)
    lines=["KonSol v"+result["version"]+" | Hardware Contract Inspector",result["context"],
           "No hardware read/write performed by Contract. MATCH = evidence consistency only.",
           "Design: "+result["design"]["name"],"SHA256: "+result["content_sha256"],""]
    for x in result["rows"]:
        lines.append(f"{x['status']} | {x['group']} | {x['id']} | {x['observed']} | expected: {x['expected']} | {x['note']}")
    return "\n".join(lines)+"\n"

def comparison(before,after):
    verify(before);verify(after)
    old={r["id"]:r for r in before["rows"]};new={r["id"]:r for r in after["rows"]}
    if before["design"]!=after["design"]:
        return "DESIGN CHANGED — checks are not directly comparable; review independently."
    changes=[]
    for i in sorted(set(old)|set(new)):
        a,b=old.get(i),new.get(i)
        if i.startswith("input-"):continue
        if a!=b:changes.append(f"{i}: {a['status']+' '+a['observed'] if a else '—'} → {b['status']+' '+b['observed'] if b else '—'}")
    return "\n".join(changes) or "Checked conclusions and observed values unchanged; capture times excluded."

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in LOADERS:p.add_argument("--"+k,type=Path)
    p.add_argument("--design",type=Path);p.add_argument("--verify",type=Path);p.add_argument("--json",type=Path)
    args=p.parse_args()
    result=verify(read_json(args.verify)) if args.verify else evaluate({k:f(getattr(args,k)) for k,f in LOADERS.items() if getattr(args,k)},read_design(args.design) if args.design else None)
    if args.json:
        with args.json.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,ensure_ascii=False)
    print(report(result))
if __name__=="__main__":main()
