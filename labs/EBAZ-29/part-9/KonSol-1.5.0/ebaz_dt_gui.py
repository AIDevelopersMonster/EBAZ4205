"""Device Tree Inspector: full live tree and lossless property views."""
import tkinter as tk
import ebaz_paths as paths
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
from ebaz_clock_gui import ClockWindow
from ebaz_experiment import unique_text,json_text
import ebaz_dt as dt

class DtWindow:
    tree=ClockWindow.tree
    replace_text=staticmethod(ClockWindow.replace_text)
    def __init__(self,app):
        self.app=app;self.win=tk.Toplevel(app.root)
        self.win.title("KonSol v1.5.0 | Device Tree Inspector")
        self.win.geometry("1240x780");self.win.minsize(900,600)
        self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.snap=None;self.baseline=None;self.handles={};self.by_path={};self.path_by_id={};self.prop_by_id={}
        self.auto=tk.BooleanVar(value=True);self.query=tk.StringVar()
        self.meta=tk.StringVar(value="Нет снимка");self.status=tk.StringVar(value="Настройте SSH / Linux в основном окне.")
        h=ttk.Frame(self.win,padding=12);h.pack(fill="x")
        ttk.Label(h,text="Device Tree Inspector",font=("Segoe UI",19,"bold")).pack(anchor="w")
        ttk.Label(h,text="Linux live DT • свойства, связи, драйверы • только чтение; AXI/MMIO не читается").pack(anchor="w")
        r=ttk.Frame(h);r.pack(fill="x",pady=6);self.buttons=[]
        def btn(parent,label,fn):
            b=ttk.Button(parent,text=label,command=fn);b.pack(side="left",padx=(0,4));self.buttons.append(b);return b
        self.read_btn=btn(r,"Читать SSH",lambda:app.ssh_action("dt_ssh_capture"))
        btn(r,"Открыть JSON",lambda:self.open_file(False))
        self.save_btn=btn(r,"Копия JSON",lambda:self.save("json"))
        self.report_btn=btn(r,"Отчёт TXT",lambda:self.save("txt"))
        btn(r,"Папка эксперимента",app.open_experiment)
        btn(r,"Новый эксперимент",app.new_experiment)
        ttk.Label(h,textvariable=app.experiment_label).pack(anchor="w")
        ttk.Label(h,textvariable=self.meta,wraplength=1050).pack(anchor="w")
        ttk.Label(h,textvariable=self.status,foreground="#17669a",wraplength=1050).pack(anchor="w")
        tabs=ttk.Notebook(self.win);tabs.pack(fill="both",expand=True,padx=12,pady=(0,12))
        page=ttk.Frame(tabs,padding=6);tabs.add(page,text="Дерево / свойства")
        search=ttk.Frame(page);search.pack(fill="x",pady=(0,5))
        ttk.Label(search,text="Поиск (путь / compatible / свойство)").pack(side="left")
        entry=ttk.Entry(search,textvariable=self.query);entry.pack(side="left",fill="x",expand=True,padx=6)
        entry.bind("<Return>",lambda _:self.find())
        ttk.Button(search,text="Найти",command=self.find).pack(side="left")
        self.find_result=tk.StringVar();ttk.Label(search,textvariable=self.find_result).pack(side="left",padx=8)
        pane=ttk.Panedwindow(page,orient="horizontal");pane.pack(fill="both",expand=True)
        left=ttk.Frame(pane);right=ttk.Frame(pane);pane.add(left,weight=2);pane.add(right,weight=3)
        box=ttk.Frame(left);box.pack(fill="both",expand=True)
        self.nodes=ttk.Treeview(box,columns=("status","driver"),show="tree headings",selectmode="browse")
        self.nodes.heading("#0",text="Узел DT");self.nodes.column("#0",width=230,minwidth=120)
        self.nodes.heading("status",text="status");self.nodes.column("status",width=105,minwidth=70)
        self.nodes.heading("driver",text="Драйвер");self.nodes.column("driver",width=110,minwidth=70)
        vy=ttk.Scrollbar(box,orient="vertical",command=self.nodes.yview);vx=ttk.Scrollbar(box,orient="horizontal",command=self.nodes.xview)
        self.nodes.configure(yscrollcommand=vy.set,xscrollcommand=vx.set)
        self.nodes.grid(row=0,column=0,sticky="nsew");vy.grid(row=0,column=1,sticky="ns");vx.grid(row=1,column=0,sticky="ew")
        box.rowconfigure(0,weight=1);box.columnconfigure(0,weight=1)
        self.nodes.bind("<<TreeviewSelect>>",self.select_node)
        self.node_title=tk.StringVar();ttk.Label(right,textvariable=self.node_title,wraplength=620).pack(anchor="w")
        props=ttk.Frame(right);props.pack(fill="both",expand=True)
        self.props=self.tree(props,("p","bytes","value"),("Свойство","Байт","Декодирование"),(190,65,440))
        self.props.bind("<<TreeviewSelect>>",self.select_prop)
        ttk.Label(right,text="Выбранное свойство: интерпретация и точные HEX-байты").pack(anchor="w",pady=(6,2))
        self.detail=ScrolledText(right,height=7,wrap="word",font=("Consolas",10),state="disabled");self.detail.pack(fill="x")
        rel=ttk.Frame(tabs,padding=6);tabs.add(rel,text="Связи / phandle")
        self.links=self.tree(rel,("p","k","v"),("Узел","Свойство","Поставщик / аргументы"),(360,160,700))
        self.tabs=tabs
        for widget in (self.props,self.links):
            widget.bind("<Double-1>",self.follow)
            widget.bind("<Return>",self.follow)
        ttk.Label(rel,text="Двойной щелчок по *-supply → источник питания").pack()
        drv=ttk.Frame(tabs,padding=6);tabs.add(drv,text="Драйверы Linux")
        ttk.Label(drv,text="Сопоставление по sysfs of_node; отсутствующая запись не доказывает отсутствие устройства.").pack(anchor="w")
        self.drivers=self.tree(drv,("p","bus","dev","drv"),("Узел","Шина","Device","Driver"),(420,100,220,220))
        ref=ttk.Frame(tabs,padding=6);tabs.add(ref,text="Сверка ETH125")
        self.ref_note=tk.StringVar(value="Справочная сверка, не подтверждение текущего bitstream.")
        ttk.Label(ref,textvariable=self.ref_note,wraplength=1100).pack(anchor="w")
        self.ref=self.tree(ref,("ip","expected","node","range","status","driver","note"),
            ("IP","Ожидаемый адрес","Узел DT","Диапазон DT","status","Driver","Источник / ограничение"),
            (135,135,270,180,105,160,430))
        comp=ttk.Frame(tabs,padding=6);tabs.add(comp,text="Сравнение")
        rr=ttk.Frame(comp);rr.pack(fill="x")
        btn(rr,"Выбрать базовый JSON",lambda:self.open_file(True))
        self.pin_btn=btn(rr,"Текущий снимок → база",self.pin)
        ttk.Checkbutton(rr,text="Авто: предыдущий снимок",variable=self.auto,command=self.auto_base).pack(side="left")
        self.hex_mode=tk.BooleanVar(value=False)
        ttk.Checkbutton(rr,text="HEX",variable=self.hex_mode,command=self.update_diff).pack(side="left")
        self.difftext=ScrolledText(comp,state="disabled",wrap="word",font=("Consolas",10));self.difftext.pack(fill="both",expand=True)
        if app.experiment.dt_last:
            self.baseline=app.experiment.dt_previous or app.experiment.dt_last;self.show(app.experiment.dt_last)
        self.sync()

    def sync(self):
        idle=self.app.busy is None
        for b in self.buttons:b.configure(state="normal" if idle else "disabled")
        for b in (self.save_btn,self.report_btn,self.pin_btn):b.configure(state="normal" if idle and self.snap else "disabled")

    def live_snapshot(self,s):
        prior=self.app.experiment.dt_last
        try:
            path,_=self.app.experiment.capture_dt(s);notice="Автосохранено: "+path.name
        except (ValueError,OSError) as e:
            self.app.storage_error(e);notice="Ошибка автосохранения; сохраните копию."
        if self.auto.get():self.baseline=prior or s
        self.show(s);self.status.set(self.status.get()+" | "+notice)

    def show(self,s):
        dt.validate(s);self.snap=s;nodes=s["nodes"];self.handles,warnings=dt.phandles(nodes)
        self.meta.set(s["source"]+" | "+s["captured_at"]+" | SHA256 "+s["content_sha256"][:16]+"…")
        self.status.set(f"Узлов {len(nodes)} | свойств {sum(map(len,nodes.values()))} | связей драйверов {len(s['drivers'])} | phandle warnings {len(warnings)}")
        self.nodes.delete(*self.nodes.get_children());self.by_path={};self.path_by_id={};self.prop_by_id={}
        for tree in (self.props,self.links,self.drivers,self.ref):tree.delete(*tree.get_children())
        bs=dt.bindings(s)
        for p in sorted(nodes,key=lambda p:(p.count("/"),p!="/",p)):
            parent="" if p=="/" else self.by_path[dt.parent(p)]
            name="/" if p=="/" else p.rsplit("/",1)[1]
            d=", ".join(x["driver"] for x in bs.get(p,[])) or "—"
            iid=self.nodes.insert(parent,"end",text=name,values=(dt.status(nodes,p),d),open=(p=="/"))
            self.by_path[p]=iid;self.path_by_id[iid]=p
            for k in sorted(nodes[p]):
                if k in dt.SPEC or k in dt.SINGLE or k=="interrupts" or k.endswith(("-gpio","-gpios","-supply")):
                    self.links.insert("","end",values=(p,k,dt.decode(nodes,p,k,self.handles)[:1800]))
        for w in warnings:self.links.insert("","end",values=("WARNING","phandle",w))
        for d in s["drivers"]:self.drivers.insert("","end",values=(d["path"],d["bus"],d["device"],d["driver"]))
        rows,unknown=dt.eth125_reference(s)
        for row in rows:self.ref.insert("","end",values=row)
        self.ref_note.set(f"Справочная сверка ETH125 и заводского DT; текущая PL не идентифицируется. Узлов reg без перевода адреса: {unknown}. Отсутствие совпадения не доказывает отсутствие IP.")
        self.find_result.set("");self._last_query=None;self.select_path("/")
        self.update_diff();self.sync()

    def follow(self,event):
        tree=event.widget
        row=tree.focus() if event.keysym=="Return" else tree.identify_row(event.y)
        if not row or not self.snap:return
        if tree is self.props:
            if row not in self.prop_by_id:return
            p,k=self.prop_by_id[row]
        else:p,k=tree.item(row,"values")[:2]
        q=dt.supply_target(self.snap["nodes"],p,k,self.handles)
        if q:
            self.tabs.select(0)
            self.select_path(q)
            self.nodes.focus_set()
            return "break"

    def select_path(self,p):
        iid=self.by_path[p];self.nodes.selection_set(iid);self.nodes.focus(iid);self.nodes.see(iid);self.select_node()

    def select_node(self,event=None):
        sel=self.nodes.selection()
        if not sel or not self.snap:return
        p=self.path_by_id.get(sel[0])
        if p is None:return
        nodes=self.snap["nodes"];self.node_title.set(p+" | "+dt.status(nodes,p))
        self.props.delete(*self.props.get_children());self.prop_by_id={}
        for k,h in sorted(nodes[p].items()):
            iid=self.props.insert("","end",values=(k,len(h)//2,dt.decode(nodes,p,k,self.handles)[:1800]))
            self.prop_by_id[iid]=(p,k)
        self.replace_text(self.detail,"Выберите свойство.")

    def select_prop(self,event=None):
        selected=self.props.selection()
        if not selected or selected[0] not in self.prop_by_id:return
        p,k=self.prop_by_id[selected[0]];nodes=self.snap["nodes"];h=nodes[p][k]
        hexlines="\n".join(" ".join(h[j:j+2] for j in range(i,min(i+64,len(h)),2)) for i in range(0,len(h),64))
        self.replace_text(self.detail,f"{p}\n{k} | {len(h)//2} bytes\n{dt.decode(nodes,p,k,self.handles)}\nHEX:\n{hexlines}")

    def find(self):
        if not self.snap:return
        q=self.query.get().strip().lower()
        if not q:self.find_result.set("Введите запрос");return
        nodes=self.snap["nodes"]
        if q!=getattr(self,"_last_query",None):
            self._matches=[p for p,props in sorted(nodes.items()) if q in p.lower() or any(q in k.lower() for k in props) or q in dt.decode(nodes,p,"compatible",self.handles).lower()]
            self._find_pos=0;self._last_query=q
        if not self._matches:self.find_result.set("Не найдено");return
        i=self._find_pos%len(self._matches);self._find_pos=i+1
        self.select_path(self._matches[i]);self.find_result.set(f"{i+1}/{len(self._matches)}")

    def update_diff(self):
        self.replace_text(self.difftext,dt.comparison_report(self.baseline,self.snap,self.hex_mode.get()) if self.baseline and self.snap else "Нет базы / текущего снимка.")

    def pin(self):
        if self.snap:self.auto.set(False);self.baseline=self.snap;self.update_diff()

    def auto_base(self):
        if self.auto.get():self.baseline=self.app.experiment.dt_previous or self.app.experiment.dt_last;self.update_diff()

    def open_file(self,base=False):
        p=filedialog.askopenfilename(parent=self.win,initialdir=str(self.app.experiment.snapshots),filetypes=[("Device Tree JSON","*.json")])
        if not p:return
        try:
            s=dt.read_snapshot(p)
            paths.remember(p)
            if base:self.baseline=s;self.auto.set(False);self.update_diff()
            else:self.show(s)
        except (ValueError,OSError) as e:messagebox.showerror("Device Tree Inspector",str(e),parent=self.win)

    def save(self,ext):
        if not self.snap:return
        try:
            p=unique_text(self.app.experiment.snapshots if ext=="json" else self.app.experiment.reports,"dt-copy","."+ext,json_text(self.snap) if ext=="json" else dt.report(self.snap))
            self.status.set("Копия: "+p.name)
        except OSError as e:messagebox.showerror("Device Tree Inspector",str(e),parent=self.win)

    def close(self):
        if self.app.busy!="dt_ssh_capture":self.win.destroy()
