"""Reproduce hardware snapshot integrity and comparison from public files."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def main():
    m=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))
    sections=(ROOT/'uart-register-extract.txt').read_text(encoding='utf-8').strip().split('\n\n')
    assert len(sections)==len(m['captures'])==3
    maps=[]
    mandatory=set(range(0xf8000700,0xf80007d8,4))|{0xf800080c,0xf8000810,0xf800012c,0xf800022c}
    gpio={0xe000a048,0xe000a068,0xe000a284,0xe000a288,0xe000a04c,0xe000a06c,0xe000a2c4,0xe000a2c8}
    for i,(entry,lines) in enumerate(zip(m['captures'],sections)):
        b=(ROOT/entry['path']).read_bytes()
        assert hashlib.sha256(b).hexdigest()==entry['sha256']
        s=json.loads(b); assert s['schema']=='konsol-mio-v1'
        raw={int(k,16):int(v,16) for k,v in s['registers'].items()}
        assert set(raw)==(mandatory|gpio if i<2 else mandatory)
        assert len(raw)==entry['register_count']
        pat=r'^([fe][0-9a-f]{7}):\s+([0-9a-f]{8})\b' if i<2 else r'^KM[0-9a-f]+ 0x([0-9a-f]{8}) 0x([0-9a-f]{8})'
        read={}
        for line in lines.splitlines():
            match=re.match(pat,line,re.I);assert match,line
            a,v=(int(k,16) for k in match.groups())
            assert a not in read or read[a]==v
            read[a]=v
        assert read==raw
        assert bool(raw[0xf800012c]&(1<<22))==(i<2)
        assert raw[0xf800022c]&1==0
        maps.append(raw)
        print(entry['path'],len(raw),'registers, SHA256 + UART PASS')
    assert maps[0]==maps[1]
    shared=maps[1].keys()&maps[2].keys()
    changes={k:(maps[1][k],maps[2][k]) for k in shared if maps[1][k]!=maps[2][k]}
    assert len(shared)==58 and changes=={0xf800012c:(0x017c844d,0x01208440)}
    assert set(maps[1])-set(maps[2])==gpio
    assert all(maps[0][k]==0 for k in gpio)
    print('66/66 equal after PCAP; 57/58 equal in Linux; GPIO gate OFF; 8 GPIO unavailable')
if __name__=='__main__':main()
