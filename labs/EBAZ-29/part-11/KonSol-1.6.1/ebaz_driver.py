"""Read-only Linux driver inventory, SSH DIRECT. No driver operations or MMIO."""
import base64
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from ebaz_loader import LoaderError

SCHEMA = "konsol-driver-v1"
MAX_WIRE = 4 * 1024 * 1024
MAX_JSON = 12 * 1024 * 1024
MAX_RECORDS = 20000
SECTIONS = ("inventory", "kernel", "modules", "devices", "iomem", "interrupts", "dmesg")
BUSES = ("platform","amba","i2c","spi","mdio_bus","usb","mmc","sdio","pci")
CLASSES = ("net","tty","mtd","mmc_host","gpio","spi_master","i2c-adapter","rtc","watchdog")
TOKEN_RE = re.compile(r"[A-Za-z0-9]{1,64}")
NAME_RE = re.compile(r"(?=[ -~]{1,255}\Z)[^/|]+")
PATH_RE = re.compile(r"/[ -~]{0,4094}")
SCRIPT = r'''set -e
export LC_ALL=C
[ "$(id -u)" = 0 ] || { echo "Driver Inspector requires root" >&2; exit 2; }
command -v readlink >/dev/null
command -v tail >/dev/null
begin() { printf '%s|%s|BEGIN|%s\n' TOKEN "$1" "$2"; }
end() { printf '\n%s|%s|END\n' TOKEN "$1"; }
module_of() {
    if [ -L "$1/module" ]; then
        ml=$(readlink "$1/module")
        printf '%s' "${ml##*/}"
    else
        printf '%s' -
    fi
}
link_of() {
    if [ -L "$1" ]; then readlink -f "$1"; else printf '%s' -; fi
}
begin inventory AVAILABLE
for bus in platform amba i2c spi mdio_bus usb mmc sdio pci; do
    b="/sys/bus/$bus"
    if [ ! -d "$b/devices" ] || [ ! -d "$b/drivers" ]; then
        printf 'B|%s|UNAVAILABLE\n' "$bus"
        continue
    fi
    printf 'B|%s|AVAILABLE\n' "$bus"
    for r in "$b/drivers/"*; do
        [ -d "$r" ] || continue
        m=$(module_of "$r")
        printf 'R|%s|%s|%s\n' "$bus" "${r##*/}" "$m"
    done
    for d in "$b/devices/"*; do
        [ -d "$d" ] || continue
        dr=UNBOUND; m=-
        if [ -L "$d/driver" ]; then
            dl=$(readlink "$d/driver")
            dr=${dl##*/}
            m=$(module_of "$d/driver")
        fi
        o=$(link_of "$d/of_node")
        p=$(readlink -f "$d")
        printf 'D|%s|%s|%s|%s|%s|%s\n' "$bus" "${d##*/}" "$dr" "$m" "$o" "$p"
    done
done
for cls in net tty mtd mmc_host gpio spi_master i2c-adapter rtc watchdog; do
    b="/sys/class/$cls"
    if [ ! -d "$b" ]; then
        printf 'C|%s|UNAVAILABLE\n' "$cls"
        continue
    fi
    printf 'C|%s|AVAILABLE\n' "$cls"
    for d in "$b/"*; do
        [ -d "$d" ] || continue
        p=$(readlink -f "$d")
        dev=$(link_of "$d/device")
        printf 'L|%s|%s|%s|%s\n' "$cls" "${d##*/}" "$p" "$dev"
    done
done
end inventory
begin kernel AVAILABLE
uname -r
end kernel
file_section() {
    if [ -r "$2" ]; then
        begin "$1" AVAILABLE
        cat "$2"
    else
        begin "$1" UNAVAILABLE
    fi
    end "$1"
}
file_section modules /proc/modules
file_section devices /proc/devices
file_section iomem /proc/iomem
file_section interrupts /proc/interrupts
if command -v dmesg >/dev/null && log=$(dmesg 2>/dev/null); then
    begin dmesg AVAILABLE
    printf '%s\n' "$log" | tail -n 250
else
    begin dmesg UNAVAILABLE
fi
end dmesg
printf '%s|DONE\n' TOKEN
'''

def capture_script(token):
    if not TOKEN_RE.fullmatch(token):
        raise ValueError("Invalid driver token")
    return SCRIPT.replace("TOKEN", token)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def canonical(x):
    return json.dumps(x, ensure_ascii=True, sort_keys=True, separators=(",",":")).encode("ascii")

def name(v):
    if not NAME_RE.fullmatch(v) or v in (".",".."):
        raise ValueError("Invalid sysfs name: "+repr(v[:100]))
    return v

def path(v, optional=False):
    if v == "-" and optional:
        return v
    if not PATH_RE.fullmatch(v) or "|" in v or any(c in (".","..") for c in v.split("/")):
        raise ValueError("Invalid sysfs path")
    return v

def inventory(data):
    rows = {"buses":{}, "classes":{}, "registered":[], "devices":[], "class_devices":[]}
    keys = set()
    lines=data.decode("ascii").splitlines()
    if len(lines)>MAX_RECORDS:
        raise ValueError("Too many inventory records")
    for line in lines:
        p=line.split("|")
        if len(p)==3 and p[0] in ("B","C"):
            group,allowed=("buses",BUSES) if p[0]=="B" else ("classes",CLASSES)
            if p[1] not in allowed or p[2] not in ("AVAILABLE","UNAVAILABLE") or p[1] in rows[group]:
                raise ValueError("Invalid/duplicate bus/class record")
            rows[group][p[1]]=p[2]
        elif len(p)==4 and p[0]=="R":
            b,d,m=p[1:]
            if rows["buses"].get(b)!="AVAILABLE":raise ValueError("Unannounced bus")
            key=("R",b,name(d))
            rows["registered"].append(dict(bus=b,driver=d,module=name(m)))
        elif len(p)==7 and p[0]=="D":
            b,d,r,m,o,s=p[1:]
            if rows["buses"].get(b)!="AVAILABLE":raise ValueError("Unannounced bus")
            key=("D",b,name(d))
            if r=="UNBOUND" and m!="-":raise ValueError("Unbound device has module")
            rows["devices"].append(dict(bus=b,device=d,driver=name(r),module=name(m),of_node=path(o,True),sysfs=path(s)))
        elif len(p)==5 and p[0]=="L":
            c,d,s,v=p[1:]
            if rows["classes"].get(c)!="AVAILABLE":raise ValueError("Unannounced class")
            key=("L",c,name(d))
            rows["class_devices"].append(dict(group=c,device=d,sysfs=path(s),device_link=path(v,True)))
        else:
            raise ValueError("Invalid inventory record")
        if p[0] in ("R","D","L"):
            if key in keys:raise ValueError("Duplicate inventory record")
            keys.add(key)
    if set(rows["buses"])!=set(BUSES) or set(rows["classes"])!=set(CLASSES):
        raise ValueError("Missing bus/class status")
    if not any(v=="AVAILABLE" for v in rows["buses"].values()):raise ValueError("No readable sysfs bus")
    for k in ("registered","devices","class_devices"):
        rows[k].sort(key=lambda x:canonical(x))
    return rows

def content(s):
    """Stable structural fields; IRQ counters, kernel log and module refcounts excluded."""
    mods=module_rows(s)
    return {"inventory":s["inventory"],"kernel":section_text(s,"kernel").strip(),
            "module_inventory":None if mods is None else sorted((m["name"],m["size"],m["state"]) for m in mods),
            "devices":section_text(s,"devices") if available(s,"devices") else None,
            "iomem":section_text(s,"iomem") if available(s,"iomem") else None}

def available(s,k):
    return s["sections"][k]["status"]=="AVAILABLE"

def section_bytes(s,k):
    return base64.b64decode(s["sections"][k]["base64"],validate=True)

def section_text(s,k):
    return section_bytes(s,k).decode("utf-8","replace")

def module_rows(s):
    if not available(s,"modules"):return None
    rows=[]
    seen=set()
    for line in section_text(s,"modules").splitlines():
        a=line.split()
        if len(a)<6 or not a[1].isdigit() or not a[2].isdigit() or a[0] in seen:
            raise ValueError("Invalid /proc/modules row")
        seen.add(a[0])
        rows.append(dict(name=a[0],size=int(a[1]),refs=int(a[2]),dependencies=a[3],state=a[4],address=a[5],extra=" ".join(a[6:])))
    return rows

def validate(s):
    if not isinstance(s,dict) or s.get("schema")!=SCHEMA or not isinstance(s.get("source"),str) or not isinstance(s.get("captured_at"),str):
        raise ValueError("Not a Driver Inspector snapshot")
    sections=s.get("sections")
    if not isinstance(sections,dict) or set(sections)!=set(SECTIONS):
        raise ValueError("Missing driver sections")
    size=0
    for k,v in sections.items():
        if not isinstance(v,dict) or v.get("status") not in ("AVAILABLE","UNAVAILABLE") or not isinstance(v.get("base64"),str):
            raise ValueError("Invalid section "+k)
        b=section_bytes(s,k);size+=len(b)
        if v.get("bytes")!=len(b) or v.get("sha256")!=sha(b) or (v["status"]=="UNAVAILABLE" and b):
            raise ValueError("Section integrity failure: "+k)
    if size>MAX_WIRE or not available(s,"inventory") or not available(s,"kernel") or not section_text(s,"kernel").strip():
        raise ValueError("Invalid required sections")
    if s.get("inventory")!=inventory(section_bytes(s,"inventory")):
        raise ValueError("Inventory mismatch")
    if s.get("content_sha256")!=sha(canonical(content(s))):
        raise ValueError("Structural SHA256 mismatch")
    if not isinstance(s.get("wire_bytes"),int) or not size<=s["wire_bytes"]<=MAX_WIRE or not re.fullmatch(r"[a-f0-9]{64}",s.get("wire_sha256","")):
        raise ValueError("Invalid wire metadata")
    return s

def parse_capture(data,token):
    if not TOKEN_RE.fullmatch(token) or len(data)>MAX_WIRE:
        raise LoaderError("Driver: invalid frame size/token")
    t=token.encode("ascii");pos=0;sections={}
    try:
        for k in SECTIONS:
            prefix=t+b"|"+k.encode()
            m=re.match(re.escape(prefix)+rb"\|BEGIN\|(AVAILABLE|UNAVAILABLE)\n",data[pos:])
            if not m:raise ValueError("Missing section "+k)
            pos+=m.end();end=b"\n"+prefix+b"|END\n";j=data.find(end,pos)
            if j<0:raise ValueError("Incomplete section "+k)
            b=data[pos:j];pos=j+len(end)
            sections[k]={"status":m[1].decode(),"bytes":len(b),"sha256":sha(b),"base64":base64.b64encode(b).decode("ascii")}
        if data[pos:]!=t+b"|DONE\n":raise ValueError("Missing final marker or unexpected output")
        s={"schema":SCHEMA,"source":"Live Linux root","captured_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "transport":"SSH DIRECT; host SHA256; non-atomic","sections":sections,"inventory":inventory(section_bytes({"sections":sections},"inventory")),
           "wire_bytes":len(data),"wire_sha256":sha(data)}
        s["content_sha256"]=sha(canonical(content(s)))
        return validate(s)
    except (ValueError,UnicodeError,TypeError,KeyError) as e:
        raise LoaderError("Driver Inspector: "+str(e)) from e

def capture(host,user,key):
    from ebaz_ssh import run
    token="KR"+uuid.uuid4().hex
    return parse_capture(run(host,user,key,capture_script(token),timeout=180,max_output=MAX_WIRE),token)

def read_snapshot(p):
    p=Path(p)
    if p.stat().st_size>MAX_JSON:raise ValueError("Driver snapshot too large")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("Duplicate JSON key")
            d[k]=v
        return d
    try:return validate(json.loads(p.read_text(encoding="utf-8"),object_pairs_hook=unique))
    except (TypeError,KeyError,AttributeError) as e:raise ValueError("Invalid driver snapshot") from e

def counts(s):
    i=s["inventory"];d=i["devices"]
    return {"devices":len(d),"bound":sum(x["driver"]!="UNBOUND" for x in d),"unbound":sum(x["driver"]=="UNBOUND" for x in d),
            "registered":len(i["registered"]),"class_devices":len(i["class_devices"]),"of_node":sum(x["of_node"]!="-" for x in d),
            "modules":None if module_rows(s) is None else len(module_rows(s))}

def irq_rows(s):
    """Parse only rows with an explicit IRQ number and one count per CPU."""
    if not available(s,"interrupts"):return (),{}
    lines=section_text(s,"interrupts").splitlines()
    if not lines:return (),{}
    cpus=tuple(lines[0].split())
    if not cpus or not all(re.fullmatch(r"CPU[0-9]+",x) for x in cpus) or len(set(cpus))!=len(cpus):
        return (),{}
    rows={}
    for line in lines[1:]:
        m=re.match(r"^ *([0-9]+): *(.*)$",line)
        if not m:continue
        a=m[2].split()
        if len(a)<len(cpus) or not all(v.isdecimal() for v in a[:len(cpus)]):continue
        if m[1] in rows:return (),{}
        rows[m[1]]=(tuple(map(int,a[:len(cpus)]))," ".join(a[len(cpus):]))
    return cpus,rows

def irq_deltas(a,b):
    ca,ra=irq_rows(a);cb,rb=irq_rows(b)
    if not ca or ca!=cb:return []
    out=[]
    for n in sorted(ra.keys()&rb.keys(),key=int):
        x,xd=ra[n];y,yd=rb[n]
        if xd!=yd or any(v<u for u,v in zip(x,y)):continue
        d=sum(v-u for u,v in zip(x,y))
        if d:out.append((n,d,yd))
    return out

def comparison_report(a,b):
    old,new=content(a),content(b);lines=[]
    for k in ("buses","classes"):
        for n in sorted(set(old["inventory"][k])|set(new["inventory"][k])):
            x,y=old["inventory"][k].get(n),new["inventory"][k].get(n)
            if x!=y:lines.append(f"{k}/{n}: {x} -> {y}")
    for k,fields in (("devices",("bus","device")),("registered",("bus","driver")),("class_devices",("group","device"))):
        def idx(c):return {tuple(v[f] for f in fields):v for v in c["inventory"][k]}
        x,y=idx(old),idx(new)
        for n in sorted(x.keys()|y.keys()):
            if x.get(n)!=y.get(n):lines.append(f"{k}/{'/'.join(n)}: {x.get(n)} -> {y.get(n)}")
    for k in ("kernel","module_inventory","devices","iomem"):
        if old[k]!=new[k]:lines.append(k+": changed (see raw sections / modules)")
    volatile=[k for k in ("modules","interrupts","dmesg") if a["sections"][k]!=b["sections"][k]]
    irq=irq_deltas(a,b)
    irq_note="\nПрирост IRQ (только совпавшие CPU/описания, без убывания; одна загрузка не доказана):\n"+"\n".join(f"IRQ {n}: +{delta} | {desc}" for n,delta,desc in irq) if irq else ""
    return (f"База: {a['captured_at']} | Текущий: {b['captured_at']}\nСтруктурные изменения: {len(lines)}\n"+
            ("\n".join(lines) if lines else "Топология и стабильные метаданные совпадают.")+
            "\nИзменившиеся динамические секции: "+(", ".join(volatile) or "нет")+"\nСчётчики IRQ, refcounts и dmesg не входят в структурный SHA256.\n"+irq_note+"\n")

def warning_lines(s):
    if not available(s,"dmesg"):return []
    return [l for l in section_text(s,"dmesg").splitlines() if re.search(r"error|fail|warn|timeout|unable|not ready|defer|fault|denied|invalid|not found",l,re.I)]

def report(s):
    c=counts(s);i=s["inventory"]
    lines=["KonSol Driver Inspector",s["source"],s["captured_at"],"Read-only Linux metadata; non-atomic; no MMIO or binding changes.",
           "Structural SHA256: "+s["content_sha256"],"Counts: "+json.dumps(c), "Bus/class availability: "+json.dumps({"buses":i["buses"],"classes":i["classes"]}),
           "Device / driver / module / of_node / sysfs:"]
    lines.extend(" | ".join(d[k] for k in ("bus","device","driver","module","of_node","sysfs")) for d in i["devices"])
    lines.append("\nRegistered drivers (module symlink '-' = not observed, not proof of built-in):")
    lines.extend(" | ".join(d[k] for k in ("bus","driver","module")) for d in i["registered"])
    lines.append("\nClass devices:")
    lines.extend(" | ".join(d[k] for k in ("group","device","sysfs","device_link")) for d in i["class_devices"])
    for k in SECTIONS[1:]:
        lines.extend(["",k+" | "+s["sections"][k]["status"],section_text(s,k)])
    return "\n".join(lines)+"\n"
