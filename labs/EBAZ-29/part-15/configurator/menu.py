import json,os,sys,datetime,subprocess
from build import root,base,codec,dt,build
mods=json.loads((root/'modules.json').read_text())
nodes=codec.parse_blob(root.joinpath('base','ebaz4205-v1.2.dtb').read_bytes())[0]
labels='CAN0 CAN1 I²C1 SPI0 QSPI Flash-CS1 GEM1 SDIO1 USB0 USB1 UART0 SPI1 I²C0 RTC-PCF8563 PL-UARTLite PL-BRAM AXI-GPIO'.split()
keys=list(mods)
states=['резерв','disabled','okay']
orig={k:1 if dt.status(nodes,p)=='disabled' else 2 for k,p in mods.items()}
orig['axi_gpio']=0
current=orig.copy()
def switch(k,v):
    if v and k=='axi_gpio' and (current['bram'] or current['uartlite']):
        raise ValueError('Сначала перенесите PL-BRAM и PL-UARTLite в резерв.')
    if v and k in ('bram','uartlite') and current['axi_gpio']:
        raise ValueError('Для ETH125 эти блоки не подтверждены. Сначала уберите AXI-GPIO.')
    current[k]=v
    if k=='rtc' and v:current['i2c0']=max(v,current['i2c0'])
    if k=='i2c0':current['rtc']=min(current['rtc'],v)
def preset(mode):
    if mode==3:
        preset(2);switch('axi_gpio',2);return
    current.update({k:(0 if mode==2 or (mode==1 and orig[k]==1) else orig[k]) for k in keys})
def config():
    return dict(model='KonSol EBAZ4205 ETH125 v1.3-test'+(' GPIO' if current['axi_gpio'] else ''),include=[k for k in keys if current[k]],status={k:states[v] for k,v in current.items() if v and v!=orig[k]})
def save():
    name='v1.3-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    path=root/'profiles'/(name+'.json')
    path.write_text(json.dumps(config(),indent=2),encoding='utf8')
    r=build(name)
    return root/'out'/name,'PASS  •  узлов %d  •  clocks %d  •  %d байт'%(r['nodes'],r['clocks'],r['bytes'])
def restore(path):
    d=json.loads(path.read_text(encoding='utf-8-sig'))
    included=set(d['include'])
    if not included<=mods.keys() or not d.get('status',{}).keys()<=included:raise ValueError('Неизвестный модуль')
    x={k:(orig[k] or 2) if k in included else 0 for k in keys}
    for k,v in d.get('status',{}).items():
        if v not in states[1:]:raise ValueError(v)
        x[k]=states.index(v)
    if x['rtc']>x['i2c0']:raise ValueError('RTC требует I2C0')
    if x['axi_gpio'] and (x['uartlite'] or x['bram']):raise ValueError('Несовместимые модули PL')
    current.update(x)
def gui():
    import tkinter as tk
    from tkinter import ttk,messagebox,filedialog
    w=tk.Tk();w.title('KonSol  /  EBAZ-29.15  •  DT Configurator 0.2')
    tk.Label(w,text=' EBAZ4205    /    Device Tree     v1.2  →  v1.3-test',font=('Segoe UI',15,'bold'),bg='#10283d',fg='white',anchor='w',pady=8).pack(fill='x')
    top=ttk.Frame(w,padding=5);top.pack(fill='x')
    table=ttk.Frame(w,padding=6);table.pack(fill='both',expand=True)
    note=tk.StringVar()
    ttk.Label(w,textvariable=note,padding=6).pack(anchor='w')
    bottom=ttk.Frame(w,padding=6);bottom.pack(fill='x')
    rows={}
    def refresh():
        for k,(a,b,box,tag) in rows.items():
            v=current[k];a.set(bool(v));b.set(v==2)
            box.configure(state='normal' if v else 'disabled')
            tag.configure(text=states[v],foreground='#137257' if v==2 else '#984c12')
        note.set('В дереве %d узлов   •   В резерве %d   •   Изменено модулей %d   •   Базовые узлы защищены'%(len(nodes)+1-list(current.values()).count(0),list(current.values()).count(0),sum(current[k]!=orig[k] for k in keys)))
    def change(k,enable):
        a,b,*_=rows[k]
        try:switch(k,(2 if b.get() else 1) if enable else ((orig[k] or 2) if a.get() else 0))
        except ValueError as e:messagebox.showwarning('ETH125',str(e))
        refresh()
    for j,title in enumerate(['Модуль','Путь DT','v1.2','В DTS','Разрешить','Результат']):
        ttk.Label(table,text=title).grid(row=0,column=j,sticky='w',padx=6)
    for i,k in enumerate(keys,1):
        for j,t in enumerate([labels[i-1],mods[k],states[orig[k]]]):
            ttk.Label(table,text=t).grid(row=i,column=j,sticky='w',padx=6)
        a,b=tk.BooleanVar(),tk.BooleanVar()
        for j,var in enumerate([a,b]):
            box=ttk.Checkbutton(table,variable=var,command=lambda k=k,j=j:change(k,j))
            box.grid(row=i,column=3+j)
        tag=ttk.Label(table);tag.grid(row=i,column=5,sticky='w',padx=6)
        rows[k]=a,b,box,tag
    for m,t in enumerate(['Как в v1.2','Убрать disabled','Минимум 44','ETH125 + GPIO']):
        ttk.Button(top,text=t,command=lambda m=m:(preset(m),refresh())).pack(side='left',padx=3)
    def load():
        f=filedialog.askopenfilename(initialdir=root/'profiles',filetypes=[('Профиль','*.json')])
        if f:
            try:restore(type(root)(f));refresh()
            except Exception as e:messagebox.showerror('Профиль',str(e))
    def run():
        try:
            folder,msg=save()
            messagebox.showinfo('Проверка структуры',msg+'\n'+str(folder)+'\nПлата не изменялась.')
            if os.name=='nt':os.startfile(folder)
        except Exception as e:messagebox.showerror('Ошибка',str(e))
    ttk.Button(top,text='Открыть профиль…',command=load).pack(side='left')
    ttk.Label(bottom,text='ETH125  •  AXI GPIO  •  2 выхода LED  •  FCLK0  •  без IRQ').pack(side='left')
    ttk.Button(bottom,text='Сохранить и собрать DTS + DTB',command=run).pack(side='right')
    preset(2);refresh();w.mainloop()
if __name__=='__main__':gui()
