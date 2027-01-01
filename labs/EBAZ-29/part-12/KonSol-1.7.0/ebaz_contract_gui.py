"""KonSol hardware contract workspace: inspect local evidence, never commands to target."""
from pathlib import Path
from collections import Counter
import tkinter as tk
import ebaz_paths as paths
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
import ebaz_contract as contract

LABELS={"clock":"Clock","reset":"Reset","mio":"MIO / EMIO","axi":"AXI Map","dt":"Device Tree","driver":"Driver"}
class ContractWindow:
    def __init__(self, app):
        self.app=app
        self.win=tk.Toplevel(app.root)
        self.win.title("KonSol v1.7.0 | Hardware Contract Inspector")
        self.win.geometry("1120x780");self.win.minsize(950,610)
        self.inputs={};self.design=contract.reference();self.result=None;self.base=None
        self.context="No inputs selected"
        head=ttk.Frame(self.win,padding=12);head.pack(fill="x")
        ttk.Label(head,text="Hardware Contract Inspector",font=("Segoe UI",18,"bold")).pack(anchor="w")
        ttk.Label(head,text="Только локальный анализ • MATCH = согласованность данных, не аппаратный PASS").pack(anchor="w")
        buttons=ttk.Frame(head);buttons.pack(fill="x",pady=6)
        for title,fn in (("Снимки эксперимента",self.current),("Исторический пример",self.demo),
                         ("Проект JSON / HWH / XSA",self.choose_design),("ETH125 эталон",self.reference),
                         ("Сохранить контракт",self.save)):
            ttk.Button(buttons,text=title,command=fn).pack(side="left",padx=(0,4))
        self.design_text=tk.StringVar();ttk.Label(head,textvariable=self.design_text,wraplength=1030).pack(anchor="w")
        self.summary=tk.StringVar();ttk.Label(head,textvariable=self.summary,foreground="#17669a",wraplength=1030).pack(anchor="w")
        self.tabs=tabs=ttk.Notebook(self.win);tabs.pack(fill="both",expand=True,padx=12,pady=(0,12))
        inputs=ttk.Frame(tabs,padding=8);tabs.add(inputs,text="Источники")
        self.input_labels={}
        for k in contract.LOADERS:
            r=ttk.Frame(inputs);r.pack(fill="x",pady=4)
            ttk.Label(r,text=LABELS[k],width=15).pack(side="left")
            v=tk.StringVar();self.input_labels[k]=v;ttk.Label(r,textvariable=v,wraplength=650).pack(side="left",fill="x",expand=True)
            ttk.Button(r,text="JSON…",command=lambda k=k:self.choose_input(k)).pack(side="left",padx=3)
            ttk.Button(r,text="Сбросить",command=lambda k=k:self.clear_input(k)).pack(side="left")
        ttk.Label(inputs,text="Снимки неатомарны. Ручной выбор допускает разные сеансы: время и источник видны выше. Для аппаратного опыта используйте шесть свежих Linux-снимков без перепрошивки/перезагрузки.",wraplength=900).pack(anchor="w",pady=12)
        p=ttk.Frame(tabs,padding=6);tabs.add(p,text="Проверки")
        r=ttk.Frame(p);r.pack(fill="x")
        self.filter=tk.StringVar(value="ALL")
        ttk.Label(r,text="Статус:").pack(side="left")
        ttk.Combobox(r,textvariable=self.filter,values=("ALL","MATCH","DIFFERENCE","REVIEW","UNKNOWN","INFO"),state="readonly",width=16).pack(side="left",padx=6)
        self.filter.trace_add("write",lambda *_:self.fill())
        frame=ttk.Frame(p);frame.pack(fill="both",expand=True,pady=6)
        self.tree=ttk.Treeview(frame,columns=("status","group","id","observed"),show="headings")
        for k,title,w in (("status","Статус",105),("group","Раздел",155),("id","Проверка",200),("observed","Наблюдение",530)):
            self.tree.heading(k,text=title);self.tree.column(k,width=w,stretch=k=="observed")
        y=ttk.Scrollbar(frame,command=self.tree.yview);self.tree.configure(yscrollcommand=y.set);y.pack(side="right",fill="y");self.tree.pack(fill="both",expand=True)
        for k,color in (("MATCH","#157a6e"),("DIFFERENCE","#b3261e"),("REVIEW","#9b5700"),("UNKNOWN","#687787"),("INFO","#152d45")):self.tree.tag_configure(k,foreground=color)
        self.tree.bind("<<TreeviewSelect>>",self.detail)
        self.detailbox=ScrolledText(p,height=8,wrap="word",state="disabled");self.detailbox.pack(fill="x")
        p=ttk.Frame(tabs,padding=6);tabs.add(p,text="Сравнение")
        r=ttk.Frame(p);r.pack(fill="x")
        ttk.Button(r,text="Текущий → база",command=self.set_base).pack(side="left")
        ttk.Button(r,text="Открыть базовый контракт",command=self.open_base).pack(side="left",padx=6)
        self.compare=ScrolledText(p,wrap="word",state="disabled");self.compare.pack(fill="both",expand=True,pady=6)
        self.update();tabs.select(1)
    def display(self,w,s):
        w.configure(state="normal");w.delete("1.0","end");w.insert("1.0",s);w.configure(state="disabled")
    def error(self,e):messagebox.showerror("Hardware Contract",str(e),parent=self.win)
    def update(self):
        self.result=contract.evaluate(self.inputs,self.design,self.context)
        self.design_text.set("Проект: "+self.design["name"]+" • "+self.design["provenance"])
        counts=Counter(r["status"] for r in self.result["rows"])
        self.summary.set(self.context+"\n"+f"Источники {len(self.inputs)}/6 | "+" | ".join(f"{k}: {counts[k]}" for k in ("MATCH","DIFFERENCE","REVIEW","UNKNOWN","INFO"))+" | идентичность PL не доказана")
        for k,v in self.input_labels.items():
            s=self.inputs.get(k);v.set(f"{s['source']} | {s['captured_at']}" if s else "Нет снимка")
        self.fill();self.update_compare()
    def fill(self):
        if self.result is None:return
        self.tree.delete(*self.tree.get_children())
        for x in self.result["rows"]:
            if self.filter.get() not in ("ALL",x["status"]):continue
            self.tree.insert("", "end",iid=x["id"],values=(x["status"],x["group"],x["id"],x["observed"]),tags=(x["status"],))
        self.display(self.detailbox,"Выберите проверку для пояснения.")
    def detail(self,event=None):
        sel=self.tree.selection()
        if not sel:return
        x=next(x for x in self.result["rows"] if x["id"]==sel[0])
        self.display(self.detailbox,f"{x['status']} | {x['id']}\nНаблюдение: {x['observed']}\nОжидание: {x['expected']}\n{x['note']}")
    def current(self):
        e=self.app.experiment
        # Only read saved, hash-verified entries from this experiment. No automatic acquisition.
        try:
            self.inputs=contract.experiment_inputs(e)
            self.context="Current experiment "+e.id+"; latest Linux captures after managed state changes; same boot not established"
            self.update()
        except Exception as ex:self.error(ex)
    def demo(self):
        try:
            p=contract.HERE/"samples"/"contract-history"
            self.inputs={k:contract.LOADERS[k](p/(k+".json")) for k in contract.LOADERS if (p/(k+".json")).exists()}
            self.context="Historical public evidence, different sessions/dates; NOT a live board contract"
            self.update()
        except Exception as ex:self.error(ex)
    def choose_input(self,k):
        p=filedialog.askopenfilename(parent=self.win,initialdir=paths.folder('projects'),filetypes=[("JSON","*.json")])
        if not p:return
        paths.remember(p)
        try:
            self.inputs[k]=contract.LOADERS[k](p);self.context="Manually selected snapshots; may be different sessions";self.update()
        except Exception as ex:self.error(ex)
    def clear_input(self,k):
        self.inputs.pop(k,None);self.context="Selected snapshots; identity and boot continuity not established";self.update()
    def choose_design(self):
        p=filedialog.askopenfilename(parent=self.win,initialdir=paths.folder('projects'),filetypes=[("Design reference","*.json *.hwh *.xsa"),("All files","*")])
        if not p:return
        paths.remember(p)
        try:self.design=contract.read_design(p);self.update()
        except Exception as ex:self.error(ex)
    def reference(self):self.design=contract.reference();self.update()
    def set_base(self):self.base=self.result;self.update_compare()
    def open_base(self):
        p=filedialog.askopenfilename(parent=self.win,initialdir=str(self.app.experiment.path.parent),filetypes=[("Contract JSON","hardware-contract-*.json"),("JSON","*.json")])
        if not p:return
        paths.remember(p)
        try:self.base=contract.verify(contract.read_json(p));self.update_compare();self.tabs.select(2)
        except Exception as ex:self.error(ex)
    def update_compare(self):
        if self.base is not None and (not self.inputs or not self.base.get("inputs")):
            hint = ("Текущие источники не выбраны. Нажмите «Снимки эксперимента»."
                    if not self.inputs else "Пустая база. Откройте заполненный базовый контракт.")
            self.display(self.compare, "Сравнение приостановлено. " + hint)
            return
        self.display(self.compare,self.base["context"]+"\n"+contract.comparison(self.base,self.result) if self.base else "Сначала выберите базовый контракт или нажмите «Текущий → база».")
    def save(self):
        try:
            e=self.app.experiment
            p,q=e.save_contract(self.result)
            messagebox.showinfo("Контракт сохранён",f"{p.name}\n{q.name}\nПапка эксперимента → reports. Содержит исходные снимки; перед публикацией проверьте конфиденциальность.",parent=self.win)
        except Exception as ex:self.error(ex)
