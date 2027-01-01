from datetime import datetime
import json
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText
import ebaz_gic as core
import ebaz_ssh

class GIC:
    def __init__(self, app):
        self.app = app
        w = self.win = tk.Toplevel(app.root)
        w.title('KonSol v1.8.0  |  GIC Inspector')
        w.geometry('1050x680')
        w.minsize(880,560)
        self.running = False
        w.protocol('WM_DELETE_WINDOW', self.close)
        tk.Label(w,text='KonSol    /    GIC Inspector       •       Zynq-7010     /     EBAZ-29.11',
                 bg='#11283f',fg='white',font=('Segoe UI',15,'bold'),anchor='w',padx=16,pady=12).pack(fill='x')
        bar = ttk.Frame(w)
        bar.pack(fill='x',padx=10,pady=8)
        self.buttons=[]
        for name,fn in [('Снимок SSH',self.read),('Опыт CPU1 → возврат',lambda:self.read(True)),
                        ('Демо',self.demo),('Открыть TXT',self.open_file),('Копировать',self.copy)]:
            button=ttk.Button(bar,text=name,command=fn)
            button.pack(side='left',padx=3)
            self.buttons.append(button)
        self.status=tk.StringVar(value='Выберите «Снимок SSH» для чтения платы или «Демо» без подключения.')
        ttk.Label(w,textvariable=self.status,wraplength=850).pack(anchor='w',padx=15)
        self.route=tk.Label(w,text='eth0    /    SPI 22    →    GIC 54    →    Linux IRQ …',bg='#11283f',
                            fg='#81efdb',font=('Segoe UI',13,'bold'),pady=9)
        self.route.pack(fill='x',padx=12,pady=8)
        self.info=ttk.Label(w,text="GICD_ITARGETSR13    •    0xF8F01834    •    eth0 [23:16]")
        self.info.pack(anchor="w",padx=14,pady=4)
        self.phases=ttk.Treeview(w,columns=('stage','mask','reg','target','cpu0','cpu1'),show='headings',height=4)
        for key,title in zip(self.phases['columns'],['Этап','Маска Linux','0xF8F01834','Цель eth0','CPU0','CPU1']):
            self.phases.heading(key,text=title)
            self.phases.column(key,width=125,anchor='center')
        self.phases.pack(fill='x',padx=12)
        self.phases.bind('<<TreeviewSelect>>',self.render)
        book=ttk.Notebook(w)
        book.pack(fill='both',expand=True,padx=12,pady=10)
        grid=ttk.Frame(book)
        book.add(grid,text='Прерывания GIC   •   выберите этап выше')
        self.raw=ScrolledText(book,font=('Consolas',10),wrap='none',state='disabled')
        book.add(self.raw,text='Протокол SSH')
        self.rows=ttk.Treeview(grid,columns=('irq','id','type','name','cpu0','cpu1'),show='headings')
        for key,title in zip(self.rows['columns'],['Linux IRQ','GIC ID','Тип','Устройство','CPU0','CPU1']):
            self.rows.heading(key,text=title)
            self.rows.column(key,width=205 if key=='name' else 110,anchor='center')
        scroll=ttk.Scrollbar(grid,command=self.rows.yview)
        self.rows.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y')
        self.rows.pack(fill='both',expand=True)
        self.rows.tag_configure('eth',background='#b7f1df',foreground='#102a40')
        self.text=''
        self.frames=[]

    def close(self):
        if not self.running:
            self.win.destroy()

    def copy(self):
        if self.text:
            self.win.clipboard_clear()
            self.win.clipboard_append(self.text)

    def demo(self):
        self.show((core.ROOT/'samples/gic.txt').read_text('ascii'),'ДЕМО • искусственные данные')

    def open_file(self):
        path=filedialog.askopenfilename(parent=self.win,initialdir=core.ROOT/'gic',filetypes=[('GIC','*.txt')])
        if path:
            try:
                from pathlib import Path
                self.show(Path(path).read_text(encoding='utf8'),'Файл • '+Path(path).name)
            except Exception as e:
                messagebox.showerror('GIC',str(e),parent=self.win)

    def show(self,text,label):
        self.frames=core.parse(text)
        self.text=text
        self.info.configure(text=core.describe(text)+"     |     GICD_ITARGETSR13 • eth0 [23:16]")
        self.status.set(label+'   |   '+core.verdict(self.frames))
        self.raw.configure(state='normal')
        self.raw.delete('1.0','end')
        self.raw.insert('end',text)
        self.raw.configure(state='disabled')
        self.phases.delete(*self.phases.get_children())
        for i,f in enumerate(self.frames):
            t={1:'CPU0',2:'CPU1',3:'CPU0 + CPU1'}.get(f['target'],'нет данных')
            self.phases.insert('','end',iid=str(i),values=(f['stage'],f['mask'],f['reg'],t,*f['rows'][f['irq']][3:]))
        self.phases.selection_set(str(len(self.frames)-1))
        self.render()

    def render(self,event=None):
        sel=self.phases.selection()
        if not sel:return
        f=self.frames[int(sel[0])]
        self.route.configure(text=f"eth0    •    SPI 22    →    GIC 54    →    Linux IRQ {f['irq']}    →    {self.phases.item(sel[0],'values')[3]}")
        self.rows.delete(*self.rows.get_children())
        for n,(g,name,kind,x,y) in f['rows'].items():
            self.rows.insert('','end',iid=str(n),values=(n,g,kind,name,x,y),tags=('eth',) if n==f['irq'] else ())
        self.rows.see(str(f['irq']))

    def read(self,test=False):
        if self.app.busy or self.running:
            return messagebox.showinfo('GIC','Дождитесь завершения текущей операции.',parent=self.win)
        try: profile=self.app.ssh_profile()
        except Exception as e:
            return messagebox.showerror('SSH',str(e),parent=self.win)
        if test and not messagebox.askyesno('Опыт eth0',f'{profile[0]} • временно изменить IRQ eth0 с маски 3 на 2 и вернуть 3?\nОставьте UART подключённым на случай потери SSH.',parent=self.win):
            return
        self.running=True
        self.app.busy='gic'
        self.app.sync()
        for b in self.buttons:b.configure(state='disabled')
        self.status.set('SSH • выполняется запрос… Показаны предыдущие данные.')
        result=queue.Queue()
        def worker():
            try:result.put(ebaz_ssh.run(*profile,core.script(test),timeout=30).decode('ascii','replace'))
            except Exception as e:result.put(e)
        threading.Thread(target=worker,daemon=True).start()
        def poll():
            if result.empty():
                self.win.after(100,poll)
                return
            self.app.busy=None
            self.app.sync()
            self.running=False
            for b in self.buttons:b.configure(state='normal')
            try:
                data=result.get()
                if isinstance(data,Exception):raise data
                folder=core.ROOT/'gic'
                folder.mkdir(exist_ok=True)
                path=folder/datetime.now().strftime('gic-%Y%m%d-%H%M%S-%f.txt')
                path.write_text(data,encoding='utf8')
                self.show(data,profile[0]+' • '+path.name)
                path.with_suffix('.json').write_text(json.dumps(dict(host=profile[0],result=core.verdict(self.frames),frames=self.frames),ensure_ascii=False,indent=2),encoding='utf8')
            except Exception as e:
                msg='Ошибка • данные на экране могут быть устаревшими.'
                if test:msg+=' Проверьте маску eth0 через UART.'
                self.status.set(msg)
                messagebox.showerror('GIC',msg+'\n'+str(e),parent=self.win)
        poll()
