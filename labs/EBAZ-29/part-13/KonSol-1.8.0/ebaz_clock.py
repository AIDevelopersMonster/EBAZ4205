"""Read-only Zynq-7000 SLCR clock inspector. Frequencies are calculated, not measured."""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import argparse
import json
import math
import re
import uuid

from ebaz_loader import Board, LoaderError

HERE = Path(__file__).resolve().parent
SCHEMA = "konsol-clock-v1"
DEFAULT_HZ = 100_000_000 / 3
REGISTERS = json.loads((HERE / "clock_registers.json").read_text(encoding="utf-8"))["registers"]
BY_NAME = {r["name"]: r for r in REGISTERS}
ADDRESSES = tuple(int(r["address"], 16) for r in REGISTERS)
ADDRESS_SET = set(ADDRESSES)
GAPS = {0xF800011C, *range(0xF80001B0, 0xF80001C4, 4)}


def reference_hz(value):
    # Accept an exact nominal fraction or a decimal in Hz, not MHz.
    try:
        if isinstance(value, bool):
            raise ValueError
        if isinstance(value, str) and "/" in value:
            n, d = value.split("/")
            hz = float(n) / float(d)
        else:
            hz = float(value)
    except (TypeError, ValueError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError("PS_CLK: enter Hz, e.g. 100000000/3") from exc
    if not math.isfinite(hz) or not 1_000_000 <= hz <= 100_000_000:
        raise ValueError("PS_CLK must be 1–100 MHz (input range, not device rating)")
    return hz


def bitfield(value, field):
    return (value >> field["lo"]) & ((1 << (field["hi"] - field["lo"] + 1)) - 1)


def complete(raw):
    if set(raw) != ADDRESS_SET:
        missing = ADDRESS_SET - set(raw)
        extra = set(raw) - ADDRESS_SET
        raise ValueError(f"Incomplete/unknown register set; missing={len(missing)}, extra={len(extra)}")
    if any(type(v) is not int or not 0 <= v <= 0xFFFFFFFF for v in raw.values()):
        raise ValueError("Register value must be an unsigned 32-bit integer")
    return dict(raw)


def snapshot(raw, hz=DEFAULT_HZ, source="Imported text", captured_at=None):
    raw = complete(raw)
    return {
        "schema": SCHEMA, "source": str(source),
        "captured_at": captured_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ps_clk_hz": reference_hz(hz),
        "registers": {f"0x{a:08X}": f"0x{raw[a]:08X}" for a in ADDRESSES},
    }


def raw_values(snap):
    if snap.get("schema") != SCHEMA:
        raise ValueError("Unknown snapshot schema")
    reference_hz(snap["ps_clk_hz"])
    if not isinstance(snap.get("source"), str) or not isinstance(snap.get("captured_at"), str):
        raise ValueError("Snapshot metadata missing")
    vals = {}
    for a, v in snap["registers"].items():
        if not re.fullmatch(r"0x[0-9a-fA-F]{8}", a) or not isinstance(v, str) or not re.fullmatch(r"0x[0-9a-fA-F]{8}", v):
            raise ValueError("Invalid hexadecimal address or value")
        addr = int(a, 16)
        if addr in vals:
            raise ValueError("Duplicate register address")
        vals[addr] = int(v, 16)
    return complete(vals)


def _unique_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("Duplicate JSON key: " + k)
        out[k] = v
    return out


def load_snapshot(path):
    try:
        snap = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_pairs)
        raw_values(snap)
        return snap
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Malformed snapshot") from exc


def parse_text(text, hz=DEFAULT_HZ):
    """Import the original Linux address=value dump, or one-word U-Boot md.l rows."""
    raw = {}
    ignored = set()
    for line in text.splitlines():
        m = re.fullmatch(r"\s*(?:0x)?(f800[0-9a-f]{4})\s*(?:=|:)\s*(?:0x)?([0-9a-f]{8})(?:\s+[^\r\n]*)?", line, re.I)
        if not m:
            continue
        a, v = (int(x, 16) for x in m.groups())
        if a in GAPS:
            ignored.add(a)
        elif a in ADDRESS_SET:
            if a in raw:
                raise ValueError(f"Duplicate address 0x{a:08X}")
            # Do not silently interpret a multiword md.l row as one word.
            if re.match(r"^\s*(?:0x)?[0-9a-f]{8}\s*:\s*[0-9a-f]{8}\s+[0-9a-f]{8}\b", line, re.I):
                raise ValueError("Use one word per md.l row, or the address=value format")
            raw[a] = v
        else:
            raise ValueError(f"Address outside supported SLCR range: 0x{a:08X}")
    suffix = f"; ignored {len(ignored)} undocumented gap addresses" if ignored else ""
    return snapshot(raw, hz, "Imported text" + suffix)


def register_details(snap):
    raw = raw_values(snap)
    out = []
    for r in REGISTERS:
        value = raw[int(r["address"], 16)]
        fields = [{**f, "value": bitfield(value, f)} for f in r["fields"]]
        residue = value & int(r["reserved_mask"], 16)
        warnings = []
        if residue:
            warnings.append(f"Other reserved bits nonzero: 0x{residue:08X} (review UG585)")
        for f in fields:
            if "expected" in f and f["value"] != f["expected"]:
                warnings.append(f'{f["name"]}[{f["hi"]}:{f["lo"]}] differs from documented fixed value')
        out.append({**r, "value": value, "fields": fields, "reserved_value": residue, "warnings": warnings})
    return out


@dataclass(frozen=True)
class Clock:
    name: str
    source: str
    mhz: object
    state: str
    note: str = ""


def clocks(snap):
    details = register_details(snap)
    v = {r["name"]: {f["name"]: f["value"] for f in r["fields"]} for r in details}
    hz = reference_hz(snap["ps_clk_hz"]) / 1e6
    out = [Clock("PS_CLK", "Nominal reference", hz, "ASSUMED", "Not measured")]
    # Each source carries a nominal frequency and whether its operation is confirmed.
    pll = {}
    st = v["PLL_STATUS"]
    for name in ("ARM", "DDR", "IO"):
        c, cfg = v[name + "_PLL_CTRL"], v[name + "_PLL_CFG"]
        n = c["PLL_FDIV"]
        match = next((t for a,b,t in ((37,40,(2,2,250)), (31,33,(2,2,300)), (29,30,(2,12,325))) if a <= n <= b), None)
        actual = (cfg["PLL_CP"], cfg["PLL_RES"], cfg["LOCK_CNT"])
        cfg_note = "CFG matches audited interval" if match == actual else ("CFG mismatch: review UG585" if match else "CFG interval not validated by this version")
        if c["PLL_BYPASS_FORCE"]:
            freq, state, expr = hz, "BYPASS", "PS_CLK (forced bypass)"
        elif c["PLL_BYPASS_QUAL"]:
            freq, state, expr = None, "UNKNOWN", "Bypass depends on boot strap"
        elif c["PLL_PWRDWN"] or c["PLL_RESET"] or n == 0:
            freq, state, expr = None, "INACTIVE", f"PS_CLK × {n}"
        else:
            freq, expr = hz*n, f"PS_CLK × {n}"
            state = "LOCKED" if st[name+"_PLL_LOCK"] and st[name+"_PLL_STABLE"] else "UNLOCKED"
        pll[name] = (freq, state)
        out.append(Clock(name+" PLL", expr, freq, state, cfg_note))
    def add(name, source, divs=(), gate=True, note="", state=None):
        freq, parent = pll.get(source, (None, "EXTERNAL"))
        if any(d == 0 for d in divs):
            freq, note = None, (note+"; zero divider: unknown").strip("; ")
        elif freq is not None:
            for d in divs:freq /= d
        if state is None:
            state = "OFF" if not gate else ("ON" if parent in ("LOCKED","BYPASS") and freq is not None else "UNKNOWN" if parent != "EXTERNAL" or divs else "EXTERNAL")
        if parent=="EXTERNAL" and state=="EXTERNAL":
            note=(note+"; gate enabled" if source!="MIO" or not name.startswith("USB") else note).strip("; ")
        if gate and parent in ("UNLOCKED","INACTIVE","UNKNOWN"):
            note = (note+"; source "+parent).strip("; ")
            if state in ("ON","CONTINUOUS"):state = "UNKNOWN"
        out.append(Clock(name, source + "".join(f" / {d}" for d in divs), freq, state, note))
    def periph(s):return ("IO","IO","ARM","DDR")[s] if s < 4 else "EMIO"
    c = v["ARM_CLK_CTRL"]
    src = ("ARM","ARM","DDR","IO")[c["SRCSEL"]]
    div, mode = c["DIVISOR"], v["CLK_621_TRUE"]["CLK_621_TRUE"]
    for name, ratio, gate in (("CPU_6OR4X",1,"CPU_6OR4XCLKACT"),("CPU_3OR2X",2,"CPU_3OR2XCLKACT"),("CPU_2X",3 if mode else 2,"CPU_2XCLKACT"),("CPU_1X",6 if mode else 4,"CPU_1XCLKACT")):
        add(name,src,(div,ratio),c[gate], "6:3:2:1" if mode else "4:2:2:1")
    out.append(Clock("CPU_PERI gate","ARM_CLK_CTRL",None,"ON" if c["CPU_PERI_CLKACT"] else "OFF"))
    d = v["DDR_CLK_CTRL"]
    for x in (3,2):
        n = d[f"DDR_{x}XCLK_DIVISOR"]
        add(f"DDR_{x}X","DDR",(n,),d[f"DDR_{x}XCLKACT"],"DDR_3X divisor must be even" if x==3 and n%2 else "")
    d = v["DCI_CLK_CTRL"]
    add("DCI","DDR",(d["DIVISOR0"],d["DIVISOR1"]),d["CLKACT"])
    for key,name in (("SMC","SMC"),("LQSPI","QSPI")):
        p = v[key+"_CLK_CTRL"]; add(name+" ref",periph(p["SRCSEL"]),(p["DIVISOR"],),p["CLKACT"])
    for key in ("SDIO","UART","SPI","CAN"):
        p = v[key+"_CLK_CTRL"]
        for i in range(2):
            if key=="CAN" and v["CAN_MIOCLK_CTRL"][f"CAN{i}_REF_SEL"]:
                add(f"CAN{i} ref","MIO",gate=p[f"CLKACT{i}"],note="External MIO; internal divider not applied")
            else:
                divs = (p["DIVISOR0"],p["DIVISOR1"]) if key=="CAN" else (p["DIVISOR"],)
                add(f"{key}{i} ref",periph(p["SRCSEL"]),divs,p[f"CLKACT{i}"])
    for i in range(2):
        p = v[f"GEM{i}_CLK_CTRL"]
        src = periph(p["SRCSEL"])
        add(f"GEM{i} TX/ref",src,() if src=="EMIO" else (p["DIVISOR"],p["DIVISOR1"]),p["CLKACT"],"EMIO frequency not inferable from PLL dividers" if src=="EMIO" else "")
        p = v[f"GEM{i}_RCLK_CTRL"]
        add(f"GEM{i} RX","EMIO" if p["SRCSEL"] else "MIO",gate=p["CLKACT"])
        u = v[f"USB{i}_CLK_CTRL"]
        add(f"USB{i} ULPI","MIO" if u["SRCSEL"] >= 4 else "UNKNOWN SEL",gate=True,note="Frequency not derived; check APER gate",state="EXTERNAL" if u["SRCSEL"] >= 4 else "UNKNOWN")
    p = v["DBG_CLK_CTRL"]; src=periph(p["SRCSEL"]); ds=() if src=="EMIO" else (p["DIVISOR"],)
    add("Debug trace",src,ds,p["CLKACT_TRC"])
    add("TPIU",src,ds+(2,) if ds else (),p["CLKACT_TRC"])
    out.append(Clock("Debug CPU_1X gate","DBG_CLK_CTRL",None,"ON" if p["CPU_1XCLKACT"] else "OFF"))
    p = v["PCAP_CLK_CTRL"]
    add("PCAP_2X",periph(p["SRCSEL"]),(p["DIVISOR"],),p["CLKACT"])
    add("PCAP",periph(p["SRCSEL"]),(p["DIVISOR"],2),p["CLKACT"])
    for i in range(4):
        prefix=f"FPGA{i}_"
        p,t,sta = (v[prefix+k] for k in ("CLK_CTRL","THR_CNT","THR_STA"))
        r = next(r for r in details if r["name"]==prefix+"THR_CTRL")
        last=t["LAST_CNT"]
        state="CONTINUOUS" if r["value"]==0 and last==0 else ("STOPPED" if r["value"]==0 and last==1 else "THROTTLE/UNKNOWN")
        if not p["DIVISOR0"] or not p["DIVISOR1"]:
            if state=="CONTINUOUS":state="UNKNOWN"
        note=f"LAST_CNT={last}, RUNNING={sta['RUNNING']}; configured rate, not measured"
        if (state=="CONTINUOUS" and not sta["RUNNING"]) or (state=="STOPPED" and sta["RUNNING"]):
            note+="; review status (not an independent frequency measurement)"
        add(f"FCLK{i}",periph(p["SRCSEL"]),(p["DIVISOR0"],p["DIVISOR1"]),note=note,state=state)
    for field, gate in v["APER_CLK_CTRL"].items():
        out.append(Clock("APER "+field.split("_CPU_")[0], "AMBA gate", None, "ON" if gate else "OFF", "PS GPIO, not PL AXI GPIO" if field.startswith("GPIO") else "Independent of reference clock gate"))
    out.append(Clock("TOPSW clock disable permission","TOPSW_CLK_CTRL",None,"SET" if v["TOPSW_CLK_CTRL"]["CLK_DIS"] else "CLEAR","Permission field, not a measurement of interconnect activity"))
    return out


def compare(before, after):
    a,b=raw_values(before),raw_values(after)
    return [(r["name"], r["address"], a[int(r["address"],16)], b[int(r["address"],16)]) for r in REGISTERS if a[int(r["address"],16)]!=b[int(r["address"],16)]]


def read_uboot(board, progress=lambda n,t: None):
    board.probe()
    raw={}
    for a in ADDRESSES:
        cmd=f"md.l 0x{a:08x} 1"
        reply=board.command(cmd)
        matches=re.findall(rb"(?:^|[\r\n])"+f"{a:08x}".encode()+rb":[ \t]+([0-9a-f]{8})(?=[ \t\r\n])",reply,re.I)
        if len(matches)!=1:
            raise LoaderError(f"Missing/ambiguous reply to {cmd}; no snapshot saved")
        raw[a]=int(matches[0],16)
        progress(len(raw),len(ADDRESSES))
    return complete(raw)


def linux_request(token):
    addresses=" ".join(f"0x{a:08X}" for a in ADDRESSES)
    # One fixed shell transaction; no redirection, mount, reboot, writes or arbitrary address input.
    return (f"for a in {addresses}; do v=$(devmem \"$a\" 32) || break; "
            f"printf '{token} %s %s\\n' \"$a\" \"$v\"; done; printf '{token}_END\\n'")


def read_linux(board):
    token="KC"+uuid.uuid4().hex[:12]
    cmd=linux_request(token)
    board.port.write(cmd.encode("ascii")+b"\r")
    board.port.flush()
    # Permit the prompt even immediately after END's first newline.
    end=rb"(?:^|[\r\n])"+token.encode()+rb"_END[\r\n]+(?:[^\r\n]*[\r\n]+)*?root@(?:zedboard-zynq7|konsol):[^\r\n]*?#"
    reply=board.wait(end, timeout=35)
    pattern=rb"(?:^|[\r\n])"+token.encode()+rb" (0x[0-9a-fA-F]{8}) (0x[0-9a-fA-F]{8})(?=[\r\n])"
    raw={}
    for a,v in re.findall(pattern,reply):
        addr=int(a,16)
        if addr in raw:raise LoaderError("Duplicate Linux register reply")
        raw[addr]=int(v,16)
    return complete(raw)


def report(snap):
    lines=[f'{snap["source"]} | {snap["captured_at"]} | PS_CLK nominal = {float(reference_hz(snap["ps_clk_hz"]))/1e6:.6f} MHz',
           "Calculated from registers; not physical measurements. OFF/STOPPED frequencies are configured only.",
           f'{"CLOCK":24} {"MHz":>11}  {"STATE":17} SOURCE / NOTE']
    for c in clocks(snap):
        rate="—" if c.mhz is None else f"{c.mhz:.3f}"
        lines.append(f"{c.name:24} {rate:>11}  {c.state:17} {c.source} {c.note}")
    for r in register_details(snap):
        lines.append(f'{r["address"]} {r["name"]} = 0x{r["value"]:08X}')
        lines.extend(f'  {f["name"]}[{f["hi"]}:{f["lo"]}] = {f["value"]}' for f in r["fields"])
        lines.append(f'  other reserved: mask {r["reserved_mask"]}, value 0x{r["reserved_value"]:08X}')
        lines.extend("  CHECK: "+w for w in r["warnings"])
    return "\n".join(lines)+"\n"


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--reference",action="store_true")
    g.add_argument("--import-text",type=Path)
    g.add_argument("--snapshot",type=Path)
    g.add_argument("--port",help="Live U-Boot capture")
    p.add_argument("--at-uboot",action="store_true",help="Board idle at zynq-uboot>; other terminals closed")
    p.add_argument("--ps-clk-hz",default=None,help="Nominal PS_CLK in Hz (default 100000000/3)")
    p.add_argument("--out",type=Path,help="Save JSON to new file")
    p.add_argument("--compare",type=Path,help="Compare against earlier JSON snapshot")
    args=p.parse_args(argv)
    try:
        hz=reference_hz(args.ps_clk_hz if args.ps_clk_hz is not None else DEFAULT_HZ)
        if args.port:
            if not args.at_uboot:p.error("--port requires --at-uboot")
            from ebaz_session import open_serial
            with open_serial(args.port) as port:
                s=snapshot(read_uboot(Board(port,output=lambda x:None)),hz,"Live U-Boot")
        elif args.import_text:
            s=parse_text(args.import_text.read_text(encoding="utf-8-sig"),hz)
        else:
            s=load_snapshot(HERE/"clock_reference.json" if args.reference else args.snapshot)
            if args.ps_clk_hz is not None:s={**s,"ps_clk_hz":hz}
        print(report(s))
        if args.compare:
            old=load_snapshot(args.compare)
            if reference_hz(old["ps_clk_hz"])!=reference_hz(s["ps_clk_hz"]):
                print("NOTE: nominal PS_CLK differs; compare configured rates separately.")
            for name,a,b,c in compare(old,s):print(f"{a} {name}: 0x{b:08X} → 0x{c:08X}")
            print(f"Changed registers: {len(compare(old,s))}/44")
        if args.out:
            with args.out.open("x",encoding="utf-8") as f:json.dump(s,f,indent=2);f.write("\n")
    except (OSError, ValueError, LoaderError, ImportError, KeyboardInterrupt) as exc:
        p.exit(1,f"STOP: {exc}; no further commands sent.\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
