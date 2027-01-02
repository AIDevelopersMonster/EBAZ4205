"""Offline verification, Python 3.10+. No hardware access."""
import sys, json, hashlib, zlib, zipfile, tempfile, subprocess, shutil
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'configurator/lib'))
import ebaz_dtree as dt
def check(value,label):
    if not value: raise SystemExit('FAIL '+label)
def digest(b):return hashlib.sha256(b).hexdigest()
def crc(b):return '%08X'%zlib.crc32(b)
ref=json.loads((root/'board.json').read_text())
with zipfile.ZipFile(root/'KonSol_EBAZ_Loader_v1.8.0.zip') as z:
    bit=z.read('KonSol-1.8.0/bit/ebaz28_eth125_mii_TEST.bit')
    check(crc(bit)==ref['bit_crc32'] and digest(bit)==ref['bit_sha256'],'bitstream')
with tempfile.TemporaryDirectory() as folder:
    p=Path(folder)/'configurator'
    shutil.copytree(root/'configurator',p,ignore=shutil.ignore_patterns('out','__pycache__'))
    for script in ['test.py','build.py']:
        subprocess.run([sys.executable,'-B',script],cwd=p,check=True,stdout=subprocess.DEVNULL)
    for f in (p/'out').glob('*/*.dtb'):
        check(f.read_bytes()==(root/'configurator'/f.relative_to(p)).read_bytes(),f.name)
    raw=(p/'out/eth125/ebaz4205-eth125.dtb').read_bytes()
    check(len(raw)==7735 and digest(raw)==ref['dtb_sha256'],'disk DTB')
    n,r,c=dt.parse_blob(raw)
    check(len(n)==45 and r==[[0xf2fe000,0x3000]],'tree')
    check(n['/amba/ethernet@e000b000']['local-mac-address']=='020000000001','placeholder')
    n['/amba/ethernet@e000b000']['local-mac-address']=ref['reference_mac_hex']
    b=dt.binary(n,[],c)
    check(len(b)==7719 and crc(b)==ref['ddr_crc32'],'DDR replay')
    print('PASS offline: 4 profiles, ETH125',crc(bit),'DTB',len(raw),'DDR replay',len(b),crc(b))
