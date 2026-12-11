#!/usr/bin/env python3
"""EBAZ-19 v5: fail-closed staging-only TAR filter, no execution, no NAND writes.
Usage: python3 06_filter_clean_tar_v5.py source.tar result.tar report.txt
"""
import hashlib
import os
import posixpath
import re
import sys
import tarfile
from pathlib import Path

# Entries observed in original miner rootfs. The source TAR is NEVER modified.
DROP_EXACT = {
    'var/dwang_btc_miner', 'var/HKDW.tar.gz',  # Already filtered in EBAZ-19 v4
    'etc/init.d/cgminer.sh',                 # Invokes removed /opt/system/appstartup
    'bin/appweb', 'lib/libappweb.so',        # Obsolete miner web UI, not Linux SSH
    'bin/watchdog_btc',                     # Mining-specific watchdog, not hardware WDT driver
    'var/snmpd', 'var/snmpd.conf',          # Miner management daemon/config
    'var/net-snmp', 'var/net-snmp/snmpd.conf',
    'var/libnetsnmp.so.30',                # Old /var copy, not /lib library
    '.cgminer',
}
DROP_PREFIXES = ('.cgminer/', 'var/net-snmp/')
# IMPORTANT: this script was repurposed for network PHY startup; preserve it.
ALLOWED_SUSPICIOUS = {'etc/rcS.d/S95cgminer.sh'}
# Unknown mining-specific names MUST halt the build, never silently delete.
SUSPICIOUS_PATH = re.compile(r'cgminer|dwang|hkdw|watchdog_btc|appweb|snmpd|ercw_main|btc_upgrade|(?:^|/)zyp(?:/|$)', re.I)
# Only review references in text configs/scripts; don't treat binary ELF strings as startup references.
REFERENCE = re.compile(rb'\b(?:dwang_btc_miner|appstartup|startscrip|watchdog_btc|appweb|snmpd|ercw_main|libappweb\.so|HKDW\.tar\.gz)\b', re.I)
REQUIRED = {
    'sbin/init', 'etc/inittab', 'etc/network/interfaces',
    'etc/rcS.d/S95cgminer.sh', 'etc/rc5.d/S05eth-autoneg',
    'etc/default/dropbear', 'etc/dropbear/dropbear_ecdsa_host_key',
    'home/root/.ssh/authorized_keys',
}

def sha256file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def normalize(name):
    if name.startswith('/'):
        raise ValueError(f'absolute archive pathname: {name!r}')
    parts = name.split('/')
    if '..' in parts:
        raise ValueError(f'parent traversal in archive pathname: {name!r}')
    p = posixpath.normpath(name)
    if p.startswith('../') or p == '..':
        raise ValueError(f'unsafe path: {name!r}')
    return p

def fatal(msg):
    print('EBAZ19_V5_ABORT:', msg, file=sys.stderr)
    return 2

def main():
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    src, dst, report = map(Path, sys.argv[1:])
    if not src.is_file() or dst.exists() or report.exists():
        return fatal('source missing or destination/report already exists; refusing to overwrite')
    if src.resolve() == dst.resolve():
        return fatal('source and destination must differ')
    if dst.parent.resolve() == Path('/mnt/c').resolve() or str(dst.resolve()).startswith('/mnt/c/'):
        return fatal('output must be on native WSL Linux filesystem, not Windows NTFS')
    problems, seen, symlinks, removed, keep = [], set(), set(), [], []
    config_refs = []
    with tarfile.open(src, 'r:') as tin:
        members = tin.getmembers()
        for m in members:
            try:
                p = normalize(m.name)
            except ValueError as e:
                problems.append(str(e)); continue
            if p == '.':
                continue
            if p in seen:
                problems.append(f'duplicate pathname {p}')
            seen.add(p)
            if m.issym():
                symlinks.add(p)
            elif m.islnk():
                try:
                    normalize(m.linkname)
                except ValueError as e:
                    problems.append('unsafe hardlink: ' + str(e))
            elif not (m.isdir() or m.isfile() or m.ischr() or m.isblk() or m.isfifo()):
                problems.append(f'unsupported TAR member type {p}: {m.type!r}')
        for p in seen:
            parent = posixpath.dirname(p)
            while parent and parent != '.':
                if parent in symlinks:
                    problems.append(f'pathname nested below symlink {parent}: {p}')
                    break
                parent = posixpath.dirname(parent)
        if problems:
            for msg in problems[:30]: print('UNSAFE:', msg, file=sys.stderr)
            return fatal(f'{len(problems)} unsafe archive entries')

        for m in members:
            p = normalize(m.name)
            if p == '.':
                keep.append(m)
                continue
            if p in DROP_EXACT or any(p.startswith(prefix) for prefix in DROP_PREFIXES):
                removed.append(p)
                continue
            if SUSPICIOUS_PATH.search(p) and p not in ALLOWED_SUSPICIOUS:
                problems.append(f'unknown miner-looking file or link: {p}')
            keep.append(m)
            if m.isfile() and m.size < 131072 and p.startswith(('etc/', 'opt/')):
                f = tin.extractfile(m)
                if f is not None:
                    data = f.read()
                    if b'\x00' not in data[:8192] and REFERENCE.search(data):
                        # Removed miner startup script is not retained, so not scanned.
                        lines = [s[:180].decode('utf-8','replace') for s in data.splitlines() if REFERENCE.search(s)]
                        config_refs.append((p, lines[:5]))
        actual = {normalize(m.name) for m in keep}
        missing = sorted(REQUIRED - actual)
        if missing: problems.append('missing critical files: ' + ', '.join(missing))
        def getdata(rel):
            for m in keep:
                if normalize(m.name) == rel and m.isfile():
                    f = tin.extractfile(m)
                    return f.read() if f else b''
            return b''
        if b'autoneg on' not in getdata('etc/rc5.d/S05eth-autoneg'):
            problems.append('Ethernet autoneg repair not found')
        if b'iface eth0 inet dhcp' not in getdata('etc/network/interfaces'):
            problems.append('DHCP configuration not found')
        if REFERENCE.search(getdata('etc/rcS.d/S95cgminer.sh')):
            problems.append('network startup S95cgminer.sh still contains miner invocation')
        if config_refs:
            for p, lines in config_refs:
                print('REVIEW: reference in preserved config:', p, *lines, sep='\n  ', file=sys.stderr)
            problems.append(f'{len(config_refs)} remaining configuration references to old miner')
        if problems:
            for msg in problems[:40]: print('REVIEW_REQUIRED:', msg, file=sys.stderr)
            return fatal('review remaining files before building; original tar preserved')

        dst.parent.mkdir(parents=True, exist_ok=True)
        # Atomic output. Zero source-payload extraction, and no execution.
        temp = dst.with_name(dst.name + '.partial')
        if temp.exists(): return fatal(f'partial output exists: {temp}')
        try:
            with tarfile.open(temp, 'w', format=tarfile.PAX_FORMAT) as tout:
                for m in keep:
                    if m.isfile():
                        stream = tin.extractfile(m)
                        if stream is None:
                            raise RuntimeError('Cannot read file payload: ' + m.name)
                        tout.addfile(m, stream)
                    else:
                        tout.addfile(m)
            os.chmod(temp, 0o600)
            os.replace(temp, dst)
        except BaseException:
            if temp.exists(): temp.unlink()
            raise

    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        'EBAZ-19 v5 CLEAN STAGING REPORT (NOT malware certification)\n'
        + f'source: {src}\nsource SHA256: {sha256file(src)}\n'
        + f'filtered: {dst}\nfiltered SHA256: {sha256file(dst)}\n'
        + f'entries kept: {len(keep)}\n'
        + 'omitted from candidate (only):\n'
        + ''.join('  /' + p + '\n' for p in removed)
        + '\nKeep /etc/rcS.d/S95cgminer.sh: network PHY setup, not miner startup.\n'
        + 'Do not publish TAR/images (SSH host private keys). Do not flash NAND.\n',
        encoding='utf-8'
    )
    os.chmod(report, 0o600)
    print(f'EBAZ19_V5_CLEAN_TAR_PASS: kept={len(keep)} removed={len(removed)}')
    for p in removed: print('EBAZ19_V5_OMITTED: /' + p)
    print(f'EBAZ19_V5_FILTERED_TAR: {dst} ({dst.stat().st_size} bytes)')
    print('EBAZ19_V5_TAR_SHA256:', sha256file(dst))
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (tarfile.TarError, OSError, ValueError, RuntimeError) as e:
        sys.exit(f'EBAZ19_V5_ABORT: {e}')
