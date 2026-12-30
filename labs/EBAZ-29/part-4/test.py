"""Build a synthetic sysfs tree from the supplied DTS subset and test collect.sh."""
import json, re, subprocess, tempfile
from pathlib import Path
from check import compare, parse, cells

ref = json.loads(Path("board-result.json").read_text())["fields"]
dts = Path("boot.dts").read_text()
with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    def write(path, data):
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    for key in ref:
        if "/" not in key:
            continue
        node, prop = key.rsplit("/", 1)
        block = dts.split("\n" + "\t"*node.count("/") + "\t" + node.split("/")[-1] + " {",1)[1]
        block = block.split("};",1)[0]
        v = re.search(r"^\s*"+re.escape(prop)+r"(?: = (.*?))?;", block, re.M)[1]
        if v is None:
            data = b""
        elif v.startswith("<"):
            data = b"".join(int(x,0).to_bytes(4,"big") for x in v[1:-1].split())
        else:
            data = b"".join(s.encode()+b"\0" for s in re.findall('"([^"]*)"',v))
        write("sys/firmware/devicetree/base/"+key, data)
    import gzip
    for k in ["possible","present","online","offline"]:
        write("sys/devices/system/cpu/"+k, (ref[k]+"\n").encode())
    write("proc/config.gz", gzip.compress(b"CONFIG_CPU_FREQ=y\n# CONFIG_CPUFREQ_DT is not set\nCONFIG_HZ=100\n"))
    write("proc/cpuinfo", b"CPU part : 0xc09\n"*2)
    write("sys/class/regulator/regulator.1/name", b"VCCPINT\n")
    write("sys/devices/system/clocksource/clocksource0/current_clocksource", b"arm_global_timer\n")
    for p in ["sys/devices/system/cpu/cpufreq","sys/bus/platform/devices/cpufreq-dt.0"]:
        (root/p).mkdir(parents=True)
    script = Path("collect.sh").read_text().replace("/sys/",td+"/sys/").replace("/proc/",td+"/proc/")
    raw = subprocess.check_output(["sh","-c",script],text=True)
    got = parse(raw.splitlines())
    assert not compare(ref,got), compare(ref,got)
    assert cells(got["cpus/cpu@0/operating-points"]) == [666665,1000000,333332,1000000]
    assert compare(ref,dict(got,online="0")) == ["online"]
    del got["binding"]
    assert compare(ref,got) == ["binding"]
    print(raw,end="")
