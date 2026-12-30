# EBAZ4205 — матрица подтверждённых возможностей

**30.12.2026** · [EBAZ-29 • Часть 1](../labs/EBAZ-29/part-1/README.md) · [ZIP для повторения](../labs/EBAZ-29/part-1/EBAZ-29-part1.zip) · [Результаты](../labs/EBAZ-29/part-1/BOARD_RU.md) · [SHA256](../labs/EBAZ-29/part-1/EBAZ-29-part1.zip.sha256)

Извлечение FDT, проверка 60 узлов и 358 свойств, корневой узел и chosen подтверждены на EBAZ4205. Проверка aliases на плате запланирована во второй части.

**Срез по состоянию на 23.12.2026.** Базовые результаты от 07.11.2026 относятся к **нашему одному опытному экземпляру EBAZ4205** после очистки майнингового ПО, с NAND Linux 4.6.0-xilinx и сохранённым заводским FPGA bitstream. Новый опыт EBAZ-28.2H относится к тому же экземпляру, остановленному в штатном U-Boot 2015.07, с временно загруженной собственной минимальной PL. 19.12.2026 испытан отдельный новый FACTORY_125 BIT EBAZ-28.2R. Конфигурации нельзя смешивать. Не являются гарантией для всех аппаратных ревизий, новых устройств или сторонних прошивок.

**Обозначения:** \`PASS\` — подтверждено реальным исполнением/выводом; \`REFERENCE\` — известно по схемам и чужим проектам; \`PENDING\` — готово к испытанию, но не пройдено; \`UNKNOWN\` — данных недостаточно. Для PASS приводится конкретное доказательство или журнал.

[Главная](../README.md) · [Быстрый старт](QUICKSTART_RU.md) · [Архитектура](ARCHITECTURE_RU.md)

## Аппаратные интерфейсы

| Узел | Текущий статус | Основание и ограничение |
|---|---|---|
| 2 × ARM Cortex-A9, 256 МиБ DDR3 | **PASS** | Linux/SMP и оперативная память обнаружены; [аудит](EBAZ-20_BOOT_INIT_CPU_AUDIT_RU.md) |
| NAND boot, JFFS2 rootfs | **PASS** | Загрузка очищенной Linux из NAND, повторные перезагрузки; [EBAZ-14](EBAZ-14_AUTONOMOUS_LINUX_BOOT_RU.md), [EBAZ-19](EBAZ-19_CLEAN_JFFS2_REBUILD_RU.md) |
| UART PS \`ttyPS0\` | **PASS** | Консоль UART U-Boot/Linux; [EBAZ-03](EBAZ-03_UART_LINUX_SHELL_RU.md) |
| Ethernet 100 Mb/s / DHCP / SSH | **PASS** | PHY link, DHCP, Dropbear SSH; [EBAZ-14](EBAZ-14_AUTONOMOUS_LINUX_BOOT_RU.md) |
| SDIO, microSD, VFAT | **PASS** | \`mmc0: new high speed SDHC card\`, \`SC16G 14.8 GiB\`, \`/dev/mmcblk0p1\`, \`blkid TYPE=vfat\` |
| SD автомонтирование | **PASS** | \`/dev/mmcblk0p1 /run/media/mmcblk0p1 vfat rw\` в \`/proc/mounts\`; [EBAZ-23](EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md) |
| Запуск shell-программы с SD | **PASS** | \`sh /run/media/mmcblk0p1/EBAZ4205/tests/buttons/test-buttons.sh\`; вывод SW2/SW3; [протокол](../sdcard/EBAZ4205/tests/buttons/README.md) |
| SW2 / SW3, MIO20 / MIO32 | **PASS** | Реальные нажатия: SW2 — GPIO926, SW3 — GPIO938; [C-вариант](../software/ebaz23-gpio-demo/README.md) и [shell](../sdcard/EBAZ4205/tests/buttons/README.md) |
| AXI BRAM \`0x40000000\` | **PASS — только чтение** | ARM-программа прочитала 32 слова (128 байт); не проверены запись и обмен с автономным PL-master; [EBAZ-20](EBAZ-20_SYSTEM_INVENTORY_RU.md) |
| PL UARTLite \`/dev/ttyUL2\` | **PASS — драйвер и прежний обмен** | Системный ресурс \`0x42c00000\`; физическая разводка на DATA без проверки; [EBAZ-20](EBAZ-20_SYSTEM_INVENTORY_RU.md) |
| SNTP, синхронизация часов Linux | **PASS — на нашем экземпляре** | \`EBAZ20_SNTP_AUTOBOOT_PASS\`, 07.11.2026; сервер NTP без криптографической аутентификации; [журнал](EBAZ-20_BOOT_INIT_CPU_AUDIT_RU.md) |

## Отдельная собственная PL: EBAZ-28.2H (18.12.2026)

| Проверка | Статус | Основание и ограничение |
|---|---|---|
| UART/Kermit → DDR, полный BIT | **PASS** | 2 083 878 B, CRC32 DDR `A37BD434`, совпадает с ПК |
| U-Boot `fpga loadb` / PCAP | **PASS — один сеанс** | `echo $?`=0; `DEVCFG.INT_STS=0x50021004`, DONE bit2=1 |
| Новый AXI GPIO `0x41200000`, LED6 | **PASS — функциональный тест** | DATA=3, TRI=FFFFFFFF, запись DATA и все четыре состояния подтверждены оператором; TRI после диагностической записи не изменился |
| Timing sign-off данного BIT при штатном PS | **PENDING / mismatch** | прежняя STA 50/25 MHz не подтверждает расчётные ~125/~41,667 MHz; новый FACTORY_125 — отдельная ветка |
| Полный cold boot без зависимости от NAND | **PENDING** | использован уже работающий штатный FSBL/U-Boot, NAND не записывалась |
| Новый Linux/DTB, Ethernet, BRAM, UARTLite, FAN/PWM и повтор на второй плате | **PENDING** | не входят в этот аппаратный опыт |

[EBAZ-28.2H — UART → DDR → PCAP → AXI GPIO](EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md) · [Выдержки терминала и наблюдение оператора](../evidence/public/EBAZ-28.2H_UART_DDR_PCAP_2026-12-18.md). Публичные исходники/скрипты и контрольные суммы есть, точный исходный .bit не опубликован. Отдельная приёмка холодного возврата после этого сеанса не зафиксирована.

## Собственная PL: EBAZ-28.2R FACTORY_125 (19.12.2026)

| Проверка | Статус | Основание и ограничение |
|---|---|---|
| Route / STA 125 MHz | **PASS** | 1043/1043 nets, +1.335/+0.050/+3.020 ns, DRC 0; только 2 LED TIMING-18 |
| BIT, UART/Kermit → DDR | **PASS** | 2083878 B, SHA-256 совпал с manifest, CRC32 C17D3A1C |
| PCAP/PL | **PASS — один сеанс** | exit=0, DONE=1; новый BIT |
| PS clock contract | **PASS — по регистрам и STA** | до/после согласованные настройки ~125/~41.667 MHz; не инструментальное измерение |
| AXI GPIO / LED | **PASS — функциональный** | DATA=3/TRI=FFFFFFFF; LED 4/4 по оператору, повтор после одной Unknown command успешен |
| NAND-independent boot / cold rollback | **PENDING** | новая проверка холодного возврата не зафиксирована |
| Ethernet собственной PL / BRAM / UARTLite / новый Linux | **PENDING** | следующий этап EBAZ-28.3 |

[Отчёт FACTORY_125](EBAZ-28.2R_FACTORY125_UART_PCAP_AXI_GPIO_RU.md) · [Выдержки](../evidence/public/EBAZ-28.2R_FACTORY125_2026-12-19.md). Прежняя STA 50/25 MHz не переаттестована задним числом.

## Собственная PL: EBAZ-28.3C ETH125 (20.12.2026)

| Проверка | Статус | Доказательство |
|---|---|---|
| UART/Kermit → DDR → PCAP | **PASS** | 2083878 B, CRC32 F43B51FE, exit 0, DONE=1 |
| Ethernet U-Boot 100M, MII/MDIO, DHCP, gateway, внешний ICMP | **PASS** | Успешные ping шлюза, 8.8.8.8, 1.1.1.1 после восстановления uplink стенда |
| Ручной boot штатной Linux с ETH125 | **PASS** | NAND read kernel/DTB, bootm, без вызова загрузки заводской PL в U-Boot |
| Linux Ethernet 100M Full Duplex | **PASS** | ethtool, IPv4/default route, внешний ICMP 15/15, 0% loss |
| Linux AXI GPIO LED6 | **PASS — MMIO + визуальное подтверждение** | DATA=3 TRI=FFFFFFFF, devmem, сообщение оператора о работе LED; [лаборатория](AXI_GPIO/LED/README.md) |
| AXI GPIO в DT/драйвер, внешние устройства | **PENDING** | штатный DT не описывает AXI GPIO; внешние GPIO отдельно проектируются |
| Полный BSP, SSH/TFTP с ETH125, cold boot, timing sign-off, другая плата | **PENDING** | отдельные критерии; clock warning MACB остаётся |

[Публичный аппаратный протокол](../evidence/public/EBAZ-28.3C_ETH125_LINUX_AXI_GPIO_2026-12-20.md) · [Новый раздел AXI GPIO](AXI_GPIO/README.md). Исторические результаты EBAZ-28.2H/28.2R выше не переаттестованы.

## Автоматизация загрузки: EBAZ-28.3D / KonSol EBAZ Loader v0.2.4 (23.12.2026)

| Проверка | Статус | Доказательство и ограничение |
|---|---|---|
| Автоперехват `autoboot` (`d`) и вход в `zynq-uboot>` (GUI) | **PASS** | Один символ `d`, переход в U-Boot на живом стенде |
| Единый цикл `upload → CRC32 → PCAP → NAND Linux boot` (GUI) | **PASS — один сеанс** | `ebaz28_eth125_mii_TEST.bit` (2 083 878 B, CRC32 `F43B51FE`), `DONE=1`, `bootm` без `nandboot` |
| Linux Ethernet 100/Full + внешний ICMP после автозапуска | **PASS** | `ping -c 3 8.8.8.8` — 3/3, 0% потерь (`36.7–37.6 ms`) |
| Linux MMIO `AXI GPIO 0x41200000` (`LED6`) после автозапуска | **PASS — MMIO + оператор** | Чтение `0x00000003`, запись `0` и `3` подтверждены оператором |
| Offline модульные тесты `KonSol v0.2.4` | **PASS** | 42/42 тестов (`tools/konsol-ebaz-loader/TEST_RESULTS.txt`) |
| CLI `--boot-linux` / `--wait-login` на физической плате | **PENDING** | Проверено offline на модели U-Boot; физический прогон CLI отдельно |

[Публичный протокол EBAZ-28.3D](../evidence/public/EBAZ-28.3D_KONSOL_V024_AUTO_LINUX_2026-12-23.md) · [Лаборатория воспроизведения](EBAZ-28.3D_KONSOL_AUTO_LINUX_BOOT_RU.md) · [KonSol v0.2.4](../tools/konsol-ebaz-loader/README_RU.md). Не изменяет статус открытых вопросов (собственный DTB, драйвер AXI GPIO, `macb 25 MHz`, TFTP/SSH, cold boot).

## Быстрая загрузка по TFTP и фикс VT100 `resize`: EBAZ-28.3E / KonSol EBAZ Loader v0.3.0 (23.12.2026)

| Проверка | Статус | Доказательство и ограничение |
|---|---|---|
| Автоперехват `autoboot` (`d`) и проверка сети U-Boot (GUI) | **PASS** | `0xf800700c = 0x5802100f` (`DONE=1`), `dhcp` `1842 ms`, `setenv serverip` после `dhcp`, `UBOOT_NET_PASS` |
| Встроенный read-only TFTP (`blksize=1468`) → DDR → CRC32 | **PASS — один сеанс** | `2 083 878` B, `367.2 KiB/s` (~5,5 с, один повтор `* T`), `CRC32=F43B51FE` |
| Полный цикл `TFTP → PCAP → NAND Linux boot` (GUI) | **PASS — один сеанс** | `DONE=1` (`0x50021004`), `nand read` OK, `bootm` без `nandboot` |
| Фикс VT100 `resize` (`TerminalFilter` + автоответ `ESC [6n`) | **PASS** | Чистое приглашение `root@zedboard-zynq7:~#`, `0` байт `ESC` в журнале |
| Linux Ethernet 100/Full + внешний ICMP + `LED6` (`1`/`2`/`3`/`0`/`3`) | **PASS — MMIO + оператор** | `ping -c 3 8.8.8.8` (3/3, `42.020–42.294 ms`); `devmem 0x41200000` подтверждён оператором |
| Offline модульные тесты `KonSol v0.3.0` | **PASS** | 62/62 тестов (`tools/konsol-ebaz-loader/TEST_RESULTS.txt`) |
| CLI `--transport tftp`, внешний TFTP, cold-start отказ `DONE=0` | **PENDING** | Проверены offline в `tests/test_tftp_and_resize.py`; физический прогон отдельно |

[Публичный протокол EBAZ-28.3E](../evidence/public/EBAZ-28.3E_KONSOL_V030_TFTP_RESIZE_2026-12-23.md) · [Лаборатория воспроизведения](EBAZ-28.3E_KONSOL_TFTP_RESIZE_RU.md) · [KonSol v0.3.0](../tools/konsol-ebaz-loader/README_RU.md) · [Видео](https://youtu.be/bm7uBsmYzo0). Прежние открытые вопросы (`macb 25 MHz`, собственный DTB/драйвер `AXI GPIO`, SSH-процесс, независимый cold boot) не изменены.

## Аудит `U-Boot 2015.07` и рабочий цикл SSH/SCP под `ETH125`: EBAZ-28.3F (23.12.2026)

| Проверка | Статус | Доказательство и ограничение |
|---|---|---|
| Read-only аудит `U-Boot 2015.07` (`bdinfo`, `coninfo`, `printenv`, `nand`, `mmc`, `help`) | **PASS** | `5314/131068` B default env, `SC16G` (4-bit, 50 MHz), 5 bad blocks в `mtd8` |
| Сверка `/proc/mtd` (9 разделов, `128 MiB`) со сценариями U-Boot | **PASS** | `0x300000`/`0x800000`/`0x2220000`/`mtdblock6` точно совпадают |
| SSH-вход по ключу `ecdsa-sha2-nistp256` (`Dropbear v2016.72`, `MobaXterm v26.4`) | **PASS** | `Direct SSH: ✓`, `SSH-browser: ✓`; `-s` (password off), `xauth` отсутствует |
| Файловый обмен (чтение и запись через SSH-browser / SCP) | **PASS — оператор** | Подтверждено оператором в обе стороны; `md5sum` и путь в лог не сохранялись |
| Чтение `AXI GPIO 0x41200000` из SSH-сессии | **PASS** | `devmem 0x41200000 32` → `0x00000003` |
| Диагностика `eth0` (`ethtool -S`, `/proc/net/dev`, `softnet_stat`, `ptype`) | **PASS** | 0 аппаратных ошибок MAC, `softnet dropped=0`, `time_squeeze=0`; EtherType broadcast-шума не снимался |
| C-утилита `AXI GPIO` (`mmap`), чистый DTB / Buildroot по TFTP в RAM, свой `BOOT.BIN` на SD | **PENDING** | Следующие этапы проекта |

[Публичный протокол EBAZ-28.3F](../evidence/public/EBAZ-28.3F_UBOOT_AUDIT_SSH_ETH125_2026-12-23.md) · [Справочник и воспроизведение](EBAZ-28.3F_UBOOT_AUDIT_SSH_RU.md). Не изменяет статус открытых вопросов (`macb 25 MHz`, собственный DTB/драйвер `AXI GPIO`, CLI `--transport tftp` на железе, независимый cold boot).

## Что известно по схеме, но ещё не проверено как функция

| Узел | Статус | Предел достоверности |
|---|---|---|
| Красный/зелёный LED6 W14/W13 | **REFERENCE** | Физическая разводка подтверждается XDC/схемой; программный контроль в нашем factory bitstream неизвестен |
| FAN J3/J5 PWM и SPEED | **REFERENCE** | PL U12/V13, V12/V15; не выполнен тест с вентиляторами; оптообвязка зависит от ревизии |
| 42 сигнальных линии DATA1–3 | **REFERENCE** | Справочная карта 14 на разъём; свободность GPIO в текущей FPGA не доказана |
| Управление прочими новыми AXI блоками и заводской PL | **PENDING** | Минимальный собственный AXI GPIO испытан отдельно в EBAZ-28.2H; это не подтверждает произвольные MMIO окна |
| Hot insertion/removal microSD | **UNKNOWN** | Пока подтверждена SD-карта, установленная при загрузке |
| Загрузка SoC с microSD вместо NAND | **UNKNOWN** | Загрузочные резисторы не переключались; теста SD boot нет |
| Полная совместимая собственная PL / аппаратные PWM | **PENDING** | Минимальный AXI GPIO FACTORY_125 прошёл STA и аппаратный функциональный опыт EBAZ-28.2R, но не полный BSP/совместимость |
| Полная схема заводского майнера / протокол ASIC | **UNKNOWN** | Оригинальная логика PL и карта регистров майнера не восстановлены |

## Как воспроизводить и документировать PASS

Каждый новый лабораторный результат должен фиксировать **что проверяли; на какой плате/ревизии; ОС/DT/bitstream; команды; реальный вывод; дату; пределы вывода**. Для реестра не подходят формулировки «должно работать», «есть в XDC» или «работает у другого автора».

Старые документы часто содержат этапы вида «ожидается», «ещё не проверено». Это **исторические этапы**, а не текущий итог; эта матрица — актуальная точка входа. За детальными журналами идите в [полный каталог](README.md).

**Безопасность:** публикация материалов не предполагает размещение factory bitstream, полных дампов NAND, host keys, персональных конфигураций SSH и чужого исходного кода без прав на распространение.


## KonSol v0.4.1 / v0.5.0 — 27.12.2026

| Проверка | Статус | Доказательство / ограничения |
|---|---|---|
| Clock Inspector | PASS | 4×44 регистров; 1,0,12 изменений; расчётные частоты |
| Reset Inspector | PASS | 7×20; 0 изменений между чтениями, не исключает кратких импульсов |
| Автоматический архив | PASS | 11 оригинальных снимков, все SHA-256 совпали |
| v0.5.0 offline | PASS | 103/103 тестов |
| DDR → PCAP → Linux | PASS | CRC F43B51FE, DONE, штатное ядро, заводская PL пропущена |
| Повторная проверка DDR после PCAP | EXPECTED STOP | B866785D, совпадает с моделью DMA alignment/byte swap |
| Ethernet / DHCP / ICMP | PASS | 100 Mbps Full; 3/3 к роутеру и 8.8.8.8 |
| AXI GPIO | PASS (доступ) | Чтение и команды записи без ошибок; визуальная проверка не записана |
| Причина перезапуска / RTC | PENDING | Контролируемый тест причин сброса и RTC не выполнен |

[Протокол и проверяемые JSON](../evidence/public/KonSol-Inspectors-2026-12-27/README.md) · [Reset Inspector](../tools/konsol-ebaz-loader/RESET_INSPECTOR_RU.md) · [Видео](https://youtu.be/QgwNsqObRXw).

## KonSol v0.6.0 — 28.12.2026 (МСК)

| Функция | Статус | Доказательство / границы |
|---|---|---|
| MIO Inspector | PASS | 54 MIO, 58 SLCR во всех трёх снимках; декодирование без замечаний |
| EMIO GPIO (U-Boot) | PASS | 8/8 до/после PCAP; все значения нулевые, не вывод о маршрутизации |
| EMIO GPIO (Linux) | GUARD PASS / NOT READ | GPIO gate OFF, 8 регистров намеренно не прочитаны |
| Сравнение и архивирование | PASS | 0/66 затем 1/58 общих; SHA256 и значения UART совпадают |
| TFTP, CRC, PCAP, U-Boot DHCP/ICMP | PASS | F43B51FE; DONE; ping шлюза |
| Linux с текущей PL | PASS | root prompt и чтение 58 SLCR |
| Linux IP и AXI GPIO в данном сеансе | NOT TESTED | Link up не доказывает IP; прошлые PASS неизменны |
| Автоматические тесты | PASS | 114/114 |

[Протокол](../evidence/public/KonSol-MIO-EMIO-2026-12-28/README.md) · [Инструкция](../tools/konsol-ebaz-loader/MIO_INSPECTOR_RU.md) · [Видео](https://youtu.be/S4StRxHhmmc).


## KonSol v0.7.3 — AXI / SSH (28.12.2026, МСК)

| Проверка | Статус | Доказательство / ограничение |
|---|---|---|
| U-Boot bdinfo (v0.7.0) | **PASS** | 3 снимка, одинаковые параметры после DDR/PCAP, кроме DHCP IP |
| Linux UART v0.7.0–0.7.2, драйверы | **FAIL** | Тайм-аут; ответы дошли после завершения ожидания |
| SSH DIRECT Linux | **PASS** | 4/4 одинаковых снимка, 2 с каждый по журналу (точность 1 с), без записи NAND/SD |
| iomem / DT / platform | **PASS** | 20 / 37 / 36; метаданные, не аппаратный ответ каждого блока |
| SHA256 снимков и секций | **PASS** | Независимый verify.py в каталоге протокола |
| RAM staging | **NOT TESTED** | Реальный режим DIRECT |
| Offline tests | **PASS** | 140/140 |

[Протокол](../evidence/public/KonSol-AXI-SSH-2026-12-28/README.md) · [SSH](../tools/konsol-ebaz-loader/SSH_TRANSPORT_RU.md) · [Видео](https://youtu.be/PzJh7ge50NY). Собственный DTB, проверка драйвера AXI GPIO, холодная загрузка остаются открыты.

## KonSol v0.8.1 — Device Tree Inspector (28.12.2026, МСК)

| Проверка | Статус | Доказательство / ограничение |
|---|---|---|
| v0.8.0 Linux DT | FAIL | Invalid driver record; исправлена допустимая пунктуация/пробелы в sysfs-именах |
| SSH DIRECT, полное живое DT | **PASS** | 3/3, 60 узлов, 418 свойств, 35 связей sysfs (20 bound / 15 UNBOUND), 34 147 B |
| Повторяемость | **PASS** | 0 изменений дважды; по 3 с на съём по журналу с точностью 1 с |
| Canonical SHA256 и архив | **PASS** | Оригиналы сверены до обезличивания; публичные хеши пересчитаны, независимый verify.py |
| Сверка ETH125 | **PASS (metadata only)** | BRAM 0x40000000 объявлен, UNBOUND; UARTLite 0x42C00000 объявлен, uartlite; AXI GPIO 0x41200000 не найден среди переведённых диапазонов |
| Offline tests | **PASS** | 165/165 |
| Собственный DTB, драйвер AXI GPIO, новый Linux, независимый cold boot | OPEN | Этот эксперимент читает только метаданные существующей Linux, не тестирует физический ответ IP |

[Протокол](../evidence/public/KonSol-Device-Tree-2026-12-28/README.md) · [Лаборатория](../tools/konsol-ebaz-loader/DEVICE_TREE_INSPECTOR_RU.md) · [Видео](https://youtu.be/YhMhOYbObPU).

## KonSol v0.9.0 — Driver Inspector (28.12.2026, МСК)

| Проверка | Статус | Доказательство / ограничение |
|---|---|---|
| Driver SSH DIRECT | **PASS** | 3/3, 26 880 B каждый, 2/3/3 с по секундному журналу |
| Инвентаризация | **PASS** | 41 устройство: 25 bound / 16 UNBOUND; 124 registered; 96 class devices; 9 шин и 9 классов доступны |
| Сверка Device Tree | **PASS** | 35/35 точных совпадений bus/device/driver/of_node; DT содержательно идентичен v0.8.1 |
| Повторяемость и IRQ | **PASS** | 0 структурных изменений, менялись только interrupts; Ethernet +622/+456, twd +859/+525 |
| Архив / SHA256 | **PASS** | 5/5 оригинальных снимков; публичные копии обезличены и проверяемы |
| Автоматические тесты | **PASS** | 188/188 |
| Физический ответ всех IP / свой DTB / драйвер AXI GPIO | OPEN | Диагностика метаданных не заменяет функциональный эксперимент |
| MACB 25 MHz, RTC PCF8563, GPIO invalid, SD/JFFS2 warnings | OPEN | Диагностические строки dmesg; причины отдельно не установлены |

[Протокол](../evidence/public/KonSol-Driver-2026-12-28/README.md) · [Лаборатория](../tools/konsol-ebaz-loader/DRIVER_INSPECTOR_RU.md) · [Видео](https://youtu.be/R1qNux2Pfi8).
