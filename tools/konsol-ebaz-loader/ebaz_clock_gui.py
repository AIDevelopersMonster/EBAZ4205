"""Clock Inspector window; serial I/O belongs exclusively to the original Session."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText

from ebaz_clock import (HERE, clocks, register_details, reference_hz, parse_text,
                        load_snapshot, compare, report)


class ClockWindow:
    def __init__(self, app):
        self.app=app
        self.win=tk.Toplevel(app.root)
        self.win.title("KonSol v0.4.0 | Clock Inspector")
        self.win.geometry("1160x760")
        self.win.minsize(820,580)
        self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.snap=None
        self.baseline=None
        self.regs={}
        self.hz=tk.StringVar(value="100000000/3")
        self.status=tk.StringVar(value="Откройте эталонный снимок или прочитайте плату.")
        self.meta=tk.StringVar(value="Нет снимка")
        header=ttk.Frame(self.win,padding=(14,12))
        header.pack(fill="x")
        ttk.Label(header,text="Clock Inspector",font=("Segoe UI",19,"bold")).pack(anchor="w")
        ttk.Label(header,text="Zynq-7000 SLCR  •  только чтение  •  расчётные, а не измеренные частоты").pack(anchor="w")
        controls=ttk.Frame(header)
        controls.pack(fill="x",pady=(10,4))
        ttk.Label(controls,text="PS_CLK (Гц)").pack(side="left")
        self.entry=ttk.Entry(controls,textvariable=self.hz,width=15)
        self.entry.pack(side="left",padx=5)
        self.read_btn=ttk.Button(controls,text="Прочитать плату",style="Primary.TButton",command=self.capture)
        self.read_btn.pack(side="left",padx=4)
        self.ref_btn=ttk.Button(controls,text="Эталон 24.12.2026",command=self.reference)
        self.ref_btn.pack(side="left",padx=4)
        self.open_btn=ttk.Button(controls,text="Открыть снимок / дамп",command=self.open_file)
        self.open_btn.pack(side="left",padx=4)
        savebar=ttk.Frame(header);savebar.pack(fill="x",pady=(0,4))
        self.recalc_btn=ttk.Button(savebar,text="Пересчитать PS_CLK",command=self.recalc)
        self.recalc_btn.pack(side="left",padx=4)
        self.save_btn=ttk.Button(savebar,text="Сохранить JSON",command=self.save)
        self.save_btn.pack(side="left",padx=4)
        self.report_btn=ttk.Button(savebar,text="Отчёт TXT",command=self.export_report)
        self.report_btn.pack(side="left",padx=4)
        ttk.Label(header,textvariable=self.meta,wraplength=1050).pack(anchor="w",pady=(4,0))
        self.status_label=ttk.Label(header,textvariable=self.status,wraplength=1050,foreground="#17669a")
        self.status_label.pack(anchor="w",pady=(2,0))
        self.tabs=ttk.Notebook(self.win)
        self.tabs.pack(fill="both",expand=True,padx=14,pady=(0,12))
        freq=ttk.Frame(self.tabs,padding=8)
        regs=ttk.Frame(self.tabs,padding=8)
        diff=ttk.Frame(self.tabs,padding=8)
        self.tabs.add(freq,text="Частоты / gates")
        self.tabs.add(regs,text="44 регистра / битовые поля")
        self.tabs.add(diff,text="Сравнение")
        self.freq=self.tree(freq,("node","mhz","state","src","note"),("Узел","МГц (ном.)","Состояние","Источник / делители","Примечание"),(145,100,135,190,430))
        ttk.Label(freq,text="OFF / STOPPED: только настройка генератора. EXTERNAL: численная частота не выводится.").pack(anchor="w",pady=4)
        self.regtree=self.tree(regs,("address","reg","value","check"),("Адрес","Регистр","Значение","Поля / reserved"),(140,235,125,300),height=13)
        self.regtree.bind("<<TreeviewSelect>>",self.select_reg)
        self.details=ScrolledText(regs,height=10,wrap="word",font=("Consolas",10),state="disabled")
        self.details.pack(fill="both",expand=True,pady=(7,0))
        comparebar=ttk.Frame(diff);comparebar.pack(fill="x",pady=(0,8))
        self.baseline_btn=ttk.Button(comparebar,text="Выбрать базовый JSON",command=self.load_baseline)
        self.baseline_btn.pack(side="left")
        self.pin_btn=ttk.Button(comparebar,text="Текущий снимок → база",command=self.pin)
        self.pin_btn.pack(side="left",padx=6)
        self.diff_caption=tk.StringVar(value="База не выбрана")
        ttk.Label(diff,textvariable=self.diff_caption,wraplength=1050).pack(anchor="w",pady=(0,6))
        self.diff_tree=self.tree(diff,("address","reg","before","after","xor"),("Адрес","Регистр","База","Текущий","XOR"),(145,245,140,140,140),height=11)
        self.diff_detail=ScrolledText(diff,height=10,wrap="word",font=("Consolas",10),state="disabled")
        self.diff_detail.pack(fill="both",expand=True,pady=(7,0))
        self.sync()

    def tree(self,parent,columns,labels,widths,height=18):
        frame=ttk.Frame(parent);frame.pack(fill="both",expand=True)
        tree=ttk.Treeview(frame,columns=columns,show="headings",height=height,selectmode="browse")
        sy=ttk.Scrollbar(frame,orient="vertical",command=tree.yview)
        sx=ttk.Scrollbar(frame,orient="horizontal",command=tree.xview)
        tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        tree.grid(row=0,column=0,sticky="nsew");sy.grid(row=0,column=1,sticky="ns");sx.grid(row=1,column=0,sticky="ew")
        frame.grid_rowconfigure(0,weight=1);frame.grid_columnconfigure(0,weight=1)
        for name,label,width in zip(columns,labels,widths):
            tree.heading(name,text=label);tree.column(name,width=width,minwidth=70,stretch=True)
        tree.tag_configure("ok",foreground="#157a6e")
        tree.tag_configure("off",foreground="#687888")
        tree.tag_configure("warn",foreground="#a55d00")
        return tree

    @staticmethod
    def replace_text(widget,text):
        widget.configure(state="normal");widget.delete("1.0","end");widget.insert("1.0",text);widget.configure(state="disabled")

    def sync(self):
        idle=self.app.busy is None
        ready=idle and self.app.connected and self.app.mode in ("uboot","linux-root")
        self.read_btn.configure(state="normal" if ready else "disabled")
        for btn in (self.ref_btn,self.open_btn,self.baseline_btn):
            btn.configure(state="normal" if idle else "disabled")
        self.entry.configure(state="normal" if idle else "disabled")
        for btn in (self.save_btn,self.report_btn,self.pin_btn,self.recalc_btn):
            btn.configure(state="normal" if idle and self.snap is not None else "disabled")

    def capture(self):
        try:
            hz=reference_hz(self.hz.get())
            if self.app.busy or not self.app.connected or self.app.mode not in ("uboot","linux-root"):
                raise ValueError("Дождитесь знакомого приглашения U-Boot или Linux root")
            if not messagebox.askyesno("Clock Inspector","Плата на подтверждённом приглашении, ввод завершён?\nПрочитать 44 документированных регистра SLCR без записи?",parent=self.win):
                return
            self.status.set("Чтение SLCR…")
            self.app.action("clock_capture",self.app.mode,hz)
        except ValueError as e:messagebox.showerror("Clock Inspector",str(e),parent=self.win)

    def recalc(self):
        if self.snap:
            try:
                self.show_snapshot({**self.snap,"ps_clk_hz":reference_hz(self.hz.get())})
            except ValueError as e:messagebox.showerror("Clock Inspector",str(e),parent=self.win)

    def reference(self):
        try:self.show_snapshot(load_snapshot(HERE/"clock_reference.json"))
        except (OSError,ValueError) as e:messagebox.showerror("Clock Inspector",str(e),parent=self.win)

    def open_file(self):
        path=filedialog.askopenfilename(parent=self.win,filetypes=[("JSON / текст","*.json *.txt *.log *.md"),("Все файлы","*.*")])
        if not path:return
        try:
            p=Path(path)
            s=load_snapshot(p) if p.suffix.lower()==".json" else parse_text(p.read_text(encoding="utf-8-sig"),reference_hz(self.hz.get()))
            self.show_snapshot(s)
        except (OSError,ValueError) as e:messagebox.showerror("Clock Inspector",str(e),parent=self.win)

    def show_snapshot(self,snap):
        # Build validated data before replacing the earlier complete snapshot.
        regs=register_details(snap); rows=clocks(snap)
        self.snap=snap;self.hz.set(repr(snap["ps_clk_hz"]) if isinstance(snap["ps_clk_hz"],(float,int)) else str(snap["ps_clk_hz"]))
        self.meta.set(f'{snap["source"]} · {snap["captured_at"]} · PS_CLK = {reference_hz(snap["ps_clk_hz"])/1e6:.6f} MHz (номинал)')
        self.status.set(f"44/44 регистров  |  {sum(bool(r['warnings']) for r in regs)} с замечаниями reserved  |  частоты не измерялись")
        self.freq.delete(*self.freq.get_children())
        for c in rows:
            tag="ok" if c.state in ("LOCKED","ON","CONTINUOUS") else "off" if c.state in ("OFF","STOPPED") else "warn"
            self.freq.insert("","end",values=(c.name,"—" if c.mhz is None else f"{c.mhz:.3f}",c.state,c.source,c.note),tags=(tag,))
        self.regtree.delete(*self.regtree.get_children())
        self.regs={r["address"]:r for r in regs}
        for r in regs:
            self.regtree.insert("","end",iid=r["address"],values=(r["address"],r["name"],f'0x{r["value"]:08X}',"CHECK" if r["warnings"] else "OK"),tags=("warn" if r["warnings"] else "ok",))
        self.regtree.selection_set(regs[0]["address"]);self.select_reg()
        self.update_diff();self.sync()

    def select_reg(self,_event=None):
        selected=self.regtree.selection()
        if not selected:return
        r=self.regs[selected[0]]
        lines=[f'{r["name"]} @ {r["address"]} = 0x{r["value"]:08X}',r["url"],""]
        for f in r["fields"]:
            b=f'{f["hi"]}:{f["lo"]}' if f["hi"]!=f["lo"] else str(f["hi"])
            lines.append(f'{f["name"]}[{b}] = {f["value"]} (0x{f["value"]:X})')
        lines.append(f'Other reserved mask {r["reserved_mask"]}; result 0x{r["reserved_value"]:08X}')
        lines.extend(r["warnings"])
        self.replace_text(self.details,"\n".join(lines))

    def load_baseline(self):
        p=filedialog.askopenfilename(parent=self.win,filetypes=[("JSON","*.json")])
        if p:
            try:self.baseline=load_snapshot(p);self.update_diff()
            except (OSError,ValueError) as e:messagebox.showerror("Clock Inspector",str(e),parent=self.win)

    def pin(self):
        self.baseline=self.snap
        self.update_diff()
        self.tabs.select(2)

    def update_diff(self):
        self.diff_tree.delete(*self.diff_tree.get_children())
        if self.baseline is None or self.snap is None:
            self.diff_caption.set("Выберите базу и текущий снимок")
            self.replace_text(self.diff_detail,"")
            return
        changed=compare(self.baseline,self.snap)
        self.diff_caption.set(f'База: {self.baseline["source"]} · {self.baseline["captured_at"]} | Изменено {len(changed)}/44')
        for name,a,b,c in changed:self.diff_tree.insert("","end",values=(a,name,f"0x{b:08X}",f"0x{c:08X}",f"0x{b^c:08X}"))
        old={c.name:c for c in clocks(self.baseline)}
        lines=[]
        if reference_hz(self.baseline["ps_clk_hz"])!=reference_hz(self.snap["ps_clk_hz"]):
            lines.append("Внимание: номинальный PS_CLK отличается, сравнение частот не изолирует изменение регистров.\n")
        for c in clocks(self.snap):
            prev=old[c.name]
            if (prev.mhz,prev.state,prev.source)!=(c.mhz,c.state,c.source):
                f=lambda v:"—" if v is None else f"{v:.3f} MHz"
                lines.append(f"{c.name}: {f(prev.mhz)} / {prev.state} / {prev.source} → {f(c.mhz)} / {c.state} / {c.source}")
        self.replace_text(self.diff_detail,"\n".join(lines) or "Расчётные частоты, источники и состояния совпадают.")

    def save(self):
        self.save_to("json",json.dumps(self.snap,indent=2,ensure_ascii=False)+"\n")

    def export_report(self):
        value=report(self.snap)
        if self.baseline is not None:
            value+="\nCOMPARISON BASE: "+self.baseline["source"]+" | "+self.baseline["captured_at"]+"\n"
            value+="\n".join(f"{a} {name}: 0x{b:08X} → 0x{c:08X}" for name,a,b,c in compare(self.baseline,self.snap))
            value+="\n"+self.diff_detail.get("1.0","end")
        self.save_to("txt",value)

    def save_to(self,ext,value):
        p=filedialog.asksaveasfilename(parent=self.win,defaultextension="."+ext,initialfile="clock-snapshot."+ext,filetypes=[(ext.upper(),"*."+ext)])
        if p:
            try:Path(p).write_text(value,encoding="utf-8")
            except OSError as e:messagebox.showerror("Clock Inspector",str(e),parent=self.win)

    def close(self):
        if self.app.busy=="clock_capture":
            messagebox.showinfo("Clock Inspector","Дождитесь окончания чтения.",parent=self.win)
            return
        self.win.destroy()
