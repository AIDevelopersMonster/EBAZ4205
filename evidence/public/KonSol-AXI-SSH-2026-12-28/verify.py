"""Verify public evidence using Python standard library only."""
import hashlib,json,zipfile,zlib
from pathlib import Path
from datetime import datetime

ROOT=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
m=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))
ssh=[];uboot=[]
for e in m['snapshots']:
    b=(ROOT/e['path']).read_bytes()
    assert digest(b)==e['sha256'],e['path']
    s=json.loads(b)
    if e['kind']=='ssh':
        assert s['ssh_transport']['mode']=='DIRECT'
        for k,v in s['raw'].items():
            data=(v+'\n').encode('ascii')
            proof=s['ssh_transport']['sections'][k]
            assert len(data)==proof['bytes'] and digest(data)==proof['sha256'],(e['path'],k)
        ssh.append(s['raw'])
    else:
        assert 'REDACTED' in s['raw']['bdinfo']
        uboot.append(s['raw']['bdinfo'])
assert len(ssh)==4 and all(x==ssh[0] for x in ssh)
assert len(uboot)==3 and all(x==uboot[0] for x in uboot)
actions=(ROOT/'actions.json').read_bytes()
assert digest(actions)==m['actions_sha256']
start=None;elapsed=[]
for e in json.loads(actions):
    if e['action']!='axi_ssh_capture':continue
    t=datetime.fromisoformat(e['time'])
    if e['kind']=='action':start=t
    elif e['kind']=='done':
        assert start is not None
        elapsed.append((t-start).total_seconds());start=None
assert elapsed==[2,2,2,2]
bit=m['bitstream']
archive=ROOT/bit['archive']
assert digest(archive.read_bytes())==bit['archive_sha256']
with zipfile.ZipFile(archive) as z:
    assert z.namelist()==[bit['filename']]
    b=z.read(bit['filename'])
assert len(b)==bit['size'] and digest(b)==bit['sha256']
assert f'{zlib.crc32(b):08X}'==bit['crc32']
print('PASS: exact bitstream archive, size, CRC32, SHA256')
print('PASS: 3 redacted U-Boot, 4 identical SSH; section SHA256 verified; durations',elapsed)
