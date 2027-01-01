"""Read-only Zynq address map inventory; never performs MMIO."""
import json,re,uuid
from datetime import datetime,timezone
from pathlib import Path
from ebaz_clock import _unique_pairs
from ebaz_loader import LoaderError

SCHEMA="konsol-axi-v1"
MAP=[
(0,0xfffff,"Low memory","OCM/DDR mapping depends on configuration"),
(0x100000,0x3fffffff,"DDR window","Installed RAM is smaller; see bdinfo/iomem"),
(0x40000000,0x7fffffff,"M_AXI_GP0","PS → PL; window only"),
(0x80000000,0xbfffffff,"M_AXI_GP1","PS → PL; window only"),
(0xe0000000,0xe02fffff,"PS IOP","Peripheral region; includes gaps"),
(0xe1000000,0xe5ffffff,"SMC","Static memory window"),
(0xf8000000,0xf8000bff,"SLCR","System control"),
(0xf8001000,0xf880ffff,"PS system","Includes reserved gaps"),
(0xf8900000,0xf8f02fff,"CPU private region","Includes reserved gaps"),
(0xfc000000,0xfdffffff,"QSPI linear","Configuration dependent"),
(0xfffc0000,0xffffffff,"High OCM","Configuration dependent")]
BASES=[(0xe0000000+i*0x1000,n) for i,n in enumerate(("UART0","UART1","USB0","USB1","I2C0","I2C1","SPI0","SPI1","CAN0","CAN1","PS GPIO","GEM0","GEM1","QSPI","SMC"))]+[(0xe0100000,"SDIO0"),(0xe0101000,"SDIO1"),(0xf8006000,"DDRC"),(0xf8007000,"DevC")]
EXPECTED=(0x41200000,0x4120ffff,"AXI GPIO","ebaz28_eth125_mii_TEST.bit / BT125; design reference, not live proof")
PROPS=("#address-cells","#size-cells","ranges","reg","compatible","status")
SECTIONS=("iomem","dt","drivers")
LINUX_SECTION_TIMEOUT=60

class PartialCapture(LoaderError):
    def __init__(self,raw,section,cause):
        self.raw=raw; self.section=section
        super().__init__(f"Linux {section}: {cause}; completed sections preserved; no further commands sent")

def snapshot(raw,source,captured_at=None):
    s={"schema":SCHEMA,"source":source,"captured_at":captured_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),"raw":raw}
    raw_values(s)
    return s
def raw_values(s):
    if not isinstance(s,dict) or s.get("schema")!=SCHEMA or not all(isinstance(s.get(k),str) for k in ("source","captured_at")):raise ValueError("Invalid AXI snapshot")
    if "capture_note" in s and not isinstance(s["capture_note"],str):raise ValueError("Invalid capture note")
    r=s.get("raw")
    keys={"bdinfo"} if s["source"]=="Live U-Boot" else set(SECTIONS) if s["source"]=="Live Linux root" else set()
    if not keys or not isinstance(r,dict) or set(r)!=keys or any(not isinstance(v,str) or len(v)>65536 for v in r.values()):raise ValueError("Invalid AXI source/sections")
    return r
def load_snapshot(p):
    s=json.loads(Path(p).read_text(encoding="utf-8-sig"),object_pairs_hook=_unique_pairs);raw_values(s);return s
def read_uboot(board):
    b=board.command("bdinfo").decode("ascii","replace")
    if not re.search(r"(?im)^\s*->\s*(start|size)\s*=|^\s*DRAM bank\s*=",b):raise LoaderError("bdinfo DRAM fields absent")
    return {"bdinfo":b}
def linux_section(board,script,on_chunk=None):
    t="KA"+uuid.uuid4().hex[:12]
    cmd=f"echo {t}_BEGIN; {script}; echo {t}_END"
    board.port.write(cmd.encode("ascii")+b"\r");board.port.flush()
    pattern=rb"(?:^|[\r\n])"+t.encode()+rb"_END[\r\n]+(?:[^\r\n]*[\r\n]+)*?root@(?:zedboard-zynq7|konsol):[^\r\n]*?#"
    b=board.wait_buffered(pattern,timeout=LINUX_SECTION_TIMEOUT,on_chunk=on_chunk).decode("ascii","replace")
    m=re.search(r"(?:^|[\r\n])"+t+r"_BEGIN[\r\n]+(.*?)"+r"(?:^|[\r\n])"+t+r"_END(?=[\r\n])",b,re.S)
    if not m:raise LoaderError("Incomplete Linux section")
    return m[1].replace("\r","")
DT_SCRIPT='b=/sys/firmware/devicetree/base; if [ -d "$b" ] && command -v od >/dev/null && command -v tr >/dev/null; then for d in "$b" "$b"/* "$b"/amba/* "$b"/amba_pl/*; do [ -d "$d" ] || continue; n=${d#"$b"}; [ -n "$n" ] || n=/; printf "N|%s\\n" "$n"; for p in #address-cells #size-cells ranges reg compatible status; do [ -f "$d/$p" ] || continue; if v=$(od -An -v -tx1 "$d/$p"); then printf "P|%s|%s|" "$n" "$p"; printf "%s" "$v" | tr -d " \\n\\r\\t"; echo; else echo "ERROR|$n|$p"; fi; done; done; else echo UNAVAILABLE; fi'
# Quote hash-prefixed property names to avoid shell comments.
DT_SCRIPT=DT_SCRIPT.replace("in #address-cells #size-cells","in '#address-cells' '#size-cells'")
DRIVER_SCRIPT='if [ -d /sys/bus/platform/devices ] && command -v readlink >/dev/null; then for d in /sys/bus/platform/devices/*; do [ -d "$d" ] || continue; if [ -L "$d/driver" ]; then v=$(readlink "$d/driver") || v=UNKNOWN; else v=UNBOUND; fi; printf "D|%s|%s\\n" "${d##*/}" "${v##*/}"; done; else echo UNAVAILABLE; fi'
def read_linux(board,on_chunk=None):
    raw={k:"UNAVAILABLE: not attempted" for k in SECTIONS}
    for k,script in zip(SECTIONS,("cat /proc/iomem || echo UNAVAILABLE",DT_SCRIPT,DRIVER_SCRIPT)):
        board.output(f"\n[AXI] Linux {k}: reading (up to {LINUX_SECTION_TIMEOUT} s)\n")
        try:
            raw[k]=linux_section(board,script,on_chunk=on_chunk)
        except (LoaderError,OSError) as exc:
            raw[k]="UNAVAILABLE: incomplete response; "+str(exc)
            raise PartialCapture(raw,k,exc) from exc
    return raw
def iomem(s):
    rows=[]
    for line in raw_values(s).get("iomem","").splitlines():
        m=re.fullmatch(r"(\s*)([0-9a-fA-F]+)-([0-9a-fA-F]+)\s*:\s*(.+)",line)
        if m:rows.append((int(m[2],16),int(m[3],16),len(m[1]),m[4]))
    return rows
def dt_nodes(s):
    nodes={};errors=[]
    for l in raw_values(s).get("dt","").splitlines():
        p=l.split("|")
        if len(p)==2 and p[0]=="N" and p[1].startswith("/"):
            if p[1] in nodes:errors.append("duplicate node "+p[1])
            nodes.setdefault(p[1],{})
        elif len(p)==4 and p[0]=="P" and p[1] in nodes and p[2] in PROPS:
            try:
                if p[2] in nodes[p[1]]:raise ValueError("duplicate")
                nodes[p[1]][p[2]]=bytes.fromhex(p[3])
            except ValueError:errors.append(l)
        elif l:errors.append(l)
    return nodes,errors
def cells(b):
    if len(b)%4:raise ValueError("unaligned cells")
    return [int.from_bytes(b[i:i+4],"big") for i in range(0,len(b),4)]
def count(n,k,default):
    if k not in n:return default
    a=cells(n[k])
    if len(a)!=1 or a[0]>2:raise ValueError("unsupported cell count")
    return a[0]
def num(a):
    v=0
    for i in a:v=(v<<32)|i
    return v
def decode_reg(s):
    nodes,errors=dt_nodes(s);rows=[]
    for path,n in sorted(nodes.items()):
        if "reg" not in n or path=="/":continue
        parent=path.rsplit("/",1)[0] or "/"
        status=n.get("status",b"okay").decode("ascii","replace").strip("\0")
        compat=n.get("compatible",b"").decode("ascii","replace").strip("\0").replace("\0",", ")
        try:
            if parent not in nodes:raise ValueError("parent missing")
            p=nodes[parent]; a=count(p,"#address-cells",2);z=count(p,"#size-cells",1)
            r=cells(n["reg"]);step=a+z
            if not a or not z or len(r)%step or not r:raise ValueError("not a sized MMIO tuple")
            for i in range(0,len(r),step):
                addr=num(r[i:i+a]);size=num(r[i+a:i+step]);phys=None;note=""
                if not size:note="zero size"
                elif parent=="/":phys=addr
                elif parent in ("/amba","/amba_pl") and "ranges" in p:
                    if not p["ranges"]:phys=addr
                    else:
                        pa=count(nodes["/"],"#address-cells",2); rr=cells(p["ranges"]); stride=a+pa+z
                        if not pa or len(rr)%stride:raise ValueError("malformed ranges")
                        hits=[]
                        for j in range(0,len(rr),stride):
                            child=num(rr[j:j+a]);base=num(rr[j+a:j+a+pa]);length=num(rr[j+a+pa:j+stride])
                            if child<=addr and addr+size<=child+length:hits.append(base+addr-child)
                        if len(hits)==1:phys=hits[0]
                        else:note="no unique covering ranges"
                else:note="translation unknown (ranges absent/unsupported bus)"
                if phys is not None and phys+size>1<<32:phys=None;note="outside 32-bit PS map"
                rows.append((path,addr,size,phys,status,compat,note))
        except ValueError as e:errors.append(path+": "+str(e))
    return rows,errors
def drivers(s):
    return [tuple(p[1:]) for l in raw_values(s).get("drivers","").splitlines() if len(p:=l.split("|"))==3 and p[0]=="D"]
def hx(x):return "—" if x is None else f"0x{x:08X}"
def expected_assessment(s):
    """Do not confuse the known Vivado aperture with a Linux resource."""
    if s["source"]!="Live Linux root":return "AXI GPIO: Linux evidence not available in U-Boot."
    start,end,_,_=EXPECTED
    raw=raw_values(s)
    dt,_=decode_reg(s)
    d=[f"{p} ({st}, {hx(f)} + {hx(z)})" for p,_,z,f,st,_,_ in dt if f is not None and f<=end and f+z-1>=start]
    io=[f"{n} ({hx(x)}–{hx(y)})" for x,y,_,n in iomem(s) if x<=end and y>=start]
    dr=[f"{p}: {v}" for p,v in drivers(s) if p.lower().startswith("41200000.")]
    return "AXI GPIO 0x41200000 (design): DT "+("UNAVAILABLE" if "UNAVAILABLE" in raw["dt"] else "; ".join(d) or "no overlap observed")+" | iomem "+("UNAVAILABLE" if "UNAVAILABLE" in raw["iomem"] else "; ".join(io) or "no overlap observed")+" | platform "+("UNAVAILABLE" if "UNAVAILABLE" in raw["drivers"] else "; ".join(dr) or "no matching name observed")+". Not a bus-response test."

def report(s):
    r=raw_values(s);lines=["AXI / Address Map Inspector — "+s["source"],s["captured_at"],"No MMIO reads; declarations and resource inventory are not proof of hardware response.", "UG585 map (selected regions):"]
    lines += [f"{hx(a)}–{hx(b)} | {n} | {note}" for a,b,n,note in MAP+[EXPECTED]]
    lines += [expected_assessment(s)]
    if s.get("capture_note"):lines.append("CAPTURE NOTE: "+s["capture_note"])
    if isinstance(s.get("ssh_transport"),dict):lines.append("SSH received bytes/checksums: "+json.dumps(s["ssh_transport"],ensure_ascii=False))
    if "bdinfo" in r:lines += ["","U-Boot bdinfo:",r["bdinfo"],"Linux evidence not applicable in U-Boot."]
    else:
        rows,err=decode_reg(s)
        lines += ["","DT decoded reg (bus address / size / physical / status):"]+[f"{p} | {hx(a)} / {hx(z)} / {hx(f)} | {st} | {c} | {n}" for p,a,z,f,st,c,n in rows]+["DT notes: "+("; ".join(err) or "none"),"","Raw sections (unavailable is not absence):"]
        for k,v in r.items():lines.extend([k,v])
    return "\n".join(lines)+"\n"
def comparison_report(a,b):
    x,y=raw_values(a),raw_values(b)
    if a["source"]!=b["source"]:return "U-Boot vs Linux: different observation layers; absence is not a removal. See individual reports."
    lines=["Same-mode comparison; sequential snapshots, not atomic."]
    for k in x:
        if "UNAVAILABLE" in x[k] or "UNAVAILABLE" in y[k]:lines.append(k+": unavailable in one or both snapshots; no inference")
        elif x[k]==y[k]:lines.append(k+": unchanged")
        elif k=="bdinfo":lines.append(k+": changed (see raw values)")
        else:
            u=set(x[k].splitlines());v=set(y[k].splitlines())
            lines.append(k+":")
            lines.extend("- "+l for l in sorted(u-v));lines.extend("+ "+l for l in sorted(v-u))
    return "\n".join(lines)
