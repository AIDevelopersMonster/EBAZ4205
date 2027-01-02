"""Offline only. Python 3.10+ standard library."""
from pathlib import Path
import hashlib, json, sys, zipfile, zlib
root=Path(__file__).resolve().parent
def need(ok,msg):
    if not ok:raise SystemExit('FAIL '+msg)
for line in (root/'SHA256SUMS').read_text().splitlines():
    sha,name=line.split('  ',1)
    need(hashlib.sha256((root/name).read_bytes()).hexdigest()==sha,name)
b=json.loads((root/'evidence/board.json').read_text(encoding='utf8'))
with zipfile.ZipFile(root/'KonSol-1.9.1.zip') as z:
    def read(p):return z.read('KonSol-1.9.1/'+p)
    need(not z.testzip(),'ZIP')
    raw=read('dt/eth125-v1.3-fix.dtb')
    need(raw==(root/'dt/eth125-v1.3-fix.dtb').read_bytes() and len(raw)==b['dtb_bytes'] and hashlib.sha256(raw).hexdigest()==b['dtb_sha256'],'DTB')
    bit=read('bit/ebaz28_eth125_mii_TEST.bit')
    need(len(bit)==2083878 and '%08X'%zlib.crc32(bit)==b['bit_crc32'],'ETH125')
    for p in (root/'src').glob('*.*'):
        need(read(('tests/' if p.name.startswith('test_') else '')+p.name)==p.read_bytes(),p.name)
    sys.path.insert(0,str(root/'KonSol-1.9.1.zip')+'/KonSol-1.9.1')
    import ebaz_dtree as d
    n=d.parse_blob(raw)[0]
    need(not d.issues(n) and len(n)==b['nodes'],'DT')
    handles,w=d.dt.phandles(n)
    need(not w,'phandles')
    for key in ('clocks','resets'):
        need(sum(len(d.dt.specifiers(n,p,key,handles)) for p in n if key in n[p])==b[key],key)
    r=b['rstc']; p=r['path']
    need(d.dt.cells(d.dt.raw(n,p,'reg'))==[r['offset'],r['bytes']] and d.dt.one(n,p,'#reset-cells')==1 and handles[d.dt.one(n,p,'syscon')]==d.dt.parent(p),'RSTC')
    need('/memory@0' in n and '/pmu@f8891000' in n,'DT-04/05')
    for a,bits,ids in [(0xf8000214,[0,4,6],[160,164,166]),(0xf8000240,range(4),[512,513,514,515])]:
        need([(a-0xf8000200)*8+i for i in bits]==ids,'Reset IDs')
print('PASS OFFLINE | ETH125 | DT 45 | clocks 25 | resets 0 | RSTC 0x200 + 0x48')
