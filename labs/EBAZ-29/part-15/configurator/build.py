"""Offline EBAZ4205 board profile builder, Python 3.10+. No device access."""
import sys, json, hashlib, difflib
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'lib'))
import ebaz_dtree as codec
from ebaz_dtree import dt,need
base=root/'base/ebaz4205-v1.2'
def build(name):
    cfg=json.loads((root/'profiles'/f'{name}.json').read_text(encoding='utf-8-sig'))
    src=Path(str(base)+'.dts')
    original=src.read_text(encoding='utf8')
    b,res,cpu=codec.parse_dts(original)
    need((b,res,cpu)==codec.parse_blob(Path(str(base)+'.dtb').read_bytes()),'v1.2 DTS/DTB mismatch')
    optional=json.loads((root/'modules.json').read_text(encoding='utf8'))
    include=set(cfg['include'])
    need(include<=optional.keys(),'Unknown module')
    paths=set(optional.values())
    need(paths-{optional['axi_gpio']}<=b.keys(),'Unknown node')
    drop={v for k,v in optional.items() if k not in include}
    def keep(p):return not any(p==q or p.startswith(q+'/') for q in drop)
    n={p:d.copy() for p,d in b.items() if keep(p)}
    if 'axi_gpio' in include:
        need(not include.intersection({'bram','uartlite'}),'ETH125: remove PL-BRAM and PL-UARTLite first')
        clkc='/amba/slcr@f8000000/clkc@100'
        need(dt.one(n,clkc,'phandle')==1 and dt.strings(dt.raw(n,clkc,'clock-output-names'))[15]=='fclk0','FCLK0 mismatch')
        n[optional['axi_gpio']]={
            'compatible':b'xlnx,axi-gpio-2.0\0xlnx,xps-gpio-1.00.a\0'.hex(),
            'reg':'4120000000010000','gpio-controller':'','#gpio-cells':'00000002',
            'clocks':'000000010000000f','clock-names':b's_axi_aclk\0'.hex(),
            'xlnx,gpio-width':'00000002','xlnx,is-dual':'00000000',
            'xlnx,all-inputs':'00000000','xlnx,all-outputs':'00000001',
            'xlnx,dout-default':'00000003','xlnx,tri-default':'00000000',
            'xlnx,interrupt-present':'00000000','status':b'okay\0'.hex()}
    for k in include:need(optional[k] in n,'Missing parent for '+k)
    changes=cfg.get("status",{})
    need(changes.keys()<=include,"Status without node")
    for key,val in changes.items():
        need(val in ("okay","disabled"),"Invalid status")
        n[optional[key]]["status"]=(val+"\0").encode().hex()
    if "rtc" in include and dt.status(n,optional["rtc"])!="disabled":
        need(dt.status(n,optional["i2c0"])!="disabled","RTC requires enabled I2C0")
    a=n['/aliases']
    for key in list(a):
        if dt.strings(bytes.fromhex(a[key]))[0] not in n:del a[key]
    n['/']['model']=(cfg['model']+'\0').encode().hex()
    for p in b:
        if p.startswith(('/amba/memory-controller@e000e000/flash@e1000000','/amba/slcr@','/amba/ethernet@e000b000','/amba/serial@e0001000','/chosen','/memory','/cpus')):
            need(n.get(p)==b[p],'Protected node '+p)
    for key in ('serial0','ethernet0'):need(a.get(key)==b['/aliases'][key],key)
    errors=codec.issues(n)
    need(not errors,str(errors))
    out=root/'out'/name
    out.mkdir(exist_ok=True,parents=True)
    prefix='ebaz4205-'+name
    source=codec.source(n,res,cpu)
    # Emit a second source with symbolic references for standard dtc.
    sym=[]
    for line in source.splitlines():
        if line.strip()=='clkc@100 {':line=line.replace('clkc@100','clkc: clkc@100')
        if line.strip().startswith('clocks = '):
            words=[int(v,0) for v in line.split('<')[1].split('>')[0].split()]
            need(len(words)%2==0 and all(x==1 for x in words[::2]) and all(x<48 for x in words[1::2]),'CLKC v1.2 only')
            line=line.split('=')[0]+'= '+', '.join('<&clkc %d>'%v for v in words[1::2])+';'
        sym.append(line)
    (out/(prefix+'-linux.dts')).write_bytes(('\n'.join(sym)+'\n').encode())
    need(codec.parse_dts(source)==(n,res,cpu),'DTS roundtrip')
    blob=codec.binary(n,res,cpu)
    need(codec.parse_blob(blob)==(n,res,cpu),'DTB roundtrip')
    project=dict(schema='konsol-editor-1',base=b,nodes=n,reserve=res,cpu=cpu,origin='DTS')
    for ext,data in [('dts',source),('json',json.dumps(project,indent=2)),('diff',''.join(difflib.unified_diff(original.splitlines(True),source.splitlines(True),'v1.2',name)))]:
        (out/(prefix+'.'+ext)).write_bytes(data.encode())
    (out/(prefix+'.dtb')).write_bytes(blob)
    need(codec.load(out/(prefix+'.json'))[0]==(n,res,cpu),'project roundtrip')
    h=dt.phandles(n)[0]
    count=sum(len(dt.specifiers(n,p,'clocks',h)) for p in n if 'clocks' in n[p])
    report=dict(model=cfg['model'],nodes=len(n),clocks=count,removed=sorted(b.keys()-n.keys()),aliases_removed=sorted(b['/aliases'].keys()-a.keys()),disabled=[p for p in n if dt.status(n,p)=='disabled'],bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest())
    (out/'report.json').write_bytes(json.dumps(report,indent=2).encode())
    (out/'profile.json').write_text(json.dumps(cfg,indent=2),encoding='utf8')
    return report
if __name__=='__main__':
    for name in sys.argv[1:] or [f.stem for f in sorted((root/'profiles').glob('*.json'))]:
        need(name in [p.stem for p in (root/'profiles').glob('*.json')],'Unknown profile')
        print(build(name))
