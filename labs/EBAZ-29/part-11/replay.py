"""Offline only. Input is a KonSol TXT capture, never a shell script."""
import sys, json, re
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0,str(root/'KonSol-1.6.1'))
import ebaz_gic as g

def verify(text):
    frames = g.parse(text)
    if len(frames)!=4 or text.startswith("DEMO"):
        raise ValueError("Need a complete four-frame hardware capture")
    a,b,c,d=frames
    irq=a["irq"]
    runs=[f["rows"][irq][3:] for f in frames]
    delta=[y-x for x,y in zip(runs[1],runs[2])]
    errors=re.findall(r'^Err:\s*(\d+)\s*$',text,re.M)
    checks=dict(typer=bool(re.search(r'^TYPER 0x0000fc22$',text,re.I|re.M)),
                route=g.verdict(frames).startswith("PASS"),
                unchanged_neighbors=len({int(f["reg"],16)&0xff00ffff for f in frames if f["reg"]!="NA"})==1,
                no_errors=errors==["0"]*4,
                counters=all(x<=y for p,q in zip(runs,runs[1:]) for x,y in zip(p,q)))
    return dict(status="PASS" if all(checks.values()) else "REVIEW",linux_irq=irq,gic_id=54,
                delta_cpu0=delta[0],delta_cpu1=delta[1],checks=checks,frames=frames)

if __name__=="__main__":
    path=Path(sys.argv[1]) if len(sys.argv)>1 else root/'evidence/run-excerpt.txt'
    try:
        r=verify(path.read_text(encoding='utf-8-sig'))
    except (ValueError,KeyError,OSError) as exc:
        r=dict(status='INVALID',error=str(exc))
    print(json.dumps(dict(source=path.name,**r),indent=2))
    sys.exit({"PASS":0,"REVIEW":1,"INVALID":2}[r["status"]])
