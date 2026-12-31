"""AXI map inspector, no direct bus access."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from tkinter.scrolledtext import ScrolledText
from ebaz_clock_gui import ClockWindow
from ebaz_experiment import unique_text,json_text
import ebaz_axi as a

class AxiWindow:
    tree=ClockWindow.tree
    replace_text=staticmethod(ClockWindow.replace_text)
    def __init__(self,app):
        self.app=app;self.win=tk.Toplevel(app.root)
        self.win.title("KonSol v1.5.0 | AXI / Address Map Inspector")
        self.win.geometry("1150x780");self.win.minsize(850,600)
        self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.snap=None;self.baseline=None;self.auto=tk.BooleanVar(value=True)
        self.status=tk.StringVar(value="Справочная карта • живой снимок ещё не прочитан")
        self.meta=tk.StringVar()
        h=ttk.Frame(self.win,padding=12);h.pack(fill="x")
        ttk.Label(h,text="AXI / Address Map Inspector",font=("Segoe UI",19,"bold")).pack(anchor="w")
        ttk.Label(h,text="Zynq-7000 • UG585 • только метаданные • MMIO не читается").pack(anchor="w")
        row=ttk.Frame(h);row.pack(fill="x",pady=6);self.buttons=[]
        def btn(label,fn):
            b=ttk.Button(row,text=label,command=fn);b.pack(side="left",padx=(0,4));self.buttons.append(b);return b
        self.read_btn=btn("Читать UART",self.capture)
        self.ssh_btn=btn("Читать SSH",lambda:app.ssh_action("axi_ssh_capture"))
        btn("Открыть JSON",self.open_file)
        self.save_btn=btn("Копия JSON",lambda:self.save("json"))
        self.report_btn=btn("Копия TXT",lambda:self.save("txt"))
        btn("Папка эксперимента",app.open_experiment)
        btn("Новый эксперимент",app.new_experiment)
        ttk.Label(h,textvariable=app.experiment_label).pack(anchor="w")
        ttk.Label(h,textvariable=self.meta).pack(anchor="w")
        ttk.Label(h,textvariable=self.status,foreground="#17669a",wraplength=1000).pack(anchor="w")
        tabs=ttk.Notebook(self.win);tabs.pack(fill="both",expand=True,padx=12,pady=(0,12))
        pages=[ttk.Frame(tabs,padding=8) for _ in range(6)]
        for page,name in zip(pages,("Карта PS / PL","U-Boot / RAM","Linux / iomem","Device Tree","Драйверы","Сравнение")):tabs.add(page,text=name)
        m=self.tree(pages[0],("a","b","name","note"),("Начало","Конец","Область","Источник / ограничение"),(120,120,170,580))
        for x,y,n,v in a.MAP+[a.EXPECTED]:m.insert("","end",values=(a.hx(x),a.hx(y),n,v))
        for x,n in a.BASES:m.insert("","end",values=(a.hx(x),"—",n,"UG585: базовый адрес PS, не диапазон"))
        self.bd=ScrolledText(pages[1],state="disabled",font=("Consolas",10));self.bd.pack(fill="both",expand=True)
        self.io=self.tree(pages[2],("a","b","n"),("Начало","Конец","Ресурс Linux (вложенность сохранена)"),(140,140,700))
        self.dt=self.tree(pages[3],("p","a","s","f","st","c","n"),("Узел DT","Bus addr","Размер","PS addr","status","compatible","Примечание"),(270,115,110,115,85,240,250))
        self.dt_notes=tk.StringVar(value="Нет снимка");ttk.Label(pages[3],textvariable=self.dt_notes,wraplength=1000).pack(anchor="w")
        self.dr=self.tree(pages[4],("d","r"),("Platform device","Driver / UNBOUND"),(450,450))
        row=ttk.Frame(pages[5]);row.pack(fill="x")
        btn("Выбрать базовый JSON",lambda:self.open_file(True))
        self.pin_btn=btn("Текущий снимок → база",self.pin)
        ttk.Checkbutton(row,text="Авто: предыдущий снимок",variable=self.auto,command=self.auto_base).pack(side="left")
        self.diff=ScrolledText(pages[5],state="disabled",font=("Consolas",10));self.diff.pack(fill="both",expand=True)
        if app.experiment.axi_last:
            self.baseline=app.experiment.axi_previous or app.experiment.axi_last;self.show(app.experiment.axi_last)
        self.sync()
    def sync(self):
        idle=self.app.busy is None
        for b in self.buttons:b.configure(state="normal" if idle else "disabled")
        self.read_btn.configure(state="normal" if idle and self.app.connected and self.app.mode in ("uboot","linux-root") else "disabled")
        for b in (self.save_btn,self.report_btn,self.pin_btn):b.configure(state="normal" if idle and self.snap else "disabled")
    def capture(self):
        if self.app.busy or not self.app.connected or self.app.mode not in ("uboot","linux-root"):return
        self.status.set("Чтение метаданных…");self.app.action("axi_capture",self.app.mode)
    def live_snapshot(self,snap):
        prior=self.app.experiment.axi_last
        try:
            path,_=self.app.experiment.capture_axi(snap);notice="Автосохранено: "+path.name
        except (ValueError,OSError) as e:self.app.storage_error(e);notice="Ошибка автосохранения; сохраните копию."
        if self.auto.get():self.baseline=prior or snap
        self.show(snap);self.status.set(self.status.get()+" | "+notice)
    def show(self,snap):
        r=a.raw_values(snap);self.snap=snap
        self.meta.set(snap["source"]+" | "+snap["captured_at"])
        for t in (self.io,self.dt,self.dr):t.delete(*t.get_children())
        self.replace_text(self.bd,r.get("bdinfo","Недоступно в Linux; используйте iomem."))
        if "bdinfo" in r:
            self.status.set("bdinfo получен; Linux DT / iomem / drivers не применимы")
            self.dt_notes.set("Недоступно в U-Boot")
        else:
            io=a.iomem(snap);dt,err=a.decode_reg(snap);dr=a.drivers(snap)
            for x,y,level,n in io:self.io.insert("","end",values=(a.hx(x),a.hx(y)," "*level+n))
            for p,x,z,f,st,c,n in dt:self.dt.insert("","end",values=(p,a.hx(x),a.hx(z),a.hx(f),st,c,n))
            for d,v in dr:self.dr.insert("","end",values=(d,v))
            self.dt_notes.set("Scope: root, /amba, /amba_pl; "+("; ".join(err)[:600] if err else "см. статус и ranges"))
            for key,tree,width in (("iomem",self.io,3),("dt",self.dt,7),("drivers",self.dr,2)):
                if "UNAVAILABLE" in r[key]:
                    tree.insert("","end",values=("НЕ ПРОЧИТАНО",r[key][:200])+("—",)*(width-2))
            unavailable=[k for k in a.SECTIONS if "UNAVAILABLE" in r[k]]
            self.status.set(f"iomem {len(io)} | DT reg {len(dt)} | platform {len(dr)} | "+("НЕПОЛНЫЙ: "+", ".join(unavailable) if unavailable else "метаданные получены"))
            if snap.get("capture_note"):self.status.set(self.status.get()+" | "+snap["capture_note"])
            self.dt_notes.set(self.dt_notes.get()+"\n"+a.expected_assessment(snap))
        self.update_diff();self.sync()
    def update_diff(self):
        self.replace_text(self.diff,a.comparison_report(self.baseline,self.snap) if self.baseline and self.snap else "Нет базы / текущего снимка.")
    def pin(self):
        if self.snap:self.auto.set(False);self.baseline=self.snap;self.update_diff()
    def auto_base(self):
        if self.auto.get():self.baseline=self.app.experiment.axi_previous or self.app.experiment.axi_last;self.update_diff()
    def open_file(self,base=False):
        p=filedialog.askopenfilename(parent=self.win,initialdir=str(self.app.experiment.snapshots),filetypes=[("AXI JSON","*.json")])
        if not p:return
        try:
            s=a.load_snapshot(p)
            if base:self.baseline=s;self.auto.set(False);self.update_diff()
            else:self.show(s)
        except (ValueError,OSError) as e:messagebox.showerror("AXI Inspector",str(e),parent=self.win)
    def save(self,ext):
        if not self.snap:return
        try:
            p=unique_text(self.app.experiment.snapshots if ext=="json" else self.app.experiment.reports,"axi-copy","."+ext,json_text(self.snap) if ext=="json" else a.report(self.snap))
            self.status.set("Копия: "+p.name)
        except OSError as e:messagebox.showerror("AXI Inspector",str(e),parent=self.win)
    def close(self):
        if self.app.busy not in ("axi_capture","axi_ssh_capture"):self.win.destroy()
