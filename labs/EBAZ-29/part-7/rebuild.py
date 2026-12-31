"""Offline rebuild with KonSol 1.4.1. Writes only to build/."""
import hashlib,json,sys,zlib
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here/'KonSol-1.4.1'))
import ebaz_dtree as d
import ebaz_ddr as m
out=here/'build'
out.mkdir(exist_ok=True)
base,r,c=d.load(d.SAMPLE)[0]
for key,model in [('video','KonSol EBAZ4205 ETH125'),('v1.0','KonSol EBAZ4205 ETH125 v1.0')]:
    nodes={p:dict(v) for p,v in base.items()}
    nodes['/']['model']=(model+'\0').encode().hex()
    b=d.binary(nodes,r,c)
    m.bootcheck(b)
    if key=='video':
        d.need(m.sha(b)=='d50473919809844d869f9acdfb220fed3a774060282317f2867b220cb6992c8d','Source mismatch')
    stem='ebaz4205-'+key
    (out/(stem+'.dtb')).write_bytes(b)
    s=d.SAMPLE.read_text(encoding='utf8').replace('EBAZ4205 ETH125 (EBAZ-29.7 draft)',model)
    d.need(d.parse_dts(s)==(nodes,r,c),'DTS mismatch')
    (out/(stem+'.dts')).write_bytes(s.encode())
    project=dict(schema='konsol-editor-1',base=base,nodes=nodes,reserve=r,cpu=c,origin='DTS')
    path=out/(stem+'.json')
    path.write_bytes(json.dumps(project,ensure_ascii=False).encode())
    d.need(d.load(path)[0]==(nodes,r,c),'Project mismatch')
    print(stem,m.describe(b),m.describe(m.prepare(b,None,True)),sep='\n')
