"""Python 3.8+, offline. Compare a KonSol bundle to the published DT graph."""
import json,sys,csv,struct
from pathlib import Path
base=Path(__file__).resolve().parent
def check(ok,msg):
    if not ok: raise ValueError(msg)
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
d=read(sys.argv[1] if len(sys.argv)>1 else base/'clock-20270102-002830-322664.json')
n=d['nodes']
s=d['snapshot']
a=d['analysis']
if len(sys.argv)==1: check(s==read(base/'manual-copy-58d34f70.json'),'snapshot mismatch')
c=n['/amba/slcr@f8000000/clkc@100']
def strings(h):return bytes.fromhex(h).rstrip(b'\0').decode().split('\0') if h else []
names=strings(c['clock-output-names'])
check(len(names)==48 and int(c['#clock-cells'],16)==1,'CLKC')
check(len(s['registers'])==44 and int(c['ps-clk-frequency'],16)==s['ps_clk_hz']==33333300,'SLCR / PS_CLK')
rows=[]
for path,p in sorted(n.items()):
    if 'clocks' not in p:continue
    pins=strings(p.get('clock-names'))
    status=strings(p.get('status')) or ['okay (implicit)']
    for i,(ph,k) in enumerate(struct.iter_unpack('>II',bytes.fromhex(p['clocks']))):
        check(ph==int(c['phandle'],16) and k<len(names),path)
        rows.append([path,str(i),pins[i] if i<len(pins) else 'clocks[%d]'%i,str(k),names[k],status[0]])
check([[r[0],r[2],int(r[3]),r[5]] for r in rows]==[[l['path'],l['pin'],l['id'],l['status']] for l in a['links']],'analysis mismatch')
with (base/'links.csv').open(encoding='utf8') as f:check(rows==list(csv.reader(f))[1:],'reference graph differs')
print('PASS links=%d consumers=%d IDs=%d disabled_links=%d'%(len(rows),len(set(r[0] for r in rows)),len(set(r[3] for r in rows)),sum(r[5]=='disabled' for r in rows)))
