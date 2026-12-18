# EBAZ-28 — восстановление исходников и продолжение, 2026-12-11

Восстановлены комплекты от 09.11.2026 из архива EBAZ4205_SOURCES.zip (SHA-256 e8b302807da83447d8abeda2d24fbc66220c991f78747fac76ae207535f9dc61). Архив сохранён отдельно; заводские бинарные данные, FASM, NAND, ключи и результаты приватного анализа здесь не публикуются.

## Актуальная точка 18.12.2026

**18.12.2026 — EBAZ-28.2H: UART/DDR/PCAP + AXI GPIO FUNCTIONAL PASS.** Передан точный BIT от 13.12.2026 (2 083 878 B, SHA-256 `D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2`, CRC32 `A37BD434`); `fpga loadb` exit 0, DONE=1, подтверждены все четыре состояния LED из U-Boot. Без JTAG/Ethernet/SD и записи NAND. Один экземпляр, штатный FSBL/U-Boot; полноценный NAND-independent boot, новый Linux/DTB и timing sign-off этого BIT на штатных частотах не подтверждены. Ветка EBAZ-28.2R не заменена. [EBAZ-28.2H — UART → DDR → PCAP → AXI GPIO](EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md). Файл и прежние GP0/SY/RT/BT сохранять. Ниже — исторические точки продолжения, не повторять уже завершённые операции.

## Точка остановки

- [Основной протокол EBAZ-28](EBAZ-28_SAFE_BOOT_AND_DRIVER_STUBS_RU.md).
- [AXI GPIO](../hardware/ebaz28-axi-gpio/README_RU.md): стандартный GPIO, два LED, проектный адрес 0x41200000. Не автоматическая мигалка.
- [MMIO](../software/ebaz28-axi-gpio-mmio/README_RU.md): только офлайн-проверка до появления реально собранной PL и соответствующего DTB.
- [Stage 2](README_EBAZ28_STAGE2_RU.md): скрипт добавления GPIO к доверенному существующему PS7 BD. Никакого готового PS7-проекта или битстрима архивы не содержат.

В декабре повторены статические проверки (15 и 24 условия) и native MMIO тест. Vivado 2025.2.1 установлен на рабочей станции Windows, но build_existing_ps7.tcl пока не запускался. Поправлен поиск AMDDesign и путь до каталога репозитория в check_vivado_host.ps1. Сами Tcl, XDC, C и шаблон DT сохранены без функциональных изменений.

## Следующее действие

На компьютере с Vivado клонировать репозиторий. Из корня выполнить:

```powershell
& .\hardware\ebaz28-axi-gpio\check_vivado_host.ps1
& 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat' -version
```

Не начинать сборку без отдельно проверенного PS7 design. Следующая инженерная операция — получить воспроизводимый PS7 baseline для XC7Z010CLG400-1, сверить DDR3, MIO, UART, FCLK, reset с проверенным состоянием и сохранить исходные Tcl/XDC. В первый раз Stage 2 только bd_only. Отсутствие доверенного .xpr/.bd — открытая задача, а не завершённый этап. Не загружать экспериментальную PL в работающую Linux. Не записывать NAND.

## Архивы и границы

EBAZ-19 v4/v5/v6.1/v7 восстановлены в [tools/ebaz19](../tools/ebaz19/README_RU.md); история v3/v6 сохранена отдельно. EBAZ-24 и SD Buttons не заменяются архивными версиями (актуальные исходники и отчёты уже в репозитории). Не повторять уже завершённые исследования. Заводская прошивка только справочная. PWM и pulse input — универсальные интерфейсы, не обязательная логика вентиляторов. Не менять согласованную дорожную карту без отдельного основания.

## Актуализация 12.12.2026

Прежняя точка 11.12 сохранена выше как историческая. Импорт PS7, включение GP0, интеграция AXI GPIO, проверка reset/clock metadata и wrapper завершились `EBAZ28_BD_ONLY_COMPLETE`, Vivado exit 0. Следующий этап — только синтез новой копии успешного GP0-проекта, см. [актуальный журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md). Не повторять завершённую очистку Linux или создание BD.

### Актуализация 12.12.2026, 18:25:36 — SYNTH ONLY PASS

Владельцем передан полный лог: synth_1 100%, synth_design Complete!, четыре OOC DCP прочитаны, два LED-порта W14/W13 LVCMOS33, EBAZ28_SYNTH_ONLY_COMPLETE, Vivado exit 0. Сохранить исходную BD-копию и новый SY_20261212_181940_411, частный DCP в reports. Следующий этап — анализ пяти отчётов синтеза, а не повторное создание BD/синтез. См. [актуальный журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md). Implementation и аппаратные тесты PENDING; не изменять NAND и не программировать PL.

### Актуализация — SYNTH REPORT REVIEW (12.12.2026)

Пять отчётов проверены: 568 LUT, 672 FF, WNS +14.095 ns, WHS +0.045 ns, WPWS +9.020 ns; ENET0 и LED timing замечания документированы. Следующий шаг — Start-Implementation.ps1 из SY_20261212_181940_411; копия DCP, route-only. Не повторять BD/синтез. Реальный route PENDING. [Журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### Актуализация 13.12.2026 — ROUTE ONLY PRELIMINARY PASS

Реальный Vivado route-only завершился в 18:35:03, exit 0; flags 1/1/0, 0 BlackBox, 0 blocking DRC, worst setup +12.385 ns, hold +0.050 ns. Сохранить `C:\E28\RT_20261213_183307_461\reports\ebaz28_routed_candidate.dcp` и предыдущие контрольные точки. Следующее действие: собрать и проверить десять `.rpt` из RT/reports. Повторно синтезировать или трассировать не нужно. Не генерировать bitstream до review, не программировать плату. [Журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### Актуализация 13.12.2026 — POST-ROUTE REVIEW PASS

Все десять отчётов изучены: 426 LUT, 543 FF, 1042/1042 routed, DRC 0, WNS/WHS/WPWS +12.385/+0.050/+9.020 ns, 0 внутренних unconstrained endpoints, только два LED TIMING-18. Следующая операция — `Start-Bitstream-Candidate.ps1 -Source C:\E28\RT_20261213_183307_461 -OfflineCandidateOnly`. Кандидат .bit только локально; аппаратный допуск не выдан. Сохранить исходные DCP. Проверки платы, PS7/DDR/MIO, DTB и cold recovery остаются обязательными до загрузки. [Журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### Актуализация 13.12.2026 — BITSTREAM CANDIDATE PASS

Реальный Vivado успешно сформировал `C:\E28\BT_20261213_184556_475\reports\ebaz28_gpio_OFFLINE_ONLY.bit`, 2083878 bytes, SHA-256 `D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2`, exit 0. HARDWARE APPROVAL: NO. Сохранить локальные BT/RT/SY/GP0 контрольные точки. Следующее действие — свежий read-only preflight физического PS UART/U-Boot и recovery, сверка электрической совместимости/PS7, отдельного DTB и охлаждения. Не повторять bitgen и не программировать плату до отдельного допуска. [Журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### Актуализация 13.12.2026 — физический PS UART и штатный boot

Свежий bootlog: заводской top_ctrl загружен, Linux/JFFS2 root и UART root login подтверждены. Autoboot не остановлен. Замечания: один JFFS2 wrong data CRC, FAT dirty, DHCP no lease. Следующее действие: read-only диагностика накопителей, затем штатный reboot и остановка U-Boot клавишей d; без ремонта ФС/записи образов. [Журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md). Hardware approval NO.

### Актуализация 13.12.2026 — интерактивный U-Boot

Перехват d выполнен. bdinfo: DRAM 256 MiB, ARM 666 MHz, DDR 533 MHz. Подтверждены команды fpga loadb, mmc/fatload, tftpboot, bootm, fdt; штатные RAM адреса совпадают с EBAZ-19.17. Следующий шаг — проверить SD/FAT и прочитать заводской DTB в DDR (только nand read/fdt header/list/print). Без Ethernet как обязательного транспорта; никаких PL/NAND writes. HARDWARE APPROVAL: NO. [Журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### Актуализация 13.12.2026 — правило восстановления контекста

**Фактические результаты EBAZ-28.2H (13.12.2026):** fpga info 0: Zynq PL 7z010, device size 2083740 bytes; mmc0 SC16G 14.8 GiB, 4-bit, Tran Speed 50000000 (не замер пропускной способности), DOS partition 1 type 0x0c; fatls mmc 0:1 показал ebaz4205/. Чтение каталога FAT подтверждено; fatload конкретного .bit ещё PENDING. Команда crc32 доступна. NAND read 0x02000000 0x00800000 0x00020000: 131072 bytes read OK; DTB magic 0xd00dfeed, totalsize 0x2b91 (11153), version 17. /amba_pl содержит axi_bram_ctrl@40000000 (0x2000 bytes) и serial@42c00000 (0x10000 bytes); оба родительских bus имеют address/size cells 1/1. alias ethernet0=/amba/ethernet@e000b000; serial0=/amba/serial@e0001000 (PS UART), serial2=/amba_pl/serial@42c00000. Есть также /amba/ethernet@e000c000, status не проверен. Новый GPIO в заводском DTB отсутствует. Проверка полного DTB и реальных PS clocks, совместимости PS7/GP0, электрических параметров и охлаждения остаётся открытой. Никакой новой PL не загружено.

**Постоянное правило рабочего процесса (указание владельца, 13.12.2026):** если штатная Linux и Ethernet доступны, основной способ переноса лабораторных файлов с ПК — сетевой сеанс с файловым менеджером MobaXterm. Это быстрее и удобнее для владельца, чем выключать плату, извлекать microSD и пользоваться картридером. Не предлагать физическое извлечение SD как стандартный шаг. Если файл нужен U-Boot, его можно заранее перенести сетевым файловым менеджером на смонтированную microSD в работающей Linux, проверить целостность, выполнить sync/штатный reboot и перехватить autoboot клавишей d. Путь карты по предыдущему испытанию — /run/media/mmcblk0p1; перед копированием подтвердить mount, не писать в одноимённый каталог на NAND при отсутствии mount. Сохранить существующие данные, не форматировать карту и не менять постоянную загрузочную цепочку. SD/FAT в U-Boot — автономный транспорт для экспериментов, когда Linux/SSH или Ethernet новой PL недоступны; PS UART — консоль управления и восстановления. TFTP — альтернативный RAM-транспорт, не замена файловому менеджеру для обычной работы. Наличие сетевого файлового менеджера сообщено владельцем; свежий DHCP/SSH сеанс в декабрьском логе не подтверждён. Не считать сеть гарантированной после замены PL: EBAZ-28.3 остаётся необходимым этапом восстановления Ethernet.

**Следующая контрольная точка:** в текущем U-Boot закончить инвентаризацию DTB/PS, затем вернуться к штатной Linux, проверить доступность Ethernet и файлового менеджера. При доступной сети скопировать проверенный ebaz28_gpio_OFFLINE_ONLY.bit в новый каталог ebaz4205/ebaz28 на смонтированной SD (не BOOT.BIN); сравнить SHA-256 исходника/копии, вычислить CRC32 на ПК. Ожидаемые размер 2083878 bytes (0x1FCC26), SHA-256 D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2. После штатного reboot и перехвата d проверить fatload в RAM по 0x00100000 и точный filesize, CRC32. Если сеть недоступна, использовать отдельную исправную FAT32-карту или проверенный альтернативный транспорт; не выполнять автоматический ремонт исходной карты. Пока только staging в RAM, не fpga loadb, не hot PCAP, не NAND write/saveenv. HARDWARE APPROVAL: NO.

### 13.12.2026 — PS CLOCK MISMATCH / HARDWARE HOLD

Read-only SLCR и DT: IO PLL 999999000 Hz при штатном PLL mode, FCLK0 /8 = 124999875 Hz, FCLK3 /24 = 41666625 Hz. Candidate STA 50/25 MHz не подтверждает работу при этих частотах. Остановить загрузку новой PL, сохранить DCP/.bit. Разработать контролируемое временное согласование только делителей FCLK (PLL/DDR/NAND не менять), проверить реальный gate, reset/shifters, GP0 и Linux clocks. Следующая операция: md.l 0xf800025c 1, md.l 0xf8000174 3, md.l 0xf80001a4 3; затем штатный boot и Ethernet-first staging. Электрический gate и отдельный DTB обязательны. HARDWARE APPROVAL: NO. [Журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### EBAZ-28.2R — пересмотр clock strategy, 13.12.2026

Согласовано с владельцем: адаптируем модель PL к существующей PS, не меняем PLL/SLCR/NAND. Ранее предложенная запись FCLK divisors отменена. Pinned reference IO PLL 1400 MHz FDIV42, физический SLCR ~1000 MHz FDIV30. Целевые FCLK0 125 MHz и FCLK3 41.667 MHz. Сохранить прежние GP0/SY/RT/BT, не использовать old .bit на плате. Следующий шаг — `Start-FactoryClock-Trial.ps1 -Source "C:\E28\GP0_20261212_140442_276"` в отдельный FC_ каталог, только offline requested-clock trial + full property delta review. Не использовать старые hardcoded route/bitgen guards для новой версии. Реальный Vivado run PENDING, HARDWARE APPROVAL NO. [Журнал](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### 14.12.2026 — FC trial 1: baseline numeric-format false STOP, fix prepared

Фактический результат FC_20261214_040818_161: Vivado открыл копию XPR/BD, прочитал PS7 + AXI GPIO + interconnect/protocol converter + reset и остановился на строковом сравнении FCLK0/3 (5e+07 и 2.5e+07 против 50000000/25000000). Запрос новых частот не исполнялся. Это ошибка нашего guard, не отказ clock solver. Архив EBAZ28_FactoryClock_Reports.zip: 28883 bytes, SHA-256 e8798c1214261885c0b552a2b6f0686f1a5569809abb541be347599981ad27e7; ZIP CRC OK. factory_clock_before.tcllist: 878 строк, 32597 bytes, байт-в-байт совпадает с source_evidence/ps7_after.tcllist, SHA-256 61eabe8996aba9e4f54fc513b3407147190144d22324034b221fd4e13cc7c6b9. Подтверждены исходные IO PLL FDIV42, 1400 MHz, FCLK0 7*4, FCLK3 8*7. Исправлен числовой guard baseline и общий AXI clock guard: эквивалентные десятичные/экспоненциальные форматы принимаются, положительные целые Hz сравниваются точно, неверные значения/реальное расхождение — STOP. Добавлены mock regression tests; старый reference guard также использует ту же нормализацию. Проверка чистой функции в Tcl 8.6.16: 20/20 (8 допустимых и 12 недопустимых значений). Vivado новой редакции ещё не выполнялся. Повторить Start-FactoryClock-Trial.ps1 из исходного GP0_20261212_140442_276 в НОВЫЙ FC_ каталог; не использовать остановленный FC_ как исходник. Прислать весь reports при любом исходе. Без изменения платы, синтеза и bitgen. HARDWARE APPROVAL: NO.

### 14.12.2026 — EBAZ-28.2R CLOCK TRIAL REVIEW READY

Фактический Vivado exit 0, FC_20261214_045703_208. FCLK0 125000000 Hz, FCLK3 41666668 Hz, IO PLL FDIV30, 17 CONFIG deltas; shared AXI clock/reset metadata PASS, исходные XPR/BD hashes unchanged по launcher. FCLK3 6*4 vs factory 24*1 — совпадает произведение, не точная конфигурация. Сохранить FC, получить reports для полного delta review. Не повторять clock trial, не запускать прежние 50/25 MHz bitgen/route scripts, не программировать плату. SYNTHESIS/HARDWARE APPROVAL NO до соответствующих gates. Отдельное исследование NAND-independent boot (JTAG/SD) не меняет порядок EBAZ-28.2R.

[План NAND-independent boot](EBAZ4205_NAND_INDEPENDENT_BOOT_PLAN_RU.md).

## EBAZ-28.2R — full FC evidence review / SYNTHESIS ONLY APPROVAL

14.12.2026. Получен EBAZ28_FactoryClock_PASS.zip (45507 bytes, SHA-256 28b9d1b714bd3e4c9ce9ce46bffb319da3d4963fc3b1840ce5b45341e3b00be6). Независимая проверка Python zipfile.testzip: OK, 14 members. Tcl splitlist: 878 уникальных CONFIG ключей в каждом snapshot, before равен source_evidence/ps7_after. Независимый diff совпал с обоими отчётами строка в строку: 16 after set, 17 after validate; 861 unchanged. Reviewed after_validate SHA-256 ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73. Изменения: ACT_FPGA0/3 freq, CLK0/3_FREQ, FCLK0/3 divisors, FPGA0/3 requested freq, IO PLL FDIV/frequency, GP0 frequency, PCAP/SDIO/SMC/UART dividers. Не обнаружено иных изменений CONFIG; физическая PS7/DDR/MIO equivalence НЕ доказана. FCLK3 6*4 не идентичен 24*1, только частота. Допуск исключительно к offline synthesis, не route/bitgen/hardware.

**Единый корень C:\E28 по решению владельца.** Не создавать FACTORY_125/JTAG_50 как отдельные root dirs, не перемещать старые проекты. Различать направления manifest, префиксами и exact source/clock/hash gates. ZIP отчётов также сохранять в C:\E28, чтобы архивировать весь корень после завершения. Репозиторий C:\GitHub\EBAZ4205 — отдельный checkout скриптов/документов, не рабочие Vivado проекты.

Следующий запуск: `Start-Factory125-Synthesis.ps1 -Source "C:\E28\FC_20261214_045703_208"`. Новый SY125_...; автоматический ZIP SY125_..._Reports.zip рядом в C:\E28 (DCP хранится в reports исходного запуска). Проверяются hash reviewed snapshot, полный CONFIG при reopen/revalidate, FCLK0/3 и shared AXI/reset, отсутствие внешних исходников/каталогов runs кроме reference XDC, копия XPR/BD, принудительная регенерация IP и новый synthesis run. Только после проверки фактического синтеза и отчётов — отдельный новый route/bitstream flow 8/24 ns. Скрипты подготовлены, ещё не запускались в Vivado. HARDWARE APPROVAL NO.

## EBAZ-28.2R — 14.12.2026: FACTORY_125 SYNTHESIS PASS / ROUTE ONLY APPROVAL

Получен архив SY125_20261214_140645_736_Reports.zip; проверен фактический файл Python zipfile.testzip: OK, 17 файлов, 53584 bytes, SHA-256 `9afcac363061f942a7d0ba457517ce53f421a6da0708fdc754c37579265ab3e6`. Паспорт branch=FACTORY_125, source=C:\E28\FC_20261214_045703_208, work=C:\E28\SY125_20261214_140645_736. Reviewed snapshot, reopened и revalidated содержат 878 строк, их SHA-256 одинаков: ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73; diff files пустые. В журнале actual snapshot/AXI/reset/IP regeneration gates PASS, synth_1 100%, 41 Infos/26 Warnings/0 Critical Warnings/0 Errors, открыты четыре IP DCP из SY125, clock 8/24 ns, LED W14/W13 LVCMOS33, записан reports/ebaz28_synth_private.dcp, EBAZ28_FACTORY125_SYNTH_ONLY_COMPLETE, Vivado 14:06:50–14:12:55. Launcher exit code и бинарный DCP не входят в ZIP; завершение подтверждено журналом, не независимым чтением DCP. LUT568 (502 logic, 66 SRL), FF672, BRAM/DSP0. WNS +2.272 ns/TNS0/0 of 1398, WHS +0.045/THS0/0 of 1398, WPWS +3.020/TPWS0/0 of 718. Worst data path 5.487 ns (logic 2.411, estimated route 3.076, 8 levels). Check timing: no_clock0, unconstrained_internal_endpoints20 all ENET0 constant-clock, no_output_delay2 LEDs; остальные категории 0. Не считать synthesis STA финальным. Ethernet пока отсутствует в PL.

**Открытый пункт OOC:** Timing 38-316 для ebaz28_axi_gpio/s_axi_aclk: OOC synthesis period 10 ns, top-level actual 8 ns. AMD UG896 Setting the Target Clock Period (https://docs.amd.com/r/2025.1-English/ug896-vivado-ip/Setting-the-Target-Clock-Period?contentId=MP5jAIpgLqeQijy7F~KDXg) объясняет потенциально отличающиеся результаты оптимизации OOC. Это не само по себе timing failure. Разрешить отдельный route-only опыт с текущим DCP без изменения constraints/waivers; до bitgen проверить routed setup/hold/pulse width, clocks, timing exceptions, unconstrained endpoints, DRC/methodology и обоснованность OOC mismatch. Если финальная STA не пройдёт либо останутся сомнения в корректности clock constraints, исправить OOC target и повторить синтез. Не скрывать предупреждение и не объявлять Ethernet/аппаратный PASS.

Следующий запуск: `Start-Factory125-Implementation.ps1 -Source "C:\E28\SY125_20261214_140645_736"`. Только новый RT125_... в C:\E28; автоматически RT125_..._Reports.zip туда же. Exact report hashes взяты из полученных ZIP bytes, проверяются source manifest/log/10 reports; DCP hash локально при копировании и сохранении исходника, не independently verified from archive. Проверить linked design без blackboxes, part, pins, 8/24 ns before/after route, no new constraints; DRC/methodology reports without waivers, routing flags, setup/hold; финальное review всех отчётов обязательно. По возможности копируются GPIO OOC XDC для диагностики, не модифицируются. Скрипты опубликованы, новый Vivado запуск PENDING. BITSTREAM/HARDWARE APPROVAL NO. Не использовать старые 50/25 MHz flow или их hashes.
