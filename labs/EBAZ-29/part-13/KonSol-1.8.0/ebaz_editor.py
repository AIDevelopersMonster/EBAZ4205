"""KonSol Device Tree Editor. No board transports."""
from copy import deepcopy
from pathlib import Path
import json,hashlib
import tkinter as tk
import ebaz_paths as paths
from tkinter import ttk,filedialog,messagebox,simpledialog
from tkinter.scrolledtext import ScrolledText
import ebaz_dtree as d
from ebaz_explorer import tree,button,NAVY,TEAL

def build(n,res,cpu):
    errors=d.issues(n)
    d.need(not errors,"\n".join(errors[:10]))
    b=d.binary(n,res,cpu)
    d.need(d.parse_blob(b)==(n,res,cpu),"Расхождение при проверке DTB")
    return b

class Editor:
    def __init__(self,parent=None):
        self.win=w=tk.Toplevel(parent) if parent else tk.Tk()
        w.title("KonSol v1.8.0  |  Device Tree Editor")
        w.geometry(f"{min(1250,w.winfo_screenwidth()-40)}x{min(800,w.winfo_screenheight()-90)}")
        w.minsize(915,560)
        w.protocol("WM_DELETE_WINDOW",self.close)
        self.dirty=False
        hdr=tk.Frame(w,bg=NAVY,padx=14,pady=9);hdr.pack(fill="x")
        tk.Label(hdr,text="KonSol   /   Device Tree Editor",font=("Segoe UI",15,"bold"),fg="white",bg=NAVY).pack(side="left")
        tk.Label(hdr,text="v1.8.0    •    ЛОКАЛЬНАЯ КОПИЯ",fg="#75dfce",bg=NAVY).pack(side="right")
        body=ttk.Frame(w,padding=10);body.pack(fill="both",expand=True)
        def bar(parent):
            f=ttk.Frame(parent);f.pack(fill="x",pady=3);return f
        r=bar(body)
        for label,action in [('Открыть…',self.open),('Пример 29.7',lambda:self.load(d.SAMPLE)),('Сохранить проект',lambda:self.save('json')),('Экспорт DTS',lambda:self.save('dts')),('Проверить',self.validate),('Собрать DTB',lambda:self.save('dtb'))]:
            button(r,label,action)
        self.info=ttk.Label(body,foreground=TEAL);self.info.pack(fill="x",pady=3)
        r=bar(body)
        button(r,'+ Узел',self.add_node);button(r,'Имя узла · F2',self.rename);w.bind('<F2>',lambda _:self.rename());button(r,'− Узел',self.del_node)
        button(r,'+ Свойство',lambda:self.edit(True));button(r,'Изменить',self.edit)
        button(r,'− Свойство',self.del_prop);button(r,'Отменить',self.undo)
        button(r,'К модели /',lambda:self.go('/','model'))
        self.note=ttk.Label(body,anchor='w');self.note.pack(side='bottom',fill='x',pady=3)
        panes=ttk.Panedwindow(body,orient='horizontal');panes.pack(fill='both',expand=True)
        left=ttk.Frame(panes,width=280);right=ttk.Frame(panes)
        panes.add(left,weight=1);panes.add(right,weight=3)
        self.nav=tree(left,{})
        self.nav.column('#0',width=250)
        self.nav.bind('<<TreeviewSelect>>',self.select)
        self.title=ttk.Label(right,font=('Segoe UI',12,'bold'));self.title.pack(fill='x')
        split=ttk.Panedwindow(right,orient='vertical');split.pack(fill='both',expand=True)
        top=ttk.Frame(split);bottom=ttk.Frame(split)
        split.add(top,weight=3);split.add(bottom,weight=2)
        self.props=tree(top,{'Байт':55,'Значение DTS':380})
        self.props.heading('#0',text='Свойство');self.props.column('#0',width=175,stretch=False)
        for t in [self.props,self.nav]:
            t.tag_configure('changed',foreground='#9a4400',background='#ffebca')
            t.tag_configure('new',foreground='#09559b',background='#dbeeff')
        self.props.bind('<Double-1>',lambda e:self.edit() if self.props.identify_row(e.y) else None)
        self.props.bind('<Return>',lambda e:self.edit())
        self.tabs=ttk.Notebook(bottom);self.tabs.pack(fill='both',expand=True)
        self.logs=[]
        for label in ['Изменения','Проверка','HEX и расшифровка']:
            f=ttk.Frame(self.tabs);self.tabs.add(f,text=label)
            t=ScrolledText(f,width=40,height=6,bg=NAVY,fg='white',font=('Consolas',10),wrap='word',state='disabled')
            t.pack(fill='both',expand=True);self.logs.append(t)
        self.props.bind('<<TreeviewSelect>>',self.detail)
        w.bind('<Control-z>',lambda e:self.undo() if e.widget.winfo_toplevel()==w else None)
        w.bind('<Control-s>',lambda e:self.save('json') if e.widget.winfo_toplevel()==w else None)
        default=Path(paths.folder())/'ebaz4205-v1.1.dtb'
        self.load(default if default.exists() else d.SAMPLE)
        w.after_idle(lambda:panes.sashpos(0,285))
    def log(self,i,msg):
        t=self.logs[i];t.config(state='normal');t.delete('1.0','end');t.insert('1.0',msg);t.config(state='disabled')
    def error(self,e):messagebox.showerror('Device Tree Editor',str(e)[:1200],parent=self.win)
    def confirm(self):
        return not self.dirty or messagebox.askyesno('Проект','Продолжить без сохранения проекта?',parent=self.win)
    def close(self):
        if self.confirm():self.win.destroy()
    def open(self):
        p=filedialog.askopenfilename(parent=self.win,initialdir=paths.folder(),filetypes=[('Device Tree','*.dts *.dtb *.zip *.json'),('Все','*')])
        if p:self.load(p)
    def load(self,p):
        if not self.confirm():return
        try:
            (n,r,c),base,origin=d.load(p)
            d.valid(n)
        except Exception as e:self.error(e);return
        paths.remember(p)
        self.n,self.res,self.cpu=n,r,c
        self.base=base if base is not None else deepcopy(n)
        self.origin=origin;self.name=Path(p).name;self.history=[];self.dirty=False
        self.redraw('/','model')
    def redraw(self,p,k=None):
        expanded={x for x in self.n if self.nav.exists(x) and self.nav.item(x,'open')}
        self.nav.delete(*self.nav.get_children())
        for path in sorted(self.n):
            tag='new' if path not in self.base else 'changed' if self.n[path]!=self.base[path] else ''
            self.nav.insert('' if path=='/' else d.dt.parent(path),'end',iid=path,text=path.split('/')[-1] or '/',open=path=='/' or path in expanded,tags=(tag,) if tag else ())
        diff=d.changes(self.base,self.n)
        self.info.config(text=f"{self.name}    •    {self.origin}    •    {len(self.n)} узлов    •    Изменений {len(diff)}    •    Резервов {len(self.res)}")
        self.log(0,'\n'.join(diff) or 'Различий нет. Дважды нажмите model, чтобы изменить название платы.')
        self.log(1,'После изменений запустите проверку.')
        self.tabs.select(0)
        self.note.config(text='ZIP не содержит резервов FDT. Предназначен для анализа.' if self.origin=='sysfs ZIP' else 'F2 — переименовать узел   •   Двойной щелчок — изменить   •   Ctrl+Z — отменить   •   Ctrl+S — проект   •   Плата не изменяется')
        self.go(p,k)
    def select(self,event):
        sel=self.nav.selection()
        if sel and sel[0]!=self.path:self.go(sel[0])
    def go(self,p,k=None):
        self.path=p;self.title.config(text=p)
        self.nav.selection_set(p);self.nav.see(p);self.nav.focus(p)
        self.props.delete(*self.props.get_children())
        old=self.base.get(p,{})
        for name,v in self.n[p].items():
            tag='new' if name not in old else 'changed' if old[name]!=v else ''
            self.props.insert('','end',iid=name,text=name,values=(len(v)//2,d.fmt(v)[:350] or 'Флаг'),tags=(tag,) if tag else ())
        if self.n[p]:
            k=k if k in self.n[p] else next(iter(self.n[p]))
            self.props.selection_set(k);self.props.focus(k);self.props.see(k)
        self.detail()
    def detail(self,event=None):
        k=self.key()
        if not k:self.log(2,'');return
        b=d.dt.raw(self.n,self.path,k)
        self.log(2,k+'\n'+d.dt.decode(self.n,self.path,k)[:4096]+'\n\n'+b[:4096].hex(' ')+(' …' if len(b)>4096 else ''))
    def key(self):return next(iter(self.props.selection()),None)
    def commit(self,n,p,k=None):
        d.valid(n)
        if n==self.n:return
        self.history.append((self.n,self.path,self.key()))
        self.history=self.history[-30:]
        self.n=n;self.dirty=True;self.redraw(p,k)
    def undo(self):
        if self.history:
            self.n,p,k=self.history.pop();self.dirty=True;self.redraw(p,k)
    def rename(self):
        if self.path=='/':return self.error("Выберите дочерний узел")
        name=simpledialog.askstring("Переименование","Новое имя без пути",initialvalue=self.path.split("/")[-1],parent=self.win)
        if not name or name==self.path.split("/")[-1]:return
        try:
            n,p=d.rename_node(self.n,self.path,name)
            self.commit(n,p)
        except ValueError as e:self.error(e)

    def add_node(self):
        name=simpledialog.askstring('Новый узел','Имя дочернего узла',parent=self.win)
        if not name:return
        p=self.path.rstrip('/')+'/'+name
        if not d.dt.NAME_RE.fullmatch(name) or p in self.n:return self.error('Недопустимое или занятое имя')
        n=deepcopy(self.n);n[p]={}
        try:self.commit(n,p)
        except ValueError as e:self.error(e)
    def del_node(self):
        p=self.path
        if p=='/':return self.error('Корень защищён')
        if messagebox.askyesno('Удалить из проекта',p+' и все дочерние узлы?',parent=self.win):
            self.commit({x:v for x,v in self.n.items() if x!=p and not x.startswith(p+'/')},d.dt.parent(p))
    def del_prop(self):
        k=self.key()
        if k and messagebox.askyesno('Удалить из проекта',k+'?',parent=self.win):
            n=deepcopy(self.n);del n[self.path][k];self.commit(n,self.path)
    def edit(self,new=False):
        k=simpledialog.askstring('Свойство','Имя свойства',parent=self.win) if new else self.key()
        if not k:return
        if new and k in self.n[self.path]:return self.error('Свойство уже существует')
        old=self.n[self.path].get(k,'')
        ismodel=k=='model'
        dlg=tk.Toplevel(self.win);dlg.title('Изменить  •  '+k);dlg.transient(self.win)
        ttk.Label(dlg,text=self.path+'   /   '+k,padding=10).pack(anchor='w')
        hint='Введите название без кавычек' if ismodel else 'DTS без точки с запятой: "строка"   <0x01 2>   [00 ff]   пусто = флаг'
        ttk.Label(dlg,text=hint,padding=6).pack(anchor='w')
        t=ScrolledText(dlg,width=65,height=5,font=('Consolas',11));t.pack(padx=8,pady=4)
        initial=bytes.fromhex(old).rstrip(b'\0').decode('utf8','replace') if ismodel else d.fmt(old)
        t.insert('1.0',initial);t.focus_set()
        if ismodel:t.tag_add('sel','1.0','end-1c')
        def apply():
            try:
                v=t.get('1.0','end-1c').strip()
                if ismodel:
                    d.need(v and not any(x in v for x in ['\0','\n','"']),'Одна строка без кавычек')
                    data=(v.encode()+b'\0').hex()
                else:
                    tok=d.tokens(v);data=d.value(tok,{}) if tok else ''
                    d.need(not tok,'Лишние символы')
                n=deepcopy(self.n);n[self.path][k]=data
                self.commit(n,self.path,k);dlg.destroy()
            except Exception as ex:messagebox.showerror('Значение',str(ex),parent=dlg)
        ttk.Button(dlg,text='Применить',command=apply).pack(pady=7)
        dlg.bind('<Escape>',lambda e:dlg.destroy());dlg.grab_set()
    def validate(self):
        self.tabs.select(1)
        try:
            b=build(self.n,self.res,self.cpu)
            self.log(1,f"PASS • DTB {len(b)} байт • обратное чтение совпало\nSHA256 {hashlib.sha256(b).hexdigest()}\nПроверены структура и известные ссылки. Это не проверка оборудования.")
            return b
        except Exception as e:self.log(1,'STOP • '+str(e))
    def save(self,ext):
        try:
            if ext=='json':
                data=json.dumps(dict(schema='konsol-editor-1',base=self.base,nodes=self.n,reserve=self.res,cpu=self.cpu,origin=self.origin),ensure_ascii=False).encode()
            else:
                data=self.validate()
                if data is None:return
                if self.origin=='sysfs ZIP' and not messagebox.askyesno('Снимок sysfs','Нет таблицы резервов загрузки. Экспортировать только для анализа?',parent=self.win):return
                if ext=='dts':
                    s=d.source(self.n,self.res,self.cpu)
                    d.need(d.parse_dts(s)==(self.n,self.res,self.cpu),'Проверка DTS')
                    data=s.encode()
            d.need(len(data)<=d.MAX,'Файл превысил лимит 16 МиБ')
            path=filedialog.asksaveasfilename(parent=self.win,initialdir=paths.folder(),initialfile='ebaz4205-local.'+ext,defaultextension='.'+ext,filetypes=[(ext.upper(),'*.'+ext)])
            if path:
                with open(path,'xb') as f:f.write(data)
                paths.remember(path)
                if ext=='json':self.dirty=False
                self.note.config(text='Сохранено на ПК • '+Path(path).name)
        except FileExistsError:self.error('Выберите новое имя. Перезапись отключена.')
        except Exception as e:self.error(e)

if __name__=='__main__':
    Editor().win.mainloop()
