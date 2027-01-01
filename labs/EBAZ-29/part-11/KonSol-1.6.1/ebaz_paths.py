"""Portable file locations. Never copy credentials."""
from pathlib import Path
import os,hashlib,subprocess
ROOT=Path(__file__).resolve().parent

def folder(name='dt'):
    p=ROOT/name
    p.mkdir(exist_ok=True)
    return str(p)

def remember(path,private=False):
    if not path:return
    try:
        p=Path(path).resolve()
        if ROOT in p.parents:return
        if private:p=p.parent
        key=hashlib.sha256(str(p).encode()).hexdigest()[:8]
        dest=Path(folder('links'))/(('SSH-folder' if private else p.name)+'-'+key)
        if os.name=='nt':
            target=str(dest)+'.lnk'
            if Path(target).exists():return
            script="""$ErrorActionPreference='Stop'; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:KS_LINK); $s.TargetPath=$env:KS_TARGET; $s.Save()"""
            try:
                subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=dict(os.environ,KS_LINK=target,KS_TARGET=str(p)),creationflags=subprocess.CREATE_NO_WINDOW,timeout=5,check=True)
                if Path(target).exists():return
            except (OSError,subprocess.SubprocessError):pass
        with open(str(dest)+'.txt','x',encoding='utf8') as f:f.write(str(p))
    except OSError:pass
