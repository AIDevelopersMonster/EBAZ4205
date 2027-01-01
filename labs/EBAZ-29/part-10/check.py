"""EBAZ-29.10. Python 3.8+, standard library."""
import argparse, json, re, subprocess
from pathlib import Path

base = Path(__file__).resolve().parent

def check(raw):
    fields = dict(line.split("=", 1) for line in raw.splitlines()
                  if re.match(r"^\w+=", line))
    expected = dict(model="KonSol EBAZ4205 ETH125 v1.2", bus="simple-bus",
                    address="00000001", size="00000001", ranges="", slcr_ranges="",
                    gem="e000b00000001000", slcr="f800000000001000",
                    clkc="0000010000000100", driver="/sys/bus/platform/drivers/macb",
                    device="/sys/devices/soc0/amba/e000b000.ethernet",
                    node="/sys/firmware/devicetree/base/amba/ethernet@e000b000")
    errors = [k for k,v in expected.items() if fields.get(k) != v]
    def reg(k):
        b = bytes.fromhex(expected[k])
        return int.from_bytes(b[:4],"big"), int.from_bytes(b[4:],"big")
    gem, length = reg("gem")
    slcr, _ = reg("slcr")
    offset, _ = reg("clkc")
    if not re.search(rf"^\s*{gem:x}-{gem+length-1:x}\s*:\s*/amba/ethernet@{gem:x}\s*$",raw,re.M|re.I):
        errors.append("iomem")
    maps = re.findall(rf"^0x([0-9a-f]+)-\S+\s+\d+\s+of_iomap\b.*?phys=(?:0x)?{slcr:x}\b",raw,re.M|re.I)
    log = re.search(r"zynq_clock_init: clkc starts at (?:0x)?([0-9a-f]+)",raw,re.I)
    if not maps: errors.append("vmallocinfo")
    if not log: errors.append("dmesg")
    va = int(log[1],16) if log else None
    if maps and log and va not in [int(m,16)+offset for m in maps]:
        errors.append("clkc_mapping")
    return dict(status="REVIEW" if errors else "PASS", review=errors,
                observed_clk_va=hex(va) if va is not None else None,
                expected_clk_pa=hex(slcr+offset), expected_gem_end=hex(gem+length-1))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    group = p.add_mutually_exclusive_group()
    group.add_argument("--ssh")
    group.add_argument("--file",type=Path)
    a = p.parse_args()
    if a.ssh:
        data = subprocess.check_output(["ssh","-x","-T","--",a.ssh,"sh","-s"],
            input=(base/"collect.sh").read_bytes().replace(b"\r\n",b"\n"),timeout=60)
        path = base/"live.txt"
        path.write_bytes(data)
    else:
        path = a.file or base/"evidence/board.txt"
    result = check(path.read_text(encoding="utf-8"))
    print(json.dumps(dict(source=str(path),**result),indent=2))
    raise SystemExit(int(bool(result["review"])))
