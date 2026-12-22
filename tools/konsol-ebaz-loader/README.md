# KonSol EBAZ Loader v0.2.3

[Русская документация и пошаговый практикум](README_RU.md) · [KonSol EBAZ Loader video demonstration](https://youtu.be/Vnt-NxRe01s) · [EBAZ4205 video index (RU/EN)](../../VIDEO_INDEX.md)

A standalone Python/Tkinter desktop tool and CLI for EBAZ4205 (Zynq-7010).
Developed within the KonSol project through collaborative engineering by
the human experimenter and ChatGPT.

## Quick start

Requirements: Python 3.9+, Tkinter, pyserial 3.5, a compatible UART adapter,
and an already working EBAZ4205 U-Boot 2015.07 environment.

From this directory on Windows:

```powershell
py -3 -m pip install -r requirements.txt
py -3 -m unittest discover -s tests -v
py -3 ebaz_gui.py
```

On Linux/macOS, substitute `python3` for `py -3` and configure serial access.
Windows is the hardware-tested host platform for the earlier releases;
other hosts and v0.2.3 have not been tested with physical hardware.

Select the actual serial port in the GUI (115200, 8N1), connect, and
confirm that the board is at `zynq-uboot>`. Use the 4 KiB test file first.
Expected CRC32: `a2912082`. Select a known, board-compatible .bit file
only after successful DDR testing.

## Features and boundaries

- Single-owner UART terminal with command history and log export.
- Optional automatic stop on the exact EBAZ autoboot marker, using `d`.
- Prompt-aware software restart (`reset` in U-Boot / `reboot` at the
  supported Linux root prompt), with user confirmation.
- Kermit upload to DDR at 0x00100000, maximum 3 MiB; CRC32 verification.
- Separate FPGA PCAP programming with .bit header, DDR CRC, return code
  and DONE checks. DONE does not prove functional or electrical compatibility.
- No automatic NAND writes; manual terminal commands are unrestricted.
- Target-specific prompts and memory layout are intentional.
  No host-specific COM port or file path is required.

Never program an unknown or incompatible bitstream. DDR and PL cannot
be assumed to survive a restart. No factory firmware, private images,
keys or personal logs are included.

## Evidence

Hardware logs from Dec 20, 2026 confirmed the earlier GUI probe,
4 KiB transfer and independent CRC verification. The CLI transferred a
2,083,878-byte .bit (CRC32 f43b51fe) and confirmed PCAP command success
and DONE. The operator reported successful v0.2.2 use; the supplied
UART log specifically demonstrates probe/upload/CRC, not restart or PCAP GUI.
v0.2.3 is a portability/branding revision, tested offline (see TEST_RESULTS.txt).

## Roadmap

U-Boot Explorer, PS/PL register explorer, Device Tree inspection,
on-board peripheral and Linux driver diagnostics, RAM-only Linux kernel /
DTB / initramfs boot, reproducible laboratory scripts. These are future modules,
not current features.
