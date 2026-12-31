"""EBAZ-29.6. Run with py -3 ebaz29_6.py IP [--key PATH]."""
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
mode=auto
if command -v taskset >/dev/null && taskset 1 true && taskset 2 true; then
    mode=taskset
elif command -v busybox >/dev/null && busybox taskset 1 true 2>/dev/null && busybox taskset 2 true 2>/dev/null; then
    mode=busybox
fi
echo "MODE $mode"
snap() {
    awk 'NR==1 {printf "%.2f",$1} /^cpu[01] / {b=$2+$3+$4+$7+$8+$9; printf " %.0f %.0f",b,b+$5+$6} END {print ""}' /proc/uptime /proc/stat
}
work() {
    mask=$1
    set -- awk -v n="$n" 'BEGIN {s=0; for(i=0;i<n;i++) s+=i%100; if(s!=n*49.5) exit 7; printf "OK %.0f\n",s}'
    case "$mode:$mask" in
      taskset:[12]) taskset "$mask" "$@" ;;
      busybox:[12]) busybox taskset "$mask" "$@" ;;
      *) "$@" ;;
    esac
}
n=200000
a=$(snap)
work 0
b=$(snap)
n=$(awk -v a="$a" -v b="$b" 'BEGIN {t=b-a; if(t<0.01)t=0.01; k=int(2/t*2000); if(k<100)k=100;if(k>80000)k=80000;printf "%.0f",100*k}')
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
if [ "$mode" != auto ]; then run cpu0; run cpu1; run same; run split; fi
run seq
run auto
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
    args=p.parse_args()
    key=args.key
    cmd=["ssh","-x","-T","-o","ConnectTimeout=8","-o","StrictHostKeyChecking=yes"]
    if key and key.is_file(): cmd+=["-i",str(key),"-o","IdentitiesOnly=yes"]
    elif args.key: sys.exit("Key file missing")
    cmd+=["root@"+str(args.ip),"sh -s"]
    log=pathlib.Path(__file__).resolve().with_name(datetime.datetime.now().strftime("EBAZ29-6-%Y%m%d-%H%M%S-%f.log"))
    print("SSH benchmark. Log:",log.name,flush=True)
    with log.open("xb") as f:
        try: rc=subprocess.run(cmd,input=SH.encode("ascii"),stdout=f,stderr=subprocess.STDOUT,timeout=120).returncode
        except subprocess.TimeoutExpired: sys.exit("SSH timeout. Check local log.")
    if rc: sys.exit("SSH or test failed. Check local log. Do not publish private paths.")
    try: summary(log.read_text(encoding="utf-8",errors="replace"))
    except (ValueError, KeyError) as e: sys.exit("Check log: "+str(e))
if __name__=="__main__": main()
