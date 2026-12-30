"""EBAZ-29.2.4: strict comparison for the recorded layout, Python 3.8+."""
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

def require(ok, why):
    if not ok:
        raise ValueError(why)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def inspect(data, boot):
    layout = (12288,72,9920,40,17,16,0,1305,9848) if boot else (11153,56,9848,40,17,16,0,1305,9792)
    require(len(data)==layout[0] and struct.unpack_from('>10I',data)==(0xd00dfeed,*layout),'header/layout')
    _,start,strings,_,_,_,_,length,_ = layout
    reserve = struct.pack('>QQ',0xf2fe000,12288) if boot else b''
    require(data[40:start]==reserve+bytes(16),'reserve map')
    names = data[strings:strings+length]
    stream = data[start:strings]
    pos = 0
    stack, props, offsets = [], {}, {}
    tail = None
    while pos < len(stream):
        token, = struct.unpack_from('>I',stream,pos)
        pos += 4
        if token == 1:
            end = stream.index(0,pos)
            node = stream[pos:end].decode('ascii')
            if stack == [''] and node == 'aliases':
                tail = pos-4
            stack.append(node)
            pos = (end+4)&~3
        elif token == 2:
            require(stack,'unbalanced tree')
            stack.pop()
        elif token == 3:
            size,off = struct.unpack_from('>II',stream,pos)
            pos += 8
            name = names[off:names.index(0,off)].decode('ascii')
            path = '/'.join(stack+[name])
            require(stack and path not in props and pos+size<=len(stream),'property bounds')
            props[path] = stream[pos:pos+size]
            offsets[path] = pos
            pos = (pos+size+3)&~3
        elif token == 4:
            continue
        elif token == 9:
            require(not stack and pos==len(stream),'end marker')
            break
        else:
            raise ValueError('bad token')
    else:
        raise ValueError('missing end marker')
    require(tail is not None and start+tail==(248 if boot else 176),'aliases offset')
    require(props['/memory/reg']==struct.pack('>II',0,1<<28),'DDR')
    args = b'console=ttyPS0,115200'
    if boot:
        args += b' root=/dev/mtdblock6 rootfstype=jffs2 noinitrd rw rootwait'
    require(props['/chosen/bootargs']==args+b'\0','bootargs')
    key = '/amba/ethernet@e000b000/local-mac-address'
    require(offsets[key]-tail==0x1560 and len(props[key])==6,'MAC field')
    return names, stream[tail:], props

def compare(n,b,profile):
    ns,nt,np = inspect(n,False)
    bs,bt,bp = inspect(b,True)
    require(ns==bs and len(nt)==len(bt)==9672,'strings or tail size')
    changed = sorted(k for k in set(np)|set(bp) if np.get(k)!=bp.get(k))
    diff = [i for i,(x,y) in enumerate(zip(nt,bt)) if x!=y]
    require(diff==[0x1564,0x1565] and changed==['/amba/ethernet@e000b000/local-mac-address','/chosen/bootargs'],'unexpected changes')
    require(bt[:0x1564]+nt[0x1564:0x1566]+bt[0x1566:]==nt,'reverse comparison')
    hashes = dict(nand_tail=sha(nt),boot_tail=sha(bt),strings=sha(ns))
    ref = json.loads((HERE/'board-result.json').read_text())
    require(hashes==ref[profile+'_sha256'],'hash mismatch')
    return dict(result='MATCH',profile=profile,properties_changed=changed,
                offsets=diff,sha256=hashes)

if __name__=='__main__':
    args = sys.argv[1:]
    if len(args) not in (0,2):
        sys.exit('Usage: python3 check.py [nand.dtb boot.dtb]')
    paths = list(map(Path,args)) if args else [HERE/(p+'-sample.dtb') for p in ('nand','boot')]
    try:
        print(json.dumps(compare(*(p.read_bytes() for p in paths),'board' if args else 'sample'),indent=2))
    except OSError as e:
        sys.exit('UNKNOWN: '+str(e))
    except (ValueError, KeyError, struct.error) as e:
        print('DIFFERENCE:',e)
        sys.exit(2)
