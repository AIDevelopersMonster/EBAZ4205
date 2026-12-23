# EBAZ-28.3D — KonSol EBAZ Loader v0.2.4: автоматическая загрузка `.bit → FPGA → Linux`, 23.12.2026

[Матрица](../../docs/VERIFICATION_MATRIX_RU.md) · [Лаборатория воспроизведения](../../docs/EBAZ-28.3D_KONSOL_AUTO_LINUX_BOOT_RU.md) · [KonSol v0.2.4](../../tools/konsol-ebaz-loader/README_RU.md) · [Предыдущий протокол EBAZ-28.3C](EBAZ-28.3C_ETH125_LINUX_AXI_GPIO_2026-12-20.md)

**Один опытный экземпляр EBAZ4205, один сеанс на хосте Windows (Python 3.14 / Tkinter / pyserial 3.5).** Выдержки взяты из сохранённого журнала `KonSol EBAZ Loader v0.2.4` и последующей ручной проверки в терминале Linux. Локальные сетевые адреса, MAC-адреса и бинарные образы не публикуются. Полный raw-log и `.bit`-файл в репозиторий не включаются.

## 1. Паспорт конфигурации

- **Инструмент:** `KonSol EBAZ Loader v0.2.4` (GUI, кнопка **«Загрузить .bit → FPGA → Linux»**), 42/42 offline модульных теста пройдены перед запуском (`tools/konsol-ebaz-loader/TEST_RESULTS.txt`).
- **Плата и SoC:** EBAZ4205, Xilinx Zynq-7000 `XC7Z010CLG400`, 256 MiB DDR3, 128 MiB SLC NAND, microSD `SC16G` (14.8 GiB, `mmcblk0p1`).
- **Загрузчик и ОС:** штатный U-Boot `2015.07` (Jun 28 2017), штатное ядро `Linux 4.6.0-xilinx` / `PetaLinux 2016.4`, штатный DTB из NAND (`0x800000`, `0x20000`), очищенная корневая JFFS2 `mtd6`.
- **Образ PL (`.bit`):** собственный проверенный `ETH125` (`ps7_reference_bd_wrapper`, Vivado `2025.2.1`, `SW_CRC=164b14a7`, part `7z010clg400`, дата сборки `2026/12/19 18:39:17`, размер файла `2 083 878` байт / `0x1fcc26`, payload `2 083 740` байт, CRC32 `F43B51FE`).
- **UART:** 115200 8N1 (USB–TTL на PS UART `ttyPS0`).

## 2. Автоперехват U-Boot, загрузка в DDR и PCAP (автоматически)

При перезагрузке платы детектор `KonSol` автоматически перехватил окно `autoboot`:

```text
Hit 'd' to stop autoboot(eric):  3
[AUTOBOOT] marker detected; sent d (once). Waiting for U-Boot prompt.
zynq-uboot>
```

После подтверждения сценария **«Загрузить .bit → FPGA → Linux»** загрузчик без ручного ввода команд выполнил проверку U-Boot, передачу по Kermit в DDR (`0x00100000`), проверку CRC32 и конфигурирование PL через PCAP:

```text
LOCAL size=2083878 CRC32=f43b51fe
version
U-Boot 2015.07 (Jun 28 2017 - 21:05:18 +0800)
loadb 0x00100000 115200
## Ready for binary (kermit) download to 0x00100000 at 115200 bps...
## Total Size      = 0x001fcc26 = 2083878 Bytes
## Start Addr      = 0x00100000
crc32 0x00100000 0x1fcc26
crc32 for 00100000 ... 002fcc25 ==> f43b51fe
DDR_CRC_PASS address=0x00100000 size=2083878 CRC32=f43b51fe
fpga loadb 0 0x00100000 0x1fcc26
  design filename = "ps7_reference_bd_wrapper;UserID=0XFFFFFFFF;Version=2025.2.1;SW_CRC=164b14a7"
  part number = "7z010clg400"
  date = "2026/12/19"
  time = "18:39:17"
  bytes in bitstream = 2083740
zynq_align_dma_buffer: Align buffer at 10008a to 100020(swap 1)
echo $?
0
md.l 0xf800700c 1
f800700c: 50021004
FPGA_LOAD_COMMAND_PASS; DONE bit set. Functional tests remain required.
```

## 3. Автоматический запуск штатной Linux без заводского bitstream

Сразу после `PCFG_DONE=1` загрузчик проверил переменные среды и запустил ядро и DTB из NAND, не вызывая штатный `nandboot` (который перезаписал бы PL заводской прошивкой):

```text
md.l 0xf800700c 1
f800700c: 50021004
printenv nandroot kernel_load_address kernel_size devicetree_load_address devicetree_size
nandroot=setenv bootargs 'console=ttyPS0,115200 root=/dev/mtdblock6 rootfstype=jffs2 noinitrd rw rootwait'
kernel_load_address=0x2080000
kernel_size=0x500000
devicetree_load_address=0x2000000
devicetree_size=0x20000
echo $?
0
run nandroot
echo $?
0
nand read ${kernel_load_address} 0x300000 ${kernel_size}
 5242880 bytes read: OK
echo $?
0
nand read ${devicetree_load_address} 0x800000 ${devicetree_size}
 131072 bytes read: OK
echo $?
0
bootm ${kernel_load_address} - ${devicetree_load_address}
## Booting kernel from Legacy Image at 02080000 ...
   Image Name:   Linux-4.6.0-xilinx
   Data Size:    3820688 Bytes = 3.6 MiB
   Verifying Checksum ... OK
## Flattened Device Tree blob at 02000000
   Loading Kernel Image ... OK
   Loading Device Tree to 0f2fe000, end 0f303b90 ... OK
Starting kernel ...
LINUX_BOOT_STARTED; NAND Linux booting with current PL (factory bitstream skipped).
```

Далее `KonSol` автоматически передал UART в интерактивный терминал. Загрузилась `Linux 4.6.0-xilinx` (2 CPU, 256 MiB RAM, JFFS2 rootfs `31:6`, `mmcblk0p1`, `Cadence GEM eth0` + `ICPlus IP101A/G`, `link up (100/Full)`, Dropbear SSH, SNTP) до приглашения `zedboard-zynq7 login:`.

## 4. Функциональная проверка в загруженной Linux

После входа `root` в окне терминала `KonSol` выполнены проверки внешней сети и собственного `AXI GPIO` (`0x41200000`, `LED6` active-low):

```text
root@zedboard-zynq7:~# ping -c 3 8.8.8.8
PING 8.8.8.8 (8.8.8.8): 56 data bytes
64 bytes from 8.8.8.8: seq=0 ttl=117 time=36.722 ms
64 bytes from 8.8.8.8: seq=1 ttl=117 time=36.740 ms
64 bytes from 8.8.8.8: seq=2 ttl=117 time=37.583 ms

--- 8.8.8.8 ping statistics ---
3 packets transmitted, 3 packets received, 0% packet loss
round-trip min/avg/max = 36.722/37.015/37.583 ms
root@zedboard-zynq7:~# devmem 0x41200000 32
0x00000003
root@zedboard-zynq7:~# devmem 0x41200000 32 0
root@zedboard-zynq7:~# devmem 0x41200000 32 3
```

Подтверждение оператора: **«Светодиоды загорелись и потухли»**. Реакция `0x41200000` (начальное значение `0x00000003`, включение по `0`, выключение по `3`) дополнительно подтверждает, что под Linux сохранилась именно собственная `ETH125` PL (в заводской PL этот `AXI GPIO` отсутствует).

## 5. Наблюдаемые замечания и границы результата

| Проверка | Статус | Основание / ограничение |
|---|---|---|
| Автоперехват `autoboot` (`d`) в GUI `KonSol v0.2.4` | **PASS** | Один символ `d`, переход в `zynq-uboot>` |
| Автоматический цикл `upload → CRC32 → PCAP → bootm` | **PASS** | Без ручных команд U-Boot, `CRC32=F43B51FE`, `DONE=1`, `Starting kernel ...` |
| Linux Ethernet 100/Full и внешний ICMP с собственной PL | **PASS** | `ping -c 3 8.8.8.8`, 3/3, 0% loss (`36.7–37.6 ms`) |
| Linux MMIO `AXI GPIO 0x41200000` (`LED6` ON/OFF) | **PASS** | `devmem` чтение `0x00000003`, запись `0` и `3`, визуальное подтверждение оператора |
| Состояния `1` и `2` в этом сеансе, readback после записи | **Не повторялись** | Ранее проверены в EBAZ-28.2H/28.2R/28.3C |
| CLI `--boot-linux` / `--wait-login` и кнопка «Загрузить Linux (текущая PL)» отдельно | **OFFLINE PASS / HW PENDING** | Проверены в `tests/test_boot_linux.py` (42/42); отдельный физический прогон CLI не делался |
| SSH, TFTP, собственный DTB/драйвер `AXI GPIO`, независимый cold boot | **PENDING** | Следующие этапы проекта |

**Известные штатные особенности среды (на работу не влияют, не исправлялись в этом опыте):**
- `macb e000b000.ethernet eth0: unable to generate target frequency: 25000000 Hz` — прежнее предупреждение тактирования `macb` при работающем линке `100/Full`.
- `udhcpc` при первом старте в init уходит в фон до поднятия линка (`No lease, forking to background`), затем получает адрес автоматически.
- При логине `root` по UART утилита BusyBox `resize` отправляет ANSI-запрос размера терминала (`ESC 7 ESC [r ESC [999;999H ESC [6n`); окно терминала `KonSol` пока не эмулирует VT100 и отображает эти байты как текст до таймаута или `Ctrl+C`.
- Прежние предупреждения ядра по `rtc-pcf8563`, `gpiod_set_value: invalid GPIO`, `42c00000.serial` (из штатного DTB), `FAT-fs (mmcblk0p1)` и `jffs2_sum_write_data` сохраняются, так как штатный DTB и rootfs не модифицировались.
- `KonSol` не отправляет команд записи в NAND (`nand write/erase`, `saveenv`), однако штатная Linux монтирует `mtd6` JFFS2 в режиме `rw`. После обычного холодного перезапуска без `KonSol` плата вновь загрузит заводской bitstream из NAND.
