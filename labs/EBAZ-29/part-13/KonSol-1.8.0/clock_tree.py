"""Zynq-7000 clock IDs from the CLKC binding. Frequencies are nominal."""
import json
from pathlib import Path
import ebaz_clock as c
import ebaz_dt as dt
from ebaz_dtree import parse_blob

CLK='/amba/slcr@f8000000/clkc@100'
DTB=c.HERE/'dt/ebaz4205-v1.2.dtb'
IDS=['ARM PLL','DDR PLL','IO PLL','CPU_6OR4X','CPU_3OR2X','CPU_2X','CPU_1X',
     'DDR_2X','DDR_3X','DCI','QSPI ref','SMC ref','PCAP_2X','GEM0 TX/ref','GEM1 TX/ref']
IDS += ['FCLK'+str(i) for i in range(4)]
IDS += [f'{s}{i} ref' for s in ('CAN','SDIO','UART','SPI') for i in range(2)]
IDS += ['APER '+s for s in 'DMA USB0 USB1 GEM0 GEM1 SDI0 SDI1 SPI0 SPI1 CAN0 CAN1 I2C0 I2C1 UART0 UART1 GPIO LQSPI SMC'.split()]
IDS += ['SWDT','Debug trace','Debug CPU_1X gate']

def profile(nodes):
    if 'xlnx,ps7-clkc' not in (dt.strings(dt.raw(nodes,CLK,'compatible')) or []) or dt.one(nodes,CLK,'#clock-cells')!=1:
        raise ValueError('Требуется CLKC Zynq-7000 с одной ячейкой')
    if dt.cells(dt.raw(nodes,CLK,'reg'))!=[256,256] or dt.cells(dt.raw(nodes,dt.parent(CLK),'reg'))!=[0xf8000000,4096]:
        raise ValueError('Проверьте карту SLCR')
    return c.reference_hz(dt.one(nodes,CLK,'ps-clk-frequency'))

def consumers(nodes):
    handles,warnings=dt.phandles(nodes)
    links=[]
    for path,props in sorted(nodes.items()):
        if 'clocks' not in props:continue
        names=dt.strings(dt.raw(nodes,path,'clock-names')) or []
        try:
            words=dt.cells(dt.raw(nodes,path,'clocks'))
            i=k=0
            while i<len(words):
                ph=words[i]
                i+=1
                pin=names[k] if k<len(names) else f'clocks[{k}]'
                k+=1
                if not ph:continue
                target=handles.get(ph)
                if not target:raise ValueError(f'phandle {ph}?')
                n=dt.one(nodes,target,'#clock-cells')
                if n is None or n>64 or i+n>len(words):raise ValueError('ошибка #clock-cells')
                if target==CLK:
                    idx=words[i]
                    if idx>=len(IDS):raise ValueError(f'CLKC ID {idx}?')
                    links.append(dict(id=idx,path=path,pin=pin,status=dt.status(nodes,path)))
                i+=n
            if names and k!=len(names):warnings.append(path+' • clock-names')
        except ValueError as e:warnings.append(path+' • '+str(e))
    return links,warnings

def analyze(snap,nodes):
    hz=profile(nodes)
    names=dt.strings(dt.raw(nodes,CLK,'clock-output-names')) or []
    links,warnings=consumers(nodes)
    if len(names)!=48:warnings.append(f'Имен CLKC {len(names)} из 48')
    if hz!=float(snap['ps_clk_hz']):warnings.append(f'PS_CLK снимка отличается от DT ({hz:g} Гц)')
    clocks={x.name:x for x in c.clocks(snap)}
    mask=dt.one(nodes,CLK,'fclk-enable')
    rows=[]
    for i,key in enumerate(IDS):
        x=clocks.get(key,c.Clock(key,'?',None,'UNKNOWN'))
        src=x.source.split()[0]
        parent={'ARM':0,'DDR':1,'IO':2}.get(src,src)
        freq,state,expr=x.mhz,x.state,x.source
        if 27<=i<=44 or i==47:
            parent=5 if i==27 else 6
            bus=clocks[IDS[parent]]
            freq,expr=bus.mhz,IDS[parent]+' • gate'
            if state=='ON' and bus.state!='ON':state='CHECK'
        if i==45:parent='Внешний / уточнить'
        if i<3:parent='PS_CLK'
        if 15<=i<=18:
            expr+=' • DT '+('?' if mask is None else str((mask>>(i-15))&1))
        if 3<=i<=6:expr+=' • '+x.note
        rows.append(dict(id=i,name=names[i] if i<len(names) else key,parent=parent,
                         mhz=None if freq is None else round(freq,9),state=state,expr=expr))
    cpu='/cpus/cpu@0'
    opp=dt.decode(nodes,cpu,'operating-points') if cpu in nodes else '—'
    return dict(rows=rows,links=links,warnings=warnings,opp=opp,model=dt.decode(nodes,'/','model'),
                hz=snap['ps_clk_hz'],source=snap['source'],rx=clocks['GEM0 RX'].source)

def demo():
    nodes=parse_blob(DTB.read_bytes())[0]
    snap=c.load_snapshot(c.HERE/'clock_reference.json')
    snap.update(ps_clk_hz=profile(nodes),source='ДЕМО • архив SLCR + локальный DT v1.2')
    return snap,nodes,'демо'

def script():
    addresses=' '.join(f'0x{a:08X}' for a in c.ADDRESSES)
    return '''set -eu
PATH=/sbin:/usr/sbin:/bin:/usr/bin
export PATH
command -v devmem >/dev/null || { echo 'devmem missing' >&2; exit 1; }
for a in '''+addresses+'''
do
    v=$(devmem "$a" 32) || exit 1
    echo "$a $v"
done
p=/sys/devices/system/cpu/cpu0/cpufreq
if test -d "$p"; then
    echo CPUFREQ-present
    for f in scaling_driver scaling_cur_freq scaling_governor scaling_available_frequencies; do
        if test -r "$p/$f"; then echo "$f $(cat "$p/$f")"; fi
    done
else
    echo CPUFREQ-no-cpu0-interface
fi
if test -r /proc/config.gz; then
    zcat /proc/config.gz | grep -E '^(# )?CONFIG_(CPU_FREQ|CPUFREQ_DT)(=| )' || :
fi
'''

def capture(profile_args):
    import ebaz_ssh
    nodes=dt.capture(*profile_args)['nodes']
    hz=profile(nodes)
    lines=ebaz_ssh.run(*profile_args,script()).decode('ascii').splitlines()
    raw={}
    for a,line in zip(c.ADDRESSES,lines):
        address,value=line.split()
        if int(address,16)!=a:raise ValueError('SLCR address mismatch')
        raw[a]=int(value,16)
    snap=c.snapshot(raw,hz,'SSH • '+profile_args[0])
    return snap,nodes,' • '.join(lines[len(c.ADDRESSES):])
