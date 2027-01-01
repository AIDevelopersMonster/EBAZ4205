"""Zynq-7000 read-only MIO/EMIO inspection (UG585 v1.15)."""
import csv, json, re, uuid
from datetime import datetime, timezone
from pathlib import Path
from ebaz_clock import _unique_pairs
from ebaz_loader import LoaderError

HERE=Path(__file__).resolve().parent
SCHEMA="konsol-mio-v1"
UG="https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/"
MUX=json.loads((HERE/"mio_mux.json").read_text(encoding="utf-8"))
with (HERE/"mio_board_reference.csv").open(encoding="utf-8",newline="") as f:
    BOARD={int(r["mio_index"]):r for r in csv.DictReader(f)}
PINS=tuple(0xf8000700+4*i for i in range(54))
TRI=(0xf800080c,0xf8000810)
GATE=0xf800012c
RESET=0xf800022c
BASE=PINS+TRI+(GATE,RESET)
GPIO={0xe000a048:"DATA_2",0xe000a068:"DATA_2_RO",0xe000a284:"DIRM_2",0xe000a288:"OEN_2",
      0xe000a04c:"DATA_3",0xe000a06c:"DATA_3_RO",0xe000a2c4:"DIRM_3",0xe000a2c8:"OEN_3"}
NAMES={**{a:f"MIO_PIN_{i:02d}" for i,a in enumerate(PINS)},
       TRI[0]:"MIO_MST_TRI0",TRI[1]:"MIO_MST_TRI1",GATE:"APER_CLK_CTRL",RESET:"GPIO_RST_CTRL",**GPIO}
ADDRESSES=BASE+tuple(GPIO)
N=len(BASE)
FIELDS=(("TRI_ENABLE",0,0),("L0_SEL",1,1),("L1_SEL",2,2),("L2_SEL",4,3),
        ("L3_SEL",7,5),("Speed",8,8),("IO_Type",11,9),("PULLUP",12,12),
        ("DisableRcvr",13,13),("reserved",31,14))
IOTYPES={1:"LVCMOS18",2:"LVCMOS25",3:"LVCMOS33",4:"HSTL"}
def gpio_allowed(raw):
    return bool(raw[GATE] & (1<<22)) and not bool(raw[RESET]&1)
def complete(raw):
    if not set(BASE)<=set(raw) or set(raw)-set(ADDRESSES):
        raise ValueError("Incomplete/unknown MIO register set")
    optional=set(raw)&set(GPIO)
    if optional and (optional!=set(GPIO) or not gpio_allowed(raw)):
        raise ValueError("Incomplete GPIO bank set or inactive GPIO guard")
    if any(type(v) is not int or not 0<=v<=0xffffffff for v in raw.values()):
        raise ValueError("Invalid 32-bit register")
    return dict(raw)
def snapshot(raw,source="Imported text",captured_at=None):
    raw=complete(raw)
    return {"schema":SCHEMA,"source":source,
            "captured_at":captured_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "registers":{f"0x{a:08X}":f"0x{raw[a]:08X}" for a in ADDRESSES if a in raw}}
def raw_values(snap):
    if not isinstance(snap,dict) or snap.get("schema")!=SCHEMA:raise ValueError("Unknown MIO snapshot schema")
    if not all(isinstance(snap.get(k),str) for k in ("source","captured_at")):raise ValueError("Missing snapshot metadata")
    if not isinstance(snap.get("registers"),dict):raise ValueError("Missing registers")
    raw={}
    for a,v in snap["registers"].items():
        if not all(isinstance(x,str) and re.fullmatch(r"0x[0-9a-fA-F]{8}",x) for x in (a,v)):raise ValueError("Invalid hex register")
        addr=int(a,16)
        if addr in raw:raise ValueError("Duplicate address")
        raw[addr]=int(v,16)
    return complete(raw)
def load_snapshot(path):
    s=json.loads(Path(path).read_text(encoding="utf-8-sig"),object_pairs_hook=_unique_pairs)
    raw_values(s);return s
def parse_text(text):
    raw={}
    for line in text.splitlines():
        m=re.fullmatch(r"\s*(?:0x)?((?:f800|e000)[0-9a-f]{4})\s*(?:=|:)\s*(?:0x)?([0-9a-f]{8})(?:\s+[^\r\n]*)?",line,re.I)
        if not m:continue
        a,v=(int(x,16) for x in m.groups())
        if a not in ADDRESSES or a in raw:raise ValueError("Unknown/duplicate address")
        if re.match(r"^\s*(?:0x)?[0-9a-f]{8}\s*:\s*[0-9a-f]{8}\s+[0-9a-f]{8}\b",line,re.I):raise ValueError("Only one-word md.l lines supported")
        raw[a]=v
    return snapshot(raw)
def pin_fields(v):
    return {name:(v>>lo)&((1<<(hi-lo+1))-1) for name,hi,lo in FIELDS}
def pins(snap):
    raw=raw_values(snap);rows=[]
    for i,a in enumerate(PINS):
        f=pin_fields(raw[a]); level=next((k for k in range(3) if f[f"L{k}_SEL"]),3)
        sel=f[f"L{level}_SEL"];function=MUX[str(i)][str(level)][str(sel)]
        io=IOTYPES.get(f["IO_Type"],"RESERVED")
        master=(raw[TRI[i//32]]>>(i%32))&1
        warnings=[]
        if f["reserved"]:warnings.append("reserved nonzero")
        if io=="RESERVED":warnings.append("IO_Type reserved")
        if function=="RESERVED":warnings.append("selected mux reserved")
        if function.startswith("UNCERTAIN"):warnings.append("UG585 encoding ambiguity")
        if master!=f["TRI_ENABLE"]:warnings.append("TRI differs between sequential reads")
        if f["DisableRcvr"] and io!="HSTL":warnings.append("DisableRcvr only for HSTL")
        rows.append(dict(index=i,address=a,value=raw[a],gpio_bank=i//32,io_bank=500 if i<16 else 501,
                         fields=f,level=level,select=sel,function=function,io=io,
                         speed=("fast" if f["Speed"] else "slow") if f["IO_Type"] in (1,2,3) else "N/A",
                         tri=master,board=BOARD[i],warnings=warnings))
    return rows
def emio_status(snap):
    raw=raw_values(snap)
    if set(GPIO)<=set(raw):return "GPIO banks 2/3 read; PL routing unknown"
    if not raw[GATE]&(1<<22):return "GPIO clock gated; GPIO MMIO not read"
    if raw[RESET]&1:return "GPIO in reset; GPIO MMIO not read"
    return "GPIO registers not included in snapshot"
def emio(snap):
    raw=raw_values(snap)
    if not set(GPIO)<=set(raw):return []
    rows=[]
    for i in range(64):
        bank=i//32+2;bit=i%32
        a=0xe000a000
        d=(raw[a+0x204+0x40*bank]>>bit)&1
        o=(raw[a+0x208+0x40*bank]>>bit)&1
        latch=(raw[a+0x40+4*bank]>>bit)&1
        inp=(raw[a+0x60+4*bank]>>bit)&1
        rows.append((i,54+i,bank,bit,d,o,latch,inp,f"DIRM={d}; EMIOGPIOTN={d&o}"))
    return rows
def reg_text(a,v):
    lines=[f"{NAMES[a]}: 0x{a:08X} = 0x{v:08X}"]
    if a in PINS:
        i=PINS.index(a); f=pin_fields(v)
        lines.extend(f"{n}[{hi}:{lo}] = {f[n]}" for n,hi,lo in FIELDS)
        for k in range(4):
            lines.append(f"L{k} options: "+ " | ".join(f"{s}: {x}" for s,x in MUX[str(i)][str(k)].items()))
        lines.append(UG+f"Register-MIO_PIN_{i:02d}-Details")
    elif a in TRI:
        first=32*TRI.index(a);count=min(54-first,32)
        lines.extend(f"PIN_{first+b}_TRI[{b}] = {(v>>b)&1}" for b in range(count))
        if count<32:lines.append(f"reserved[31:22] = {v>>22}")
        lines.append(UG+f"Register-{NAMES[a]}-Details")
    elif a==GATE:lines.extend([f"GPIO_CPU_1XCLKACT[22] = {(v>>22)&1}","Other clock fields: Clock Inspector",UG+"Register-APER_CLK_CTRL-Details"])
    elif a==RESET:lines.extend([f"GPIO_CPU1X_RST[0] = {v&1}",f"reserved[31:1] = {v>>1}",UG+"Register-GPIO_RST_CTRL-Details"])
    else:lines.extend([f"Bits [31:0]: {v:032b}",UG+"Register-gpio-"+NAMES[a]])
    return "\n".join(lines)
def comparison_report(before,after):
    a,b=raw_values(before),raw_values(after);both=set(a)&set(b)
    changed=[k for k in ADDRESSES if k in both and a[k]!=b[k]]
    lines=[f"Изменено {len(changed)}/{len(both)} общих регистров; совпадает {len(both)-len(changed)}/{len(both)}."]
    for k in ADDRESSES:
        if k not in both:
            if k in a or k in b:lines.append(f"{NAMES[k]}: недоступен в одном снимке; сравнение невозможно")
        elif k in changed:
            lines.append(f"0x{k:08X} {NAMES[k]}: 0x{a[k]:08X} → 0x{b[k]:08X}; XOR 0x{a[k]^b[k]:08X}")
            if k in PINS:
                af,bf=pin_fields(a[k]),pin_fields(b[k])
                lines.extend(f"  {n}[{hi}:{lo}]: {af[n]} → {bf[n]}" for n,hi,lo in FIELDS if af[n]!=bf[n])
            else:lines.append("  Изменившиеся биты: "+", ".join(str(i) for i in range(32) if (a[k]^b[k])&(1<<i)))
    for x,y in zip(pins(before),pins(after)):
        if x["function"]!=y["function"]:lines.append(f"MIO{x['index']}: {x['function']} → {y['function']}")
    return "\n".join(lines)+"\n"
def report(snap):
    raw=raw_values(snap)
    lines=[f"{snap['source']} | {snap['captured_at']}","UG585 v1.15; только чтение; снимок неатомарный.",
           "MIO mux — настройка, не доказательство напряжения/проводки/работоспособности.",
           "PCB reference: AIDevelopersMonster/EBAZ4205 hardware/EBAZ4205_PS_MIO_PINMAP.csv",
           "GPIO banks 0/1 != physical I/O banks 500/501. EMIO PS GPIO != AXI GPIO. DIRM=1 selects the output value; EMIOGPIOTN=DIRM & OEN, not a physical PL pad enable. DATA_RO valid as input when DIRM=0.",
           emio_status(snap),""]
    for r in pins(snap):
        lines.append(f"MIO{r['index']:02d} 0x{r['value']:08X} | L{r['level']}={r['select']} | {r['function']} | {r['io']} | speed={r['speed']} | pullup={r['fields']['PULLUP']} | TRI={r['fields']['TRI_ENABLE']}/{r['tri']} | PCB {r['board']['zynq_ball']} {r['board']['signal_from_public_pinout']} {r['board']['physical_status']}")
        lines.extend(r["warnings"])
    lines.extend(["","EMIO index, PS GPIO index, GPIO bank, bit, DIRM, OEN, DATA, DATA_RO, status"])
    lines.extend(" | ".join(map(str,r)) for r in emio(snap))
    lines.extend(["","REGISTERS"]+[reg_text(a,raw[a]) for a in ADDRESSES if a in raw])
    return "\n".join(lines)+"\n"
def read_uboot(board,progress=lambda n,t:None):
    board.probe();raw={}
    def read(a):
        cmd=f"md.l 0x{a:08x} 1";reply=board.command(cmd)
        matches=re.findall(rb"(?:^|[\r\n])"+f"{a:08x}".encode()+rb":[ \t]+([0-9a-f]{8})(?=[ \t\r\n])",reply,re.I)
        if len(matches)!=1:raise LoaderError("Missing/ambiguous reply to "+cmd)
        return int(matches[0],16)
    for a in BASE:
        raw[a]=read(a);progress(len(raw),len(BASE))
    if gpio_allowed(raw):
        # Recheck both guard registers before optional MMIO.
        raw[GATE]=read(GATE);raw[RESET]=read(RESET)
        if gpio_allowed(raw):
            for a in GPIO:
                raw[a]=read(a);progress(len(raw),len(ADDRESSES))
    return complete(raw)
def linux_request(token,addresses):
    if not re.fullmatch(r"KM[0-9a-f]{12}",token) or tuple(addresses) not in (BASE,(GATE,RESET),tuple(GPIO)):
        raise ValueError("Bad MIO read request")
    addresses=" ".join(f"0x{a:08X}" for a in addresses)
    return (f'for a in {addresses}; do v=$(devmem "$a" 32) || break; '
            f"""printf '{token} %s %s\\n' "$a" "$v"; done; printf '{token}_END\\n'""")
def _linux_read(board,addresses):
    token="KM"+uuid.uuid4().hex[:12]
    board.port.write(linux_request(token,addresses).encode("ascii")+b"\r");board.port.flush()
    end=rb"(?:^|[\r\n])"+token.encode()+rb"_END[\r\n]+(?:[^\r\n]*[\r\n]+)*?root@(?:zedboard-zynq7|konsol):[^\r\n]*?#"
    reply=board.wait(end,timeout=45)
    pattern=rb"(?:^|[\r\n])"+token.encode()+rb" (0x[0-9a-fA-F]{8}) (0x[0-9a-fA-F]{8})(?=[\r\n])"
    raw={}
    for a,v in re.findall(pattern,reply):
        addr=int(a,16)
        if addr in raw:raise LoaderError("Duplicate Linux MIO register reply")
        raw[addr]=int(v,16)
    if set(raw)!=set(addresses):raise LoaderError("Incomplete/unknown Linux MIO response")
    return raw
def read_linux(board):
    raw=_linux_read(board,BASE)
    if gpio_allowed(raw):
        raw.update(_linux_read(board,(GATE,RESET)))
        if gpio_allowed(raw):raw.update(_linux_read(board,tuple(GPIO)))
    return complete(raw)
