# EBAZ-28 — стандартный AXI GPIO внутри FPGA, без мигания

> **Актуализация 19.12.2026:** [FACTORY_125 — EBAZ-28.2R](../../docs/EBAZ-28.2R_FACTORY125_UART_PCAP_AXI_GPIO_RU.md) — route/STA 125 MHz, новый BIT, PCAP и LED 4/4 PASS. Сохранить раздельные исходные артефакты; не повторять старую 50/25 MHz сборку. Следующий этап EBAZ-28.3 — Ethernet. Исторический текст ниже не меняется.

> **Актуализация 18.12.2026:** [EBAZ-28.2H — фактический аппаратный опыт](../../docs/EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md): UART/Kermit → DDR → PCAP PASS, адрес `0x41200000` ответил, подтверждены четыре состояния LED. TRI readback FFFFFFFF сохранился после диагностической записи; изменение направления не доказано. Это функциональный PASS одного сеанса, не допуск 125 MHz STA или полноценной новой Linux/BSP. Исторический статус от 13.12 ниже оставлен как был; повторный синтез для этого опыта не требуется.

**Статус на 2026-12-13:** опорный PS7 импортирован; GP0 и AXI GPIO созданы в Vivado 2025.2.1, диагностика сохранённого BD завершена. Исправленная интеграция и wrapper — BD ONLY PASS по фактическому окончанию Vivado 12.12.2026 14:06:18. SYNTH ONLY PASS 12.12.2026 18:25:36 (synth_1 100%, Vivado exit 0). ROUTE ONLY PRELIMINARY PASS 13.12.2026 18:35:03: flags 1/1/0, 0 blocking DRC, worst constrained setup +12.385 ns, hold +0.050 ns. POST-ROUTE REVIEW PASS: 426 LUT/543 FF, DRC 0, STA +12.385/+0.050/+9.020 ns, два LED TIMING-18. BITSTREAM CANDIDATE PASS 13.12.2026 18:47:03, 2083878 bytes, exit 0. Загрузка на плату и холодный boot ещё не проверены. Проект не переписывает NAND, FSBL, U-Boot или заводской bitstream.

## Архитектура

```text
Zynq PS7 Cortex-A9 + PS DDR3 + ttyPS0
        |
        | M_AXI_GP0 / FCLK_CLK0
        v
    AXI Interconnect --> AXI GPIO v2.0 (2 outputs)
                           | bit0 --> W14, красный LED
                           | bit1 --> W13, зелёный LED

Linux 4.6: Device Tree -> gpio-xilinx -> gpiochip -> /sys/class/gpio
В будущем: Linux >=4.8 c GPIO chardev -> libgpiod (/dev/gpiochipN)
Опционально: gpio-leds, тогда управление /sys/class/leds/...
```

Никакого blink-блока, таймера или heartbeat. Все значения выводов задаёт программное обеспечение. Не смешивать стандартный GPIO-контроллер с частным регистровым протоколом.

### Регистр и битовый контракт

Предлагаемый новый AXI диапазон — **0x41200000–0x4120FFFF** (нужно сверить с *полной* картой PS/PL и DTB). Это не адрес заводского устройства.

| Смещение | Стандартный регистр AXI GPIO | Назначение |
|---|---|---|
| 0x00 | GPIO_DATA | 2 бита состояния LED: bit0 = W14 red, bit1 = W13 green; **0 = включить**, **1 = выключить** по референсной схеме |
| 0x04 | GPIO_TRI | В двунаправленном режиме: 0 = output, 1 = input/hi-Z. Здесь All Outputs; не записываем TRI и не утверждаем его аппаратное reset/readback-значение |
| 0x08/0x0c | GPIO2_DATA/TRI | Второй канал отключён |

**Состояние после reset AXI GPIO:** задано `DATA=0b11`, направление фиксировано All Outputs; оба LED должны быть выключены при подтверждённой active-low разводке. До программирования PL и во время reset электрическое состояние не гарантировано. W13/W14, LVCMOS33, active-low основаны на независимых pin maps; проверить ревизию платы и напряжение FPGA IO-bank.

## Linux API «как на Raspberry Pi»

1. **Низкий уровень:** аппаратные AXI GPIO регистры. Драйвер или проверенное приложение может работать через них, но произвольные `/dev/mem` доступы не годятся для обычной эксплуатации.
2. **Штатный драйвер Linux:** `gpio-xilinx`, DT `compatible = "xlnx,xps-gpio-1.00.a"`, `gpio-controller`, `#gpio-cells = <2>`. Ядро 4.6 умеет этот драйвер при условии соответствующей конфигурации `CONFIG_GPIO_XILINX`; проверить настройки *реального* ядра платы.
3. **Приложение на текущем Linux 4.6:** при `CONFIG_GPIO_SYSFS` свободные GPIO управляются через `/sys/class/gpio/gpioN/{direction,value}`. Номер `N` **не фиксируем**: берем `base` нужного `gpiochipN` в рантайме.
4. **Современный Linux:** после обновления ядра доступен GPIO character device (`/dev/gpiochipN`, ABI v1 появился в Linux 4.8), программы используют `libgpiod`. На исходном ядре 4.6 этого интерфейса может не быть.
5. **Опционально** `gpio-leds`: ядро **захватывает** GPIO, создает `/sys/class/leds/ebaz28:red/brightness` и `...green...`. В таком режиме прямой `gpio/export` на тех же линиях выдает `busy`. Выбирать одну модель владения GPIO для каждого образа. `default-state="off"`, **нет** `linux,default-trigger="heartbeat"`.

Пример управления только **после успешного boot нового test image** и регистрации **проверенного отдельного AXI GPIO gpiochip**:

```sh
# Найти основание gpiochip именно этого AXI GPIO: осмотреть label и of_node.
ls -la /sys/class/gpio/
for chip in /sys/class/gpio/gpiochip*; do
    echo "$chip: $(cat "$chip/base" 2>/dev/null) $(cat "$chip/label" 2>/dev/null)"
done
# Пример с символическим GPIO_BASE; эти команды нельзя запускать до
# успешной конфигурации PL и соответствующего DTB:
# GPIO_BASE=$(cat /sys/class/gpio/gpiochipX/base)
# echo "$GPIO_BASE" > /sys/class/gpio/export
# echo high > "/sys/class/gpio/gpio${GPIO_BASE}/direction"  # raw high = LED off
# echo 0 > "/sys/class/gpio/gpio${GPIO_BASE}/value"         # raw low = LED on
# echo 1 > "/sys/class/gpio/gpio${GPIO_BASE}/value"         # raw high = LED off
```

Если драйвер `gpio-leds` привязан, управление идет через `brightness`, а не этот пример. Аппаратный порядок в XDC: bit0=red W14; bit1=green W13. Без доказанного `GPIO_ACTIVE_LOW` и фактического уровня на плате нельзя утверждать какую логику увидит LED.

## Порядок работы

1. **Безопасная инвентаризация заводской Linux:** выяснить `CONFIG_GPIO_XILINX`, `CONFIG_GPIO_SYSFS`, наличие gpiochip/driver, `/proc/device-tree/amba_pl`, PS UART и полный список PL-устройств. На этом этапе **только чтение**.
2. **Исходный PS7:** новый Vivado block design должен использовать доверенные настройки PS/DDR3/MIO/PS UART, согласованные с FSBL/U-Boot. Данный Tcl **не создаёт** PS7 и не применяет generic PS preset. Имя клетки по умолчанию `processing_system7_0`.
3. В Vivado Tcl Console в открытом, ранее проверенном новом BD:

   ```tcl
   source hardware/ebaz28-axi-gpio/add_axi_gpio_to_ps7.tcl
   ebaz28_add_axi_gpio_leds processing_system7_0
   ```

   Скрипт добавляет стандартные IP: `axi_gpio:2.0`, `axi_interconnect:2.1`, `proc_sys_reset:5.0`, два `xlconstant:1.1` (1 для dcm_locked и aux_reset_in, 0 для mb_debug_sys_rst), адрес и внешний порт `ebaz28_led_o[1:0]`. Предварительно проверьте, что `M_AXI_GP0` и `FCLK_CLK0` включены. **Исправленная версия прошла BD-only в Vivado 2025.2.1.**
4. Добавить `ebaz28_leds_reference.xdc`; убедиться в отсутствии конфликтов W13/W14 и корректности банка; `validate_bd_design`, HDL wrapper, synthesis, implementation, DRC/STA/route + сохранение SHA полученного test bitstream. Любое нарушение — STOP.
5. В отдельном **тестовом** DTB отключить отсутствующие PL UARTLite `0x42C00000`, BRAM `0x40000000`, PL-зависимый GEM0/EMIO; включить `gpio@41200000` только после подтверждения, что AXI slave по адресу существует. **Не вставлять .dtsi.in автоматически:** это частичный шаблон внутри проверенной ветви amba_pl.
6. Проверить физический PS UART recovery, надежность DDR3, безопасное охлаждение вентиляторов и холодный откат. Загрузка тестовой PL должна происходить до Linux через проверенный U-Boot/RAM-only workflow, **не** через горячий `/dev/xdevcfg` и **без NAND writes**.
7. Успех: холодная загрузка Linux, консоль ttyPS0, правильная DDR, без AXI зависаний, новый gpiochip доступен, LED0 и LED1 независимо управляются внешними программами/драйвером (не мигают сами), проверен откат.

**Статусы:** `EBAZ28_BD_ONLY_COMPLETE=PASS`, `EBAZ28_SYNTH_ONLY_COMPLETE=PASS`, `EBAZ28_ROUTE_ONLY_COMPLETE=PASS`, `POST_ROUTE_REPORT_REVIEW=PASS_FOR_OFFLINE_CANDIDATE`, `EBAZ28_BITSTREAM_CANDIDATE_COMPLETE=PASS`, `HARDWARE_APPROVAL=NO`, `EBAZ28_GPIO_LINUX_COLD_BOOT_PASS=PENDING`.

Источники: AMD PG144 (AXI GPIO), UG585 (Zynq PS), Linux `gpio-xilinx` DT bindings 4.x, документация GPIO sysfs и GPIO char device.

Текущий следующий шаг: [журнал EBAZ-28.2](../../docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md), bitstream candidate создан; следующий шаг — read-only pre-hardware gate (UART/U-Boot/recovery, электрическая совместимость, PS7/DDR/MIO, отдельный DTB и охлаждение). Сохранить BT и предыдущие контрольные точки; не повторять синтез/route/bitgen. .bit только локальный кандидат, не разрешение на загрузку. Не повторять интеграцию и не менять работающую NAND.

## Видеоматериалы

[EBAZ-28.2 — синтез успешно завершён!](https://youtu.be/5oZD_J23I3o) — синтез и анализ ресурсов/таймингов, до Implementation.

### Аппаратный preflight — 13.12.2026

PS UART, штатная загрузка и интерактивный U-Boot подтверждены. U-Boot 2015.07 содержит fpga loadb, mmc/fatload, fdt, bootm. Следующий шаг: read-only проверка SD/FAT и действующего DTB в RAM. Наличие команд не подтверждает загрузку нового bitstream. См. [актуальный журнал](../../docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md). Hardware approval NO.

### SD/FAT baseline и правило транспорта — 13.12.2026

**Фактические результаты EBAZ-28.2H (13.12.2026):** fpga info 0: Zynq PL 7z010, device size 2083740 bytes; mmc0 SC16G 14.8 GiB, 4-bit, Tran Speed 50000000 (не замер пропускной способности), DOS partition 1 type 0x0c; fatls mmc 0:1 показал ebaz4205/. Чтение каталога FAT подтверждено; fatload конкретного .bit ещё PENDING. Команда crc32 доступна. NAND read 0x02000000 0x00800000 0x00020000: 131072 bytes read OK; DTB magic 0xd00dfeed, totalsize 0x2b91 (11153), version 17. /amba_pl содержит axi_bram_ctrl@40000000 (0x2000 bytes) и serial@42c00000 (0x10000 bytes); оба родительских bus имеют address/size cells 1/1. alias ethernet0=/amba/ethernet@e000b000; serial0=/amba/serial@e0001000 (PS UART), serial2=/amba_pl/serial@42c00000. Есть также /amba/ethernet@e000c000, status не проверен. Новый GPIO в заводском DTB отсутствует. Проверка полного DTB и реальных PS clocks, совместимости PS7/GP0, электрических параметров и охлаждения остаётся открытой. Никакой новой PL не загружено.

**Постоянное правило рабочего процесса (указание владельца, 13.12.2026):** если штатная Linux и Ethernet доступны, основной способ переноса лабораторных файлов с ПК — сетевой сеанс с файловым менеджером MobaXterm. Это быстрее и удобнее для владельца, чем выключать плату, извлекать microSD и пользоваться картридером. Не предлагать физическое извлечение SD как стандартный шаг. Если файл нужен U-Boot, его можно заранее перенести сетевым файловым менеджером на смонтированную microSD в работающей Linux, проверить целостность, выполнить sync/штатный reboot и перехватить autoboot клавишей d. Путь карты по предыдущему испытанию — /run/media/mmcblk0p1; перед копированием подтвердить mount, не писать в одноимённый каталог на NAND при отсутствии mount. Сохранить существующие данные, не форматировать карту и не менять постоянную загрузочную цепочку. SD/FAT в U-Boot — автономный транспорт для экспериментов, когда Linux/SSH или Ethernet новой PL недоступны; PS UART — консоль управления и восстановления. TFTP — альтернативный RAM-транспорт, не замена файловому менеджеру для обычной работы. Наличие сетевого файлового менеджера сообщено владельцем; свежий DHCP/SSH сеанс в декабрьском логе не подтверждён. Не считать сеть гарантированной после замены PL: EBAZ-28.3 остаётся необходимым этапом восстановления Ethernet.

**Следующая контрольная точка:** в текущем U-Boot закончить инвентаризацию DTB/PS, затем вернуться к штатной Linux, проверить доступность Ethernet и файлового менеджера. При доступной сети скопировать проверенный ebaz28_gpio_OFFLINE_ONLY.bit в новый каталог ebaz4205/ebaz28 на смонтированной SD (не BOOT.BIN); сравнить SHA-256 исходника/копии, вычислить CRC32 на ПК. Ожидаемые размер 2083878 bytes (0x1FCC26), SHA-256 D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2. После штатного reboot и перехвата d проверить fatload в RAM по 0x00100000 и точный filesize, CRC32. Если сеть недоступна, использовать отдельную исправную FAT32-карту или проверенный альтернативный транспорт; не выполнять автоматический ремонт исходной карты. Пока только staging в RAM, не fpga loadb, не hot PCAP, не NAND write/saveenv. HARDWARE APPROVAL: NO.

### 13.12.2026 — PS CLOCK MISMATCH / HARDWARE HOLD

Read-only SLCR и DT: IO PLL 999999000 Hz при штатном PLL mode, FCLK0 /8 = 124999875 Hz, FCLK3 /24 = 41666625 Hz. Candidate STA 50/25 MHz не подтверждает работу при этих частотах. Остановить загрузку новой PL, сохранить DCP/.bit. Разработать контролируемое временное согласование только делителей FCLK (PLL/DDR/NAND не менять), проверить реальный gate, reset/shifters, GP0 и Linux clocks. Следующая операция: md.l 0xf800025c 1, md.l 0xf8000174 3, md.l 0xf80001a4 3; затем штатный boot и Ethernet-first staging. Электрический gate и отдельный DTB обязательны. HARDWARE APPROVAL: NO. [Журнал](../../docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### EBAZ-28.2R — пересмотр clock strategy, 13.12.2026

Согласовано с владельцем: адаптируем модель PL к существующей PS, не меняем PLL/SLCR/NAND. Ранее предложенная запись FCLK divisors отменена. Pinned reference IO PLL 1400 MHz FDIV42, физический SLCR ~1000 MHz FDIV30. Целевые FCLK0 125 MHz и FCLK3 41.667 MHz. Сохранить прежние GP0/SY/RT/BT, не использовать old .bit на плате. Следующий шаг — `Start-FactoryClock-Trial.ps1 -Source "C:\E28\GP0_20261212_140442_276"` в отдельный FC_ каталог, только offline requested-clock trial + full property delta review. Не использовать старые hardcoded route/bitgen guards для новой версии. Реальный Vivado run PENDING, HARDWARE APPROVAL NO. [Журнал](../../docs/EBAZ-28_PS7_REFERENCE_IMPORT_RU.md).

### 14.12.2026 — FC trial 1: baseline numeric-format false STOP, fix prepared

Фактический результат FC_20261214_040818_161: Vivado открыл копию XPR/BD, прочитал PS7 + AXI GPIO + interconnect/protocol converter + reset и остановился на строковом сравнении FCLK0/3 (5e+07 и 2.5e+07 против 50000000/25000000). Запрос новых частот не исполнялся. Это ошибка нашего guard, не отказ clock solver. Архив EBAZ28_FactoryClock_Reports.zip: 28883 bytes, SHA-256 e8798c1214261885c0b552a2b6f0686f1a5569809abb541be347599981ad27e7; ZIP CRC OK. factory_clock_before.tcllist: 878 строк, 32597 bytes, байт-в-байт совпадает с source_evidence/ps7_after.tcllist, SHA-256 61eabe8996aba9e4f54fc513b3407147190144d22324034b221fd4e13cc7c6b9. Подтверждены исходные IO PLL FDIV42, 1400 MHz, FCLK0 7*4, FCLK3 8*7. Исправлен числовой guard baseline и общий AXI clock guard: эквивалентные десятичные/экспоненциальные форматы принимаются, положительные целые Hz сравниваются точно, неверные значения/реальное расхождение — STOP. Добавлены mock regression tests; старый reference guard также использует ту же нормализацию. Проверка чистой функции в Tcl 8.6.16: 20/20 (8 допустимых и 12 недопустимых значений). Vivado новой редакции ещё не выполнялся. Повторить Start-FactoryClock-Trial.ps1 из исходного GP0_20261212_140442_276 в НОВЫЙ FC_ каталог; не использовать остановленный FC_ как исходник. Прислать весь reports при любом исходе. Без изменения платы, синтеза и bitgen. HARDWARE APPROVAL: NO.

### 14.12.2026 — EBAZ-28.2R CLOCK TRIAL REVIEW READY

Фактический Vivado exit 0, FC_20261214_045703_208. FCLK0 125000000 Hz, FCLK3 41666668 Hz, IO PLL FDIV30, 17 CONFIG deltas; shared AXI clock/reset metadata PASS, исходные XPR/BD hashes unchanged по launcher. FCLK3 6*4 vs factory 24*1 — совпадает произведение, не точная конфигурация. Сохранить FC, получить reports для полного delta review. Не повторять clock trial, не запускать прежние 50/25 MHz bitgen/route scripts, не программировать плату. SYNTHESIS/HARDWARE APPROVAL NO до соответствующих gates. Отдельное исследование NAND-independent boot (JTAG/SD) не меняет порядок EBAZ-28.2R.

[План NAND-independent boot](../../docs/EBAZ4205_NAND_INDEPENDENT_BOOT_PLAN_RU.md).

## EBAZ-28.2R — full FC evidence review / SYNTHESIS ONLY APPROVAL

14.12.2026. Получен EBAZ28_FactoryClock_PASS.zip (45507 bytes, SHA-256 28b9d1b714bd3e4c9ce9ce46bffb319da3d4963fc3b1840ce5b45341e3b00be6). Независимая проверка Python zipfile.testzip: OK, 14 members. Tcl splitlist: 878 уникальных CONFIG ключей в каждом snapshot, before равен source_evidence/ps7_after. Независимый diff совпал с обоими отчётами строка в строку: 16 after set, 17 after validate; 861 unchanged. Reviewed after_validate SHA-256 ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73. Изменения: ACT_FPGA0/3 freq, CLK0/3_FREQ, FCLK0/3 divisors, FPGA0/3 requested freq, IO PLL FDIV/frequency, GP0 frequency, PCAP/SDIO/SMC/UART dividers. Не обнаружено иных изменений CONFIG; физическая PS7/DDR/MIO equivalence НЕ доказана. FCLK3 6*4 не идентичен 24*1, только частота. Допуск исключительно к offline synthesis, не route/bitgen/hardware.

**Единый корень C:\E28 по решению владельца.** Не создавать FACTORY_125/JTAG_50 как отдельные root dirs, не перемещать старые проекты. Различать направления manifest, префиксами и exact source/clock/hash gates. ZIP отчётов также сохранять в C:\E28, чтобы архивировать весь корень после завершения. Репозиторий C:\GitHub\EBAZ4205 — отдельный checkout скриптов/документов, не рабочие Vivado проекты.

Следующий запуск: `Start-Factory125-Synthesis.ps1 -Source "C:\E28\FC_20261214_045703_208"`. Новый SY125_...; автоматический ZIP SY125_..._Reports.zip рядом в C:\E28 (DCP хранится в reports исходного запуска). Проверяются hash reviewed snapshot, полный CONFIG при reopen/revalidate, FCLK0/3 и shared AXI/reset, отсутствие внешних исходников/каталогов runs кроме reference XDC, копия XPR/BD, принудительная регенерация IP и новый synthesis run. Только после проверки фактического синтеза и отчётов — отдельный новый route/bitstream flow 8/24 ns. Скрипты подготовлены, ещё не запускались в Vivado. HARDWARE APPROVAL NO.

## EBAZ-28.2R — 14.12.2026: FACTORY_125 SYNTHESIS PASS / ROUTE ONLY APPROVAL

Получен архив SY125_20261214_140645_736_Reports.zip; проверен фактический файл Python zipfile.testzip: OK, 17 файлов, 53584 bytes, SHA-256 `9afcac363061f942a7d0ba457517ce53f421a6da0708fdc754c37579265ab3e6`. Паспорт branch=FACTORY_125, source=C:\E28\FC_20261214_045703_208, work=C:\E28\SY125_20261214_140645_736. Reviewed snapshot, reopened и revalidated содержат 878 строк, их SHA-256 одинаков: ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73; diff files пустые. В журнале actual snapshot/AXI/reset/IP regeneration gates PASS, synth_1 100%, 41 Infos/26 Warnings/0 Critical Warnings/0 Errors, открыты четыре IP DCP из SY125, clock 8/24 ns, LED W14/W13 LVCMOS33, записан reports/ebaz28_synth_private.dcp, EBAZ28_FACTORY125_SYNTH_ONLY_COMPLETE, Vivado 14:06:50–14:12:55. Launcher exit code и бинарный DCP не входят в ZIP; завершение подтверждено журналом, не независимым чтением DCP. LUT568 (502 logic, 66 SRL), FF672, BRAM/DSP0. WNS +2.272 ns/TNS0/0 of 1398, WHS +0.045/THS0/0 of 1398, WPWS +3.020/TPWS0/0 of 718. Worst data path 5.487 ns (logic 2.411, estimated route 3.076, 8 levels). Check timing: no_clock0, unconstrained_internal_endpoints20 all ENET0 constant-clock, no_output_delay2 LEDs; остальные категории 0. Не считать synthesis STA финальным. Ethernet пока отсутствует в PL.

**Открытый пункт OOC:** Timing 38-316 для ebaz28_axi_gpio/s_axi_aclk: OOC synthesis period 10 ns, top-level actual 8 ns. AMD UG896 Setting the Target Clock Period (https://docs.amd.com/r/2025.1-English/ug896-vivado-ip/Setting-the-Target-Clock-Period?contentId=MP5jAIpgLqeQijy7F~KDXg) объясняет потенциально отличающиеся результаты оптимизации OOC. Это не само по себе timing failure. Разрешить отдельный route-only опыт с текущим DCP без изменения constraints/waivers; до bitgen проверить routed setup/hold/pulse width, clocks, timing exceptions, unconstrained endpoints, DRC/methodology и обоснованность OOC mismatch. Если финальная STA не пройдёт либо останутся сомнения в корректности clock constraints, исправить OOC target и повторить синтез. Не скрывать предупреждение и не объявлять Ethernet/аппаратный PASS.

Следующий запуск: `Start-Factory125-Implementation.ps1 -Source "C:\E28\SY125_20261214_140645_736"`. Только новый RT125_... в C:\E28; автоматически RT125_..._Reports.zip туда же. Exact report hashes взяты из полученных ZIP bytes, проверяются source manifest/log/10 reports; DCP hash локально при копировании и сохранении исходника, не independently verified from archive. Проверить linked design без blackboxes, part, pins, 8/24 ns before/after route, no new constraints; DRC/methodology reports without waivers, routing flags, setup/hold; финальное review всех отчётов обязательно. По возможности копируются GPIO OOC XDC для диагностики, не модифицируются. Скрипты опубликованы, новый Vivado запуск PENDING. BITSTREAM/HARDWARE APPROVAL NO. Не использовать старые 50/25 MHz flow или их hashes.
