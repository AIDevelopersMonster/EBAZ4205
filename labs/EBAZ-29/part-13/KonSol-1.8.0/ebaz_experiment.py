"""Local, append-only hardware evidence and automatically regenerated reports."""
from datetime import datetime, timezone
from pathlib import Path
from hashlib import sha256
from uuid import uuid4
import json
import os
import subprocess
import sys
import tempfile

from ebaz_clock import raw_values, register_details, clocks, reference_hz, report

VERSION = "1.8.0"


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def json_text(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def atomic_text(path, text):
    """Keep prior completed manifest/report if writing a replacement fails."""
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix="."+path.name+".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def unique_text(directory, stem, suffix, text):
    """Create a new immutable-named export, without asking for a path."""
    directory = Path(directory)
    path = directory / (stem + "-" + uuid4().hex[:8] + suffix)
    if path.exists():
        raise FileExistsError(path)
    atomic_text(path, text)
    return path


def register_comparison(before, after):
    """All 44 words, all changed named/special fields and the reserved residue."""
    old, new = register_details(before), register_details(after)
    rows = []
    for a,b in zip(old,new):
        fields = []
        for f,g in zip(a["fields"],b["fields"]):
            if f["value"] != g["value"]:
                bits = str(f["hi"]) if f["hi"] == f["lo"] else f'{f["hi"]}:{f["lo"]}'
                fields.append({"field":f'{f["name"]}[{bits}]',
                               "before":f["value"],"after":g["value"]})
        if a["reserved_value"] != b["reserved_value"]:
            fields.append({"field":"other reserved (mask "+a["reserved_mask"]+")",
                           "before":a["reserved_value"],"after":b["reserved_value"]})
        rows.append({"address":a["address"],"name":a["name"],"before":a["value"],
                     "after":b["value"],"xor":a["value"]^b["value"],"fields":fields})
    return rows


def clock_changes(before, after):
    old = {x.name:x for x in clocks(before)}
    result = []
    if reference_hz(before["ps_clk_hz"]) != reference_hz(after["ps_clk_hz"]):
        result.append("PS_CLK nominal differs; rate changes are not exclusively register changes.")
    def fmt(c):
        return ("—" if c.mhz is None else f"{c.mhz:.3f} MHz") + f" / {c.state} / {c.source}"
    for c in clocks(after):
        prev=old[c.name]
        if (prev.mhz,prev.state,prev.source) != (c.mhz,c.state,c.source):
            result.append(f"{c.name}: {fmt(prev)} → {fmt(c)}")
    return result


def comparison_report(before, after):
    rows=register_comparison(before,after)
    changed=[r for r in rows if r["xor"]]
    lines=[f"Изменено {len(changed)}/44; совпадает {44-len(changed)}/44."]
    for r in changed:
        lines.append(f'{r["address"]} {r["name"]}: 0x{r["before"]:08X} → 0x{r["after"]:08X}; XOR 0x{r["xor"]:08X}')
        lines.extend(f'  {f["field"]}: {f["before"]} → {f["after"]}' for f in r["fields"])
    lines.append("Расчётные частоты / источники / состояния:")
    lines.extend(clock_changes(before, after) or ["Совпадают."])
    return "\n".join(lines)+"\n"


def open_folder(path):
    path = str(Path(path).resolve())
    if sys.platform == "win32":
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class Experiment:
    """One local directory per run. A failed report never destroys captured JSON."""
    def __init__(self, app_dir):
        self.root=Path(app_dir).resolve()
        self.bit_dir=self.root/"bit"
        self.bit_dir.mkdir(parents=True, exist_ok=True)
        self.id=datetime.now(timezone.utc).strftime("clock-%Y%m%dT%H%M%SZ-")+uuid4().hex[:8]
        self.path=self.root/"experiments"/self.id
        self.path.mkdir(parents=True,exist_ok=False)
        self.snapshots=self.path/"snapshots"
        self.reports=self.path/"reports"
        self.logs=self.path/"logs"
        for directory in (self.snapshots,self.reports,self.logs):
            directory.mkdir()
        self.log_path=self.logs/"console.txt"
        self.log_path.touch(exist_ok=False)
        self.events_path=self.logs/"actions.jsonl"
        self.events_path.touch(exist_ok=False)
        self.started=utc_now()
        self.stage="initial"
        self.entries=[]
        self.contract_entries=[]
        self.mio_entries=[]
        self.mio_last=None
        self.mio_previous=None
        self.driver_entries=[]
        self.driver_last=None
        self.driver_previous=None
        self.dt_entries=[]
        self.dt_last=None
        self.dt_previous=None
        self.axi_entries=[]
        self.axi_last=None
        self.axi_previous=None
        self.reset_entries=[]
        self.reset_last=None
        self.reset_previous=None
        self.last_snapshot=None
        self.previous_snapshot=None
        self.events=[]
        self._summaries()

    def append_uart(self, text):
        with self.log_path.open("a",encoding="utf-8",newline="") as handle:
            handle.write(text)

    def event(self, kind, **details):
        obj={"time":utc_now(),"kind":kind,**details}
        with self.events_path.open("a",encoding="utf-8",newline="\n") as handle:
            handle.write(json.dumps(obj,ensure_ascii=False)+"\n")
        self.events.append(obj)
        if kind in ("connect","disconnect","reboot"):
            self.stage="initial"
        elif kind in ("ddr_loaded","pcap_done","linux_boot_started"):
            self.stage=kind

    def label(self,mode):
        # Label only refers to last managed operation, not a proven boot origin.
        if mode=="Live U-Boot":
            return {"ddr_loaded":"uboot-after-ddr","pcap_done":"uboot-after-pcap",
                    "linux_boot_started":"uboot","initial":"uboot-initial"}[self.stage]
        if mode=="Live Linux root":
            return "linux-after-boot" if self.stage=="linux_boot_started" else "linux-root"
        raise ValueError("Only live hardware captures enter the experiment sequence")

    def capture(self,snap):
        raw_values(snap)
        label=self.label(snap["source"])
        index=len(self.entries)+1
        name=f"{index:02d}-{label}"
        path=self.snapshots/(name+".json")
        text=json_text(snap)
        if path.exists():
            raise FileExistsError(path)
        atomic_text(path,text)
        entry={"index":index,"label":label,"source":snap["source"],
               "captured_at":snap["captured_at"],"ps_clk_hz":snap["ps_clk_hz"],
               "snapshot":path.relative_to(self.path).as_posix(),
               "sha256":sha256(path.read_bytes()).hexdigest(),
               "report":f"reports/{name}.txt","last_managed_stage":self.stage}
        previous=self.last_snapshot
        self.entries.append(entry)
        self.previous_snapshot=previous
        self.last_snapshot=snap
        # Keep the raw file even if disk fills during secondary report generation.
        self._summaries()
        return path,previous

    def capture_reset(self,snap):
        from ebaz_reset import raw_values
        raw_values(snap)
        label=self.label(snap["source"])
        index=len(self.reset_entries)+1
        name=f"reset-{index:02d}-{label}"
        path=self.snapshots/(name+".json")
        if path.exists(): raise FileExistsError(path)
        atomic_text(path,json_text(snap))
        self.reset_entries.append({"index":index,"label":label,"source":snap["source"],
            "captured_at":snap["captured_at"],"snapshot":path.relative_to(self.path).as_posix(),
            "sha256":sha256(path.read_bytes()).hexdigest(),"report":f"reports/{name}.txt",
            "last_managed_stage":self.stage})
        self.reset_previous=self.reset_last
        self.reset_last=snap
        self._summaries()
        return path,self.reset_previous

    def _reset_summaries(self):
        import ebaz_reset as reset
        sections=["KonSol v"+VERSION+" — Reset Inspector","Эксперимент: "+self.id,
                  "Только чтение. Снимки неатомарны; снятый сброс не доказывает работоспособность.",
                  "REBOOT_STATUS изменяем программно. Причины не гарантированно полны.",
                  "Снимков: "+str(len(self.reset_entries))]
        previous=None
        for entry in self.reset_entries:
            path=self.path/entry["snapshot"]
            if sha256(path.read_bytes()).hexdigest()!=entry["sha256"]:
                raise ValueError("Reset JSON SHA256 mismatch: "+entry["snapshot"])
            snap=reset.load_snapshot(path)
            sections.extend(["",entry["snapshot"],"SHA256 "+entry["sha256"]])
            value=reset.report(snap)
            if previous is not None:
                delta=reset.comparison_report(previous,snap)
                sections.append(delta)
                value+="\nСРАВНЕНИЕ\n"+delta
            else: sections.append("Первый живой снимок — база.")
            atomic_text(self.path/entry["report"],value)
            previous=snap
        atomic_text(self.reports/"reset-experiment-report.txt","\n".join(sections)+"\n")

    def capture_mio(self,snap):
        from ebaz_mio import raw_values
        raw_values(snap)
        label=self.label(snap["source"])
        index=len(self.mio_entries)+1
        name=f"mio-{index:02d}-{label}"
        path=self.snapshots/(name+".json")
        if path.exists(): raise FileExistsError(path)
        atomic_text(path,json_text(snap))
        self.mio_entries.append({"index":index,"label":label,"source":snap["source"],
            "captured_at":snap["captured_at"],"snapshot":path.relative_to(self.path).as_posix(),
            "sha256":sha256(path.read_bytes()).hexdigest(),"report":f"reports/{name}.txt",
            "last_managed_stage":self.stage})
        self.mio_previous=self.mio_last
        self.mio_last=snap
        self._summaries()
        return path,self.mio_previous

    def _mio_summaries(self):
        import ebaz_mio as mio
        sections=["KonSol v"+VERSION+" — MIO / EMIO Inspector","Эксперимент: "+self.id,
                  "Только чтение. Снимки неатомарны; mux не доказывает физическое подключение.",
                  "EMIO GPIO — только состояние PS; PL routing unknown.",
                  "Снимков: "+str(len(self.mio_entries))]
        previous=None
        for entry in self.mio_entries:
            path=self.path/entry["snapshot"]
            if sha256(path.read_bytes()).hexdigest()!=entry["sha256"]:
                raise ValueError("MIO JSON SHA256 mismatch: "+entry["snapshot"])
            snap=mio.load_snapshot(path)
            sections.extend(["",entry["snapshot"],"SHA256 "+entry["sha256"]])
            value=mio.report(snap)
            if previous is not None:
                delta=mio.comparison_report(previous,snap)
                sections.append(delta)
                value+="\nСРАВНЕНИЕ\n"+delta
            else: sections.append("Первый живой снимок — база.")
            atomic_text(self.path/entry["report"],value)
            previous=snap
        atomic_text(self.reports/"mio-experiment-report.txt","\n".join(sections)+"\n")

    def capture_axi(self,snap):
        from ebaz_axi import raw_values
        raw_values(snap)
        label=self.label(snap["source"])
        index=len(self.axi_entries)+1
        name=f"axi-{index:02d}-{label}"
        path=self.snapshots/(name+".json")
        if path.exists(): raise FileExistsError(path)
        atomic_text(path,json_text(snap))
        self.axi_entries.append({"index":index,"label":label,"source":snap["source"],
            "captured_at":snap["captured_at"],"snapshot":path.relative_to(self.path).as_posix(),
            "sha256":sha256(path.read_bytes()).hexdigest(),"report":f"reports/{name}.txt",
            "last_managed_stage":self.stage})
        self.axi_previous=self.axi_last
        self.axi_last=snap
        self._summaries()
        return path,self.axi_previous

    def _axi_summaries(self):
        import ebaz_axi as axi
        sections=["KonSol v"+VERSION+" — AXI / Address Map Inspector","Эксперимент: "+self.id,
                  "Только чтение метаданных; снимки неатомарны.",
                  "Декларации и ресурсы не доказывают ответ AXI.",
                  "Снимков: "+str(len(self.axi_entries))]
        previous=None
        for entry in self.axi_entries:
            path=self.path/entry["snapshot"]
            if sha256(path.read_bytes()).hexdigest()!=entry["sha256"]:
                raise ValueError("AXI JSON SHA256 mismatch: "+entry["snapshot"])
            snap=axi.load_snapshot(path)
            sections.extend(["",entry["snapshot"],"SHA256 "+entry["sha256"]])
            value=axi.report(snap)
            if previous is not None:
                delta=axi.comparison_report(previous,snap)
                sections.append(delta)
                value+="\nСРАВНЕНИЕ\n"+delta
            else: sections.append("Первый живой снимок — база.")
            atomic_text(self.path/entry["report"],value)
            previous=snap
        atomic_text(self.reports/"axi-experiment-report.txt","\n".join(sections)+"\n")

    def capture_dt(self,snap):
        import ebaz_dt as dt
        dt.validate(snap)
        label=self.label(snap["source"])
        index=len(self.dt_entries)+1
        name=f"dt-{index:02d}-{label}"
        path=self.snapshots/(name+".json")
        if path.exists():raise FileExistsError(path)
        atomic_text(path,json_text(snap))
        self.dt_entries.append({"index":index,"label":label,"source":snap["source"],
            "captured_at":snap["captured_at"],"snapshot":path.relative_to(self.path).as_posix(),
            "sha256":sha256(path.read_bytes()).hexdigest(),"report":f"reports/{name}.txt",
            "last_managed_stage":self.stage})
        self.dt_previous=self.dt_last;self.dt_last=snap
        self._summaries()
        return path,self.dt_previous

    def _dt_summaries(self):
        import ebaz_dt as dt
        sections=["KonSol v"+VERSION+" — Device Tree Inspector","Эксперимент: "+self.id,
                  "Только метаданные; снимки неатомарны; DT не доказывает наличие аппаратуры.",
                  "Снимков: "+str(len(self.dt_entries))]
        previous=None
        for entry in self.dt_entries:
            p=self.path/entry["snapshot"]
            if sha256(p.read_bytes()).hexdigest()!=entry["sha256"]:raise ValueError("DT JSON SHA256 mismatch: "+entry["snapshot"])
            snap=dt.read_snapshot(p)
            sections.extend(["",entry["snapshot"],"SHA256 "+entry["sha256"]])
            value=dt.report(snap)
            if previous is not None:
                delta=dt.comparison_report(previous,snap);sections.append(delta);value+="\nСРАВНЕНИЕ\n"+delta
            else:sections.append("Первый живой снимок — база.")
            atomic_text(self.path/entry["report"],value)
            previous=snap
        atomic_text(self.reports/"dt-experiment-report.txt","\n".join(sections)+"\n")

    def capture_driver(self,snap):
        import ebaz_driver as dr
        dr.validate(snap)
        label=self.label(snap["source"])
        index=len(self.driver_entries)+1
        name=f"driver-{index:02d}-{label}"
        path=self.snapshots/(name+".json")
        if path.exists():raise FileExistsError(path)
        atomic_text(path,json_text(snap))
        self.driver_entries.append({"index":index,"label":label,"source":snap["source"],
            "captured_at":snap["captured_at"],"snapshot":path.relative_to(self.path).as_posix(),
            "sha256":sha256(path.read_bytes()).hexdigest(),"report":f"reports/{name}.txt",
            "last_managed_stage":self.stage})
        self.driver_previous=self.driver_last;self.driver_last=snap
        self._summaries()
        return path,self.driver_previous

    def _driver_summaries(self):
        import ebaz_driver as dr
        sections=["KonSol v"+VERSION+" — Driver Inspector","Эксперимент: "+self.id,
                  "Только метаданные; снимки неатомарны; sysfs не доказывает физический отклик IP.",
                  "Снимков: "+str(len(self.driver_entries))]
        previous=None
        for entry in self.driver_entries:
            p=self.path/entry["snapshot"]
            if sha256(p.read_bytes()).hexdigest()!=entry["sha256"]:raise ValueError("Driver JSON SHA256 mismatch: "+entry["snapshot"])
            snap=dr.read_snapshot(p)
            sections.extend(["",entry["snapshot"],"SHA256 "+entry["sha256"]])
            value=dr.report(snap)
            if previous is not None:
                delta=dr.comparison_report(previous,snap);sections.append(delta);value+="\nСРАВНЕНИЕ\n"+delta
            else:sections.append("Первый живой снимок — база.")
            atomic_text(self.path/entry["report"],value)
            previous=snap
        atomic_text(self.reports/"driver-experiment-report.txt","\n".join(sections)+"\n")

    def save_contract(self,result):
        from ebaz_contract import verify,report
        verify(result)
        p=unique_text(self.reports,"hardware-contract",".json",json_text(result))
        q=unique_text(self.reports,"hardware-contract",".txt",report(result))
        entry={"snapshot":p.relative_to(self.path).as_posix(),
               "report":q.relative_to(self.path).as_posix(),
               "sha256":sha256(p.read_bytes()).hexdigest(),
               "report_sha256":sha256(q.read_bytes()).hexdigest(),
               "content_sha256":result["content_sha256"]}
        self.contract_entries.append(entry)
        self.event("contract_saved",**entry)
        self._summaries()
        return p,q

    def refresh_report(self):
        self._summaries()

    def _summaries(self):
        from ebaz_clock import load_snapshot
        sections=["KonSol EBAZ Loader "+VERSION+" — Clock Inspector",
                  "Эксперимент: "+self.id,"Начало UTC: "+self.started,
                  "Снимки последовательно прочитаны, не атомарно. Частоты расчётные.",
                  "Имена этапов отражают последнюю успешную штатную операцию в GUI, не гарантируют состав PL.",
                  "Только чтение SLCR. Функциональные испытания отдельно, UART + SSH: logs/console.txt.",
                  "Лог операций: logs/actions.jsonl. Он может содержать локальные сетевые сведения.",
                  "Снимков: "+str(len(self.entries)),""]
        previous=None
        for entry in self.entries:
            raw_path=self.path/entry["snapshot"]
            if sha256(raw_path.read_bytes()).hexdigest()!=entry["sha256"]:
                raise ValueError("Captured JSON no longer matches recorded SHA256: "+entry["snapshot"])
            snap=load_snapshot(raw_path)
            title=f'{entry["index"]:02d} {entry["label"]} | {entry["captured_at"]}'
            sections.extend([title,entry["snapshot"],"SHA256 "+entry["sha256"]])
            value=report(snap)
            if previous is not None:
                delta=comparison_report(previous,snap)
                sections.append(delta)
                value+="\nСРАВНЕНИЕ С ПРЕДЫДУЩИМ ЖИВЫМ СНИМКОМ\n"+delta
            else:
                sections.append("Первый живой снимок — база.")
            atomic_text(self.path/entry["report"],value)
            previous=snap
        sections.extend(["", "Штатные операции (зафиксированные результаты):"])
        for event in self.events:
            kind=event["kind"]
            if kind in ("ddr_loaded","pcap_done","linux_boot_started","reboot","error"):
                meta="; ".join(f"{k}={v}" for k,v in event.items() if k not in ("kind","time"))
                sections.append(f'{event["time"]} | {kind} | {meta}')
        sections.append("После последнего чтения UART/операции продолжают записываться отдельно. Функциональный PASS автоматически не присваивается.")
        atomic_text(self.reports/"experiment-report.txt","\n".join(sections)+"\n")
        self._reset_summaries()
        self._mio_summaries()
        self._axi_summaries()
        self._dt_summaries()
        self._driver_summaries()
        atomic_text(self.path/"manifest.json",json_text({
            "schema":"konsol-experiment-v1","version":VERSION,"experiment_id":self.id,
            "started_at":self.started,"captures":self.entries,
            "contracts":self.contract_entries,
            "driver_captures":self.driver_entries,"driver_report":"reports/driver-experiment-report.txt",
            "dt_captures":self.dt_entries,"dt_report":"reports/dt-experiment-report.txt",
            "axi_captures":self.axi_entries,"axi_report":"reports/axi-experiment-report.txt",
            "mio_captures":self.mio_entries,"mio_report":"reports/mio-experiment-report.txt",
            "reset_captures":self.reset_entries,"reset_report":"reports/reset-experiment-report.txt",
            "console_log":"logs/console.txt","uart_log":"logs/console.txt","operation_log":"logs/actions.jsonl",
            "report":"reports/experiment-report.txt"}))
