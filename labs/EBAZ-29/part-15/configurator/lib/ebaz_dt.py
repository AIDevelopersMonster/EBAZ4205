"""Lossless live Device Tree snapshot. Read-only Linux metadata, no MMIO."""
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
LoaderError = ValueError  # local codec only

SCHEMA = "konsol-dt-v1"
MAX_WIRE = 8 * 1024 * 1024
MAX_JSON = 16 * 1024 * 1024
MAX_NODES = 8192
MAX_PROPERTIES = 65536
MAX_PROP = 1024 * 1024
TOKEN_RE = re.compile(r"[A-Za-z0-9]{1,64}")
NAME_RE = re.compile(r"[A-Za-z0-9_.,+?#@-]+")
# sysfs kobject names may contain spaces and parentheses, e.g. PHY drivers.
# Delimiters and control characters remain rejected; no name is executed.
SYSNAME_RE = re.compile(r"(?=[ -~]{1,255}\Z)[^/|]+")
HEX_RE = re.compile(r"[a-f0-9]*")

# No target writes, no temporary target files, no dtc required. od preserves
# zero-length, NULs and arbitrary binary values. Every node/property is framed.
# Drivers are linked by of_node's canonical path, not guessed by basename.
SCRIPT = r'''set -e
export LC_ALL=C
[ "$(id -u)" = 0 ] || { echo "DT requires root" >&2; exit 2; }
command -v od >/dev/null
command -v readlink >/dev/null
if [ -d /sys/firmware/devicetree/base ]; then
    root=/sys/firmware/devicetree/base
elif [ -d /proc/device-tree ]; then
    root=/proc/device-tree
else
    echo "Live device tree unavailable" >&2; exit 3
fi
realroot=$(readlink -f "$root")
[ -n "$realroot" ] && [ -d "$realroot" ]
printf '%s|BEGIN|%s\n' TOKEN "$root"
walk() {
    local dir="$1" rel="$2" f name path
    printf 'N|%s\n' "$rel"
    for f in "$dir"/* "$dir"/.[!.]* "$dir"/..?*; do
        [ -e "$f" ] || [ -L "$f" ] || continue
        name=${f##*/}
        [ ! -L "$f" ] || { echo "Unexpected symlink in DT" >&2; exit 4; }
        if [ -f "$f" ]; then
            printf 'P|%s|%s\n' "$rel" "$name"
            od -An -v -tx1 "$f"
            printf 'E\n'
        elif [ -d "$f" ]; then
            path="${rel%/}/$name"
            walk "$f" "$path"
        else
            echo "Unsupported DT entry" >&2; exit 4
        fi
    done
}
walk "$root" /
printf '%s|DRIVERS\n' TOKEN
for bus in platform amba i2c spi mdio_bus usb mmc sdio; do
    [ -d "/sys/bus/$bus/devices" ] || continue
    for d in "/sys/bus/$bus/devices/"*; do
        [ -d "$d" ] && [ -L "$d/of_node" ] || continue
        target=$(readlink -f "$d/of_node")
        case "$target" in
            "$realroot") p=/ ;;
            "$realroot/"*) p="/${target#"$realroot/"}" ;;
            *) echo "of_node outside live DT" >&2; exit 5 ;;
        esac
        driver=UNBOUND
        if [ -L "$d/driver" ]; then
            link=$(readlink "$d/driver")
            driver=${link##*/}
        fi
        printf 'D|%s|%s|%s|%s\n' "$p" "$bus" "${d##*/}" "$driver"
    done
done
printf '%s|DONE\n' TOKEN
'''

def capture_script(token):
    if not TOKEN_RE.fullmatch(token):
        raise ValueError("Invalid DT token")
    return SCRIPT.replace("TOKEN", token)

def valid_path(p):
    return isinstance(p,str) and (p == "/" or (p.startswith("/") and all(
        NAME_RE.fullmatch(x) and x not in (".","..") for x in p[1:].split("/"))))

def parent(path):
    return path.rsplit("/",1)[0] or "/"

def canonical_bytes(nodes, drivers):
    # Stable across property enumeration, timestamps and SSH transport.
    return json.dumps({"nodes":nodes,"drivers":sorted(drivers,key=lambda x:(
        x["path"],x["bus"],x["device"],x["driver"]))},
        sort_keys=True, ensure_ascii=True, separators=(",",":")).encode("ascii")

def validate(s):
    if not isinstance(s,dict) or s.get("schema") != SCHEMA:
        raise ValueError("Not a Device Tree snapshot")
    nodes=s.get("nodes"); drivers=s.get("drivers")
    if not isinstance(nodes,dict) or "/" not in nodes or len(nodes)>MAX_NODES:
        raise ValueError("DT root missing / invalid node count")
    count=0; total=0
    for p,props in nodes.items():
        if not valid_path(p) or (p!="/" and parent(p) not in nodes) or not isinstance(props,dict):
            raise ValueError("Invalid DT path/parent")
        for name,h in props.items():
            count+=1
            if (not isinstance(name,str) or not NAME_RE.fullmatch(name) or name in (".","..")
                or not isinstance(h,str) or len(h)>MAX_PROP*2 or len(h)%2 or not HEX_RE.fullmatch(h)):
                raise ValueError("Invalid DT property")
            total+=len(h)//2
    if count==0 or count>MAX_PROPERTIES or total>MAX_WIRE: raise ValueError("DT exceeds limits")
    if not isinstance(drivers,list) or len(drivers)>MAX_NODES: raise ValueError("Invalid driver list")
    keys=set()
    for d in drivers:
        if not isinstance(d,dict) or set(d)!={"path","bus","device","driver"} or not isinstance(d["path"],str) or d["path"] not in nodes:
            raise ValueError("Invalid driver linkage")
        for k in ("bus","device","driver"):
            v=d[k]
            if not isinstance(v,str) or not SYSNAME_RE.fullmatch(v) or v in (".",".."):
                raise ValueError(f"Invalid driver record: {k}={str(v)[:100]!r}, node={d['path'][:120]!r}")
        k=(d["bus"],d["device"])
        if k in keys: raise ValueError("Duplicate driver record")
        keys.add(k)
    proof=s.get("content_sha256")
    if proof != hashlib.sha256(canonical_bytes(nodes,drivers)).hexdigest():
        raise ValueError("DT snapshot SHA256 mismatch")
    if not isinstance(s.get("captured_at"),str) or not isinstance(s.get("source"),str):
        raise ValueError("DT snapshot metadata missing")
    return s

def parse_capture(data,token):
    if not TOKEN_RE.fullmatch(token) or len(data)>MAX_WIRE: raise LoaderError("DT: invalid input/size")
    try:
        lines=data.decode("ascii").splitlines()
        if not lines or lines[0] not in (token+"|BEGIN|/sys/firmware/devicetree/base",token+"|BEGIN|/proc/device-tree"):
            raise ValueError("Missing DT start")
        if lines[-1]!=token+"|DONE" or not data.endswith(b"\n"):raise ValueError("Missing DT final marker")
        nodes={}; drivers=[]; i=1; phase="nodes"; nprops=0
        while i<len(lines)-1:
            line=lines[i]; i+=1
            if line==token+"|DRIVERS" and phase=="nodes":
                phase="drivers";continue
            parts=line.split("|")
            if phase=="nodes" and len(parts)==2 and parts[0]=="N":
                if parts[1] in nodes or len(nodes)>=MAX_NODES:raise ValueError("Duplicate/excess nodes")
                nodes[parts[1]]={}
            elif phase=="nodes" and len(parts)==3 and parts[0]=="P":
                p,name=parts[1:]
                nprops+=1
                if nprops>MAX_PROPERTIES:raise ValueError("Too many DT properties")
                if p not in nodes or name in nodes[p]:raise ValueError("Invalid/duplicate property")
                chunks=[]; size=0
                while i<len(lines)-1 and lines[i]!="E":
                    words=lines[i].split()
                    if not words or any(not re.fullmatch("[0-9a-f]{2}",w) for w in words):
                        raise ValueError("Invalid or incomplete property bytes")
                    size+=len(words)
                    if size>MAX_PROP:raise ValueError("Property too large")
                    chunks.extend(words);i+=1
                if i>=len(lines)-1:raise ValueError("Missing property end")
                i+=1;nodes[p][name]="".join(chunks)
            elif phase=="drivers" and len(parts)==5 and parts[0]=="D":
                drivers.append(dict(zip(("path","bus","device","driver"),parts[1:])))
            else:raise ValueError("Unexpected DT frame")
        if phase!="drivers":raise ValueError("Missing driver section")
        s={"schema":SCHEMA,"source":"Live Linux root","captured_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "dt_root":lines[0].split("|")[2],"nodes":nodes,"drivers":drivers,
           "transport":"SSH DIRECT; host SHA256; non-atomic",
           "wire_bytes":len(data),"wire_sha256":hashlib.sha256(data).hexdigest(),
           "content_sha256":hashlib.sha256(canonical_bytes(nodes,drivers)).hexdigest()}
        return validate(s)
    except (ValueError,UnicodeError) as e:raise LoaderError("DT: "+str(e)) from e

def capture(host,user,key):
    from ebaz_ssh import run
    token="KD"+uuid.uuid4().hex
    return parse_capture(run(host,user,key,capture_script(token),timeout=180,max_output=MAX_WIRE),token)

def read_snapshot(path):
    path=Path(path)
    if path.stat().st_size>MAX_JSON:raise ValueError("DT JSON too large")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("Duplicate JSON key")
            d[k]=v
        return d
    return validate(json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique))

def raw(nodes,path,name):
    h=nodes.get(path,{}).get(name)
    return bytes.fromhex(h) if h is not None else None

def cells(data):
    if data is None or len(data)%4:raise ValueError("Not a complete u32 cell array")
    return [int.from_bytes(data[i:i+4],"big") for i in range(0,len(data),4)]

def strings(data):
    if data is None or not data or data[-1]!=0:return None
    parts=data[:-1].split(b"\0")
    if all(all(32<=c<127 for c in p) for p in parts):
        return [p.decode("ascii") for p in parts]
    return None

def one(nodes,p,k,default=None):
    b=raw(nodes,p,k)
    if b is None:return default
    v=cells(b)
    if len(v)!=1:raise ValueError(k+" must contain one cell")
    return v[0]

def integer(words):
    n=0
    for x in words:n=(n<<32)|x
    return n

def bus_counts(nodes,p):
    a=one(nodes,p,"#address-cells",2);s=one(nodes,p,"#size-cells",1)
    if a>8 or s>8:raise ValueError("Unreasonable bus cell count")
    return a,s

def describe_reg(nodes,p):
    if p=="/":return "root reg: bus context undefined"
    a,s=bus_counts(nodes,parent(p));w=cells(raw(nodes,p,"reg"))
    if a+s==0 or len(w)%(a+s):raise ValueError("reg length does not match parent cells")
    return "; ".join(f"bus address 0x{integer(w[i:i+a]):X}; "+(
        f"size 0x{integer(w[i+a:i+a+s]):X}" if s else "size not encoded")
        for i in range(0,len(w),a+s)) or "empty"

def describe_ranges(nodes,p,k):
    data=raw(nodes,p,k)
    if not data:return "Empty: identity mapping declared"
    if p=="/":raise ValueError("No parent bus")
    a,s=bus_counts(nodes,p);pa,_=bus_counts(nodes,parent(p))
    w=cells(data);n=a+pa+s
    if not n or len(w)%n:raise ValueError("ranges length does not match bus cells")
    return "; ".join(f"child 0x{integer(w[i:i+a]):X} → parent 0x{integer(w[i+a:i+a+pa]):X}; size 0x{integer(w[i+a+pa:i+n]):X}" for i in range(0,len(w),n))

SPEC={"clocks":"#clock-cells","assigned-clocks":"#clock-cells","assigned-clock-parents":"#clock-cells",
      "resets":"#reset-cells","interrupts-extended":"#interrupt-cells","gpios":"#gpio-cells",
      "dmas":"#dma-cells","phys":"#phy-cells","power-domains":"#power-domain-cells","iommus":"#iommu-cells",
      "pwms":"#pwm-cells","mboxes":"#mbox-cells","io-channels":"#io-channel-cells"}
SINGLE={"interrupt-parent","phy-handle","remote-endpoint","msi-parent","operating-points-v2","memory-region"}

def phandles(nodes):
    result={}; ambiguous=set(); warnings=[]
    for p in nodes:
        try:
            a=one(nodes,p,"phandle"); b=one(nodes,p,"linux,phandle")
            if a is not None and b is not None and a!=b:
                ambiguous.update((a,b));warnings.append(p+": phandle disagreement");continue
            n=a if a is not None else b
            if n is None:continue
            if n in (0,0xffffffff):warnings.append(p+": invalid phandle");continue
            if n in result:ambiguous.add(n);warnings.append(p+": duplicate phandle")
            result[n]=p
        except ValueError as e:warnings.append(p+": "+str(e))
    for n in ambiguous:result.pop(n,None)
    return result,warnings

def specifiers(nodes,p,k,handles):
    count_name=SPEC.get(k,"#gpio-cells" if k.endswith(("-gpios","-gpio")) else None)
    if not count_name:return []
    w=cells(raw(nodes,p,k));out=[];i=0
    while i<len(w):
        h=w[i];i+=1
        if h==0 and (count_name in ("#gpio-cells","#clock-cells")):
            out.append("0: empty slot");continue
        target=handles.get(h)
        if not target:raise ValueError(f"unresolved phandle 0x{h:X}; remaining cells not decoded")
        n=one(nodes,target,count_name)
        if n is None or n>64 or i+n>len(w):raise ValueError(f"{target}: missing/invalid {count_name} or truncated args")
        out.append(target+" ["+", ".join(f"0x{x:X}" for x in w[i:i+n])+"]")
        if k=="clocks" and n==1 and "xlnx,ps7-clkc" in (strings(raw(nodes,target,"compatible")) or []):
            names=strings(raw(nodes,target,"clock-output-names")) or []
            if w[i]<len(names):out[-1]+=" → "+names[w[i]]
        i+=n
    return out

def irq_parent(nodes,p,handles):
    # Explicit interrupt-parent is inherited. Without it, traverse ancestors
    # to first interrupt nexus/controller. Do not resolve interrupt-map.
    here=p
    while True:
        if here!=p and "#interrupt-cells" in nodes[here]:return here
        h=one(nodes,here,"interrupt-parent")
        if h is not None:
            if h not in handles:raise ValueError("unresolved interrupt-parent")
            return handles[h]
        if here=="/":raise ValueError("interrupt parent not resolved")
        here=parent(here)

def decode(nodes,p,k,handles=None):
    b=raw(nodes,p,k)
    if b is None:return "missing"
    if handles is None:handles=phandles(nodes)[0]
    try:
        if k.endswith("-supply"):
            q=supply_target(nodes,p,k,handles)
            if not q:return "UNRESOLVED: supply phandle"
            name=strings(raw(nodes,q,"regulator-name")) or []
            lo=one(nodes,q,"regulator-min-microvolt")
            hi=one(nodes,q,"regulator-max-microvolt")
            return " → ".join([q]+name+([voltage(lo)] if lo is not None and lo==hi else []))
        if k in ("regulator-min-microvolt","regulator-max-microvolt"):
            return voltage(one(nodes,p,k))
        if k=="ps-clk-frequency":
            hz=one(nodes,p,k)
            return f"{hz} Гц ({hz/1e6:.6f} МГц)"
        if k=="operating-points":
            vals=cells(b)
            if len(vals)%2:raise ValueError("OPP pair")
            return " | ".join(f"{f/1000:.3f} МГц • {v/1e6:g} В" for f,v in zip(vals[::2],vals[1::2]))
        if k=="reg":return describe_reg(nodes,p)
        if k in ("ranges","dma-ranges"):return describe_ranges(nodes,p,k)
        if not b:return "flag (zero bytes)"
        if k in SPEC or k.endswith(("-gpios","-gpio")):return "; ".join(specifiers(nodes,p,k,handles))
        if k=="interrupts":
            provider=irq_parent(nodes,p,handles);n=one(nodes,provider,"#interrupt-cells")
            w=cells(b)
            if not n or n>64 or len(w)%n:raise ValueError("invalid interrupt specifier size")
            return provider+": "+"; ".join("["+ ", ".join(f"0x{x:X}" for x in w[i:i+n])+"]" for i in range(0,len(w),n))+" (specifier, not Linux IRQ)"
        if k in SINGLE:
            w=cells(b)
            if len(w)!=1:raise ValueError("not a single phandle; binding-specific array")
            return handles.get(w[0],f"unresolved phandle 0x{w[0]:X}")
        if k.startswith("#") or k in ("phandle","linux,phandle","clock-frequency","assigned-clock-rates","reg-shift","reg-io-width","interrupt-controller"):
            return ", ".join(f"{x} (0x{x:X})" for x in cells(b))
        st=strings(b)
        if st is not None:return " | ".join(repr(x) for x in st)
        if len(b)%4==0:return "cells (untyped): "+" ".join(f"0x{x:08X}" for x in cells(b))
        return "binary"
    except ValueError as e:return "UNRESOLVED: "+str(e)

def status(nodes,p):
    b=raw(nodes,p,"status")
    if b is None:return "okay (implicit)"
    s=strings(b)
    return s[0] if s and len(s)==1 else "malformed"

def bindings(s):
    out={}
    for d in s["drivers"]:out.setdefault(d["path"],[]).append(d)
    return out

def diff(before,after):
    a,b=before["nodes"],after["nodes"]; rows=[]
    for p in sorted(set(a)|set(b)):
        if p not in a:rows.append((p,"node","ADDED","",str(len(b[p]))+" properties"));continue
        if p not in b:rows.append((p,"node","REMOVED",str(len(a[p]))+" properties",""));continue
        for k in sorted(set(a[p])|set(b[p])):
            x,y=a[p].get(k),b[p].get(k)
            if x!=y:rows.append((p,k,"ADDED" if x is None else "REMOVED" if y is None else "CHANGED",x,y))
    old={(d["bus"],d["device"]):(d["path"],d["driver"]) for d in before["drivers"]}
    new={(d["bus"],d["device"]):(d["path"],d["driver"]) for d in after["drivers"]}
    for k in sorted(set(old)|set(new)):
        if old.get(k)!=new.get(k):
            rows.append(("/".join(k),"driver","CHANGED",str(old.get(k)),str(new.get(k))))
    return rows

def comparison_report(a,b,hex_mode=False):
    rows=diff(a,b)
    header=(f"База: {a['source']} | {a['captured_at']}\n"
            f"Текущий: {b['source']} | {b['captured_at']}\n"
            f"DT changes: {len(rows)} (nodes/properties/driver links)\n")
    if not rows:return header+"Узлы, свойства и связи драйверов совпадают.\n"
    lines=[header]
    ha,hb=phandles(a["nodes"])[0],phandles(b["nodes"])[0]
    for p,k,st,x,y in rows:
        if not hex_mode and p.startswith("/") and not (k=="node" and st in ("ADDED","REMOVED") and p not in (set(a["nodes"]) & set(b["nodes"]))):
            left=decode(a["nodes"],p,k,ha) if st!="ADDED" else "—"
            right=decode(b["nodes"],p,k,hb) if st!="REMOVED" else "—"
            if left!=right:x,y=left,right
        lines.append(f"{p} | {k} | {st} | {x} → {y}")
    return "\n".join(lines)+"\n"

def translated_regs(nodes,p):
    """Conservative PS address translation: root and explicit simple-bus ranges."""
    if p=="/":return []
    bus=parent(p);a,z=bus_counts(nodes,bus);w=cells(raw(nodes,p,"reg"))
    if not a or not z or not w or len(w)%(a+z):return []
    result=[]
    for i in range(0,len(w),a+z):
        addr=integer(w[i:i+a]);size=integer(w[i+a:i+a+z]);b=bus
        if not size:continue
        while b!="/":
            if "simple-bus" not in (strings(raw(nodes,b,"compatible")) or []) and b not in ("/amba","/amba_pl"):
                break
            rng=raw(nodes,b,"ranges")
            if rng is None:break
            if rng:
                ba,bz=bus_counts(nodes,b);pa,_=bus_counts(nodes,parent(b));rw=cells(rng);n=ba+pa+bz
                if not ba or not pa or not bz or len(rw)%n:break
                hits=[]
                for j in range(0,len(rw),n):
                    lo=integer(rw[j:j+ba]);base=integer(rw[j+ba:j+ba+pa]);length=integer(rw[j+ba+pa:j+n])
                    if lo<=addr and addr+size<=lo+length:hits.append(base+addr-lo)
                if len(hits)!=1:break
                addr=hits[0]
            b=parent(b)
        if b=="/" and addr+size<=1<<32:result.append((addr,size))
    return result

def eth125_reference(s):
    """Known historical reference, NEVER infer the presently loaded PL."""
    nodes=s["nodes"];bs=bindings(s);regions=[];unknown=0
    for p in nodes:
        if p=="/" or "reg" not in nodes[p]:continue
        try:r=translated_regs(nodes,p)
        except ValueError:r=[]
        if not r:unknown+=1
        regions.extend((p,a,z) for a,z in r)
    out=[]
    for label,start,end,note in (
        ("AXI GPIO",0x41200000,0x4120ffff,"ETH125 design reference; GPIO previously board-tested"),
        ("AXI BRAM",0x40000000,0x40001fff,"Legacy factory DT reference; not guaranteed by ETH125"),
        ("UARTLite",0x42c00000,0x42c0000f,"Legacy factory DT reference; not guaranteed by ETH125")):
        matches=[(p,a,z) for p,a,z in regions if a<=end and a+z-1>=start]
        if matches:
            for p,a,z in matches:
                driver=", ".join(x["driver"] for x in bs.get(p,[])) or "no of_node link observed"
                out.append((label,f"0x{start:08X}",p,f"0x{a:08X} + 0x{z:X}",status(nodes,p),driver,note))
        else:out.append((label,f"0x{start:08X}","no translated overlap observed","—","—","—",note))
    return out,unknown

def report(s):
    nodes=s["nodes"]; hs,warnings=phandles(nodes);ds=bindings(s)
    lines=["KonSol Device Tree Inspector",s["source"],s["captured_at"],
           "Read-only metadata; non-atomic. No proof of hardware presence.",
           f"Nodes: {len(nodes)}; properties: {sum(map(len,nodes.values()))}; driver links: {len(s['drivers'])}",
           "Content SHA256: "+s["content_sha256"],"Phandle warnings: "+str(len(warnings)),*warnings]
    ref,unknown=eth125_reference(s)
    lines.extend(["","ETH125 / legacy DT reference; current PL identity NOT verified.",
                  f"reg nodes without translated ranges: {unknown}"])
    lines.extend(" | ".join(row) for row in ref)
    for p in sorted(nodes):
        lines.extend(["",p+" | "+status(nodes,p)])
        lines.extend(f"  device {d['bus']}/{d['device']} → {d['driver']}" for d in ds.get(p,[]))
        for k,h in sorted(nodes[p].items()):
            lines.append(f"  {k} [{len(h)//2} B]: {decode(nodes,p,k,hs)} | HEX={h}")
    return "\n".join(lines)+"\n"

def supply_target(nodes,p,k,handles=None):
    if not k.endswith('-supply'):return None
    if handles is None:handles=phandles(nodes)[0]
    try:return handles.get(one(nodes,p,k))
    except ValueError:return None

def voltage(uv):
    return f'{uv} мкВ ({uv/1000000:.6f}'.rstrip('0').rstrip('.')+' В)'
