"""EBAZ-29.20. Offline verification of archived ETH125 revisions."""
import hashlib, json, re, struct, subprocess, sys, shutil, os
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'input'
ORDER=['ebaz4205-v1.0','ebaz4205-v1.1','ebaz4205-v1.2','eth125-v1.3','eth125-v1.3-fix']
SLCR='/amba/slcr@f8000000'
CLK=SLCR+'/clkc@100'
GIC='/amba/interrupt-controller@f8f01000'
MAC=('/amba/ethernet@e000b000','local-mac-address')
def need(ok,msg='invalid FDT'):
    if not ok: raise ValueError(msg)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
# Adapted from KonSol configurator ebaz_dtree.parse_blob
MAX=2**22
def parse_blob(b):
    need(40<=len(b)<=MAX)
    magic,size,i,s,r,ver,last,cpu,ns,nb=struct.unpack_from('>10I',b)
    end=i+nb
    need(magic==0xd00dfeed and ver==17 and last<=17 and 40<=r<i<end<=s<=s+ns<=size<=len(b) and r%8==i%4==0,"Ожидается DTB v17")
    res=[]
    while True:
        need(r+16<=i)
        a,l=struct.unpack_from('>QQ',b,r);r+=16
        if not l:break
        res.append([a,l])
    n={};stack=[]
    while i+4<=end:
        tag=struct.unpack_from('>I',b,i)[0];i+=4
        if tag==1:
            j=b.index(0,i,end)
            name=b[i:j].decode('ascii');i=(j+4)&~3
            need((not stack and not name) or (stack and re.fullmatch(r"[A-Za-z0-9_.,+?#@-]+",name)))
            p=stack[-1].rstrip('/')+'/'+name if stack else '/'
            need(p not in n and len(stack)<80 and len(n)<8192)
            n[p]={};stack.append(p)
        elif tag==2:
            need(stack);stack.pop()
        elif tag==3:
            need(stack and i+8<=end)
            l,o=struct.unpack_from('>II',b,i);i+=8
            need(o<ns and i+l<=end)
            k=b[s+o:b.index(0,s+o,s+ns)].decode('ascii')
            need(k not in n[stack[-1]])
            n[stack[-1]][k]=b[i:i+l].hex();i=(i+l+3)&~3
        elif tag==4:continue
        elif tag==9:
            need(not stack);need("/" in n);return n,res,cpu
        else:raise ValueError("Токен DTB")
    raise ValueError("Нет конца DTB")

def cells(v):
    return [i for i, in struct.iter_unpack('>I',bytes.fromhex(v))]
def strings(v):
    raw=bytes.fromhex(v)
    need(raw.endswith(b'\0'),'bad string')
    return raw[:-1].decode().split('\0')
def links(n):
    ids={}
    refs=[]
    for p,d in n.items():
        values=[cells(d[k]) for k in ('phandle','linux,phandle') if k in d]
        if values:
            h,=values[0]
            need(all(v==[h] for v in values) and 0<h<0xffffffff and h not in ids,p+' phandle')
            ids[h]=p
    need(cells(n[CLK]['#clock-cells'])==[1] and cells(n[GIC]['#interrupt-cells'])==[3],'provider width')
    names=strings(n[CLK]['clock-output-names'])
    need(len(names)==48 and 'interrupt-controller' in n[GIC],'providers')
    for p,d in sorted(n.items()):
        for k,v in sorted(d.items()):
            if p=='/aliases':
                t,=strings(v)
                need(t in n,p+' '+k)
                refs.append([p,k,t])
            elif k in ('interrupt-parent','syscon') or k.endswith('-supply'):
                h,=cells(v)
                t=ids[h]
                ok=t==GIC if k=='interrupt-parent' else t==SLCR if k=='syscon' else 'regulator-fixed' in strings(n[t]['compatible'])
                need(ok,p+' '+k)
                refs.append([p,k,t])
            elif k=='clocks':
                a=cells(v)
                need(a and len(a)%2==0,p+' clocks')
                labels=strings(d['clock-names']) if 'clock-names' in d else ['']*(len(a)//2)
                need(len(labels)*2==len(a),p+' clock-names')
                for i,(h,num) in enumerate(zip(a[::2],a[1::2])):
                    need(ids[h]==CLK and num<len(names),p+' clock id')
                    refs.append([p,k,CLK,i,labels[i],num,names[num]])
            elif k=='interrupts':
                parent=p
                while 'interrupt-parent' not in n[parent]:
                    need(parent!='/','missing interrupt-parent '+p)
                    parent=parent.rsplit('/',1)[0] or '/'
                a=cells(v)
                need(a and len(a)%3==0,p+' irq width')
                for kind,num,flags in zip(a[::3],a[1::3],a[2::3]):
                    need(kind in (0,1) and num<(64 if kind==0 else 16) and flags&15 in (1,2,4,8),p+' irq')
                    refs.append([p,k,GIC,kind,num,flags])
            elif k in ('resets','dmas','interrupts-extended','phy-handle','gpios') or k.endswith('-gpios') or re.fullmatch('pinctrl-[0-9]+',k):
                raise ValueError('unsupported reference '+p+' '+k)
    return refs

def delta(a,b):
    return [[p,k,a.get(p,{}).get(k),b.get(p,{}).get(k)] for p in sorted(a.keys()|b.keys())
            for k in sorted(a.get(p,{}).keys()|b.get(p,{}).keys()) if a.get(p,{}).get(k)!=b.get(p,{}).get(k)]
def live(n,data):
    x=data.get('dt',data)['nodes']
    y={p:{k:v.lower() for k,v in d.items() if k!='name' or k in n.get(p,{})} for p,d in x.items()}
    need(n.keys()==y.keys(),'live node mismatch')
    diff=delta(n,y)
    for p,k,old,new in diff:
        need((p,k)==MAC and new and len(bytes.fromhex(new))==6 and int(new,16)>0 and not int(new[:2],16)&1,'live mismatch '+p+' '+k)
    need(links(n)==links(y),'live links')
    return [p+'/'+k for p,k,_,_ in diff]

def compile_set(exe,out):
    version=subprocess.check_output([exe,'-v'],text=True).strip()
    (out/'version.txt').write_text(version+'\n',encoding='utf8')
    for m in ORDER:
        folder=out/m
        folder.mkdir(exist_ok=True)
        for stage,src,dst in [('source',SRC/(m+'.dts'),folder/'compiled.dtb'),
                             ('decode',folder/'compiled.dtb',folder/'reverse.dts'),
                             ('reverse',folder/'reverse.dts',folder/'roundtrip.dtb')]:
            proc=subprocess.run([exe,'-I',src.suffix[1:],'-O',dst.suffix[1:],'-o',str(dst),str(src)],stderr=subprocess.PIPE)
            msg=proc.stderr.decode(errors='replace').replace(str(src),src.name)
            (folder/(stage+'.log')).write_text(msg,encoding='utf8')
            need(proc.returncode==0,m+' '+stage+' '+msg[:300])

def verify(base,out):
    print((base/'version.txt').read_text().strip())
    prev=None
    board=json.loads((ROOT/'board.json').read_text())
    report={}
    for m in ORDER:
        folder=base/m
        original=SRC/(m+'.dtb')
        tree=parse_blob(original.read_bytes())
        n=tree[0]
        refs=links(n)
        for name in ('compiled.dtb','roundtrip.dtb'):
            need(parse_blob((folder/name).read_bytes())==tree,m+' differs '+name)
        warnings={s:dict(Counter(re.findall(r'Warning \(([^)]+)\)',(folder/(s+'.log')).read_text(encoding='utf8')))) for s in ('source','decode','reverse')}
        clk=sum(r[1]=='clocks' for r in refs)
        need((len(n),clk)==((45,25) if '1.3' in m else (60,46)),m+' counts')
        if m==ORDER[-1]:
            need(board['result']=='PASS' and digest(original)==board['dtb_sha256'] and board['nodes']==len(n) and board['clocks']==clk,'board evidence mismatch')
            need(strings(n['/']['model'])==[board['model']],'model')
            need(not warnings['source'] and not warnings['decode'],m+' unexpected dtc warning')
            need(set(warnings['reverse'])<= {'clocks_property'},m+' reverse warnings')
        if prev is not None:
            need(prev!=n,m+' no revision change')
            if m==ORDER[-1]:
                renamed={dict({'/memory':'/memory@0','/pmu':'/pmu@f8891000'}).get(p,p):v for p,v in prev.items()}
                need(renamed==n,'unexpected v1.3-fix change')
        changes=None if prev is None else dict(added=sorted(n.keys()-prev.keys()),removed=sorted(prev.keys()-n.keys()),properties=delta(prev,n))
        report[m]=dict(nodes=len(n),clocks=clk,links=refs,changes=changes,warnings=warnings,
          hashes={p.name:digest(p) for p in [original,original.with_suffix('.dts'),*sorted(folder.glob('*.dt?'))]},
          reservations=tree[1],boot_cpu=tree[2])
        prev=n
        print(m,'PASS',len(n),'nodes',clk,'clocks, warnings source/decode/reverse',*[sum(c.values()) for c in warnings.values()])
    save(out/'audit.json',report)
    return prev

def main():
    args=sys.argv[1:]
    out=ROOT/'results'
    out.mkdir(exist_ok=True)
    print('Checking release files')
    for p,h in json.loads((ROOT/'manifest.json').read_text()).items():
        need(digest(ROOT/p)==h,'SHA256 '+p)
    base=ROOT/'reference'
    if '--build' in args:
        args.remove('--build')
        exe=shutil.which('dtc')
        need(exe,'dtc missing. Install device-tree-compiler or use Check.cmd for offline replay.')
        base=out
        compile_set(exe,out)
        print('Fresh build')
    else: print('Archived build replay, no compiler invoked')
    n=verify(base,out)
    archived=json.loads((ROOT/'live-redacted.json').read_text())
    live(n,archived)
    print('Archived Linux PASS (MAC replaced in public copy)')
    if args:
        need(len(args)==1,'usage: audit.py [--build] [KonSol.json]')
        diff=live(n,json.loads(Path(args[0]).read_text(encoding='utf-8-sig')))
        print('Snapshot PASS, exceptions:',diff)
    else: print('No new Linux snapshot requested')
    print('PASS',out/'audit.json')
if __name__=='__main__':
    try: main()
    except Exception as e:
        print('FAIL',type(e).__name__,e)
        sys.exit(1)
