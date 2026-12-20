"""Tk desktop front end for KonSol EBAZ Loader v0.2.3."""
from pathlib import Path
from queue import Empty
import binascii
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
import time

from ebaz_loader import inspect_bit, MAX_FILE
from ebaz_session import Session, read_image

BG="#eef2f6"
INK="#152d45"
MUTED="#52677b"
BLUE="#17669a"
PANEL="#ffffff"
DARK="#112338"

class App:
    def __init__(self, root):
        self.root=root
        self.session=Session()
        self.auto_boot=tk.BooleanVar(value=True)
        self.session.auto_break.set()
        self.connected=False
        self.mode="unknown"
        self.mode_label=tk.StringVar(value="Режим: неизвестен")
        self.busy=None
        self.path=None
        self.valid_bit=False
        self.log=[]
        self.history=[]
        self.histpos=0
        self.port=tk.StringVar()
        self.state=tk.StringVar(value="COM отключён")
        self.file=tk.StringVar(value="Файл не выбран")
        self.meta=tk.StringVar(value="Выберите .bit или контрольный .bin")
        self.progress=tk.DoubleVar(value=0)
        self.progress_text=tk.StringVar(value="Ожидание")
        self.cmd=tk.StringVar()
        root.title("KonSol EBAZ Loader v0.2.3")
        root.geometry("1160x740")
        root.minsize(910,600)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.build()
        self.refresh()
        self.sync()
        root.after(40,self.poll)

    def build(self):
        r=self.root
        style=ttk.Style(r)
        style.theme_use("clam")
        style.configure(".",font=("Segoe UI",10),foreground=INK,background=BG)
        style.configure("TButton",padding=(10,7),background="#e2eaf1")
        style.map("TButton",background=[("active","#cbddeb"),("disabled","#eef2f6")])
        style.configure("Primary.TButton",background=BLUE,foreground="white",padding=(12,9))
        style.map("Primary.TButton",background=[("active","#145783"),("disabled","#d7e2eb")],foreground=[("disabled","#7b8b98")])
        style.configure("TProgressbar",background="#168b82",troughcolor="#e2eaf1")
        style.configure("Panel.TFrame",background=PANEL)
        style.configure("Panel.TLabel",background=PANEL)
        style.configure("PanelMuted.TLabel",background=PANEL,foreground=MUTED)
        header=tk.Frame(r,bg=DARK,padx=22,pady=16)
        header.pack(fill="x")
        tk.Label(header,text="KonSol EBAZ Loader",font=("Segoe UI",23,"bold"),bg=DARK,fg="white").pack(side="left")
        tk.Label(header,text="v0.2.3  /  XC7Z010",font=("Segoe UI",11),bg=DARK,fg="#adc9df",padx=16).pack(side="left")
        tk.Label(header,textvariable=self.state,font=("Segoe UI",10,"bold"),bg=DARK,fg="#8de0d0",wraplength=550,justify="right").pack(side="right")
        bar=ttk.Frame(r,padding=(18,12))
        bar.pack(fill="x")
        ttk.Label(bar,text="COM-порт").pack(side="left",padx=(0,8))
        self.ports=ttk.Combobox(bar,textvariable=self.port,width=12,state="readonly")
        self.ports.pack(side="left")
        self.ports.bind("<<ComboboxSelected>>",lambda _event:self.sync())
        self.refresh_btn=ttk.Button(bar,text="Обновить",command=self.refresh)
        self.refresh_btn.pack(side="left",padx=6)
        self.connect_btn=ttk.Button(bar,text="Подключить",command=self.connect,style="Primary.TButton")
        self.connect_btn.pack(side="left",padx=3)
        self.disconnect_btn=ttk.Button(bar,text="Отключить",command=lambda:self.action("disconnect"))
        self.disconnect_btn.pack(side="left")
        ttk.Label(bar,text="115200 · 8N1",foreground=MUTED).pack(side="left",padx=6)
        self.probe_btn=ttk.Button(bar,text="Проверить U-Boot",command=lambda:self.operation("probe"))
        self.probe_btn.pack(side="right")
        self.reboot_btn=ttk.Button(bar,text="Перезапуск",command=self.restart)
        self.reboot_btn.pack(side="right",padx=(0,6))
        pane=ttk.Panedwindow(r,orient="horizontal")
        pane.pack(fill="both",expand=True,padx=18,pady=(0,10))
        left=ttk.Frame(pane,style="Panel.TFrame",padding=16,width=335)
        right=ttk.Frame(pane,style="Panel.TFrame",padding=12)
        pane.add(left,weight=0)
        pane.add(right,weight=1)
        ttk.Label(left,text="Образ FPGA / DDR",style="Panel.TLabel",font=("Segoe UI",15,"bold")).pack(anchor="w")
        self.choose_btn=ttk.Button(left,text="Выбрать файл…",command=self.choose)
        self.choose_btn.pack(fill="x",pady=(14,4))
        self.test_btn=ttk.Button(left,text="Контрольный файл · 4 КБ",command=lambda:self.select_file(Path(__file__).with_name("ddr-test.bin")))
        self.test_btn.pack(fill="x",pady=(0,12))
        ttk.Label(left,textvariable=self.file,style="Panel.TLabel",wraplength=280,justify="left",font=("Segoe UI",10,"bold")).pack(anchor="w",fill="x")
        ttk.Label(left,textvariable=self.meta,style="PanelMuted.TLabel",wraplength=280,justify="left").pack(anchor="w",pady=(5,12))
        ttk.Separator(left).pack(fill="x",pady=8)
        ttk.Label(left,text="DDR: 0x00100000   |   до 3 МиБ",style="Panel.TLabel",font=("Consolas",10)).pack(anchor="w",pady=(0,12))
        self.upload_btn=ttk.Button(left,text="Загрузить в DDR",command=lambda:self.operation("upload"),style="Primary.TButton")
        self.upload_btn.pack(fill="x",pady=4)
        self.verify_btn=ttk.Button(left,text="Проверить CRC32 в DDR",command=lambda:self.operation("verify"))
        self.verify_btn.pack(fill="x",pady=4)
        self.program_btn=ttk.Button(left,text="Программировать FPGA",command=lambda:self.operation("program"))
        self.program_btn.pack(fill="x",pady=4)
        ttk.Progressbar(left,variable=self.progress,maximum=100).pack(fill="x",pady=(18,5))
        ttk.Label(left,textvariable=self.progress_text,style="PanelMuted.TLabel",wraplength=280,justify="left").pack(anchor="w")
        self.cancel_btn=ttk.Button(left,text="Остановить передачу",command=self.cancel)
        self.cancel_btn.pack(fill="x",pady=(10,4))
        ttk.Label(left,text="Автоматические операции не записывают NAND.",style="PanelMuted.TLabel",wraplength=280).pack(side="bottom",anchor="w",pady=(14,0))
        tools=ttk.Frame(right,style="Panel.TFrame")
        tools.pack(fill="x",pady=(0,8))
        ttk.Label(tools,text="UART / U-Boot",style="Panel.TLabel",font=("Segoe UI",13,"bold")).pack(side="left")
        ttk.Button(tools,text="Сохранить журнал",command=self.save).pack(side="right",padx=(6,0))
        ttk.Button(tools,text="Очистить",command=self.clear).pack(side="right")
        ttk.Label(right,textvariable=self.mode_label,style="PanelMuted.TLabel").pack(anchor="w",pady=(0,5))
        self.term=ScrolledText(right,wrap="char",bg="#101d2c",fg="#e0eaf4",insertbackground="white",font=("Consolas",11),relief="flat",padx=12,pady=10,state="disabled")
        self.term.pack(fill="both",expand=True)
        cmdrow=ttk.Frame(right,style="Panel.TFrame")
        cmdrow.pack(fill="x",pady=(10,0))
        self.entry=ttk.Entry(cmdrow,textvariable=self.cmd,font=("Consolas",11))
        self.entry.pack(side="left",fill="x",expand=True)
        self.entry.bind("<Return>",lambda e:self.send_command())
        self.entry.bind("<Up>",lambda e:self.history_move(-1))
        self.entry.bind("<Down>",lambda e:self.history_move(1))
        self.send_btn=ttk.Button(cmdrow,text="Отправить",command=self.send_command,style="Primary.TButton")
        self.send_btn.pack(side="left",padx=(6,0))
        rawrow=ttk.Frame(right,style="Panel.TFrame")
        rawrow.pack(fill="x",pady=(8,0))
        self.auto_check=ttk.Checkbutton(rawrow,text="Авто-вход в U-Boot",variable=self.auto_boot,command=self.toggle_auto)
        self.auto_check.pack(side="left",padx=(0,8))
        self.stopboot=ttk.Button(rawrow,text="Прервать autoboot (d)",command=lambda:self.action("send",b"d"))
        self.stopboot.pack(side="left")
        self.ctrlc=ttk.Button(rawrow,text="Ctrl+C",command=lambda:self.action("send",b"\x03"))
        self.ctrlc.pack(side="left",padx=6)
        self.enterbtn=ttk.Button(rawrow,text="Enter",command=self.send_enter)
        self.enterbtn.pack(side="left")


    def restart(self):
        if not self.connected or self.busy:
            return
        expected=self.mode
        command={"uboot":"reset","linux-root":"reboot"}.get(expected)
        if command is None:
            messagebox.showinfo("Перезапуск","Дождитесь приглашения zynq-uboot> или root@zedboard-zynq7. Если приглашение уже есть в U-Boot, можно нажать «Проверить U-Boot».")
            return
        destination="перехватить autoboot и войти в U-Boot" if self.auto_boot.get() else "разрешить обычную загрузку платы"
        if messagebox.askyesno("Перезапуск платы",
                f"Отправить {command} и {destination}?\n\nТекущая сессия завершится. Данные в DDR и загруженную конфигурацию PL нельзя считать сохранёнными после перезапуска."):
            self.action("reboot",expected)

    def toggle_auto(self):
        if self.auto_boot.get():
            self.session.auto_break.set()
        else:
            self.session.auto_break.clear()

    def refresh(self):
        try:
            from serial.tools import list_ports
            ports=[p.device for p in list_ports.comports()]
            self.ports["values"]=ports
            if self.port.get() not in ports:
                self.port.set(ports[0] if len(ports)==1 else "")
            self.sync()
        except ImportError:
            messagebox.showerror("pyserial","Установите зависимости: py -3 -m pip install -r requirements.txt")

    def connect(self):
        if self.port.get():
            self.action("connect",self.port.get())

    def action(self,action,*args):
        if self.busy:
            return
        self.busy=action
        if action=="upload":
            self.session.cancel.clear()
        self.sync()
        self.session.submit(action,*args)

    def operation(self,action):
        if not self.connected or self.busy:
            return
        if action!="probe" and self.path is None:
            return
        text="Плата находится на приглашении zynq-uboot> и не выполняет передачу?"
        if action=="program":
            text+="\n\nИзменится конфигурация PL. CRC выбранного .bit в DDR будет проверена повторно. Продолжить?"
        if not messagebox.askyesno("Подтверждение U-Boot",text):
            return
        self.progress.set(0)
        self.progress_text.set("Выполняется: "+action)
        self.state.set("Выполняется: "+action)
        self.action(action,*(() if action=="probe" else (self.path,)))

    def choose(self):
        p=filedialog.askopenfilename(initialdir=str(self.path.parent if self.path else Path.home()),
                                     filetypes=[("Xilinx / binary","*.bit *.bin"),("Все файлы","*.*")])
        if p:
            self.select_file(Path(p))

    def select_file(self,p):
        try:
            data=read_image(p)
            fields=inspect_bit(data) if p.suffix.lower()==".bit" else None
        except Exception as exc:
            self.path=None
            self.valid_bit=False
            self.file.set("Файл не выбран")
            self.meta.set(str(exc))
            self.sync()
            return
        self.path=p
        self.valid_bit=fields is not None
        self.file.set(p.name)
        self.meta.set(f"{len(data):,} байт\nCRC32  {binascii.crc32(data):08X}"+(f"\nFPGA  {fields['b']}\n{fields['c']} {fields['d']}" if fields else "\nТолько DDR"))
        self.progress.set(0)
        self.progress_text.set("Файл готов")
        self.sync()

    def send_command(self):
        s=self.cmd.get()
        if not self.connected or self.busy or not s.strip():
            return
        try:
            wire=s.encode("ascii")+b"\r"
        except UnicodeEncodeError:
            messagebox.showerror("UART","Команда должна быть ASCII")
            return
        if "\r" in s or "\n" in s:
            messagebox.showerror("UART","Вводите одну команду за раз")
            return
        self.history.append(s)
        self.histpos=len(self.history)
        self.cmd.set("")
        self.action("send",wire)

    def history_move(self,delta):
        self.histpos=max(0,min(len(self.history),self.histpos+delta))
        self.cmd.set(self.history[self.histpos] if self.histpos<len(self.history) else "")
        self.entry.icursor("end")
        return "break"

    def send_enter(self):
        if messagebox.askyesno("UART Enter","В U-Boot пустая строка может повторить последнюю команду. Отправить Enter?"):
            self.action("send",b"\r")

    def cancel(self):
        if self.busy=="upload":
            self.session.cancel.set()
            self.progress_text.set("Остановка после текущего пакета…")
            self.cancel_btn.configure(state="disabled")

    def sync(self):
        idle=self.busy is None
        def enable(w,ok):
            w.configure(state="normal" if ok else "disabled")
        enable(self.connect_btn,idle and not self.connected and bool(self.port.get()))
        enable(self.disconnect_btn,idle and self.connected)
        enable(self.refresh_btn,idle and not self.connected)
        self.ports.configure(state="readonly" if idle and not self.connected else "disabled")
        for w in (self.probe_btn,self.reboot_btn,self.send_btn,self.entry,self.stopboot,self.ctrlc,self.enterbtn):
            enable(w,idle and self.connected)
        enable(self.choose_btn,idle)
        enable(self.test_btn,idle)
        enable(self.upload_btn,idle and self.connected and self.path is not None)
        enable(self.verify_btn,idle and self.connected and self.path is not None)
        enable(self.program_btn,idle and self.connected and self.valid_bit)
        enable(self.cancel_btn,self.busy=="upload" and not self.session.cancel.is_set())

    def append(self,s):
        self.log.append(s)
        self.term.configure(state="normal")
        self.term.insert("end",s.replace("\r\n","\n").replace("\r",""))
        self.term.see("end")
        self.term.configure(state="disabled")

    def poll(self):
        try:
            for _ in range(200):
                kind,value=self.session.events.get_nowait()
                if kind=="log":
                    self.append(value+"\n")
                elif kind=="raw":
                    self.append(value.decode("ascii","replace"))
                elif kind=="connection":
                    self.connected=value
                    self.state.set("COM подключён" if value else "COM отключён")
                elif kind=="mode":
                    self.mode=value
                    self.mode_label.set("Режим: "+{"uboot":"U-Boot","linux-root":"Linux / root","linux-login":"Linux / вход","unknown":"неизвестен / переход"}[value])
                    if self.state.get().startswith("Перезапуск отправлен") and value!="unknown":
                        self.state.set("Приглашение получено: "+self.mode_label.get().removeprefix("Режим: "))
                elif kind=="error":
                    self.state.set("STOP — проверить UART")
                    self.progress_text.set("Ошибка: "+value)
                    self.append("\n[Ошибка] "+value+"\n")
                elif kind=="progress":
                    n,total,t=value
                    self.progress.set(100*n/total)
                    self.progress_text.set(f"{n:,} / {total:,} байт · {100*n/total:.1f}%\n{t:.1f} с · {n/max(t,.001)/1024:.1f} КиБ/с")
                elif kind=="result":
                    self.state.set(value)
                    self.progress_text.set(value)
                elif kind=="done":
                    self.busy=None
                self.sync()
        except Empty:
            pass
        self.root.after(40,self.poll)

    def save(self):
        p=filedialog.asksaveasfilename(defaultextension=".txt",initialfile=time.strftime("EBAZ_%Y%m%d_%H%M%S.txt"),filetypes=[("Текст","*.txt")])
        if p:
            try:
                Path(p).write_text("".join(self.log),encoding="utf-8")
            except OSError as exc:
                messagebox.showerror("Журнал",str(exc))

    def clear(self):
        self.log.clear()
        self.term.configure(state="normal")
        self.term.delete("1.0","end")
        self.term.configure(state="disabled")

    def close(self):
        if self.busy:
            messagebox.showinfo("Операция","Дождитесь окончания операции; загрузку можно остановить.")
            return
        self.session.submit("shutdown")
        self.session.thread.join(timeout=1)
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk()
    App(root)
    root.mainloop()
