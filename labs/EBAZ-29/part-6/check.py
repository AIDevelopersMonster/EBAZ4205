"""Offline replay of published numbers, or validate a new --run log."""
import csv, hashlib, pathlib, statistics, sys
import ebaz29_6_affinity as bench
root=pathlib.Path(__file__).resolve().parent
def require(ok,msg):
    if not ok: raise ValueError(msg)
def validate(raw):
    lines=raw.splitlines()
    require("MODE affinity" in lines and "N 230000" in lines,"wrong mode/N")
    for i,a in enumerate(["0-1","0","1"]):
        require(f"CHECK mask {i} allowed {a}" in lines,"missing mask check")
    modes=["idle","seq","auto","same","split"]
    for marker in ("BEGIN ","ROW "):
        require([l.split()[1] for l in lines if l.startswith(marker)]==modes,marker)
    for mode,expected in zip(modes,[[],["0-1"]*2,["0-1"]*2,["0"]*2,["0","1"]]):
        a=lines.index("BEGIN "+mode)
        b=next(i for i,l in enumerate(lines) if l.startswith("ROW "+mode+" "))
        work=[l.split() for l in lines[a+1:b] if l.startswith("OK ")]
        require(a<b and sorted(w[1] for w in work)==expected,mode+" affinity")
        require(all(float(w[2])==11385000 for w in work),mode+" sum")
    bench.summary(raw)
def replay():
    for l in (root/"SHA256SUMS").read_text().splitlines():
        digest,name=l.split("  ")
        require(hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name)
    rows=list(csv.DictReader((root/"results.csv").read_text().splitlines()))
    def ratio(r,a,b): return float(r[a+"_s"])/float(r[b+"_s"])
    require([r["run"] for r in rows]==["pilot","1","2","3","4","5","affinity"],"runs")
    print("5 runs mean from printed seconds: %.4fx"%statistics.mean(ratio(r,"seq","auto") for r in rows[1:6]))
    for a,b,v in [("seq","auto",2),("same","split",1.98)]:
        x=ratio(rows[-1],a,b)
        require(round(x,2)==v,"ratio")
        print("%s/%s %.2fx"%(a,b,x))
    for m in [1,2]:
        data=bench.helper(m)
        require(len(data)==152 and data[:4]==b'\x7fELF' and data[92]==m,"helper")
    print("Offline checks PASS")
if __name__=="__main__":
    if len(sys.argv)==1: replay()
    else: validate(pathlib.Path(sys.argv[1]).read_text(encoding="utf8"))
