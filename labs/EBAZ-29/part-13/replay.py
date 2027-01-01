"""EBAZ-29.13. Local analysis only. No network or device calls."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'KonSol-1.8.0'))
import clock_tree as tree

def check(s,n):
    b=json.loads((root/'evidence/board.json').read_text())
    diff=[a for a,v in b['registers'].items() if s['registers'].get(a)!=v]
    for label,value,expected in [
        ('PS_CLK',s['ps_clk_hz'],b['ps_clk_hz']),
        ('OPP',n['/cpus/cpu@0']['operating-points'],b['opp_hex']),
        ('FCLK',tree.dt.one(n,tree.CLK,'fclk-enable'),b['fclk_enable']),
        ('GEM0',tree.dt.cells(tree.dt.raw(n,'/amba/ethernet@e000b000','clocks')),b['eth0']['clocks'])]:
        if value!=expected:diff.append(label)
    return diff

if len(sys.argv)>1:
    bundle=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    s,n=bundle['snapshot'],bundle['nodes']
else:
    s,n,_=tree.demo()
a=tree.analyze(s,n)
a['different_from_board']=check(s,n)
print(json.dumps(a,ensure_ascii=True,sort_keys=True,indent=2))
sys.exit(1 if a['warnings'] or a['different_from_board'] else 0)
