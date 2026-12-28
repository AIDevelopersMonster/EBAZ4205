"""Driver Inspector GUI. All reads through SSH, no target write controls."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from tkinter.scrolledtext import ScrolledText
from ebaz_clock_gui import ClockWindow
from ebaz_experiment import unique_text,json_text
import ebaz_driver as dr

class DriverWindow:
    tree=ClockWindow.tree
    replace_text=staticmethod(ClockWindow.replace_text)
    def __init__(self,app):
        self.app=app;self.win=tk.Toplevel(app.root)
        self.win.title("KonSol v0.9.0 | Driver Inspector")
        self.win.geometry("1250x790");self.win.minsize(900,600)
        self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.snap=None;self.baseline=None;self.auto=tk.BooleanVar(value=True)
        self.query=tk.StringVar();self.unbound=tk.BooleanVar(value=False)
        self.meta=tk.StringVar(value="Нет снимка");self.status=tk.StringVar(value="Настройте SSH / Linux в основном окне.")
        h=ttk.Frame(self.win,padding=12);h.pack(fill="x")
        ttk.Label(h,text="Driver Inspector",font=("Segoe UI",19,"bold")).pack(anchor="w")
        ttk.Label(h,text="Linux • sysfs / procfs / dmesg • SSH DIRECT • только чтение, без MMIO").pack(anchor="w")
        r=ttk.Frame(h);r.pack(fill="x",pady=6);self.buttons=[]
        def btn(parent,label,fn):
            b=ttk.Button(parent,text=label,command=fn);b.pack(side="left",padx=(0,4));self.buttons.append(b);return b
        btn(r,"Читать SSH",lambda:app.ssh_action("driver_ssh_capture"))
        btn(r,"Открыть JSON",lambda:self.open_file(False))
        self.save_btn=btn(r,"Копия JSON",lambda:self.save("json"))
        self.report_btn=btn(r,"Отчёт TXT",lambda:self.save("txt"))
        btn(r,"Папка эксперимента",app.open_experiment)
        btn(r,"Новый эксперимент",app.new_experiment)
        ttk.Label(h,textvariable=app.experiment_label).pack(anchor="w")
        ttk.Label(h,textvariable=self.meta,wraplength=1050).pack(anchor="w")
        ttk.Label(h,textvariable=self.status,foreground="#17669a",wraplength=1050).pack(anchor="w")
        tabs=ttk.Notebook(self.win);tabs.pack(fill="both",expand=True,padx=12,pady=(0,12))
        def page(title):
            p=ttk.Frame(tabs,padding=6);tabs.add(p,text=title);return p
        p=page("Устройства / драйверы")
        r=ttk.Frame(p);r.pack(fill="x",pady=(0,6))
        ttk.Label(r,text="Фильтр").pack(side="left")
        ttk.Entry(r,textvariable=self.query).pack(side="left",fill="x",expand=True,padx=6)
        ttk.Checkbutton(r,text="Только UNBOUND",variable=self.unbound,command=self.fill_devices).pack(side="left")
        self.query.trace_add("write",lambda *_:self.fill_devices())
        self.dev=self.tree(p,("bus","dev","drv","mod","dt","sys"),("Шина","Устройство","Драйвер","Модуль","of_node (полный путь)","sysfs"),(85,190,160,135,330,360))
        self.dev.bind("<<TreeviewSelect>>",self.selected_device)
        self.detail=ScrolledText(p,height=7,wrap="word",font=("Consolas",10),state="disabled");self.detail.pack(fill="x",pady=(6,0))
        p=page("Зарегистрированные")
        ttk.Label(p,text="Модуль '-' = ссылка module не наблюдалась; это не доказательство встроенного драйвера.").pack(anchor="w")
        self.reg=self.tree(p,("bus","drv","mod"),("Шина","Зарегистрированный драйвер","Модуль (symlink)"),(140,350,240))
        p=page("Классы Linux")
        self.classes=self.tree(p,("cls","dev","sys","link"),("Класс","Устройство","sysfs","Ссылка device"),(125,200,420,420))
        p=page("Модули")
        self.mod_note=tk.StringVar(value="Нет снимка")
        ttk.Label(p,textvariable=self.mod_note).pack(anchor="w")
        self.mods=self.tree(p,("name","size","refs","deps","state","address"),("Имя","Байт","Refs","Зависимые","Состояние","Адрес"),(180,100,75,250,120,150))
        p=page("MMIO / IRQ")
        self.resource_section=tk.StringVar(value="iomem")
        r=ttk.Frame(p);r.pack(fill="x")
        for k,label in (("iomem","/proc/iomem"),("interrupts","/proc/interrupts"),("devices","/proc/devices")):
            ttk.Radiobutton(r,text=label,value=k,variable=self.resource_section,command=self.fill_resources).pack(side="left",padx=5)
        ttk.Label(p,text="Ресурсы Linux, не физическая проверка IP; IRQ — счётчики Linux.").pack(anchor="w")
        self.resources=ScrolledText(p,state="disabled",wrap="none",font=("Consolas",10));self.resources.pack(fill="both",expand=True)
        p=page("dmesg")
        self.warnings_only=tk.BooleanVar(value=False)
        ttk.Checkbutton(p,text="Только строки по ключевым словам (не диагноз)",variable=self.warnings_only,command=self.fill_log).pack(anchor="w")
        ttk.Label(p,text="Последние 250 строк, если доступны. Снимок может содержать локальные сведения.").pack(anchor="w")
        self.log=ScrolledText(p,state="disabled",wrap="word",font=("Consolas",10));self.log.pack(fill="both",expand=True)
        p=page("Сравнение")
        r=ttk.Frame(p);r.pack(fill="x")
        btn(r,"Выбрать базовый JSON",lambda:self.open_file(True))
        self.pin_btn=btn(r,"Текущий снимок → база",self.pin)
        ttk.Checkbutton(r,text="Авто: предыдущий снимок",variable=self.auto,command=self.auto_base).pack(side="left")
        self.difftext=ScrolledText(p,state="disabled",wrap="word",font=("Consolas",10));self.difftext.pack(fill="both",expand=True)
        if app.experiment.driver_last:
            self.baseline=app.experiment.driver_previous or app.experiment.driver_last
            self.show(app.experiment.driver_last)
        self.sync()

    def sync(self):
        idle=self.app.busy is None
        for b in self.buttons:b.configure(state="normal" if idle else "disabled")
        for b in (self.save_btn,self.report_btn,self.pin_btn):
            b.configure(state="normal" if idle and self.snap else "disabled")

    def live_snapshot(self,s):
        prior=self.app.experiment.driver_last
        try:
            path,_=self.app.experiment.capture_driver(s);notice="Автосохранено: "+path.name
        except (ValueError,OSError) as e:
            self.app.storage_error(e);notice="Ошибка автосохранения; сохраните копию."
        if self.auto.get():self.baseline=prior or s
        self.show(s);self.status.set(self.status.get()+" | "+notice)

    def show(self,s):
        dr.validate(s);self.snap=s;c=dr.counts(s)
        self.meta.set(s["source"]+" | "+s["captured_at"]+" | Linux "+dr.section_text(s,"kernel").strip()+" | SHA256 "+s["content_sha256"][:16]+"…")
        missing=[k for k,v in s["sections"].items() if v["status"]=="UNAVAILABLE"]
        self.status.set(f"Устройства {c['devices']} | BOUND {c['bound']} | UNBOUND {c['unbound']} | registered {c['registered']} | классы {c['class_devices']} | DT {c['of_node']} | модулей {c['modules'] if c['modules'] is not None else 'н/д'}"+(" | unavailable: "+", ".join(missing) if missing else ""))
        self.fill_devices()
        for t in (self.reg,self.classes,self.mods):t.delete(*t.get_children())
        for d in s["inventory"]["registered"]:
            self.reg.insert("","end",values=tuple(d[k] for k in ("bus","driver","module")))
        for d in s["inventory"]["class_devices"]:
            self.classes.insert("","end",values=tuple(d[k] for k in ("group","device","sysfs","device_link")))
        modules=dr.module_rows(s)
        self.mod_note.set("/proc/modules недоступен" if modules is None else f"Загружено модулей: {len(modules)}; built-in в /proc/modules не перечисляются.")
        for m in modules or []:
            self.mods.insert("","end",values=tuple(m[k] for k in ("name","size","refs","dependencies","state","address")))
        self.fill_resources();self.fill_log();self.update_diff();self.sync()

    def fill_devices(self):
        if not self.snap:return
        self.dev.delete(*self.dev.get_children());self.device_rows={}
        q=self.query.get().strip().lower()
        for d in self.snap["inventory"]["devices"]:
            v=tuple(d[k] for k in ("bus","device","driver","module","of_node","sysfs"))
            if self.unbound.get() and d["driver"]!="UNBOUND":continue
            if q and q not in " ".join(v).lower():continue
            iid=self.dev.insert("","end",values=v,tags=("warn" if d["driver"]=="UNBOUND" else "ok",))
            self.device_rows[iid]=d
        self.replace_text(self.detail,"Выберите строку устройства. UNBOUND — отсутствие ссылки driver в момент чтения, не обязательно ошибка.")
    def selected_device(self,event=None):
        sel=self.dev.selection()
        if sel and sel[0] in getattr(self,"device_rows",{}):
            d=self.device_rows[sel[0]]
            self.replace_text(self.detail,"\n".join(f"{k}: {v}" for k,v in d.items())+"\nmodule '-' не доказывает built-in; of_node '-' не доказывает отсутствие DT.")
    def fill_resources(self):
        if self.snap:
            k=self.resource_section.get();self.replace_text(self.resources,dr.section_text(self.snap,k) if dr.available(self.snap,k) else "UNAVAILABLE")
    def fill_log(self):
        if not self.snap:return
        t="UNAVAILABLE" if not dr.available(self.snap,"dmesg") else ("\n".join(dr.warning_lines(self.snap)) or "По выбранным ключевым словам строк нет.") if self.warnings_only.get() else dr.section_text(self.snap,"dmesg")
        self.replace_text(self.log,t)
    def update_diff(self):
        self.replace_text(self.difftext,dr.comparison_report(self.baseline,self.snap) if self.baseline and self.snap else "Нет базы / текущего снимка.")
    def pin(self):
        if self.snap:self.auto.set(False);self.baseline=self.snap;self.update_diff()
    def auto_base(self):
        if self.auto.get():self.baseline=self.app.experiment.driver_previous or self.app.experiment.driver_last;self.update_diff()
    def open_file(self,base=False):
        p=filedialog.askopenfilename(parent=self.win,initialdir=str(self.app.experiment.snapshots),filetypes=[("Driver JSON","*.json")])
        if not p:return
        try:
            s=dr.read_snapshot(p)
            if base:self.baseline=s;self.auto.set(False);self.update_diff()
            else:self.show(s)
        except (ValueError,OSError) as e:messagebox.showerror("Driver Inspector",str(e),parent=self.win)
    def save(self,ext):
        if not self.snap:return
        try:
            p=unique_text(self.app.experiment.snapshots if ext=="json" else self.app.experiment.reports,"driver-copy","."+ext,json_text(self.snap) if ext=="json" else dr.report(self.snap))
            self.status.set("Копия: "+p.name)
        except OSError as e:messagebox.showerror("Driver Inspector",str(e),parent=self.win)
    def close(self):
        if self.app.busy!="driver_ssh_capture":self.win.destroy()
