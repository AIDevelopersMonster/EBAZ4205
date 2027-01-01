"""Local FDT v17 codec and restricted self-contained DTS reader for EBAZ."""
import json, re, struct, zipfile, hashlib
from pathlib import Path
import ebaz_dt as dt

SAMPLE=Path(__file__).resolve().parent/'samples/ebaz4205-eth125.dts'
MAX=16*1024*1024
def need(ok,msg="Повреждённое дерево"):
    if not ok: raise ValueError(msg)

def valid(n):
    need('/' in n and len(n)<=8192)
    count=total=0
    for p,props in n.items():
        need(dt.valid_path(p) and dt.parent(p) in n and p.count('/')<80 and len(p)<4096 and isinstance(props,dict),p)
        for k,v in props.items():
            need(k not in ('.','..') and dt.NAME_RE.fullmatch(k) and len(k)<=255,k)
            need(isinstance(v,str) and len(v)%2==0 and dt.HEX_RE.fullmatch(v) and len(v)<=2*dt.MAX_PROP,k)
            count+=1;total+=len(v)//2
    need(count<=65536 and total<=dt.MAX_WIRE,"Слишком большое дерево")

def issues(n):
    valid(n)
    h,err=dt.phandles(n)
    for p,props in n.items():
        for k in props:
            try:
                b=dt.raw(n,p,k)
                if k in dt.SINGLE or k.endswith('-supply'):
                    w=dt.cells(b)
                    need(len(w)==1 and w[0] in h,"неизвестный phandle")
                elif k in dt.SPEC or k.endswith(('-gpio','-gpios')):
                    dt.specifiers(n,p,k,h)
                elif k in ('reg','interrupts'):
                    x=dt.decode(n,p,k,h)
                    need(not x.startswith('UNRESOLVED'),x)
                elif p=='/aliases' and k!='name':
                    t=dt.strings(b)
                    need(t and len(t)==1 and t[0] in n,"нет целевого узла")
                elif k in ('compatible','status','model','device_type'):
                    need(b and b.endswith(b'\0') and b[0]!=0,"ожидается строка с NUL")
            except (ValueError,KeyError) as e:err.append(f"{p} • {k}: {e}")
    return err

def fromzip(path):
    n={'/':{}}
    with zipfile.ZipFile(path) as z:
        files=z.infolist()
        need(len(files)<74000 and sum(f.file_size for f in files)<=dt.MAX_WIRE,"Размер ZIP")
        prefix=next((v for v in ['devicetree/base/','base/',''] if any(f.filename==v+'compatible' for f in files)),None)
        need(prefix is not None,"Не найден корень devicetree/base")
        for f in files:
            if f.filename in ('devicetree/',prefix):continue
            need(f.filename.startswith(prefix) and f.file_size<=dt.MAX_PROP,"Посторонний файл")
            parts=f.filename[len(prefix):].rstrip('/').split('/')
            need(len(parts)<=80 and all(dt.NAME_RE.fullmatch(x) and x not in ('.','..') for x in parts),"Путь ZIP")
            p='/'
            for part in (parts if f.is_dir() else parts[:-1]):
                p=p.rstrip('/')+'/'+part;n.setdefault(p,{})
            if not f.is_dir():
                k=parts[-1]
                need(k not in n[p],"Дубль свойства")
                data=z.read(f)
                if k=='name' and data==(p.split('/')[-1].split('@')[0].encode()+b'\0'):continue
                n[p][k]=data.hex()
    valid(n)
    return n,[],0

def pad(b):return b+b'\0'*(-len(b)%4)
def u(x):return struct.pack('>I',x)
def binary(n,res,cpu):
    valid(n)
    strings=bytearray();idx={};body=bytearray()
    kids={p:[] for p in n}
    for p in n:
        if p!='/':kids[dt.parent(p)].append(p)
    def emit(p):
        body.extend(u(1)+pad(p.split('/')[-1].encode()+b'\0'))
        for k,v in n[p].items():
            if k not in idx:
                idx[k]=len(strings);strings.extend(k.encode()+b'\0')
            b=bytes.fromhex(v)
            body.extend(u(3)+u(len(b))+u(idx[k])+pad(b))
        for c in kids[p]:emit(c)
        body.extend(u(2))
    emit('/');body.extend(u(9))
    reserve=b''.join(struct.pack('>QQ',a,b) for a,b in res)+bytes(16)
    off=40+len(reserve)
    so=off+len(body)
    return struct.pack('>10I',0xd00dfeed,so+len(strings),off,so,40,17,16,cpu,len(strings),len(body))+reserve+body+strings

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
            need((not stack and not name) or (stack and dt.NAME_RE.fullmatch(name)))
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
            need(not stack);valid(n);return n,res,cpu
        else:raise ValueError("Токен DTB")
    raise ValueError("Нет конца DTB")

TOKEN=re.compile(r'\s+|//[^\n]*|/\*.*?\*/|"(?:[^"\\]|\\.)*"|/dts-v1/|/memreserve/|[A-Za-z0-9_#?@.+-][A-Za-z0-9_#?@.+,-]*|.',re.S)
def tokens(s):
    return [m for m in TOKEN.findall(s) if not m.isspace() and not m.startswith(('//','/*'))][::-1]
def number(t):
    need(re.fullmatch(r'0|[1-9][0-9]*|0[xX][0-9a-fA-F]+',t),"Число: "+t)
    return int(t,0)
def pop(t,expected=None):
    need(t,"Неожиданный конец DTS")
    v=t.pop()
    need(expected is None or expected==v,f"Ожидается {expected}, получено {v}")
    return v
def value(t,h):
    b=bytearray()
    while True:
        tok=pop(t)
        if tok.startswith('"'):
            b.extend(json.loads(tok).encode()+b'\0')
        elif tok=='<':
            while t and t[-1]!='>':
                a=pop(t)
                if a=='&':
                    label=pop(t);need(label in h,"Нет метки &"+label);x=h[label]
                else:x=number(a)
                need(x<2**32,"Ячейка превышает 32 бита");b.extend(u(x))
            pop(t,'>')
        elif tok=='[':
            while t and t[-1]!=']':
                a=pop(t);need(re.fullmatch('[0-9a-fA-F]{2}',a),"Введите байты через пробел")
                b.append(int(a,16))
            pop(t,']')
        else:raise ValueError("Поддерживаются строки, <ячейки> и [байты]")
        if not t or t[-1]!=',':break
        pop(t)
    return b.hex()
def parse_dts(s):
    t=tokens(s);pop(t,'/dts-v1/');pop(t,';')
    res=[];n={};labels={}
    while t and t[-1]=='/memreserve/':
        pop(t);a,l=number(pop(t)),number(pop(t));pop(t,';')
        need(a<2**64 and 0<l<2**64);res.append([a,l])
    def node(p):
        need(p not in n and p.count('/')<80 and len(n)<8192,p)
        pop(t,'{');n[p]={}
        while t and t[-1]!='}':
            k=pop(t);label=None
            if t and t[-1]==':':
                pop(t);label=k;k=pop(t)
            if t and t[-1]=='{':
                child=p.rstrip('/')+'/'+k
                if label:
                    need(label not in labels,label);labels[label]=child
                node(child)
            else:
                need(not label and k not in n[p],k);v=[]
                if t and t[-1]=='=':
                    pop(t)
                    while t and t[-1]!=';':v.append(pop(t))
                    need(v,k)
                n[p][k]=v[::-1];pop(t,';')
        pop(t,'}');pop(t,';')
    pop(t,'/');node('/');need(not t,"Лишний текст DTS")
    refs={}
    for key,p in labels.items():
        v=n[p].get('phandle',n[p].get('linux,phandle'))
        if v:
            raw=value(v.copy(),{})
            need(len(raw)==8,key);refs[key]=int(raw,16)
    for props in n.values():
        for k,v in props.items():
            props[k]=value(v,refs) if v else ''
            need(not v,k)
    valid(n);return n,res,0

def fmt(v):
    b=bytes.fromhex(v)
    if not b:return ''
    ss=dt.strings(b)
    if ss and all(ss):return ', '.join(json.dumps(x) for x in ss)
    if len(b)%4==0:return '<'+' '.join(hex(c) for c in dt.cells(b))+'>'
    return '['+b.hex(' ')+']'

def source(n,res,cpu):
    need(cpu==0,"Ненулевой boot_cpuid сохраняется в DTB или проекте")
    lines=['/dts-v1/;']+[f'/memreserve/ {hex(a)} {hex(l)};' for a,l in res]
    kids={p:[] for p in n}
    for p in n:
        if p!='/':kids[dt.parent(p)].append(p)
    def put(p,indent):
        lines.append(indent+(p.split('/')[-1] or '/')+' {')
        for k,v in n[p].items():
            lines.append(indent+'    '+k+(' = '+fmt(v) if v else '')+';')
        for child in kids[p]:put(child,indent+'    ')
        lines.append(indent+'};')
    put('/','');return '\n'.join(lines)+'\n'

def load(path):
    p=Path(path);need(p.stat().st_size<=MAX,"Файл больше 16 МиБ")
    ext=p.suffix.lower()
    if ext=='.zip':return fromzip(p),None,'sysfs ZIP'
    if ext=='.dtb':return parse_blob(p.read_bytes()),None,'DTB'
    if ext=='.dts':return parse_dts(p.read_text(encoding='utf-8-sig')),None,'DTS'
    obj=json.loads(p.read_text(encoding='utf8'))
    need(obj['schema']=='konsol-editor-1')
    for key in ('base','nodes'):valid(obj[key])
    for a,l in obj['reserve']:need(0<=a<2**64 and 0<l<2**64)
    need(0<=obj['cpu']<2**32 and obj['origin'] in ('DTS','DTB','sysfs ZIP'))
    return (obj['nodes'],obj['reserve'],obj['cpu']),obj['base'],obj['origin']

def changes(base,n):
    out=[]
    for p in sorted(set(n)|set(base)):
        if p not in base or p not in n:out.append(('+' if p in n else '-')+' '+p)
        for k in sorted(set(base.get(p,{}))|set(n.get(p,{}))):
            a=base.get(p,{}).get(k);b=n.get(p,{}).get(k)
            if a!=b:
                pretty=lambda x:'∅' if x is None else (fmt(x)[:180] or 'флаг')
                out.append(f'{p} • {k}   {pretty(a)} → {pretty(b)}')
    return out

def rename_node(nodes,old,name):
    need(old in nodes and old!='/','Выберите узел кроме корня')
    need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9,._+\-]{0,30}(?:@[a-fA-F0-9,]+)?',name),'Проверьте имя узла')
    new=dt.parent(old).rstrip('/')+'/'+name
    need(new not in nodes,'Имя уже занято')
    def move(p):
        return new+p[len(old):] if p==old or p.startswith(old+'/') else p
    result={}
    for p,props in nodes.items():
        row=result[move(p)]=props.copy()
        for k,v in props.items():
            if k=='name' and p==old:
                row[k]=(name.split('@')[0]+'\0').encode().hex()
                continue
            if p not in ('/aliases','/__symbols__') and not (p=='/chosen' and k in ('stdout-path','linux,stdout-path','stdin-path')):
                continue
            words=dt.strings(bytes.fromhex(v))
            if words:
                row[k]=''.join(move(w.partition(':')[0])+w[len(w.partition(':')[0]):]+'\0' for w in words).encode().hex()
    valid(result)
    return result,new
