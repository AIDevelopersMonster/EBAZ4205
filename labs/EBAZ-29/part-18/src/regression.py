"""Read-only EBAZ-29.18 checks. No access to PL addresses."""
import json,sys,argparse
from pathlib import Path
from datetime import datetime
import reset_links as r
import ebaz_ssh

STATUS="""set -e
echo "online=$(cat /sys/devices/system/cpu/online)"
echo "carrier=$(cat /sys/class/net/eth0/carrier)"
echo "speed=$(cat /sys/class/net/eth0/speed)"
echo "duplex=$(cat /sys/class/net/eth0/duplex)"
echo "ram=$(awk '/System RAM/{print $1;exit}' /proc/iomem)"
echo "console=$(awk '$1=="ttyPS0"{print $1}' /proc/consoles)"
echo "root=$(awk '$2=="/"{print $3;exit}' /proc/mounts)"
echo "irq=$(awk '$NF=="eth0"{print $(NF-2);exit}' /proc/interrupts)"
"""
def evaluate(b):
    s=r.dt.validate(b['dt'])
    n=s['nodes']
    expected=r.ct.parse_blob(r.REF.read_bytes())[0]
    results=[]
    def test(label,got,want):
        if got!=want:results.append(f'{label}: {got!s} (ожидалось {want!s})')
    if not s['source'].startswith('Live Linux') or b['reset']['source']!='Live Linux root':
        results.append('Источник не live')
    for p in sorted(set(n)|set(expected)):
        if p not in n or p not in expected:
            results.append(('нет ' if p not in n else 'добавлен ')+p)
            continue
        for k in sorted(set(n[p])|set(expected[p])):
            if k=='name' or (p=='/chosen' and k in ('bootargs','linux,initrd-start','linux,initrd-end')):continue
            if p=='/amba/ethernet@e000b000' and k in ('local-mac-address','mac-address'):
                mac=bytes.fromhex(n[p].get(k,''))
                if len(mac)!=6 or not any(mac) or mac[0]&1:results.append(p+' '+k+' invalid')
                continue
            if expected[p].get(k)!=n[p].get(k):results.append(p+' • '+k+' отличается')
    bindings=r.dt.bindings(s)
    for p,driver in [(r.ROOT,'reset_zynq'),('/pmu@f8891000','armv7-pmu'),
                     ('/amba/ethernet@e000b000','macb'),('/amba/serial@e0001000','xuartps'),
                     ('/amba/dmac@f8003000','dma-pl330')]:
        actual=[d['driver'] for d in bindings.get(p,[])]
        if driver not in actual:results.append(p+' • '+str(actual)+' ожидался '+driver)
    title,rows,warnings=r.analyze(b)
    results.extend(warnings)
    c=r.ct.analyze(b['clock'],n)
    test('clocks',len(c['links']),25)
    test('resets',sum(map(len,r.requests(n)[0].values())),0)
    for i,target in [(15,125),(16,25)]:
        x=c['rows'][i]
        test(x['name'],x['state'],'CONTINUOUS')
        if x['mhz'] is None or abs(x['mhz']-target)>0.01:results.append(f"{x['name']} {x['mhz']} MHz")
    test('gem0_aper',c['rows'][30]['state'],'ON')
    for reg in r.rst.details(b['reset']):
        if reg['warnings']:results.append(reg['name']+' reserved')
        if int(reg['address'],16)<=0xf8000244 and reg['value']:
            results.append(f"{reg['name']} = {reg['value']:#010x} (ожидался 0)")
    for k,v in dict(online='0-1',ram='00000000-0fffffff',root='jffs2',console='ttyPS0',
                    carrier='1',speed='100',duplex='full',irq='54').items():
        test(k,b.get('linux',{}).get(k,'нет данных'),v)
    return results

def run(args,folder):
    path=Path(folder)/datetime.now().strftime('check-%Y%m%d-%H%M%S-%f')
    path.parent.mkdir(exist_ok=True,parents=True)
    b=None
    try:
        b=r.capture(args)
        b['linux']=dict(x.split('=',1) for x in ebaz_ssh.run(*args,STATUS).decode().splitlines())
        issues=evaluate(b)
        status='REVIEW' if issues else 'PASS'
    except Exception as exc:
        issues=[str(exc)]
        status='ERROR'
    report=status+' • ETH125 v1.3 fix • '+str(args[0])+'\n'+'\n'.join(issues)
    if b:
        file=path.with_suffix('.json')
        file.write_text(json.dumps(b,ensure_ascii=False,indent=2),encoding='utf8')
        report+='\n'+str(b.get('linux',{}))+'\n'+file.name
    log=path.with_suffix('.txt')
    log.write_text(report,encoding='utf-8-sig')
    return status,issues,b,log

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--ip',default='192.168.1.67')
    parser.add_argument('--key',default=str(Path.home()/'.ssh/ebaz4205_main_ecdsa'))
    a=parser.parse_args()
    status,issues,_,log=run((a.ip,'root',a.key),r.HERE/'checks')
    print(status,'ETH125 v1.3 fix')
    for issue in issues:print(issue)
    print(log)
    sys.exit({'PASS':0,'REVIEW':1,'ERROR':2}[status])
