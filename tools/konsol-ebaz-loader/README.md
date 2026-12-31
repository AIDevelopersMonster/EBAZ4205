# KonSol v1.0.0 • [Capture All — запуск и проверка](START_RU.md)

**[EBAZ-29.7 · Собственный Device Tree из DDR](../../labs/EBAZ-29/part-7/README.md)** · [Видео](https://youtu.be/Xe35LXHjFW4) · [KonSol 1.4.1 + ETH125 + проекты ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-7/EBAZ-29.7-KonSol-1.4.1.zip) · [Протокол](../../labs/EBAZ-29/part-7/BOARD_RU.md) · [Повторение](../../labs/EBAZ-29/part-7/REPRODUCE.md)

[Видео о выпуске KonSol v1.0.0 Stable](https://youtu.be/mZJh5eqh2w0)

[v1.0.0 Stable — изменения и результаты проверки](RELEASE_RU.md)

[ZIP с bitstream](KonSol_EBAZ_Loader_v1.0.0_Stable.zip) · [SHA256](KonSol_EBAZ_Loader_v1.0.0_Stable.zip.sha256) · [Приёмка на плате](../../evidence/public/KonSol-Stable-2026-12-30/README.md)

При запуске из исходников файл .bit можно взять из папки bit внутри ZIP. Для Capture All загрузка .bit не требуется.

## Previous version
# KonSol EBAZ Loader v0.10.0 — Hardware Contract Inspector (candidate)

[Hardware Contract guide (RU)](HARDWARE_CONTRACT_INSPECTOR_RU.md). Offline cross-layer checks of Clock, Reset, MIO/EMIO, AXI, Device Tree and Driver evidence. ETH125 reference, limited HWH/XSA/JSON import, baseline comparison and self-contained verifiable JSON/TXT. 214/214 offline tests; Windows GUI and fresh hardware cycle pending.

## KonSol EBAZ Loader v0.9.0 — Driver Inspector (hardware verified, SSH DIRECT)

[Driver Inspector guide (RU)](DRIVER_INSPECTOR_RU.md). SSH DIRECT: registered and bound drivers, selected sysfs buses/classes, loaded modules, MMIO/IRQ metadata, kernel log, structural comparisons, automatic archives. 188/188 automated tests on Linux host; physical board acceptance 28 Dec 2026: 3/3 captures, 41 devices, 124 registered drivers, 96 class devices, 35/35 DT links, 2–3 s each, zero structural changes. [Evidence](../../evidence/public/KonSol-Driver-2026-12-28/README.md) · [Video](https://youtu.be/R1qNux2Pfi8).

## KonSol EBAZ Loader v0.8.1 — hardware verified (SSH DIRECT)

[Device Tree Inspector guide (RU)](DEVICE_TREE_INSPECTOR_RU.md). Full live Linux DT via SSH; lossless property bytes, tree, provider references, exact sysfs of_node links, ETH125 reference and snapshot diffs; 165/165 offline tests. Hardware acceptance 28 Dec 2026: 3/3 identical live snapshots; 60 nodes, 418 properties, 35 driver links, 34,147 bytes, ~3 s per capture. [Evidence](../../evidence/public/KonSol-Device-Tree-2026-12-28/README.md) · [Video](https://youtu.be/YhMhOYbObPU).

## KonSol EBAZ Loader v0.7.3 — hardware verified (SSH DIRECT)

[AXI Inspector (RU)](AXI_INSPECTOR_RU.md) · [SSH Transport (RU)](SSH_TRANSPORT_RU.md) · [Evidence](../../evidence/public/KonSol-AXI-SSH-2026-12-28/README.md) · [Video](https://youtu.be/PzJh7ge50NY). Four identical SSH snapshots at ~2 s per capture (20 iomem / 37 DT reg / 36 platform devices), 140/140 offline tests. UART remains the U-Boot/control path, TFTP the DDR upload path, and SSH the Linux metadata path. RAM staging is not hardware-verified.

[Exact tested educational bitstream archive](../../evidence/public/KonSol-AXI-SSH-2026-12-28/artifacts/ebaz28_eth125_mii_TEST.zip): extract to `bit/` only on a verified compatible board. No private keys or local credentials included.

## Previous hardware-validated release v0.6.0


[MIO / EMIO Inspector guide (RU)](MIO_INSPECTOR_RU.md): 58 mandatory SLCR + 8 conditional GPIO registers, all 54 MIO multiplexers, 64 logical EMIO channels, comparisons and automatic evidence archive. Read-only. Hardware acceptance: 66/66, 66/66, 58/58 (GPIO gated under Linux); 114 automated tests PASS. [Evidence](../../evidence/public/KonSol-MIO-EMIO-2026-12-28/README.md) · [Video](https://youtu.be/S4StRxHhmmc).

## Previous hardware validated release v0.5.0


20 UG585 SLCR reset registers, read-only, 56 named fields. Clock Inspector retained. 103 automated tests passed; 7 live reset snapshots (20/20 each). [Reset guide](RESET_INSPECTOR_RU.md) · [Hardware evidence](../../evidence/public/KonSol-Inspectors-2026-12-27/README.md) · [Video](https://youtu.be/QgwNsqObRXw).

[Русская документация и пошаговый практикум](README_RU.md) · [KonSol EBAZ Loader video demonstration](https://youtu.be/Vnt-NxRe01s) · [EBAZ4205 video index (RU/EN)](../../VIDEO_INDEX.md)

A standalone Python/Tkinter desktop tool and CLI for EBAZ4205 (Zynq-7010).
Developed within the KonSol project through collaborative engineering by
the human experimenter and ChatGPT.

## New in 0.4.1: one experiment, one folder

Every GUI launch creates a unique portable experiment folder beside the app.
Live captures, full snapshots, field-level comparison reports, SHA256 manifest,
UART and managed-operation logs are stored automatically. Reloaded references
and recalculations never overwrite the original live snapshot. The default
comparison uses the preceding successful live capture and displays all 44
registers (optional changes-only filter). Open the experiment folder from the
GUI; use New experiment to start a separate evidence set. The local bit/
directory is created automatically. These runtime directories are git-ignored.
No user bitstreams or private logs are distributed in the public repository.

## Clock Inspector

Read-only SLCR diagnostics for Zynq-7000. Open **Clock Inspector** beside the UART
terminal. It can read a confirmed U-Boot or supported Linux root prompt,
decode 44 documented registers (162 named/special fields plus reserved masks),
display calculated PLL/CPU/DDR/PCAP/FCLK/peripheral clocks and independent gates,
and compare captures with an archived baseline. No hardware write command or
debugfs mount is required. External MII/EMIO/MIO rates are not inferred.

Use **Reference** to see the archived 24 December 2026 Linux dump without UART;
this is an historical sample, not a fresh hardware measurement. The nominal
PS_CLK is editable. Capture, import, compare and export JSON/TXT. No host-specific
paths or port defaults are imposed. See [CLOCK_INSPECTOR_RU.md](CLOCK_INSPECTOR_RU.md)
for the test procedure and supported scope.

Status: v0.4.0 Windows GUI and live U-Boot/Linux captures verified on EBAZ4205
on 27 December 2026. v0.4.1: 92 automated tests passed; the revised GUI and
automatic evidence workflow passed hardware/Windows acceptance (4 snapshots, 44/44 each).
Do not treat a decoded frequency as an oscilloscope measurement.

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
## v0.2.4 — Automated NAND Linux boot with custom PL

Implements the EBAZ-28.3C boot sequence in both GUI and CLI without calling
stock `nandboot` (which would reload the factory bitstream):

- Verifies `PCFG_DONE` (`0xf800700c` bit 2) and required U-Boot environment
  variables (`nandroot`, `kernel_load_address`, `kernel_size`,
  `devicetree_load_address`, `devicetree_size`).
- Runs `run nandroot`, reads kernel (`0x300000`) and DTB (`0x800000`) from NAND
  checking both `bytes read: OK` and `echo $? == 0`, then executes `bootm` and
  confirms `Starting kernel ...`.
- GUI adds one-click **Upload .bit → FPGA → Linux** (`deploy`) and standalone
  **Boot Linux (current PL)** (`boot_linux`), handing UART straight back to the
  live terminal to stream Linux boot until `zedboard-zynq7 login:`.
- CLI adds `boot-linux`, `--boot-linux` (for `upload --program` and `program`),
  and `--wait-login`.
- Offline unit test suite expanded to 42 tests (see `TEST_RESULTS.txt`).
- **Hardware verified on Dec 23, 2026 (BOARD PASS, one board / one session):**
  GUI auto-break into U-Boot, Kermit upload of verified custom `ETH125` `.bit`
  (2,083,878 B, CRC32 `F43B51FE`), PCAP (`exit 0`, `PCFG_DONE=1`), automated
  NAND Linux boot skipping factory PL, Linux ICMP (`8.8.8.8`, 3/3, 0% loss),
  and AXI GPIO `0x41200000` LED6 control. See
  [EBAZ-28.3D evidence](../../evidence/public/EBAZ-28.3D_KONSOL_V024_AUTO_LINUX_2026-12-23.md)
  and [reproducibility lab guide (RU)](../../docs/EBAZ-28.3D_KONSOL_AUTO_LINUX_BOOT_RU.md).
## v0.2.5 — Launch-directory `.bit` workflow

- File open and log save dialogs start in the loader launch directory (or its
  `bit/` subfolder when present) instead of the user's home directory.
- Added a local `.bit` quick-selector in the GUI (scanning the launch folder
  and `bit/`; never auto-selected on startup).
- Added a **Save .bit to loader folder** action that validates the Xilinx
  `7z010clg400` header, copies the file locally, verifies CRC32, and asks
  before overwriting a differing file.
- CLI bare filenames also resolve against `./bit/` if not found in cwd.
- `.gitignore` already ignores `*.bit` and `EBAZ_*.txt`.
- Offline test suite expanded to 48 tests (`TEST_RESULTS.txt`).

## v0.3.0 — Fast TFTP (Ethernet) DDR transport & VT100 `resize` fix

- Added a two-tab left panel in GUI (**Загрузка** + **Сеть / TFTP**) and a
  DDR transport selector (`TFTP` fast path vs `UART Kermit` reserve/diagnostic).
- Built-in zero-dependency read-only single-file TFTP server (`ebaz_tftp.py`,
  RFC 1350 + `blksize`/1468 + `tsize`), plus external TFTP server support.
- Checks `PCFG_DONE=1` before Ethernet operations, sets `serverip` after
  `dhcp` (RAM-only, no `saveenv`), verifies `Bytes transferred`, `echo $?`,
  and independent DDR `crc32`.
- Added `TerminalFilter` and automatic VT100 `ESC[6n` (`resize`) response
  with live terminal dimensions so Linux login has no escape-code artifacts
  or pause, and `root@zedboard-zynq7:~#` is detected immediately.
- CLI `upload` supports `--transport tftp`, `--serverip`, `--external-tftp`,
  `--no-dhcp`, and `--ipaddr`.
- Offline test suite expanded to 62 tests (`TEST_RESULTS.txt`).
- **Hardware verified on Dec 23, 2026 (BOARD PASS, GUI, one board / one session):**
  auto-break into U-Boot, `UBOOT_NET_PASS` (`dhcp` 1842 ms, `serverip` set after `dhcp`),
  built-in read-only TFTP upload of `ETH125` `.bit` (2,083,878 B, `blksize=1468`,
  `367.2 KiB/s`, ~5.5 s, CRC32 `F43B51FE`), PCAP (`exit 0`, `PCFG_DONE=1`), automated
  NAND Linux boot skipping factory PL, clean `root` login with VT100 `resize` auto-reply,
  `ping -c 3 8.8.8.8` (3/3, 0% loss), and `AXI GPIO 0x41200000` LED6 (`1`, `2`, `3`, `0`, `3`).
  CLI `--transport tftp` remains offline-tested / HW `PENDING`. See
  [EBAZ-28.3E evidence](../../evidence/public/EBAZ-28.3E_KONSOL_V030_TFTP_RESIZE_2026-12-23.md)
  and [reproducibility guide (RU)](../../docs/EBAZ-28.3E_KONSOL_TFTP_RESIZE_RU.md).
