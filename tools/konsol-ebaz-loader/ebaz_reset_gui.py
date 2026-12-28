"""Reset Inspector: shares the original UART Session and experiment archive."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
from pathlib import Path
import ebaz_reset as reset
from ebaz_clock_gui import ClockWindow
from ebaz_experiment import unique_text, json_text

class ResetWindow:
    tree=ClockWindow.tree
    replace_text=staticmethod(ClockWindow.replace_text)
    def __init__(self,app):
        self.app=app
        self.win=tk.Toplevel(app.root)
        self.win.title("KonSol v0.8.1 | Reset Inspector")
        self.win.geometry("1150x780");self.win.minsize(850,600)
        self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.snap=None;self.baseline=None
        self.auto=tk.BooleanVar(value=True)
        self.show_equal=tk.BooleanVar(value=True)
        self.status=tk.StringVar(value="Нет снимка. Подключите плату или откройте JSON.")
        self.meta=tk.StringVar()
        h=ttk.Frame(self.win,padding=12);h.pack(fill="x")
        ttk.Label(h,text="Reset Inspector",font=("Segoe UI",19,"bold")).pack(anchor="w")
        ttk.Label(h,text="Zynq-7000 SLCR / UG585 v1.15 • только чтение • 20 регистров").pack(anchor="w")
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
        overview,regs,diff=[ttk.Frame(tabs,padding=8) for _ in range(3)]
        tabs.add(overview,text="Домены / причины сброса")
        tabs.add(regs,text="20 регистров / поля")
        tabs.add(diff,text="Сравнение")
        self.overview=self.tree(overview,("reg","field","bits","value","state"),("Регистр","Поле","Биты","Значение","Интерпретация"),(170,210,75,80,360))
        ttk.Label(overview,text="RELEASED ≠ устройство работает. REBOOT_STATUS — изменяемые программой флаги.",wraplength=1050).pack(anchor="w")
        self.regs=self.tree(regs,("addr","name","value","por","warning"),("Адрес","Регистр","Значение","POR (UG585)","Reserved"),(130,205,110,110,250),height=12)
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
        if app.experiment.reset_last is not None:
            self.baseline=app.experiment.reset_previous or app.experiment.reset_last
            self.show(app.experiment.reset_last)
        self.sync()
    def sync(self):
        idle=self.app.busy is None
        self.read_btn.configure(state="normal" if idle and self.app.connected and self.app.mode in ("uboot","linux-root") else "disabled")
        for b in self.buttons:b.configure(state="normal" if idle else "disabled")
        for b in (self.save_btn,self.report_btn,self.pin_btn):b.configure(state="normal" if idle and self.snap else "disabled")
    def capture(self):
        if self.app.busy or not self.app.connected or self.app.mode not in ("uboot","linux-root"):return
        if messagebox.askyesno("Reset Inspector","Подтверждено приглашение? Только чтение 20 регистров, без сбросов.",parent=self.win):
            self.status.set("Чтение…");self.app.action("reset_capture",self.app.mode)
    def live_snapshot(self,snap):
        prior=self.app.experiment.reset_last
        try:
            path,_=self.app.experiment.capture_reset(snap);notice="Автосохранено: "+path.name
        except (OSError,ValueError) as exc:
            self.app.storage_error(exc);notice="Ошибка автосохранения; сохраните копию."
        if self.auto.get():self.baseline=prior or snap
        self.show(snap);self.status.set(self.status.get()+" | "+notice)
    def show(self,snap):
        data=reset.details(snap);self.snap=snap;self.data=data
        self.meta.set(snap["source"]+" | "+snap["captured_at"])
        self.status.set(f"{len(data)}/20 регистров | "+str(sum(bool(r["warnings"]) for r in data))+" с замечаниями reserved")
        for w in (self.overview,self.regs):w.delete(*w.get_children())
        for r in data:
            self.regs.insert("","end",iid=r["address"],values=(r["address"],r["name"],f'0x{r["value"]:08X}',r["reset"] or "strap", "; ".join(r["warnings"]) or "—"))
            for f in r["fields"]:
                tag="warn" if f["kind"] in ("reset","clock_stop","pulse") and f["value"] else ""
                self.overview.insert("","end",values=(r["name"],f["name"],f'{f["hi"]}:{f["lo"]}',f["value"],f["state"]),tags=(tag,))
        self.replace_text(self.regtext,"Выберите регистр для просмотра битовых полей.")
        self.update_diff();self.sync()
    def select_reg(self,event=None):
        selection=self.regs.selection()
        if not selection:return
        r=next(x for x in self.data if x["address"]==selection[0])
        lines=[r["name"],r["source"]]
        for f in r["fields"]+r["reserved"]:
            lines.append(f'{f["name"]}[{f["hi"]}:{f["lo"]}] = {f["value"]} | POR={f["reset"]} | {f.get("state","reserved; не трактовать")}')
        self.replace_text(self.regtext,"\n".join(lines+ r["warnings"]))
    def update_diff(self):
        self.diff.delete(*self.diff.get_children())
        if not self.baseline or not self.snap:
            self.diffmeta.set("Нет базы / текущего снимка");self.replace_text(self.difftext,"");return
        a=reset.raw_values(self.baseline);b=reset.raw_values(self.snap)
        self.diffmeta.set("База: "+self.baseline["source"]+" | "+self.baseline["captured_at"])
        for r in reset.REGISTERS:
            k=int(r["address"],16)
            if a[k]!=b[k] or self.show_equal.get():
                self.diff.insert("","end",values=(r["address"],r["name"],f"0x{a[k]:08X}",f"0x{b[k]:08X}",f"0x{a[k]^b[k]:08X}"),tags=("warn" if a[k]!=b[k] else "",))
        self.replace_text(self.difftext,reset.comparison_report(self.baseline,self.snap))
    def pin(self):
        if self.snap:
            self.auto.set(False);self.baseline=self.snap;self.update_diff()
    def auto_base(self):
        if self.auto.get():
            self.baseline=self.app.experiment.reset_previous or self.app.experiment.reset_last
            self.update_diff()
    def open_file(self,base=False):
        p=filedialog.askopenfilename(parent=self.win,initialdir=str(self.app.experiment.snapshots),filetypes=[("JSON / text","*.json *.txt *.log")])
        if not p:return
        try:
            s=reset.load_snapshot(p) if Path(p).suffix.lower()==".json" else reset.parse_text(Path(p).read_text(encoding="utf-8-sig"))
            if base:self.baseline=s;self.auto.set(False);self.update_diff()
            else:self.show(s)
        except (ValueError,OSError) as e:messagebox.showerror("Reset Inspector",str(e),parent=self.win)
    def save(self,ext):
        if not self.snap:return
        try:
            p=unique_text(self.app.experiment.snapshots if ext=="json" else self.app.experiment.reports,"reset-copy","."+ext,json_text(self.snap) if ext=="json" else reset.report(self.snap))
            self.status.set("Копия: "+p.name)
        except OSError as e:messagebox.showerror("Reset Inspector",str(e),parent=self.win)
    def close(self):
        if self.app.busy=="reset_capture":return
        self.win.destroy()
