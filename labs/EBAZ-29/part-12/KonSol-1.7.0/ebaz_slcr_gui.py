import json,queue,threading,os,subprocess,sys
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from tkinter.scrolledtext import ScrolledText
import ebaz_slcr as core
import ebaz_ssh

COLORS={'clkc@100':'#007979','rstc@200':'#a64c16','pinctrl@700':'#285ba7'}
NAVY='#11273e'

class SlcrWindow:
    def __init__(self,app):
        self.app=app
        self.win=w=tk.Toplevel(app.root)
        w.title('KonSol v1.7.0  |  SLCR Inspector')
        w.geometry('1000x710')
        w.minsize(920,600)
        w.protocol('WM_DELETE_WINDOW',self.close)
        self.busy=False
        self.live=None
        self.buttons=[]
        self.report=''
        self.data=None
        self.dir=core.ROOT/'slcr'
        self.dir.mkdir(exist_ok=True)
        head=tk.Frame(w,bg=NAVY)
        head.pack(fill='x')
        tk.Label(head,text='KonSol    /    SLCR Inspector',font=('Segoe UI',16,'bold'),bg=NAVY,fg='white',pady=10).pack(side='left',padx=14)
        self.badge=tk.Label(head,text='',bg=NAVY,fg='#8de6d6',font=('Segoe UI',11,'bold'))
        self.badge.pack(side='right',padx=14)
        bar=ttk.Frame(w)
        bar.pack(fill='x',padx=10,pady=6)
        def button(label,cmd):
            b=ttk.Button(bar,text=label,command=cmd)
            b.pack(side='left',padx=2)
            self.buttons.append(b)
            return b
        button('Снимок SSH',self.run)
        button('DTB v1.2',self.local)
        button('Открыть…',self.open)
        button('Копировать',self.copy)
        button('Папка SLCR',self.folder)
        self.rename=button('Имя Linux…',self.change)
        bar=ttk.Frame(w)
        bar.pack(fill='x',padx=10)
        ttk.Label(bar,text='Связанные инспекторы    ').pack(side='left',padx=4)
        for name,cmd in [('Clock',app.open_clock),('Reset',app.open_reset),('MIO',app.open_mio)]:
            button(name,cmd)
        self.msg=tk.Label(w,anchor='w',font=('Segoe UI',10,'bold'),wraplength=910,justify='left')
        self.msg.pack(fill='x',padx=13)
        self.base=tk.Label(w,bg=NAVY,fg='white',font=('Consolas',11),anchor='w',padx=12,pady=7)
        self.base.pack(fill='x',padx=12,pady=5)
        self.canvas=tk.Canvas(w,height=97,highlightthickness=0,bg='#f0f5f8')
        self.canvas.pack(fill='x',padx=12)
        self.canvas.bind('<Configure>',self.draw)
        self.rows=ttk.Treeview(w,columns=('block','offset','size','range','va','ref','driver'),show='headings',height=4)
        for key,title,width in zip(self.rows['columns'],['Узел','Смещение','Байт','Физический диапазон','VA расчёт','syscon','Драйвер sysfs'],[126,85,55,200,108,80,137]):
            self.rows.heading(key,text=title)
            self.rows.column(key,width=width,anchor='center',minwidth=48)
        self.rows.pack(fill='x',padx=12,pady=5)
        self.rows.bind('<<TreeviewSelect>>',self.details)
        nb=ttk.Notebook(w)
        nb.pack(fill='both',expand=True,padx=12,pady=6)
        self.views=[]
        for label in ['Узел и путь доступа','Проверка DT и ядро','Протокол SSH']:
            t=ScrolledText(nb,bg=NAVY,fg='#e0effa',font=('Consolas',10),padx=10,pady=7,wrap='word',state='disabled',height=7)
            nb.add(t,text=label)
            self.views.append(t)
        self.local()

    def close(self):
        if not self.busy:self.win.destroy()

    def folder(self):
        if os.name=='nt':os.startfile(self.dir)
        else:subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(self.dir)])

    def copy(self):
        self.win.clipboard_clear()
        self.win.clipboard_append(self.report)

    def local(self):
        self.show(core.offline(core.ROOT/'dt/ebaz4205-v1.2.dtb'),'Локальный DTB v1.2')

    def open(self):
        path=filedialog.askopenfilename(parent=self.win,initialdir=self.dir,filetypes=[('SLCR','*.txt *.json *.dtb')])
        if not path:return
        p=Path(path)
        try:
            if p.suffix.lower()=='.dtb':self.show(core.offline(p),p.name)
            else:
                text=p.read_text(encoding='utf-8-sig')
                if p.suffix.lower()=='.json':text=json.loads(text)['raw']
                self.show(core.parse(text),p.name,text)
        except Exception as e:messagebox.showerror('SLCR',str(e),parent=self.win)

    def put(self,i,text):
        t=self.views[i]
        t.configure(state='normal')
        t.delete('1.0','end')
        t.insert('end',text)
        t.configure(state='disabled')

    def show(self,data,label,raw='',profile=None):
        a=core.analyze(data)
        self.data,self.a=data,a
        self.live=profile
        host=data['host']
        self.badge.configure(text=('SSH   '+profile[0]+'   /   '+host if profile else 'ОФЛАЙН   '+host))
        self.rename.configure(text='Вернуть zedboard…' if host=='konsol' else 'Имя → konsol…',
            state='normal' if profile and host in core.HOSTS and data['model']=='KonSol EBAZ4205 ETH125 v1.2' else 'disabled')
        check='Проверить DT • '+', '.join(a['warnings']) if a['warnings'] else 'Карта DT v1.2 • PASS'
        self.msg.configure(text=label+'   |   '+check,fg='#9b421b' if a['warnings'] else '#006958')
        self.base.configure(text=f"SLCR   0x{a['base']:08X} – 0x{a['base']+a['size']-1:08X}     {a['size']} Б     phandle {a['phandle']}     {data['model']}")
        self.rows.delete(*self.rows.get_children())
        self.explain={}
        for r in [dict(name=core.PARENT,off=0,length=a['size'],start=a['base'],end=a['base']+a['size']-1,va=None,ref=None)]+a['rows']:
            n=r['name']
            node=data['nodes'][n]
            device,driver=data['bindings'].get(n,['—','нет ссылки' if host else '—'])
            va='—' if r['va'] is None else '0x%08X'%r['va']
            ref='—' if r['ref'] is None else '0x'+r['ref'].lstrip('0')
            span=f"{r['start']:08X} – {r['end']:08X}"
            self.rows.insert('','end',iid=n,values=(n,'0x%03X'%r['off'],r['length'],span,va,ref,driver))
            how={core.PARENT:'Ранняя инициализация Zynq. Два пути к одной области SLCR — of_iomap и SYSCON / REGMAP.',
                'clkc@100':'CLKC использует базу of_iomap из slcr->data и смещение reg. Ранняя регистрация CLK_OF_DECLARE.',
                'rstc@200':'RSTC получает карту регистров SLCR через свойство syscon.',
                'pinctrl@700':'PINCTRL получает карту регистров SLCR через свойство syscon.'}.get(n,'Проверьте назначение узла.')
            lines=[n+'   •   '+core.dt_text(node.get('compatible','')),how,
                   f"reg  {node.get('reg','')}    |    PA  {span}    |    размер {r['length']} Б",
                   f"Linux   {device}    •    {driver}"]
            if driver=='UNBOUND':lines.append('UNBOUND означает отсутствие ссылки driver. Ранняя инициализация возможна.')
            if r['ref'] is not None:lines.append('syscon '+ref+(' → /amba/'+core.PARENT if r['ref']==a['phandle'] else ' • не совпадает с phandle SLCR'))
            if r['va'] is not None:lines.append(f"{r['kind']}   0x{r['va']-r['off']:08X} + 0x{r['off']:X} = {va}   (расчёт)")
            self.explain[n]='\n'.join(lines)
        lines=[label,check,'Linux   '+host+'   '+data['kernel'],'Виртуальные базы из /proc/vmallocinfo']
        for k in ['of_iomap','of_syscon_register']:
            lines.append(k+'   '+(', '.join('0x%08X'%v for v in data['maps'].get(k,[])) or 'нет данных'))
        lines+=data['config'] or ['Нет данных /proc/config.gz']
        lines+=['VA рассчитаны по профилю Zynq. Считывания MMIO нет. Пустое ranges само не прибавляет базу SLCR.']
        info='\n'.join(lines)
        self.put(1,info)
        self.put(2,raw or 'Локальный DTB. Для данных Linux нажмите «Снимок SSH».')
        self.report=info+'\n\n'+'\n\n'.join(self.explain.values())+'\n\n'+raw
        self.rows.selection_set(core.PARENT)
        self.details()

    def details(self,event=None):
        if self.rows.selection():
            self.put(0,self.explain[self.rows.selection()[0]])
            self.draw()

    def draw(self,event=None):
        if not self.data:return
        c=self.canvas
        c.delete('all')
        w=max(200,c.winfo_width()-32)
        size=max(1,self.a['size'])
        c.create_rectangle(16,12,w+16,38,fill='#c5d2de',outline='')
        for i,r in enumerate(self.a['rows']):
            name=r['name']
            color=COLORS.get(name,'#65758a')
            x=16+w*r['off']/size
            y=x+w*r['length']/size
            tag='block'+str(i)
            c.create_rectangle(x,12,y,38,fill=color,outline='#0c2137' if name in self.rows.selection() else 'white',width=2,tags=tag)
            xx=16+(i+.5)*w/max(1,len(self.a['rows']))
            c.create_line((x+y)/2,38,xx,59,fill=color,width=2,tags=tag)
            c.create_text(xx,73,text=f"{name}   ·   {r['length']} Б",fill=color,font=('Segoe UI',10,'bold'),tags=tag)
            c.tag_bind(tag,'<Button-1>',lambda e,n=name:self.rows.selection_set(n))

    def change(self):
        if not self.live or self.busy:return
        self.run(True)

    def run(self,rename=False):
        if self.busy or self.app.busy or self.app.cycle:
            messagebox.showinfo('SLCR','Дождитесь завершения операции.',parent=self.win)
            return
        try:profile=self.app.ssh_profile()
        except Exception as e:
            messagebox.showerror('SSH',str(e),parent=self.win)
            return
        command=''
        if rename:
            if self.live!=profile:
                messagebox.showinfo('SSH','Повторите снимок с текущим профилем.',parent=self.win)
                return
            old=self.data['host']
            new=core.HOSTS[1-core.HOSTS.index(old)]
            if not messagebox.askyesno('Имя Linux',f'{profile[0]}   •   {old} → {new}\nИзменить до перезагрузки? Файл /etc/hostname и DT останутся прежними.',parent=self.win):return
            command=core.hostname_script(old)
        self.busy=True
        self.app.busy='slcr'
        self.app.sync()
        for b in self.buttons:b.configure(state='disabled')
        self.msg.configure(text='Запрос SSH… На экране предыдущий снимок.')
        q=queue.Queue()
        def work():
            try:
                if command:
                    answer=ebaz_ssh.run(*profile,command).decode().strip()
                    if answer!='HOST_OK '+new:raise ValueError(answer)
                raw=ebaz_ssh.run(*profile,core.script()).decode('utf8','replace')
                data=core.parse(raw)
                if command and data['host']!=new:raise ValueError('Имя изменилось между проверками')
                dest=self.dir/datetime.now().strftime('slcr-%Y%m%d-%H%M%S-%f.txt')
                dest.write_text(raw,encoding='utf8')
                obj=dict(source=profile[0],snapshot=data,analysis=core.analyze(data),raw=raw)
                dest.with_suffix('.json').write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
                q.put((data,dest.name,raw,profile))
            except Exception as e:q.put(e)
        threading.Thread(target=work,daemon=True).start()
        def poll():
            if q.empty():
                self.win.after(120,poll)
                return
            self.busy=False
            self.app.busy=None
            self.app.sync()
            for b in self.buttons:b.configure(state='normal')
            result=q.get()
            try:
                if isinstance(result,Exception):raise result
                self.show(*result)
            except Exception as e:
                self.live=None
                self.rename.configure(state='disabled')
                self.badge.configure(text='ПРЕДЫДУЩИЕ ДАННЫЕ')
                self.msg.configure(text='Сбой SSH. Повторите снимок и проверьте имя Linux.',fg='#a64416')
                messagebox.showerror('SLCR',str(e),parent=self.win)
        poll()
