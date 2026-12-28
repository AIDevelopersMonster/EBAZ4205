"""Verify the public Device Tree evidence using only Python stdlib."""
import hashlib
import json
from datetime import datetime
from pathlib import Path

root = Path(__file__).resolve().parent
m = json.loads((root / "manifest.json").read_text(encoding="utf-8"))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def checked(path, digest):
    b = (root / path).read_bytes()
    assert sha(b) == digest, path
    return b

def canonical(s):
    return json.dumps({"nodes": s["nodes"], "drivers": sorted(s["drivers"], key=lambda x:
        (x["path"], x["bus"], x["device"], x["driver"]))},
        sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")

contents = []
for e in m["snapshots"]:
    s = json.loads(checked(e["path"], e["sha256"]))
    checked(e["report"], e["report_sha256"])
    c = canonical(s)
    assert sha(c) == s["content_sha256"] == e["public_content_sha256"]
    assert s["nodes"][m["redaction"]["node"]][m["redaction"]["property"]] == m["redaction"]["replacement_hex"]
    assert (len(s["nodes"]), sum(map(len, s["nodes"].values())), len(s["drivers"])) == (60, 418, 35)
    assert sum(d["driver"] == "UNBOUND" for d in s["drivers"]) == 15
    assert s["captured_at"] == e["captured_at"]
    assert s["wire_bytes"] == e["source_wire_bytes"] == 34147
    assert s["wire_sha256"] == e["source_wire_sha256"]
    contents.append(c)
assert len(contents) == 3 and all(c == contents[0] for c in contents)
checked("comparison.txt", m["comparison_sha256"])
checked("ssh-extract.txt", m["ssh_extract_sha256"])
actions = json.loads(checked("actions.json", m["actions_sha256"]))
start = None
durations = []
for a in actions:
    if a["action"] != "dt_ssh_capture":
        continue
    t = datetime.fromisoformat(a["time"])
    if a["kind"] == "action":
        assert start is None
        start = t
    elif a["kind"] == "done":
        assert start is not None
        durations.append((t - start).total_seconds())
        start = None
assert start is None and durations == m["capture_duration_seconds"] == [3, 3, 3]
print("PASS: 3 identical public snapshots, 60 nodes, 418 properties, 35 links (20 bound / 15 UNBOUND)")
print("PASS: public snapshot/file/report SHA256; durations", durations)
print("Original source/wire SHA256 are provenance only; the raw source archive is not published.")
