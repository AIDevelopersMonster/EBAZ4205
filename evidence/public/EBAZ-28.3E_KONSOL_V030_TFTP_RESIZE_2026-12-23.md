# EBAZ-28.3E — KonSol EBAZ Loader v0.3.0: TFTP-загрузка `.bit → FPGA → Linux` и фикс VT100 `resize`, 23.12.2026

[Матрица](../../docs/VERIFICATION_MATRIX_RU.md) · [Лаборатория воспроизведения](../../docs/EBAZ-28.3E_KONSOL_TFTP_RESIZE_RU.md) · [KonSol v0.3.0](../../tools/konsol-ebaz-loader/README_RU.md) · [Предыдущий протокол EBAZ-28.3D](EBAZ-28.3D_KONSOL_V024_AUTO_LINUX_2026-12-23.md) · [Видеозапись опыта](https://youtu.be/bm7uBsmYzo0)

**Один опытный экземпляр EBAZ4205, один сеанс GUI на хосте Windows (Python 3.14 / Tkinter / pyserial 3.5).** Выдержки составлены по сохранённому журналу сеанса `KonSol EBAZ Loader v0.3.0` (`EBAZ_20261223_190622.txt`, 796 строк) и визуальному подтверждению оператора. Локальные IPv4-адреса заменены на `<IP_ПК>` и `<IP_ПЛАТЫ>`, MAC-адрес и бинарный `.bit`-файл исключены, полный raw-log в репозиторий не публикуется.

*(Видеозапись опыта: [YouTube, 13:38](https://youtu.be/bm7uBsmYzo0) — дополняет протокол, но не заменяет приведённые выдержки и ограничения.)*

## 1. Паспорт конфигурации

- **Инструмент:** `KonSol EBAZ Loader v0.3.0` (GUI, встроенный read-only TFTP-сервер `ebaz_tftp.py`, `TerminalFilter` с автоответом VT100 `resize`), 62/62 offline модульных теста пройдены (`tools/konsol-ebaz-loader/TEST_RESULTS.txt`).
- **Плата и SoC:** EBAZ4205, Xilinx Zynq-7000 `XC7Z010CLG400`, 256 MiB DDR3, 128 MiB SLC NAND, microSD `SC16G` (14.8 GiB, `mmcblk0p1`).
- **Загрузчик и ОС:** штатный U-Boot `2015.07` (Jun 28 2017), штатное ядро `Linux 4.6.0-xilinx` / `PetaLinux 2016.4`, штатный DTB из NAND (`0x800000`, `0x20000`), очищенная корневая JFFS2 `mtd6`.
- **Образ PL (`.bit`):** собственный проверенный `ebaz28_eth125_mii_TEST.bit` (`ps7_reference_bd_wrapper`, Vivado `2025.2.1`, `SW_CRC=164b14a7`, part `7z010clg400`, дата сборки `2026/12/19 18:39:17`, размер файла `2 083 878` байт / `0x1fcc26`, payload `2 083 740` байт, CRC32 `F43B51FE`).
- **Каналы:** UART `COM4`, 115200 8N1 (управление, логи, резервный канал Kermit); Ethernet `Gem.e000b000` + TFTP UDP-порт `69`, `blksize=1468` (передача `.bit` в DDR).

## 2. Автоперехват U-Boot, статус PL и проверка сети

```text
[COM] COM4 / 115200 / 8N1
...
Hit 'd' to stop autoboot(eric):  3
[AUTOBOOT] marker detected; sent d (once). Waiting for U-Boot prompt.
zynq-uboot> version
U-Boot 2015.07 (Jun 28 2017 - 21:05:18 +0800)
zynq-uboot>
UBOOT_PROBE_PASS
md.l 0xf800700c 1
f800700c: 5802100f                               ...X
zynq-uboot> setenv autoload no
echo $?
0
dhcp
Gem.e000b000 Waiting for PHY auto negotiation to complete.... done
Gem.e000b000----100----4047----
BOOTP broadcast 1
BOOTP broadcast 2
BOOTP broadcast 3
BOOTP broadcast 4
DHCP client bound to address <IP_ПЛАТЫ> (1842 ms)
echo $?
0
setenv serverip <IP_ПК>
echo $?
0
ping <IP_ПК>
Using Gem.e000b000 device
host <IP_ПК> is alive
zynq-uboot>
UBOOT_NET_PASS serverip=<IP_ПК>
```

Примечание: исходное значение `DEVCFG.INT_STS (0xf800700c) = 0x5802100f` содержит установленный бит 2 (`PCFG_DONE_INT = 1`), а также ранее зафиксированные флаги инициализации/сброса (биты 0, 1, 3, 27); после свежей загрузки `.bit` через `fpga loadb` регистр принял значение `0x50021004`. Команда `setenv serverip` выполнена строго после `dhcp` (RAM-only, без `saveenv`).

## 3. Быстрая загрузка `.bit` по TFTP, CRC32 и PCAP

```text
LOCAL size=2083878 CRC32=f43b51fe
md.l 0xf800700c 1
f800700c: 5802100f                               ...X
setenv autoload no
echo $?
0
dhcp
DHCP client bound to address <IP_ПЛАТЫ> (1823 ms)
echo $?
0
setenv serverip <IP_ПК>
echo $?
0
[TFTP] Клиент <IP_ПЛАТЫ>:<UDP_PORT> запросил ebaz28_eth125_mii_TEST.bit (2083878 B, blksize=1468)
[TFTP] Передача завершена: 2083878 байт
tftpboot 0x00100000 ebaz28_eth125_mii_TEST.bit
Using Gem.e000b000 device
TFTP from server <IP_ПК>; our IP address is <IP_ПЛАТЫ>
Filename 'ebaz28_eth125_mii_TEST.bit'.
Load address: 0x100000
Loading: * T #################################################################
	 #################################################################
	 ############
	 367.2 KiB/s
done
Bytes transferred = 2083878 (1fcc26 hex)
echo $?
0
crc32 0x00100000 0x1fcc26
crc32 for 00100000 ... 002fcc25 ==> f43b51fe
DDR_CRC_PASS address=0x00100000 size=2083878 CRC32=f43b51fe
crc32 0x00100000 0x1fcc26
crc32 for 00100000 ... 002fcc25 ==> f43b51fe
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
f800700c: 50021004                               ...P
FPGA_LOAD_COMMAND_PASS; DONE bit set. Functional tests remain required.
```

Оценка времени передачи при наблюдаемой скорости `367.2 KiB/s`: `~5,5 с` на `2 083 878` байт (`~33×` быстрее теоретического минимума UART 115200 — `~181 с` без учёта накладных расходов Kermit). Один ранний повтор `* T` в начале TFTP-сессии не нарушил целостность передачи.

## 4. Автоматический запуск штатной Linux и чистый вход VT100

```text
md.l 0xf800700c 1
f800700c: 50021004                               ...P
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
...
PetaLinux 2016.4 zedboard-zynq7 /dev/ttyPS0

zedboard-zynq7 login: root
root@zedboard-zynq7:~#
```

После ввода `root` управляющие последовательности BusyBox `resize` (`ESC 7`, `ESC [r`, `ESC [999;999H`, `ESC [6n`) в выводе и сохранённом журнале отсутствуют (`0` байт `ESC`), `^C` не потребовался.

## 5. Проверка внешней сети и `AXI GPIO` (`LED6`) под Linux

```text
root@zedboard-zynq7:~# ping -c 3 8.8.8.8
PING 8.8.8.8 (8.8.8.8): 56 data bytes
64 bytes from 8.8.8.8: seq=0 ttl=113 time=42.294 ms
64 bytes from 8.8.8.8: seq=1 ttl=113 time=42.042 ms
64 bytes from 8.8.8.8: seq=2 ttl=113 time=42.020 ms

--- 8.8.8.8 ping statistics ---
3 packets transmitted, 3 packets received, 0% packet loss
round-trip min/avg/max = 42.020/42.118/42.294 ms
root@zedboard-zynq7:~# devmem 0x41200000 32
0x00000003
root@zedboard-zynq7:~# devmem 0x41200000 32 1
root@zedboard-zynq7:~# devmem 0x41200000 32 2
root@zedboard-zynq7:~# devmem 0x41200000 32 3
root@zedboard-zynq7:~# devmem 0x41200000 32 0
root@zedboard-zynq7:~# devmem 0x41200000 32 3
```

Подтверждение оператора: **«Светодиоды отработали штатно»** (все четыре состояния `LED6` — `1`, `2`, `3`, `0`, возврат в `3` — active-low, визуально зафиксированы также в видеозаписи).

## 6. Сводка и границы результата

| Проверка | Статус | Основание / ограничение |
|---|---|---|
| Автоперехват `autoboot` (`d`) в GUI `KonSol v0.3.0` | **PASS** | Один символ `d`, переход в `zynq-uboot>`, `UBOOT_PROBE_PASS` |
| Проверка сети в U-Boot (`PCFG_DONE=1`, `dhcp`, `setenv serverip`, `ping`) | **PASS** | `0xf800700c = 0x5802100f`, DHCP `1842 ms`, `UBOOT_NET_PASS` |
| Встроенный read-only TFTP-сервер (`blksize=1468`) → DDR | **PASS — один сеанс** | `2 083 878` B, `367.2 KiB/s` (~5,5 с), один повтор `* T`, `CRC32=F43B51FE` |
| Полный цикл `TFTP → CRC32 → PCAP → NAND Linux boot` (GUI) | **PASS — один сеанс** | `DONE=1` (`0x50021004`), `nand read` OK, `bootm` без `nandboot` |
| Фикс VT100 `resize` (`TerminalFilter` + автоответ `ESC [6n`) | **PASS** | Чистое приглашение `root@zedboard-zynq7:~#`, `0` байт `ESC` в журнале |
| Linux Ethernet 100/Full + внешний ICMP | **PASS** | `ping -c 3 8.8.8.8`, 3/3, 0% потерь (`42.020–42.294 ms`) |
| Linux MMIO `AXI GPIO 0x41200000` (`LED6`: `1`, `2`, `3`, `0`, `3`) | **PASS — MMIO + оператор** | Чтение `0x00000003`, все состояния подтверждены оператором |
| Offline модульные тесты `KonSol v0.3.0` | **PASS** | 62/62 тестов (`tools/konsol-ebaz-loader/TEST_RESULTS.txt`) |
| CLI `--transport tftp`, внешний TFTP-сервер, статический IP, отказ при `PCFG_DONE=0` | **OFFLINE PASS / HW PENDING** | Покрыты offline тестами (`test_tftp_and_resize.py`); физический прогон отдельно |
| Собственный DTB/драйвер `AXI GPIO`, SSH-рабочий процесс, `macb 25 MHz`, cold boot | **PENDING** | Следующие этапы проекта |

**Сохраняющиеся штатные особенности прежнего DTB/rootfs и стенда:**
- В U-Boot сохраняется предупреждение `spi_flash_probe() failed, using default environment` (на работу с NAND не влияет).
- В Linux сохраняются прежние сообщения: `macb e000b000.ethernet eth0: unable to generate target frequency: 25000000 Hz`, `udhcpc` `No lease, forking to background` до `link up (100/Full)`, `rtc-pcf8563` error `-5`, `gpiod_set_value: invalid GPIO`, `42c00000.serial` (`ttyUL2`), `FAT-fs (mmcblk0p1): Volume was not properly unmounted` и `jffs2: Empty flash` (`0x00cb8d2c`–`0x00cb9000`).
- Загрузчик `KonSol` не отправляет команд записи в NAND (`nand write/erase`, `saveenv`), но штатная Linux монтирует корневую JFFS2 (`mtd6`) в режиме `rw`.
- При холодном включении, если `PCFG_DONE=0`, встроенная проверка блокирует TFTP и предлагает использовать резервный канал `UART Kermit` (либо предварительно загрузить PL с Ethernet).
