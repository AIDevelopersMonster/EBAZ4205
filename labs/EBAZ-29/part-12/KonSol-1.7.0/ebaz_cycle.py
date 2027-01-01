"""Sequential acquisition. No device operations beyond existing inspector actions."""
from pathlib import Path
from uuid import uuid4
import ebaz_contract as c

def readiness(connected,mode):
    if not connected:return "UART отключён"
    if mode=="linux-root":return "UART готов • Linux root"
    if mode=="uboot":return "UART готов • U-Boot • для полного цикла нужен Linux root"
    if mode=="linux-login":return "UART • войдите в Linux как root"
    return "UART • ждём приглашение. В свободной оболочке Linux нажмите Enter"

def entries(e,k):
    return e.entries if k=="clock" else getattr(e,k+"_entries")

class Cycle:
    def __init__(self,e,profile,design,hz):
        self.e=e
        self.profile=profile
        self.design=c.validate_design(design)
        self.hz=c.clock.reference_hz(hz)
        self.id=uuid4().hex[:10]
        self.keys=list(c.LOADERS)
        self.start={k:len(entries(e,k)) for k in self.keys}
        self.inputs={}
        self.cancelled=False
        self.failed=False
        self.step=0

    def command(self):
        k=self.keys[self.step]
        if k=="clock":return ("clock_capture","linux-root",self.hz)
        if k in ("reset","mio"):return (k+"_capture","linux-root")
        return (k+"_ssh_capture",*self.profile)

    def finish_step(self,action):
        if self.failed or action!=self.command()[0]:
            raise ValueError("Цикл остановлен. Полученные снимки сохранены отдельно.")
        k=self.keys[self.step]
        rows=entries(self.e,k)
        if len(rows)!=self.start[k]+1:raise ValueError("Нет нового снимка "+k)
        row=rows[-1]
        path=self.e.path/row["snapshot"]
        if c.digest(path.read_bytes())!=row["sha256"]:raise ValueError("SHA256: "+k)
        snap=c.LOADERS[k](path)
        if snap["source"]!="Live Linux root":raise ValueError("Нужен Linux root")
        self.inputs[k]=snap
        self.step+=1
        if self.cancelled:
            raise ValueError(f"Остановлено после {self.step}/6. Снимки сохранены отдельно. Контракт не создан.")
        if self.step==6:
            return c.evaluate(self.inputs,self.design,"Capture All "+self.id+" / "+self.e.id+" | sequential UART + SSH, same board and boot not independently verified")
