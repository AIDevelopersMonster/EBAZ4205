"""Read-only SLCR capture and DT associations. Zynq-7000, ARM32."""
import hashlib
import ebaz_reset as rst
import ebaz_dt as dt
import clock_tree as ct
from ebaz_clock import snapshot,raw_values,ADDRESSES,HERE

ROOT='/amba/slcr@f8000000/rstc@200'
REF=HERE/'dt/eth125-v1.3-fix.dtb'
# Physical block, CLKC IDs. This map never creates DT consumer references.
MAP={'DDR':('f8006000',[7,8]),'DMAC':('f8003000',[27]),'GPIO':('e000a000',[42]),
     'QSPI':('e000d000',[10,43]),'SMC':('e000e000',[11,44]),'OCM':('f800c000',[])}
for i in range(2):
    for key,addr,ids in [('GEM',0xe000b000,[13,30]),('UART',0xe0000000,[23,40]),
                         ('I2C',0xe0004000,[38]),('SPI',0xe0006000,[25,34]),
                         ('CAN',0xe0008000,[19,36]),('USB',0xe0002000,[28]),
                         ('SDIO',0xe0100000,[21,32])]:
        MAP[key+str(i)]=(f'{addr+i*4096:x}',[x+i for x in ids])

def requests(nodes):
    handles,warn=dt.phandles(nodes)
    out={}
    for p,props in nodes.items():
        if 'resets' not in props:continue
        try:
            names=dt.strings(dt.raw(nodes,p,'reset-names')) or []
            w=dt.cells(dt.raw(nodes,p,'resets'))
            i=k=0
            while i<len(w):
                target=handles.get(w[i])
                if not target:raise ValueError('phandle?')
                n=dt.one(nodes,target,'#reset-cells')
                i+=1
                if n is None or n>64 or i+n>len(w):raise ValueError('#reset-cells?')
                if target==ROOT:
                    if n!=1 or w[i]>=576:raise ValueError('Reset ID вне диапазона')
                    out.setdefault(w[i],[]).append((p,names[k] if k<len(names) else str(k)))
                i+=n
                k+=1
            if names and len(names)!=k:warn.append(p+' reset-names')
        except ValueError as e:warn.append(p+' resets: '+str(e))
    return out,warn

def check(n):
    hz=ct.profile(n)
    if (dt.cells(dt.raw(n,ROOT,'reg'))!=[512,72] or dt.one(n,ROOT,'#reset-cells')!=1
        or 'xlnx,zynq-reset' not in (dt.strings(dt.raw(n,ROOT,'compatible')) or [])
        or dt.phandles(n)[0].get(dt.one(n,ROOT,'syscon'))!=dt.parent(ROOT)):
        raise ValueError('Проверьте rstc@200 и syscon')
    return hz

def capture(args):
    import ebaz_ssh
    s=dt.capture(*args)
    hz=check(s['nodes'])
    addrs=rst.ADDRESSES+ADDRESSES
    lines=ebaz_ssh.run(*args,ct.script().replace('for a in ','for a in '+' '.join(map(hex,rst.ADDRESSES))+' ')).decode('ascii').splitlines()
    values={}
    for i,a in enumerate(addrs):
        key,val=lines[i].split()
        if int(key,16)!=a:raise ValueError('SLCR address mismatch')
        values[a]=int(val,16)
    src='SSH • '+args[0]
    return dict(dt=s,reset=rst.snapshot({a:values[a] for a in rst.ADDRESSES},'Live Linux root'),
                clock=snapshot({a:values[a] for a in ADDRESSES},hz,src),diag=' • '.join(lines[len(addrs):]))

def demo():
    n=ct.parse_blob(REF.read_bytes())[0]
    src='ДЕМО • DT v1.3 fix, архив Clock, пример Reset, без sysfs'
    s=dict(schema=dt.SCHEMA,nodes=n,drivers=[],source=src,captured_at='демо',
           content_sha256=hashlib.sha256(dt.canonical_bytes(n,[])).hexdigest())
    c=ct.demo()[0]
    c.update(source=src,ps_clk_hz=check(n))
    vals=dict.fromkeys(rst.ADDRESSES,0)
    vals.update({0xf8000258:0x480000,0xf800025c:4})
    return dict(dt=s,reset=rst.snapshot(vals,src,'демо'),clock=c,diag=src)

def analyze(b):
    s=dt.validate(b['dt'])
    n=s['nodes']
    if check(n)!=b['clock']['ps_clk_hz']:raise ValueError('PS_CLK не совпадает')
    raw_values(b['clock'])
    c=ct.analyze(b['clock'],n)
    req,warn=requests(n)
    drivers=dt.bindings(s)
    def drv(p):
        return ', '.join(x['bus']+'/'+x['driver'] for x in drivers.get(p,[])) or '—'
    rows=[]
    known=set()
    for reg in rst.details(b['reset']):
        a=int(reg['address'],16)
        for f in reg['fields']:
            name=f['name']
            key=name.split('_')[0]
            if key=='LQSPI':key='QSPI'
            path=''
            ids=[]
            if key in MAP:
                addr,ids=MAP[key]
                path=next((p for p in n if dt.parent(p)=='/amba' and p.endswith('@'+addr)),'')
            elif name.startswith('FPGA'):ids=[15+int(name[4])]
            elif name.startswith('A9_'):
                path='/cpus/cpu@'+name[-1]
                ids=[3]
            rid=None
            if a<=0xf8000244 and f['kind']=='reset':
                rid=(a-0xf8000200)*8+f['lo']
                known.add(rid)
            paths=[path] if path in n else []
            info=[reg['address']+' '+reg['name']+' • '+f['state']]
            for i in ids:
                r=c['rows'][i]
                info.append(f"[{i}] {r['name']} {r['state']} • {r['expr']}")
            for x in c['links']:
                if x['path']==path or (name.startswith('FPGA') and x['id'] in ids):
                    info.append(f"clocks [{x['id']}] → {x['path']} / {x['pin']} • {drv(x['path'])}")
                    if x['path'] not in paths:paths.append(x['path'])
            for p,label in req.get(rid,[]):
                info.append(f'resets [{rid}] → {p} / {label} • {drv(p)}')
                if p not in paths:paths.append(p)
            state=dt.status(n,path) if path in n else ('нет узла' if key in MAP else '—')
            if path in n:info.append(path+' • '+drv(path))
            clocks=' • '.join(c['rows'][i]['name']+' '+c['rows'][i]['state'] for i in ids)
            vals=('RSTC' if a<0xf8000248 else 'SLCR',name,rid if rid is not None else '—',
                  f['state'].split(' /')[0] if f['kind']=='reset' else hex(f['value']),clocks or '—',state,drv(path),len(req.get(rid,[])))
            rows.append((vals,paths,ids,info))
    for rid in req.keys()-known:warn.append(f'ID {rid} вне описанных линий: {req[rid]}')
    title=f"{c['model']} • {drv(ROOT)} • clocks {len(c['links'])} • resets {sum(map(len,req.values()))}"
    return title,rows,warn+c['warnings']
