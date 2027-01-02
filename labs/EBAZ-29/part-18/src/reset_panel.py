import json,queue,threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from tkinter.scrolledtext import ScrolledText
import reset_links as core
import ebaz_slcr,ebaz_ssh
from ebaz_experiment import unique_text,json_text

def task(app,fn,done):
    if app.busy or app.cycle:return
    app.busy='reset19'
    app.sync()
    q=queue.Queue()
    def work():
        try:q.put(fn())
        except Exception as exc:q.put(exc)
    def poll():
        if q.empty():
            app.root.after(100,poll)
            return
        app.busy=None
        app.sync()
        try:
            result=q.get()
            if isinstance(result,Exception):raise result
            done(result)
        except Exception as exc:
            app.ssh_hint.set('Ошибка SSH / обработки')
            messagebox.showerror('KonSol',str(exc),parent=app.root)
    threading.Thread(target=work,daemon=True).start()
    app.root.after(100,poll)

def hostname(app):
    try:args=app.ssh_profile()
    except Exception as exc:
        messagebox.showerror('SSH',str(exc),parent=app.root)
        return
    def confirm(old):
        script=ebaz_slcr.hostname_script(old)
        new=ebaz_slcr.HOSTS[1-ebaz_slcr.HOSTS.index(old)]
        if not messagebox.askyesno('Имя Linux',f'{args[0]} • {old} → {new}\nИзменить до перезагрузки? DT и /etc/hostname останутся прежними.',parent=app.root):return
        def verify(result):
            if result!='HOST_OK '+new:raise ValueError(result)
            app.ssh_hint.set('Имя Linux до перезагрузки • '+new)
        task(app,lambda:ebaz_ssh.run(*args,script).decode().strip(),verify)
    task(app,lambda:ebaz_ssh.run(*args,'cat /proc/sys/kernel/hostname\n').decode().strip(),confirm)

class Panel:
    def __init__(self,owner,tabs):
        self.o=owner
        self.app=owner.app
        self.tabs=tabs
        self.frame=f=ttk.Frame(tabs,padding=6)
        tabs.add(f,text='Reset / Clock / DT / Linux')
        tabs.select(f)
        bar=ttk.Frame(f)
        bar.pack(fill='x')
        for name,cmd in [('Снимок SSH + DT',self.read),('Тест DT v1.3',self.test),('Демо 29.18',lambda:self.apply(core.demo())),
                         ('Открыть комплект',self.load),('Clock ↗',self.clock),('Device Tree ↗',self.dt),
                         ('Копировать',self.copy)]:
            btn=ttk.Button(bar,text=name,command=cmd)
            btn.pack(side='left',padx=2)
            owner.buttons.append(btn)
        ttk.Label(bar,text=' Поиск ').pack(side='left')
        self.q=tk.StringVar()
        ttk.Entry(bar,textvariable=self.q,width=12).pack(side='left',fill='x',expand=True)
        self.title=tk.StringVar()
        tk.Label(f,textvariable=self.title,bg='#112940',fg='#91f4dd',anchor='w',padx=8,pady=6).pack(fill='x',pady=5)
        self.info=ScrolledText(f,height=6,font=('Consolas',10),state='disabled')
        self.info.pack(side='bottom',fill='x')
        ttk.Label(f,text='Clock — справочная связь блока. resets — явные ссылки DT. Прочерк означает отсутствие данных.').pack(side='bottom',anchor='w')
        self.t=owner.tree(f,tuple('abcdefgh'),('Блок','Поле','ID','Состояние','Clock / gate','Статус DT','Шина / драйвер','resets'),(74,163,70,104,255,120,180,70),height=12)
        self.t.tag_configure('aux',background='#e6eef7')
        self.t.tag_configure('active',background='#ffebcf')
        self.t.bind('<<TreeviewSelect>>',self.detail)
        self.q.trace_add('write',lambda *_:self.draw())
        self.clear()

    def clear(self):
        self.bundle=None
        self.rows=[]
        self.warn=[]
        self.title.set('Для связей выберите «Снимок SSH + DT», демо или сохранённый комплект')
        self.draw()

    def test(self):
        import regression
        if self.app.busy or self.app.cycle:return
        try:args=self.app.ssh_profile()
        except Exception as exc:
            messagebox.showerror('SSH',str(exc),parent=self.frame)
            return
        folder=self.app.experiment.reports
        self.clear()
        self.o.status.set('Проверка ETH125 v1.3 по SSH…')
        def done(result):
            status,issues,b,log=result
            if status!='ERROR':self.apply(b)
            self.o.status.set(status+' • '+str(log))
            self.title.set(status+' • '+self.title.get())
            self.o.replace_text(self.info,'\n'.join(issues) or 'PASS • DT, Reset, Clock, Linux • '+str(log))
            if issues:messagebox.showwarning(status,'\n'.join(issues[:8])+'\n'+str(log),parent=self.frame)
        task(self.app,lambda:regression.run(args,folder),done)

    def read(self):
        if self.app.busy or self.app.cycle:return
        try:args=self.app.ssh_profile()
        except Exception as exc:
            messagebox.showerror('SSH',str(exc),parent=self.frame)
            return
        self.clear()
        self.o.status.set('Запрос SSH • до получения данных в других вкладках остаётся предыдущий снимок')
        def work():
            try:return core.capture(args)
            except Exception as exc:return str(exc)
        def done(b):
            if isinstance(b,str):
                self.o.status.set('Ошибка SSH • '+b)
                raise ValueError(b)
            self.apply(b,True)
        task(self.app,work,done)

    def apply(self,b,save=False):
        title,rows,warn=core.analyze(b)
        if save:self.o.live_snapshot(b['reset'])
        else:self.o.show(b['reset'])
        self.bundle=b
        self.rows,self.warn=rows,warn
        self.title.set(b["clock"]["source"].split(" • ")[0]+" • "+title+f' • замечаний {len(warn)}')
        self.q.set('')
        self.tabs.select(self.frame)
        if save:
            path=unique_text(self.app.experiment.snapshots,'links19','.json',json_text(b))
            self.o.status.set(self.o.status.get()+' • '+path.name)

    def load(self):
        p=filedialog.askopenfilename(parent=self.frame,initialdir=self.app.experiment.snapshots,filetypes=[('links19','*.json')])
        if p:
            try:self.apply(json.loads(Path(p).read_text(encoding='utf-8-sig')))
            except Exception as exc:messagebox.showerror('Нужен комплект links19',str(exc),parent=self.frame)

    def draw(self):
        self.t.delete(*self.t.get_children())
        self.o.replace_text(self.info,'\n'.join(self.warn) or 'Выберите строку для просмотра связей')
        self.lines=[self.title.get()]+self.warn
        for i,(v,paths,ids,info) in enumerate(self.rows):
            text=' | '.join(map(str,v))+'\n'+'\n'.join(info)
            if self.q.get().lower() not in text.lower():continue
            self.lines.append(text)
            tag='aux' if v[0]=='SLCR' else 'active' if 'ASSERT' in v[3] else ''
            self.t.insert('','end',iid=str(i),values=v,tags=(tag,))
    def selected(self):
        sel=self.t.selection()
        return self.rows[int(sel[0])] if sel else ([],[],[],[])
    def detail(self,*_):
        self.o.replace_text(self.info,'\n'.join(self.selected()[3]+self.warn))
    def copy(self):
        self.frame.clipboard_clear()
        self.frame.clipboard_append('\n'.join(self.lines))
    def dt(self):
        if not self.bundle:return
        self.app.open_dt()
        w=self.app.dt_window
        w.show(self.bundle['dt'])
        w.tabs.select(0)
        w.select_path((self.selected()[1] or [core.ROOT])[0])
    def clock(self):
        if not self.bundle:return
        self.app.open_clock()
        p=self.app.clock_window.panel
        if p.busy:return
        p.apply(self.bundle['clock'],self.bundle['dt']['nodes'],self.bundle['diag'])
        ids=self.selected()[2]
        if ids:
            key=str(ids[0])
            p.tree.selection_set(key)
            p.tree.focus(key)
            p.tree.see(key)
