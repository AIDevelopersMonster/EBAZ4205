"""Verify DT-03 from two KonSol Inspector snapshots, in chronological order."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'KonSol-1.5.0'))
import ebaz_dt as dt
def check(ok,message):
    if not ok:raise SystemExit('REVIEW: '+message)
def verify(a,b):
    old,new='/fixedregulator@0','/regulator-vccpint'
    for i,(s,q) in enumerate([(a,old),(b,new)],1):
        n=s['nodes']
        check(q in n and dt.raw(n,'/','model')==('KonSol EBAZ4205 ETH125 v1.%d\0'%i).encode(),'version/order')
        check(dt.raw(n,'/','compatible')==b'ebang,ebaz4205\0xlnx,zynq-7000\0','compatible')
        check(dt.supply_target(n,'/cpus/cpu@0','cpu0-supply')==q and dt.one(n,q,'phandle')==2,'cpu0-supply')
        check(dt.raw(n,q,'regulator-name')==b'VCCPINT\0' and dt.raw(n,q,'compatible')==b'regulator-fixed\0','regulator')
        check(all(dt.one(n,q,'regulator-'+k+'-microvolt')==1000000 for k in ('min','max')),'voltage')
        check(all(dt.raw(n,q,'regulator-'+k+'-on')==b'' for k in ('always','boot')),'flags')
        check(dict(bus='platform',device=q[1:],path=q,driver='reg-fixed-voltage') in s['drivers'],'driver')
    props=lambda s,q:{k:v for k,v in s['nodes'][q].items() if k!='name'}
    check(props(a,old)==props(b,new),'regulator properties changed')
    expected={('/','model','CHANGED'),(old,'node','REMOVED'),(new,'node','ADDED'),('platform'+old,'driver','CHANGED'),('platform'+new,'driver','CHANGED')}
    check({r[:3] for r in dt.diff(a,b)}==expected,'unexpected differences')
    print('PASS DT-03')
if __name__=='__main__':
    if len(sys.argv)!=3:sys.exit('compare.py before.json after.json')
    a,b=map(dt.read_snapshot,sys.argv[1:])
    print(dt.comparison_report(a,b))
    verify(a,b)
