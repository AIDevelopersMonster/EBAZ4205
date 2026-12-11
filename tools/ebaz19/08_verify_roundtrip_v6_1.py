#!/usr/bin/env python3
"""EBAZ-19 v6: independent, read-only JFFS2 image vs source TAR comparison.

Supported JFFS2 little-endian compression types: NONE, ZERO, RTIME, ZLIB.
No code or payload extracted or executed. Does not write to NAND.
Does not verify NAND OOB/ECC, flashability, rescue, Linux boot, or security.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import os
from pathlib import Path
import posixpath
import stat
import struct
import sys
import tarfile
import zlib

MAX_IMAGE = 128 * 1024 * 1024
MAX_FILE = 64 * 1024 * 1024
ERASE = 128 * 1024
MAGIC = 0x1985
INODE = 0xE002
DIRENT = 0xE001
COMPRS = {0: 'NONE', 1: 'ZERO', 2: 'RTIME', 6: 'ZLIB'}


def crc32j(x):
    return (zlib.crc32(x, 0xFFFFFFFF) ^ 0xFFFFFFFF) & 0xFFFFFFFF


def u32(blob, offset):
    return struct.unpack_from('<I', blob, offset)[0]


def norm(name):
    if name.startswith('/') or '\x00' in name or '..' in name.split('/'):
        raise ValueError(f'unsafe path {name!r}')
    x = posixpath.normpath(name)
    if x.startswith('../') or x.startswith('/'):
        raise ValueError(f'unsafe normalized path {name!r}')
    return '' if x == '.' else x


def unpack_rtime(payload, destlen):
    pos = [0] * 256
    out = bytearray()
    i = 0
    while len(out) < destlen:
        if i + 2 > len(payload):
            raise ValueError('truncated RTIME payload')
        value, repeat = payload[i], payload[i+1]
        i += 2
        out.append(value)
        backoff = pos[value]
        pos[value] = len(out)
        if len(out) + repeat > destlen:
            raise ValueError('RTIME repeat exceeds expected size')
        for _ in range(repeat):
            if backoff >= len(out):
                raise ValueError('RTIME invalid backward copy')
            out.append(out[backoff])
            backoff += 1
    if i != len(payload):
        raise ValueError('RTIME leftover compressed bytes')
    return bytes(out)


def decode_fragment(compr, payload, dsize):
    if compr == 0:
        ret = payload
    elif compr == 1:
        if payload:
            raise ValueError('nonempty payload for ZERO')
        ret = b'\x00' * dsize
    elif compr == 2:
        ret = unpack_rtime(payload, dsize)
    elif compr == 6:
        d = zlib.decompressobj()
        ret = d.decompress(payload, dsize + 1)
        if len(ret) > dsize or not d.eof or d.unconsumed_tail or d.unused_data:
            raise ValueError('malformed or oversized ZLIB fragment')
        ret += d.flush()
    else:
        raise ValueError(f'unhandled compression 0x{compr:02X}')
    if len(ret) != dsize:
        raise ValueError(f'decompressed length {len(ret)} differs from dsize {dsize}')
    return ret


def parse_image(path):
    if not path.is_file() or not (0 < path.stat().st_size <= MAX_IMAGE):
        raise ValueError('image missing/empty/too large')
    raw = path.read_bytes()
    nodes, dirent_latest = defaultdict(list), {}
    counts = Counter()
    off = 0
    while off < len(raw):
        remain = len(raw) - off
        if remain < 12:
            if raw[off:] == b'\xff' * remain:
                break
            raise ValueError(f'non-erased trailing bytes at 0x{off:X}')
        if raw[off:off+4] == b'\xff' * 4:
            end = min((off // ERASE + 1) * ERASE, len(raw))
            if raw[off:end] == b'\xff' * (end - off):
                off = end
                continue
            off += 4
            continue
        magic, nodetype, length, hcrc = struct.unpack_from('<HHII', raw, off)
        if magic != MAGIC or length < 12 or off + length > len(raw):
            raise ValueError(f'bad node header at 0x{off:X}')
        if (off // ERASE) != ((off + length - 1) // ERASE):
            raise ValueError(f'node crosses eraseblock boundary at 0x{off:X}')
        if hcrc != crc32j(raw[off:off+8]):
            raise ValueError(f'header CRC at 0x{off:X}')
        if nodetype == INODE:
            if length < 68:
                raise ValueError(f'short raw inode at 0x{off:X}')
            ino, vers, mode = struct.unpack_from('<III', raw, off + 12)
            uid, gid = struct.unpack_from('<HH', raw, off + 24)
            isize = u32(raw, off + 28)
            mtime = u32(raw, off + 36)
            offset, csize, dsize = struct.unpack_from('<III', raw, off + 44)
            compr = raw[off + 56]
            if compr not in COMPRS:
                raise ValueError(f'unsupported JFFS2 compressor {compr} at 0x{off:X}')
            if csize + 68 > length or isize > MAX_FILE or dsize > MAX_FILE or offset + dsize > MAX_FILE:
                raise ValueError(f'inode sizing error at 0x{off:X}')
            if u32(raw, off + 64) != crc32j(raw[off:off+60]):
                raise ValueError(f'inode metadata CRC at 0x{off:X}')
            payload = raw[off+68:off+68+csize]
            if u32(raw, off + 60) != crc32j(payload):
                raise ValueError(f'inode data CRC at 0x{off:X}')
            nodes[ino].append((vers, mode, uid, gid, isize, mtime, offset, dsize, compr, payload))
            counts[f'compression_{COMPRS[compr]}'] += 1
            counts['inode_nodes'] += 1
        elif nodetype == DIRENT:
            if length < 40:
                raise ValueError(f'short raw dirent at 0x{off:X}')
            pino, vers, ino = struct.unpack_from('<III', raw, off+12)
            nsize = raw[off+28]
            if 40+nsize > length:
                raise ValueError(f'bad dirent name size at 0x{off:X}')
            if u32(raw, off+32) != crc32j(raw[off:off+32]):
                raise ValueError(f'dirent metadata CRC at 0x{off:X}')
            name = raw[off+40:off+40+nsize]
            if u32(raw, off+36) != crc32j(name):
                raise ValueError(f'dirent name CRC at 0x{off:X}')
            if b'/' in name or name in (b'', b'.', b'..'):
                raise ValueError(f'unsafe raw dirent name at 0x{off:X}')
            key = (pino, name)
            if key not in dirent_latest or vers > dirent_latest[key][0]:
                dirent_latest[key] = (vers, ino)
            elif vers == dirent_latest[key][0]:
                raise ValueError(f'duplicate dirent version at 0x{off:X}')
            counts['dirents'] += 1
        else:
            raise ValueError(f'unexpected JFFS2 node type 0x{nodetype:X} at 0x{off:X}')
        off += (length + 3) & ~3

    children = defaultdict(list)
    for (pino, name), (_, ino) in dirent_latest.items():
        if ino:
            children[pino].append((name, ino))
    paths, inode_paths = {'': 1}, defaultdict(list)
    inode_paths[1].append('')
    todo = [('', 1)]
    seen = 0
    while todo:
        parent, pino = todo.pop(0)
        for encoded_name, ino in children[pino]:
            name = os.fsdecode(encoded_name)
            pathstr = name if not parent else parent + '/' + name
            if pathstr in paths:
                raise ValueError('multiple JFFS2 dirents map to ' + pathstr)
            paths[pathstr] = ino
            inode_paths[ino].append(pathstr)
            if ino in children:
                todo.append((pathstr, ino))
            seen += 1
            if seen > len(dirent_latest) + 1:
                raise ValueError('directory graph cycle')
    real_entries = [(k,v) for k,v in dirent_latest.items() if v[1] != 0]
    if seen != len(real_entries):
        raise ValueError(f'orphan dirents: resolved {seen} of {len(real_entries)}')

    contents, metadata = {}, {}
    for ino, fragments in nodes.items():
        fragments.sort(key=lambda fr: fr[0])
        seen_vers = set()
        for fr in fragments:
            if fr[0] in seen_vers:
                raise ValueError(f'duplicate inode version {fr[0]} for inode {ino}')
            seen_vers.add(fr[0])
        last = fragments[-1]
        _, mode, uid, gid, isize, mtime, _, _, _, _ = last
        if ino not in inode_paths:
            raise ValueError(f'orphan inode {ino}')
        metadata[ino] = (mode, uid, gid, isize, mtime)
        if stat.S_ISREG(mode) or stat.S_ISLNK(mode) or stat.S_ISCHR(mode) or stat.S_ISBLK(mode):
            data = bytearray(isize)
            for vers, _, _, _, _, _, offset, dsize, compr, payload in fragments:
                decoded = decode_fragment(compr, payload, dsize)
                if offset + dsize > isize:
                    raise ValueError(f'fragment past EOF in inode {ino}')
                data[offset:offset + dsize] = decoded
            contents[ino] = bytes(data)
        else:
            for frag in fragments:
                if frag[7] != 0:
                    raise ValueError(f'unexpected nonempty data on non-file inode {ino}')
    # JFFS2 commonly treats inode 1 (the root directory) as implicit.
    # mkfs.jffs2 can emit no raw_inode for inode 1 even when all children are valid.
    # In that case, root metadata CANNOT be independently verified from the image.
    missing_meta = set(paths.values()) - set(metadata)
    if missing_meta - {1}:
        raise ValueError('missing metadata for JFFS2 paths: ' + repr(missing_meta))
    if 1 in missing_meta and inode_paths[1] != ['']:
        raise ValueError('implicit root inode 1 unexpectedly used by another pathname')
    if set(metadata) - set(paths.values()):
        raise ValueError('unreachable inode data')
    return paths, contents, metadata, counts


def compare(image, tarpath):
    paths, contents, meta, counts = parse_image(image)
    tarinfo = {}
    with tarfile.open(tarpath, 'r:') as t:
        for m in t:
            name = norm(m.name)
            if name in tarinfo:
                raise ValueError(f'duplicate TAR entry {name}')
            tarinfo[name] = m
        expected = set(tarinfo)
        actual = set(paths)
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        if missing or extra:
            raise ValueError(f'path mismatch. Missing from JFFS2: {missing[:12]}; unexpected: {extra[:12]}')
        checked = Counter()
        for pathname, m in tarinfo.items():
            ino = paths[pathname]
            if pathname == '' and ino == 1 and ino not in meta:
                if not m.isdir():
                    raise ValueError('synthetic JFFS2 root does not match TAR root type')
                checked['implicit_root_metadata_unverifiable'] += 1
                checked['directories'] += 1
                checked['total'] += 1
                continue
            mode, uid, gid, isize, mtime = meta[ino]
            if (uid, gid) != (m.uid, m.gid):
                raise ValueError(f'UID/GID mismatch: {pathname}, image {(uid,gid)} vs TAR {(m.uid,m.gid)}')
            if (mode & 0o7777) != (m.mode & 0o7777):
                raise ValueError(f'permission mismatch: {pathname}, image {mode & 0o7777:o} vs TAR {m.mode & 0o7777:o}')
            if m.isfile():
                if not stat.S_ISREG(mode):
                    raise ValueError(f'regular file type mismatch {pathname}')
                stream = t.extractfile(m)
                if stream is None:
                    raise ValueError(f'TAR unable to read file {pathname}')
                data = stream.read()
                if isize != len(data) or contents[ino] != data:
                    raise ValueError(f'file byte mismatch {pathname} image={isize} tar={len(data)}')
                checked['regular_files'] += 1
                checked['regular_bytes'] += len(data)
            elif m.isdir():
                if not stat.S_ISDIR(mode):
                    raise ValueError(f'directory mode mismatch {pathname}')
                checked['directories'] += 1
            elif m.issym():
                if not stat.S_ISLNK(mode):
                    raise ValueError(f'symlink type mismatch {pathname}')
                target = m.linkname.encode('utf-8', 'surrogateescape')
                if contents[ino] != target:
                    raise ValueError(f'symlink target mismatch {pathname}')
                checked['symlinks'] += 1
            elif m.islnk():
                if not stat.S_ISREG(mode):
                    raise ValueError(f'hardlink mode mismatch {pathname}')
                target = norm(m.linkname)
                if target not in paths or paths[target] != ino:
                    raise ValueError(f'hardlink inode mismatch {pathname}')
                checked['hardlinks'] += 1
            elif m.ischr() or m.isblk():
                expectedtype = stat.S_ISCHR if m.ischr() else stat.S_ISBLK
                if not expectedtype(mode):
                    raise ValueError(f'device node type mismatch {pathname}')
                checked['device_nodes_mode_only'] += 1
            elif m.isfifo():
                if not stat.S_ISFIFO(mode):
                    raise ValueError(f'FIFO mismatch {pathname}')
                checked['fifos'] += 1
            else:
                raise ValueError(f'unsupported TAR object: {pathname} ({m.type!r})')
            # TAR mtime is exported from Linux FS, but mkfs.jffs2 may normalize
            # to seconds; compare seconds, not subsecond accuracy.
            if (int(m.mtime) & 0xffffffff) != mtime:
                raise ValueError(f'mtime mismatch {pathname}: image={mtime} tar={int(m.mtime)}')
            checked['total'] += 1
    return counts, checked


def make_node(ino, version, mode, content, compr=0, ptime=1234567890):
    if compr == 6:
        payload = zlib.compress(content)
    elif compr == 2:
        if content != b'A' * 9:
            raise ValueError('synthetic RTIME case requires A*9')
        payload = b'A\x00A\x07'
    else:
        payload = content
    data = bytearray(68 + len(payload))
    struct.pack_into('<HHI', data, 0, MAGIC, INODE, len(data))
    struct.pack_into('<III', data, 12, ino, version, mode)
    struct.pack_into('<HH', data, 24, 0, 0)
    struct.pack_into('<IIIIII', data, 28, len(content), ptime, ptime, ptime, 0, len(payload))
    struct.pack_into('<I', data, 52, len(content))
    data[56] = compr
    data[68:] = payload
    struct.pack_into('<I', data, 8, crc32j(data[:8]))
    struct.pack_into('<I', data, 60, crc32j(payload))
    struct.pack_into('<I', data, 64, crc32j(data[:60]))
    return bytes(data)


def make_dirent(pino, ino, name):
    name = name.encode()
    buf = bytearray(40 + len(name))
    struct.pack_into('<HHI', buf, 0, MAGIC, DIRENT, len(buf))
    struct.pack_into('<IIII', buf, 12, pino, 1, ino, 1234567890)
    buf[28] = len(name)
    buf[29] = 8
    buf[40:] = name
    struct.pack_into('<I', buf, 8, crc32j(buf[:8]))
    struct.pack_into('<I', buf, 32, crc32j(buf[:32]))
    struct.pack_into('<I', buf, 36, crc32j(name))
    return bytes(buf)


def self_test():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        time = 1234567890
        nodes = [
            make_node(1, 1, stat.S_IFDIR | 0o755, b'', ptime=time),
            make_dirent(1, 2, 'hello.txt'),
            make_node(2, 1, stat.S_IFREG | 0o644, b'HELLO WORLD\n', compr=6, ptime=time),
            make_dirent(1, 3, 'latest'),
            make_node(3, 1, stat.S_IFLNK | 0o777, b'hello.txt', ptime=time),
            make_dirent(1, 4, 'etc'),
            make_node(4, 1, stat.S_IFDIR | 0o755, b'', ptime=time),
            make_dirent(4, 5, 'run.sh'),
            make_node(5, 1, stat.S_IFREG | 0o755, b'#!/bin/sh\necho ok\n', ptime=time),
            make_dirent(1, 6, 'rtime.bin'),
            make_node(6, 1, stat.S_IFREG | 0o644, b'A' * 9, compr=2, ptime=time),
        ]
        raw = bytearray()
        for n in nodes:
            raw.extend(n)
            raw.extend(b'\xff' * (-len(raw) % 4))
        raw.extend(b'\xff' * (ERASE - len(raw)))
        image = tmp / 'test.img'
        image.write_bytes(raw)
        tarpath = tmp / 'test.tar'
        with tarfile.open(tarpath, 'w') as tar:
            def ent(path, mode, type, payload=b'', linkname=''):
                ti = tarfile.TarInfo(path)
                ti.mtime = time
                ti.uid, ti.gid = 0, 0
                ti.mode, ti.type = mode, type
                ti.linkname = linkname
                ti.size = len(payload) if type == tarfile.REGTYPE else 0
                tar.addfile(ti, io.BytesIO(payload) if ti.size else None)
            ent('.', 0o755, tarfile.DIRTYPE)
            ent('./hello.txt', 0o644, tarfile.REGTYPE, b'HELLO WORLD\n')
            ent('./latest', 0o777, tarfile.SYMTYPE, linkname='hello.txt')
            ent('./etc', 0o755, tarfile.DIRTYPE)
            ent('./etc/run.sh', 0o755, tarfile.REGTYPE, b'#!/bin/sh\necho ok\n')
            ent('./rtime.bin', 0o644, tarfile.REGTYPE, b'A' * 9)
        count, checked = compare(image, tarpath)
        assert checked['total'] == 6 and checked['regular_files'] == 3, checked
        assert count['compression_RTIME'] == 1, count
        # Real mkfs.jffs2 images can omit the root inode 1 raw record.
        # Test that ONLY root is exempt; missing ordinary inode still fails.
        implicit_root = bytearray()
        no_child = bytearray()
        for n in nodes[1:]:
            implicit_root.extend(n)
            implicit_root.extend(b'\xff' * (-len(implicit_root) % 4))
        implicit_root.extend(b'\xff' * (ERASE - len(implicit_root)))
        image.write_bytes(implicit_root)
        _, rootless_checked = compare(image, tarpath)
        assert rootless_checked['total'] == 6, rootless_checked
        assert rootless_checked['implicit_root_metadata_unverifiable'] == 1
        for n in nodes[1:]:
            if n == nodes[2]:  # raw inode for hello.txt, dirent remains
                continue
            no_child.extend(n)
            no_child.extend(b'\xff' * (-len(no_child) % 4))
        no_child.extend(b'\xff' * (ERASE - len(no_child)))
        image.write_bytes(no_child)
        try:
            compare(image, tarpath)
            raise AssertionError('missing non-root inode unexpectedly accepted')
        except ValueError as e:
            assert 'missing metadata' in str(e), str(e)
        image.write_bytes(raw)
        assert unpack_rtime(b'A\x00A\x07', 9) == b'A' * 9
        # Alter a valid uncompressed data fragment AND recompute its data CRC:
        # structural CRC should remain valid, but roundtrip byte comparison must fail.
        altered = bytearray(raw)
        content0 = b'#!/bin/sh\necho ok\n'
        content1 = b'#!/bin/sh\necho no\n'
        start = bytes(altered).find(content0)
        assert start > 68 and len(content0) == len(content1)
        altered[start:start+len(content0)] = content1
        struct.pack_into('<I', altered, start-68+60, crc32j(content1))
        image.write_bytes(altered)
        try:
            compare(image, tarpath)
            raise AssertionError('CRC-clean content change unexpectedly accepted')
        except ValueError as e:
            assert 'byte mismatch' in str(e), str(e)
        image.write_bytes(raw)
        broken = bytearray(raw)
        data_pos = broken.find(b'HELLO WORLD')
        assert data_pos == -1  # zlib-compressed, content is not stored as plaintext
        # Change one SHA-equivalent byte of the compressed payload, must fail CRC check.
        inode_header = bytes(raw).find(struct.pack('<HHI', MAGIC, INODE, 68 + len(zlib.compress(b'HELLO WORLD\n'))))
        assert inode_header >= 0
        broken[inode_header + 68] ^= 1
        image.write_bytes(broken)
        try:
            compare(image, tarpath)
            raise AssertionError('mutated CRC unexpectedly accepted')
        except ValueError as e:
            assert 'CRC' in str(e), str(e)
    print('EBAZ19_V6_SELFTEST_PASS: paths, byte contents, modes, UID/GID, symlinks, ZLIB/RTIME and corruption')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tar', type=Path)
    p.add_argument('--image', type=Path)
    p.add_argument('--report', type=Path)
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args()
    if a.self_test:
        self_test()
        return 0
    if a.tar is None or a.image is None:
        p.error('--tar and --image are required')
    try:
        counts, checked = compare(a.image, a.tar)
    except (ValueError, tarfile.TarError, OSError, zlib.error) as e:
        print('EBAZ19_V6_ROUNDTRIP_FAIL:', e, file=sys.stderr)
        return 1
    lines = [
        'EBAZ19_V6_IMAGE_SHA256: ' + hashlib.sha256(a.image.read_bytes()).hexdigest(),
        'EBAZ19_V6_SOURCE_TAR_SHA256: ' + hashlib.sha256(a.tar.read_bytes()).hexdigest(),
        'EBAZ19_V6_IMAGE_NODES: ' + str(sum(v for k,v in counts.items() if k in ('inode_nodes','dirents'))),
        'EBAZ19_V6_COMPRESSORS: ' + ', '.join(f'{k}={v}' for k,v in sorted(counts.items()) if k.startswith('compression_')),
        'EBAZ19_V6_FILES: ' + ', '.join(f'{k}={v}' for k,v in sorted(checked.items())),
        'EBAZ19_V6_ROUNDTRIP_PASS: filenames, regular file bytes, symlink targets, modes, UID/GID and mtimes match TAR',
    ]
    if checked['device_nodes_mode_only']:
        lines.append('NOTE: device node major/minor numbers not independently verified')
    if checked['implicit_root_metadata_unverifiable']:
        lines.append('NOTE: synthetic JFFS2 inode 1 lacks a raw inode; root UID/GID/mode/mtime cannot be verified against TAR')
    result = '\n'.join(lines) + '\n'
    print(result, end='')
    if a.report:
        if a.report.exists():
            print('EBAZ19_V6_REPORT_NOT_WRITTEN: refusing to overwrite ' + str(a.report), file=sys.stderr)
            return 1
        with a.report.open('x', encoding='utf-8') as fp:
            fp.write(result)
        os.chmod(a.report, 0o600)
    return 0


if __name__ == '__main__':
    sys.exit(main())
