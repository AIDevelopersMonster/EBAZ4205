"""Read the boot FDT through an already configured SSH host alias."""
import argparse, hashlib, re, struct, subprocess
from pathlib import Path

def capture(host, output):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.@-]*',host):
        raise ValueError('Use an SSH host alias or user@host')
    def ssh(command):
        return subprocess.check_output(['ssh','-T','-o','StrictHostKeyChecking=yes',
                                        '-o','ConnectTimeout=10',host,command],timeout=60)
    expected = ssh('sha256sum /sys/firmware/fdt').split()[0].decode()
    data = ssh('cat /sys/firmware/fdt')
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('SHA256 mismatch or shell output mixed with binary data')
    if len(data)<40 or struct.unpack_from('>II',data)!=(0xd00dfeed,len(data)):
        raise ValueError('Invalid FDT header or size')
    with output.open('xb') as f:
        f.write(data)
    print(output,len(data),expected)

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('host')
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    capture(a.host,a.output)
