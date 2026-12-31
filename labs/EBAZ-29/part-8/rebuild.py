"""Python 3 + KonSol 1.4.1. Offline, no board access."""
from pathlib import Path
import sys,json,zlib,hashlib
root=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parent/'part-7'/'KonSol-1.4.1'))
import ebaz_dtree as d, ebaz_ddr as m
out=root/'build'
base,r,c=d.load(out/'ebaz4205-v1.0.dtb')[0]
n={p:v.copy() for p,v in base.items()}
n['/']['compatible']=d.value(d.tokens('"ebang,ebaz4205", "xlnx,zynq-7000"'),{})
print('Intermediate',m.sha(d.binary(n,r,c)))
n['/']['model']=b'KonSol EBAZ4205 ETH125 v1.1\0'.hex()
changes=d.changes(base,n)
d.need(len(changes)==2 and len(n)==60)
print(*changes,sep='\n')
b=d.binary(n,r,c)
m.bootcheck(b)
project=dict(schema='konsol-editor-1',base=base,nodes=n,reserve=r,cpu=c,origin='DTB')
for ext,data in [('dtb',b),('dts',d.source(n,r,c).encode()),('json',json.dumps(project,ensure_ascii=False).encode())]:
    p=out/('ebaz4205-v1.1.'+ext)
    p.write_bytes(data)
    d.need(d.load(p)[0]==(n,r,c),ext)
print('PASS',len(b),m.sha(b))
