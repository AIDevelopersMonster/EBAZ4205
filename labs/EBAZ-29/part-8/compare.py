"""Compare two real Inspector snapshots, ignoring timestamps."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[3]).resolve() if len(sys.argv)>3 else Path(__file__).resolve().parent.parent/'part-7'/'KonSol-1.4.1'))
import ebaz_dt as dt
a,b=[dt.read_snapshot(Path(p)) for p in sys.argv[1:3]]
rows=dt.diff(a,b)
for p,k,st,x,y in rows:
    def fmt(s):
        return bytes.fromhex(s).decode().rstrip('\0').replace('\0',' | ') if p=='/' and k in ('model','compatible') else s
    print(p,k,st,fmt(x),'->',fmt(y))
for i,s in enumerate((a,b)):
    root=s['nodes']['/']
    if root['model']!=('KonSol EBAZ4205 ETH125 v1.%d\0'%i).encode().hex() or root['compatible']!=((b'ebang,ebaz4205\0' if i else b'')+b'xlnx,zynq-7000\0').hex():
        sys.exit('FAIL: check version and snapshot order')
if [(p,k,st) for p,k,st,*_ in rows]!=[('/','compatible','CHANGED'),('/','model','CHANGED')]:
    sys.exit('REVIEW: unexpected differences')
print('PASS DT-02')
