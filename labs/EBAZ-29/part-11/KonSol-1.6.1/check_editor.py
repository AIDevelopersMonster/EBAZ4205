"""Offline Tk check. No SSH, no disk writes."""
import traceback
import ebaz_editor as e
from copy import deepcopy
ed=e.Editor()
errors=[]
ed.win.report_callback_exception=lambda *a:errors.append(''.join(traceback.format_exception(*a)))
try:
    ed.win.update()
    assert ed.path=='/' and ed.key()=='model'
    n=deepcopy(ed.n)
    n['/']['model']=b'KonSol EBAZ4205\0'.hex()
    ed.commit(n,'/','model')
    ed.win.update()
    b=ed.validate()
    assert e.d.parse_blob(b)[0]==n
    ed.undo()
    ed.win.update()
    assert ed.n==ed.base and not errors,errors
    print("PASS: Tk, edit, DTB, undo")
finally:ed.win.destroy()
