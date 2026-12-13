# EBAZ-28 — восстановление исходников и продолжение, 2026-12-11

Восстановлены комплекты от 09.11.2026 из архива EBAZ4205_SOURCES.zip (SHA-256 e8b302807da83447d8abeda2d24fbc66220c991f78747fac76ae207535f9dc61). Архив сохранён отдельно; заводские бинарные данные, FASM, NAND, ключи и результаты приватного анализа здесь не публикуются.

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
