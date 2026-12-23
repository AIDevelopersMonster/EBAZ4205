# Видеоматериалы проекта EBAZ4205 (Xilinx Zynq-7000 XC7Z010)

Подборка видео канала **KONTAKT`S** по превращению платы управления ASIC-майнера **EBAZ4205** в автономную инженерно-исследовательскую платформу **ARM + FPGA**.

Плейлист на YouTube: [Открыть плейлист](https://www.youtube.com/playlist?list=PLVoFIRfTAAI7-d_Yk6bNVnj4atUdMxvT5)

---

## Содержание

1. [Этап 1. Первое знакомство и 3D-печать корпуса (2023)](#этап-1-первое-знакомство-и-3d-печать-корпуса-2023)
2. [Этап 2. Очистка Linux, перепрошивка NAND и первые шаги с FPGA (ноябрь 2026)](#этап-2-очистка-linux-перепрошивка-nand-и-первые-шаги-с-fpga-ноябрь-2026)
3. [Этап 3. Собственная FPGA-архитектура, загрузка без JTAG, Ethernet и Linux (декабрь 2026)](#этап-3-собственная-fpga-архитектура-загрузка-без-jtag-ethernet-и-linux-декабрь-2026)

---

## Этап 1. Первое знакомство и 3D-печать корпуса (2023)

| № | Дата | Видео | Описание |
|:-:|:----:|-------|----------|
| 1 | 2023-11-04 | [АНОНС! EBAZ4205 Макетная плата Xilinx ZYNQ XC7Z70100 SoC FPGA](https://www.youtube.com/watch?v=KHX_rVTycvw) | Первый запуск платы EBAZ4205, проверка индикации и первичный анонс проекта. |
| 2 | 2023-11-08 | [Печатаю корпус для EBAZ4205 ZYNQ XC7Z70100 FPGA box](https://www.youtube.com/watch?v=OMpIg1chBxM) | Процесс 3D-печати корпуса для платы EBAZ4205 на принтере Kingroon KP5. |
| 3 | 2023-11-08 | [Напечатал корпус для EBAZ4205 ZYNQ XC7Z70100 FPGA box](https://www.youtube.com/watch?v=riJPGvjQsGo) | Примерка и сборка платы EBAZ4205 в готовый 3D-печатный корпус (STL с Thingiverse). |

---

## Этап 2. Очистка Linux, перепрошивка NAND и первые шаги с FPGA (ноябрь 2026)

| № | Дата | Видео | Описание |
|:-:|:----:|-------|----------|
| 4 | 2026-11-02 | [EBAZ4205 — вторая жизнь биткоин-майнера! Два ARM-ядра + FPGA Xilinx Zynq](https://www.youtube.com/watch?v=WwLq-ZkQBWg) | Обзор технических характеристик EBAZ4205 (XC7Z010, два ядра ARM Cortex-A9 667 МГц, 28K LUT, 256 МБ DDR3, 128 МБ NAND, Ethernet) и возможностей платформы. |
| 5 | 2026-11-03 | [EBAZ4205 — Linux внутри биткоин-майнера! Разбираем UART, U-Boot и FPGA Xilinx Zynq XC7Z010](https://www.youtube.com/watch?v=u0xrF14kSAI) | Подключение по UART и разбор заводской загрузки: U-Boot 2015.07, PetaLinux 2016.4 (ядро 4.6.0), загрузка PL, майнинговые службы и режимы разработки (Linux, JTAG, SD). |
| 6 | 2026-11-04 | [EBAZ4205 — превращаем плату от майнера в Linux-компьютер! PetaLinux, Zynq, NAND и SSH](https://www.youtube.com/watch?v=POwjP4bya_U) | Получение root-доступа, резервное копирование всех 9 разделов NAND, отключение автозапуска майнера в JFFS2, настройка Ethernet, DHCP и SSH по ключам (EBAZ-14). |
| 7 | 2026-11-06 | [EBAZ4205 — ПЕРЕСОБРАЛИ LINUX И ПЕРЕПРОШИЛИ NAND! Первый запуск без майнера \| Zynq-7000](https://www.youtube.com/watch?v=_ULPOgmIEM0) | Пересборка очищенной корневой ФС JFFS2, подготовка RAM-rescue, передача образа по TFTP, перепрошивка системного раздела NAND (64 МиБ) с проверкой SHA-256 и автономный запуск (EBAZ-19). |
| 8 | 2026-11-06 | [EBAZ4205 — НАША ПЕРВАЯ ARM-ПРОГРАММА ЧИТАЕТ FPGA! \| Zynq-7000, AXI BRAM, Linux](https://www.youtube.com/watch?v=LdDsGtTQiSQ) | Кросс-компиляция собственной программы `ebaz20-bram-reader` на C (GCC ARM 13.3 в WSL2) и чтение 32 слов из адресного пространства AXI BRAM (`0x40000000–0x4000007F`) через `/dev/mem` и `mmap()` (EBAZ-20). |
| 9 | 2026-11-08 | [EBAZ4205 — прошиваем FPGA без программатора! JTAG, Raspberry Pi 5 и Vivado \| Zynq-7000](https://www.youtube.com/watch?v=pn8XrVrkYhw) | Выбор среды AMD Vivado/Vitis 2025.2.1 и разбор трёх способов загрузки bitstream: USB-JTAG, конфигурация из ARM через PCAP (`/dev/xdevcfg`) и OpenOCD на Raspberry Pi 5 (`linuxgpiod`). |
| 10 | 2026-11-08 | [EBAZ4205: первая прошивка FPGA без JTAG! Светодиоды заработали, но Linux завис — почему?](https://www.youtube.com/watch?v=kgNscAEyWec) | Сборка первого Verilog-проекта в Vivado 2025.2.1, загрузка bitstream через PCAP с SD-карты, запуск светодиодов и инженерный разбор причин зависания Linux и консоли UART после замены заводской PL. |

---

## Этап 3. Собственная FPGA-архитектура, загрузка без JTAG, Ethernet и Linux (декабрь 2026)

| № | Дата | Видео | Описание |
|:-:|:----:|-------|----------|
| 11 | 2026-12-12 | [EBAZ4205 — возвращение к проекту. Восстановление инженерного контекста с помощью ИИ](https://www.youtube.com/watch?v=0qiLGp6BGCo) | Восстановление состояния проекта через GitHub и логи Vivado, перенос настроек PS7 в Vivado 2025.2.1 и подготовка Block Design с интеграцией AXI GPIO (этап EBAZ-28.2). |
| 12 | 2026-12-12 | [EBAZ-28.2 — синтез успешно завершён! Собственная FPGA-архитектура ARM + FPGA на Zynq XC7Z010](https://www.youtube.com/watch?v=5oZD_J23I3o) | Успешный синтез собственной архитектуры (PS7 + AXI Interconnect + AXI GPIO) в Vivado 2025.2.1 без ошибок: 568 LUT (3,23%), 672 триггера (1,91%), более 96% ресурсов FPGA свободны. |
| 13 | 2026-12-14 | [EBAZ4205 — передача бинарных файлов через UART и Kermit \| Zynq без JTAG, Ethernet и SD](https://www.youtube.com/watch?v=YS5FMTwMYQ4) | Аппаратная проверка передачи бинарных данных (`0x00–0xFF`) в DDR (`0x00100000`) через UART (115200 бод) по протоколу Kermit из Tera Term в U-Boot 2015.07 с проверкой CRC32. |
| 14 | 2026-12-18 | [EBAZ4205 (Zynq-7010) — загрузка FPGA через UART и DDR без JTAG \| U-Boot, PCAP и AXI GPIO](https://www.youtube.com/watch?v=JWzK0dJEmC0) | Полный цикл загрузки bitstream (2 083 878 байт) по маршруту `UART/Kermit → DDR → U-Boot → PCAP → PL` с проверкой CRC32, флага `PCFG_DONE` и управлением светодиодами через AXI GPIO из U-Boot (EBAZ-28.2H). |
| 15 | 2026-12-19 | [EBAZ4205 — FPGA на штатных 125 МГц без JTAG! UART → DDR → PCAP → AXI GPIO](https://www.youtube.com/watch?v=9zHrmJCLbyM) | Адаптация проекта под штатные частоты PS (`FACTORY_125`: FCLK0 = 125 МГц, FCLK3 = 41,667 МГц), временная верификация (Setup +1,335 нс, Hold +0,050 нс, 0 DRC) и аппаратный тест через U-Boot и PCAP. |
| 16 | 2026-12-20 | [ПОБЕДА! EBAZ4205 — собственная FPGA, Ethernet и Linux работают! Цель достигнута!](https://www.youtube.com/watch?v=LwtELwOnFxE) | Загрузка собственной FPGA через KonSol EBAZ Loader без JTAG, восстановление Ethernet 100 Мбит/с Full Duplex (DHCP, ping в U-Boot и Linux — 15/15 пакетов) и работа AXI GPIO под Linux (EBAZ-28.3C). |
| 17 | 2026-12-23 | [EBAZ4205 - KonSol EBAZ Loader v0.2.5: свой .bit → FPGA → Linux в один клик без JTAG и ручного U-Boot](https://www.youtube.com/watch?v=jz45AVnRP1M) | Автоматический цикл `.bit` → DDR/CRC32 → PCAP → запуск штатной Linux из NAND без `nandboot` и ручных команд U-Boot, работа с `.bit` из папки запуска, проверка `ping 8.8.8.8` и разбор `resize` (EBAZ-28.3D). |
| 18 | 2026-12-23 | [EBAZ4205 KonSol EBAZ Loader v0.3.0: загрузка .bit по TFTP за ~5,5 сек FPGA Linux + фикс VT100 resize](https://www.youtube.com/watch?v=bm7uBsmYzo0) | Встроенный read-only TFTP-сервер (`blksize=1468`, `367.2 KiB/s`, ~5,5 с на `.bit`), резервный канал UART Kermit, проверка `PCFG_DONE=1` и `serverip` после `dhcp`, чистый вход `root` без мусора VT100 `resize`, `ping 8.8.8.8` (3/3) и `AXI GPIO LED6` (`1`/`2`/`3`/`0`/`3`, EBAZ-28.3E). |

