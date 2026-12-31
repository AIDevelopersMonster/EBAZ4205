"""EBAZ-29.6 ARM Linux. Default: verify only. --run: one short series."""
import struct, hashlib
def helper(mask):
    # Linux ARM EABI, ARM state. argv[1] must be an absolute executable.
    words=[
        0xe3a00000, # mov r0,0 (self)
        0xe3a01004, # mov r1,4
        0xe3a03000|mask, # mov r3,mask
        0xe52d3004, # push {r3}
        0xe1a0200d, # mov r2,sp
        0xe3a070f1, # mov r7,241 sched_setaffinity
        0xef000000, # svc 0
        0xe3500000, # cmp r0,0
        0x1a000004, # bne fail (word 14)
        0xe28d100c, # add r1,sp,12 (argv+1)
        0xe5910000, # ldr r0,[r1]
        0xe3a02000, # mov r2,0 (empty environment)
        0xe3a0700b, # mov r7,11 execve
        0xef000000, # svc 0
        0xe3a0007e, # fail: mov r0,126
        0xe3a07001, # mov r7,1 exit
        0xef000000]
    code=struct.pack('<17I',*words)
    hdr=struct.pack('<16sHH5I6H',b'\x7fELF\x01\x01\x01',2,40,1,0x10054,52,0,0x05000000,52,32,1,0,0,0)
    return hdr+struct.pack('<8I',1,0,65536,65536,84+len(code),84+len(code),5,4096)+code

def setup():
    s=r"""
[ "$(uname -m)" = armv7l ]
[ "$(cat /sys/devices/system/cpu/online)" = 0-1 ]
awk '$2=="/run" && $3=="tmpfs" && $4 !~ /noexec/ {ok=1} END{exit !ok}' /proc/mounts
umask 077
d=$(mktemp -d /run/ebaz-aff.XXXXXX)
trap 'rm -f "$d/p1" "$d/p2"; rmdir "$d"' EXIT
trap 'exit 1' HUP INT TERM
aw=$(command -v awk)
case "$aw" in /*) ;; *) exit 1 ;; esac
"""
    for m in (1,2):
        data=helper(m)
        escaped=''.join('\\0%03o'%v for v in data)
        s+=f"""printf '%b' '{escaped}' > "$d/p{m}"
hash=$(sha256sum "$d/p{m}")
[ "${{hash%% *}}" = {hashlib.sha256(data).hexdigest()} ]
chmod 700 "$d/p{m}"
"""
    return s
import argparse, datetime, ipaddress, pathlib, subprocess, sys
SH = r"""
set -eu
export LC_ALL=C
uname -r
cat /sys/devices/system/cpu/online
grep Cpus_allowed_list /proc/self/status
for i in 0 1; do
    cat /sys/devices/system/cpu/cpu$i/topology/core_id
done
@SETUP@
mode=affinity
echo "MODE $mode"
snap() {
    awk 'NR==1 {printf "%.2f",$1} /^cpu[01] / {b=$2+$3+$4+$7+$8+$9; printf " %.0f %.0f",b,b+$5+$6} END {print ""}' /proc/uptime /proc/stat
}
work() {
    mask=$1
    set -- "$aw" -v m="$mask" -v n="$n" 'BEGIN {
      expected=(m==0?"0-1":(m==1?"0":"1"))
      while ((getline < "/proc/self/status")>0) if ($1=="Cpus_allowed_list:") {allowed=$2; break}
      close("/proc/self/status")
      if (allowed!=expected) exit 9
      if (!n) {print "CHECK mask",m,"allowed",allowed; exit}
      s=0; for(i=0;i<n;i++) s+=i%100
      if(s!=n*49.5) exit 7
      print "OK",allowed,s
    }'
    case "$mask" in
      0) "$@" ;;
      1|2) "$d/p$mask" "$@" ;;
    esac
}
n=0
work 0
work 1
work 2
@CHECK@
n=230000
echo "N $n"
run() {
    name=$1
    echo "BEGIN $name"
    a=$(snap)
    case "$name" in
      idle) sleep 2 ;;
      seq) work 0; work 0 ;;
      cpu0) work 1 ;;
      cpu1) work 2 ;;
      *)
        case "$name" in
          same) left=1; right=1 ;;
          split) left=1; right=2 ;;
          auto) left=0; right=0 ;;
        esac
        work "$left" & p=$!
        work "$right" & q=$!
        wait "$p"
        wait "$q" ;;
    esac
    b=$(snap)
    echo "ROW $name $a $b"
}
run idle
run seq
sleep 10
run auto
sleep 10
run same
sleep 10
run split
echo COMPLETE
"""
def summary(raw):
    times={}
    lines=raw.splitlines()
    if not lines or lines[-1]!="COMPLETE": raise ValueError("incomplete")
    print("test      seconds  CPU0   CPU1")
    for line in lines:
        if line.startswith(("MODE ","N ")): print(line)
        if not line.startswith("ROW "): continue
        _,name,*v=line.split()
        if len(v)!=10: raise ValueError("invalid counters")
        x=list(map(float,v))
        t,b0,d0,b1,d1=[b-a for a,b in zip(x,x[5:])]
        if min(t,d0,d1)<=0: raise ValueError("short sample")
        times[name]=t
        print(f"{name:8} {t:7.2f} {100*b0/d0:5.1f}% {100*b1/d1:5.1f}%")
    print("Speedup seq/auto: %.2fx"%(times["seq"]/times["auto"]))
    if "split" in times: print("Speedup same/split: %.2fx"%(times["same"]/times["split"]))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("ip",type=ipaddress.IPv4Address)
    p.add_argument("--key",type=pathlib.Path)
    p.add_argument("--run",action="store_true")
    args=p.parse_args()
    script=SH.replace("@SETUP@",setup()).replace("@CHECK@","" if args.run else "exit 0")
    key=args.key
    cmd=["ssh","-x","-T","-o","ConnectTimeout=8","-o","StrictHostKeyChecking=yes"]
    if key and key.is_file(): cmd+=["-i",str(key),"-o","IdentitiesOnly=yes"]
    elif args.key: sys.exit("Key file missing")
    cmd+=["root@"+str(args.ip),"sh -s"]
    log=pathlib.Path(__file__).resolve().with_name(datetime.datetime.now().strftime("EBAZ29-6-%Y%m%d-%H%M%S-%f.log"))
    print("SSH benchmark. Log:",log.name,flush=True)
    with log.open("xb") as f:
        try: rc=subprocess.run(cmd,input=script.encode("ascii"),stdout=f,stderr=subprocess.STDOUT,timeout=120).returncode
        except subprocess.TimeoutExpired: sys.exit("SSH timeout. Check local log.")
    if rc: sys.exit("SSH or test failed. Check local log. Do not publish private paths.")
    if not args.run:
        print(log.read_text(errors="replace"))
        print("Affinity check PASS")
        return
    try: summary(log.read_text(encoding="utf-8",errors="replace"))
    except (ValueError, KeyError) as e: sys.exit("Check log: "+str(e))
if __name__=="__main__": main()

