import json
import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog
import clock_tree as core
from ebaz_clock import HERE,raw_values

class Panel:
    def __init__(self,owner):
        self.owner=owner
        self.busy=False
        self.data=None
        self.folder=HERE/'clock18'
        self.frame=f=ttk.Frame(owner.tabs,padding=6)
        owner.tabs.add(f,text='Дерево / потребители DT')
        bar=ttk.Frame(f)
        bar.pack(fill='x')
        self.buttons=[]
        for name,fn in [('Снимок SSH + DT',self.ssh),('Демо 29.13',lambda:self.apply(*core.demo())),('Открыть комплект',self.load),('Копировать дерево',self.copy)]:
            b=ttk.Button(bar,text=name,command=fn)
            b.pack(side='left',padx=2)
            self.buttons.append(b)
        ttk.Label(bar,text=' Поиск ').pack(side='left')
        self.query=tk.StringVar()
        ttk.Entry(bar,textvariable=self.query,width=19).pack(side='left',fill='x',expand=True)
        self.query.trace_add('write',lambda *_:self.draw())
        self.title=tk.StringVar(value='Начните со снимка SSH или демонстрации')
        tk.Label(f,textvariable=self.title,bg='#112940',fg='#85f3de',anchor='w',padx=9,pady=6).pack(fill='x',pady=4)
        self.note=tk.StringVar()
        ttk.Label(f,textvariable=self.note,wraplength=990).pack(side='bottom',anchor='w')
        self.details=tk.StringVar()
        ttk.Label(f,textvariable=self.details,foreground='#085b77',wraplength=990).pack(side='bottom',anchor='w')
        box=ttk.Frame(f)
        box.pack(fill='both',expand=True)
        tree=self.tree=ttk.Treeview(box,columns=('rate','state','expr'),selectmode='browse')
        for col,name,width in zip(('#0','rate','state','expr'),('Источник / ID / потребитель','МГц • расчёт','Состояние','Делители / вход DT'),(420,130,145,245)):
            tree.heading(col,text=name,anchor='w')
            tree.column(col,width=width,minwidth=80)
        for tag,color in [('source','#dce9f4'),('ok','#d9f5eb'),('warn','#fff0cb'),('link','#f2f6fa')]:
            tree.tag_configure(tag,background=color)
        scroll=ttk.Scrollbar(box,command=tree.yview)
        scroll.pack(side='right',fill='y')
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(fill='both',expand=True)
        tree.bind('<<TreeviewSelect>>',self.select)

    def select(self,event):
        i=self.tree.focus()
        if i:self.details.set(self.info.get(i,''))

    def draw(self):
        if not self.data:return
        d=self.data
        t=self.tree
        t.delete(*t.get_children())
        self.info={}
        self.details.set('')
        q=self.query.get().strip().lower()
        self.lines=[self.title.get(),self.note.get()]
        keys=set()
        for r in d['rows']:
            if q in f"{r['id']} {r['name']} {r['expr']} {r['parent']}".lower():keys.add(r['id'])
        for l in d['links']:
            if q in (l['path']+' '+l['pin']).lower():keys.add(l['id'])
        keep=keys.copy()
        for i in keys:
            p=d['rows'][i]['parent']
            while isinstance(p,int):
                keep.add(p)
                p=d['rows'][p]['parent']
        for r in d['rows']:
            n=r['id']
            if n not in keep:continue
            parent=str(r['parent'])
            if not t.exists(parent):
                t.insert('','end',iid=parent,text=parent,open=True,tags=('source',),
                         values=(f"{d['hz']/1e6:.6f}" if parent=='PS_CLK' else '—','',''))
            name=f"[{n}] {r['name']}"
            rate='—' if r['mhz'] is None else f"{r['mhz']:.6f}"
            state=r['state']
            t.insert(parent,'end',iid=str(n),text=name,values=(rate,state,r['expr']),
                     open=bool(q) or n in (0,1,2,3,13,30),tags=('ok' if state in ('ON','LOCKED','CONTINUOUS') else 'warn',))
            chain=name
            p=r['parent']
            while isinstance(p,int):
                chain=d['rows'][p]['name']+' → '+chain
                p=d['rows'][p]['parent']
            chain=str(p)+' → '+chain
            self.info[str(n)]=chain
            self.lines.append(f"{chain} | {rate} МГц | {state} | {r['expr']}")
            for l in d['links']:
                if l['id']!=n:continue
                item=t.insert(str(n),'end',text=l['path'],values=('',l['status'],l['pin']),tags=('link',))
                self.info[item]=chain+' → '+l['path']+' / '+l['pin']
                self.lines.append('    '+l['path']+' • '+l['pin']+' • '+l['status'])
        if not keep:self.details.set('Совпадений нет')

    def copy(self):
        if self.data:
            self.frame.clipboard_clear()
            self.frame.clipboard_append('\n'.join(self.lines))

    def render(self,snap,nodes,diag):
        self.nodes,self.diag=nodes,diag
        self.data=d=core.analyze(snap,nodes)
        self.title.set(f"{d['source']}   •   {d['model']}   •   {len(d['rows'])} выходов   •   {len(d['links'])} ссылок   •   GEM0 RX {d['rx']}")
        self.note.set('CPU OPP  '+d['opp']+'   •   '+diag+'   '+' / '.join(d['warnings'])+'\nOFF / STOPPED — частота по делителям. EMIO — частота неизвестна. DT 1 — запрос FCLK.')
        self.draw()

    def apply(self,snap,nodes,diag,save=False):
        raw_values(snap)
        core.analyze(snap,nodes)
        self.owner.show_snapshot(snap,nodes,diag)
        self.query.set('')
        self.owner.tabs.select(self.frame)
        if save:
            self.folder.mkdir(exist_ok=True)
            path=self.folder/('clock-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
            path.write_text(json.dumps(dict(snapshot=snap,nodes=nodes,diagnostics=diag,analysis=self.data),ensure_ascii=False,indent=2),encoding='utf-8')
            self.owner.status.set('Сохранено • '+str(path))

    def load(self):
        p=filedialog.askopenfilename(parent=self.frame,initialdir=str(self.folder if self.folder.exists() else HERE),filetypes=[('Clock 1.8','*.json')])
        if not p:return
        try:
            d=json.loads(core.Path(p).read_text(encoding='utf-8-sig'))
            self.apply(d['snapshot'],d['nodes'],'из файла • '+d['diagnostics'])
        except Exception as e:messagebox.showerror('Комплект Clock',str(e),parent=self.frame)

    def ssh(self):
        if self.busy or self.owner.app.busy:
            self.owner.status.set('Дождитесь окончания текущей операции')
            return
        try:args=self.owner.app.ssh_profile()
        except Exception as e:
            messagebox.showerror('SSH',str(e),parent=self.frame)
            return
        self.busy=True
        for b in self.buttons:b.configure(state='disabled')
        self.query.set('')
        self.owner.status.set('SSH • читаю живой DT и 44 регистра SLCR…')
        results=queue.Queue()
        def work():
            try:results.put(core.capture(args))
            except Exception as e:results.put(e)
        def poll():
            if results.empty():
                self.frame.after(120,poll)
                return
            self.busy=False
            for b in self.buttons:b.configure(state='normal')
            try:
                result=results.get()
                if isinstance(result,Exception):raise result
                self.apply(*result,save=True)
            except Exception as e:
                self.owner.status.set('Ошибка SSH / сохранения • '+str(e))
                messagebox.showerror('Clock Inspector',str(e),parent=self.frame)
        threading.Thread(target=work,daemon=True).start()
        self.frame.after(120,poll)
