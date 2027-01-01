"""OpenSSH transport. Private key stays on host; remote staging is RAM only."""
import hashlib, ipaddress, re, shutil, subprocess, uuid
from pathlib import Path
from ebaz_loader import LoaderError
from ebaz_axi import DT_SCRIPT, DRIVER_SCRIPT, SECTIONS, snapshot

def ssh_args(host,user,key,interactive=False):
    try:host=str(ipaddress.IPv4Address(host.strip()))
    except ValueError as e:raise LoaderError("Введите IPv4 платы") from e
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_-]{0,31}",user):raise LoaderError("Некорректное имя пользователя")
    key=Path(key).expanduser()
    if not key.is_file():raise LoaderError("Выберите существующий приватный SSH-ключ")
    exe=shutil.which("ssh")
    if not exe:raise LoaderError("OpenSSH client (ssh.exe) не найден в PATH")
    return [exe,"-t" if interactive else "-T","-o","StrictHostKeyChecking=yes",
            "-o","IdentitiesOnly=yes","-o","ForwardAgent=no","-o","ClearAllForwardings=yes","-o","PasswordAuthentication=no",
            "-o","KbdInteractiveAuthentication=no","-o","ConnectTimeout=8",
            "-o","BatchMode=no" if interactive else "BatchMode=yes","-i",str(key),f"{user}@{host}"]

def run(host,user,key,script,timeout=45,max_output=220000):
    args=ssh_args(host,user,key)+["sh -s"]
    try:r=subprocess.run(args,input=script.encode("ascii"),capture_output=True,timeout=timeout,check=False)
    except subprocess.TimeoutExpired as e:raise LoaderError("SSH: timeout; частичный снимок не принят") from e
    except OSError as e:raise LoaderError("SSH: "+str(e)) from e
    if r.returncode:
        detail=r.stderr.decode("utf-8","replace").replace(str(Path(key).expanduser()),"<local key>").strip()
        raise LoaderError(f"SSH exit {r.returncode}: "+detail[:1500])
    if len(r.stdout)>max_output:raise LoaderError("SSH: excessive output")
    return r.stdout

def probe(host,user,key):
    return run(host,user,key,'id -u; uname -a; cat /proc/mounts | grep -E "tmpfs|ramfs" || true\n').decode("ascii","replace")

def capture_script(token):
    # Check exact mount points, never create files on an unverified mount.
    start=r'''set -e
[ "$(id -u)" = 0 ] || { echo "AXI requires root" >&2; exit 2; }
ram=
while read -r dev mnt typ rest; do
    case "$mnt:$typ" in
        /tmp:tmpfs|/tmp:ramfs|/run:tmpfs|/run:ramfs|/dev/shm:tmpfs|/dev/shm:ramfs|/var/volatile:tmpfs|/var/volatile:ramfs|/var/volatile/tmp:tmpfs|/var/volatile/tmp:ramfs)
            [ -d "$mnt" ] && [ -w "$mnt" ] && ram="$mnt"
            ;;
    esac
done < /proc/mounts
d=
if [ -n "$ram" ] && command -v mktemp >/dev/null && command -v cksum >/dev/null; then
    umask 077
    d=$(mktemp -d "$ram/konsol-axi.XXXXXX") || d=
fi
if [ -n "$d" ]; then
    trap 'rm -f "$d/iomem" "$d/dt" "$d/drivers"; rmdir "$d"' EXIT
    printf '%s|MODE|RAM:%s\n' TOKEN "$ram"
else
    printf '%s|MODE|DIRECT\n' TOKEN
fi
'''
    lines=[start.replace("TOKEN",token)]
    for k,cmd in zip(SECTIONS,("cat /proc/iomem || echo UNAVAILABLE",DT_SCRIPT,DRIVER_SCRIPT)):
        lines.append(f'''if [ -n "$d" ]; then
    ( {cmd} ) > "$d/{k}"
    set -- $(cksum "$d/{k}")
    printf '%s|{k}|BEGIN|%s|%s\\n' {token} "$1" "$2"
    cat "$d/{k}"
else
    printf '%s|{k}|BEGIN|-|-\\n' {token}
    ( {cmd} )
fi
printf '\\n%s|{k}|END\\n' {token}
''')
    lines.append(f"printf '%s|DONE\\n' {token}\n")
    return "\n".join(lines)

def posix_cksum(data):
    # POSIX cksum includes the byte length before final complement.
    crc=0
    n=len(data); suffix=bytearray()
    while n:suffix.append(n & 255);n >>= 8
    for octet in data+bytes(suffix):
        crc ^= octet<<24
        for _ in range(8):
            crc=((crc<<1)^0x04c11db7 if crc&0x80000000 else crc<<1)&0xffffffff
    return crc^0xffffffff

def parse_capture(data,token):
    t=token.encode("ascii"); pos=0
    m=re.match(t+rb"\|MODE\|(RAM:/[a-zA-Z0-9/._-]+|DIRECT)\n",data)
    if not m:raise LoaderError("SSH: missing/invalid transport marker")
    mode=m[1].decode();pos=m.end();raw={};proof={}
    for k in SECTIONS:
        pref=t+b"|"+k.encode()
        m=re.match(re.escape(pref)+rb"\|BEGIN\|([0-9]+|-)\|([0-9]+|-)\n",data[pos:])
        if not m:raise LoaderError("SSH: missing section "+k)
        pos+=m.end();end=b"\n"+pref+b"|END\n";j=data.find(end,pos)
        if j<0:raise LoaderError("SSH: incomplete section "+k)
        payload=data[pos:j];pos=j+len(end)
        if len(payload)>65536:raise LoaderError("SSH: section too large")
        if mode.startswith("RAM:"):
            if m[1]==b"-" or m[2]==b"-" or int(m[2])!=len(payload) or int(m[1])!=posix_cksum(payload):
                raise LoaderError("SSH: cksum/size mismatch "+k)
            proof[k]={"bytes":len(payload),"posix_cksum":int(m[1]),"sha256":hashlib.sha256(payload).hexdigest()}
        else:
            if m[1]!=b"-" or m[2]!=b"-":raise LoaderError("SSH: unexpected direct checksum")
            proof[k]={"bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest()}
        raw[k]=payload.decode("ascii","replace").rstrip("\n")
    if data[pos:]!=t+b"|DONE\n":raise LoaderError("SSH: missing final marker or unexpected output")
    s=snapshot(raw,"Live Linux root")
    s["capture_note"]="SSH / "+mode+"; "+("remote files cksum + length verified" if mode.startswith("RAM:") else "no verified RAM staging; streamed directly, SSH integrity; SHA256 computed on PC")
    s["ssh_transport"]={"mode":mode,"sections":proof}
    return s

def capture(host,user,key):
    token="KS"+uuid.uuid4().hex
    return parse_capture(run(host,user,key,capture_script(token)),token)
