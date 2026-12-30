"""Offline by default. No shell, network or device access."""
import json, struct, sys
from pathlib import Path

ref = json.loads(Path(__file__).with_name("board-result.json").read_text())
expected = {**ref["dt_hex"], **ref["mmio32"]}

def parse(lines):
    out = {}
    for line in lines:
        k,v = line.rstrip("\r\n").split("=",1)
        if k in out or k not in expected:
            raise ValueError("unexpected or repeated key "+k)
        if k in ref["mmio32"]:
            if not v.lower().startswith("0x") or not 0 <= int(v,16) <= 0xffffffff:
                raise ValueError(k)
            v = f"0x{int(v,16):08X}"
        out[k] = v
    return out

def latency(value):
    rd,wr,setup = struct.unpack(">III", bytes.fromhex(value))
    if not all(1 <= n <= 8 for n in (rd,wr,setup)):
        raise ValueError("latency out of range")
    return ((wr-1)<<8) | ((rd-1)<<4) | (setup-1)

def check(d):
    errors = [k for k in expected if d.get(k) != expected[k]]
    if any(k not in d for k in expected):
        return errors
    for name,addr in [("tag","0xF8F02108"),("data","0xF8F0210C")]:
        if latency(d["arm,"+name+"-latency"]) != int(d[addr],16) & 0x777:
            errors.append(name+" latency mismatch")
    return errors

def report(d):
    aux = int(d["0xF8F02104"],16)
    ways = 16 if aux & 65536 else 8
    way = 8192 << ((aux>>17)&7)
    line = ref["model"]["line_bytes"]
    cfg = int(d["0xF8F00004"],16)
    print("L2 KiB, ways, sets, line bytes:",ways*way//1024,ways,way//line,line)
    print("SCU enable, cores, SMP mask, L1D KiB per core:",int(d["0xF8F00000"],16)&1,
          (cfg&3)+1,(cfg>>4)&15,[16<<((cfg>>i)&3) for i in (8,10)])
    for name in ("tag","data"):
        print(name,hex(latency(d["arm,"+name+"-latency"])))

if __name__ == "__main__":
    try:
        if len(sys.argv)>2:
            raise ValueError("usage: check.py [capture.txt]")
        if len(sys.argv)==2:
            with open(sys.argv[1], encoding="utf-8-sig") as f:
                data = parse(f)
            print("INPUT FILE",sys.argv[1])
        else:
            data = expected
            print("REFERENCE ONLY")
        errors = check(data)
        if errors:
            print("REVIEW",errors)
            sys.exit(1)
        report(data)
        print("MATCH 7 DT + 8 MMIO fields")
    except (ValueError,OSError,struct.error) as e:
        sys.exit("INVALID "+str(e))
