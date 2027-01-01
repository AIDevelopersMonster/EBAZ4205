"""EBAZ4205 2015.07 profile. Selected DTB with optional explicit edits."""
import hashlib, re, binascii
from pathlib import Path
import ebaz_dtree as d
from ebaz_loader import LoaderError

ETH='/amba/ethernet@e000b000'
MAC='local-mac-address'
OLD=[0x0f2fe000,0x3000]
ADDR=0x02000000
ARGS='console=ttyPS0,115200 root=/dev/mtdblock6 rootfstype=jffs2 noinitrd rw rootwait'
def sha(b):return hashlib.sha256(b).hexdigest()

def tree(data):
    validate_direct(data)
    return d.parse_blob(data)

def prepare(data,source=None,remove=False):
    n,r,c=tree(data)
    if source is not None:
        mac=bytes.fromhex(tree(source)[0].get(ETH,{}).get(MAC,''))
        d.need(len(mac)==6 and any(mac) and not mac[0]&1 and mac!=bytes.fromhex('020000000001'),'Проверьте MAC в файле платы')
        d.need(ETH in n,'В выбранном DTB нет узла GEM0')
        n[ETH][MAC]=mac.hex()
    if remove:
        d.need(OLD in r,'В выбранном DTB нет старого резерва FDT')
        r.remove(OLD)
    if source is None and not remove:return data
    out=d.binary(n,r,c)
    d.need(tree(out)==(n,r,c),'Ошибка обратного чтения')
    return out

def describe(b):
    n,r,c=tree(b)
    model=bytes.fromhex(n['/'].get('model','')).rstrip(b'\0').decode('utf8','replace')
    return f"model = {model or '(нет)'}\n{len(b)} байт • CRC32 {binascii.crc32(b):08X} • резервов {len(r)}\nSHA256 {sha(b)}"

def bootcheck(b):
    n,r,c=tree(b)
    d.need(b'xlnx,zynq-7000' in bytes.fromhex(n['/'].get('compatible','')).split(b'\0'),'Проверьте compatible для Zynq-7000')
    errors=d.issues(n)
    d.need(not errors,'\n'.join(errors[:4]))

def dialog(app):
    import tkinter as tk
    import ebaz_paths as paths
    from tkinter import ttk,filedialog,messagebox
    if hasattr(app,"ddr_window") and app.ddr_window.winfo_exists():
        app.ddr_window.deiconify();app.ddr_window.lift();return
    w=tk.Toplevel(app.root)
    app.ddr_window=w
    w.title('KonSol 1.8.0 • DTB → DDR • EBAZ4205')
    box=ttk.Frame(w,padding=14);box.pack(fill='both',expand=True)
    files=[None]
    auto=tk.BooleanVar(value=True)
    remove=tk.BooleanVar(value=False)
    preview=tk.StringVar(value='Выберите свой DTB. Исходный файл сохранится без изменений.')
    def data():
        if not files[0]:raise ValueError('Выберите DTB')
        return prepare(files[0],None,remove.get())
    def refresh():
        try:
            b=data()
            pending=auto.get() and mac_targets(tree(b)[0])
            preview.set(('До авто-MAC • итоговая CRC в журнале' if pending else 'Для DDR')+'\n'+describe(b))
        except Exception as e:preview.set(str(e))
    def pick(i):
        p=filedialog.askopenfilename(parent=w,initialdir=paths.folder(),filetypes=[('Device Tree','*.dtb')])
        if not p:return
        try:
            with open(p,'rb') as f:b=f.read(131073)
            n,r,c=tree(b)
            paths.remember(p)
            files[0]=b
            remove.set(False)
            src.config(text=Path(p).name)
            raw.config(text='Выбранный файл\n'+describe(b))
            drop.config(state='normal' if OLD in r else 'disabled')
            refresh()
        except Exception as e:messagebox.showerror('DTB',str(e),parent=w)
    src=ttk.Button(box,text='Выбрать свой DTB…',command=lambda:pick(0));src.pack(fill='x')
    raw=ttk.Label(box,wraplength=680);raw.pack(anchor='w',pady=6)
    ttk.Checkbutton(box,text='Авто-MAC • заполнить отсутствующий адрес или заглушку GEM0 из U-Boot',variable=auto,command=refresh).pack(anchor='w')
    drop=ttk.Checkbutton(box,text='Убрать старый резерв FDT 0x0F2FE000 + 0x3000',variable=remove,command=refresh,state='disabled');drop.pack(anchor='w')
    ttk.Label(box,textvariable=preview,wraplength=680).pack(anchor='w',pady=10)
    def send(start):
        try:
            b=data()
            if start:bootcheck(b)
            if not app.connected or app.busy or app.mode!='uboot':raise ValueError('Проверьте U-Boot')
            cfg=app.current_tftp_cfg()
            cfg["auto_mac"]=auto.get()
            n,r,c=tree(b)
            msg=describe(b)+'\nПередать в DDR 0x02000000 через TFTP?'
            if auto.get() and mac_targets(n):msg+='\nАвто-MAC включён. Итоговая CRC будет рассчитана после заполнения MAC.'
            elif n.get(ETH,{}).get(MAC)=='020000000001':msg+='\nВнимание! В проекте учебный MAC.'
            if OLD in r:msg+='\nСохранён резерв FDT предыдущей загрузки.'
            if start:msg+='\nЗапустить ядро из NAND с этим DTB? Корень mtdblock6, JFFS2 rw.'
            if messagebox.askyesno('ETH125 • подтвердите выбор',msg,parent=w):
                app.action('dtb_boot' if start else 'dtb_stage',b,cfg)
                w.withdraw()
        except Exception as e:messagebox.showerror('DTB',str(e),parent=w)
    for label,start in [('Только DDR + CRC',False),('Linux с DTB из DDR',True)]:
        ttk.Button(box,text=label,command=lambda start=start:send(start)).pack(side='left',padx=4)

def run(board,data,net,start,progress=lambda a,b:None):
    validate_direct(data)
    if start:bootcheck(data)
    if not net.get("use_dhcp") and not net.get("board_ip"):raise LoaderError("Укажите IP платы")
    if not net.get("builtin") or net['port']!=69:raise LoaderError("Нужен встроенный TFTP UDP 69")
    board.output("DTB_SELECTED "+describe(data))
    board.probe()
    if not start:board.check_pl_done()
    else:preflight(board,net,True)
    def checked(cmd,timeout=10):
        result=board.command(cmd,timeout)
        board._check_exit_zero(cmd.split()[0])
        return result
    if net.get("auto_mac"):data=auto_mac(board,data)
    board.output("DTB_READY "+describe(data))
    checked("setenv autostart no")
    crc=board.upload_tftp(data,"konsol.dtb",net['serverip'],use_dhcp=net["use_dhcp"],
                          board_ip=net["board_ip"],progress=progress,dtb=True)
    if crc!=binascii.crc32(data):raise LoaderError("STOP: DTB CRC32")
    board.output(f"DTB_DDR_PASS addr=0x02000000 size={len(data)} CRC32={crc:08X}")
    if not start:return False
    checked("run nandroot")
    out=checked("nand read 0x02080000 0x300000 0x500000",35)
    if not re.search(rb'5242880 bytes read:\s*OK',out):raise LoaderError("STOP: kernel read size/status")
    board.verify_ddr(data,dtb=True)
    board._check_exit_zero("crc32")
    board.port.write(b"bootm 0x02080000 - 0x02000000\r")
    board.port.flush()
    out=board.wait(rb"Starting kernel\s*\.\.\.|(?<=[\r\n])zynq-uboot>",30)
    if not re.search(rb"Starting kernel\s*\.\.\.",out):raise LoaderError("STOP: bootm")
    board.output("DTB_KERNEL_STARTED: verify /sys/firmware/devicetree/base/model")
    return True

def preflight(board,net,strict=False):
    def log(s):board.output('\n[CHECK] '+s+'\n')
    raw=board.command('md.l 0xf800700c 1')
    m=re.search(rb'f800700c:\s*([0-9a-f]{8})\b',raw,re.I)
    if not m:raise LoaderError('Не прочитан DEVCFG_STATUS')
    status=int(m[1],16)
    done=bool(status&4)
    log(f'DEVCFG_STATUS=0x{status:08X} • PCFG_DONE={int(done)} • версия bitstream неизвестна')
    desc=board.command('fpga info 0')
    part=bool(re.search(rb'Device name:\s*7z010\s',desc+b'\n',re.I) and re.search(rb'Device Size:\s*2083740\s+bytes',desc,re.I))
    log('Дескриптор XC7Z010 • '+('PASS' if part else 'не подтверждён'))
    ips=board.command('printenv ipaddr serverip')
    def val(key):
        x=re.search(rb'(?:^|[\r\n])'+key+rb'=([0-9.]+)(?=[\r\n]|$)',ips)
        return x[1].decode() if x else '?'
    current=(val(b'ipaddr'),val(b'serverip'))
    target=('DHCP' if net['use_dhcp'] else net['board_ip'] or '?',net['serverip'] or '?')
    same=current==target and '?' not in target
    log('Плата / ПК в U-Boot '+' / '.join(current)+' • KonSol '+' / '.join(target))
    log(('IP совпадают' if same else 'REVIEW • перед передачей проверьте «Сеть / TFTP»')+' • ping не выполнялся')
    env=board.check_linux_boot_env()
    for k,v in dict(kernel_load_address=0x2080000,kernel_size=0x500000,devicetree_load_address=ADDR,devicetree_size=0x20000).items():
        if int(env[k],16)!=v:raise LoaderError('Профиль DDR не совпал • '+k)
    if env['nandroot']!="setenv bootargs '"+ARGS+"'":raise LoaderError('Проверьте nandroot')
    log('DDR + nandroot PASS • ядро 0x02080000 • DTB 0x02000000 • mtdblock6')
    if strict and not (part and done):raise LoaderError('Проверьте PL и дескриптор FPGA')
    if strict and '?' in target:raise LoaderError('Укажите IP в «Сеть / TFTP»')
    return 'U-Boot • '+('DONE=1, профиль DDR совпал' if part and done else 'проверьте FPGA')+(' • IP совпадают' if same else ' • проверьте сеть')

from ebaz_loader import Board, LINUX_BOOT_VARS
import time

class DiagnosticBoard(Board):
    """Bounded reads for short diagnostic requests. Keep binary paths separate."""
    def command(self,cmd,timeout=10):
        if cmd=="printenv "+" ".join(LINUX_BOOT_VARS):
            return b'\r\n'.join(self.command("printenv "+k) for k in LINUX_BOOT_VARS)
        if not (cmd.startswith('printenv ') or cmd in ('version','fpga info 0','md.l 0xf800700c 1','echo $?')):
            return super().command(cmd,timeout)
        self.output('[UART >] '+cmd)
        msg=cmd.encode('ascii')+b'\r'
        if self.port.write(msg)!=len(msg):
            raise LoaderError('Неполная отправка '+cmd)
        end=time.monotonic()+min(4,timeout)
        buf=bytearray()
        while time.monotonic()<end and len(buf)<16384:
            chunk=self.port.read(min(2048,self.port.in_waiting or 1))
            if not chunk:continue
            buf.extend(chunk)
            start=buf.find(msg)
            if start<0:continue
            match=re.search(rb'[\r\n]zynq-uboot>',buf[start:])
            if match:
                result=bytes(buf[start:start+match.end()])
                self.output('[MAC] Ответ получен' if cmd=='printenv ethaddr' else result.decode('ascii','replace'))
                return result
        if cmd!='printenv ethaddr':self.output(bytes(buf).decode('ascii','replace'))
        raise LoaderError(f'{cmd} — принято {len(buf)} байт, нет полного эха и приглашения U-Boot. Опрос остановлен.')

def validate_direct(data):
    if not 40<=len(data)<=0x20000:raise LoaderError('DTB должен занимать от 40 до 131072 байт')
    d.parse_blob(data)

PLACEHOLDER='020000000001'
def usable(mac):
    return bool(re.fullmatch('[0-9a-f]{12}',mac) and int(mac,16) and not int(mac[:2],16)&1)

def mac_targets(n):
    if ETH not in n:return []
    props=n[ETH]
    keys=[k for k in ('mac-address',MAC) if k in props]
    if not keys:return [MAC]
    return [k for k in keys if props[k] in ('',PLACEHOLDER,'000000000000')]

def auto_mac(board,data):
    n,r,c=tree(data)
    keys=mac_targets(n)
    if not keys:
        board.output('[MAC] DTB без изменений')
        return data
    props=n[ETH]
    value=next((props[k] for k in ('mac-address',MAC) if k in props and k not in keys and usable(props[k])),None)
    origin='DTB'
    if not value:
        origin='U-Boot ethaddr'
        out=board.command('printenv ethaddr')
        found=re.findall(rb'(?:^|[\r\n])ethaddr=((?:[0-9a-f]{2}:){5}[0-9a-f]{2})[ \t]*(?=[\r\n]|$)',out,re.I)
        value=found[0].decode().replace(':','').lower() if len(found)==1 else ''
        if not usable(value) or value==PLACEHOLDER:
            raise LoaderError('Нет корректного ethaddr. Передача остановлена. Проверьте MAC или отключите авто-MAC для передачи исходного DTB.')
    for key in keys:props[key]=value
    b=d.binary(n,r,c)
    d.need(tree(b)==(n,r,c),'Ошибка проверки DTB после установки MAC')
    board.output('[MAC] '+origin+' → GEM0 • изменена только копия для DDR')
    return b
