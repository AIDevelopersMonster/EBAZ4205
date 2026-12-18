# EBAZ-28.2H — выдержки из аппаратного сеанса 18.12.2026

[Лабораторный протокол](../../docs/EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md).

Источник: команды и выводы, переданные оператором в ходе работы 18.12.2026, и его сообщения о физических LED. Это **текстовая компиляция отдельных фактических выдержек**, не непрерывный raw-log и не независимая повторная проверка физического экземпляра. Удалён персональный путь профиля Windows; команды и числовые показания сохранены. Файл был локальным, бинарный оригинал не передан в GitHub; никакой заводской образ, MAC, ключи или персональные конфигурации здесь не публикуются.

## Windows / PowerShell

```text
PowerShell 7.6.11
Name                          Length
----                          ------
ebaz28_gpio_OFFLINE_ONLY.bit 2083878

SHA256 D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2
CRC32: A37BD434

Lps7_reference_bd_wrapper;UserID=0XFFFFFFFF;Version=2025.2.1;SW_CRC=4427c637
7z010clg400
2026/12/13
18:47:00
```

Начальное `L` в выводе регулярного выражения на ПК сохранено как наблюдалось: это не другое имя дизайна, Xilinx parser U-Boot ниже показывает точный design filename.

## U-Boot: загрузка в DDR и конфигурация PL

```text
zynq-uboot> printenv filesize
filesize=1fcc26
zynq-uboot> crc32 0x00100000 0x1fcc26
crc32 for 00100000 ... 002fcc25 ==> a37bd434
zynq-uboot> fpga loadb 0 0x00100000 0x1fcc26
  design filename = "ps7_reference_bd_wrapper;UserID=0XFFFFFFFF;Version=2025.2.1;SW_CRC=4427c637"
  part number = "7z010clg400"
  date = "2026/12/13"
  time = "18:47:00"
  bytes in bitstream = 2083740
zynq_align_dma_buffer: Align buffer at 10008a to 100020(swap 1)
zynq-uboot> echo $?
0
zynq-uboot> md.l 0xf800700c 1
f800700c: 50021004                               ...P
```

## U-Boot: PS и AXI GPIO

```text
zynq-uboot> md.l 0xf800700c 1
f800700c: 50021004                               ...P
zynq-uboot> md.l 0xf8000170 1
f8000170: 00200400                               .. .
zynq-uboot> md.l 0xf80001a0 1
f80001a0: 00101800                               ....
zynq-uboot> md.l 0xf8000240 1
f8000240: 00000000                               ....
zynq-uboot> md.l 0xf8000900 1
f8000900: 0000000f                               ....
zynq-uboot> md.l 0x41200000 2
41200000: 00000003 ffffffff                      ........
zynq-uboot> mw.l 0x41200004 0xfffffffc 1
zynq-uboot> md.l 0x41200004 1
41200004: ffffffff                               ....
zynq-uboot> mw.l 0x41200000 0x00000002 1
zynq-uboot>
```

Оператор сообщил: «Светодиод загорелся» (текст набран в неверной раскладке клавиатуры, нормализован при транскрипции).

После предложенной последовательности `mw.l 0x41200000 0x00000001 1` → `mw.l 0x41200000 0x00000000 1` → `mw.l 0x41200000 0x00000003 1` оператор сообщил: «все состояния отрабатывают, наша лабораторная работа по загрузке и управлению FPGA без JTAG успешно завершена». Отдельные строки вывода этих трёх команд и фото каждого состояния не переданы, не реконструируются как raw-log.

**Итог:** наблюдавшаяся UART/Kermit→DDR→PCAP загрузка, AXI DATA и LED four-state functional test — PASS. Не подтверждены временной запас при штатном PS clock, состояние всех функций PL, холодный rollback после этого сеанса или NAND-independent boot.
