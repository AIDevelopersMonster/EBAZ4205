"""Offline DT-03 rebuild from the bundled KonSol v1.1 base."""
from pathlib import Path
import sys,json,hashlib,zlib
home=Path(__file__).resolve().parent
ks=home/'KonSol-1.5.0'
sys.path.insert(0,str(ks))
import ebaz_dtree as d, ebaz_ddr as m
from ebaz_editor import build
out=home/'build'
out.mkdir(exist_ok=True)
base,r,c=d.load(ks/'dt/ebaz4205-v1.1.dtb')[0]
n,q=d.rename_node(base,'/fixedregulator@0','regulator-vccpint')
d.need(n[q]==base['/fixedregulator@0'])
d.need(d.dt.supply_target(n,'/cpus/cpu@0','cpu0-supply')==q)
n['/']['model']=b'KonSol EBAZ4205 ETH125 v1.2\0'.hex()
b=build(n,r,c)
m.bootcheck(b)
d.need(m.sha(b)=='302d1e83afac6ac102e9898b1fe749ba6a32146e763fc67b39d11560c41fd71f','DTB SHA mismatch')
obj=dict(schema='konsol-editor-1',base=base,nodes=n,reserve=r,cpu=c,origin='DTB')
for ext,data in [('json',json.dumps(obj,ensure_ascii=False).encode()),('dts',d.source(n,r,c).encode()),('dtb',b)]:
    p=out/('ebaz4205-v1.2.'+ext)
    p.write_bytes(data)
    d.need(d.load(p)[0]==(n,r,c),ext)
print('PASS offline',len(b),m.sha(b))
print('DDR size after reservation removal',len(m.prepare(b,None,True)))
