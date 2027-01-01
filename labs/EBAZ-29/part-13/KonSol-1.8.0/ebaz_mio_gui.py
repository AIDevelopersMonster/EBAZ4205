"""MIO / EMIO Inspector: shares the original UART Session and experiment archive."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
from pathlib import Path
import ebaz_mio as mio
from ebaz_clock_gui import ClockWindow
from ebaz_experiment import unique_text, json_text

class MioWindow:
    tree=ClockWindow.tree
    replace_text=staticmethod(ClockWindow.replace_text)
    def __init__(self,app):
        self.app=app
        self.win=tk.Toplevel(app.root)
        self.win.title("KonSol v1.8.0 | MIO / EMIO Inspector")
        self.win.geometry("1150x780");self.win.minsize(850,600)
        self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.snap=None;self.baseline=None
        self.auto=tk.BooleanVar(value=True)
        self.show_equal=tk.BooleanVar(value=True)
        self.status=tk.StringVar(value="Нет снимка. Подключите плату или откройте JSON.")
        self.meta=tk.StringVar()
        h=ttk.Frame(self.win,padding=12);h.pack(fill="x")
        ttk.Label(h,text="MIO / EMIO Inspector",font=("Segoe UI",19,"bold")).pack(anchor="w")
        ttk.Label(h,text="Zynq-7000 / UG585 v1.15 • только чтение • 54 MIO, 64 PS GPIO EMIO").pack(anchor="w")
        row=ttk.Frame(h);row.pack(fill="x",pady=6)
        self.buttons=[]
        def btn(label,fn,group=True):
            b=ttk.Button(row,text=label,command=fn);b.pack(side="left",padx=(0,5))
            if group:self.buttons.append(b)
            return b
        self.read_btn=btn("Прочитать плату",self.capture,False)
        btn("Открыть JSON / дамп",self.open_file)
        self.save_btn=btn("Копия JSON",lambda:self.save("json"))
        self.report_btn=btn("Копия TXT",lambda:self.save("txt"))
        btn("Папка эксперимента",app.open_experiment)
        btn("Новый эксперимент",app.new_experiment)
        ttk.Label(h,textvariable=app.experiment_label).pack(anchor="w")
        ttk.Label(h,textvariable=self.meta).pack(anchor="w")
        ttk.Label(h,textvariable=self.status,foreground="#17669a",wraplength=1050).pack(anchor="w")
        tabs=ttk.Notebook(self.win);tabs.pack(fill="both",expand=True,padx=12,pady=(0,12))
        overview,emio,regs,diff=[ttk.Frame(tabs,padding=8) for _ in range(4)]
        tabs.add(overview,text="54 MIO / pinmux")
        tabs.add(emio,text="64 EMIO / PS GPIO")
        tabs.add(regs,text="Регистры / поля")
        tabs.add(diff,text="Сравнение")
        self.overview=self.tree(overview,("mio","bank","mux","function","io","speed","pull","tri","ball","pcb","status"),
            ("MIO","I/O bank","Mux","Функция PS","IO Type","Speed","Pullup","TRI","Ball","PCB (справка)","Статус / предупреждения"),
            (70,80,80,250,105,70,75,65,70,130,300))
        ttk.Label(overview,text="Назначение регистра ≠ реальное напряжение или свободный контакт. TRI=1: выход отключён.",wraplength=1050).pack(anchor="w")
        self.emeta=tk.StringVar(value="Нет снимка")
        ttk.Label(emio,textvariable=self.emeta,wraplength=1050).pack(anchor="w")
        self.emtree=self.tree(emio,("emio","ps","bank","bit","d","o","latch","read","state"),
           ("EMIO","PS GPIO","GPIO bank","Bit","DIRM","OEN","DATA","DATA_RO","Состояние PS"),(80,90,90,70,70,70,70,80,220))
        ttk.Label(emio,text="EMIOGPIOTN=DIRM & OEN; это сигнал PS→PL, не состояние физического вывода. DATA_RO: вход при DIRM=0. GEM0 MII — отдельный интерфейс; AXI GPIO 0x41200000 — IP в PL.",wraplength=1050).pack(anchor="w")
        self.regs=self.tree(regs,("addr","name","value","status"),("Адрес","Регистр","Значение","Статус"),(130,205,110,250),height=12)
        self.regs.bind("<<TreeviewSelect>>",self.select_reg)
        self.regtext=ScrolledText(regs,height=12,state="disabled",font=("Consolas",10));self.regtext.pack(fill="both",expand=True)
        row=ttk.Frame(diff);row.pack(fill="x")
        self.base_btn=btn("Выбрать базовый JSON",lambda:self.open_file(True))
        self.pin_btn=btn("Текущий снимок → база",self.pin)
        ttk.Checkbutton(row,text="Авто: предыдущий снимок",variable=self.auto,command=self.auto_base).pack(side="left")
        ttk.Checkbutton(row,text="Показать совпадающие",variable=self.show_equal,command=self.update_diff).pack(side="left")
        self.diffmeta=tk.StringVar(value="Нет базы");ttk.Label(diff,textvariable=self.diffmeta).pack(anchor="w")
        self.diff=self.tree(diff,("addr","reg","base","now","xor"),("Адрес","Регистр","База","Текущий","XOR"),(130,230,120,120,120),height=12)
        self.difftext=ScrolledText(diff,height=12,state="disabled",font=("Consolas",10));self.difftext.pack(fill="both",expand=True)
        if app.experiment.mio_last is not None:
            self.baseline=app.experiment.mio_previous or app.experiment.mio_last
            self.show(app.experiment.mio_last)
        self.sync()
    def sync(self):
        idle=self.app.busy is None
        self.read_btn.configure(state="normal" if idle and self.app.connected and self.app.mode in ("uboot","linux-root") else "disabled")
        for b in self.buttons:b.configure(state="normal" if idle else "disabled")
        for b in (self.save_btn,self.report_btn,self.pin_btn):b.configure(state="normal" if idle and self.snap else "disabled")
    def capture(self):
        if self.app.busy or not self.app.connected or self.app.mode not in ("uboot","linux-root"):return
        if messagebox.askyesno("MIO / EMIO Inspector","Подтверждено приглашение? Только чтение 58 SLCR и до 8 GPIO регистров; без записи.",parent=self.win):
            self.status.set("Чтение…");self.app.action("mio_capture",self.app.mode)
    def live_snapshot(self,snap):
        prior=self.app.experiment.mio_last
        try:
            path,_=self.app.experiment.capture_mio(snap);notice="Автосохранено: "+path.name
        except (OSError,ValueError) as exc:
            self.app.storage_error(exc);notice="Ошибка автосохранения; сохраните копию."
        if self.auto.get():self.baseline=prior or snap
        self.show(snap);self.status.set(self.status.get()+" | "+notice)
    def show(self,snap):
        raw=mio.raw_values(snap);self.snap=snap;self.data=raw
        self.meta.set(snap["source"]+" | "+snap["captured_at"])
        pins=mio.pins(snap)
        self.status.set(f"58/58 SLCR | {len(raw)-58}/8 GPIO | {sum(bool(r['warnings']) for r in pins)} MIO с замечаниями")
        self.emeta.set(mio.emio_status(snap))
        for w in (self.overview,self.emtree,self.regs):w.delete(*w.get_children())
        for r in pins:
            b=r["board"]; f=r["fields"]
            self.overview.insert("","end",values=(r["index"],r["io_bank"],f"L{r['level']}={r['select']}",r["function"],r["io"],r["speed"],f["PULLUP"],f"{f['TRI_ENABLE']}/{r['tri']}",b["zynq_ball"],b["signal_from_public_pinout"],b["physical_status"]+"; "+"; ".join(r["warnings"])),tags=("warn" if r["warnings"] else "",))
        for row in mio.emio(snap) or [(i,54+i,2+i//32,i%32,"—","—","—","—","NOT READ") for i in range(64)]:self.emtree.insert("","end",values=row)
        for a in mio.ADDRESSES:
            self.regs.insert("","end",iid=f"{a:08X}",values=(f"0x{a:08X}",mio.NAMES[a],f"0x{raw[a]:08X}" if a in raw else "—","READ" if a in raw else "NOT READ"))
        self.replace_text(self.regtext,"Выберите регистр для просмотра полей и возможных функций.")
        self.update_diff();self.sync()
    def select_reg(self,event=None):
        sel=self.regs.selection()
        if not sel:return
        a=int(sel[0],16)
        self.replace_text(self.regtext,mio.reg_text(a,self.data[a]) if a in self.data else "Регистр не прочитан.")
    def update_diff(self):
        self.diff.delete(*self.diff.get_children())
        if not self.baseline or not self.snap:
            self.diffmeta.set("Нет базы / текущего снимка");self.replace_text(self.difftext,"");return
        a=mio.raw_values(self.baseline);b=mio.raw_values(self.snap)
        both=set(a)&set(b);changed=sum(a[k]!=b[k] for k in both)
        self.diffmeta.set(f"База: {self.baseline['source']} | {self.baseline['captured_at']} | Изменено {changed}/{len(both)} общих")
        for k in mio.ADDRESSES:
            if k not in a and k not in b:continue
            same=k in both and a[k]==b[k]
            if same and not self.show_equal.get():continue
            self.diff.insert("","end",values=(f"0x{k:08X}",mio.NAMES[k],f"0x{a[k]:08X}" if k in a else "—",f"0x{b[k]:08X}" if k in b else "—",f"0x{a[k]^b[k]:08X}" if k in both else "N/A"),tags=("" if same else "warn",))
        self.replace_text(self.difftext,mio.comparison_report(self.baseline,self.snap))
    def pin(self):
        if self.snap:
            self.auto.set(False);self.baseline=self.snap;self.update_diff()
    def auto_base(self):
        if self.auto.get():
            self.baseline=self.app.experiment.mio_previous or self.app.experiment.mio_last
            self.update_diff()
    def open_file(self,base=False):
        p=filedialog.askopenfilename(parent=self.win,initialdir=str(self.app.experiment.snapshots),filetypes=[("JSON / text","*.json *.txt *.log")])
        if not p:return
        try:
            s=mio.load_snapshot(p) if Path(p).suffix.lower()==".json" else mio.parse_text(Path(p).read_text(encoding="utf-8-sig"))
            if base:self.baseline=s;self.auto.set(False);self.update_diff()
            else:self.show(s)
        except (ValueError,OSError) as e:messagebox.showerror("MIO / EMIO Inspector",str(e),parent=self.win)
    def save(self,ext):
        if not self.snap:return
        try:
            p=unique_text(self.app.experiment.snapshots if ext=="json" else self.app.experiment.reports,"mio-copy","."+ext,json_text(self.snap) if ext=="json" else mio.report(self.snap))
            self.status.set("Копия: "+p.name)
        except OSError as e:messagebox.showerror("MIO / EMIO Inspector",str(e),parent=self.win)
    def close(self):
        if self.app.busy=="mio_capture":return
        self.win.destroy()
