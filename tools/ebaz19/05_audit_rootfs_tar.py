#!/usr/bin/env python3
"""Offline tar listing and structural checks; never executes archive members.

Run: python3 05_audit_rootfs_tar.py /path/to/rootfs_live.tar
"""
import os
import posixpath
import sys
import tarfile
from pathlib import Path

PATTERNS = ("miner", "cgminer", "btc", "hkdw", "appweb", "snmpd", "ercw", "zyp")


def check_tar(archive):
    bad = []
    suspicious = []
    count = 0
    total_file_bytes = 0
    paths = set()
    symlinks = set()
    with tarfile.open(archive, "r:") as tf:
        for member in tf:
            count += 1
            original = member.name
            p = posixpath.normpath(original)
            if original.startswith("/") or p == ".." or p.startswith("../"):
                bad.append("Unsafe pathname: " + repr(original))
                continue
            if p in ("", "."):
                continue
            if p in paths:
                bad.append("Repeated archive pathname: " + repr(p))
            paths.add(p)
            if member.isfile():
                total_file_bytes += member.size
            if member.issym():
                symlinks.add(p)
            if member.islnk():
                dest = posixpath.normpath(member.linkname)
                if member.linkname.startswith("/") or dest == ".." or dest.startswith("../"):
                    bad.append("Unsafe hardlink: %r => %r" % (original, member.linkname))
            if any(token in p.lower() for token in PATTERNS):
                suspicious.append((p, member.size, member.type.decode('ascii', 'replace')))
    # Do not allow archive member nesting under a symlink defined inside the same archive.
    for p in paths:
        parent = posixpath.dirname(p)
        while parent and parent != ".":
            if parent in symlinks:
                bad.append("Member under symlink path: %r (parent %r)" % (p, parent))
                break
            parent = posixpath.dirname(parent)

    print("EBAZ19_TAR_AUDIT: file=%s" % archive)
    print("Archive members:", count)
    print("Regular-file bytes (uncompressed):", total_file_bytes)
    print("Suspicious pathnames (for review):", len(suspicious))
    for p, size, type_code in suspicious[:100]:
        print("REVIEW: %s (size=%s type=%s)" % (p, size, type_code))
    if len(suspicious) > 100:
        print("REVIEW: %d further matches omitted" % (len(suspicious) - 100))
    print("Unsafe archive entries:", len(bad))
    for error in bad[:30]:
        print("ERROR:", error)
    if bad:
        print("EBAZ19_TAR_AUDIT_FAIL")
        return 1
    print("EBAZ19_TAR_STRUCTURE_PASS (not a malware-clean certificate)")
    return 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit("Usage: 05_audit_rootfs_tar.py /path/to/rootfs_live.tar")
    try:
        sys.exit(check_tar(Path(sys.argv[1])))
    except (OSError, tarfile.TarError, ValueError) as exc:
        print("EBAZ19_TAR_AUDIT_FAIL:", exc, file=sys.stderr)
        sys.exit(2)
