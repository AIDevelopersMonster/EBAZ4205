# EBAZ4205 — дорожная карта и точка продолжения

## Продолжение EBAZ-29 · 02.01.2027

**Далее 29.20 · DT-06 и TOOL-01.** [EBAZ-29.19](labs/EBAZ-29/part-19/README.md) · [MIO](labs/EBAZ-29/part-19/MIO.md) · [EMIO](labs/EBAZ-29/part-19/EMIO.md) — завершено. Начать с фиксации исходных DTS и DTB по ревизиям и версии dtc.

База стенда — EBAZ4205 XC7Z010, ETH125 (CRC32 F43B51FE), U-Boot 2015.07, Linux 4.6.0-xilinx, KonSol Loader 1.9.1 и DT Configurator 0.3. В Linux проверить model «KonSol EBAZ4205 ETH125 v1.3-test GPIO» и 45 узлов, включая memory@0 и pmu@f8891000. Если после перезапуска вернулась заводская PL, сначала восстановить связку ETH125 и DT по инструкции 29.18. Не перезаписывать NAND.

### Последовательность работ

| Выпуск | ID и задача | Что сохранить для закрытия |
|---|---|---|
| 29.16 · PASS | SMP-01, OBS-03 · контроль после 29.15 | DDR 256 МиБ, CMA 16 МиБ, оба ядра online. same/split 2,00/1,00 с. |
| 29.17 · PASS | DT-04, DT-05 | [Исправленные имена и проверка RAM, PMU](labs/EBAZ-29/part-18/dt/). |
| 29.18 · PASS | RST-01 | [RSTC, reset_zynq, 0 ссылок resets, автоматический контроль](labs/EBAZ-29/part-18/evidence/board.json). |
| 29.19 · завершено | PIN-01 и NET-02 | [EBAZ-29.19](labs/EBAZ-29/part-19/README.md) · [MIO](labs/EBAZ-29/part-19/MIO.md) · [EMIO](labs/EBAZ-29/part-19/EMIO.md). 13 MIO в [резерве № 2](https://github.com/AIDevelopersMonster/EBAZ4205/issues/2). 0 из 64 GPIO EMIO выведено, 42 возможных контакта DATA. U-Boot по архиву, Linux 100 Full, ping 10/10. Рост rx_dropped исследовать отдельно. |
| **29.20 · следующий** | DT-06, TOOL-01 · итоговая проверка каждой ревизии | Сравнить исходный DTS, DTB и декомпиляцию. Сохранить версию dtc, предупреждения, проверку ссылок, SHA256 и результат загрузки. Перечислить оставшиеся замечания. |

После 29.20 — собственное ядро Linux и продолжение PL-03. Включить CONFIG_GPIO_XILINX, подтвердить привязку, gpiochip и LED6. Не управлять занятыми линиями через devmem. Отдельные опыты CPUFreq, PMU и общей памяти остаются в журнале. XADC отложен до конца курса.

### Как продолжать работу

Порядок выпусков хранится здесь. [Журнал исправлений](labs/EBAZ-29/CORRECTIONS_RU.md) содержит критерии и доказательства по ID. При закрытии выпуска обновить обе точки продолжения одним коммитом, приложить протокол и указать оставшиеся задачи. При незавершённом опыте сохранить последний проверенный шаг. Публикация инструмента сама по себе не закрывает аппаратный опыт.

## История выпусков и прежние планы

Ниже сохранены решения на момент каждого выпуска. Для продолжения используйте очередь выше.

**[EBAZ-29.18 · RSTC и Reset Inspector](labs/EBAZ-29/part-18/README.md)** · [Видео](https://youtu.be/9GPXBb0OYwM) · [KonSol v1.9.1](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-18/KonSol-1.9.1.zip) · [Весь комплект](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-18/EBAZ-29.18.zip)

**[EBAZ-29.15 · KonSol DT Configurator v0.2](labs/EBAZ-29/part-15/README.md)** · [Видео](https://youtu.be/T-n03Cik7Qw) · [Скачать конфигуратор](labs/EBAZ-29/part-15/KonSol-DT-Configurator-0.2.zip) · [Комплект ZIP](labs/EBAZ-29/part-15/EBAZ-29.15.zip) · DT v1.3-test GPIO, 45 узлов, LED6 проверен из U-Boot и Linux через MMIO. Драйвер GPIO_XILINX в ядре стенда отключён.

**[EBAZ-29.14 · Проверка 46 ссылок clocks](labs/EBAZ-29/part-14/README.md)** · [Таблица](labs/EBAZ-29/part-14/links.csv) · 28 узлов, 40 ID, 16 ссылок у disabled. DT v1.2 сохранён.

**[EBAZ-29.13 · Clock Inspector и KonSol v1.8.0](labs/EBAZ-29/part-13/README.md)** · [Видео](https://youtu.be/yr10Edn5t5k) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/KonSol_EBAZ_Loader_v1.8.0.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/EBAZ-29.13.zip) · PLL, FCLK, GEM0 и потребители DT v1.2.

**[EBAZ-29.12 · SLCR Inspector и KonSol v1.7.0](labs/EBAZ-29/part-12/README.md)** · [Видео](https://youtu.be/ih831w2juK0) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-12/KonSol_EBAZ_Loader_v1.7.0.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-12/EBAZ-29.12.zip) · SYSCON / REGMAP, DT v1.2.

**[EBAZ-29.11 · GIC и KonSol v1.6.1](labs/EBAZ-29/part-11/README.md)** · [Видео](https://youtu.be/f0X6CPEMMRc) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/KonSol_EBAZ_Loader_v1.6.1.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/EBAZ-29.11.zip) · eth0 CPU0 → CPU1 → CPU0, DT v1.2 без изменений.

**[EBAZ-29.10 · Шина AMBA в Device Tree v1.2](labs/EBAZ-29/part-10/README.md)** · simple-bus, ranges, Ethernet, SLCR и CLKC · [ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-10/EBAZ-29.10.zip) · [Проверка SSH и офлайн](labs/EBAZ-29/part-10/check.py)

**[EBAZ-29.9 · KonSol v1.5.0 и Device Tree v1.2](labs/EBAZ-29/part-9/README.md)** · [Видео](https://youtu.be/zJEPfizjyYk) · [Скачать KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/KonSol_EBAZ_Loader_v1.5.0.zip) · [Вся лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/EBAZ-29.9.zip) · [DT-03 PASS](labs/EBAZ-29/part-9/BOARD_RU.md)

**[EBAZ-29.8 · VCCPINT и Device Tree v1.1](labs/EBAZ-29/part-8/README.md)** · [Видео](https://youtu.be/M4yABR4lxgg) · [Комплект ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-8/EBAZ-29.8.zip) · [DT-02 PASS](labs/EBAZ-29/part-8/BOARD_RU.md)

**[EBAZ-29.7 · Собственный Device Tree из DDR](labs/EBAZ-29/part-7/README.md)** · [Видео](https://youtu.be/Xe35LXHjFW4) · [KonSol 1.4.1 + ETH125 + проекты ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-7/EBAZ-29.7-KonSol-1.4.1.zip) · [Протокол](labs/EBAZ-29/part-7/BOARD_RU.md) · [Повторение](labs/EBAZ-29/part-7/REPRODUCE.md)

**[Исходный черновик EBAZ-29.7](labs/EBAZ-29/device-tree/ebaz4205-eth125.dts)** · [Сборка и решения по узлам](labs/EBAZ-29/device-tree/README.md) · Публичный DTS проверен автономно. На плате загружена отдельная локальная редакция.

**[Единый журнал исправлений EBAZ-29](labs/EBAZ-29/CORRECTIONS_RU.md)** · По 1–2 пункта на выпуск.

**31.12.2026 · [EBAZ-29 • Часть 6. Два Cortex-A9 и CPU Affinity](labs/EBAZ-29/part-6/README.md)** · [ZIP](labs/EBAZ-29/part-6/EBAZ-29-part6.zip) · [SHA256](labs/EBAZ-29/part-6/EBAZ-29-part6.zip.sha256) · [Протокол](labs/EBAZ-29/part-6/BOARD_RU.md) · [Повторение](labs/EBAZ-29/part-6/REPRODUCE.md) · [MOD-01 XADC](labs/EBAZ-29/part-6/MOD-01.md)

**31.12.2026 · [EBAZ-29 • Часть 5. Кеш Cortex-A9, PL310 и SCU](labs/EBAZ-29/part-5/README.md)** · [ZIP](labs/EBAZ-29/part-5/EBAZ-29-part5.zip) · [SHA256](labs/EBAZ-29/part-5/EBAZ-29-part5.zip.sha256) · [Протокол](labs/EBAZ-29/part-5/BOARD_RU.md) · [Повторение](labs/EBAZ-29/part-5/REPRODUCE.md)

**30.12.2026 · [EBAZ-29 • Часть 4. Два ядра ARM Cortex-A9](labs/EBAZ-29/part-4/README.md)** · [Видео](https://youtu.be/gmu0L0Mgf1U) · [ZIP](labs/EBAZ-29/part-4/EBAZ-29-part4.zip) · [SHA256](labs/EBAZ-29/part-4/EBAZ-29-part4.zip.sha256) · [Протокол](labs/EBAZ-29/part-4/BOARD_RU.md) · [Повторение](labs/EBAZ-29/part-4/REPRODUCE.md)

**30.12.2026 · [EBAZ-29 • Часть 3. DDR, CMA и изменения FDT](labs/EBAZ-29/part-3/README.md)** · [ZIP](labs/EBAZ-29/part-3/EBAZ-29-part3.zip) · [SHA256](labs/EBAZ-29/part-3/EBAZ-29-part3.zip.sha256) · [Протокол](labs/EBAZ-29/part-3/BOARD_RU.md) · [Автоматизация](labs/EBAZ-29/part-3/REPRODUCE.md) · [Сценарий](labs/EBAZ-29/part-3/STORY_RU.md)

**30.12.2026 · [EBAZ-29 • Часть 2. Практика aliases](labs/EBAZ-29/part-2/README.md)** · [ZIP](labs/EBAZ-29/part-2/EBAZ-29-part2.zip) · [SHA256](labs/EBAZ-29/part-2/EBAZ-29-part2.zip.sha256) · [Протокол](labs/EBAZ-29/part-2/BOARD_RU.md) · [Автоматизация](labs/EBAZ-29/part-2/REPRODUCE.md)

**[EBAZ-29 — собственный Device Tree для ETH125](docs/EBAZ-29_DEVICE_TREE_RU.md)** · Актуальная очередь в [журнале исправлений](labs/EBAZ-29/CORRECTIONS_RU.md).

[EBAZ-29 • Часть 1](labs/EBAZ-29/part-1/README.md) · [ZIP для повторения](labs/EBAZ-29/part-1/EBAZ-29-part1.zip) · [Результаты](labs/EBAZ-29/part-1/BOARD_RU.md) · [SHA256](labs/EBAZ-29/part-1/EBAZ-29-part1.zip.sha256)

## 30.12.2026 — KonSol v1.0.0 Stable

Завершены Hardware Contract Inspector и Capture All. [Скачать ZIP с ETH125](tools/konsol-ebaz-loader/KonSol_EBAZ_Loader_v1.0.0_Stable.zip) · [Запуск](tools/konsol-ebaz-loader/START_RU.md) · [Протокол приёмки](evidence/public/KonSol-Stable-2026-12-30/README.md)

Для продолжения работ сохраните исходный контракт до изменения Device Tree. Проверьте соответствие узлов BRAM, UART Lite и AXI GPIO фактическому проекту PL. Автоматическая идентификация PL остаётся открытой задачей.

## Архивная контрольная точка 28.12.2026 — KonSol v0.9.0 (BOARD PASS: Driver / SSH DIRECT)

3/3 снимка, 41 устройство (25 bound / 16 UNBOUND), 124 registered drivers, 96 class devices, 35/35 совпадений с DT, 0 структурных изменений, 26 880 B по 2/3/3 с; 188/188 offline tests. Динамика IRQ Ethernet и таймера подтверждена. Дополнительные AXI и DT снимки из того же сеанса проверены. [Протокол](evidence/public/KonSol-Driver-2026-12-28/README.md) · [Лаборатория](tools/konsol-ebaz-loader/DRIVER_INSPECTOR_RU.md) · [Видео](https://youtu.be/R1qNux2Pfi8).

**Согласованная последовательность:** v0.9.0 Driver Inspector завершён → **v0.10.0 Hardware Contract Inspector** (Vivado XSA/HWH ↔ DT ↔ Linux; только диагностика и проектирование контракта) → **v1.0.0 Integrated Engineering Environment Zynq-7000**, управляемая модернизация. Собственный DTS/DTB, драйвер AXI GPIO, новые Linux/BSP, U-Boot и cold boot ещё не подтверждены; сохранение NAND до безопасных испытаний. PetaLinux 2026 остаётся кандидатом.

## Предыдущая контрольная точка 28.12.2026 — KonSol v0.8.1 (BOARD PASS: Device Tree / SSH DIRECT)

3/3 полных живых снимка DT: 60 узлов, 418 свойств, 35 связей sysfs (20 bound, 15 UNBOUND), 34 147 B, по 3 с по журналу. Два последовательных сравнения — 0 изменений. 165/165 offline tests. В заводском DT объявлены BRAM и UARTLite, AXI GPIO 0x41200000 не найден в переведённых диапазонах. [Протокол](evidence/public/KonSol-Device-Tree-2026-12-28/README.md) · [Лаборатория](tools/konsol-ebaz-loader/DEVICE_TREE_INSPECTOR_RU.md) · [Видео](https://youtu.be/YhMhOYbObPU).

**Историческая задача (уточнена в плане v0.10):** сверить DT с аппаратным контрактом Vivado (XSA/HWH, адреса, IRQ, clocks, resets), подготовить собственный DTS/DTB и тест драйвера AXI GPIO, затем проверять новый Linux без изменения NAND. Не считать декларацию DT доказательством наличия IP.

## Предыдущая контрольная точка 28.12.2026 — KonSol v0.7.3 (BOARD PASS: SSH DIRECT)

AXI / Address Map Inspector: три U-Boot bdinfo, затем TFTP/CRC32/PCAP и Linux с текущей PL; после неустранённых UART-тайм-аутов — SSH с существующей ключевой авторизацией. 4/4 снимка DIRECT за ~2 с (9066 B каждый), все три секции идентичны; 140/140 тестов. Заводской DT объявляет BRAM и UARTLite, но не AXI GPIO 0x41200000 текущего проекта. RAM staging не испытан, слепое MMIO-сканирование не выполнялось. [Протокол](evidence/public/KonSol-AXI-SSH-2026-12-28/README.md) · [SSH](tools/konsol-ebaz-loader/SSH_TRANSPORT_RU.md) · [Видео](https://youtu.be/PzJh7ge50NY).

**PetaLinux 2026 — REFERENCE / PENDING:** UG1144 [2026.1 Introduction](https://docs.amd.com/r/2026.1-English/ug1144-petalinux-tools-reference-guide/Introduction) подтверждает ARM SDK и System Device Tree для Zynq-7000. [UG1144 2026.2 — Zynq 7000](https://docs.amd.com/r/en-US/ug1144-petalinux-tools-reference-guide/Zynq-7000) (11.11.2026) описывает создание Zynq-проекта, импорт XSA и FPGA Manager; [загрузка SD](https://docs.amd.com/r/en-US/ug1144-petalinux-tools-reference-guide/Booting-PetaLinux-Image-on-Hardware-with-an-SD-Card) включает Zynq-7000. Завершение поддержки после 2026.2 не означает исчезновения инструментария. PetaLinux 2026.1/2026.2 остаётся самостоятельным приоритетным кандидатом на новый BSP EBAZ4205 наряду с Buildroot и EDF. Проверить соответствие версий Vivado/Vitis/XSA/SDT, требования к хосту, 256 MiB DDR, драйверы, MII/PHY clock и DT, сначала RAM или отдельная SD без записи NAND. Готовый BSP и успешная сборка/загрузка для нашей платы пока не подтверждены. Старую NAND Linux 2016.4 не обновлять на месте до испытаний нового образа.

**Исторически следующий этап v0.8.0 (реализован в v0.8.1): Device Tree Inspector** — полный DT, свойства, phandle, clocks/resets/interrupts/GPIO, связи с драйверами; безопасная выгрузка по SSH. Собственный DTB, ядро, драйвер и независимый cold boot ещё открыты.

## Предыдущая контрольная точка 28.12.2026 — KonSol v0.6.0 (BOARD PASS)

MIO / EMIO Inspector: 3 снимка 66/66, 66/66, 58/58; 0/66 после PCAP, 1/58 после Linux (APER_CLK_CTRL, GPIO gate OFF); 114/114 тестов. TFTP/PCAP, DHCP/ping в U-Boot и Linux root подтверждены. Отдельное повторное чтение и IP/AXI GPIO в Linux в этом опыте не зафиксированы. [Протокол](evidence/public/KonSol-MIO-EMIO-2026-12-28/README.md) · [Инструкция](tools/konsol-ebaz-loader/MIO_INSPECTOR_RU.md) · [Видео](https://youtu.be/S4StRxHhmmc).

## Предыдущая контрольная точка 27.12.2026 — KonSol v0.5.0 (BOARD PASS)

Clock Inspector v0.4.1: 4×44, переходы 1/44, 0/44, 12/44. Reset Inspector v0.5.0: 7×20, все 6 сравнений 0/20; 103/103 offline tests. PCAP преобразует исходный DDR-буфер (F43B51FE → B866785D, модель совпадает), повторная загрузка обязательна. Linux с текущей PL, DHCP и ICMP проверены; визуальное подтверждение LED не входит в этот журнал. [Проверяемый протокол](evidence/public/KonSol-Inspectors-2026-12-27/README.md) · [KonSol](tools/konsol-ebaz-loader/README_RU.md) · [Видео](https://youtu.be/QgwNsqObRXw).

Исторически следующий этап v0.7.0 (реализован в v0.7.3): AXI / Address Map Inspector; сопоставить адреса PS/PL, Vivado и Device Tree. Только безопасные документированные чтения, не слепое MMIO-сканирование. Сохранять воспроизводимые снимки, источники и тесты. Собственный Linux/DTB, драйверы, независимый cold boot и RTC остаются открыты.


**Восстановлена 11.12.2026 из ранее сохранённых журналов.** Это навигационный индекс прежней программы, а не новый план и не новый аппаратный результат. Исходная контрольная точка: [коммит 716e04a от 09.11.2026](https://github.com/AIDevelopersMonster/EBAZ4205/commit/716e04aba028ea7a4959ca28645093ff8585d21b).

**[Видеолетопись проекта / Video index](VIDEO_INDEX.md)** — хронология опубликованных видеоматериалов с прямыми ссылками и привязкой к техническим документам. При новых публикациях обновлять этот индекс; видео не заменяют журналы испытаний.

## Актуальная контрольная точка 23.12.2026 — EBAZ-28.3F аудит `U-Boot 2015.07` + SSH/SCP (`MobaXterm`) под `ETH125` PASS

Выполнен полный read-only аудит `U-Boot 2015.07` (`bdinfo`, `coninfo`, `printenv`, `nand info/bad`, `mmc info`, `help`) и сверка карты разделов `mtd0–mtd8` (`128 MiB`, 5 bad blocks строго в `mtd8 nand-reserve`). Настроен повседневный вход по SSH (`MobaXterm v26.4`, существующий ключ `ecdsa-sha2-nistp256`, `Dropbear v2016.72` с `-s`): `Direct SSH` и `SSH-browser` работают, чтение и запись файлов подтверждены оператором (`md5sum` отдельно не фиксировался), `devmem 0x41200000 32` из SSH возвращает `0x00000003`. Статистика `ethtool -S` / `/proc/net/dev` / `softnet_stat` / `ptype` подтвердила 0 аппаратных ошибок MAC и `softnet dropped=0`. [Аппаратный протокол](evidence/public/EBAZ-28.3F_UBOOT_AUDIT_SSH_ETH125_2026-12-23.md) · [Справочник](docs/EBAZ-28.3F_UBOOT_AUDIT_SSH_RU.md).

Следующие шаги: C-утилита `AXI GPIO` (`mmap`) с загрузкой через SSH/SCP, чистый Device Tree и минимальный Linux (Buildroot либо PetaLinux 2026; EDF — отдельный кандидат) с обкаткой по TFTP в RAM, [AXI GPIO — набортные LED / внешние устройства](docs/AXI_GPIO/LED/README.md), доводка MII timing (`ETH125`) и собственный `BOOT.BIN` на microSD, разбор предупреждений штатного DTB (`macb 25 MHz`, `rtc-pcf8563`, `42c00000.serial`).

## Предыдущая контрольная точка 23.12.2026 — EBAZ-28.3E KonSol v0.3.0 TFTP + VT100 `resize` PASS

`KonSol EBAZ Loader v0.3.0` (GUI) аппаратно подтверждён на стенде: встроенный read-only TFTP-сервер (`ebaz_tftp.py`, `blksize=1468`) передаёт `ebaz28_eth125_mii_TEST.bit` (`2 083 878` B, CRC32 `F43B51FE`) за ~5,5 с (`367.2 KiB/s`, `~33×` быстрее UART 115200), проверяет `PCFG_DONE=1` до сетевых команд и ставит `serverip` строго после `dhcp`. Полный цикл `TFTP → CRC32 → PCAP (0x50021004) → NAND Linux boot` без `nandboot`, чистый вход `root` без мусора VT100 `resize` (`0` байт `ESC`), `ping -c 3 8.8.8.8` (3/3, `42.020–42.294 ms`) и все состояния `AXI GPIO 0x41200000` (`LED6`: `1`, `2`, `3`, `0`, `3`) подтверждены. 62/62 offline тестов пройдены. [Аппаратный протокол](evidence/public/EBAZ-28.3E_KONSOL_V030_TFTP_RESIZE_2026-12-23.md) · [Лаборатория воспроизведения](docs/EBAZ-28.3E_KONSOL_TFTP_RESIZE_RU.md) · [KonSol v0.3.0](tools/konsol-ebaz-loader/README_RU.md) · [Видео](https://youtu.be/bm7uBsmYzo0).

Следующие шаги: работа через SSH (`MobaXterm`), изучение и очистка U-Boot, [AXI GPIO — набортные LED, C, Device Tree/драйвер](docs/AXI_GPIO/LED/README.md), [внешние устройства](docs/AXI_GPIO/EXTERNAL/README.md), разбор предупреждений штатного DTB/rootfs (`macb 25 MHz`, `rtc-pcf8563`, `42c00000.serial`) и независимый cold boot.

## Историческая контрольная точка 23.12.2026 — EBAZ-28.3D KonSol v0.2.4 Auto Deploy (`.bit → PCAP → NAND Linux`) PASS

`KonSol EBAZ Loader v0.2.4` (GUI) аппаратно подтверждён на стенде: автоматический перехват `autoboot` (`d`) → передача `.bit` (`ebaz28_eth125_mii_TEST.bit`, 2 083 878 B, CRC32 `F43B51FE`) в DDR → проверка CRC32 → PCAP (`exit 0`, `PCFG_DONE=1`) → автоматический запуск штатной Linux из NAND без `nandboot` (`run nandroot`, `nand read` ядра/DTB, `bootm`) до `zedboard-zynq7 login:` без ручных команд U-Boot. Под загруженной Linux подтверждены `ping -c 3 8.8.8.8` (3/3, 0% потерь) и управление `LED6` через `AXI GPIO 0x41200000` (`0x00000003`, запись `0` и `3`, наблюдение оператора). 42/42 offline модульных теста пройдены. [Аппаратный протокол](evidence/public/EBAZ-28.3D_KONSOL_V024_AUTO_LINUX_2026-12-23.md) · [Лаборатория воспроизведения](docs/EBAZ-28.3D_KONSOL_AUTO_LINUX_BOOT_RU.md) · [KonSol v0.2.4](tools/konsol-ebaz-loader/README_RU.md).

Следующие шаги: загрузка `.bit` по **TFTP** в KonSol (ускорение с минут до секунд) и фильтрация/ответ на VT100 `resize`; [AXI GPIO — набортные LED, C, Device Tree/драйвер](docs/AXI_GPIO/LED/README.md), [внешние устройства](docs/AXI_GPIO/EXTERNAL/README.md); проверка SSH, разбор предупреждения MACB о 25 MHz, собственный DT/ядро и независимый cold boot.

## Историческая контрольная точка 20.12.2026 — EBAZ-28.3C ETH125 + Linux + AXI GPIO PASS

Собственная PL `ebaz28_eth125_mii_TEST.bit`, CRC32 F43B51FE, UART/DDR/PCAP PASS; MII/DHCP и внешний ICMP в U-Boot PASS; штатная Linux запущена вручную без загрузки заводского BIT в U-Boot. Linux Ethernet 100/Full, ping 8.8.8.8 15/15, AXI GPIO LED6 через devmem — PASS (чтение + наблюдение оператора). [Аппаратный протокол](evidence/public/EBAZ-28.3C_ETH125_LINUX_AXI_GPIO_2026-12-20.md).

Следующие шаги: [AXI GPIO — набортные LED, C, Device Tree/драйвер](docs/AXI_GPIO/LED/README.md), [внешние устройства](docs/AXI_GPIO/EXTERNAL/README.md); развитие KonSol, проверка TFTP/SSH, собственный DT/ядро. Предупреждение MACB о 25 MHz, полная совместимость DT, timing/electrical sign-off и независимый cold boot открыты.

## Историческая контрольная точка 19.12.2026 — EBAZ-28.2R FACTORY_125 PASS

**ROUTE / STA / BITSTREAM / UART → DDR → PCAP → AXI GPIO / LED 4/4 PASS.** WNS +1.335 ns, WHS +0.050 ns, WPWS +3.020 ns, 1043/1043 nets, DRC 0; BIT SHA-256 `6CE0E275079967B5DADFB3347B4030690313A7098278B24687A085C02AAC9033`, CRC32 `C17D3A1C`, 2083878 B. Runtime PS clock settings matched model 125/41.667 MHz before/after (not measured), PCAP exit 0, DONE=1, GPIO responded. One board/one session; old 50/25 MHz BIT timing status unchanged. No NAND/SLCR writes in reported session. [Отчёт](docs/EBAZ-28.2R_FACTORY125_UART_PCAP_AXI_GPIO_RU.md) · [Выдержки](evidence/public/EBAZ-28.2R_FACTORY125_2026-12-19.md).

**Следующий этап EBAZ-28.3 — Ethernet собственной PL:** сохранить действующий GPIO BIT, холодно вернуть штатную PL и подтвердить baseline Linux/GEM0/IP101G, затем отдельная копия FACTORY_125 и GEM0 EMIO/MII/MDIO. Проверить источник 25 MHz PHY (FCLK3 = 41.667 MHz, нельзя подключить напрямую), электрические условия, timing и отдельный test DTB/driver contract. Приёмка carrier/ping/SSH. Никаких изменений NAND или hot PCAP. Новый Linux/BSP, BRAM/UARTLite и независимый cold boot ещё PENDING.

## Историческая контрольная точка 18.12.2026

**18.12.2026 — EBAZ-28.2H: UART/DDR/PCAP + AXI GPIO FUNCTIONAL PASS.** Передан точный BIT от 13.12.2026 (2 083 878 B, SHA-256 `D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2`, CRC32 `A37BD434`); `fpga loadb` exit 0, DONE=1, подтверждены все четыре состояния LED из U-Boot. Без JTAG/Ethernet/SD и записи NAND. Один экземпляр, штатный FSBL/U-Boot; полноценный NAND-independent boot, новый Linux/DTB и timing sign-off этого BIT на штатных частотах не подтверждены. Ветка EBAZ-28.2R не заменена. [Воспроизводимый протокол](docs/EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md) · [Аппаратные выдержки](evidence/public/EBAZ-28.2H_UART_DDR_PCAP_2026-12-18.md). Ранее записанные этапы и ограничения остаются историческими; не повторять synth/route/bitgen данного кандидата для повторения опыта.

## Назначение

Полноценная управляемая Linux-платформа EBAZ4205 без ненужной майнинговой логики и программ. Исторический порядок работ ниже сохранён; полезные штатные аппаратные интерфейсы возвращаются поэтапно. Уточнения владельца 11.12.2026 о полноте BSP (кнопки, вентиляторы, GPIO, драйверы и прочие возможности платы) отдельно зафиксированы в [требованиях BSP](docs/EBAZ4205_BSP_REQUIREMENTS_RU.md). Их нельзя считать пройденными испытаниями или датировать ноябрём.

**Источники прежней программы:** [EBAZ-25, редакция до 11.12.2026](https://github.com/AIDevelopersMonster/EBAZ4205/blob/716e04aba028ea7a4959ca28645093ff8585d21b/docs/EBAZ-25_COMPATIBLE_PL_RECONSTRUCTION_RU.md); [EBAZ-28, исходная ноябрьская редакция](https://github.com/AIDevelopersMonster/EBAZ4205/blob/716e04aba028ea7a4959ca28645093ff8585d21b/docs/EBAZ-28_SAFE_BOOT_AND_DRIVER_STUBS_RU.md). Подробности результатов — [матрица верификации](docs/VERIFICATION_MATRIX_RU.md), [оглавление](docs/README.md).

## Две линии программы: «нулёвка» и развитие BSP

**Восстановлено 11.12.2026 из прежних протоколов; не новый перечень разработок.** Владелец уточнил, что необходимо иметь дорожную карту приведения **каждой аналогичной бывшей в употреблении EBAZ4205** к нулевому состоянию, а не только журнал экспериментов с одним экземпляром.

### А. «Нулёвка»: воспроизводимая подготовка платы

Первоисточники — [EBAZ-14 (автономная Linux)](docs/EBAZ-14_AUTONOMOUS_LINUX_BOOT_RU.md), [EBAZ-15 (передача покупателю, исходная редакция)](https://github.com/AIDevelopersMonster/EBAZ4205/blob/716e04aba028ea7a4959ca28645093ff8585d21b/docs/EBAZ-15_CLIENT_HANDOFF_RU.md), [EBAZ-19 (чистая JFFS2 и recovery)](docs/EBAZ-19_CLEAN_JFFS2_REBUILD_RU.md). Порядок ниже — навигация по прежней процедуре; не готовый автоматический прошивальщик и не разрешение на разрушительные операции.

| № | Операция на очередном экземпляре | Статус |
|---|---|---|
| A1 | Установить ревизию, входной UART, загрузку, NAND/MTD и состояние ECC/JFFS2. Сохранить исходные индивидуальные данные и проверенный резервный образ. | Проверено на опытном экземпляре, отдельная плата ещё не подтверждена |
| A2 | Обеспечить вход в Linux/U-Boot; остановить майнер; исключить автозапуск, ненужные службы и майнинговые файлы по EBAZ-14 и прежнему аудиту. | Опытный экземпляр очищен |
| A3 | Сохранить системные конфигурации, сетевые параметры и необходимые драйверы. Не удалять оставшиеся /opt/configure/devconfig(.bak), /opt/system/{eth0_ip.conf,eth0_mac.conf,resolv.conf,sys_pn.conf} вслепую. Проверить конкретную ревизию. | Решение согласовано в ноябре |
| A4 | При повреждённой/непригодной JFFS2 применять проверенную EBAZ-19 процедуру резервирования, RAM rescue и пересборки. Не стирать всю NAND или менять рабочий bootchain по умолчанию. | Recovery и чистая JFFS2 испытаны на опытной плате; перенос на другой экземпляр не доказан |
| A5 | Проверить холодный старт, PS UART, Ethernet/DHCP/SSH, SD, кнопки, отсутствие майнера, ошибки NAND. Сохранить журнал и паспорт экземпляра. | Отдельные тесты PASS на опытной плате |
| A6 | Подготовить эталонный пакет без сервисных/покупательских секретов; индивидуализировать MAC/сетевые параметры при необходимости, hostname, SSH host keys и первый вход; удалить сервисный доступ после проверки нового. | EBAZ-15: предусмотрено, повторяемый комплект и сценарий первого входа не аттестованы |
| A7 | Повторить процедуру на второй аналогичной плате с проверкой ревизии и резервированием; измерить время, подтвердить воспроизводимость и принять SHIP/REWORK/REJECT. | PENDING |

Историческая контрольная точка очистки: 07–08.11.2026 — /opt/work0 и /opt/work1 пусты, майнинговых процессов и найденных автозапусков нет, остаются конфигурационные файлы; JFFS2 64 MiB, занято 20,3 MiB. Согласовано больше не удалять оставшиеся системные конфигурации. Контрольный образ EBAZ-17 сохранялся вне публичного GitHub (сведения из прежнего диалога, местонахождение/целостность экземпляра файла сейчас не перепроверены). **Программная нулёвка опытной платы практически готова.** Массовая подготовка/переносимость на вторую плату — отдельный непроверенный рубеж.

### Б. Полноценная собственная аппаратная платформа

EBAZ-24–28 относятся к сохранению/возвращению полезных механизмов PL, а не к повторной очистке Linux. Полноценная независимая от майнинговой PL нулёвка пока не получена. Сохранять историческую последовательность EBAZ-28.1–28.4 ниже. Уточнение владельца 11.12.2026: J3/J5 — универсальные программируемые PWM и импульсные входы; GPIO, кнопки, LEDs, счётчики и IRQ — интерфейсы, не обязательные прикладные сценарии. Не требовать подключения вентилятора, регулирования температуры или специализированной пользовательской программы для приёмки самого интерфейса. Электрические ограничения и безопасное состояние при reset/потере clock проверять.

**Различать два статуса:** `ZERO_LEGACY_PROTOTYPE` — работающая очищенная legacy-система на опытной плате с заводской PL; `ZERO_REPRODUCIBLE` и `BSP_COMPLETE` — ещё не подтверждены. Не объявлять весь проект незавершённым только из-за работы над новым PL; не выдавать очищенный экземпляр за готовую универсальную серийную прошивку.

## Историческая последовательность и статус

| Этап | Результат / ограничение |
|---|---|
| [EBAZ-03](docs/EBAZ-03_UART_LINUX_SHELL_RU.md)–[14](docs/EBAZ-14_AUTONOMOUS_LINUX_BOOT_RU.md) | UART/U-Boot; автономная NAND Linux, DHCP, SSH, отключён майнер — подтверждено |
| [EBAZ-15](docs/EBAZ-15_CLIENT_HANDOFF_RU.md), [16](docs/EBAZ-16_JFFS2_CRC_AUDIT_RU.md), [19](docs/EBAZ-19_CLEAN_JFFS2_REBUILD_RU.md) | Резервные копии, восстановление и чистая JFFS2; cold NAND boot и RAM rescue — подтверждено |
| [EBAZ-20](docs/EBAZ-20_SYSTEM_INVENTORY_RU.md), [boot/CPU audit](docs/EBAZ-20_BOOT_INIT_CPU_AUDIT_RU.md) | ARM toolchain, чтение 128 B BRAM, работа SNTP с автозапуском — подтверждено на прежней PL |
| [EBAZ-21](docs/EBAZ-21_BOARD_PINOUT_AND_FACTORY_FPGA_RU.md)–[23](docs/EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md) | Карта аппаратуры, SD и кнопки SW2/MIO20, SW3/MIO32 — физически проверены; FAN, DATA и другие сигналы частично по схемам |
| [EBAZ-24](docs/EBAZ-24_FPGA_ETHERNET_SAFE_BRINGUP_RU.md) | Сборка экспериментальной LED PL; опыт показал риск повторного PCAP; [журнал зависания](rtl/ebaz24-led-blink/docs/PCAP_REPEAT_HANG_2026-11-08_RU.md). Не считать полноценной собственной PL |
| [EBAZ-25](docs/EBAZ-25_COMPATIBLE_PL_RECONSTRUCTION_RU.md) | План собственной совместимой PL с Ethernet, BRAM, UARTLite; исходные проекты исследованы |
| [EBAZ-26](docs/EBAZ-26_FACTORY_BITSTREAM_FORENSICS_RU.md)–[27](docs/EBAZ-27_FACTORY_PL_RESOURCE_MAPPING_RU.md) | Извлечение bitstream, FASM, ресурсы и ограниченные физические маршруты; не восстановлен полный netlist, не доказана свободная область |
| EBAZ-28.0/28.1A–E — историческая точка остановки 09.11.2026 | Инвентаризация реального ядра/DT/GPIO; локальные 15/15 статических проверок AXI GPIO; offline mock MMIO PASS. Vivado новой PL, DTB и совместная аппаратная загрузка PENDING |
| **EBAZ-28.2 — историческая контрольная точка 13.12.2026** | **BD + SYNTH + ROUTE + POST-ROUTE REPORT REVIEW PASS 13.12.2026** в Vivado 2025.2.1, STA по заданным ограничениям выполнен, два LED TIMING-18 документированы. Локальный offline bitstream candidate сформирован (13.12.2026 18:47:03). Следующий шаг — pre-hardware gate, только чтение на плате и проверка отдельного DTB/совместимости. Загрузка не разрешена. [Журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md) |
| **EBAZ-28.2H — 18.12.2026** | **UART/Kermit → DDR → PCAP → AXI GPIO, LED 4/4 PASS** — [протокол](docs/EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md); временное наблюдение на одном экземпляре, отдельный 125 MHz timing sign-off/новая Linux ещё PENDING |
| **EBAZ-28.2R — 19.12.2026** | **FACTORY_125 STA + PCAP + LED 4/4 PASS** — [отчёт](docs/EBAZ-28.2R_FACTORY125_UART_PCAP_AXI_GPIO_RU.md); частоты расчётные, новая Linux/BSP PENDING |
| EBAZ-28.3 | GEM0/EMIO/MII/MDIO/IP101G, проверка 25 MHz PHY, DHCP/SSH; затем BRAM и UARTLite |
| EBAZ-28.4 | Универсальные PWM и импульсные входы J3/J5, LED/GPIO и дополнительные блоки; без навязывания прикладных сценариев |

## Контрольная точка 09.11.2026: EBAZ-28.1E

* Linux 4.6.0-xilinx, GCC 5.2.0, `CONFIG_GPIO_ZYNQ=y`, `CONFIG_GPIO_XILINX=n`, `CONFIG_MODVERSIONS=y`. Точное исходное дерево/Module.symvers для vendor-модуля не установлены.
* Стандартный AXI GPIO v2.0, два вывода LED W14/W13, proposed base 0x41200000. Без автономной мигалки. На старой PL этот адрес не использовать.
* Локальные комплекты `EBAZ28_AXI_GPIO_first_boot.zip` и `EBAZ28_AXI_GPIO_MMIO_offline_stage.zip` отмечены в историческом документе; **исходники архивов в публичном GitHub не подтверждены**. Локальный static PASS и native mock PASS не являются Vivado или аппаратным PASS.
* Прежние два трека: FPGA — совместимая PS7+AXI GPIO и безопасный холодный boot с отдельным DTB; KERNEL — воспроизведение vendor build или отдельное тестовое ядро.
* Прежний ближайший инженерный рубеж: собрать и проверить новую PL в Vivado (PS7/DDR/MIO baseline, clocks, reset, synth/route/DRC/STA), подготовить отдельный DTB и безопасную загрузку без записи NAND. Точное состояние PS7 проекта и артефактов требуется подтвердить, а не предполагать их готовыми.
* Установленный Vivado 2025.2.1, путь подтверждён владельцем 11.12.2026: `C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat`. Этот факт относится к декабрьскому восстановлению рабочего окружения.
* **Новая отдельная полная Linux+BSP не собрана и не испытана.** Предложенный 11.12.2026 пересмотр очередности BSP/PL в текущем EBAZ-28 не заменяет исходный ноябрьский порядок автоматически.

## Правила продолжения

Сначала читать этот файл, исторический документ EBAZ-28 и актуальный журнал. После каждого реально выполненного этапа дописывать дату, проверенный результат, источник/commit, ограничения, остаток работ и следующую конкретную операцию. Не начинать повторно завершённые исследования. Не заменять прежний план новыми задачами без явной фиксации изменения.

Рабочую NAND не менять и не делать hot PCAP из живой Linux до отдельно согласованного проверенного recovery. Сохранять физический PS UART, проверять охлаждение перед заменой PL, учитывать потерю Ethernet. Не публиковать заводские дампы, bitstreams и закрытые ключи.

**Текущий статус:** программная нулёвка опытной платы практически готова; EBAZ-15 (воспроизводимый пакет/приёмка второго экземпляра) — PENDING; EBAZ-28.2 — BD ONLY + SYNTH ONLY PASS; SYNTH REPORT REVIEW PASS; ROUTE ONLY PASS; POST-ROUTE REVIEW PASS FOR OFFLINE CANDIDATE; BITSTREAM CANDIDATE PASS; HARDWARE PREFLIGHT/APPROVAL/TEST PENDING. Полноценный независимый BSP — PENDING.

## Где хранится прежняя документация

* [Репозиторий EBAZ4205](https://github.com/AIDevelopersMonster/EBAZ4205) — технические журналы, исходники, карты и история Git.

## Контрольная точка 12.12.2026 — EBAZ-28.2 BD ONLY PASS

По сообщению владельца: `EBAZ28_BD_ONLY_COMPLETE (NO SYNTHESIS/ROUTE/BITSTREAM/DEVICE PROGRAMMING)`, `VIVADO EXIT CODE: 0`, время окончания 14:06:18 по часам Windows. Успешный проект `C:\E28\GP0_20261212_140442_276`; сохранить без изменений. Подробный исходный журнал остаётся на хосте. Следующая операция: `Start-Synthesis.ps1 -Source C:\E28\GP0_20261212_140442_276` (новая копия, только synth_1). Не повторять интеграцию GPIO и очистку NAND Linux. Системная PL и независимый BSP ещё не готовы.

## Контрольная точка 12.12.2026 — EBAZ-28.2 SYNTH ONLY PASS

Реальный журнал владельца: `EBAZ28_SYNTH_RUN_STATUS 100% {synth_design Complete!}`, `EBAZ28_SYNTH_ONLY_COMPLETE (NO IMPLEMENTATION/BITSTREAM/DEVICE PROGRAMMING)`, `VIVADO EXIT CODE: 0`; завершение 18:25:36 по часам Windows. Исходная успешная BD-копия сохранена. Рабочий синтезированный проект `C:\E28\SY_20261212_181940_411`; контрольная точка `reports/ebaz28_synth_private.dcp`. Код сценария — коммит 8b91268. Ноль ошибок и критических предупреждений верхнеуровневого синтеза, 25 предупреждений в итоговой сводке процесса synth_design. W14/W13, LVCMOS33 подтверждены как свойства netlist, не как измерение платы. Следующая операция: получить и проверить `synth_utilization.rpt`, `synth_clocks.rpt`, `synth_io.rpt`, `synth_timing_summary.rpt`, `synth_check_timing.rpt`; затем отдельно подготовить route-only копию без bitstream. Не повторять синтез без основания; не программировать PL/NAND. Подробнее — [актуальный журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

## Контрольная точка 12.12.2026 — EBAZ-28.2 SYNTH REPORT REVIEW

Пять отчётов проверены и закреплены SHA-256. 568 LUT (3.23%), 672 FF (1.91%), BRAM/DSP 0; 50 MHz AXI; предварительный WNS +14.095 ns, WHS +0.045 ns, WPWS +9.020 ns. 20 ENET0 constant-clock endpoints и два LED no_output_delay остаются открытыми замечаниями; не маскировать. Разрешён только offline route-only из копии DCP. Следующая операция: Start-Implementation.ps1 -Source C:\E28\SY_20261212_181940_411. Ethernet новой PL — EBAZ-28.3. Физическое программирование и полный BSP PENDING. [Журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

Видео контрольной точки SYNTH REPORT REVIEW: [EBAZ-28.2 — синтез успешно завершён!](https://youtu.be/5oZD_J23I3o).

## Контрольная точка 13.12.2026 — EBAZ-28.2 ROUTE ONLY PRELIMINARY PASS

Реальный вывод Vivado 2025.2.1, завершение 18:35:03 по часам Windows. `EBAZ28_ROUTE_FLAGS 1 1 0`, `EBAZ28_ROUTE_BLOCKING_DRC_COUNT 0`, `EBAZ28_ROUTE_WORST_SLACK setup 12.385`, `EBAZ28_ROUTE_WORST_SLACK hold 0.050`, `EBAZ28_ROUTE_ONLY_COMPLETE`, exit 0. Каталог `C:\E28\RT_20261213_183307_461\reports`; сохранить `ebaz28_routed_candidate.dcp` и `ebaz28_placed_private.dcp`. Следующая операция — анализ всех десяти `.rpt`, не повторный route. Полный timing signoff, совместимость PS7/DDR/MIO и I/O с платой, безопасное восстановление, DTB, bitstream и физическое испытание остаются открыты. Ethernet собственной PL — EBAZ-28.3. NAND и текущую Linux не изменять. [Журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

## Контрольная точка 13.12.2026 — EBAZ-28.2 POST-ROUTE REPORT REVIEW

Проверены все десять отчётов. 426 LUT (2.42%), 543 FF (1.54%), 183 slices (4.16%), 1042/1042 routable nets, DRC 0; WNS +12.385, WHS +0.050, WPWS +9.020 ns; 0 unconstrained internal endpoints, только 2 LED TIMING-18. Следующий шаг — `Start-Bitstream-Candidate.ps1 -Source C:\E28\RT_20261213_183307_461 -OfflineCandidateOnly`. Это отделённый локальный артефакт без допуска к загрузке. Перед загрузкой/выпуском по-прежнему обязательны физические LED/Bank 34, PS7/DDR/MIO, отдельный DTB и cold recovery. Ethernet новой PL — EBAZ-28.3. [Журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

## Контрольная точка 13.12.2026 — EBAZ-28.2 BITSTREAM CANDIDATE PASS

Реальный Vivado: EBAZ28_BIT_REPORT_GUARD_PASS, EBAZ28_BIT_INPUT_GATE_PASS, Bitgen Completed Successfully, EBAZ28_BITSTREAM_CANDIDATE_COMPLETE, exit 0. `C:\E28\BT_20261213_184556_475\reports\ebaz28_gpio_OFFLINE_ONLY.bit`, 2083878 bytes, SHA-256 `D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2` (сообщён локальным launcher; сам файл не передан). HARDWARE APPROVAL: NO. Следующая операция — pre-hardware gate: свежая read-only проверка физического UART/U-Boot и boot recovery, сверка ревизии/LED/Bank34 VCCO, безопасного охлаждения, PS7/DDR/MIO и отдельного тестового DTB. Не повторять синтез/route/bitgen без причины; не программировать PL/NAND до отдельного допуска. [Журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

## Контрольная точка 13.12.2026 — штатная загрузка и PS UART подтверждены

Владелец передал свежий bootlog (SHA-256 присланного текста e959c94c7b77e304df6311cb3341cc66577d99616cd30dc1e1d558ceb2351322). U-Boot 2015.07, factory PL top_ctrl 2016.4 (17.10.2017), DDR 256 MiB, 2 CPU, NAND 128 MiB, Linux 4.6.0-xilinx, root mtd6 JFFS2, UART root login — подтверждены. Autoboot не остановлен; U-Boot diagnostic preflight ещё не выполнен. Обнаружены JFFS2 wrong data CRC и FAT dirty warning; eth0 не получил DHCP lease. Сначала read-only состояние накопителей, затем штатный reboot и остановка autoboot клавишей d. Не выполнять fsck на смонтированных ФС, не записывать образы NAND/PL. HARDWARE APPROVAL: NO. [Журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

## Контрольная точка 13.12.2026 — EBAZ-28.2H U-BOOT INTERACTIVE PREFLIGHT PASS

Фактический вывод владельца из zynq-uboot>: autoboot перехвачен клавишей d; U-Boot 2015.07, DDR 256 MiB, ARM 666 MHz, DDR 533 MHz (bdinfo). Подтверждены наличие fpga loadb, mmc, fatload, tftpboot, bootm, fdt. Наличие команды не означает успешного чтения SD или загрузки нового .bit. Штатный nandboot использует fpga loadb 0 0x100000 0x300000; bootargs ещё не задан до выполнения nandroot. Следующий шаг — read-only MMC/FAT preflight и чтение штатного DTB из NAND в RAM для инвентаризации, без fdt set и без программирования. HARDWARE APPROVAL: NO. [Журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

## Контрольная точка 13.12.2026 — SD/FAT, DTB и приоритет рабочего транспорта

**Фактические результаты EBAZ-28.2H (13.12.2026):** fpga info 0: Zynq PL 7z010, device size 2083740 bytes; mmc0 SC16G 14.8 GiB, 4-bit, Tran Speed 50000000 (не замер пропускной способности), DOS partition 1 type 0x0c; fatls mmc 0:1 показал ebaz4205/. Чтение каталога FAT подтверждено; fatload конкретного .bit ещё PENDING. Команда crc32 доступна. NAND read 0x02000000 0x00800000 0x00020000: 131072 bytes read OK; DTB magic 0xd00dfeed, totalsize 0x2b91 (11153), version 17. /amba_pl содержит axi_bram_ctrl@40000000 (0x2000 bytes) и serial@42c00000 (0x10000 bytes); оба родительских bus имеют address/size cells 1/1. alias ethernet0=/amba/ethernet@e000b000; serial0=/amba/serial@e0001000 (PS UART), serial2=/amba_pl/serial@42c00000. Есть также /amba/ethernet@e000c000, status не проверен. Новый GPIO в заводском DTB отсутствует. Проверка полного DTB и реальных PS clocks, совместимости PS7/GP0, электрических параметров и охлаждения остаётся открытой. Никакой новой PL не загружено.

**Постоянное правило рабочего процесса (указание владельца, 13.12.2026):** если штатная Linux и Ethernet доступны, основной способ переноса лабораторных файлов с ПК — сетевой сеанс с файловым менеджером MobaXterm. Это быстрее и удобнее для владельца, чем выключать плату, извлекать microSD и пользоваться картридером. Не предлагать физическое извлечение SD как стандартный шаг. Если файл нужен U-Boot, его можно заранее перенести сетевым файловым менеджером на смонтированную microSD в работающей Linux, проверить целостность, выполнить sync/штатный reboot и перехватить autoboot клавишей d. Путь карты по предыдущему испытанию — /run/media/mmcblk0p1; перед копированием подтвердить mount, не писать в одноимённый каталог на NAND при отсутствии mount. Сохранить существующие данные, не форматировать карту и не менять постоянную загрузочную цепочку. SD/FAT в U-Boot — автономный транспорт для экспериментов, когда Linux/SSH или Ethernet новой PL недоступны; PS UART — консоль управления и восстановления. TFTP — альтернативный RAM-транспорт, не замена файловому менеджеру для обычной работы. Наличие сетевого файлового менеджера сообщено владельцем; свежий DHCP/SSH сеанс в декабрьском логе не подтверждён. Не считать сеть гарантированной после замены PL: EBAZ-28.3 остаётся необходимым этапом восстановления Ethernet.

**Следующая контрольная точка:** в текущем U-Boot закончить инвентаризацию DTB/PS, затем вернуться к штатной Linux, проверить доступность Ethernet и файлового менеджера. При доступной сети скопировать проверенный ebaz28_gpio_OFFLINE_ONLY.bit в новый каталог ebaz4205/ebaz28 на смонтированной SD (не BOOT.BIN); сравнить SHA-256 исходника/копии, вычислить CRC32 на ПК. Ожидаемые размер 2083878 bytes (0x1FCC26), SHA-256 D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2. После штатного reboot и перехвата d проверить fatload в RAM по 0x00100000 и точный filesize, CRC32. Если сеть недоступна, использовать отдельную исправную FAT32-карту или проверенный альтернативный транспорт; не выполнять автоматический ремонт исходной карты. Пока только staging в RAM, не fpga loadb, не hot PCAP, не NAND write/saveenv. HARDWARE APPROVAL: NO.

### 13.12.2026 — PS CLOCK MISMATCH / HARDWARE HOLD

Read-only SLCR и DT: IO PLL 999999000 Hz при штатном PLL mode, FCLK0 /8 = 124999875 Hz, FCLK3 /24 = 41666625 Hz. Candidate STA 50/25 MHz не подтверждает работу при этих частотах. Остановить загрузку новой PL, сохранить DCP/.bit. Разработать контролируемое временное согласование только делителей FCLK (PLL/DDR/NAND не менять), проверить реальный gate, reset/shifters, GP0 и Linux clocks. Следующая операция: md.l 0xf800025c 1, md.l 0xf8000174 3, md.l 0xf80001a4 3; затем штатный boot и Ethernet-first staging. Электрический gate и отдельный DTB обязательны. HARDWARE APPROVAL: NO. [Журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### EBAZ-28.2R — пересмотр clock strategy, 13.12.2026

Согласовано с владельцем: адаптируем модель PL к существующей PS, не меняем PLL/SLCR/NAND. Ранее предложенная запись FCLK divisors отменена. Pinned reference IO PLL 1400 MHz FDIV42, физический SLCR ~1000 MHz FDIV30. Целевые FCLK0 125 MHz и FCLK3 41.667 MHz. Сохранить прежние GP0/SY/RT/BT, не использовать old .bit на плате. Следующий шаг — `Start-FactoryClock-Trial.ps1 -Source "C:\E28\GP0_20261212_140442_276"` в отдельный FC_ каталог, только offline requested-clock trial + full property delta review. Не использовать старые hardcoded route/bitgen guards для новой версии. Реальный Vivado run PENDING, HARDWARE APPROVAL NO. [Журнал](docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### 14.12.2026 — FC trial 1: baseline numeric-format false STOP, fix prepared

Фактический результат FC_20261214_040818_161: Vivado открыл копию XPR/BD, прочитал PS7 + AXI GPIO + interconnect/protocol converter + reset и остановился на строковом сравнении FCLK0/3 (5e+07 и 2.5e+07 против 50000000/25000000). Запрос новых частот не исполнялся. Это ошибка нашего guard, не отказ clock solver. Архив EBAZ28_FactoryClock_Reports.zip: 28883 bytes, SHA-256 e8798c1214261885c0b552a2b6f0686f1a5569809abb541be347599981ad27e7; ZIP CRC OK. factory_clock_before.tcllist: 878 строк, 32597 bytes, байт-в-байт совпадает с source_evidence/ps7_after.tcllist, SHA-256 61eabe8996aba9e4f54fc513b3407147190144d22324034b221fd4e13cc7c6b9. Подтверждены исходные IO PLL FDIV42, 1400 MHz, FCLK0 7*4, FCLK3 8*7. Исправлен числовой guard baseline и общий AXI clock guard: эквивалентные десятичные/экспоненциальные форматы принимаются, положительные целые Hz сравниваются точно, неверные значения/реальное расхождение — STOP. Добавлены mock regression tests; старый reference guard также использует ту же нормализацию. Проверка чистой функции в Tcl 8.6.16: 20/20 (8 допустимых и 12 недопустимых значений). Vivado новой редакции ещё не выполнялся. Повторить Start-FactoryClock-Trial.ps1 из исходного GP0_20261212_140442_276 в НОВЫЙ FC_ каталог; не использовать остановленный FC_ как исходник. Прислать весь reports при любом исходе. Без изменения платы, синтеза и bitgen. HARDWARE APPROVAL: NO.

### 14.12.2026 — EBAZ-28.2R CLOCK TRIAL REVIEW READY

Фактический Vivado exit 0, FC_20261214_045703_208. FCLK0 125000000 Hz, FCLK3 41666668 Hz, IO PLL FDIV30, 17 CONFIG deltas; shared AXI clock/reset metadata PASS, исходные XPR/BD hashes unchanged по launcher. FCLK3 6*4 vs factory 24*1 — совпадает произведение, не точная конфигурация. Сохранить FC, получить reports для полного delta review. Не повторять clock trial, не запускать прежние 50/25 MHz bitgen/route scripts, не программировать плату. SYNTHESIS/HARDWARE APPROVAL NO до соответствующих gates. Отдельное исследование NAND-independent boot (JTAG/SD) не меняет порядок EBAZ-28.2R.

[План NAND-independent boot](docs/EBAZ4205_NAND_INDEPENDENT_BOOT_PLAN_RU.md).

## EBAZ-28.2R — full FC evidence review / SYNTHESIS ONLY APPROVAL

14.12.2026. Получен EBAZ28_FactoryClock_PASS.zip (45507 bytes, SHA-256 28b9d1b714bd3e4c9ce9ce46bffb319da3d4963fc3b1840ce5b45341e3b00be6). Независимая проверка Python zipfile.testzip: OK, 14 members. Tcl splitlist: 878 уникальных CONFIG ключей в каждом snapshot, before равен source_evidence/ps7_after. Независимый diff совпал с обоими отчётами строка в строку: 16 after set, 17 after validate; 861 unchanged. Reviewed after_validate SHA-256 ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73. Изменения: ACT_FPGA0/3 freq, CLK0/3_FREQ, FCLK0/3 divisors, FPGA0/3 requested freq, IO PLL FDIV/frequency, GP0 frequency, PCAP/SDIO/SMC/UART dividers. Не обнаружено иных изменений CONFIG; физическая PS7/DDR/MIO equivalence НЕ доказана. FCLK3 6*4 не идентичен 24*1, только частота. Допуск исключительно к offline synthesis, не route/bitgen/hardware.

**Единый корень C:\E28 по решению владельца.** Не создавать FACTORY_125/JTAG_50 как отдельные root dirs, не перемещать старые проекты. Различать направления manifest, префиксами и exact source/clock/hash gates. ZIP отчётов также сохранять в C:\E28, чтобы архивировать весь корень после завершения. Репозиторий C:\GitHub\EBAZ4205 — отдельный checkout скриптов/документов, не рабочие Vivado проекты.

Следующий запуск: `Start-Factory125-Synthesis.ps1 -Source "C:\E28\FC_20261214_045703_208"`. Новый SY125_...; автоматический ZIP SY125_..._Reports.zip рядом в C:\E28 (DCP хранится в reports исходного запуска). Проверяются hash reviewed snapshot, полный CONFIG при reopen/revalidate, FCLK0/3 и shared AXI/reset, отсутствие внешних исходников/каталогов runs кроме reference XDC, копия XPR/BD, принудительная регенерация IP и новый synthesis run. Только после проверки фактического синтеза и отчётов — отдельный новый route/bitstream flow 8/24 ns. Скрипты подготовлены, ещё не запускались в Vivado. HARDWARE APPROVAL NO.

## EBAZ-28.2R — 14.12.2026: FACTORY_125 SYNTHESIS PASS / ROUTE ONLY APPROVAL

Получен архив SY125_20261214_140645_736_Reports.zip; проверен фактический файл Python zipfile.testzip: OK, 17 файлов, 53584 bytes, SHA-256 `9afcac363061f942a7d0ba457517ce53f421a6da0708fdc754c37579265ab3e6`. Паспорт branch=FACTORY_125, source=C:\E28\FC_20261214_045703_208, work=C:\E28\SY125_20261214_140645_736. Reviewed snapshot, reopened и revalidated содержат 878 строк, их SHA-256 одинаков: ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73; diff files пустые. В журнале actual snapshot/AXI/reset/IP regeneration gates PASS, synth_1 100%, 41 Infos/26 Warnings/0 Critical Warnings/0 Errors, открыты четыре IP DCP из SY125, clock 8/24 ns, LED W14/W13 LVCMOS33, записан reports/ebaz28_synth_private.dcp, EBAZ28_FACTORY125_SYNTH_ONLY_COMPLETE, Vivado 14:06:50–14:12:55. Launcher exit code и бинарный DCP не входят в ZIP; завершение подтверждено журналом, не независимым чтением DCP. LUT568 (502 logic, 66 SRL), FF672, BRAM/DSP0. WNS +2.272 ns/TNS0/0 of 1398, WHS +0.045/THS0/0 of 1398, WPWS +3.020/TPWS0/0 of 718. Worst data path 5.487 ns (logic 2.411, estimated route 3.076, 8 levels). Check timing: no_clock0, unconstrained_internal_endpoints20 all ENET0 constant-clock, no_output_delay2 LEDs; остальные категории 0. Не считать synthesis STA финальным. Ethernet пока отсутствует в PL.

**Открытый пункт OOC:** Timing 38-316 для ebaz28_axi_gpio/s_axi_aclk: OOC synthesis period 10 ns, top-level actual 8 ns. AMD UG896 Setting the Target Clock Period (https://docs.amd.com/r/2025.1-English/ug896-vivado-ip/Setting-the-Target-Clock-Period?contentId=MP5jAIpgLqeQijy7F~KDXg) объясняет потенциально отличающиеся результаты оптимизации OOC. Это не само по себе timing failure. Разрешить отдельный route-only опыт с текущим DCP без изменения constraints/waivers; до bitgen проверить routed setup/hold/pulse width, clocks, timing exceptions, unconstrained endpoints, DRC/methodology и обоснованность OOC mismatch. Если финальная STA не пройдёт либо останутся сомнения в корректности clock constraints, исправить OOC target и повторить синтез. Не скрывать предупреждение и не объявлять Ethernet/аппаратный PASS.

Следующий запуск: `Start-Factory125-Implementation.ps1 -Source "C:\E28\SY125_20261214_140645_736"`. Только новый RT125_... в C:\E28; автоматически RT125_..._Reports.zip туда же. Exact report hashes взяты из полученных ZIP bytes, проверяются source manifest/log/10 reports; DCP hash локально при копировании и сохранении исходника, не independently verified from archive. Проверить linked design без blackboxes, part, pins, 8/24 ns before/after route, no new constraints; DRC/methodology reports without waivers, routing flags, setup/hold; финальное review всех отчётов обязательно. По возможности копируются GPIO OOC XDC для диагностики, не модифицируются. Скрипты опубликованы, новый Vivado запуск PENDING. BITSTREAM/HARDWARE APPROVAL NO. Не использовать старые 50/25 MHz flow или их hashes.
