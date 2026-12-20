# EBAZ-28.3C ETH125 — Ethernet, Linux и AXI GPIO, 20.12.2026

[Матрица](../../docs/VERIFICATION_MATRIX_RU.md) · [AXI GPIO](../../docs/AXI_GPIO/README.md) · [Лаборатория LED](../../docs/AXI_GPIO/LED/README.md) · [KonSol](../../tools/konsol-ebaz-loader/README_RU.md)

**Один опытный экземпляр EBAZ4205.** Выдержки UART из сообщений оператора и двух локальных журналов KonSol; сетевые адреса локальной сети и идентификаторы владельца не публикуются. Полный raw-log и бинарные образы не включены. Отсутствие повторной загрузки PL в U-Boot зафиксировано фактическим сценарием; отдельная аппаратная сигнатура PL не реализована.

## 1. Паспорт конфигурации

- BIT: `ebaz28_eth125_mii_TEST.bit`, 2083878 B (0x1fcc26), CRC32 `F43B51FE`, SHA-256 `1719f592387f7a1867dac3a34e2408827a682af0379ae016895bd466d79c7e5d` (рассчитано по локальному экземпляру файла; DDR CRC совпал).
- Vivado 2025.2.1, SW_CRC=164b14a7, design ps7_reference_bd_wrapper, part 7z010clg400, 2026/12/19 18:39:17, payload 2083740 bytes.
- U-Boot 2015.07 (2017); KonSol EBAZ Loader; штатные PS7/FSBL, штатная Linux 4.6.0-xilinx / PetaLinux 2016.4, DTB и JFFS2.
- ETH125: AXI GPIO at 0x41200000, 125 MHz проектная FCLK0; MII/MDIO IP101A/G. FCLK физически не измерена. Предшествующее отсутствие сети было связано с отсоединённым uplink локального коммутатора; после восстановления соединения повторно испытана собственная PL.

## 2. U-Boot → DDR → PCAP → сеть

```text
## Total Size      = 0x001fcc26 = 2083878 Bytes
## Start Addr      = 0x00100000
crc32 for 00100000 ... 002fcc25 ==> f43b51fe
DDR_CRC_PASS address=0x00100000 size=2083878 CRC32=f43b51fe
fpga loadb 0 0x00100000 0x1fcc26
echo $?
0
md.l 0xf800700c 1
f800700c: 50021004
FPGA_LOAD_COMMAND_PASS; DONE bit set. Functional tests remain required.
```

`setenv autoload no`; `dhcp` получил адрес (1837 ms). Два успешных ping локального шлюза; `ping 8.8.8.8` и `ping 1.1.1.1` в U-Boot вернули `host ... is alive`. DHCP/ARP/ICMP functional PASS; внешняя ICMP-связность, не тест DNS/HTTP/пропускной способности. Не смешивать с проверкой Windows.

## 3. Linux без заводского bitstream в сценарии U-Boot

Штатный nandboot обычно загружает заводскую PL; в опытном сеансе вместо него выполнено:

```text
run nandroot
nand read ${kernel_load_address} 0x300000 ${kernel_size}
5242880 bytes read: OK
nand read ${devicetree_load_address} 0x800000 ${devicetree_size}
131072 bytes read: OK
bootm ${kernel_load_address} - ${devicetree_load_address}
## Booting kernel from Legacy Image at 02080000 ...
   Image Name:   Linux-4.6.0-xilinx
   Data Size:    3820688 Bytes = 3.6 MiB
   Verifying Checksum ... OK
## Flattened Device Tree blob at 02000000
   Loading Kernel Image ... OK
   Loading Device Tree to 0f2fe000, end 0f303b90 ... OK
Starting kernel ...
```

Размеры/адреса из printenv: kernel_load_address=0x2080000, kernel_size=0x500000, devicetree_load_address=0x2000000, devicetree_size=0x20000. `nandroot` устанавливает console=ttyPS0,115200 root=/dev/mtdblock6 rootfstype=jffs2 noinitrd rw rootwait.

Linux: 2 CPUs, 256 MiB физической RAM, JFFS2 root mount. Cadence GEM eth0 и PHY ICPlus IP101A/G при PHY address 0. Первоначальный DHCP в init не получил lease (ушёл в фон); впоследствии интерфейс имел IPv4 /24 и default route. `ethtool eth0`: 100 Mb/s, Full, MII, Link detected: yes.
```text
--- 8.8.8.8 ping statistics ---
15 packets transmitted, 15 packets received, 0% packet loss
round-trip min/avg/max = 38.632/38.920/39.693 ms
```

Открытые замечания: `macb ... unable to generate target frequency: 25000000 Hz` при работающей сети; штатный DT регистрирует UARTLite, не доказано его наличие в ETH125; ошибки RTC/GPIO и предупреждение FAT в init. Не объявлять штатный DT полностью совместимым.

## 4. Linux → AXI GPIO → LED6

```text
ls /sys/class/leds
mmc0::
command -v devmem
/sbin/devmem
cat /proc/iomem | grep -Ei 'gpio|41200000'
e000a000-e000afff : /amba/gpio@e000a000
```

`debugfs` в данной среде не удалось смонтировать по /sys/kernel/debug. Фактические чтения SLCR:
```text
devmem 0xF8000170 32
0x00200400
devmem 0xF8000178 32
0x00000000
devmem 0xF800017C 32
0x00010000
devmem 0xF8000240 32
0x00000000
devmem 0x41200000 32
0x00000003
devmem 0x41200004 32
0xFFFFFFFF
```

После этого оператору предложено поочерёдно записать в DATA значения 0,1,2,3 командами `devmem 0x41200000 32 <value>`. Ответ оператора: **«Все работает!»**. Полный вывод каждой записи/фотографии каждой комбинации отсутствуют. Функциональный LED PASS по визуальному подтверждению, не независимый автоматический тест. TRI не записывали. Проектная карта: W14 bit0 red, W13 bit1 green, active-low (route_io.rpt и XDC).

## 5. Итог и ограничения

| Проверка | Статус |
|---|---|
| UART/DDR exact length и CRC, PCAP exit/DONE | PASS |
| Собственная PL Ethernet 100M, DHCP, gateway, внешний ICMP в U-Boot | PASS |
| Boot штатной Linux без вызова fpga loadb в nandboot | PASS |
| Linux Ethernet 100/Full, внешний ICMP 15/15 | PASS |
| Linux MMIO AXI GPIO DATA/TRI и видимая реакция LED | PASS (чтение + свидетельство оператора) |
| Собственный DT/драйвер AXI GPIO, внешние GPIO, новый Linux, SSH с этой PL, TFTP, cold boot без заводской цепочки | PENDING |
| Полное timing/electrical sign-off, повтор на другой плате | PENDING |

Не выполнено явных записей NAND средствами U-Boot; Linux запустилась со штатной rw rootfs и может осуществлять обычные записи. Не утверждаем абсолютную неизменность NAND. Обычный последующий boot снова загрузит заводской bitstream. Никакой hot reconfiguration из живой Linux не выполнялось.
