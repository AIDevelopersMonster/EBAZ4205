# KonSol v0.9.0 — Driver Inspector: hardware evidence

**28.12.2026 (МСК), EBAZ4205 / Zynq XC7Z010 — BOARD PASS (SSH DIRECT).**

[Видео](https://youtu.be/R1qNux2Pfi8) · [Лаборатория и установка](../../../tools/konsol-ebaz-loader/DRIVER_INSPECTOR_RU.md) · [Исходники](../../../tools/konsol-ebaz-loader/README_RU.md) · [Дорожная карта](../../../ROADMAP.md).

## Результат

На одном EBAZ4205 под Linux 4.6.0-xilinx через SSH DIRECT сняты три полных Driver Inspector, один AXI/Address Map и один Device Tree. Все пять исходных файлов сверены с manifest владельца по SHA256; секции и структурные хеши проверены. Два первоначальных SSH probe завершились тайм-аутом (локальный адрес обезличен); третий успешен. После него все инспекторы успешны. Причина первых тайм-аутов отдельно не установлена. Ни загрузка PL, ни запись NAND не входят в эту сессию (last_managed_stage=initial).

| Снимок | UTC | Время по журналу | Устройства / зарегистрированные драйверы / class devices | Размер SSH-кадра | Структурные изменения |
|---|---|---|---|---|---|
| [Driver 01](snapshots/driver-01-linux-root.json) | 18:04:57 | 2 с | 41 / 124 / 96 | 26 880 B | База |
| [Driver 02](snapshots/driver-02-linux-root.json) | 18:06:51 | 3 с | 41 / 124 / 96 | 26 880 B | 0 |
| [Driver 03](snapshots/driver-03-linux-root.json) | 18:07:07 | 3 с | 41 / 124 / 96 | 26 880 B | 0 |

Время — разность action/done с точностью журнала 1 с, не измерение пропускной способности сети. 41 устройство на 9 наблюдаемых шинах: 25 BOUND, 16 UNBOUND; все 25 привязанных драйверов найдены в регистрации. 96 class-устройств (70 tty, 18 mtd, 3 net и по одному gpio, i2c-adapter, mmc_host, spi_master, watchdog). Это разные инвентаризации, не складывать их. 9 классов доступны, но некоторые пусты. /proc/modules доступен, пуст во всех трёх снимках; отсутствие module symlink не является самостоятельным доказательством built-in.

### Межинспекторная сверка

- [AXI 01](snapshots/axi-01-linux-root.json): 20 iomem, 37 DT reg, 36 platform devices, 9066 B исходных секций. iomem в точности совпадает с Driver Inspector.
- [DT 01](snapshots/dt-01-linux-root.json): 60 узлов, 418 свойств, 35 связей. Все 35 комбинаций bus/device/driver/of_node совпали с Driver. Каноническое исходное содержимое DT идентично v0.8.1; после одинакового обезличивания совпадает публичный SHA256.
- 188/188 автоматических тестов (165 унаследованных + 23 новых). На Linux host, не замена аппаратной приёмки.

### IRQ (динамические секции)

| Linux IRQ | Снимок 1 → 2 | Снимок 2 → 3 |
|---|---:|---:|
| 18, twd | +859 | +525 |
| 148, eth0 | +622 | +456 |

Прирост сумм счётчиков CPU при совпадающих описаниях и без убывания; это не частота IRQ и не доказательство отсутствия перезагрузки. Менялась только секция interrupts, структурный SHA256 совпал во всех снимках.

## Важные устройства и открытые вопросы

| Блок | Наблюдение |
|---|---|
| GEM0 / PHY | macb / ICPlus IP101A!G (sysfs), Ethernet 100/Full, SSH работает |
| PS UART / GPIO | xuartps / zynq-gpio |
| AXI UARTLite | 42c00000.serial → uartlite; DT/driver binding, не физическая проверка |
| BRAM | 40000000.axi_bram_ctrl → UNBOUND |
| Собственный AXI GPIO | 0x41200000 не найден в экспортируемых DT/iomem; прямой MMIO ранее проверен, DTB/драйвер ещё открыты |
| RTC PCF8563 | 0-0051 UNBOUND; dmesg probe write error -5 и hctosys unable to open rtc0 |
| MACB clock | unable to generate target frequency 25000000 Hz, при этом link up 100/Full |
| Другие сообщения | invalid GPIO; FAT SD volume not properly unmounted; JFFS2 wrong data CRC. Нужна отдельная проверка, не автоматический диагноз и не основание для записи/ремонта NAND. |

UNBOUND не равно неисправности (например, SLCR, таймеры, шины могут обслуживаться другими подсистемами). Присутствие устройства в DT и драйвера не доказывает аппаратный отклик IP или идентичность текущего bitstream.

## Воспроизведение и проверка данных

1. Взять [исходники KonSol](../../../tools/konsol-ebaz-loader/README_RU.md); на Windows Python 3/Tkinter, pyserial 3.5, OpenSSH. Рабочая плата в Linux, существующая ключевая авторизация. Не переписывать NAND, не раскрывать ключ.
2. SSH / Linux → проверить SSH → Driver → Читать SSH три раза без изменения конфигурации. Дополнительно AXI Map и Device Tree один раз. Сохранить весь каталог эксперимента. [Подробная инструкция](../../../tools/konsol-ebaz-loader/DRIVER_INSPECTOR_RU.md).
3. Импортировать JSON в соответствующие Inspector для просмотра без платы. Для проверки после клонирования всего репозитория запустить `python verify.py` в этом каталоге (стандартная библиотека Python + парсеры KonSol).
4. Прогнать `python -m unittest discover -s tests` из tools/konsol-ebaz-loader; полный набор требует POSIX shell, od, readlink (WSL/Linux).

[manifest.json](manifest.json) содержит публичные и исходные SHA256, результаты, время и машинно-читаемые связи. [actions.json](actions.json) — обезличенные события; [comparison.txt](comparison.txt) — два сравнения; [reports](reports) — сформированные заново отчёты; [verify.py](verify.py) проверяет публичный набор. Исходный ZIP и полные локальные журналы не публикуются. MAC в dmesg и DT заменён на фиктивный 02:00:00:00:00:00; имя хоста сборки ядра и адрес в ошибках SSH обезличены. Для изменённых секций пересчитаны SHA256, публичные JSON и отчёты; структурный SHA256 Driver сохранён, поскольку dmesg не входит в структуру. Хеши первоначального файла/транспортного кадра сохранены как provenance, независимо проверить исходные байты из публичных копий нельзя. SSH-ключи, локальные настройки и персональные пути не публикуются.

## Точка продолжения для человека и ИИ

**Завершено:** v0.3–v0.9 (UART/DDR/PCAP/TFTP, Clock, Reset, MIO/EMIO, AXI, Device Tree, Driver). Стабильная версия v0.9.0. Предыдущий известный ETH125 bitstream: [архив](../KonSol-AXI-SSH-2026-12-28/artifacts/ebaz28_eth125_mii_TEST.zip), 2 083 878 B, CRC32 F43B51FE, SHA256 1719f592387f7a1867dac3a34e2408827a682af0379ae016895bd466d79c7e5d.

**Следующее:** v0.10 Hardware Contract Inspector — импорт точного XSA/HWH нашего Vivado-проекта и сверка с публичными AXI/DT/Driver снимками, классификация подтверждённых и неподтверждённых IP, адресов, IRQ, clocks/reset. Не подменять отсутствие метаданных выводом о физическом отсутствии IP. Не менять NAND, не выполнять слепое сканирование MMIO. До v1.0 сохранять read-only границу; новый DTS/DTB/драйвер, Linux/BSP (включая PetaLinux 2026), U-Boot и независимый cold boot — последующие контролируемые этапы, не объявленные PASS. Согласованная последовательность сохранена в ROADMAP.md.
