"""Local Tk smoke test. No SSH, no board, no serial port."""
import traceback
from pathlib import Path
from ebaz_explorer import Explorer

def check(condition, key):
    if not condition:
        raise RuntimeError(key)
def run():
    e=Explorer()
    errors=[]
    e.win.report_callback_exception=lambda *args:errors.append("".join(traceback.format_exception(*args)))
    try:
        e.win.update()
        check(e.path=="/pmu" and e.prop=="interrupt-parent","initial view")
        e.follow()
        e.win.update()
        check(e.path=="/amba/interrupt-controller@f8f01000","GIC")
        e.back()
        e.win.update()
        check(e.path=="/pmu","history")
        e.query.insert(0,"VCCPINT")
        e.find()
        e.win.update()
        check(e.path=="/fixedregulator@0","search")
        e.go("/cpus/cpu@0","cpu0-supply")
        e.follow()
        e.win.update()
        check(e.path=="/fixedregulator@0","supply")
        check(not errors,str(errors))
    finally:
        e.win.destroy()
if __name__=="__main__":
    try:run()
    except Exception:
        result=traceback.format_exc()
        Path("Explorer-check.txt").write_text(result,encoding="utf8")
        raise
    result="PASS: Tk, archive, PMU, GIC, Back, VCCPINT, cpu0-supply"
    Path("Explorer-check.txt").write_text(result,encoding="utf8")
    print(result)
