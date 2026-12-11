#!/usr/bin/env python3
"""Receive unfiltered TAR stream on stdin, write a filtered TAR to a file.

The two rejected file bodies are discarded while streaming: they are never
persisted in the output file and are never executed. This DOES transmit the
unfiltered bytes over the authenticated SSH channel before discarding them.
"""
import os
import posixpath
import sys
import tarfile

EXCLUDED = frozenset(('var/dwang_btc_miner', 'var/HKDW.tar.gz'))


def norm(name):
    if name.startswith('/'):
        raise RuntimeError('Absolute TAR path rejected: %r' % name)
    n = posixpath.normpath(name)
    if n == '..' or n.startswith('../') or '\\' in n:
        raise RuntimeError('Unsafe TAR path rejected: %r' % name)
    return n


def filter_tar(source, output):
    total = 0
    dropped = []
    saved = 0
    with tarfile.open(fileobj=source, mode='r|*') as inf:
        with tarfile.open(fileobj=output, mode='w|', format=tarfile.PAX_FORMAT) as outf:
            for member in inf:
                total += 1
                name = norm(member.name)
                if member.islnk() and norm(member.linkname) in EXCLUDED:
                    raise RuntimeError('Hardlink to excluded member rejected: %s' % name)
                if name in EXCLUDED:
                    dropped.append(name)
                    continue
                body = inf.extractfile(member) if member.isreg() else None
                outf.addfile(member, body)
                saved += 1
    print('EBAZ19_STREAM_FILTER_PASS: entries_seen=%d retained=%d rejected=%d' % (
        total, saved, len(dropped)), file=sys.stderr)
    for name in dropped:
        print('EBAZ19_EXCLUDED_FROM_SAVED_TAR: /' + name, file=sys.stderr)
    for missing in sorted(EXCLUDED.difference(dropped)):
        print('EBAZ19_EXCLUSION_ALREADY_ABSENT: /' + missing, file=sys.stderr)
    if total < 50:
        raise RuntimeError('Suspiciously small TAR: %d entries' % total)


def verify_output(path):
    present = set()
    with tarfile.open(path, mode='r:') as arc:
        for member in arc:
            name = norm(member.name)
            if name in EXCLUDED:
                raise RuntimeError('Excluded file leaked into output TAR: ' + name)
            present.add(name)
            if member.islnk() and norm(member.linkname) in EXCLUDED:
                raise RuntimeError('Hardlink to excluded member in output: ' + name)
    essentials = {
        'sbin/init', 'etc/network/interfaces', 'etc/rcS.d/S95cgminer.sh',
        'etc/rc5.d/S05eth-autoneg', 'home/root/.ssh/authorized_keys'
    }
    missing = essentials.difference(present)
    if missing:
        raise RuntimeError('Critical paths absent from export: %s' % ', '.join(sorted(missing)))
    print('EBAZ19_SOURCE_FILTER_PASS: required files present, miners absent', file=sys.stderr)


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python3 02_stream_filter.py /output/file.tar')
    outfile = sys.argv[1]
    with open(outfile, 'wb') as output:
        filter_tar(sys.stdin.buffer, output)
        output.flush()
        os.fsync(output.fileno())
    verify_output(outfile)


if __name__ == '__main__':
    try:
        main()
    except (OSError, tarfile.TarError, RuntimeError, EOFError, ValueError) as e:
        print('EBAZ19_STREAM_FILTER_ABORT: ' + str(e), file=sys.stderr)
        sys.exit(19)
