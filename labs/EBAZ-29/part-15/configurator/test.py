import menu as m
import tempfile,shutil,json
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    import build
    for p in ('base','lib'):shutil.copytree(m.root/p,Path(d)/p)
    shutil.copy(m.root/'modules.json',d)
    m.root=build.root=Path(d)
    (m.root/'profiles').mkdir()
    for i in range(3):
        m.preset(i)
        folder,msg=m.save()
        print(msg)
        r=json.loads((folder/'report.json').read_text())
        assert r['nodes']==[60,50,44][i]
    for k in m.keys:
        for v in range(3):
            m.preset(2 if k=='axi_gpio' else 0);m.switch(k,v);before=m.current.copy()
            folder,_=m.save()
            m.preset(2);m.restore(folder/'profile.json')
            assert before==m.current
    print('PASS 51 combinations')
    m.preset(3)
    folder,msg=m.save()
    report=json.loads((folder/'report.json').read_text())
    assert (report['nodes'],report['clocks'],report['bytes'])==(45,25,7735)
    node=m.codec.parse_blob(next(folder.glob('*.dtb')).read_bytes())[0]['/amba_pl/gpio@41200000']
    assert node['reg']=='4120000000010000' and node['clocks']=='000000010000000f'
    assert node['xlnx,dout-default']=='00000003' and 'interrupts' not in node
    for k in ('bram','uartlite'):
        try:m.switch(k,2)
        except ValueError:pass
        else:raise AssertionError(k)
    print(msg)
