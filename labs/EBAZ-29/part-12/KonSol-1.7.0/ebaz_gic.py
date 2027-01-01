"""KonSol GIC, EBAZ4205 ETH125 dual-core profile."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def script(test=False):
    return 'mode=' + ('test' if test else 'read') + '\n' + (ROOT/'gic.sh').read_text('ascii')

def parse(text):
    frames = []
    for stage, irq, mask, reg, lines in re.findall(
            r'^FRAME (\w+) (\d+) ([0-9a-fA-F]+) (0x[\da-fA-F]{8}|NA)\n(.*?)^END$', text, re.M|re.S):
        rows = {}
        for line in lines.splitlines():
            f = line.split()
            if len(f) >= 7 and f[3] == 'GIC-0':
                n = int(f[0].rstrip(':'))
                rows[n] = (int(f[4]), ' '.join(f[6:]), f[5], int(f[1]), int(f[2]))
        irq = int(irq)
        if rows[irq][:3] != (54, 'eth0', 'Level'):
            raise ValueError('IRQ eth0 / GIC 54')
        frames.append(dict(stage=stage, irq=irq, mask=int(mask,16), reg=reg,
                           target=None if reg=='NA' else (int(reg,16)>>16)&255, rows=rows))
    stages = [f['stage'] for f in frames]
    if stages not in (['BEFORE'], ['BEFORE','CPU1','AFTER','RESTORED']):
        raise ValueError('Неполный протокол GIC')
    return frames

def verdict(frames):
    if any(f['target'] is None for f in frames):
        return 'MMIO недоступно • см. DIAG в протоколе SSH'
    if len(frames)==1:
        return 'Снимок • без записи'
    a,b,c,d = frames
    if d['mask'] != a['mask'] or d['target'] != 1:
        return 'ВНИМАНИЕ • возврат не подтверждён'
    if len({f['irq'] for f in frames}) != 1 or [(f['mask'],f['target']) for f in frames] != [(3,1),(2,2),(2,2),(3,1)]:
        return 'Проверить маршрут'
    x,y = [f['rows'][a['irq']] for f in (b,c)]
    u,v = y[3]-x[3], y[4]-x[4]
    return ('PASS' if u==0 and v>0 else 'REVIEW') + f' • CPU0 Δ {u}   CPU1 Δ {v} • возврат подтверждён'

def describe(text):
    m = re.search(r'^TYPER (0x[0-9a-fA-F]{8})$',text,re.M)
    if not m:
        return 'GICD_TYPER недоступен'
    v=int(m[1],16)
    return f'GICD_TYPER  {m[1]}     •     CPU-интерфейсов  {1+((v>>5)&7)}     •     ID  {32*(1+(v&31))}'
