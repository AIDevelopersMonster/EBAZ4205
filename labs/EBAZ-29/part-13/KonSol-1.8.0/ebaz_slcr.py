"""SLCR profile for KonSol EBAZ ETH125. No MMIO."""
from pathlib import Path
import re
from itertools import combinations
from ebaz_dtree import parse_blob

ROOT=Path(__file__).resolve().parent
PARENT='slcr@f8000000'
BLOCKS={'clkc@100':(256,256,'xlnx,ps7-clkc'),
        'rstc@200':(512,72,'xlnx,zynq-reset'),
        'pinctrl@700':(1792,512,'xlnx,pinctrl-zynq')}
HOSTS=('zedboard-zynq7','konsol')

def script():
    return (ROOT/'slcr.sh').read_text('ascii')

def hostname_script(old):
    if old not in HOSTS:
        raise ValueError('Неизвестное имя Linux')
    new=HOSTS[1-HOSTS.index(old)]
    return f'''set -eu
PATH=/usr/sbin:/sbin:/usr/bin:/bin
export PATH
f=/proc/sys/kernel/hostname
[ "$(cat "$f")" = "{old}" ] || exit 31
[ "$(tr -d '\\000' < /sys/firmware/devicetree/base/model)" = "KonSol EBAZ4205 ETH125 v1.2" ] || exit 32
printf '%s\\n' '{new}' > "$f"
[ "$(cat "$f")" = "{new}" ] || exit 33
echo "HOST_OK {new}"
'''

def dt_text(h):
    return bytes.fromhex(h).decode('utf8','replace').rstrip('\x00').replace('\x00',', ')

def offline(path):
    nodes=parse_blob(Path(path).read_bytes())[0]
    prefix='/amba/'+PARENT
    data={p.split('/')[-1]:v for p,v in nodes.items()
          if p==prefix or (p.startswith(prefix+'/') and p.count('/')==3)}
    return dict(model=dt_text(nodes['/'].get('model','')),nodes=data,bindings={},maps={},config=[],host='',kernel='')

def parse(text):
    lines=text.splitlines()
    if not lines or lines[0]!='SLCR17' or lines[-1]!='SLCR17_END':
        raise ValueError('Неполный снимок SLCR')
    data=dict(nodes={},bindings={},maps={},config=[],host='',kernel='',model='')
    for line in lines[1:-1]:
        key,_,v=line.partition(' ')
        if key=='NODE':
            node=data['nodes'][v]={}
        elif key=='PROP':
            name,_,h=v.partition(' ')
            bytes.fromhex(h)
            node[name]=h
        elif key=='BIND':
            name,device,driver=v.split()
            data['bindings'][name]=[device,driver]
        elif key in ('HOST','KERNEL'):data[key.lower()]=v
        elif key=='MODEL':data['model']=dt_text(v)
        elif 'CONFIG_' in line:data['config'].append(line)
        else:
            m=re.match(r'^(0x[0-9a-f]+)-\S+\s+\d+\s+(of_iomap|of_syscon_register)\+.*phys=(?:0x)?f8000000\b',line,re.I)
            if m and int(m[1],16):data['maps'].setdefault(m[2],[]).append(int(m[1],16))
    if not data['host'] or PARENT not in data['nodes']:raise ValueError('Нет узла или имени')
    return data

def analyze(data):
    nodes=data['nodes']
    p=nodes[PARENT]
    if len(p.get('reg',''))!=16:raise ValueError('Ожидалась пара 32-битных ячеек SLCR')
    base,size=int(p['reg'][:8],16),int(p['reg'][8:],16)
    warnings=[]
    if (base,size)!=(0xf8000000,4096):warnings.append('reg родителя')
    if p.get('ranges')!='':warnings.append('ranges должен присутствовать и быть пустым')
    if any(p.get(k)!='00000001' for k in ('#address-cells','#size-cells')):warnings.append('формат ячеек')
    if dt_text(p.get('compatible',''))!='xlnx,zynq-slcr, syscon, simple-mfd':warnings.append('compatible SLCR')
    ph=p.get('phandle','')
    if len(ph)!=8 or int(ph,16) in (0,0xffffffff) or p.get('linux,phandle',ph)!=ph:warnings.append('phandle')
    rows=[]
    for name in BLOCKS:
        if name not in nodes:warnings.append('Нет '+name)
    for name,n in nodes.items():
        if name==PARENT:continue
        raw=n.get('reg','')
        if len(raw)!=16:
            warnings.append(name+' • reg');continue
        off,length=int(raw[:8],16),int(raw[8:],16)
        if not length or off+length>size:warnings.append(name+' • за границей SLCR или размер 0')
        if name not in BLOCKS or (off,length,dt_text(n.get('compatible','')))!=BLOCKS[name]:
            warnings.append(name+' • отличается от v1.2')
        ref=n.get('syscon')
        if name in BLOCKS and (ref is not None if name=='clkc@100' else ref!=ph):
            warnings.append(name+' • syscon')
        kind='of_iomap' if name=='clkc@100' else 'of_syscon_register'
        va=data['maps'].get(kind,[])
        mapped=len(va)==1 and base==0xf8000000 and name in BLOCKS and (ref==ph if name!='clkc@100' else ref is None)
        rows.append(dict(name=name,off=off,length=length,start=base+off,end=base+off+length-1,
                         va=va[0]+off if mapped else None,kind=kind,ref=ref))
    rows.sort(key=lambda r:r['off'])
    for x,y in combinations(rows,2):
        if x['end']>=y['start']:warnings.append('Пересечение '+x['name']+' / '+y['name'])
    return dict(base=base,size=size,phandle=ph,rows=rows,warnings=warnings)
