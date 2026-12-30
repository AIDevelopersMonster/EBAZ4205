# Документация EBAZ4205 — оглавление

**[EBAZ-29 — собственный Device Tree для ETH125](EBAZ-29_DEVICE_TREE_RU.md)** · Следующий опыт — проверка aliases и memory.

[EBAZ-29 • Часть 1](../labs/EBAZ-29/part-1/README.md) · [ZIP для повторения](../labs/EBAZ-29/part-1/EBAZ-29-part1.zip) · [Результаты](../labs/EBAZ-29/part-1/BOARD_RU.md) · [SHA256](../labs/EBAZ-29/part-1/EBAZ-29-part1.zip.sha256)

**EBAZ4205 Reference & Developer Guide.** Этот раздел предназначен для владельцев платы, разработчиков Linux/ARM/FPGA, ремонтников и авторов учебных лабораторий.

> **Как читать:** начинайте с актуальных обзорных руководств и [матрицы подтверждения](VERIFICATION_MATRIX_RU.md). Файлы с номерами **EBAZ-03…28** — подробные оригинальные технические журналы и воспроизводимые опыты. Ранние записи отражают состояние **на дату измерения** и могут содержать впоследствии исправленные предположения. Историю не переписываем задним числом.

[Главная страница](../README.md) · [Первый запуск](QUICKSTART_RU.md) · [Подтверждённые результаты](VERIFICATION_MATRIX_RU.md) · [Сторонние проекты](EBAZ-21_COMMUNITY_PROJECTS_REVIEW_RU.md) · [Видеолетопись / Video index](../VIDEO_INDEX.md)

## Инженерные инспекторы KonSol

[AXI / Address Map Inspector v0.7.3](../tools/konsol-ebaz-loader/AXI_INSPECTOR_RU.md) · [SSH Transport](../tools/konsol-ebaz-loader/SSH_TRANSPORT_RU.md) · [Аппаратный протокол](../evidence/public/KonSol-AXI-SSH-2026-12-28/README.md) · [Видео](https://youtu.be/PzJh7ge50NY).

[Clock Inspector](../tools/konsol-ebaz-loader/CLOCK_INSPECTOR_RU.md) · [Reset Inspector](../tools/konsol-ebaz-loader/RESET_INSPECTOR_RU.md) · [Воспроизводимый протокол 27.12.2026](../evidence/public/KonSol-Inspectors-2026-12-27/README.md) · [Видео](https://youtu.be/QgwNsqObRXw).

[MIO / EMIO Inspector v0.6.0](../tools/konsol-ebaz-loader/MIO_INSPECTOR_RU.md) · [Аппаратный протокол](../evidence/public/KonSol-MIO-EMIO-2026-12-28/README.md) · [Видео](https://youtu.be/S4StRxHhmmc).

## Учебный маршрут

[Лабораторные работы LAB-01…07](../tutorials/README.md) — организованы по принципу «цель → исходники → сборка/запуск → доказательство → ограничения». Нумерация LAB отделена от исторических EBAZ-XX. Первые четыре урока отражают реально пройденные испытания; FPGA LED/KEY, HDMI и собственный AXI пока PENDING.

## С чего начать

| Вопрос | Документ |
|---|---|
| Где смотреть видео по проекту? | [Видеолетопись EBAZ4205 (RU/EN)](../VIDEO_INDEX.md) — прямые ссылки, даты и связанные лаборатории |
| Что за плата, как безопасно начать? | [Первый запуск: UART, Linux, SD и кнопки](QUICKSTART_RU.md) |
| Какие блоки находятся в ARM/PS и FPGA/PL? | [Архитектура и карта интерфейсов](ARCHITECTURE_RU.md) |
| Что действительно испытано на нашей плате? | [Матрица аппаратной верификации](VERIFICATION_MATRIX_RU.md) |
| Как получить STA и аппаратный PASS на штатных 125 MHz? | [EBAZ-28.2R — FACTORY_125](EBAZ-28.2R_FACTORY125_UART_PCAP_AXI_GPIO_RU.md) — 19.12.2026, RTL/STA/PCAP/AXI GPIO |
| Как загрузить собственную PL без JTAG? | [EBAZ-28.2H — UART → DDR → PCAP → AXI GPIO](EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md) — аппаратный PASS 18.12.2026; bitstream, Kermit, CRC, PCAP, GPIO, ограничения |
| Как автоматически загрузить свою PL и сразу запустить Linux? | [EBAZ-28.3D — KonSol v0.2.4: `.bit → FPGA → Linux`](EBAZ-28.3D_KONSOL_AUTO_LINUX_BOOT_RU.md) — аппаратный PASS 23.12.2026; один клик в GUI/CLI без ручных команд U-Boot |
| Как загружать `.bit` за секунды по TFTP (Ethernet) без мусора `resize`? | [EBAZ-28.3E — KonSol v0.3.0: TFTP + фикс VT100 `resize`](EBAZ-28.3E_KONSOL_TFTP_RESIZE_RU.md) — аппаратный PASS 23.12.2026 (~5,5 с, `367.2 KiB/s`, UART как резерв) |
| Как устроен штатный `U-Boot 2015.07`, NAND (`mtd0–mtd8`) и SSH/SCP (`MobaXterm`)? | [EBAZ-28.3F — аудит U-Boot, карта NAND и SSH/SCP под `ETH125`](EBAZ-28.3F_UBOOT_AUDIT_SSH_RU.md) — аппаратный PASS 23.12.2026 (`Dropbear v2016.72`, `ethtool`/`softnet_stat`/`ptype`) |
| Как развивать исходники и документацию? | [CONTRIBUTING](../CONTRIBUTING.md) |
| Чем отличаются платы и прошивки других авторов? | [Атлас сторонних проектов](EBAZ-21_COMMUNITY_PROJECTS_REVIEW_RU.md) |

## GPIO и управление устройствами

- **[AXI GPIO](AXI_GPIO/README.md)** — отдельный раздел PS → AXI → PL: [набортные LED](AXI_GPIO/LED/README.md) (U-Boot и Linux, PASS), [внешние устройства](AXI_GPIO/EXTERNAL/README.md) (план, PENDING).
- [PS GPIO / MIO — кнопки SW2 и SW3](EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md) — отдельная подсистема.

## Аппаратная часть

- [Архитектура PS/PL, интерфейсы, SD, NAND и ограничения заводской FPGA](ARCHITECTURE_RU.md) — компактная карта для всех.
- [EBAZ-21 — схемы, распиновка DATA, загрузочная FPGA](EBAZ-21_BOARD_PINOUT_AND_FACTORY_FPGA_RU.md) — детальный аппаратный источник.
- [EBAZ-23 — PS MIO/EMIO, кнопки, SD, LED, вентиляторы](EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md) — исследовательский журнал с измерениями.
- [Таблицы pinout в CSV](../hardware/README.md) — машиночитаемые таблицы, статус «REFERENCE» отдельно от аппаратного PASS.

## Linux, NAND и восстановление

| Журнал | Для чего он |
|---|---|
| [EBAZ-03 — UART, U-Boot и диагностическая Linux](EBAZ-03_UART_LINUX_SHELL_RU.md) | Доступ с USB–TTL и временная загрузка без майнера; опасные команды явно оговорены |
| [EBAZ-14 — автономная Linux, Ethernet и SSH](EBAZ-14_AUTONOMOUS_LINUX_BOOT_RU.md) | Фактический результат после очистки майнера; рабочая NAND, DHCP и Dropbear |
| [EBAZ-16 — исследование JFFS2 CRC](EBAZ-16_JFFS2_CRC_AUDIT_RU.md) | Разбор конкретного предупреждения файловой системы и причин |
| [EBAZ-19 — восстановление JFFS2](EBAZ-19_CLEAN_JFFS2_REBUILD_RU.md) | Расширенный протокол резервного копирования, анализа и пересборки; **не инструкция для первого включения** |
| [EBAZ-20 — инвентаризация PS, PL и Linux](EBAZ-20_SYSTEM_INVENTORY_RU.md) | Устройства, MMIO-окна и реальные тесты AXI BRAM |
| [EBAZ-20 — аудит загрузки, служб и Cortex-A9](EBAZ-20_BOOT_INIT_CPU_AUDIT_RU.md) | Подробный последовательный журнал boot, SSH, mdev, SNTP и сетевых сервисов |

## Разработка ПО и FPGA

| Материал | Назначение |
|---|---|
| [EBAZ-20 — кросс-компилятор для ARM](EBAZ-20_ARM_TOOLCHAIN_RU.md) | Ubuntu/WSL2 → ELF32 ARM Cortex-A9 → испытание |
| [AXI: теория и реальный пример EBAZ-20](EBAZ-20_AXI_ARM_FPGA_PRACTICAL_RU.md) | AXI4/AXI-Lite, адресация BRAM, границы доказанного |
| [Исходники приложений](../software/README.md) | BRAM reader, SNTP, тест кнопок на C |
| [Комплектная microSD / EBAZ4205 Developer SD](../sdcard/README.md) | Работа из уже загруженной NAND Linux; работающий shell-тест кнопок |
| [FPGA/RTL](../rtl/README.md) | Статус собственных HDL-проектов; схема FPGA третьих лиц не равна нашему проекту |
| [EBAZ-28 — сборка AXI GPIO](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md) | История PS7, synthesis, implementation, bitgen и clock review |
| [EBAZ-28.2H — UART → DDR → PCAP → AXI GPIO](EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md) | Реальный UART/DDR/PCAP и четыре состояния LED из U-Boot; [выдержки сеанса](../evidence/public/EBAZ-28.2H_UART_DDR_PCAP_2026-12-18.md) |

## Источники, повторное использование и передача платы

| Материал | Назначение |
|---|---|
| [EBAZ-21 — атлас сторонних проектов](EBAZ-21_COMMUNITY_PROJECTS_REVIEW_RU.md) | Авторы, проекты, инструменты, ограничения, лицензии и применимость |
| [EBAZ-15 — процедура передачи покупателю](EBAZ-15_CLIENT_HANDOFF_RU.md) | Проект приёмки, индивидуальные настройки доступа и границы готовности |
| [EBAZ-22 — продуктовый план](EBAZ-22_COMMERCIAL_PRODUCT_BRIEF_RU.md) | Внутренние допущения о комплектации и реализации, **не паспорт серийного изделия** |

## Как соотносятся папки

- [hardware](../hardware/README.md) — физические выводы и CSV-карты.
- [software](../software/README.md) — исходники Linux-программ, сборка, тестирование.
- [sdcard](../sdcard/README.md) — файлы, которые можно копировать на комплектную SD-карту.
- [rtl](../rtl/README.md) — собственные FPGA-исходники, когда они будут созданы и проверены.
- [tools](../tools/README.md) — утилиты инженера.
- [tests](../tests/README.md) — инфраструктура тестов; **не заменяет физические испытания**.
- [evidence/public](../evidence/public/README.md) — безопасные публичные доказательства.
- [releases](../releases/README.md) — проверенные пакеты, если и когда опубликованы.

## Обозначения достоверности

**PASS** — подтверждено выводом нашей платы (обычно одного экземпляра, одной ревизии и конфигурации). **REFERENCE** — сведения схемы/репозитория третьих лиц, не наша аппаратная проверка. **PENDING** — приготовлено, но не проверено. **UNKNOWN** — не доказано. **RISK** — действия, которые могут нарушить работающую систему.

Для любой новой информации указывать конкретную версию Linux/FPGA, дату, источник, вывод теста и пределы применимости. Не публиковать ключи, дампы NAND, закрытые прошивки и чужой код без права распространения.

