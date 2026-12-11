#!/usr/bin/env python3
"""Read-only JFFS2 stored-header / dirent / inode-data CRC validator.

Usage: python3 04_verify_jffs2.py candidate.img
       python3 04_verify_jffs2.py --self-test

Works on little-endian JFFS2 images, including FF-padded NAND partition images.
Does NOT emulate kernel mounting or prove bootability and NAND flashability.
"""
import argparse
from collections import Counter
from pathlib import Path
import struct
import sys
import zlib

JFFS2_MAGIC = 0x1985
ERASE_SIZE = 131072


def crc32j(data):
    return (zlib.crc32(data, 0xFFFFFFFF) ^ 0xFFFFFFFF) & 0xFFFFFFFF


def read_u32(data, off):
    return struct.unpack_from('<I', data, off)[0]


def check(raw, verbose=False):
    counters = Counter()
    problems = []
    off, total_size = 0, len(raw)
    while off < total_size:
        rest = total_size - off
        if rest < 4:
            if raw[off:] != b'\xff' * rest:
                problems.append('Non-FF trailing bytes at 0x%X' % off)
            break
        first4 = raw[off:off + 4]
        if first4 == b'\xff' * 4:
            # Fast path for an entirely erased / padded eraseblock tail.
            block_end = min(((off // ERASE_SIZE) + 1) * ERASE_SIZE, total_size)
            rest_of_block = raw[off:block_end]
            if rest_of_block == b'\xff' * len(rest_of_block):
                off = block_end
            else:
                off += 4
            continue
        if rest < 12:
            problems.append('Truncated JFFS2 header at 0x%X' % off)
            break
        magic, node_type, node_length, stored_hcrc = struct.unpack_from('<HHII', raw, off)
        if magic != JFFS2_MAGIC:
            problems.append('Unexpected non-FF data at 0x%X (magic 0x%04X)' % (off, magic))
            break
        if node_length < 12 or node_length > rest:
            problems.append('Invalid JFFS2 node length %d at 0x%X' % (node_length, off))
            break
        if off // ERASE_SIZE != (off + node_length - 1) // ERASE_SIZE:
            problems.append('JFFS2 node crosses eraseblock boundary at 0x%X' % off)
            break
        if crc32j(raw[off:off + 8]) != stored_hcrc:
            problems.append('Header CRC mismatch at 0x%X' % off)
        if node_type == 0xE002:  # JFFS2_NODETYPE_INODE
            counters['raw_inode'] += 1
            if node_length < 68:
                problems.append('Short raw_inode at 0x%X' % off)
            else:
                csize = read_u32(raw, off + 48)
                compr = raw[off + 56]
                counters['compression_%d' % compr] += 1
                if compr not in (0, 1, 2, 6):
                    problems.append('Unapproved compression type %d at 0x%X (target Linux 4.6 capability unverified)' % (compr, off))
                data_crc = read_u32(raw, off + 60)
                node_crc = read_u32(raw, off + 64)
                if crc32j(raw[off:off + 60]) != node_crc:
                    problems.append('Inode metadata CRC mismatch at 0x%X' % off)
                if 68 + csize > node_length:
                    problems.append('Invalid csize at 0x%X' % off)
                elif crc32j(raw[off + 68:off + 68 + csize]) != data_crc:
                    problems.append('Inode data CRC mismatch at 0x%X' % off)
        elif node_type == 0xE001:  # JFFS2_NODETYPE_DIRENT
            counters['dirent'] += 1
            if node_length < 40:
                problems.append('Short raw_dirent at 0x%X' % off)
            else:
                name_size = raw[off + 28]
                node_crc = read_u32(raw, off + 32)
                name_crc = read_u32(raw, off + 36)
                if crc32j(raw[off:off + 32]) != node_crc:
                    problems.append('Dirent metadata CRC mismatch at 0x%X' % off)
                if 40 + name_size > node_length:
                    problems.append('Invalid name length at 0x%X' % off)
                elif crc32j(raw[off + 40:off + 40 + name_size]) != name_crc:
                    problems.append('Dirent name CRC mismatch at 0x%X' % off)
        else:
            counters['other_nodes'] += 1
            if verbose:
                print('NOTE: node type 0x%04X at 0x%X (header-only verified)' % (node_type, off))
        counters['total_nodes'] += 1
        off += (node_length + 3) & ~3
    return counters, problems


def selftest():
    # Synthesize correct JFFS2 dirent + inode without requiring mkfs.jffs2.
    name = b'hello.txt'
    head = bytearray(40)
    struct.pack_into('<HHI', head, 0, JFFS2_MAGIC, 0xE001, 40 + len(name))
    struct.pack_into('<IIII', head, 12, 1, 1, 13, 0)
    head[28] = len(name)
    head[29] = 8
    struct.pack_into('<I', head, 8, crc32j(head[:8]))
    struct.pack_into('<I', head, 32, crc32j(head[:32]))
    struct.pack_into('<I', head, 36, crc32j(name))
    node = bytearray(68)
    contents = b'abc-test\n'
    struct.pack_into('<HHI', node, 0, JFFS2_MAGIC, 0xE002, 68 + len(contents))
    struct.pack_into('<I', node, 12, 13)
    struct.pack_into('<I', node, 16, 1)
    struct.pack_into('<I', node, 20, 0o100644)
    struct.pack_into('<I', node, 28, len(contents))
    struct.pack_into('<I', node, 48, len(contents))
    struct.pack_into('<I', node, 52, len(contents))
    struct.pack_into('<I', node, 8, crc32j(node[:8]))
    struct.pack_into('<I', node, 60, crc32j(contents))
    struct.pack_into('<I', node, 64, crc32j(node[:60]))
    data = head + name
    data.extend(b'\xff' * ((-len(data)) % 4))
    data.extend(node + contents)
    data.extend(b'\xff' * (ERASE_SIZE - len(data)))
    counts, errs = check(bytes(data))
    assert not errs, errs
    assert counts['raw_inode'] == 1 and counts['dirent'] == 1
    broken = bytearray(data)
    contents_offset = (40 + len(name) + 3) & ~3
    broken[contents_offset + 68] ^= 0x01
    _, errs = check(bytes(broken))
    assert any('data CRC mismatch' in x for x in errs), errs
    print('SELFTEST_PASS: valid JFFS2 dirent/inode and corrupted data detection')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('image', nargs='?', type=Path)
    p.add_argument('--self-test', action='store_true')
    p.add_argument('--verbose', action='store_true')
    args = p.parse_args()
    if args.self_test:
        selftest()
        return 0
    if not args.image:
        p.error('provide the JFFS2 image or --self-test')
    data = args.image.read_bytes()
    counts, problems = check(data, args.verbose)
    print('File:', args.image)
    print('Bytes:', len(data))
    print('Nodes:', counts['total_nodes'], '(raw_inode=%s, dirent=%s, other=%s)' %
          (counts['raw_inode'], counts['dirent'], counts['other_nodes']))
    types = ', '.join('%s=%s' % (k, v) for k, v in sorted(counts.items()) if k.startswith('compression_'))
    print('Compression types:', types or 'none')
    print('JFFS2 stored CRC and structure errors:', len(problems))
    for issue in problems[:30]:
        print('ERROR:', issue)
    if len(problems) > 30:
        print('... %d more errors omitted' % (len(problems) - 30))
    print('JFFS2_CRC_PASS' if not problems and counts['total_nodes'] else 'JFFS2_CRC_FAIL')
    return 0 if not problems and counts['total_nodes'] else 1


if __name__ == '__main__':
    sys.exit(main())
