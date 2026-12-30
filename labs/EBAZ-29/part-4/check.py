"""Compare a capture with the published, normalized board evidence."""
import json
import sys
from pathlib import Path

def parse(lines):
    data = {}
    for line in lines:
        k, v = line.rstrip("\r\n").split("\t", 1)
        if not k or k in data:
            raise ValueError("invalid or duplicate key " + k)
        data[k] = v
    return data

def compare(ref, got):
    return [k for k in sorted(ref.keys() | got.keys()) if ref.get(k) != got.get(k)]

def cells(value):
    raw = bytes.fromhex(value)
    if len(raw) % 4:
        raise ValueError("partial cell")
    return [int.from_bytes(raw[i:i+4], "big") for i in range(0, len(raw), 4)]

if __name__ == "__main__":
    ref = json.loads(Path(__file__).with_name("board-result.json").read_text())["fields"]
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        got = parse(f)
    diff = compare(ref, got)
    for k in diff:
        print("REVIEW", k, repr(ref.get(k)), "=>", repr(got.get(k)))
    if diff:
        sys.exit(1)
    clk = "amba/slcr@f8000000/clkc@100/"
    names = bytes.fromhex(got[clk+"clock-output-names"]).decode().split("\0")
    for node in ("cpus/cpu@0", "cpus/cpu@1", "amba/timer@f8f00200"):
        handle, idx = cells(got[node+"/clocks"])
        print(node, handle, idx, names[idx])
    opp = cells(got["cpus/cpu@0/operating-points"])
    print("OPP (kHz, uV)", list(zip(opp[::2], opp[1::2])))
    print("MATCH", len(ref), "fields, no electrical measurements")
