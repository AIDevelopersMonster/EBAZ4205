"""KonSol 1.1: read-only Device Tree file explorer."""
import json
import queue
import threading
from pathlib import Path
import tkinter as tk
import ebaz_paths as paths
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
import ebaz_dt as dt

SAMPLE = Path(__file__).resolve().parent / "samples/contract-history/dt.json"
BASE = "/sys/firmware/devicetree/base"
NAVY, TEAL = "#11283f", "#007567"

def links(nodes, path, key, handles):
    data = dt.raw(nodes, path, key)
    if not data:
        return []
    if path == "/aliases" and key != "name":
        return [s for s in dt.strings(data) or [] if s in nodes]
    try:
        if key == "interrupts":
            return [dt.irq_parent(nodes, path, handles)]
        if key in dt.SINGLE or key.endswith("-supply"):
            words = dt.cells(data)
            return [handles[words[0]]] if len(words)==1 else []
        if key in dt.SPEC or key.endswith(("-gpios","-gpio")):
            targets = [v.split(" [")[0] for v in dt.specifiers(nodes,path,key,handles)]
            return list(dict.fromkeys(t for t in targets if t in nodes))
    except (KeyError, ValueError):
        pass
    return []

def display(nodes,p,k,h):
    b = dt.raw(nodes,p,k)
    refs = links(nodes,p,k,h)
    value = dt.decode(nodes,p,k,h)
    if k == "interrupts" and refs and dt.raw(nodes,refs[0],"compatible")==b"arm,cortex-a9-gic\0" and len(b)%12==0:
        w=dt.cells(b)
        if all(w[i]==0 and w[i+2]==4 for i in range(0,len(w),3)):
            value="  •  ".join(f"SPI {n} → INTID {n+32}" for n in w[1::3])+"  ·  высокий уровень"
    if not b:
        value="Флаг установлен"
    return value, refs

def search(nodes,q):
    q=q.strip().casefold()
    for p in sorted(nodes):
        if q in p.casefold():
            yield p,None
            continue
        for k,v in nodes[p].items():
            if q in k.casefold() or q in " ".join(dt.strings(bytes.fromhex(v)) or []).casefold():
                yield p,k

def dump(b):
    return "\n".join(f"{i:06X}   "+" ".join(f"{v:02X}" for v in b[i:i+16])
                     for i in range(0,min(len(b),65536),16))+("\n… первые 64 КиБ" if len(b)>65536 else "")

def button(frame,title,cmd):
    b=ttk.Button(frame,text=title,command=cmd)
    b.pack(side="left",padx=2)
    return b

def tree(frame,columns):
    outer=ttk.Frame(frame)
    outer.pack(fill="both",expand=True)
    t=ttk.Treeview(outer,columns=tuple(columns),show="tree headings" if columns else "tree",
                   selectmode="browse",style="Explorer.Treeview")
    for i,(name,width) in enumerate(columns.items()):
        t.heading(name,text=name)
        t.column(name,width=width,stretch=i==len(columns)-1)
    for orient,axis in (("vertical","y"),("horizontal","x")):
        bar=ttk.Scrollbar(outer,orient=orient,command=getattr(t,axis+"view"))
        bar.pack(side="right" if axis=="y" else "bottom",fill=axis)
        t.configure(**{axis+"scrollcommand":bar.set})
    t.pack(fill="both",expand=True)
    return t

class Explorer:
    def __init__(self,app=None):
        self.app=app
        self.win=w=tk.Toplevel(app.root) if app else tk.Tk()
        w.title("KonSol v1.6.1  |  Device Tree Explorer")
        w.geometry(f"{min(1210,w.winfo_screenwidth()-45)}x{min(775,w.winfo_screenheight()-100)}")
        w.minsize(860,540)
        self.backstack=[]
        self.path="/"
        self.prop=None
        self.last_query=None
        self.snap=None
        self.locked=False
        ttk.Style(w).configure("Explorer.Treeview",rowheight=26,font=("Segoe UI",10))
        header=tk.Frame(w,bg=NAVY,padx=14,pady=9)
        header.pack(fill="x")
        tk.Label(header,text="KonSol   /   Device Tree Explorer",bg=NAVY,fg="white",font=("Segoe UI",15,"bold")).pack(side="left")
        tk.Label(header,text="v1.6.1    •    ТОЛЬКО ЧТЕНИЕ",bg=NAVY,fg="#75dfce").pack(side="right")
        body=ttk.Frame(w,padding=10)
        body.pack(fill="both",expand=True)
        def row():
            r=ttk.Frame(body);r.pack(fill="x",pady=2);return r
        r=row()
        button(r,"Архив EBAZ4205",lambda:self.load(SAMPLE,"АРХИВ"))
        button(r,"Открыть JSON…",self.open)
        button(r,"Сохранить JSON…",self.save)
        self.read=button(r,"Обновить по SSH",self.refresh)
        button(r,"Копировать путь",self.copy)
        self.source=tk.Label(body,anchor="w",fg=TEAL,font=("Segoe UI",10,"bold"))
        self.source.pack(fill="x",pady=4)
        r=row()
        button(r,"← Назад",self.back)
        button(r,"↑ Вверх",lambda:self.go(dt.parent(self.path)))
        self.addr=ttk.Entry(r)
        self.addr.pack(side="left",fill="x",expand=True,padx=5)
        self.addr.bind("<Return>",self.address)
        self.query=ttk.Entry(r,width=19)
        self.query.pack(side="left")
        self.query.bind("<Return>",self.find)
        button(r,"Найти далее",self.find)
        w.bind("<Control-f>",lambda e:self.query.focus_set())
        self.note=ttk.Label(body,text="",anchor="w")
        self.note.pack(side="bottom",fill="x",pady=3)
        panes=ttk.Panedwindow(body,orient="horizontal")
        panes.pack(fill="both",expand=True,pady=5)
        left=ttk.Frame(panes,width=300);right=ttk.Frame(panes)
        panes.add(left,weight=1);panes.add(right,weight=3)
        self.count=ttk.Label(left,text="",padding=5)
        self.count.pack(fill="x")
        self.nav=tree(left,{})
        self.nav.column("#0",width=280)
        self.nav.tag_configure("off",foreground="#828b96")
        self.nav.bind("<<TreeviewSelect>>",self.selected)
        self.title=ttk.Label(right,font=("Segoe UI",13,"bold"),padding=3)
        self.title.pack(fill="x")
        self.driver=ttk.Label(right,wraplength=615,padding=3)
        self.driver.pack(fill="x")
        split=ttk.Panedwindow(right,orient="vertical")
        split.pack(fill="both",expand=True)
        top=ttk.Frame(split);bottom=ttk.Frame(split)
        split.add(top,weight=3);split.add(bottom,weight=2)
        self.grid=tree(top,{"Байт":58,"Значение":350})
        self.grid.heading("#0",text="Свойство")
        self.grid.column("#0",width=177,stretch=False)
        self.grid.tag_configure("ref",foreground="#075eae")
        self.grid.bind("<<TreeviewSelect>>",self.detail)
        self.grid.bind("<Double-1>",self.follow)
        self.grid.bind("<Return>",self.follow)
        r=ttk.Frame(bottom);r.pack(fill="x",pady=4)
        self.targets=ttk.Combobox(r,state="readonly")
        self.targets.pack(side="left",fill="x",expand=True)
        self.jump=button(r,"Перейти →",self.follow)
        self.text=ScrolledText(bottom,height=6,width=35,wrap="word",bg=NAVY,fg="#e6f4ff",
                               font=("Consolas",11),padx=9,pady=7,state="disabled")
        self.text.pack(fill="both",expand=True)
        if app and app.experiment.dt_last:
            self.show(app.experiment.dt_last,"ЭКСПЕРИМЕНТ")
        else:
            self.load(SAMPLE,"АРХИВ")
        w.after_idle(lambda:panes.sashpos(0,300) if w.winfo_exists() else None)

    def load(self,path,origin):
        try:
            s=dt.read_snapshot(path)
        except Exception as ex:
            messagebox.showerror("Снимок отклонён",str(ex),parent=self.win)
            return
        self.show(s,origin)

    def open(self):
        path=filedialog.askopenfilename(parent=self.win,initialdir=paths.folder('projects'),filetypes=[("KonSol DT","*.json")])
        if path:paths.remember(path);self.load(path,"ФАЙЛ")

    def save(self):
        if not self.snap:return
        path=filedialog.asksaveasfilename(parent=self.win,initialdir=paths.folder('projects'),defaultextension=".json",initialfile="dt-copy.json")
        if path:
            try:
                with open(path,"x",encoding="utf8") as f:json.dump(self.snap,f,ensure_ascii=False,indent=2)
                paths.remember(path)
                self.note.config(text="Копия сохранена на ПК")
            except OSError as ex:messagebox.showerror("Выберите новое имя",str(ex),parent=self.win)

    def show(self,s,origin):
        dt.validate(s)
        first=self.snap is None
        self.snap=s
        self.nodes=s["nodes"]
        self.h,self.warnings=dt.phandles(self.nodes)
        self.by=dt.bindings(s)
        self.last_query=None
        self.backstack.clear()
        self.source.config(text=f'{origin}   •   {s["captured_at"]}   •   SHA256  {s["content_sha256"][:16]}…')
        self.count.config(text=f'Узлы  {len(self.nodes)}     Свойства  {sum(map(len,self.nodes.values()))}')
        self.nav.delete(*self.nav.get_children())
        for p in sorted(self.nodes):
            self.nav.insert("" if p=="/" else dt.parent(p),"end",iid=p,text=p.split("/")[-1] or "/",
                            open=p=="/",tags=("off",) if dt.status(self.nodes,p)=="disabled" else ())
        self.go("/pmu" if first and "/pmu" in self.nodes else self.path if self.path in self.nodes else "/",
                "interrupt-parent" if first else self.prop,False)
        self.note.config(text="Синие свойства содержат ссылки. Двойной щелчок открывает узел.   •   Ctrl+F — поиск" if not self.warnings else self.warnings[0])

    def go(self,p,key=None,remember=True):
        if p not in self.nodes:
            self.note.config(text="Узел отсутствует в снимке");return
        if remember and p!=self.path:self.backstack.append((self.path,self.prop))
        self.path=p
        self.addr.delete(0,"end");self.addr.insert(0,p)
        self.nav.selection_set(p);self.nav.focus(p);self.nav.see(p)
        self.title.config(text=(p.split("/")[-1] or "/")+"   ·   "+dt.status(self.nodes,p))
        drivers="  •  ".join(d["device"]+" → "+d["driver"] for d in self.by.get(p,[]))
        self.driver.config(text=drivers or "В снимке нет привязки драйвера",foreground=TEAL if drivers and "UNBOUND" not in drivers else "#677384")
        self.grid.delete(*self.grid.get_children())
        self.values={}
        for k,v in sorted(self.nodes[p].items()):
            val,refs=display(self.nodes,p,k,self.h)
            self.values[k]=(val,refs)
            self.grid.insert("","end",iid=k,text=k,values=(len(v)//2,val[:256]),tags=("ref",) if refs else ())
        if self.values:
            key=key if key in self.values else next(iter(self.values))
            self.grid.selection_set(key);self.grid.focus(key);self.grid.see(key)
        self.detail()

    def selected(self,event):
        sel=self.nav.selection()
        if sel and sel[0]!=self.path:self.go(sel[0])

    def detail(self,event=None):
        sel=self.grid.selection()
        self.prop=k=sel[0] if sel else None
        refs=[]
        msg="Нет свойств"
        if k:
            val,refs=self.values[k]
            b=dt.raw(self.nodes,self.path,k)
            msg=f"{k}   ·   {len(b)} Б\n{val[:8192]}\n\nHEX\n{dump(b) or '∅'}"
        self.targets.configure(values=refs)
        self.targets.set(refs[0] if refs else "")
        self.jump.configure(state="normal" if refs else "disabled")
        self.text.config(state="normal");self.text.delete("1.0","end")
        self.text.insert("1.0",msg);self.text.config(state="disabled")

    def follow(self,event=None):
        if self.targets.get():self.go(self.targets.get())

    def back(self):
        if self.backstack:self.go(*self.backstack.pop(),remember=False)

    def copy(self):
        self.win.clipboard_clear();self.win.clipboard_append(BASE+self.path)
        self.note.config(text="Путь скопирован  •  "+BASE+self.path)

    def address(self,event):
        p=self.addr.get().strip()
        if p.startswith(BASE):p=p[len(BASE):]
        self.go(p.rstrip("/") or "/")

    def find(self,event=None):
        q=self.query.get().strip()
        if not q:return
        if self.last_query!=q:
            self.matches=list(search(self.nodes,q));self.idx=0;self.last_query=q
        if not self.matches:self.note.config(text="Совпадений нет");return
        self.go(*self.matches[self.idx])
        self.note.config(text=f"{self.idx+1} / {len(self.matches)}   •   {q}")
        self.idx=(self.idx+1)%len(self.matches)

    def refresh(self):
        if self.app:
            if self.app.busy:self.note.config(text="Загрузчик занят");return
            self.app.ssh_action("dt_ssh_capture")
            if self.app.busy:self.note.config(text="Чтение через SSH…")
            return
        if self.locked:return
        dlg=tk.Toplevel(self.win);dlg.title("SSH / Linux");dlg.transient(self.win)
        box=ttk.Frame(dlg,padding=16);box.pack()
        host,user,key=getattr(self,"profile",("","root",""))
        fields=[]
        for label,value in (("IPv4 платы",host),("Пользователь",user),("Локальный ключ",key)):
            ttk.Label(box,text=label).pack(anchor="w")
            entry=ttk.Entry(box,width=42,show="*" if fields and len(fields)==2 else "")
            entry.insert(0,value);entry.pack();fields.append(entry)
        def choose():
            p=filedialog.askopenfilename(parent=dlg)
            if p:paths.remember(p,True);fields[2].delete(0,"end");fields[2].insert(0,p)
        def start():
            from ebaz_ssh import ssh_args
            profile=tuple(e.get().strip() for e in fields)
            try:ssh_args(*profile)
            except Exception as ex:messagebox.showerror("SSH",str(ex),parent=dlg);return
            self.profile=profile;dlg.destroy()
            self.locked=True;self.read.config(state="disabled")
            self.note.config(text="Чтение через SSH… До 180 секунд.")
            result=queue.Queue()
            def fetch():
                try:result.put(dt.capture(*profile))
                except Exception as ex:result.put(ex)
            def poll():
                if result.empty():self.win.after(120,poll);return
                self.locked=False;self.read.config(state="normal")
                value=result.get()
                if isinstance(value,Exception):
                    self.note.config(text="Ошибка SSH. Сохранён предыдущий снимок.")
                    messagebox.showerror("SSH",str(value),parent=self.win)
                else:self.show(value,"SSH")
            threading.Thread(target=fetch,daemon=True).start();poll()
        ttk.Button(box,text="Выбрать ключ…",command=choose).pack(fill="x",pady=6)
        ttk.Button(box,text="Прочитать дерево",command=start).pack(fill="x")
        dlg.grab_set()

if __name__=="__main__":
    Explorer().win.mainloop()
