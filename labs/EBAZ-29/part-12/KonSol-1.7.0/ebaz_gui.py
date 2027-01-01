"""Tk desktop front end for KonSol EBAZ Loader v1.7.0."""
from pathlib import Path
from ebaz_cycle import Cycle, readiness
import ebaz_contract as contract
from queue import Empty
import binascii
import tkinter as tk
import ebaz_paths as paths
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
import time

from ebaz_loader import inspect_bit, MAX_FILE
from ebaz_experiment import Experiment, open_folder, unique_text
from ebaz_session import (
    Session,
    read_image,
    resolve_initial_dir,
    default_bit_storage_dir,
    is_in_local_bit_dirs,
    find_local_bits,
    copy_bit_to_dir,
)
from ebaz_tftp import DEFAULT_PORT as TFTP_DEFAULT_PORT, detect_local_ipv4s, is_valid_ipv4

BG="#eef2f6"
INK="#152d45"
MUTED="#52677b"
BLUE="#17669a"
GREEN="#157a6e"
PANEL="#ffffff"
DARK="#112338"

PHASE_LABELS={
    "upload":"Загрузка в DDR (UART Kermit)…",
    "upload_tftp":"Загрузка в DDR (TFTP / Ethernet)…",
    "program":"Программирование FPGA (PCAP)…",
    "boot_linux":"Запуск Linux из NAND (без заводской PL)…",
    "mio_capture":"MIO / EMIO Inspector: чтение…",
    "ssh_probe":"SSH: проверка подключения…",
    "driver_ssh_capture":"Driver / SSH: чтение драйверов, модулей и ресурсов…",
    "dt_ssh_capture":"Device Tree / SSH: чтение полного дерева…",
    "axi_ssh_capture":"AXI / SSH: чтение метаданных…",
    "axi_capture":"AXI / Address Map Inspector: чтение…",
    "reset_capture":"Reset Inspector: чтение SLCR…",
    "clock_capture":"Clock Inspector: чтение SLCR…",
    "net_check":"Проверка сети в U-Boot (DHCP + ping)…",
}

class App:
    def __init__(self, root):
        self.root=root
        self.launch_dir=Path(__file__).resolve().parent
        self.experiment=Experiment(self.launch_dir)
        self.experiment_label=tk.StringVar(value="Эксперимент: "+self.experiment.id)
        self.storage_failed=False
        self.session=Session()
        self.auto_boot=tk.BooleanVar(value=True)
        self.session.auto_break.set()
        self.auto_resize=tk.BooleanVar(value=True)
        self.session.auto_resize.set()
        self.transport=tk.StringVar(value="tftp")
        self.tftp_builtin=tk.BooleanVar(value=True)
        self.tftp_dhcp=tk.BooleanVar(value=True)
        self.serverip=tk.StringVar()
        self.tftp_port=tk.StringVar(value=str(TFTP_DEFAULT_PORT))
        self.board_ip=tk.StringVar(value="")
        self.ssh_ip=tk.StringVar(value="")
        self.ssh_user=tk.StringVar(value="root")
        self.ssh_key=tk.StringVar(value="")
        self.ssh_hint=tk.StringVar(value="Укажите IP и существующий ключ. Ключ остаётся на ПК.")
        self.transport_hint=tk.StringVar(value="")
        self.connected=False
        self.mode="unknown"
        self.mode_label=tk.StringVar(value="Режим: неизвестен")
        self.cycle=None
        self.busy=None
        self.phase=None
        self.clock_window=None
        self.mio_window=None
        self.axi_window=None
        self.driver_window=None
        self.contract_window=None
        self.explorer=None
        self.dt_window=None
        self.reset_window=None
        self.path=None
        self.valid_bit=False
        self.local_bits={}
        self.local_bit_var=tk.StringVar()
        self.log=[]
        self.history=[]
        self.histpos=0
        self.port=tk.StringVar()
        self.state=tk.StringVar(value="COM отключён")
        self.file=tk.StringVar(value="Файл не выбран")
        self.meta=tk.StringVar(value="Выберите .bit из папки запуска или укажите файл")
        self.progress=tk.DoubleVar(value=0)
        self.progress_text=tk.StringVar(value="Ожидание")
        self.cmd=tk.StringVar()
        root.title("KonSol EBAZ Loader v1.7.0")
        root.geometry("1200x820")
        root.minsize(950,690)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.build()
        self.refresh()
        self.refresh_local_bits()
        self.refresh_ips()
        self.update_transport_hint()
        self.sync()
        root.after(40,self.poll)

    def build(self):
        r=self.root
        style=ttk.Style(r)
        style.theme_use("clam")
        style.configure(".",font=("Segoe UI",10),foreground=INK,background=BG)
        style.configure("TButton",padding=(10,6),background="#e2eaf1")
        style.map("TButton",background=[("active","#cbddeb"),("disabled","#eef2f6")])
        style.configure("Primary.TButton",background=BLUE,foreground="white",padding=(12,8))
        style.map("Primary.TButton",background=[("active","#145783"),("disabled","#d7e2eb")],foreground=[("disabled","#7b8b98")])
        style.configure("Deploy.TButton",background=GREEN,foreground="white",padding=(12,8))
        style.map("Deploy.TButton",background=[("active","#106057"),("disabled","#d7e2eb")],foreground=[("disabled","#7b8b98")])
        style.configure("TProgressbar",background="#168b82",troughcolor="#e2eaf1")
        style.configure("Panel.TFrame",background=PANEL)
        style.configure("Panel.TLabel",background=PANEL)
        style.configure("PanelMuted.TLabel",background=PANEL,foreground=MUTED)
        style.configure("Panel.TRadiobutton",background=PANEL)
        style.configure("Panel.TCheckbutton",background=PANEL)
        header=tk.Frame(r,bg=DARK,padx=22,pady=14)
        header.pack(fill="x")
        tk.Label(header,text="KonSol EBAZ Loader",font=("Segoe UI",22,"bold"),bg=DARK,fg="white").pack(side="left")
        tk.Label(header,text="v1.7.0  /  XC7Z010  /  TFTP + UART + SSH",font=("Segoe UI",11),bg=DARK,fg="#adc9df",padx=16).pack(side="left")
        tk.Label(header,textvariable=self.state,font=("Segoe UI",10,"bold"),bg=DARK,fg="#8de0d0",wraplength=520,justify="right").pack(side="right")
        bar=ttk.Frame(r,padding=(18,10))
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
        ttk.Label(bar,text="115200 · 8N1 (управление и диагностика)",foreground=MUTED).pack(side="left",padx=8)
        self.probe_btn=ttk.Button(bar,text="Проверить U-Boot",command=lambda:self.operation("probe"))
        self.probe_btn.pack(side="right")
        self.reboot_btn=ttk.Button(bar,text="Перезапуск",command=self.restart)
        from ebaz_ddr import dialog
        ttk.Button(bar,text="DTB → DDR",command=lambda:dialog(self)).pack(side="right",padx=4)
        self.reboot_btn.pack(side="right",padx=(0,6))
        pane=ttk.Panedwindow(r,orient="horizontal")
        pane.pack(fill="both",expand=True,padx=18,pady=(0,10))
        left_wrap=ttk.Frame(pane,style="Panel.TFrame",width=370)
        right=ttk.Frame(pane,style="Panel.TFrame",padding=12)
        pane.add(left_wrap,weight=0)
        pane.add(right,weight=1)

        self.nb=ttk.Notebook(left_wrap)
        self.nb.pack(fill="both",expand=True)
        tab_load=ttk.Frame(self.nb,style="Panel.TFrame",padding=14)
        tab_net=ttk.Frame(self.nb,style="Panel.TFrame",padding=14)
        self.nb.add(tab_load,text="Загрузка")
        self.nb.add(tab_net,text="Сеть / TFTP")
        tab_ssh=ttk.Frame(self.nb,style="Panel.TFrame",padding=14)
        self.nb.add(tab_ssh,text="SSH / Linux")
        ttk.Label(tab_ssh,text="SSH / Linux",font=("Segoe UI",13,"bold")).pack(anchor="w")
        self.ssh_widgets=[]
        for label,var in (("IPv4 платы",self.ssh_ip),("Пользователь",self.ssh_user),("Приватный ключ (локальный файл)",self.ssh_key)):
            ttk.Label(tab_ssh,text=label).pack(anchor="w",pady=(8,2))
            e=ttk.Entry(tab_ssh,textvariable=var,show="*" if var is self.ssh_key else "");e.pack(fill="x");self.ssh_widgets.append(e)
        for label,fn in (("Выбрать ключ…",self.choose_ssh_key),("Проверить SSH",lambda:self.ssh_action("ssh_probe")),
                         ("Прочитать AXI через SSH",self.capture_axi_ssh),("Прочитать Device Tree",self.capture_dt_ssh),("Прочитать драйверы",self.capture_driver_ssh),("Открыть SSH в консоли",self.ssh_terminal)):
            b=ttk.Button(tab_ssh,text=label,command=fn);b.pack(fill="x",pady=(5,0));self.ssh_widgets.append(b)
        ttk.Label(tab_ssh,textvariable=self.ssh_hint,wraplength=310,justify="left").pack(anchor="w",pady=10)
        ttk.Label(tab_ssh,text="SSH использует known_hosts Windows. Ключ не копируется. RAM-файлы только на проверенном tmpfs/ramfs, иначе прямое чтение по SSH. NAND и SD не записываются.",wraplength=310,justify="left").pack(anchor="w")


        # --- Tab 1: Main loading workflow ---
        ttk.Label(tab_load,text="Образ FPGA / DDR",style="Panel.TLabel",font=("Segoe UI",13,"bold")).pack(anchor="w")
        ttk.Label(tab_load,text="Локальные .bit (папка запуска / bit):",style="PanelMuted.TLabel").pack(anchor="w",pady=(6,2))
        bitrow=ttk.Frame(tab_load,style="Panel.TFrame")
        bitrow.pack(fill="x",pady=(0,5))
        self.local_bits_box=ttk.Combobox(bitrow,textvariable=self.local_bit_var,state="readonly")
        self.local_bits_box.pack(side="left",fill="x",expand=True)
        self.local_bits_box.bind("<<ComboboxSelected>>",self.on_local_bit_selected)
        self.rescan_bits_btn=ttk.Button(bitrow,text="↻",width=3,command=self.refresh_local_bits)
        self.rescan_bits_btn.pack(side="left",padx=(4,0))
        self.choose_btn=ttk.Button(tab_load,text="Выбрать файл…",command=self.choose)
        self.choose_btn.pack(fill="x",pady=(2,2))
        self.copy_local_btn=ttk.Button(tab_load,text="Сохранить .bit в папку лоадера",command=self.copy_to_local)
        self.copy_local_btn.pack(fill="x",pady=(0,2))
        self.test_btn=ttk.Button(tab_load,text="Контрольный файл · 4 КБ",command=lambda:self.select_file(Path(__file__).with_name("ddr-test.bin")))
        self.test_btn.pack(fill="x",pady=(0,6))
        ttk.Label(tab_load,textvariable=self.file,style="Panel.TLabel",wraplength=320,justify="left",font=("Segoe UI",10,"bold")).pack(anchor="w",fill="x")
        ttk.Label(tab_load,textvariable=self.meta,style="PanelMuted.TLabel",wraplength=320,justify="left").pack(anchor="w",pady=(2,5))

        ttk.Separator(tab_load).pack(fill="x",pady=5)
        ttk.Label(tab_load,text="Канал передачи в DDR (0x00100000):",style="Panel.TLabel",font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(0,3))
        trow=ttk.Frame(tab_load,style="Panel.TFrame")
        trow.pack(fill="x",pady=(0,2))
        self.rb_tftp=ttk.Radiobutton(trow,text="TFTP (быстрый)",variable=self.transport,value="tftp",style="Panel.TRadiobutton",command=self.on_transport_change)
        self.rb_tftp.pack(side="left",padx=(0,10))
        self.rb_uart=ttk.Radiobutton(trow,text="UART Kermit (резерв)",variable=self.transport,value="uart",style="Panel.TRadiobutton",command=self.on_transport_change)
        self.rb_uart.pack(side="left")
        ttk.Label(tab_load,textvariable=self.transport_hint,style="PanelMuted.TLabel",wraplength=320,justify="left").pack(anchor="w",pady=(0,5))

        self.upload_btn=ttk.Button(tab_load,text="Загрузить в DDR",command=lambda:self.operation("upload"),style="Primary.TButton")
        self.upload_btn.pack(fill="x",pady=2)
        self.verify_btn=ttk.Button(tab_load,text="Проверить CRC32 в DDR",command=lambda:self.operation("verify"))
        self.verify_btn.pack(fill="x",pady=2)
        self.program_btn=ttk.Button(tab_load,text="Программировать FPGA",command=lambda:self.operation("program"))
        self.program_btn.pack(fill="x",pady=2)
        ttk.Separator(tab_load).pack(fill="x",pady=5)
        ttk.Label(tab_load,text="Linux из NAND (без заводской PL)",style="Panel.TLabel",font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(0,3))
        self.deploy_btn=ttk.Button(tab_load,text="Загрузить .bit → FPGA → Linux",command=lambda:self.operation("deploy"),style="Deploy.TButton")
        self.deploy_btn.pack(fill="x",pady=2)
        self.boot_btn=ttk.Button(tab_load,text="Загрузить Linux (текущая PL)",command=lambda:self.operation("boot_linux"))
        self.boot_btn.pack(fill="x",pady=2)
        ttk.Progressbar(tab_load,variable=self.progress,maximum=100).pack(fill="x",pady=(8,3))
        ttk.Label(tab_load,textvariable=self.progress_text,style="PanelMuted.TLabel",wraplength=320,justify="left").pack(anchor="w")
        self.cancel_btn=ttk.Button(tab_load,text="Остановить передачу",command=self.cancel)
        self.cancel_btn.pack(fill="x",pady=(5,3))
        ttk.Label(tab_load,text="Автоматические операции не записывают NAND.",style="PanelMuted.TLabel",wraplength=320).pack(side="bottom",anchor="w",pady=(4,0))

        # --- Tab 2: Network / TFTP settings & diagnostics ---
        ttk.Label(tab_net,text="Настройки TFTP (Ethernet)",style="Panel.TLabel",font=("Segoe UI",13,"bold")).pack(anchor="w")
        ttk.Label(tab_net,text="Ускоряет передачу .bit в DDR до 1–2 сек. UART остаётся каналом управления, логов и резервной загрузки.",style="PanelMuted.TLabel",wraplength=320,justify="left").pack(anchor="w",pady=(4,10))

        self.builtin_chk=ttk.Checkbutton(tab_net,text="Встроенный TFTP-сервер KonSol (read-only)",variable=self.tftp_builtin,style="Panel.TCheckbutton",command=self.on_transport_change)
        self.builtin_chk.pack(anchor="w",pady=(0,8))

        ttk.Label(tab_net,text="IP-адрес ПК (serverip для U-Boot):",style="Panel.TLabel").pack(anchor="w")
        iprow=ttk.Frame(tab_net,style="Panel.TFrame")
        iprow.pack(fill="x",pady=(3,8))
        self.ip_box=ttk.Combobox(iprow,textvariable=self.serverip)
        self.ip_box.pack(side="left",fill="x",expand=True)
        self.ip_box.bind("<<ComboboxSelected>>",lambda _e:self.on_transport_change())
        self.ip_box.bind("<KeyRelease>",lambda _e:self.on_transport_change())
        self.refresh_ip_btn=ttk.Button(iprow,text="↻",width=3,command=self.refresh_ips)
        self.refresh_ip_btn.pack(side="left",padx=(4,0))

        portrow=ttk.Frame(tab_net,style="Panel.TFrame")
        portrow.pack(fill="x",pady=(0,8))
        ttk.Label(portrow,text="UDP-порт TFTP:",style="Panel.TLabel").pack(side="left")
        self.tftp_port_entry=ttk.Entry(portrow,textvariable=self.tftp_port,width=8,font=("Consolas",10))
        self.tftp_port_entry.pack(side="left",padx=(8,8))
        ttk.Label(portrow,text="(U-Boot использует 69)",style="PanelMuted.TLabel").pack(side="left")

        ttk.Separator(tab_net).pack(fill="x",pady=8)
        self.dhcp_chk=ttk.Checkbutton(tab_net,text="Получать IP платы по DHCP перед TFTP",variable=self.tftp_dhcp,style="Panel.TCheckbutton",command=self.on_transport_change)
        self.dhcp_chk.pack(anchor="w",pady=(0,6))
        ttk.Label(tab_net,text="Статический IP платы (если DHCP выключен):",style="PanelMuted.TLabel").pack(anchor="w")
        self.board_ip_entry=ttk.Entry(tab_net,textvariable=self.board_ip,font=("Consolas",10))
        self.board_ip_entry.pack(fill="x",pady=(3,10))

        self.net_check_btn=ttk.Button(tab_net,text="Проверить сеть в U-Boot (DHCP + ping ПК)",command=lambda:self.operation("net_check"),style="Primary.TButton")
        self.net_check_btn.pack(fill="x",pady=(0,10))

        note=(
            "Важно для EBAZ4205:\n"
            "• Ethernet подключён через FPGA (EMIO). Для TFTP в U-Boot "
            "должна быть активна PL с Ethernet (PCFG_DONE=1, например после "
            "перезагрузки из Linux). После холодного включения используйте "
            "резервный канал UART Kermit.\n"
            "• Если TFTP не отвечает, разрешите входящий UDP 69 для Python "
            "в брандмауэре Windows.\n"
            "• Настройки сети в U-Boot (serverip/ipaddr) живут только в RAM "
            "и не записываются в NAND (saveenv не вызывается)."
        )
        ttk.Label(tab_net,text=note,style="PanelMuted.TLabel",wraplength=320,justify="left").pack(anchor="w",pady=(4,0))

        # --- Right panel: UART terminal ---
        tools=ttk.Frame(right,style="Panel.TFrame")
        tools.pack(fill="x",pady=(0,6))
        ttk.Label(tools,text="UART / U-Boot / Linux",style="Panel.TLabel",font=("Segoe UI",13,"bold")).pack(side="left")
        ttk.Button(tools,text="Папка эксперимента",command=self.open_experiment).pack(side="right",padx=(6,0))
        ttk.Button(tools,text="Очистить",command=self.clear).pack(side="right")
        inspectors=ttk.Frame(right,style="Panel.TFrame")
        inspectors.pack(fill="x",pady=(0,6))
        for name,fn in (("Clock",self.open_clock),("Reset",self.open_reset),("MIO / EMIO",self.open_mio),("AXI Map",self.open_axi),("Device Tree",self.open_dt),("Driver",self.open_driver)):
            ttk.Button(inspectors,text=name,command=fn).pack(side="left",padx=(0,4))
        ttk.Button(inspectors,text="Editor",command=self.open_editor).pack(side="left")
        ttk.Button(inspectors,text="GIC",command=self.open_gic,width=6).pack(side="left",padx=4)
        ttk.Button(tools,text="SLCR",command=self.open_slcr,width=7).pack(side="left")
        ttk.Button(tools,text="Explorer",command=self.open_explorer).pack(side="left",padx=(6,0))
        ttk.Button(tools,text="Contract",command=self.open_contract).pack(side="left",padx=(8,0))
        monitor=ttk.Frame(right,style="Panel.TFrame");monitor.pack(fill="x",pady=(0,2))
        ttk.Button(monitor,text="Сохранить журнал",command=self.save).pack(side="right")
        ttk.Label(monitor,textvariable=self.experiment_label,style="PanelMuted.TLabel",wraplength=750).pack(side="left",fill="x",expand=True)
        ttk.Label(right,textvariable=self.mode_label,style="PanelMuted.TLabel").pack(anchor="w",pady=(0,5))
        bar=ttk.Frame(right)
        bar.pack(fill="x",pady=(0,5))
        self.run_all=ttk.Button(bar,text="Capture All",command=self.capture_all,style="Primary.TButton")
        self.run_all.pack(side="left")
        self.stop_all=ttk.Button(bar,text="Стоп после шага",command=self.stop_cycle)
        self.stop_all.pack(side="left",padx=4)
        ttk.Button(bar,text="История",command=self.history_contract).pack(side="left")
        self.ready_label=ttk.Label(bar,wraplength=420)
        self.ready_label.pack(side="left",padx=6)
        for var in (self.ssh_ip,self.ssh_key,self.ssh_user):
            var.trace_add("write",lambda *_:self.update_ready())
        self.term=ScrolledText(right,wrap="char",bg="#101d2c",fg="#e0eaf4",insertbackground="white",font=("Consolas",11),relief="flat",padx=12,pady=10,state="disabled")
        self.term.configure(exportselection=False)
        self.term.pack(fill="both",expand=True)
        def copy_text(full=False):
            if not full and not self.term.tag_ranges("sel"):
                self.state.set("Выделите текст или нажмите «Копировать всё»")
                return "break"
            a,b=("1.0","end-1c") if full else ("sel.first","sel.last")
            value=self.term.get(a,b).replace("\x00","")
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(value)
                self.state.set(f"Скопировано символов • {len(value)}")
            except tk.TclError as e:self.state.set(str(e))
            return "break"
        def hotkey(e):
            if e.keycode==65 or e.keysym.lower()=="a":
                self.term.tag_add("sel","1.0","end-1c")
                return "break"
            if e.keycode==67 or e.keysym.lower()=="c":return copy_text()
        self.term.bind("<Control-KeyPress>",hotkey)
        self.term.bind("<Control-Insert>",lambda e:copy_text())
        self.term.bind("<Button-1>",lambda e:self.term.focus_set())
        menu=tk.Menu(self.term,tearoff=False)
        for title,full in [("Копировать всё",True),("Копировать выделение",False)]:
            fn=lambda full=full:copy_text(full)
            ttk.Button(bar,text=title,command=fn).pack(side="right")
            menu.add_command(label=title,command=fn)
        self.term.bind("<Button-3>",lambda e:menu.tk_popup(e.x_root,e.y_root))
        self.term.bind("<Configure>",self.on_term_resize)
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
        self.auto_check=ttk.Checkbutton(rawrow,text="Авто-вход в U-Boot",variable=self.auto_boot,style="Panel.TCheckbutton",command=self.toggle_auto)
        self.auto_check.pack(side="left",padx=(0,8))
        self.resize_check=ttk.Checkbutton(rawrow,text="Авто-ответ resize (VT100)",variable=self.auto_resize,style="Panel.TCheckbutton",command=self.toggle_resize)
        self.resize_check.pack(side="left",padx=(0,8))
        self.stopboot=ttk.Button(rawrow,text="Прервать autoboot (d)",command=lambda:self.action("send",b"d"))
        self.stopboot.pack(side="left")
        self.ctrlc=ttk.Button(rawrow,text="Ctrl+C",command=lambda:self.action("send",b"\x03"))
        self.ctrlc.pack(side="left",padx=6)
        self.enterbtn=ttk.Button(rawrow,text="Enter",command=self.send_enter)
        self.enterbtn.pack(side="left")

    def on_term_resize(self,event=None):
        if event is None:
            return
        # Approximate rows/cols for Consolas 11 (~9x19 px) so BusyBox resize gets sensible bounds.
        cols=max(60,min(220,(event.width-28)//9))
        rows=max(18,min(100,(event.height-24)//19))
        self.session.set_terminal_size(rows,cols)

    def refresh_ips(self):
        ips=detect_local_ipv4s()
        self.ip_box["values"]=ips
        if not self.serverip.get().strip() and ips:
            self.serverip.set(ips[0])
        self.update_transport_hint()

    def on_transport_change(self):
        self.update_transport_hint()
        self.sync()

    def update_transport_hint(self):
        if self.transport.get()=="tftp":
            ip=self.serverip.get().strip() or "IP не задан"
            srv="встроенный" if self.tftp_builtin.get() else "внешний"
            self.transport_hint.set(f"TFTP: {ip}:{self.tftp_port.get().strip() or '69'} ({srv}) · настройки во вкладке «Сеть / TFTP»")
        else:
            self.transport_hint.set("UART Kermit 115200 · резервный канал без сети и без активной PL")

    def current_tftp_cfg(self):
        return {
            "transport":self.transport.get(),
            "serverip":self.serverip.get().strip(),
            "port":int(self.tftp_port.get().strip() or TFTP_DEFAULT_PORT),
            "builtin":self.tftp_builtin.get(),
            "use_dhcp":self.tftp_dhcp.get(),
            "board_ip":self.board_ip.get().strip(),
        }

    def refresh_local_bits(self):
        items=find_local_bits(self.launch_dir)
        self.local_bits={label:p for label,p in items}
        labels=[label for label,_ in items]
        self.local_bits_box["values"]=labels
        if self.path is None and len(items)==1:
            self.select_file(items[0][1]);return
        current_label=""
        if self.path is not None:
            try:
                cur=self.path.resolve()
                for label,p in items:
                    if p.resolve()==cur:
                        current_label=label
                        break
            except OSError:
                pass
        self.local_bit_var.set(current_label)
        self.sync()

    def on_local_bit_selected(self,_event=None):
        label=self.local_bit_var.get()
        p=self.local_bits.get(label)
        if p is not None:
            self.select_file(p)

    def copy_to_local(self):
        if self.busy or not self.valid_bit or self.path is None:
            return
        target_dir=self.experiment.bit_dir
        try:
            dst,status,crc=copy_bit_to_dir(self.path,target_dir,overwrite=False)
        except FileExistsError:
            if not messagebox.askyesno(
                "Перезаписать локальную копию?",
                f"В папке {target_dir} уже есть другой файл {self.path.name}.\n\nПерезаписать его выбранным .bit?",
            ):
                return
            try:
                dst,status,crc=copy_bit_to_dir(self.path,target_dir,overwrite=True)
            except Exception as exc:
                messagebox.showerror("Копирование .bit",str(exc))
                return
        except Exception as exc:
            messagebox.showerror("Копирование .bit",str(exc))
            return
        self.select_file(dst)
        self.refresh_local_bits()
        if status=="copied":
            self.append(f"[LOCAL] Скопирован .bit в {dst} (CRC32 {crc:08X})\n")
            self.progress_text.set("Скопирован в папку лоадера")
        elif status=="identical":
            self.append(f"[LOCAL] Идентичная копия уже есть: {dst} (CRC32 {crc:08X})\n")
            self.progress_text.set("Выбрана локальная копия")

    def restart(self):
        if not self.connected or self.busy:
            return
        expected=self.mode
        command={"uboot":"reset","linux-root":"reboot"}.get(expected)
        if command is None:
            messagebox.showinfo("Перезапуск","Дождитесь приглашения zynq-uboot> или root@konsol (также root@zedboard-zynq7). Если приглашение уже есть в U-Boot, можно нажать «Проверить U-Boot».")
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

    def toggle_resize(self):
        if self.auto_resize.get():
            self.session.auto_resize.set()
        else:
            self.session.auto_resize.clear()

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

    def choose_ssh_key(self):
        p=filedialog.askopenfilename(parent=self.root,initialdir=str(Path.home()/".ssh"),title="Выберите имеющийся приватный ключ")
        if p:paths.remember(p,True);self.ssh_key.set(p)

    def ssh_profile(self):
        from ebaz_ssh import ssh_args
        host=self.ssh_ip.get().strip();user=self.ssh_user.get().strip();key=self.ssh_key.get().strip()
        ssh_args(host,user,key)
        return host,user,key

    def ssh_action(self,action):
        if self.busy:return
        try:profile=self.ssh_profile()
        except Exception as exc:
            messagebox.showerror("SSH",str(exc),parent=self.root);return
        self.ssh_hint.set("SSH: операция выполняется…")
        self.action(action,*profile)

    def capture_axi_ssh(self):
        self.open_axi()
        self.ssh_action("axi_ssh_capture")

    def capture_dt_ssh(self):
        self.open_dt()
        self.ssh_action("dt_ssh_capture")

    def capture_driver_ssh(self):
        self.open_driver()
        self.ssh_action("driver_ssh_capture")

    def ssh_terminal(self):
        if self.busy:return
        import os,subprocess
        from ebaz_ssh import ssh_args
        try:
            args=ssh_args(*self.ssh_profile(),interactive=True)
            if os.name!="nt":
                messagebox.showinfo("SSH","Откройте SSH из системного терминала.",parent=self.root);return
            subprocess.Popen(args,creationflags=subprocess.CREATE_NEW_CONSOLE)
        except Exception as exc:messagebox.showerror("SSH",str(exc),parent=self.root)

    def action(self,action,*args):
        if self.busy:
            return
        self.busy=action
        self.phase=None
        self.record_event("action", action=action)
        if action in ("upload","deploy","net_check"):
            self.session.cancel.clear()
        self.sync()
        self.session.submit(action,*args)

    def operation(self,action):
        if not self.connected or self.busy:
            return
        if action not in ("probe","boot_linux","net_check") and self.path is None:
            return
        tftp_cfg=None
        needs_tftp=(action=="net_check") or (action in ("upload","deploy") and self.transport.get()=="tftp")
        if needs_tftp:
            ip=self.serverip.get().strip()
            if not is_valid_ipv4(ip):
                messagebox.showerror("Сеть / TFTP","Укажите корректный IPv4-адрес ПК во вкладке «Сеть / TFTP».")
                self.nb.select(1)
                return
            try:
                pnum=int(self.tftp_port.get().strip() or TFTP_DEFAULT_PORT)
                if not 1 <= pnum <= 65535:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Сеть / TFTP","Некорректный номер UDP-порта TFTP.")
                self.nb.select(1)
                return
            tftp_cfg=self.current_tftp_cfg()
        text="Плата находится на приглашении zynq-uboot> и не выполняет передачу?"
        if action=="net_check":
            text+=f"\n\nБудет проверена активная PL (DONE=1), настроен IP и выполнен ping {tftp_cfg['serverip']} (без записи NAND)."
        elif action=="upload" and needs_tftp:
            text+=f"\n\nЗагрузка {self.path.name} в DDR через TFTP ({tftp_cfg['serverip']}:{tftp_cfg['port']}) и проверка CRC32. PL не изменится."
        elif action=="program":
            text+="\n\nИзменится конфигурация PL. CRC выбранного .bit в DDR будет проверена повторно. Продолжить?"
        elif action=="boot_linux":
            text+="\n\nБудет проверен PCFG_DONE=1, считаны ядро и DTB из NAND (без загрузки заводского bitstream) и выполнен bootm. Загрузчик не пишет NAND; Linux монтирует rootfs в режиме rw. Продолжить?"
        elif action=="deploy":
            via=f"TFTP ({tftp_cfg['serverip']})" if needs_tftp else "UART Kermit"
            text+=f"\n\nПолный цикл для {self.path.name} через {via}:\n1) Загрузка .bit в DDR и проверка CRC32\n2) Программирование FPGA (PCAP, DONE=1)\n3) Запуск штатной Linux из NAND без перезаписи PL\n\nЗагрузчик не пишет NAND; Linux монтирует rootfs в режиме rw. Продолжить?"
        if not messagebox.askyesno("Подтверждение U-Boot",text):
            return
        self.progress.set(0)
        self.progress_text.set("Выполняется: "+action)
        self.state.set("Выполняется: "+action)
        if action=="probe":
            self.action(action,dict(serverip=self.serverip.get().strip(),board_ip=self.board_ip.get().strip(),use_dhcp=self.tftp_dhcp.get()))
        elif action=="boot_linux":
            self.action(action)
        elif action=="net_check":
            self.action(action,tftp_cfg)
        elif action in ("upload","deploy"):
            self.action(action,self.path,tftp_cfg)
        else:
            self.action(action,self.path)

    def choose(self):
        initial=self.experiment.bit_dir
        p=filedialog.askopenfilename(initialdir=str(initial),
                                     filetypes=[("Xilinx / binary","*.bit *.bin"),("Все файлы","*.*")])
        if p:
            paths.remember(p)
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
            self.local_bit_var.set("")
            self.sync()
            return
        self.path=p
        self.valid_bit=fields is not None
        self.file.set(p.name)
        loc="Папка лоадера" if is_in_local_bit_dirs(p,self.launch_dir) else str(p.parent)
        self.meta.set(f"{len(data):,} байт · {loc}\nCRC32  {binascii.crc32(data)&0xffffffff:08X}"+(f"\nFPGA  {fields['b']}\n{fields['c']} {fields['d']}" if fields else "\nТолько DDR"))
        matched=""
        try:
            cur=p.resolve()
            for label,lp in self.local_bits.items():
                if lp.resolve()==cur:
                    matched=label
                    break
        except OSError:
            pass
        self.local_bit_var.set(matched)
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
        if self.busy in ("upload","net_check") or (self.busy=="deploy" and self.phase in (None,"upload","upload_tftp")):
            self.session.cancel.set()
            self.progress_text.set("Остановка передачи…")
            self.cancel_btn.configure(state="disabled")

    def open_clock(self):
        from ebaz_clock_gui import ClockWindow
        if self.clock_window is None or not self.clock_window.win.winfo_exists():
            self.clock_window=ClockWindow(self)
        else:
            self.clock_window.win.lift()
        self.clock_window.sync()

    def open_reset(self):
        from ebaz_reset_gui import ResetWindow
        if self.reset_window is None or not self.reset_window.win.winfo_exists():
            self.reset_window=ResetWindow(self)
        else:self.reset_window.win.lift()
        self.reset_window.sync()

    def open_mio(self):
        from ebaz_mio_gui import MioWindow
        if self.mio_window is None or not self.mio_window.win.winfo_exists():
            self.mio_window=MioWindow(self)
        else:self.mio_window.win.lift()
        self.mio_window.sync()

    def open_axi(self):
        from ebaz_axi_gui import AxiWindow
        if self.axi_window is None or not self.axi_window.win.winfo_exists():
            self.axi_window=AxiWindow(self)
        else:self.axi_window.win.lift()
        self.axi_window.sync()

    def explorer_open(self):
        return self.explorer is not None and self.explorer.win.winfo_exists()

    def open_editor(self):
        from ebaz_editor import Editor
        if not getattr(self,"editor",None) or not self.editor.win.winfo_exists():
            self.editor=Editor(self.root)
        self.editor.win.lift()

    def open_explorer(self):
        from ebaz_explorer import Explorer
        if not self.explorer_open():
            self.explorer=Explorer(self)
        self.explorer.win.lift()

    def open_dt(self):
        from ebaz_dt_gui import DtWindow
        if self.dt_window is None or not self.dt_window.win.winfo_exists():
            self.dt_window=DtWindow(self)
        else:self.dt_window.win.lift()
        self.dt_window.sync()

    def open_slcr(self):
        from ebaz_slcr_gui import SlcrWindow
        if not getattr(self,"slcr",None) or not self.slcr.win.winfo_exists():
            self.slcr=SlcrWindow(self)
        self.slcr.win.deiconify()
        self.slcr.win.lift()

    def open_gic(self):
        from ebaz_gic_gui import GIC
        if not getattr(self,"gic",None) or not self.gic.win.winfo_exists():
            self.gic=GIC(self)
        self.gic.win.deiconify()
        self.gic.win.lift()

    def open_driver(self):
        from ebaz_driver_gui import DriverWindow
        if self.driver_window is None or not self.driver_window.win.winfo_exists():
            self.driver_window=DriverWindow(self)
        else:self.driver_window.win.lift()
        self.driver_window.sync()

    def update_ready(self):
        ssh=all(v.get().strip() for v in (self.ssh_ip,self.ssh_key,self.ssh_user))
        status=readiness(self.connected,self.mode)+" • SSH "+("заполнен" if ssh else "не заполнен")
        if self.cycle:
            status=f"{self.cycle.step+1}/6 • {self.cycle.keys[self.cycle.step]}" if self.cycle.step<6 else "Сохранение"
            if self.cycle.cancelled:status="Остановка после текущей операции"
        self.ready_label.configure(text=status)

    def history_contract(self):
        self.open_contract()
        self.contract_window.open_base()

    def capture_all(self):
        if self.busy or self.cycle:return
        try:
            if not self.connected or self.mode!="linux-root":raise ValueError(readiness(self.connected,self.mode))
            if self.storage_failed:raise ValueError("Проверьте папку эксперимента и перезапустите KonSol")
            profile=self.ssh_profile()
            w=self.contract_window
            design=w.design if w and w.win.winfo_exists() else contract.reference()
            cw=self.clock_window
            hz=contract.clock.reference_hz(cw.hz.get()) if cw and cw.win.winfo_exists() else contract.clock.DEFAULT_HZ
            msg=f"Проект {design['name']} • PS_CLK {hz/1e6:.6f} МГц. UART и SSH подключены к одной плате? Linux root ожидает команду, строка пустая? Прочитать шесть снимков и сохранить контракт?"
            if not messagebox.askyesno("Capture All",msg,parent=self.root):return
            self.cycle=Cycle(self.experiment,profile,design,hz)
            self.record_event("cycle_start",cycle=self.cycle.id)
            self.action(*self.cycle.command())
        except Exception as exc:
            self.cycle=None
            messagebox.showerror("Capture All",str(exc),parent=self.root)

    def stop_cycle(self):
        if self.cycle:
            self.cycle.cancelled=True
            self.update_ready()

    def advance_cycle(self,action):
        seq=self.cycle
        try:
            if self.storage_failed:raise ValueError("Ошибка сохранения")
            result=seq.finish_step(action)
            if result is None:
                self.action(*seq.command())
                return
            p,q=self.experiment.save_contract(result)
            self.cycle=None
            self.state.set("6/6 • "+p.name)
            self.append("\nCapture All 6/6 • reports/"+p.name+"\n")
            self.open_contract()
            w=self.contract_window
            w.inputs=dict(result["inputs"])
            w.design=result["design"]
            w.context=result["context"]
            w.filter.set("ALL")
            w.update()
            w.tabs.select(1)
        except Exception as exc:
            self.cycle=None
            self.record_event("cycle_stop",cycle=seq.id,completed=seq.step)
            self.append("\n[Capture All STOP] "+str(exc)+"\n")
            self.state.set("Capture All STOP • см. журнал")

    def open_contract(self):
        from ebaz_contract_gui import ContractWindow
        if self.contract_window is None or not self.contract_window.win.winfo_exists():
            self.contract_window=ContractWindow(self)
        else:self.contract_window.win.lift()

    def sync(self):
        idle=self.busy is None
        def enable(w,ok):
            w.configure(state="normal" if ok else "disabled")
        self.update_ready()
        enable(self.run_all,idle and self.cycle is None)
        enable(self.stop_all,self.cycle is not None)
        enable(self.connect_btn,idle and not self.connected and bool(self.port.get()))
        enable(self.disconnect_btn,idle and self.connected)
        enable(self.refresh_btn,idle and not self.connected)
        self.ports.configure(state="readonly" if idle and not self.connected else "disabled")
        for w in (self.probe_btn,self.reboot_btn,self.send_btn,self.entry,self.stopboot,self.ctrlc,self.enterbtn):
            enable(w,idle and self.connected)
        self.local_bits_box.configure(state="readonly" if (idle and bool(self.local_bits)) else "disabled")
        enable(self.rescan_bits_btn,idle)
        enable(self.choose_btn,idle)
        enable(self.copy_local_btn,idle and self.valid_bit and self.path is not None and not is_in_local_bit_dirs(self.path,self.launch_dir))
        enable(self.test_btn,idle)
        enable(self.rb_tftp,idle)
        enable(self.rb_uart,idle)
        enable(self.builtin_chk,idle)
        enable(self.ip_box,idle)
        enable(self.refresh_ip_btn,idle)
        enable(self.tftp_port_entry,idle and not self.tftp_builtin.get())
        enable(self.dhcp_chk,idle)
        enable(self.board_ip_entry,idle and not self.tftp_dhcp.get())
        enable(self.net_check_btn,idle and self.connected)
        enable(self.upload_btn,idle and self.connected and self.path is not None)
        enable(self.verify_btn,idle and self.connected and self.path is not None)
        enable(self.program_btn,idle and self.connected and self.valid_bit)
        enable(self.deploy_btn,idle and self.connected and self.valid_bit)
        enable(self.boot_btn,idle and self.connected)
        can_cancel=(self.busy in ("upload","net_check") or (self.busy=="deploy" and self.phase in (None,"upload","upload_tftp")))
        for w in self.ssh_widgets:enable(w,idle)
        enable(self.cancel_btn,can_cancel and not self.session.cancel.is_set())
        if self.clock_window is not None and self.clock_window.win.winfo_exists():
            self.clock_window.sync()
        if self.reset_window is not None and self.reset_window.win.winfo_exists():
            self.reset_window.sync()
        if self.mio_window is not None and self.mio_window.win.winfo_exists():
            self.mio_window.sync()
        if self.axi_window is not None and self.axi_window.win.winfo_exists():
            self.axi_window.sync()
        if self.dt_window is not None and self.dt_window.win.winfo_exists():
            self.dt_window.sync()
        if self.driver_window is not None and self.driver_window.win.winfo_exists():
            self.driver_window.sync()

    def storage_error(self,exc):
        self.experiment_label.set("ОШИБКА ХРАНЕНИЯ: "+str(exc)+" | "+self.experiment.id)
        if not self.storage_failed:
            self.storage_failed=True
            messagebox.showerror("KonSol: автосохранение",f"Не все данные сохранены. Проверьте диск и права доступа.\n{exc}\nДанные UART остаются в памяти до закрытия; сохраните копию.")
    def record_event(self,kind,**details):
        try:self.experiment.event(kind,**details)
        except OSError as exc:self.storage_error(exc)
    def open_experiment(self):
        try:open_folder(self.experiment.path)
        except OSError as exc:messagebox.showerror("Папка эксперимента",str(exc))
    def new_experiment(self):
        if self.busy:return
        if not messagebox.askyesno("Новый эксперимент","Создать отдельную папку? Старые файлы останутся без изменений."):
            return
        if self.storage_failed:
            messagebox.showwarning("Автосохранение","Сначала сохраните копию текущего журнала в Clock Inspector.")
            return
        try:
            self.experiment.refresh_report()
            exp=Experiment(self.launch_dir)
        except (OSError,ValueError) as exc:
            messagebox.showerror("Новый эксперимент",str(exc));return
        self.experiment=exp
        self.experiment_label.set("Эксперимент: "+exp.id)
        self.storage_failed=False
        self.log=[]
        self.term.configure(state="normal");self.term.delete("1.0","end");self.term.configure(state="disabled")
        self.record_event("new_experiment", mode=self.mode)
        if self.clock_window is not None and self.clock_window.win.winfo_exists():
            self.clock_window.win.destroy()
            self.clock_window=None
            self.open_clock()
        if self.reset_window is not None and self.reset_window.win.winfo_exists():
            self.reset_window.win.destroy()
            self.reset_window=None
            self.open_reset()
        if self.mio_window is not None and self.mio_window.win.winfo_exists():
            self.mio_window.win.destroy()
            self.mio_window=None
            self.open_mio()
        if self.axi_window is not None and self.axi_window.win.winfo_exists():
            self.axi_window.win.destroy()
            self.axi_window=None
            self.open_axi()
        if self.explorer_open():
            self.explorer.win.destroy()
            self.explorer=None
        if self.dt_window is not None and self.dt_window.win.winfo_exists():
            self.dt_window.win.destroy()
            self.dt_window=None
            self.open_dt()
        if self.driver_window is not None and self.driver_window.win.winfo_exists():
            self.driver_window.win.destroy()
            self.driver_window=None
            self.open_driver()
        if self.contract_window is not None and self.contract_window.win.winfo_exists():
            self.contract_window.win.destroy()
            self.contract_window=None

    def append(self,s):
        self.log.append(s)
        try:self.experiment.append_uart(s)
        except OSError as exc:self.storage_error(exc)
        self.term.configure(state="normal")
        self.term.insert("end",s.replace("\r\n","\n").replace("\r",""))
        if not self.term.tag_ranges("sel"):self.term.see("end")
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
                    self.record_event("connect" if value else "disconnect")
                    self.state.set("COM подключён" if value else "COM отключён")
                elif kind=="mode":
                    self.mode=value
                    self.record_event("mode", mode=value)
                    self.mode_label.set("Режим: "+{"uboot":"U-Boot","linux-root":"Linux / root","linux-login":"Linux / вход","unknown":"неизвестен / переход"}[value])
                    if self.state.get().startswith(("Перезапуск отправлен","Linux запускается","FPGA прошита, Linux запускается")) and value!="unknown":
                        self.state.set("Приглашение получено: "+self.mode_label.get().removeprefix("Режим: "))
                elif kind=="milestone":
                    details=dict(value);name=details.pop("kind")
                    self.record_event(name,**details)
                elif kind=="phase":
                    self.phase=value
                    label=PHASE_LABELS.get(value,value)
                    self.state.set(label)
                    self.progress_text.set(label)
                elif kind=="reset_progress":
                    if self.reset_window is not None and self.reset_window.win.winfo_exists():
                        n,total=value
                        self.reset_window.status.set(f"Чтение SLCR: {n}/{total}")
                elif kind=="reset_snapshot":
                    if self.reset_window is not None and self.reset_window.win.winfo_exists():
                        self.reset_window.live_snapshot(value)
                    else:
                        try:self.experiment.capture_reset(value)
                        except (OSError,ValueError) as exc:self.storage_error(exc)
                elif kind=="mio_progress":
                    if self.mio_window is not None and self.mio_window.win.winfo_exists():
                        n,total=value
                        self.mio_window.status.set(f"Чтение MIO / GPIO: {n}/{total}")
                elif kind=="mio_snapshot":
                    if self.mio_window is not None and self.mio_window.win.winfo_exists():
                        self.mio_window.live_snapshot(value)
                    else:
                        try:self.experiment.capture_mio(value)
                        except (OSError,ValueError) as exc:self.storage_error(exc)
                elif kind=="axi_snapshot":
                    if self.axi_window is not None and self.axi_window.win.winfo_exists():
                        self.axi_window.live_snapshot(value)
                    else:
                        try:self.experiment.capture_axi(value)
                        except (OSError,ValueError) as exc:self.storage_error(exc)
                elif kind=="driver_snapshot":
                    if self.driver_window is not None and self.driver_window.win.winfo_exists():
                        self.driver_window.live_snapshot(value)
                    else:
                        try:self.experiment.capture_driver(value)
                        except (OSError,ValueError) as exc:self.storage_error(exc)
                elif kind=="dt_snapshot":
                    if self.dt_window is not None and self.dt_window.win.winfo_exists():
                        self.dt_window.live_snapshot(value)
                    else:
                        try:self.experiment.capture_dt(value)
                        except (OSError,ValueError) as exc:self.storage_error(exc)
                    if self.explorer_open():
                        self.explorer.show(value,"SSH")
                elif kind=="clock_progress":
                    if self.clock_window is not None and self.clock_window.win.winfo_exists():
                        n,total=value
                        self.clock_window.status.set(f"Чтение SLCR: {n}/{total}")
                elif kind=="clock_snapshot":
                    if self.clock_window is not None and self.clock_window.win.winfo_exists():
                        self.clock_window.live_snapshot(value)
                    else:
                        try:self.experiment.capture(value)
                        except (OSError,ValueError) as exc:self.storage_error(exc)
                elif kind=="error":
                    if self.cycle:self.cycle.failed=True
                    self.record_event("error", action=self.busy, message=value)
                    if self.busy=="reset_capture" and self.reset_window is not None and self.reset_window.win.winfo_exists():
                        self.reset_window.status.set("STOP: "+value+"; предыдущий снимок сохранён")
                    if self.busy=="mio_capture" and self.mio_window is not None and self.mio_window.win.winfo_exists():
                        self.mio_window.status.set("STOP: "+value+"; предыдущий снимок сохранён")
                    if self.busy in ("axi_capture","axi_ssh_capture") and self.axi_window is not None and self.axi_window.win.winfo_exists():
                        self.axi_window.status.set("STOP: "+value+("; SSH-снимок не принят" if self.busy=="axi_ssh_capture" else "; завершённые секции сохранены, если были получены"))
                    if self.busy=="driver_ssh_capture" and self.driver_window is not None and self.driver_window.win.winfo_exists():
                        self.driver_window.status.set("STOP: "+value+"; предыдущий снимок сохранён")
                    if self.busy=="dt_ssh_capture" and self.explorer_open():
                        self.explorer.note.config(text="Ошибка SSH. Предыдущий снимок сохранён. Подробности в журнале.")
                    if self.busy=="dt_ssh_capture" and self.dt_window is not None and self.dt_window.win.winfo_exists():
                        self.dt_window.status.set("STOP: "+value+"; предыдущий снимок сохранён")
                    if self.busy=="clock_capture" and self.clock_window is not None and self.clock_window.win.winfo_exists():
                        self.clock_window.status.set("STOP: "+value+"; предыдущий снимок сохранён")

                    if self.busy in ("ssh_probe","axi_ssh_capture","dt_ssh_capture","driver_ssh_capture"):self.ssh_hint.set("STOP: "+value)
                    self.state.set("STOP — проверить SSH" if self.busy in ("ssh_probe","axi_ssh_capture","dt_ssh_capture","driver_ssh_capture") else "STOP — проверить UART")
                    self.progress_text.set("Ошибка: "+value)
                    self.append("\n[Ошибка] "+value+"\n")
                elif kind=="progress":
                    n,total,t=value
                    self.progress.set(100*n/max(total,1))
                    self.progress_text.set(f"{n:,} / {total:,} байт · {100*n/max(total,1):.1f}%\n{t:.1f} с · {n/max(t,.001)/1024:.1f} КиБ/с")
                elif kind=="result":
                    if self.busy in ("probe","dtb_stage","net_check") and self.mode=="uboot":
                        self.append("\n[KonSol] "+value+" • U-Boot готов к вводу\n")
                    self.record_event("result", action=self.busy, message=value)
                    if self.busy in ("ssh_probe","axi_ssh_capture","dt_ssh_capture","driver_ssh_capture"):self.ssh_hint.set(value)
                    self.state.set(value)
                    self.progress_text.set(value)
                elif kind=="done":
                    self.record_event("done", action=value)
                    self.busy=None
                    self.phase=None
                    if self.cycle:self.advance_cycle(value)
                self.sync()
        except Empty:
            pass
        self.root.after(40,self.poll)

    def save(self):
        # Explicit user-selected export. The automatic experiment log is not replaced.
        p=filedialog.asksaveasfilename(parent=self.root,initialdir=str(self.experiment.logs),
            defaultextension=".txt",initialfile="console-monitor.txt",filetypes=[("Текст","*.txt"),("Все файлы","*.*")])
        if not p:return
        try:
            if Path(p).resolve() == self.experiment.log_path.resolve():
                messagebox.showwarning("Журнал","Выберите другое имя: автоматический журнал не перезаписывается.")
                return
            Path(p).write_bytes("".join(self.log).encode("utf-8"))
            paths.remember(p)
            messagebox.showinfo("Журнал",p)
        except OSError as exc:messagebox.showerror("Журнал",str(exc))

    def clear(self):
        # Clear only display, never destroy evidence or the recovery buffer.
        self.term.configure(state="normal")
        self.term.delete("1.0","end")
        self.term.configure(state="disabled")

    def close(self):
        if getattr(self,"editor",None) and self.editor.win.winfo_exists() and not self.editor.confirm():return
        if self.busy:
            messagebox.showinfo("Операция","Дождитесь окончания операции; загрузку можно остановить.")
            return
        if self.storage_failed and not messagebox.askyesno("Автосохранение","Есть ошибка хранения. Закрыть программу? Несохранённый журнал в памяти будет потерян."):
            return
        try:self.experiment.refresh_report()
        except (OSError,ValueError) as exc:
            self.storage_error(exc)
            if not messagebox.askyesno("KonSol","Итоговый отчёт не обновлён. Закрыть программу?"):
                return
        self.session.submit("shutdown")
        self.session.thread.join(timeout=1)
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk()
    try:App(root)
    except OSError as exc:
        messagebox.showerror("KonSol",f"Не удалось создать каталог эксперимента рядом с программой. Выберите доступную для записи папку.\n{exc}")
        root.destroy()
    else:root.mainloop()
