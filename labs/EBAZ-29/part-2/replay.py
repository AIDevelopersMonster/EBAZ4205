"""Offline regression for check.sh on Linux or WSL, Python 3."""
import json
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
rows = json.loads((here / "board-result.json").read_text())["observations"]
source = (here / "aliases.dtsi").read_text()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    dt = root / "sys/firmware/devicetree/base"
    aliases = dt / "aliases"
    aliases.mkdir(parents=True)
    for key, path, cls, node, driver in rows:
        assert f'{key} = "{path}";' in source
        (aliases / key).write_bytes(path.encode() + b"\0")
        dest = dt / node.lstrip("/")
        dest.mkdir(parents=True)
        dev = root / "sys/class" / cls / "device"
        dev.mkdir(parents=True)
        (dev / "of_node").symlink_to(dest)
        drv = root / "sys/bus/platform/drivers" / driver
        drv.mkdir(parents=True, exist_ok=True)
        (dev / "driver").symlink_to(drv)

    def test(code, status):
        p = subprocess.run(["sh", str(here / "check.sh"), str(root)],
                           stdout=subprocess.PIPE, universal_newlines=True)
        lines = p.stdout.splitlines()[1:]
        assert p.returncode == code and len(lines) == 5, p.stdout
        assert lines[0].endswith("\t" + status), p.stdout
        if code == 0:
            assert lines == ["\t".join(row + ["MATCH"]) for row in rows]
        print("PASS", status)

    test(0, "MATCH")
    (aliases / "ethernet0").write_bytes(b"/wrong\0")
    test(1, "DIFFERENCE")
    (aliases / "ethernet0").unlink()
    test(2, "UNKNOWN")
