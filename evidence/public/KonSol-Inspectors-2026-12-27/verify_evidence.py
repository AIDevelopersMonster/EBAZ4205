"""Verify original hardware snapshots and reproduce observed changes, without a board."""
import argparse
import hashlib
import json
from pathlib import Path
import zlib

ROOT = Path(__file__).resolve().parent
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bit', type=Path, help='Optional locally held original bitstream')
    args = parser.parse_args()
    m = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
    for exp in m['experiments']:
        version = exp['version']
        previous = None
        counts = []
        for entry in exp['captures']:
            raw = (ROOT / entry['path']).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == entry['sha256'], entry['path']
            regs = json.loads(raw)['registers']
            assert len(regs) == (44 if version == '0.4.1' else 20)
            if previous is not None:
                assert previous.keys() == regs.keys()
                diff = [(k, previous[k], regs[k]) for k in regs if previous[k] != regs[k]]
                counts.append(len(diff))
                for k,a,b in diff: print(k,a,'->',b)
            previous = regs
        expected = m['observations']['clock_changed_registers' if version == '0.4.1' else 'reset_changed_registers']
        assert counts == expected
        print(version, 'SHA256 PASS', len(exp['captures']), 'changed registers:', counts)
    if args.bit:
        b = args.bit.read_bytes()
        assert len(b) == m['bitstream']['size']
        assert hashlib.sha256(b).hexdigest() == m['bitstream']['sha256']
        assert f'{zlib.crc32(b):08X}' == m['bitstream']['crc32']
        # Reproduce observed U-Boot DMA alignment and byte swap. Not a programming routine.
        payload = b[0x8a:]
        assert len(payload) % 4 == 0
        swapped = b''.join(payload[i:i+4][::-1] for i in range(0,len(payload),4))
        buf = bytearray(b)
        buf[0x20:0x20+len(swapped)] = swapped
        crc = f'{zlib.crc32(buf):08X}'
        assert crc == m['observations']['pcap_transformed_crc32']
        print('Original and modelled post-PCAP CRC32 PASS:', m['bitstream']['crc32'], crc)
if __name__ == '__main__':
    main()
