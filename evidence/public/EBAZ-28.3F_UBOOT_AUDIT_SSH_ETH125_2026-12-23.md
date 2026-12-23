# EBAZ-28.3F — Аудит `U-Boot 2015.07`, карта NAND (`mtd0–mtd8`), диагностика `eth0` и SSH/SCP под `ETH125`, 23.12.2026

[Матрица](../../docs/VERIFICATION_MATRIX_RU.md) · [Справочник и воспроизведение](../../docs/EBAZ-28.3F_UBOOT_AUDIT_SSH_RU.md) · [Предыдущий протокол EBAZ-28.3E](EBAZ-28.3E_KONSOL_V030_TFTP_RESIZE_2026-12-23.md) · [KonSol v0.3.0](../../tools/konsol-ebaz-loader/README_RU.md)

**Один опытный экземпляр EBAZ4205, один сеанс read-only аудита U-Boot (UART) и SSH/SCP-сеанс (`MobaXterm Personal Edition v26.4`) поверх загруженной `ETH125`.** Все команды на плате выполнялись в режиме чтения (кроме проверки записи файла оператором через файловую панель MobaXterm; `saveenv`, `nand write`, `nand erase` и правки `authorized_keys` не производились). Локальные IPv4-адреса, MAC-адрес, производный link-local IPv6, имя файла и комментарий SSH-ключа заменены на плейсхолдеры; приватные ключи и содержимое `authorized_keys` исключены.

## 1. Паспорт конфигурации

- **Загрузчик:** штатный `U-Boot 2015.07 (Jun 28 2017 - 21:05:18 +0800)`, `Linaro GCC 5.4-2017.01` (`5.4.1 20161213`), `Linaro_Binutils-2017.01` (`2.25.2`).
- **PL и запуск Linux:** `ebaz28_eth125_mii_TEST.bit` (`PCFG_DONE=1`, `CRC32=F43B51FE`), загруженный по TFTP через `KonSol EBAZ Loader v0.3.0` без заводской PL (см. [EBAZ-28.3E](EBAZ-28.3E_KONSOL_V030_TFTP_RESIZE_2026-12-23.md)).
- **ОС:** `Linux zedboard-zynq7 4.6.0-xilinx #5 SMP PREEMPT Mon May 8 14:36:49 CST 2017 armv7l GNU/Linux`, `Dropbear v2016.72`.
- **SSH-клиент:** `MobaXterm Personal Edition v26.4` (Windows), существующая пара ключей `ecdsa-sha2-nistp256`.

## 2. Read-only аудит `U-Boot 2015.07` (обезличенный вывод)

```text
zynq-uboot> version



U-Boot 2015.07 (Jun 28 2017 - 21:05:18 +0800)

arm-linux-gnueabihf-gcc (Linaro GCC 5.4-2017.01) 5.4.1 20161213

GNU ld (Linaro_Binutils-2017.01) 2.25.2 Linaro 2016_02

zynq-uboot> bdinfo

arch_number = 0x00000000

boot_params = 0x00000000

DRAM bank   = 0x00000000

-> start    = 0x00000000

-> size     = 0x10000000

eth0name    = Gem.e000b000

ethaddr     = <MAC_ПЛАТЫ>

current eth = Gem.e000b000

ip_addr     = <DEFAULT_IP>

baudrate    = 115200 bps

TLB addr    = 0x0FFF0000

relocaddr   = 0x0FF29000

reloc off   = 0x0BF29000

irq_sp      = 0x0F305A60

sp start    = 0x0F305A50

ARM frequency = 666 MHz

DSP frequency = 0 MHz

DDR frequency = 533 MHz

zynq-uboot> coninfo

List of available devices:

serial   80000003 SIO stdin stdout stderr 

ttyPS1   00000003 .IO 

ttyPS0   00000003 .IO 

zynq-uboot> printenv

baudrate=115200

bitstream_image=system.bit.bin

boot_image=BOOT.bin

boot_size=0xF00000

bootcmd=run $modeboot

bootdelay=3

bootenv=uEnv.txt

devicetree_image=devicetree.dtb

devicetree_load_address=0x2000000

devicetree_size=0x20000

dfu_mmc=run dfu_mmc_info && dfu 0 mmc 0

dfu_mmc_info=set dfu_alt_info ${kernel_image} fat 0 1\\;${devicetree_image} fat 0 1\\;${ramdisk_image} fat 0 1

dfu_ram=run dfu_ram_info && dfu 0 ram 0

dfu_ram_info=set dfu_alt_info ${kernel_image} ram 0x3000000 0x500000\\;${devicetree_image} ram 0x2A00000 0x20000\\;${ramdisk_image} ram 0x2000000 0x600000

ethact=Gem.e000b000

ethaddr=<MAC_ПЛАТЫ>

fdt_high=0x20000000

gatewayip=<DEFAULT_GW>

importbootenv=echo Importing environment from SD ...; env import -t ${loadbootenv_addr} $filesize

initrd_high=0x20000000

ipaddr=<DEFAULT_IP>

jtagboot=echo TFTPing Linux to RAM... && tftpboot ${kernel_load_address} ${kernel_image} && tftpboot ${devicetree_load_address} ${devicetree_image} && tftpboot ${ramdisk_load_address} ${ramdisk_image} && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}

kernel_image=uImage

kernel_load_address=0x2080000

kernel_size=0x500000

loadbit_addr=0x100000

loadbootenv=load mmc 0 ${loadbootenv_addr} ${bootenv}

loadbootenv_addr=0x2000000

mmc_loadbit=echo Loading bitstream from SD/MMC/eMMC to RAM.. && mmcinfo && load mmc 0 ${loadbit_addr} ${bitstream_image} && fpga loadb 0 ${loadbit_addr} ${filesize}

modeboot=nandboot

nandboot=echo Copying Linux from NAND flash to RAM... && nand info && run nandroot;nand read 0x100000 0x2220000 0x300000 && fpga loadb 0 0x100000 0x300000 && nand read ${kernel_load_address} 0x300000 ${kernel_size} && nand read ${devicetree_load_address} 0x800000 ${devicetree_size} && bootm ${kernel_load_address} - ${devicetree_load_address}

nandboot0=echo Copying Linux from NAND flash to RAM... && nand read ${kernel_load_address} 0x300000 ${kernel_size} && nand read ${devicetree_load_address} 0x800000 ${devicetree_size} && echo Copying ramdisk... && nand read ${ramdisk_load_address} 0x820000 ${ramdisk_size} && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}

nandroot=setenv bootargs 'console=ttyPS0,115200 root=/dev/mtdblock6 rootfstype=jffs2 noinitrd rw rootwait'

norboot=echo Copying Linux from NOR flash to RAM... && cp.b 0xE2100000 ${kernel_load_address} ${kernel_size} && cp.b 0xE2600000 ${devicetree_load_address} ${devicetree_size} && echo Copying ramdisk... && cp.b 0xE2620000 ${ramdisk_load_address} ${ramdisk_size} && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}

preboot=if test $modeboot = sdboot && env run sd_uEnvtxt_existence_test; then if env run loadbootenv; then env run importbootenv; fi; fi; 

qspiboot=echo Copying Linux from QSPI flash to RAM... && sf probe 0 0 0 && sf read ${kernel_load_address} 0x100000 ${kernel_size} && sf read ${devicetree_load_address} 0x600000 ${devicetree_size} && echo Copying ramdisk... && sf read ${ramdisk_load_address} 0x620000 ${ramdisk_size} && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}

ramdisk_image=uramdisk.image.gz

ramdisk_load_address=0x4000000

ramdisk_size=0xA00000

rsa_jtagboot=echo TFTPing Image to RAM... && tftpboot 0x100000 ${boot_image} && zynqrsa 0x100000 && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}

rsa_nandboot=echo Copying Image from NAND flash to RAM... && nand read 0x100000 0x0 ${boot_size} && zynqrsa 0x100000 && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}

rsa_norboot=echo Copying Image from NOR flash to RAM... && cp.b 0xE2100000 0x100000 ${boot_size} && zynqrsa 0x100000 && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}

rsa_qspiboot=echo Copying Image from QSPI flash to RAM... && sf probe 0 0 0 && sf read 0x100000 0x0 ${boot_size} && zynqrsa 0x100000 && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}

rsa_sdboot=echo Copying Image from SD to RAM... && load mmc 0 0x100000 ${boot_image} && zynqrsa 0x100000 && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}

sd_uEnvtxt_existence_test=test -e mmc 0 /uEnv.txt

sdboot=if mmcinfo; then run uenvboot; echo Copying Linux from SD to RAM... && load mmc 0 ${kernel_load_address} ${kernel_image} && load mmc 0 ${devicetree_load_address} ${devicetree_image} && load mmc 0 ${ramdisk_load_address} ${ramdisk_image} && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}; fi

serverip=<DEFAULT_SERVER>

stderr=serial

stdin=serial

stdout=serial

thor_mmc=run dfu_mmc_info && thordown 0 mmc 0

thor_ram=run dfu_ram_info && thordown 0 ram 0

uenvboot=if run loadbootenv; then echo Loaded environment from ${bootenv}; run importbootenv; fi; if test -n $uenvcmd; then echo Running uenvcmd ...; run uenvcmd; fi

usbboot=if usb start; then run uenvboot; echo Copying Linux from USB to RAM... && load usb 0 ${kernel_load_address} ${kernel_image} && load usb 0 ${devicetree_load_address} ${devicetree_image} && load usb 0 ${ramdisk_load_address} ${ramdisk_image} && bootm ${kernel_load_address} ${ramdisk_load_address} ${devicetree_load_address}; fi



Environment size: 5314/131068 bytes

zynq-uboot> nand info



Device 0: nand0, sector size 128 KiB

  Page size       2048 b

  OOB size          64 b

  Erase size    131072 b

  subpagesize      512 b

  options     0x       0

  bbt options 0x   20000

zynq-uboot> nand bad



Device 0 bad blocks:

  07f60000

  07f80000

  07fa0000

  07fc0000

  07fe0000

zynq-uboot> mmc info

Device: zynq_sdhci

Manufacturer ID: 3

OEM: 5344

Name: SC16G 

Tran Speed: 50000000

Rd Block Len: 512

SD version 3.0

High Capacity: Yes

Capacity: 14.8 GiB

Bus Width: 4-bit

Erase Group Size: 512 Bytes

zynq-uboot> help

?       - alias for 'help'

base    - print or set address offset

bdinfo  - print Board Info structure

boot    - boot default, i.e., run 'bootcmd'

bootd   - boot default, i.e., run 'bootcmd'

bootelf - Boot from an ELF image in memory

bootm   - boot application image from memory

bootp   - boot image via network using BOOTP/TFTP protocol

bootvx  - Boot vxWorks from an ELF image

bootz   - boot Linux zImage image from memory

clk     - CLK sub-system

cmp     - memory compare

coninfo - print console devices and information

cp      - memory copy

crc32   - checksum calculation

dcache  - enable or disable data cache

dfu     - Device Firmware Upgrade

dhcp    - boot image via network using DHCP/TFTP protocol

dm      - Driver model low level access

echo    - echo args to console

editenv - edit environment variable

env     - environment handling commands

exit    - exit script

ext2load- load binary file from a Ext2 filesystem

ext2ls  - list files in a directory (default /)

ext4load- load binary file from a Ext4 filesystem

ext4ls  - list files in a directory (default /)

ext4size- determine a file's size

ext4write- create a file in the root directory

false   - do nothing, unsuccessfully

fatinfo - print information about filesystem

fatload - load binary file from a dos filesystem

fatls   - list files in a directory (default /)

fatsize - determine a file's size

fatwrite- write file into a dos filesystem

fdt     - flattened device tree utility commands

fpga    - loadable FPGA image support

fstype  - Look up a filesystem type

go      - start application at address 'addr'

gpio    - query and control gpio pins

help    - print command description/usage

icache  - enable or disable instruction cache

iminfo  - print header information for application image

imxtract- extract a part of a multi-image

itest   - return true/false on integer compare

load    - load binary file from a filesystem

loadb   - load binary file over serial line (kermit mode)

loads   - load S-Record file over serial line

loadx   - load binary file over serial line (xmodem mode)

loady   - load binary file over serial line (ymodem mode)

loop    - infinite loop on address range

ls      - list files in a directory (default /)

md      - memory display

mdio    - MDIO utility commands

mii     - MII utility commands

mm      - memory modify (auto-incrementing address)

mmc     - MMC sub system

mmcinfo - display MMC info

mw      - memory write (fill)

nand    - NAND sub-system

nboot   - boot from NAND device

nfs     - boot image via network using NFS protocol

nm      - memory modify (constant address)

ping    - send ICMP ECHO_REQUEST to network host

printenv- print environment variables

reset   - Perform RESET of the CPU

run     - run commands in an environment variable

save    - save file to a filesystem

saveenv - save environment variables to persistent storage

setenv  - set environment variables

sf      - SPI flash sub-system

showvar - print local hushshell variables

size    - determine a file's size

sleep   - delay execution for some time

source  - run script from memory

spl     - SPL configuration

sspi    - SPI utility command

test    - minimal test like /bin/sh

tftpboot- boot image via network using TFTP protocol

tftpput - TFTP put command, for uploading files to a server

thordown- TIZEN "THOR" downloader

true    - do nothing, successfully

usb     - USB sub-system

usbboot - boot from USB device

version - print monitor, compiler and linker version

zynq-uboot>
```

### Ключевые выводы из аудита U-Boot

- **Память и релокация:** `DRAM` `256 MiB` (`0x00000000`, размер `0x10000000`), `ARM 666 MHz`, `DDR 533 MHz`. `relocaddr = 0x0FF29000` при `reloc off = 0x0BF29000` указывает на базовый адрес линковки `0x04000000` (поэтому `ramdisk_load_address=0x4000000` безопасен после релокации).
- **Переменные окружения (`5314/131068` байт, `4.1%`):**
  - `modeboot=nandboot`, `bootcmd=run $modeboot`, `bootdelay=3`; `preboot` проверяет `/uEnv.txt` на SD только при `$modeboot = sdboot`.
  - В `nandboot` после `run nandroot` стоит `;` (не `&&`), читаются `0x300000` (3 MiB) из `0x2220000` и вызывается `fpga loadb 0 0x100000 0x300000`, затем ядро (`0x300000`, 5 MiB) и DTB (`0x800000`, 128 KiB).
  - Сетевые дефолты указывают на старую подсеть (`<DEFAULT_IP>`, `<DEFAULT_GW>`, `<DEFAULT_SERVER>`), поэтому установка `setenv serverip` строго после `dhcp` в `KonSol v0.3.0` обязательна.
  - `fdt_high=0x20000000` и `initrd_high=0x20000000` превышают верхнюю границу 256 MiB DRAM (`0x10000000`).
  - Сохраняются неиспользуемые сценарии эталонной сборки (`norboot`, `qspiboot`, `rsa_*`, `nandboot0`, `usbboot`, `dfu_*`, `thor_*`), отсюда же предупреждение `spi_flash_probe() failed, using default environment` (QSPI flash на плате отсутствует).
- **NAND (`nand info`, `nand bad`):** `erase size = 128 KiB`, `page = 2048 B`, `OOB = 64 B`, `bbt options = 0x20000`. Обнаружены **5 сбойных блоков** (`0x07f60000`, `0x07f80000`, `0x07fa0000`, `0x07fc0000`, `0x07fe0000`, блоки #1019–1023) — все лежат строго в последнем резервном разделе `mtd8` (`nand-reserve`, `0x07e00000–0x08000000`). В логе загрузки Linux ([EBAZ-28.3E](EBAZ-28.3E_KONSOL_V030_TFTP_RESIZE_2026-12-23.md)) ядро отмечает 4 плохих блока (`0x07f60000–0x07fc0000`) и две таблицы BBT на страницах `65408` (`0x07fc0000`) и `65472` (`0x07fe0000`).
- **microSD (`mmc info`):** `SC16G` (`14.8 GiB`, SD 3.0, High Capacity, 4-bit, `Tran Speed: 50000000`) полностью видна в U-Boot.
- **Полезные команды в `help`:** `tftpboot`, `tftpput`, `bootz`, `bootm`, `bootelf`, `source`, `fdt`, `fatload`/`fatwrite`, `ext4load`/`ext4write`, `mdio`, `mii`, `clk`, `gpio`, `dm` (команда `i2c` отсутствует). Фактическая работа каждой отдельной команды вне текущего опыта проверяется отдельно.

## 3. Проверка Dropbear и вход по SSH/SCP (`MobaXterm`)

Предварительная проверка со стороны UART (до настройки клиента):

```text
root@zedboard-zynq7:~# ps | grep dropbear
  851 root       0:00 /usr/sbin/dropbear -r /etc/dropbear/dropbear_rsa_host_key -p 22 -s -j -k -r /etc/dropbear/dropbear_ecdsa_host_key
root@zedboard-zynq7:~# dropbear -V 2>&1 || true
Dropbear v2016.72
root@zedboard-zynq7:~# echo "$HOME"
/home/root
root@zedboard-zynq7:~# grep '^root:' /etc/passwd
root::0:0:root:/home/root:/bin/sh
root@zedboard-zynq7:~# ls -la /home/root/.ssh
drwx------    2 root     root             0 Nov  8 19:58 .
drwx------    3 root     root             0 Jan  1  1970 ..
-rw-------    1 root     root           349 Jan  1  1970 authorized_keys
-rw-r--r--    1 root     root           174 Nov  8 19:58 known_hosts
root@zedboard-zynq7:~# wc -l /home/root/.ssh/authorized_keys
2 /home/root/.ssh/authorized_keys
root@zedboard-zynq7:~# awk '{print NR, $1, length($2)}' /home/root/.ssh/authorized_keys
1 ecdsa-sha2-nistp256 140
2 ecdsa-sha2-nistp256 140
```

Причина первичного отказа без ключа (`No supported authentication methods available (server sent: publickey)`) — флаг `-s` у Dropbear, отключающий вход по паролю. После указания существующего локального ключа `ecdsa-sha2-nistp256` вход прошёл с первой попытки:

```text
Authenticating with public key "<KEY_COMMENT>"
• MobaXterm Personal Edition v26.4 •
SSH session to root@<IP_ПЛАТЫ>
  • Direct SSH      :  ✓
  • SSH compression :  ✗
  • SSH-browser     :  ✓
  • X11-forwarding  :  ✓  (remote display is forwarded through SSH)

sh: xauth: command not found
root@zedboard-zynq7:~#
```

Сообщение `sh: xauth: command not found` безвредно (на плате нет `xauth`/X11; `X11-forwarding` можно отключить в настройках сессии).

**Проверка файлового обмена (SSH-browser / SCP):** подтверждение оператора — **«Проверил и читает и пишет...»** (чтение и запись работают в обе стороны). Конкретный путь, имя тестового файла и контрольная сумма `md5sum` в журнале сеанса не сохранялись.

## 4. Паспорт Linux, карта разделов NAND и проверка `AXI GPIO` из SSH

```text
root@zedboard-zynq7:~# uname -a
Linux zedboard-zynq7 4.6.0-xilinx #5 SMP PREEMPT Mon May 8 14:36:49 CST 2017 armv7l GNU/Linux
root@zedboard-zynq7:~# cat /proc/cmdline
console=ttyPS0,115200 root=/dev/mtdblock6 rootfstype=jffs2 noinitrd rw rootwait
root@zedboard-zynq7:~# cat /proc/mtd
dev:    size   erasesize  name
mtd0: 00300000 00020000 "nand-fsbl-uboot"
mtd1: 00500000 00020000 "nand-linux"
mtd2: 00020000 00020000 "nand-device-tree"
mtd3: 00a00000 00020000 "nand-rootfs"
mtd4: 01000000 00020000 "nand-jffs2"
mtd5: 00800000 00020000 "nand-bitstream"
mtd6: 04000000 00020000 "nand-allrootfs"
mtd7: 013e0000 00020000 "nand-release"
mtd8: 00200000 00020000 "nand-reserve"
root@zedboard-zynq7:~# devmem 0x41200000 32
0x00000003
```

Все смещения в U-Boot (`0x300000` для ядра, `0x800000` для DTB, `0x2220000` для bitstream, `mtdblock6` для rootfs) точно совпадают с `/proc/mtd` (`128 MiB` суммарно, `1024` блока по `128 KiB`).

## 5. Диагностика статистики `eth0` под `ETH125`

```text
root@zedboard-zynq7:~# ifconfig eth0
eth0      Link encap:Ethernet  HWaddr <MAC_ПЛАТЫ>
          inet addr:<IP_ПЛАТЫ>  Bcast:<BCAST>  Mask:255.255.255.0
          inet6 addr: <IPV6_LINK_LOCAL> Scope:Link
          UP BROADCAST RUNNING MULTICAST  MTU:1500  Metric:1
          RX packets:2591 errors:0 dropped:1552 overruns:0 frame:0
          TX packets:269 errors:0 dropped:0 overruns:0 carrier:0
          collisions:0 txqueuelen:1000
          RX bytes:141538 (138.2 KiB)  TX bytes:38352 (37.4 KiB)
          Interrupt:148 Base address:0xb000

root@zedboard-zynq7:~# ethtool -S eth0 | grep -v ': 0$'
NIC statistics:
     tx_octets: 139188
     tx_frames: 1739
     tx_broadcast_frames: 10
     tx_multicast_frames: 8
     tx_64_byte_frames: 1569
     tx_65_127_byte_frames: 89
     tx_128_255_byte_frames: 43
     tx_256_511_byte_frames: 19
     tx_512_1023_byte_frames: 16
     tx_1024_1518_byte_frames: 3
     rx_octets: 2375653
     rx_frames: 4502
     rx_broadcast_frames: 2758
     rx_multicast_frames: 20
     rx_64_byte_frames: 2936
     rx_65_127_byte_frames: 89
     rx_128_255_byte_frames: 31
     rx_256_511_byte_frames: 17
     rx_512_1023_byte_frames: 2
     rx_1024_1518_byte_frames: 1427

root@zedboard-zynq7:~# cat /proc/net/dev
Inter-|   Receive                                                |  Transmit
 face |bytes    packets errs drop fifo frame compressed multicast|bytes    packets errs drop fifo colls carrier compressed
  sit0:       0       0    0    0    0     0          0         0        0       0    0    0    0     0       0          0
    lo:       0       0    0    0    0     0          0         0        0       0    0    0    0     0       0          0
  eth0:  164400    3074    0 1847    0     0          0        20    45122     322    0    0    0     0       0          0

root@zedboard-zynq7:~# cat /proc/net/softnet_stat
00000cb2 00000000 00000000 00000000 00000000 00000000 00000000 00000000 00000000 00000000 00000000
00000000 00000000 00000000 00000000 00000000 00000000 00000000 00000000 00000000 00000000 00000000

root@zedboard-zynq7:~# cat /proc/net/ptype
Type Device      Function
0800          ip_rcv
0806          arp_rcv
000c          can_rcv
000d          canfd_rcv
86dd          ipv6_rcv
```

**Разбор показателей:**
- **Аппаратные счётчики ошибок `ethtool -S` равны `0`**, в `/proc/net/dev` все поля `errs`, `fifo`, `frame`, `colls`, `carrier` равны `0`.
- **Счётчики MAC накапливаются ещё с U-Boot:** разница `rx_frames (4502) − packets (3074) = 1428` кадров и `rx_octets (2375653) − bytes (164400) = 2211253` байт совпадает с TFTP-передачей `2 083 878` байт (`1419` полных `DATA`-кадров при `blksize=1468` + `1` остаточный пакет `786` байт + ранний повтор `* T` + служебные кадры/заголовки); симметрично `tx_frames (1739) − packets (322) = 1417` соответствует `TFTP ACK` из U-Boot.
- **`softnet_stat` чистый:** на `CPU0` обработано `0x00000cb2` (`3250`) пакетов, `dropped = 0`, `time_squeeze = 0` (`CPU1` не задействован).
- **Источник `rx_dropped` (`1552/2591 = 59.9%` → `1847/3074 = 60.1%`):** при `rx_broadcast_frames = 2758` и узком наборе зарегистрированных протоколов `/proc/net/ptype` (`0800`, `0806`, `000c`, `000d`, `86dd`) ядро с высокой вероятностью отбрасывает входящие широковещательные/L2-кадры локальной сети без обработчика `ptype`. Точный EtherType этих кадров в данном опыте не снимался (нужен захват трафика, например Wireshark с ПК в той же сети).

## 6. Сводка и границы результата

| Проверка | Статус | Основание / ограничение |
|---|---|---|
| Read-only аудит `U-Boot 2015.07` (`version`, `bdinfo`, `coninfo`, `printenv`, `nand`, `mmc`, `help`) | **PASS** | Полная карта default env (`5314/131068` B), `SC16G` видна, 5 bad blocks строго в `mtd8` |
| Сверка карты разделов NAND (`/proc/mtd` vs `U-Boot nandboot`) | **PASS** | `mtd0–mtd8`, `128 MiB`; смещения `0x300000`/`0x800000`/`0x2220000`/`mtdblock6` совпадают |
| SSH-вход по ключу `ecdsa-sha2-nistp256` (`Dropbear v2016.72`, `MobaXterm v26.4`) | **PASS** | `Direct SSH: ✓`, `SSH-browser: ✓`; `xauth` отсутствует (безвредно) |
| Файловый обмен (чтение/запись через SSH-browser / SCP) | **PASS — оператор** | Оператор подтвердил чтение и запись в обе стороны; `md5sum` и путь в лог не сохранялись |
| Чтение `AXI GPIO 0x41200000` из SSH-сессии | **PASS** | `devmem 0x41200000 32` → `0x00000003` |
| Диагностика `eth0` (`ethtool -S`, `/proc/net/dev`, `softnet_stat`, `ptype`) | **PASS** | 0 аппаратных ошибок MAC, `softnet dropped=0`, `time_squeeze=0`; EtherType отброшенного broadcast-шума не снимался |
| Чистый DTB / Buildroot по TFTP в RAM, C-утилита `AXI GPIO` (`mmap`), свой `BOOT.BIN` на SD, `macb 25 MHz`, cold boot | **PENDING** | Следующие этапы проекта |
