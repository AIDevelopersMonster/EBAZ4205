# EBAZ-28.2R FACTORY_125 — фактические выдержки 19.12.2026

[Лабораторный отчёт](../../docs/EBAZ-28.2R_FACTORY125_UART_PCAP_AXI_GPIO_RU.md).

Источники: предоставленные владельцем ZIP отчётов Vivado и собственный BIT, сообщения и фрагменты терминала U-Boot. Это компиляция отдельных фактических выдержек, не непрерывный raw-log. В публичный репозиторий не помещаются BIT, DCP, исходные vendor XDC или архивы с идентификаторами компьютера.

## Офлайн

| Артефакт | SHA-256 |
|---|---|
| RT125_20261219_100827_360_Reports.zip | `8c73f4d03d604dc85925eb153b326d9ae643ecb050b3d0856dc9bba0a6c7167e` |
| BT125_20261219_102150_036_Reports.zip | `22b588db2cc1854a1f6654787fe5282e726368dec3978f86d7240b1a3a5b6695` |
| Routed DCP (хеш локального файла в manifest, не независимое чтение DCP) | `FD8FF48879E7017D747B85AE2A18F0636B44A050503A179CA8D2C0353D4ACB77` |
| ebaz28_factory125_gpio_OFFLINE_ONLY.bit (фактический полученный файл) | `6CE0E275079967B5DADFB3347B4030690313A7098278B24687A085C02AAC9033` |

CRC32 всего BIT C17D3A1C, размер 2083878 B, payload 2083740 B. Оба ZIP прошли CRC-проверку. SHA-256 BIT совпал с candidate_manifest.txt. Vivado 2025.2.1, part xc7z010clg400-1. Manifest: STATUS=OFFLINE_CANDIDATE_COMPLETE, VIVADO_EXIT_CODE=0, HARDWARE_APPROVAL=NO (статус офлайн-генерации).

Routed/pre-bit STA: FCLK0 8.000 ns, FCLK3 24.000 ns; WNS 1.335, WHS 0.050, WPWS 3.020 ns; TNS/THS/TPWS=0; 1193/1193 setup и hold, 608/608 pulse-width endpoints без нарушений; 1043/1043 routable nets, 0 routing errors. DRC checks found 0; methodology TIMING-18 warnings 2 (LED outputs only); unconstrained_internal_endpoints=0. FCLK3 не используется в AXI-тракте. Предупреждение OOC 10 ns против top 8 ns сохранено в журнале; финальный анализ top при 8 ns прошёл.

```text
EBAZ28_FACTORY125_BIT_REPORT_GUARD_PASS (REVIEWED CANDIDATE ONLY)
EBAZ28_FACTORY125_BIT_INPUT_GATE_PASS (NO DESIGN OR CONSTRAINT CHANGES)
INFO: [Vivado 12-3199] DRC finished with 0 Errors
write_bitstream completed successfully
EBAZ28_FACTORY125_BIT_FILE_BYTES 2083878
EBAZ28_FACTORY125_BITSTREAM_CANDIDATE_COMPLETE (OFFLINE ONLY; NOT APPROVED FOR PROGRAMMING)
```

## U-Boot: исходное состояние и передача

```text
zynq-uboot> fpga info 0
Xilinx Device
Family:         Zynq PL
Interface type: Device configuration interface (Zynq)
Device Size:    2083740 bytes
Device name:    7z010
zynq-uboot> md.l 0xf8000100 4
f8000100: 00028008 00020008 0001e008 0000003f
zynq-uboot> md.l 0xf8000170 4
f8000170: 00200400 00000000 00000000 00010000
zynq-uboot> md.l 0xf80001a0 4
f80001a0: 00101800 00000000 00000000 00010000
zynq-uboot> md.l 0xf8000240 1
f8000240: 00000000
zynq-uboot> md.l 0xf800025c 1
f800025c: 00000004
zynq-uboot> md.l 0xf8000900 1
f8000900: 0000000f
zynq-uboot> loadb 0x00100000 115200
## Ready for binary (kermit) download to 0x00100000 at 115200 bps...
## Total Size      = 0x001fcc26 = 2083878 Bytes
## Start Addr      = 0x00100000
zynq-uboot> printenv filesize
filesize=1fcc26
zynq-uboot> crc32 0x00100000 0x1fcc26
crc32 for 00100000 ... 002fcc25 ==> c17d3a1c
```

## PCAP

```text
zynq-uboot> fpga loadb 0 0x00100000 0x1fcc26
  design filename = "ps7_reference_bd_wrapper;UserID=0XFFFFFFFF;Version=2025.2.1;SW_CRC=0ba2da65"
  part number = "7z010clg400"
  date = "2026/12/19"
  time = "10:22:49"
  bytes in bitstream = 2083740
zynq_align_dma_buffer: Align buffer at 10008a to 100020(swap 1)
zynq-uboot> echo $?
0
zynq-uboot> md.l 0xf800700c 1
f800700c: 50021004
```

## PS и AXI после загрузки

```text
zynq-uboot> md.l 0xf800700c 1
f800700c: 50021004
zynq-uboot> md.l 0xf8000100 4
f8000100: 00028008 00020008 0001e008 0000003f
zynq-uboot> md.l 0xf8000170 1
f8000170: 00200400
zynq-uboot> md.l 0xf80001a0 1
f80001a0: 00101800
zynq-uboot> md.l 0xf8000240 1
f8000240: 00000000
zynq-uboot> md.l 0xf8000900 1
f8000900: 0000000f
zynq-uboot> md.l 0x41200000 2
41200000: 00000003 ffffffff
zynq-uboot> mw.l 0x41200000 2 1
zynq-uboot> mw.l 0x41200000 1 1
zynq-uboot> mw.l 0x41200000 0 1
zynq-uboot> mw.l 0x41200000 3 1
zynq-uboot> mw.l 0x41200000 1 1
Unknown command 'mw.l' - try 'help'
zynq-uboot> mw.l 0x41200000 1 1
zynq-uboot> mw.l 0x41200000 0 1
zynq-uboot> mw.l 0x41200000 3 1
zynq-uboot>
```

Оператор: «Все работает.» Контроль четырёх состояний LED — наблюдение оператора; единичная ошибка распознавания команды зафиксирована, повтор команды прошёл без сообщения об ошибке. Причина ошибки не установлена. Физические частоты, напряжение банка, температура, длительный стресс-тест и свежий холодный возврат не измерены/не подтверждены этим журналом. NAND/SLCR writes в показанном опыте отсутствуют.
