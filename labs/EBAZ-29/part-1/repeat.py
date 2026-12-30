"""EBAZ-29 part 1. Offline DTB v17 analysis, Python 3.8+ and dtc."""
import argparse, csv, hashlib, json, struct, subprocess, tempfile
from pathlib import Path

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def parse(b):
    magic,size,start,strings,res,v,compat,cpu,ns,nt = struct.unpack_from('>10I',b)
    check(magic == 0xd00dfeed and size == len(b) and v == 17, 'Expected exact v17 DTB')
    check(40 <= res < start < start+nt <= strings <= strings+ns <= size, 'Block layout')
    ranges = []
    pos = res
    while True:
        check(pos+16 <= start,'Reservation terminator')
        addr,length = struct.unpack_from('>QQ',b,pos)
        pos += 16
        if not (addr or length):
            break
        ranges.append([addr,length])
    s,t = b[start:start+nt],b[strings:strings+ns]
    nodes,stack,i = {},[],0
    while True:
        tag, = struct.unpack_from('>I',s,i)
        i += 4
        if tag == 1:
            j = s.index(0,i)
            stack.append(s[i:j].decode())
            path = '/'.join(stack) or '/'
            check(path not in nodes,'Duplicate node')
            nodes[path] = {}
            i = (j+4)&~3
        elif tag == 2:
            stack.pop()
        elif tag == 3:
            n,k = struct.unpack_from('>II',s,i)
            i += 8
            name = t[k:t.index(0,k)].decode()
            props = nodes['/'.join(stack) or '/']
            check(stack and i+n <= nt and name not in props,'Invalid property')
            props[name] = s[i:i+n].hex()
            i = (i+n+3)&~3
        elif tag == 9:
            check(not stack and '/' in nodes and i == nt,'Unclosed tree')
            break
        else:
            check(tag == 4,'Unexpected token')
    return (nodes,ranges,cpu,compat),strings+ns

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('dtb',type=Path,nargs='?',help='omit to build sanitized fixture')
    ap.add_argument('--snapshot',type=Path,help='KonSol DT snapshot JSON')
    args = ap.parse_args()
    out = Path(tempfile.mkdtemp(prefix='e29-',dir='.')).resolve()
    print(out)
    def run(src,dst,*extra):
        with (out/(dst+'.log')).open('wb') as log:
            subprocess.run(['dtc','-I',src.suffix[1:],'-O',Path(dst).suffix[1:],
                            *extra,'-o',str(out/dst),str(src)],stderr=log,check=True)
    src = args.dtb
    if src is None:
        run(Path(__file__).resolve().parent/'sample'/'boot.dts','sample.dtb','-S','12288')
        src = out/'sample.dtb'
    b = src.read_bytes()
    tree,end = parse(b)
    nodes,ranges,cpu,_ = tree
    run(src,'boot.dts')
    run(out/'boot.dts','rebuilt.dtb')
    run(out/'boot.dts','padded.dtb','-S',str(len(b)))
    blobs = [b]+[(out/x).read_bytes() for x in ('rebuilt.dtb','padded.dtb')]
    for data in blobs[1:]:
        check(parse(data)[0] == tree,'Round trip mismatch')
    rows = [(p,k,len(v)//2,v) for p,d in nodes.items() for k,v in d.items()]
    with (out/'inventory.tsv').open('w',newline='',encoding='utf8') as f:
        w = csv.writer(f,delimiter='\t')
        w.writerow(['path','property','bytes','hex'])
        w.writerows(rows)
    digest = sha(json.dumps(tree,sort_keys=True,separators=(',',':')).encode())
    if not args.dtb:
        check(digest == Path(__file__).with_name('sample').joinpath('tree.sha256').read_text().strip(),'Fixture mismatch')
    report = dict(dtc=subprocess.check_output(['dtc','-v'],text=True).strip(),
                  source='private' if args.dtb else 'sanitized',nodes=len(nodes),
                  properties=len(rows),reservations=ranges,boot_cpu=cpu,
                  sizes=list(map(len,blobs)),sha256=list(map(sha,blobs)),tree_sha256=digest,
                  prefix_equal=b[:end]==blobs[2][:end],tail_bytes=len(b)-end,
                  nonzero_tail=sum(bool(x) for x in b[end:]),roundtrip=True)
    if args.snapshot:
        live = json.loads(args.snapshot.read_text(encoding='utf-8-sig'))['nodes']
        for p,d in live.items():
            if 'name' not in nodes.get(p,{}):
                d.pop('name',None)
        check(live == nodes,'Snapshot differs from DTB')
        report['snapshot_match'] = True
    result = json.dumps(report,indent=2)
    (out/'result.json').write_text(result+'\n')
    print(result)

if __name__ == '__main__':
    main()
