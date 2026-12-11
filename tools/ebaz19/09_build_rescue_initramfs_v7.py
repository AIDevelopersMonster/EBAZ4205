#!/usr/bin/env python3
"""EBAZ-19 v7: build a minimal ARM initramfs from a verified, cleaned TAR.

READS ONLY a local source TAR; WRITES ONLY an explicit new local output dir.
Never connects to the board and never writes to MTD/NAND.
"""
import argparse
import hashlib
import gzip
import os
from pathlib import Path
import posixpath
import re
import shutil
import stat
import subprocess
import sys
import tarfile

SOURCE_TAR_SHA256 = "a257ba577722b8b8b808cfa3a76152895a1b2967df0325d686a0c9a277204785"
BINARIES = (
    "bin/busybox.nosuid",
    "bin/busybox.suid",
    "usr/sbin/nanddump",
    "usr/sbin/nandwrite",
    "usr/sbin/flash_erase",
)
LIBRARIES = (
    "lib/ld-linux-armhf.so.3",
    "lib/libc.so.6",
    "lib/libm.so.6",
)
INIT_TEXT = '''#!/bin/sh
# EBAZ-19 v7: minimal temporary RAM rescue, NOT the NAND filesystem.
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
/bin/busybox.suid mount -t devtmpfs devtmpfs /dev 2>/dev/null || :
/bin/busybox.suid mount -t proc proc /proc 2>/dev/null || :
/bin/busybox.suid mount -t sysfs sysfs /sys 2>/dev/null || :
echo '============================================================'
echo ' EBAZ-19 RAM-RESCUE v7: running in RAM (NOT mtd6)'
echo ' NAND IS NOT MODIFIED. No erase/write commands are automated.'
echo '============================================================'
if [ -r /proc/mtd ]; then
    echo 'Detected MTD layout:'
    /bin/busybox.nosuid cat /proc/mtd
fi
echo 'Interactive local rescue shell on UART. Do not write NAND.'
exec /bin/busybox.nosuid sh </dev/console >/dev/console 2>&1
'''


def abort(reason):
    raise RuntimeError("EBAZ19_RESCUE_V7_ABORT: " + str(reason))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def run(cmd, **kwargs):
    return subprocess.run(cmd, check=True, **kwargs)


def elf_info(path):
    h = run(["readelf", "-h", str(path)], capture_output=True, text=True).stdout
    if not re.search(r"Machine:\s+ARM(?:\s|$)", h, re.M):
        abort(f"not an ARM ELF: {path}")
    p = run(["readelf", "-l", str(path)], capture_output=True, text=True).stdout
    d = run(["readelf", "-d", str(path)], capture_output=True, text=True).stdout
    interp = re.findall(r"Requesting program interpreter:\s*([^\]]+)", p)
    needed = re.findall(r"\(NEEDED\)\s+Shared library:\s*\[([^\]]+)\]", d)
    return interp, needed


def normalize(key):
    # We always address virtual TAR records using root-relative POSIX paths.
    k = posixpath.normpath(key.lstrip("/"))
    if k in (".", "..") or k.startswith("../"):
        abort("bad TAR path " + repr(key))
    return k


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tar", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    for command in ("readelf", "cpio", "mkimage"):
        if not shutil.which(command):
            abort("missing host tool: " + command + "; install binutils cpio u-boot-tools")
    source = args.tar.resolve(strict=True)
    if sha256_file(source) != SOURCE_TAR_SHA256:
        abort("source TAR SHA256 mismatch; this script accepts only the verified v5 candidate")
    output = args.out.expanduser().absolute()
    if output.exists():
        abort("output already exists; refusing to overwrite: " + str(output))
    if output == source.parent or output == Path("/"):
        abort("unsafe output path")
    output.mkdir(parents=True, exist_ok=False)
    stage = output / "root"
    for d in ("bin", "sbin", "usr", "usr/sbin", "lib", "dev", "proc", "sys", "run", "tmp", "etc"):
        (stage / d).mkdir(parents=True, exist_ok=True)
    os.chmod(stage / "tmp", 0o1777)
    os.chmod(stage, 0o755)

    copied = set()
    with tarfile.open(source, "r:") as tf:
        members = {}
        for member in tf:
            if member.name.strip("./") == "":
                continue  # TAR's conventional top-level '.' directory.
            key = normalize(member.name)
            if key in members:
                abort("duplicate member: " + key)
            members[key] = member

        def include(key, depth=0):
            key = normalize(key)
            if depth > 12:
                abort("too many symlinks: " + key)
            if key in copied:
                return
            member = members.get(key)
            if member is None:
                abort("missing needed TAR file: " + key)
            out = stage / key
            # All parent dirs are project-owned; never follow tar-provided directories.
            out.parent.mkdir(parents=True, exist_ok=True)
            if member.issym():
                target_text = member.linkname
                if not target_text or "\x00" in target_text:
                    abort("invalid symlink: " + key)
                if target_text.startswith("/"):
                    resolved = normalize(target_text)
                else:
                    resolved = normalize(posixpath.join(posixpath.dirname(key), target_text))
                if resolved == key:
                    abort("self-referential symlink: " + key)
                copied.add(key)
                out.symlink_to(target_text)
                include(resolved, depth + 1)
            elif member.isfile():
                data = tf.extractfile(member)
                if data is None:
                    abort("unreadable TAR member: " + key)
                with out.open("xb") as f:
                    shutil.copyfileobj(data, f, length=1024 * 1024)
                os.chmod(out, member.mode & 0o777)
                os.chown(out, 0, 0)
                copied.add(key)
            else:
                abort("unexpected TAR type for required item " + key + ": " + str(member.type))

        for key in BINARIES + LIBRARIES:
            include(key)

    # Create sh and common BusyBox applet aliases without copying bash or SysV init.
    (stage / "bin/sh").symlink_to("busybox.nosuid")
    for app in ("cat", "dmesg", "ls", "echo", "ifconfig", "mdev", "udhcpc", "tftp", "sync"):
        (stage / "bin" / app).symlink_to("busybox.nosuid")
    (stage / "bin/mount").symlink_to("busybox.suid")

    init = stage / "init"
    init.write_text(INIT_TEXT, encoding="ascii")
    os.chmod(init, 0o755)
    # /dev/console (5,1) and /dev/null (1,3) will be encoded as CPIO
    # character-device records. No actual mknod, device open or host privilege needed.

    expected_libs = {"libc.so.6", "libm.so.6"}
    for key in BINARIES:
        interp, needed = elf_info(stage / key)
        if interp != ["/lib/ld-linux-armhf.so.3"]:
            abort(f"unexpected ARM runtime interpreter for {key}: {interp}")
        if not set(needed).issubset(expected_libs):
            abort(f"unexpected DT_NEEDED {key}: {needed}")
        print("EBAZ19_RESCUE_ARM_ELF_PASS:", key, "NEEDED=", ",".join(needed))
    # Validate library targets without following archived absolute symlinks into host /lib.
    for top in ("lib/ld-linux-armhf.so.3", "lib/libc.so.6", "lib/libm.so.6"):
        key = top
        for _ in range(12):
            p = stage / key
            if p.is_symlink():
                target = os.readlink(p)
                key = normalize(target if target.startswith("/") else posixpath.join(posixpath.dirname(key), target))
            else:
                break
        else:
            abort("symlink chain too long: " + top)
        if not p.is_file():
            abort("missing required real ARM library " + key)
        elf_info(p)

    listfile = output / "INCLUDED_ARM_FILES.txt"
    listfile.write_text("\n".join(sorted(copied)) + "\n", encoding="utf-8")
    cpiofile = output / "ebaz19-rescue-v7.cpio"

    def newc_record(out, name, ino, mode, data=b"", devmajor=0, devminor=0):
        name_bytes = name.encode("utf-8") + b"\0"
        fields = (
            ino, mode, 0, 0, 1, 0, len(data),
            0, 0, devmajor, devminor, len(name_bytes), 0,
        )
        if any(x < 0 or x >= (1 << 32) for x in fields):
            abort("CPIO integer out of range: " + name)
        out.write(b"070701" + b"".join((f"{x:08x}".encode("ascii") for x in fields)))
        out.write(name_bytes)
        out.write(b"\0" * ((-(110 + len(name_bytes))) % 4))
        out.write(data)
        out.write(b"\0" * ((-len(data)) % 4))

    paths = [stage] + sorted(stage.rglob("*"), key=lambda p: (len(p.relative_to(stage).parts), str(p)))
    with cpiofile.open("xb") as out:
        ino = 1
        for p in paths:
            name = "." if p == stage else "./" + p.relative_to(stage).as_posix()
            st = p.lstat()
            if stat.S_ISDIR(st.st_mode):
                mode, data = stat.S_IFDIR | stat.S_IMODE(st.st_mode), b""
            elif stat.S_ISLNK(st.st_mode):
                mode, data = stat.S_IFLNK | 0o777, os.readlink(p).encode("utf-8")
            elif stat.S_ISREG(st.st_mode):
                mode, data = stat.S_IFREG | stat.S_IMODE(st.st_mode), p.read_bytes()
            else:
                abort("unexpected staging file type: " + str(p))
            newc_record(out, name, ino, mode, data)
            ino += 1
        newc_record(out, "./dev/console", ino, stat.S_IFCHR | 0o600, devmajor=5, devminor=1)
        newc_record(out, "./dev/null", ino + 1, stat.S_IFCHR | 0o666, devmajor=1, devminor=3)
        newc_record(out, "TRAILER!!!", 0, 0)
        # Traditional cpio archives end with a padded final record.
        out.write(b"\0" * ((-out.tell()) % 512))

    gzfile = output / "ebaz19-rescue-v7.cpio.gz"
    with cpiofile.open("rb") as uncompressed, gzfile.open("xb") as target:
        with gzip.GzipFile(fileobj=target, mode="wb", compresslevel=9, mtime=0, filename="") as gz:
            shutil.copyfileobj(uncompressed, gz, length=1024 * 1024)
    image = output / "ebaz19-rescue-v7.uInitrd"
    run(["mkimage", "-A", "arm", "-O", "linux", "-T", "ramdisk", "-C", "gzip", "-n",
         "EBAZ19 RAM-RESCUE v7", "-d", str(gzfile), str(image)],
        stdout=subprocess.DEVNULL)
    hdr = run(["mkimage", "-l", str(image)], capture_output=True, text=True).stdout
    if "ARM Linux RAMDisk Image" not in hdr or "gzip compressed" not in hdr:
        abort("unexpected uInitrd format: " + hdr)
    # Local cpio sanity check: must contain /init, interpreter and NAND tools.
    result = run(["cpio", "-it", "--quiet", "-H", "newc"],
                 stdin=cpiofile.open("rb"), capture_output=True, text=True)
    names = set(result.stdout.splitlines())
    must = {"./init", "./dev/console", "./lib/ld-linux-armhf.so.3", "./lib/libc.so.6",
            "./lib/libm.so.6", "./bin/busybox.nosuid", "./bin/busybox.suid", "./usr/sbin/nanddump",
            "./usr/sbin/nandwrite", "./usr/sbin/flash_erase"}
    missing = sorted(must.difference(names))
    if missing:
        abort("cpio missing paths: " + repr(missing))
    if image.stat().st_size > 16 * 1024 * 1024:
        abort("rescue image unexpectedly exceeds 16MiB")
    with (output / "SHA256SUMS.txt").open("w") as f:
        for p in (cpiofile, gzfile, image):
            f.write(sha256_file(p) + "  " + p.name + "\n")
    print("EBAZ19_RESCUE_V7_CPIO_PASS: files=", len(names))
    print("EBAZ19_RESCUE_V7_INITRD_PASS: bytes=", gzfile.stat().st_size)
    print("EBAZ19_RESCUE_V7_UINITRD_PASS: bytes=", image.stat().st_size)
    print("EBAZ19_RESCUE_V7_BUILD_PASS: local RAM rescue ready for later UART/U-Boot testing")
    print("NO BOARD CONNECTION; NO NAND WRITE; DO NOT FLASH")
    print("Output:", output)


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        print("EBAZ19_RESCUE_V7_FAILED:", ex, file=sys.stderr)
        sys.exit(1)
