"""Synthetic fixtures, never presented as live captures. Run after rebuild.py."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from compare import dt,verify
import ebaz_dtree as d
root=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    pair=[]
    for i,(sub,name) in enumerate([('KonSol-1.5.0/dt','fixedregulator@0'),('build','regulator-vccpint')],1):
        v='v1.'+str(i)
        n=d.load(root/sub/('ebaz4205-'+v+'.dtb'))[0][0]
        n['/'+name]['name']=(name.split('@')[0]+'\0').encode().hex()
        drivers=[dict(bus='platform',device=name,path='/'+name,driver='reg-fixed-voltage')]
        obj=dict(schema=dt.SCHEMA,source='fixture',captured_at='offline',nodes=n,drivers=drivers,content_sha256=hashlib.sha256(dt.canonical_bytes(n,drivers)).hexdigest())
        f=Path(tmp)/(v+'.json');f.write_text(json.dumps(obj));pair.append(dt.read_snapshot(f))
        if os.name=='posix':
            tree=Path(tmp)/v
            for p,props in n.items():
                folder=tree/p[1:];folder.mkdir(parents=True,exist_ok=True)
                for k,h in props.items():(folder/k).write_bytes(bytes.fromhex(h))
            dev=tree/'platform'/name;dev.mkdir(parents=True)
            (dev/'of_node').symlink_to(tree/name)
            (tree/'reg-fixed-voltage').mkdir()
            (dev/'driver').symlink_to(tree/'reg-fixed-voltage')
            (tree/'regulator.1').mkdir();(tree/'regulator.1/name').write_text('VCCPINT')
            subprocess.run(['sh',str(root/'verify.sh'),v],env=dict(os.environ,DT_ROOT=str(tree),REG_ROOT=str(tree),PLATFORM_ROOT=str(dev.parent)),check=True)
    verify(*pair)
    pair[1]['nodes']['/regulator-vccpint']['extra']=''
    try:verify(*pair)
    except SystemExit:print('PASS unexpected property rejected')
    else:raise RuntimeError('extra property accepted')
