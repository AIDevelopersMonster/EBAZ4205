"""Read-only Zynq-7000 SLCR reset inspector. UG585 v1.15."""
from datetime import datetime, timezone
from pathlib import Path
import json
import re
import uuid
from ebaz_loader import LoaderError
from ebaz_clock import _unique_pairs

HERE = Path(__file__).resolve().parent
SCHEMA = "konsol-reset-v1"
REGISTERS = json.loads((HERE / "reset_registers.json").read_text(encoding="utf-8"))["registers"]
ADDRESSES = tuple(int(r["address"], 16) for r in REGISTERS)
BY_NAME = {r["name"]: r for r in REGISTERS}
BOOT_MODES = {0:"JTAG", 1:"Quad-SPI", 2:"NOR", 4:"NAND", 5:"SD"}
N = len(ADDRESSES)

def complete(raw):
    if set(raw) != set(ADDRESSES):
        raise ValueError("Incomplete/unknown reset register set")
    if any(type(v) is not int or not 0 <= v <= 0xffffffff for v in raw.values()):
        raise ValueError("Invalid 32-bit register value")
    return dict(raw)

def snapshot(raw, source="Imported text", captured_at=None):
    raw = complete(raw)
    return {"schema":SCHEMA, "source":source,
            "captured_at":captured_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "registers":{f"0x{a:08X}":f"0x{raw[a]:08X}" for a in ADDRESSES}}

def raw_values(snap):
    if not isinstance(snap,dict) or snap.get("schema") != SCHEMA:
        raise ValueError("Unknown reset snapshot schema")
    if not all(isinstance(snap.get(k),str) for k in ("source","captured_at")):
        raise ValueError("Missing snapshot metadata")
    if not isinstance(snap.get("registers"),dict): raise ValueError("Missing registers")
    raw={}
    for a,v in snap["registers"].items():
        if not all(isinstance(x,str) and re.fullmatch(r"0x[0-9a-fA-F]{8}",x) for x in (a,v)):
            raise ValueError("Invalid hex register")
        addr=int(a,16)
        if addr in raw: raise ValueError("Duplicate address")
        raw[addr]=int(v,16)
    return complete(raw)

def load_snapshot(path):
    s=json.loads(Path(path).read_text(encoding="utf-8-sig"),object_pairs_hook=_unique_pairs)
    raw_values(s)
    return s

def parse_text(text):
    raw={}
    for line in text.splitlines():
        m=re.fullmatch(r"\s*(?:0x)?(f800[0-9a-f]{4})\s*(?:=|:)\s*(?:0x)?([0-9a-f]{8})(?:\s+[^\r\n]*)?",line,re.I)
        if not m: continue
        a,v=map(lambda x:int(x,16),m.groups())
        if a not in ADDRESSES or a in raw: raise ValueError("Unknown/duplicate address")
        if re.match(r"^\s*(?:0x)?[0-9a-f]{8}\s*:\s*[0-9a-f]{8}\s+[0-9a-f]{8}\b",line,re.I):
            raise ValueError("Only one-word md.l lines supported")
        raw[a]=v
    return snapshot(raw)

def extract(v,f):
    return (v>>f["lo"]) & ((1<<(f["hi"]-f["lo"]+1))-1)

def interpret(f,v):
    kind=f["kind"]
    if kind=="reset": return "ASSERTED / сброс удерживается" if v else "RELEASED / сброс снят"
    if kind=="clock_stop": return "STOP requested" if v else "No STOP request"
    if kind=="pulse": return "Pulse control = 1 (not a sustained status)" if v else "No pulse request observed"
    if kind=="route": return "CPU only" if v else "System level"
    if kind=="reason": return "Flag set" if v else "Flag clear"
    if f["name"]=="PLL_BYPASS": return "Bypass at POR" if v else "PLLs enabled at POR"
    if f["name"]=="BOOT_MODE":
        mode=BOOT_MODES.get(v&7,"Reserved encoding")
        if (v&7)==0: mode+=" / independent" if v&8 else " / cascade"
        return mode+" (strap, not current boot source)"
    return f"0x{v:X}"

def details(snap):
    raw=raw_values(snap); out=[]
    for r in REGISTERS:
        v=raw[int(r["address"],16)]
        fields=[{**f,"value":extract(v,f),"state":interpret(f,extract(v,f))} for f in r["fields"]]
        reserved=[{**f,"value":extract(v,f)} for f in r["reserved"]]
        warnings=[f"Reserved [{f['hi']}:{f['lo']}] nonzero; UG585 expects read-zero" for f in reserved if f["read_zero"] and f["value"]]
        out.append({**r,"value":v,"fields":fields,"reserved":reserved,"warnings":warnings})
    return out

def changes(before,after):
    a=details(before); b=details(after); out=[]
    for x,y in zip(a,b):
        if x["value"]!=y["value"]:
            fields=[(p,q) for p,q in zip(x["fields"],y["fields"]) if p["value"]!=q["value"]]
            reserved=[(p,q) for p,q in zip(x["reserved"],y["reserved"]) if p["value"]!=q["value"]]
            out.append((x,y,fields,reserved))
    return out

def comparison_report(before,after):
    delta=changes(before,after)
    lines=[f"Изменено {len(delta)}/{N}; совпадает {N-len(delta)}/{N}."]
    for a,b,fields,reserved in delta:
        lines.append(f"{a['address']} {a['name']}: 0x{a['value']:08X} → 0x{b['value']:08X}; XOR 0x{a['value']^b['value']:08X}")
        for x,y in fields+reserved:
            lines.append(f"  {x['name']}[{x['hi']}:{x['lo']}]: {x['value']} → {y['value']}")
    return "\n".join(lines)+"\n"

def report(snap):
    lines=[f"{snap['source']} | {snap['captured_at']}","UG585 v1.15; только чтение, снимок неатомарный.",
           "RELEASED не означает работоспособность; REBOOT_STATUS изменяем программно.",
           "FCLKRESETN: вывод PS, не доказательство состояния всех внутренних сбросов PL.",""]
    for r in details(snap):
        lines.append(f"{r['address']} {r['name']} = 0x{r['value']:08X} | POR {r['reset']}")
        for f in r["fields"]:
            lines.append(f"  {f['name']}[{f['hi']}:{f['lo']}] = {f['value']} | {f['state']}")
        for f in r["reserved"]:
            lines.append(f"  reserved[{f['hi']}:{f['lo']}] = {f['value']} | POR {f['reset']} | "+("read-zero" if f["read_zero"] else "не трактовать"))
        lines.extend(r["warnings"])
        lines.append(r["source"])
    return "\n".join(lines)+"\n"

def read_uboot(board,progress=lambda n,t:None):
    board.probe(); raw={}
    for a in ADDRESSES:
        cmd=f"md.l 0x{a:08x} 1"
        reply=board.command(cmd)
        matches=re.findall(rb"(?:^|[\r\n])"+f"{a:08x}".encode()+rb":[ \t]+([0-9a-f]{8})(?=[ \t\r\n])",reply,re.I)
        if len(matches)!=1: raise LoaderError("Missing/ambiguous reply to "+cmd)
        raw[a]=int(matches[0],16);progress(len(raw),N)
    return complete(raw)

def linux_request(token):
    if not re.fullmatch(r"KR[0-9a-f]{12}",token): raise ValueError("Bad token")
    addresses=" ".join(f"0x{a:08X}" for a in ADDRESSES)
    return (f'for a in {addresses}; do v=$(devmem "$a" 32) || break; '
            f"""printf '{token} %s %s\\n' "$a" "$v"; done; printf '{token}_END\\n'""")

def read_linux(board):
    token="KR"+uuid.uuid4().hex[:12]
    board.port.write(linux_request(token).encode("ascii")+b"\r");board.port.flush()
    end=rb"(?:^|[\r\n])"+token.encode()+rb"_END[\r\n]+(?:[^\r\n]*[\r\n]+)*?root@(?:zedboard-zynq7|konsol):[^\r\n]*?#"
    reply=board.wait(end,timeout=35)
    pattern=rb"(?:^|[\r\n])"+token.encode()+rb" (0x[0-9a-fA-F]{8}) (0x[0-9a-fA-F]{8})(?=[\r\n])"
    raw={}
    for a,v in re.findall(pattern,reply):
        addr=int(a,16)
        if addr in raw: raise LoaderError("Duplicate Linux reset register reply")
        raw[addr]=int(v,16)
    return complete(raw)
