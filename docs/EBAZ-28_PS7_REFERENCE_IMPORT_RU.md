# EBAZ-28.2 — импорт опорных настроек PS7 (2026-12-12)

Продолжение EBAZ-25/28, не новая программа. Восстановление исходников EBAZ-19/28 подтверждено: все 26 файлов коммита 8fbd6b853ec6c209874128f28f9cfab03625028c совпали с резервным комплектом. Три приватных архива на Google Диске сверены с SHA256SUMS.txt; исходный полный mtd6 до очистки пока не найден. Приватные данные и ссылки на них не публикуются.

## Цель текущего шага

Восстановить воспроизводимый **кандидат**, а не объявить доверенный PS7 baseline без сверки с реально работающей платой. Используется [KeitetsuWorks/EBAZ4205](https://github.com/KeitetsuWorks/EBAZ4205/tree/e72fd06a69686596ef210c8cc1d8a0ea071180e1), Vivado 2021.2, MIT License (Copyright (c) 2021 Keitetsu). Скрипт скачивает неизменяемый revision и LICENSE, проверяет Git blob SHA обоих файлов. Из исходного Tcl извлекаются только 370 уникальных CONFIG.PCW_* пар; сторонний Tcl не исполняется.

Кандидат: DDR3 16 bit / 2048 Mbit / верхний адрес 0x0FFFFFFF; UART1 MIO 24–25 (аппаратный UART, не номер ttyPS); NAND MIO, SDIO0 MIO 40–45, GEM0 EMIO, FCLK0 50 MHz. **M_AXI_GP0 выключен в исходном проекте**, поэтому не запускать существующий build_existing_ps7.tcl на этой стадии. Включение GP0 будет отдельным контролируемым изменением после сверки.

## Запуск

На Windows с Vivado из корня репозитория запустить:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\hardware\ebaz28-axi-gpio\Start-PS7-Reference.ps1 -VivadoPath 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat'
```

Каталог создаётся вне публичного репозитория. Результаты: reference-vivado.log, ps7_reference_requested.tcllist, ps7_reference_actual.tcllist, ps7_reference_differences.tcllist, отдельные .xpr/.bd, оригинал и лицензия. Строковые различия могут включать нормализацию значений в новой версии Vivado; их следует изучить. Проект не является полным BD: не подключены остальные интерфейсы, не выполняется validate_bd_design, synth, route, bitstream или аппаратная загрузка. Ошибка импорта останавливает сценарий. Никаких записей NAND или горячего PCAP.

Проверено до публикации: извлечение и уникальность 370 пар из закреплённого upstream Tcl отдельным анализатором; Tcl parse_only на синтетической 370-парной структуре с многострочным значением. PowerShell и Vivado 2025.2.1 в инструментальной среде отсутствуют; реальный импорт и hardware equivalence PENDING. Следующий рубеж: фактический Vivado log и аудит DDR/MIO/clock до включения GP0 и интеграции AXI GPIO.

## Фактический результат импорта — 12.12.2026

Запуск на Windows с Vivado v2025.2.1 (SW Build 6403652, IP Build 6403511), исходники EBAZ-28 на коммите 35278479deb1aaf17ee45857fe540e0a4cd67d1d. По представленному выводу консоли:

- `REFERENCE_BLOB_OK=8c4ba8116e9f9e58e8aeff3760a5a23ab36bf774` (upstream Tcl).
- `REFERENCE_BLOB_OK=7cf3def7123e188bab2a1b14b60c20566f343620` (MIT License).
- `EBAZ28_PS7_REFERENCE_PARSE_PASS 370 properties (REFERENCE ONLY)`.
- Проект для XC7Z010CLG400-1, BD `ps7_reference_bd` и IP processing_system7:5.5 созданы; DDR и FIXED_IO выведены наружу, BD сохранён.
- `REFERENCE_STRING_DIFFERENCES=2`: 368 из 370 запрошенных значений совпали строково. Содержание двух различий пока не представлено.
- `EBAZ28_PS7_REFERENCE_IMPORTED_OFFLINE_ONLY`: импорт завершён без ошибки; проверка BD, синтез, реализация и программирование платы не проводились.

Vivado предупредил о длине пути проекта (>80 символов). Для дальнейших сборок предпочтителен короткий рабочий путь, например `C:\E28`; текущий импорт из-за этого не повторять.

Следующий контроль: прочитать `ps7_reference_differences.tcllist` и оценить два расхождения. До анализа не включать GP0 и не считать конфигурацию физически эквивалентной заводской. Аппаратный PASS, проверка DDR/MIO/clock относительно платы, интеграция AXI GPIO остаются PENDING. Заводская NAND и работающая Linux не изменены этим сценарием.

## Продолжение EBAZ-28.2 — диагностика и узкое исправление (12.12.2026)

По представленным журналам Vivado: 2 исходных расхождения — только начальный пробел в двух картах MIO (54/54 назначения в каждой совпадают). Повторное открытие и изолированное включение GP0 прошли контроль после исправления строкового сравнения. Интеграция AXI GPIO создала BD и адрес 0x41200000/64 KiB, но остановилась на сравнении PS7 перед HDL wrapper. Диагностика сохранённого BD в 09:08:33–09:08:56 по локальным часам хоста вывела ровно `PS7_DELTA CONFIG.PCW_M_AXI_GP0_FREQMHZ 10 50`, `PS7_DELTA_COUNT=1` и `EBAZ28_SAVED_BD_INSPECTION_COMPLETE`. FCLK0/проверенные AXI clock metadata — 50 MHz; GPIO width 2, All Outputs=1, DOUT default=0x00000003, TRI default отображается 0xFFFFFFFF, dual=0, interrupts=0. Внешний и вспомогательный сбросы active-low, debug reset active-high; последние два входа прежде не были подключены.

Исправление: только в импортированном reference flow разрешён ровно переход GP0 10→50 (или уже неизменное 50) при проверке общей сети и metadata 50 MHz. Другие CONFIG-изменения запрещены; отдельный build_existing по умолчанию сохраняет строгий контроль. Не записываем недоступные C_TRI_DEFAULT и C_EXT_RESET_HIGH; aux_reset_in=1, mb_debug_sys_rst=0, dcm_locked=1. После validate проверяем фактические полярности, reset/clock сети и настройки IP. GPIO остаётся All Outputs, MMIO-тест теперь пишет DATA без TRI. Ссылки: AMD PG144 https://docs.amd.com/r/en-US/pg144-axi-gpio/User-Parameters и PG164 Processor System Reset. 13 автономных тестов guard выполнены в Tcl; полный исправленный Vivado-прогон и аппаратная проверка не выполнены. Не переписывать NAND и не программировать PL.

Следующий запуск: новая копия сохранённого исходного PS7 через `Start-GP0-Reference.ps1` с параметром `-Source` (каталог исходного импортированного кандидата). Ожидаемые метки: EBAZ28_REFERENCE_REOPEN_MATCH_PASS, EBAZ28_GP0_ONLY_CHANGE_PASS, EBAZ28_GPIO_RESET_CLOCK_METADATA_PASS, EBAZ28_PS7_GPIO_DELTA_GATE_PASS, EBAZ28_BD_WRAPPER_CREATED_OFFLINE_ONLY, EBAZ28_BD_ONLY_COMPLETE. Любой STOP анализируется по журналу; не переходить к синтезу без проверки результата.

## Автономная проверка исправленного коммита 83b98fda

В Linux-контейнере выполнены `tclsh test_ps7_gpio_guard.tcl` и `sh run_offline_tests.sh`. Перед запуском проверено совпадение Git blob SHA-1 четырёх тестируемых файлов с коммитом:

- ps7_gpio_guard.tcl: 928a602b6d5ef41ca57335d6e76724a0961d8c0e
- test_ps7_gpio_guard.tcl: 85633f8ff988c15cc2a5cab4126fc99f03dfb604
- ebaz28_gpio_reg.c: e093e1cce35d8720588e6c1aaa93cd424435ebb7
- run_offline_tests.sh: d98eba03d631dd42ce812ca8a838e6d031460e71

Фактические результаты:

```
EBAZ28_PS7_GPIO_GUARD_TEST_PASS (13 tests; pure Tcl, no Vivado)
EBAZ28_MMIO_MOCK_TEST_PASS (NO HARDWARE ACCESSED)
EBAZ28_MMIO_OFFLINE_TESTS_PASS (NO HARDWARE ACCESSED)
```

Дополнительно 42/42 текстовых проверок содержимого файлов репозитория выполнены независимым анализом: интерфейсный контракт, защита PS7, режим bd_only, отсутствие команд программирования и записи NAND. Это не запуск Python-тестов репозитория, не Vivado-валидация. PowerShell/Vivado в контейнере недоступны; новый сценарий запуска и блок-схема должны быть проверены на Windows-хосте. Синтез, route, bitstream, холодная загрузка, реальные LED и аппаратная эквивалентность PS7 остаются PENDING.

Уточнение решения проекта: майнинговое ПО уже удалено из работающей NAND Linux в EBAZ-14/17–19 (см. ROADMAP.md). После верификации собственной полной загрузочной цепочки, устойчивой работы и независимого восстановления отказаться от оставшихся унаследованных компонентов и ненужных заводских архивов. До этого сохранять необходимый recovery; на текущем шаге ничего не удалять и не прошивать.

## EBAZ-28.2 — контроль общей тактовой сети (12.12.2026, 13:58–13:59)

Фактический новый прогон Vivado 2025.2.1 (Windows): `validate_bd_design` завершён; BD сохранён; все семь тактовых пинов прошли проверку общей сети; FCLK0 и M_AXI_GP0_ACLK сообщили 50000000 Hz. Проверочный Tcl остановился на пустом CONFIG.FREQ_HZ у входа ebaz28_axi_interconnect/ACLK. Это не измерение частоты и не доказательство неисправности AXI. Следующие проверки reset/IP/PS7 delta и wrapper в этом запуске ещё не выполнены. Код выхода 1.

AMD UG994 (2025.2), Common Internal Bus Interfaces: FREQ_HZ обязателен для выходных clocks, а не для каждого входа (https://docs.amd.com/r/2025.2-English/ug994-vivado-ip-subsystems/Common-Internal-Bus-Interfaces). PG059, Clocking: общая сеть источника для crossbar/SI/MI означает отсутствие необходимости преобразования домена тактирования (https://docs.amd.com/r/en-US/pg059-axi-interconnect/Clocking).

Исправление касается только проверяющего кода: обязательны существование пинов, одна общая сеть, FCLK0 как выход с положительной частотой, все остальные как входы; любое явное несовпадение FREQ_HZ — STOP. Пустое значение входа отдельно помечается INPUT_METADATA_ABSENT, частота выводится как INHERITED_FROM_NET, не как считанное значение. Для опорного проекта последующий контроль 50 MHz и строгий контроль PS7 не меняются; проверки reset и IP также не ослаблены. Новая отметка EBAZ28_CLOCK_SHARED_NET_PASS — проверка топологии BD и доступных метаданных, не STA/аппаратная проверка.

Автономно реально выполнено `tclsh test_gpio_clock_guard.tcl`: 15/15 PASS на mock BD, в том числе наблюдавшийся пустой ACLK, отсутствующая метаинформация, несовпадение частоты, отсутствующий пин/нет/другая сеть, неправильное направление и недействительная частота источника. Проверенные Git blob SHA-1: gpio_clock_guard.tcl b1e06bcd3a7e63eeb28794d1a948022314877ed3; test_gpio_clock_guard.tcl f0480e0c4596b3169edbbd0c9d16217a8a2c047a. Реальный повторный Vivado-прогон PENDING. INFO об xlconstant и предупреждение GPIO override остаются отдельными задачами совместимости/воспроизводимости; это не причина текущего STOP.

Работаем с очищенной NAND Linux (EBAZ-14, EBAZ-19, EBAZ-20), не повторяем удаление майнера. Заводская PL и унаследованная загрузочная цепочка остаются до проверенной собственной замены. Новый запуск — только BD-only, из новой копии неизменённого reference PS7.

## EBAZ-28.2 — BD ONLY PASS (12.12.2026)

Владелец представил заключительные строки журнала реального Vivado 2025.2.1 после обновления проверки clock metadata (коммит 2fae0bd):

```
EBAZ28_BD_ONLY_COMPLETE (NO SYNTHESIS/ROUTE/BITSTREAM/DEVICE PROGRAMMING)
INFO: [Common 17-206] Exiting Vivado at Sat Dec 12 14:06:18 2026...
REPORTS: C:\E28\GP0_20261212_140442_276\reports
VIVADO EXIT CODE: 0
```

Это подтверждает успешное окончание BD-only сценария и, по порядку команд в проверенном исходнике, прохождение предыдущих gates и создание HDL wrapper. Полный журнал и сами .xpr/.bd/.tcllist с хоста ещё не получены. Не считать результат физической проверкой DDR/MIO, синтезом, STA или готовой прошивкой. Предыдущий успешный каталог не изменять.

### Следующий рубеж: SYNTH ONLY

```powershell
Set-Location C:\GitHub\EBAZ4205
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw 'Git pull failed' }
pwsh -NoProfile -ExecutionPolicy Bypass -File .\hardware\ebaz28-axi-gpio\Start-Synthesis.ps1 -Source 'C:\E28\GP0_20261212_140442_276'
```

Новый launcher проверяет фактические строки PASS исходного журнала, копирует проект и evidence в новый SY-каталог, сверяет SHA256 .xpr/.bd. Tcl проверяет target part, top, наличие BD и wrapper в копии, LED XDC, запускает только synth_1, проверяет PROGRESS/STATUS, открывает синтезированный netlist и проверяет два LED output. Сохраняет utilization, clocks, IO, предварительный timing, check_timing и частный DCP. Команды Vivado Project Mode: AMD UG939 (2025.2), UG904 (2025.2). Синтез не равен timing closure; не запускать implementation до отдельного анализа.

Автономно в Linux tclsh выполнены 6/6 проверок guard статуса synth_1 (успешный статус и пять отрицательных вариантов). Git blob SHA-1: synth_saved_gpio_bd.tcl 7f11812aa08f2d1a6a0b1a4bfbc347bc84c7fc9e; test_synth_saved_gpio_bd.tcl 4513fad98e18c34813141b29036297809dab9b60. PowerShell и Vivado не доступны в контейнере; полный новый launcher и Vivado-прогон не проверены. Ожидается EBAZ28_SYNTH_ONLY_COMPLETE, код 0. Отчёты и DCP не публиковать автоматически.

## EBAZ-28.2 — SYNTH ONLY PASS (12.12.2026, 18:25:36)

Источник: полный 493-строчный вывод PowerShell/Vivado, представленный владельцем. Фактически загружен коммит 8b91268, успешно запущен Start-Synthesis.ps1 с копией BD PASS. Vivado 2025.2.1, SW Build 6403652, target xc7z010clg400-1, top ps7_reference_bd_wrapper. Сеанс 18:19:43–18:25:36 по часам Windows (5 min 53 s); wait_on_runs 4 min 56 s; собственно верхнеуровневый synth_design 1 min 13 s, peak memory 2021.820 MB. Vivado сообщает checksum a63f80b6 (не SHA-256 файла).

```
EBAZ28_SYNTH_INPUT_GATE_PASS (EXISTING COPIED BD)
Synth Design complete | Checksum: a63f80b6
41 Infos, 25 Warnings, 0 Critical Warnings and 0 Errors encountered.
synth_design completed successfully
EBAZ28_SYNTH_RUN_STATUS 100% {synth_design Complete!}
EBAZ28_SYNTH_LED_PORT {ebaz28_led_o[0]} W14 LVCMOS33
EBAZ28_SYNTH_LED_PORT {ebaz28_led_o[1]} W13 LVCMOS33
EBAZ28_SYNTH_ONLY_COMPLETE (NO IMPLEMENTATION/BITSTREAM/DEVICE PROGRAMMING)
VIVADO EXIT CODE: 0
```

Рабочая копия: `C:\E28\SY_20261212_181940_411`. Сохранены верхнеуровневый DCP и частный объединённый checkpoint `reports/ebaz28_synth_private.dcp`. В журнале верхнего уровня показаны четыре blackbox/stub для IP, отдельно синтезируемых в OOC: PS7, AXI GPIO, AXI Protocol Converter, Processor System Reset. При open_run все четыре соответствующих DCP прочитаны (Project 1-454). Это основание не считать исходный список stub ошибкой синтеза, но отсутствие оставшихся unresolved black boxes необходимо проверить по объединённому netlist перед route.

Открытые предупреждения:
- Board 49-26 и Project 1-5713 — сторонние board definitions / отсутствие выбранного board part; точный device part установлен и synth PASS.
- Project 1-5698 — рекомендация миграции двух xlconstant на inline HDL, не менять уже синтезированную схему без отдельной причины.
- Synth 8-7071/8-7023 — неиспользуемые выходы EMIO Ethernet, GPIO, FCLK3, reset и AXI PROT; минимальная тестовая PL не содержит Ethernet и остальных функций BSP. Их не считать готовыми.
- Synth 8-7129 — ACLK/ARESETN и M00_ACLK/M00_ARESETN без нагрузки либо не подключены на уровне оптимизированной иерархии. BD clock connectivity ранее PASS, но требуется сопоставление с объединённым netlist, clocks и timing; нельзя считать все предупреждения автоматически безвредными.
- Project 1-236 — PACKAGE_PIN/IOSTANDARD implementation-specific, загружены при open_run. Свойства W14/W13 LVCMOS33 подтверждены, физический bank voltage/ревизия ещё нет.
- LED XDC в скопированном проекте ссылается на файл репозитория, а не на самостоятельную локальную копию; перед implementation закрепить его идентичность и не допустить случайного изменения XDC. Не изменять успешный SY-проект.
- Нулевые ошибки относятся к верхнеуровневому синтезу, не к DRC/STA или аппаратуре. Четыре warning в строке Synthesis finished — отдельная внутренняя сводка; итог процесса — 25 warnings. Не смешивать счётчики.

Следующий контрольный шаг — анализ фактических пяти отчётов из SY/reports: synth_utilization.rpt, synth_clocks.rpt, synth_io.rpt, synth_timing_summary.rpt, synth_check_timing.rpt. Их содержание ещё не передано; потребление LUT/FF, slack, unconstrained paths и окончательный timing closure неизвестны. В частности, строки Part Resources (DSPs 80, BRAMs 120) не являются использованием проектом. После отчётов проверить состав объединённого netlist и подготовить отдельный route-only запуск из неизменённой синтезированной контрольной точки. Implementation, bitstream, programming, cold boot, DDR/MIO equivalence to real board, NAND writes — не выполнены в этом эксперименте. Рабочая NAND Linux уже очищена на EBAZ-14/17–19.

## EBAZ-28.2 — проверка пяти отчётов синтеза, 12.12.2026

**REVIEW PASS FOR OFFLINE IMPLEMENTATION ONLY.** Источник: EBAZ28_Synthesis_Reports.zip, SHA-256 939ea1ff30b8ac85b6254da7f7ddc96cb2bc6b84a6f7f47449012224a8dda4d6, пять отчётов SY_20261212_181940_411. Индивидуальные SHA-256 закреплены в Start-Implementation.ps1. Приватный архив и DCP не публикуются.

| Ресурс | Использовано | Доступно | Доля |
|---|---:|---:|---:|
| LUT | 568 | 17600 | 3.23% |
| FF | 672 | 35200 | 1.91% |
| BRAM36 / BRAM18 | 0 / 0 | 60 / 120 (альтернативные единицы) | 0% |
| DSP | 0 | 80 | 0% |

Отчёт utilization: 502 logic LUT, 66 SRL, LUTRAM 0. PS7 PL interface 89 LUT/22 FF; AXI Interconnect/protocol converter 421 LUT/562 FF; остаток 58 LUT/88 FF не детализирован. Доступные ресурсы — AMD UG585, DS190. Не считать ресурсы PL интерфейса PS7 реализацией ARM-ядер.

Clocks: clk_fpga_0 20 ns/50 MHz; clk_fpga_3 40 ns/25 MHz (нет setup/hold paths, один pulse-width endpoint). Timing: WNS +14.095 ns, TNS 0, WHS +0.045 ns, THS 0, WPWS +9.020 ns, TPWS 0, 1398 setup/hold и 718 pulse-width endpoints. Worst setup data path 5.487 ns (logic 2.411 ns, estimated route 3.076 ns), 8 logic levels. Hold margin 45 ps — проверить после route, не считать это пределом ресурсов или максимальной частоты.

IO: W14 bit0, W13 bit1, bank 34 HR, LVCMOS33, output, drive 12 mA, slew SLOW, FIXED. Это properties проекта, не физические измерения; до программирования проверить ревизию, разводку LED и VCCO.

check_timing: 20 unconstrained_internal_endpoints ENET0 GMII TX/RX вследствие constant clock, 0 иных внутренних pins без max delay; 2 no_output_delay только асинхронные LED. no_clock/multiple_clock/loops/generated_clocks = 0. Не маскировать фиктивными output delays или broad false_path. Повторно проверить после route. Ethernet новой PL — отдельный этап EBAZ-28.3; сеть действующей очищенной NAND Linux с заводской PL не меняется. Никаких аппаратных изменений на этом шаге.

### Следующий шаг

Start-Implementation.ps1 -Source C:\E28\SY_20261212_181940_411 сверяет SHA-256 пяти отчётов и marker synth PASS, копирует только DCP и evidence в новый RT-каталог, сверяет SHA-256 DCP-копии. Сам исходный DCP не передавался для независимой проверки; его provenance полностью не доказан. Non-project open_checkpoint: проверка отсутствия blackbox, part, W13/W14, LVCMOS33, clocks 20/40 ns; без изменения constraints. opt_design -> place_design -> route_design, placed/routed candidate DCP, 10 отчётов. Автоматические gates: fully placed/routed, no routing errors, no DRC error/critical warning, constrained setup/hold worst slack >=0. Полный review pulse-width, clock groups, unconstrained endpoints, methodology обязателен. Candidate DCP не является выпуском.

Документация команд: AMD UG835 Vivado 2025.2 report_route_status (https://docs.amd.com/r/2025.2-English/ug835-vivado-tcl-commands/report_route_status), open_checkpoint и get_timing_paths.

В контейнере выполнены 12/12 чистых Tcl тестов route flags и slack; Git blob SHA-1: route_guard.tcl 1b08e6f3fe51529cb28797b29c99c40150e483b2; test_route_guards.tcl e8a0f1eae6249c2b4f2bcebd8da24f60b7abd4a7. Vivado и PowerShell здесь отсутствуют; launcher, Vivado API и реальный route пока не испытаны. Ожидается EBAZ28_ROUTE_ONLY_COMPLETE, exit 0. Не генерировать bitstream, не подключаться к плате, не менять NAND или очищенную Linux.

### Видео эксперимента

[EBAZ-28.2 — синтез успешно завершён!](https://youtu.be/5oZD_J23I3o) — опубликованная владельцем демонстрация этапа SYNTH ONLY и анализа отчётов. Ссылка не подтверждает прохождение Implementation или аппаратных испытаний.

## EBAZ-28.2 — ROUTE ONLY PRELIMINARY PASS (13.12.2026, 18:35:03)

Источник: представленный владельцем текстовый вывод Vivado, 755 строк, 39997 байт, SHA-256 `39360bdb761e52d7c924f3f283bd51348642f85d0e5b162cbf2bde6550341639`. Это хеш присланного текста, не хеш полного исходного route.log или DCP. В журнале подтверждено исполнение опубликованного route-only сценария из копии DCP; исходный DCP прочитан, netlist и constraints восстановлены. Vivado 2025.2.1 build 6403652; xc7z010clg400-1. Рабочий каталог `C:\E28\RT_20261213_183307_461`.

```
EBAZ28_ROUTE_INPUT_GATE_PASS (LINKED DCP, NO NEW CONSTRAINTS)
opt_design completed successfully
place_design completed successfully
route_design completed successfully
EBAZ28_UNRESOLVED_BLACKBOX_COUNT 0
EBAZ28_ROUTE_LED_PORT {ebaz28_led_o[0]} W14 LVCMOS33
EBAZ28_ROUTE_LED_PORT {ebaz28_led_o[1]} W13 LVCMOS33
EBAZ28_ROUTE_CLOCK clk_fpga_0 20.000
EBAZ28_ROUTE_CLOCK clk_fpga_3 40.000
EBAZ28_ROUTE_FLAGS 1 1 0
EBAZ28_ROUTE_BLOCKING_DRC_COUNT 0
EBAZ28_ROUTE_WORST_SLACK setup 12.385
EBAZ28_ROUTE_WORST_SLACK hold 0.050
EBAZ28_ROUTE_ONLY_COMPLETE (PRELIMINARY GATES PASS; NO BITSTREAM OR PROGRAMMING)
STOP FOR REVIEW: pulse width, timing groups, unconstrained endpoints, DRC/methodology, physical board constraints
VIVADO EXIT CODE: 0
```

По фактическому журналу: open_checkpoint elapsed 42 s, opt_design 9 s, place_design 9 s, route_design 23.838 s. Peak memory 2065.465 MB в ходе implementation. opt_design Retarget создал 4 cells и удалил 29, constant propagation удалил 30, Sweep удалил 234; LUT combining при placement удалил 6 cells. Эти операции нельзя приравнивать к итоговому количеству LUT/FF. Итоговый utilization необходимо прочитать из отчёта.

| Параметр | Synthesis | После route |
|---|---:|---:|
| Worst constrained setup slack (ns) | +14.095 | +12.385 |
| Worst constrained hold slack (ns) | +0.045 | +0.050 |
| WPWS (ns) | +9.020 | PENDING report |
| LUT/FF | 568/672 | PENDING report |

В начале route WHS = -0.147 ns, THS = -12.687 ns; после Post Hold Fix router estimate WHS = +0.049 ns, THS = 0, WNS = +12.380 ns, TNS = 0. Отдельно полученные после route worst constrained paths slack +12.385/+0.050 ns не смешивать с оценками маршрутизатора. Окончательный STA signoff ещё не выполнен. Router завершил работу с 0 failed nets, 0 unrouted nets, 0 partially routed nets, 0 node overlaps. Global Vertical Routing Utilization 0.263936%, Global Horizontal 0.444853% (не доли LUT/FF). `opt_design`, `place_design`, `route_design` сообщают 0 errors/critical warnings. Отдельный report_clock_interaction вывел Timing 38-164 о нескольких clocks; это не подтверждает наличие междоменных путей или CDC ошибки. Проверить отчёт. Отсутствие BlackBox подтверждено до и после route; DRC gate не выявил блокирующих нарушений.

Созданы `reports/ebaz28_placed_private.dcp` и `reports/ebaz28_routed_candidate.dcp`. DCP не передавался для независимой проверки; не публиковать автоматически. Сохранить исходные GP0 и SY копии, новый RT каталог и SHA-256 input DCP, не изменять constraints и не повторять route без причины.

Следующая операция — получить десять post-route отчётов:
`route_status.rpt`, `route_utilization.rpt`, `route_utilization_hier.rpt`, `route_clocks.rpt`, `route_io.rpt`, `route_drc.rpt`, `route_methodology.rpt`, `route_timing_summary.rpt`, `route_check_timing.rpt`, `route_clock_interaction.rpt`. Проверить полноту timing (setup/hold/pulse width), unconstrained endpoints, clock interaction, DRC и methodology; отдельно проследить судьбу 20 ENET0 endpoints и двух асинхронных LED no_output_delay из отчётов synthesis. Из текущего лога их post-route число не выводится. Положительные slack относятся только к constrained paths. Никаких искусственных false_path для скрытия замечаний. До решения о bitstream — проверка физических выводов/банка, PS7/DDR/MIO и отдельно проверенный recovery. Bitstream, новая загрузочная цепочка, DTB и управление LED физически не проверены. Рабочая NAND и очищенная Linux остаются неизменными.

## EBAZ-28.2 — POST-ROUTE REPORT REVIEW PASS (13.12.2026)

Источник: EBAZ28_Implementation_Reports.zip, 17319 bytes, SHA-256 `060f6473b517dc1ae4925550798853d7ae0e85b614c8e56081af91997b085e91`. Прочитаны все десять отчётов; индивидуальные SHA-256 закреплены в Start-Bitstream-Candidate.ps1. Отчёты и DCP не публикуются автоматически.

| Resource | Synth | Route | Available | Route utilization |
|---|---:|---:|---:|---:|
| LUT | 568 | 426 | 17600 | 2.42% |
| FF | 672 | 543 | 35200 | 1.54% |
| SRL | 66 | 60 | included in LUT | |
| Slice | | 183 | 4400 | 4.16% |
| BRAM36 | 0 | 0 | 60 | 0% |
| DSP | 0 | 0 | 80 | 0% |
| Bonded IOB (PL) | | 2 | 100 | 2.00% |
| BUFGCTRL | | 1 | 32 | 3.13% |

LUT reduction 25%, FF reduction 19.2%; 366 logic LUT, 60 SRL, zero LUTRAM. Hierarchical utilization: AXI protocol converter 370 LUT, 466 FF; remaining 56 LUT/77 FF. Report notes cross-hierarchy LUT combining; no separate GPIO resource number inferred. 130 fixed bonded IOPADs belong to PS-related fixed IO/DDR, not exhaustion of PL IOB. Black Boxes table empty, four instantiated IP netlists retained.

Route status: 2495 logical nets, 1453 internally routed/not needing routing, 1042 routable and fully routed, 0 nets with routing errors. Default DRC ruledeck checks found 0; methodology checks found exactly 2 TIMING-18 Warning, both LED outputs.

| Timing | Worst slack (ns) | Total violation (ns) | Failing endpoints | Total endpoints |
|---|---:|---:|---:|---:|
| Setup | 12.385 | 0.000 | 0 | 1193 |
| Hold | 0.050 | 0.000 | 0 | 1193 |
| Pulse width | 9.020 | 0.000 | 0 | 608 |

All user specified timing constraints are met. Worst setup data path 7.265 ns = 2.518 logic + 4.747 route, 7 logic levels, intra-clock clk_fpga_0; 20 ns period. No timing limit inferred for complete future BSP. Clock report: clk_fpga_0 50 MHz, clk_fpga_3 25 MHz; clock interaction only clk_fpga_0->clk_fpga_0 Clean/Timed, 1193 endpoints; no inter-clock groups in report. check_timing: all 12 categories zero except no_output_delay=2 (ebaz28_led_o[0], ebaz28_led_o[1]); prior 20 ENET0 unconstrained internal endpoints absent after optimization. No artificial exceptions added; asynchronous LED indication does not have an external receiving clock; two TIMING-18 retained and accepted only for the minimal candidate. Full board/boot function not proven by STA.

route_io: W14 bit0, W13 bit1, HR bank 34, LVCMOS33, drive 12mA, SLOW, FIXED; actual board VCCO, wiring, polarity, and revision not measured by Vivado. EBAZ-21 and verification matrix mark these as reference, not hardware PASS.

### Next gate: offline bitstream candidate only

Explicit separation of stages: after successful report review, allow generation of a private .bit file without a board, without modifying DCP/constraints, and without programming. This is not a verified bitstream release and does not remove any board/PS7/DDR/MIO/recovery gate before approval for loading. User must explicitly specify -OfflineCandidateOnly. No BIN conversion, boot image or NAND operation. Existing working NAND/PL untouched.

Launcher checks original route PASS marker, SHA-256 of all ten source reports and copied evidence, SHA-256 of copied DCP vs original, and preserves original DCP. The original DCP has not been independently received; reopened design/report checks are required. Tcl reopens copy, checks part/blackboxes/LED/clock/route flags, regenerates DRC (no waivers), methodology (no waivers), timing summary/check_timing. Guard is deliberately specific to the reviewed candidate and requires exactly the reviewed timing row, all expected timing check counts, two identified LED methodology warnings and zero DRC. Any change or report format discrepancy stops for analysis, not a generic parser. Uses write_bitstream only, not hardware manager. Output ebaz28_gpio_OFFLINE_ONLY.bit and manifest SHA-256/size, HARDWARE_APPROVAL=NO. No bitstream currently generated in this chat.

Autonomous actual Tcl tests in container: 12/12 PASS on four real extracted report texts plus 11 negative mutations, tested blob SHA-1 bitstream_report_guard.tcl `59347a0fa7da625cf0e34f1f569a04785cffff84`, test_bitstream_report_guard.tcl `4fee8957b79302ceaafcb158a2bdd8ec050051fc`. This is not a real Vivado invocation or PowerShell integration test. Commands checked against AMD UG835 2025.2 write_bitstream and report_methodology. New launcher/Tcl integration and actual bitstream output PENDING.

```powershell
Set-Location C:\GitHub\EBAZ4205
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw "Git pull failed" }
pwsh -NoProfile -ExecutionPolicy Bypass -File .\hardware\ebaz28-axi-gpio\Start-Bitstream-Candidate.ps1 -Source "C:\E28\RT_20261213_183307_461" -OfflineCandidateOnly
```

Before board trial: verify W13/W14, bank voltage and revision; verify compatibility of existing PS init/GP0 and DDR/MIO against real board; verify PS UART and cold rollback (historical EBAZ-19 RAM rescue is evidence but not a fresh test); prepare separate test DTB disabling unavailable GEM/EMIO, BRAM and UARTLite, safe cooling, address/driver contract. Do not use hot PCAP or change NAND. EBAZ-28.3 Ethernet restoration follows the agreed minimal GPIO test. 

## EBAZ-28.2 — BITSTREAM CANDIDATE PASS (13.12.2026, 18:47:03)

Источник: фактический вывод владельца (169 строк, 11168 bytes, SHA-256 текста `b26c83c735d2ddffde301a8623ba8d806cf7523a2525de0f105397730c87f219`). Vivado 2025.2.1 build 6403652. Успешное выполнение сценария Start-Bitstream-Candidate.ps1 / write_gpio_bitstream_candidate.tcl, опубликованного в коммите 80cd7cd. Открыта копия routed DCP, восстановлены физические данные и constraints, выполнены повторные report_drc/report_methodology без waivers, STA/check_timing. Guard подтвердил ранее проверенный набор результатов и два документированных LED TIMING-18. write_bitstream выполнил собственную DRC проверку (0 errors) и закончил без warnings/critical warnings/errors. Отдельно: отсутствие warnings относится к write_bitstream, не означает исчезновение двух methodology warnings.

```
EBAZ28_BIT_REPORT_GUARD_PASS (REVIEWED CANDIDATE ONLY)
EBAZ28_BIT_INPUT_GATE_PASS (NO DESIGN OR CONSTRAINT CHANGES)
INFO: [Vivado 12-1842] Bitgen Completed Successfully.
8 Infos, 0 Warnings, 0 Critical Warnings and 0 Errors encountered.
write_bitstream completed successfully
EBAZ28_BIT_FILE_BYTES 2083878
EBAZ28_BITSTREAM_CANDIDATE_COMPLETE (OFFLINE ONLY; NOT APPROVED FOR PROGRAMMING)
VIVADO EXIT CODE: 0
BITSTREAM SHA256: D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2
HARDWARE APPROVAL: NO
```

Файл: `C:\E28\BT_20261213_184556_475\reports\ebaz28_gpio_OFFLINE_ONLY.bit`. Размер 2083878 bytes. Сессия 18:45:58–18:47:03, 65 s; write_bitstream elapsed 18 s, peak memory 2100.102 MB. Хеш и размер сообщены локальным launcher, бинарный файл и DCP не получены для независимой проверки. Сохранить private BT, RT, SY, GP0 каталоги, candidate_manifest.txt и input_dcp_sha256.txt. Не публиковать бинарный артефакт автоматически. Это собственный минимальный PL candidate, не полная прошивка/BSP и не аппаратный PASS.

### Следующий рубеж: pre-hardware gate

Не повторять уже завершённую очистку NAND Linux, BD, синтез, route или bitgen. Исторический EBAZ-19.17 (05.11.2026) подтверждает фактическую UART/RAM-rescue загрузку с исходным PL; это не доказывает boot с новым PL. Сначала свежий read-only сеанс через физический PS UART с текущей рабочей платой: остановить штатный autoboot, снять version, bdinfo, printenv bootcmd nandboot bootargs kernel_load_address kernel_size devicetree_load_address devicetree_size ramdisk_load_address, help fpga/mmc/fatload/tftpboot/bootm/fdt. Не делать setenv/saveenv, nand write/erase, fpga load, обращения к будущему MMIO. После проверки обычный холодный возврат к действующей Linux и UART login; без изменений постоянной памяти. Локальные сведения U-Boot могут содержать адреса и идентификаторы; не публиковать приватные значения.

Перед отдельным разрешением на программирование остаются обязательными: подтверждение электрической совместимости W14/W13, VCCO bank34 и ревизии платы; безопасное охлаждение без factory PWM; сопоставление действующей PS7 DDR/MIO и GP0 с опорным кандидатом (внешний reference не равен физической верификации); проверка полной карты AXI; подготовка отдельного DTB с отключёнными отсутствующими UARTLite/BRAM/GEM0-EMIO, проверка kernel driver/изолированного raw GPIO workflow; безопасная RAM-only загрузка и cold rollback. Не выполнять hot PCAP из работающей Linux. Точный способ передачи/загрузки .bit либо преобразования формата выбирается только после сверки фактического U-Boot и загрузочной цепочки. Ethernet собственной PL остаётся EBAZ-28.3; сеть текущей очищенной NAND Linux с заводской PL не меняется.

## EBAZ-28.2H — штатный boot / UART baseline, 13.12.2026

Источник: представленный владельцем bootlog, 11503 bytes, SHA-256 `e959c94c7b77e304df6311cb3341cc66577d99616cd30dc1e1d558ceb2351322` (присланный текст, не дамп NAND). Дата относится к получению журнала; часы Linux в логе показывают 07.11.2026, фактическое системное время не подтверждено.

- U-Boot 2015.07 (28.06.2017), DRAM 256 MiB, NAND 128 MiB, zynq_sdhci:0. Сообщение `Hit 'd' to stop autoboot(eric): 0`; приглашение U-Boot не достигнуто. Выполнился штатный NAND boot.
- NAND read 0x2220000 length 0x300000 OK, factory .bit header top_ctrl / Vivado 2016.4, part 7z010clg400, 17.10.2017, payload 2083740 bytes. Это не наш .bit (2083878 bytes total file).
- Kernel NAND 0x300000 length 0x500000, DTB NAND 0x800000 length 0x20000; kernel checksum OK. Linux 4.6.0-xilinx; 2 CPUs brought up, ttyPS0 console, JFFS2 root device 31:6 mounted, runlevel 5, UART root prompt. SDHC 16GB partition 1 detected. GEM and IP101A/G driver probed; no DHCP lease in log; link was not ready at interface startup. No claim of fresh Ethernet connectivity PASS or physical memory stress test.
- Open warnings: spi_flash_probe failed, default U-Boot environment; four NAND bad blocks near end of device (no new bad-block trend established); rtc-pcf8563 write/probe error and no RTC device; invalid GPIO message; FAT mmcblk0p1 not properly unmounted; JFFS2 check_node_data wrong data CRC at 0x0168c170 (read 0xa2b5f43, calculated 0xb624558e). Earlier EBAZ-19 documented CRC issues on the old filesystem and a clean rebuilt image; this current notice must be investigated independently. Log alone does not identify an affected live file or show that the entire filesystem is damaged.

Fresh PS UART and normal boot confirmed with factory PL only. Separate cold rollback with new PL and all hardware approval gates remain PENDING. No new PL programming or NAND image writes recorded. First collect read-only dmesg/storage mount/MTD ECC statistics. No filesystem repair, erasure or write/flash experiments; retain historical backups. Then normal Linux reboot (not forced), press d during countdown, run the previously defined read-only U-Boot diagnostics. No need to recompile the bitstream or repeat EBAZ-19 cleanup. Ethernet restoration in our PL remains EBAZ-28.3.

## EBAZ-28.2H — интерактивный U-Boot и инвентаризация команд (13.12.2026)

Источник: фактический текст консоли, переданный владельцем в чате. Перехват autoboot клавишей d подтверждён приглашением zynq-uboot>. U-Boot 2015.07 (Jun 28 2017), Linaro GCC 5.4.1, baudrate 115200. bdinfo: DRAM bank start 0x00000000, size 0x10000000 (256 MiB), relocaddr 0x0FF29000, TLB 0x0FFF0000, ARM frequency 666 MHz, DDR frequency 533 MHz. Это показания действующего загрузчика, не верификация настроек импортированного PS7. MAC/IP из вывода не публикуются.

Штатная последовательность NAND boot (дословно, без исполнения):

```text
bootcmd=run $modeboot
nandboot=echo Copying Linux from NAND flash to RAM... && nand info && run nandroot;nand read 0x100000 0x2220000 0x300000 && fpga loadb 0 0x100000 0x300000 && nand read ${kernel_load_address} 0x300000 ${kernel_size} && nand read ${devicetree_load_address} 0x800000 ${devicetree_size} && bootm ${kernel_load_address} - ${devicetree_load_address}
```

bootargs not defined на остановленном autoboot; это согласуется с отложенным run nandroot, а не само по себе ошибка ядра. Не запускать nandboot для опыта с новой PL: он загрузит обратно factory bitstream.

| Назначение | RAM base | Размер штатного буфера | NAND source |
|---|---|---|---|
| PL .bit | 0x00100000 | 0x00300000 | 0x02220000 |
| DTB | 0x02000000 | 0x00020000 | 0x00800000 |
| Linux kernel | 0x02080000 | 0x00500000 | 0x00300000 |
| RAM-rescue | 0x04000000 | зависит от образа | отдельный временный образ |

Карта совпадает с историческим EBAZ-19.15/17. Новый .bit имеет размер 2083878 bytes (0x1FCC26), помещается в штатный PL buffer; это не подтверждает совместимость parser/PCAP или физической платы. Help подтверждает fpga info, load, loadb (Xilinx bitstream), loadp/loadbp/loadfs/loadmk; mmc list/dev/info/rescan/part; fatload; tftpboot; bootm; fdt addr/header/list/print/move/resize/set. Возможность чтения SD/FAT в текущем сеансе ещё не проверена. Предпочтительный транспорт SD/FAT, чтобы не зависеть от GEM после новой PL; прямой .bit через loadb является планом, а не испытанным результатом. Перед фактической загрузкой нужны точный размер файла и проверка целостности RAM-копии, проверка физического IO/охлаждения и PS7/GP0, отдельный DTB и recovery.

### Следующий read-only этап

В текущем zynq-uboot> выполнить fpga info 0, mmc list, mmc dev 0, mmc rescan, mmc info, mmc part, help fatls, help crc32. Если FAT-раздел 0:1 подтверждён и fatls поддерживается, выполнить fatls mmc 0:1. Затем только при успешном чтении NAND: nand read 0x02000000 0x00800000 0x00020000; fdt addr 0x02000000; fdt header; fdt list /; fdt print /aliases; fdt list /amba; fdt print /amba_pl. Команда nand read читает NAND в DDR; fdt addr выбирает RAM blob; print/list/header не меняют DTB. Если путь отсутствует или команда возвращает ошибку, сохранить вывод и остановить соответствующую ветвь. По реальным путям DTB определить все зависимые от PL узлы и подготовить отдельный тестовый DTB, не меняя оригинал. Не исполнять fpga load*, mmc write/erase, nand write/erase, saveenv, fdt set, bootm до отдельной стадии. Замечание JFFS2 из предыдущего bootlog остаётся отдельной открытой задачей; история EBAZ-16/19 не требует повторного полного исследования сейчас.

U-BOOT INTERACTIVE/CAPABILITY PASS; MMC/FAT READ, DTB REVIEW, electrical/PS compatibility, new PL load, cold test PENDING. HARDWARE APPROVAL: NO.

## EBAZ-28.2H — SD/FAT и factory DTB baseline, уточнение транспорта (13.12.2026)

Источник: фактический вывод консоли владельца от 13.12.2026 и его последующее указание о рабочем процессе. **Фактические результаты EBAZ-28.2H (13.12.2026):** fpga info 0: Zynq PL 7z010, device size 2083740 bytes; mmc0 SC16G 14.8 GiB, 4-bit, Tran Speed 50000000 (не замер пропускной способности), DOS partition 1 type 0x0c; fatls mmc 0:1 показал ebaz4205/. Чтение каталога FAT подтверждено; fatload конкретного .bit ещё PENDING. Команда crc32 доступна. NAND read 0x02000000 0x00800000 0x00020000: 131072 bytes read OK; DTB magic 0xd00dfeed, totalsize 0x2b91 (11153), version 17. /amba_pl содержит axi_bram_ctrl@40000000 (0x2000 bytes) и serial@42c00000 (0x10000 bytes); оба родительских bus имеют address/size cells 1/1. alias ethernet0=/amba/ethernet@e000b000; serial0=/amba/serial@e0001000 (PS UART), serial2=/amba_pl/serial@42c00000. Есть также /amba/ethernet@e000c000, status не проверен. Новый GPIO в заводском DTB отсутствует. Проверка полного DTB и реальных PS clocks, совместимости PS7/GP0, электрических параметров и охлаждения остаётся открытой. Никакой новой PL не загружено.

**Постоянное правило рабочего процесса (указание владельца, 13.12.2026):** если штатная Linux и Ethernet доступны, основной способ переноса лабораторных файлов с ПК — сетевой сеанс с файловым менеджером MobaXterm. Это быстрее и удобнее для владельца, чем выключать плату, извлекать microSD и пользоваться картридером. Не предлагать физическое извлечение SD как стандартный шаг. Если файл нужен U-Boot, его можно заранее перенести сетевым файловым менеджером на смонтированную microSD в работающей Linux, проверить целостность, выполнить sync/штатный reboot и перехватить autoboot клавишей d. Путь карты по предыдущему испытанию — /run/media/mmcblk0p1; перед копированием подтвердить mount, не писать в одноимённый каталог на NAND при отсутствии mount. Сохранить существующие данные, не форматировать карту и не менять постоянную загрузочную цепочку. SD/FAT в U-Boot — автономный транспорт для экспериментов, когда Linux/SSH или Ethernet новой PL недоступны; PS UART — консоль управления и восстановления. TFTP — альтернативный RAM-транспорт, не замена файловому менеджеру для обычной работы. Наличие сетевого файлового менеджера сообщено владельцем; свежий DHCP/SSH сеанс в декабрьском логе не подтверждён. Не считать сеть гарантированной после замены PL: EBAZ-28.3 остаётся необходимым этапом восстановления Ethernet.

**Следующая контрольная точка:** в текущем U-Boot закончить инвентаризацию DTB/PS, затем вернуться к штатной Linux, проверить доступность Ethernet и файлового менеджера. При доступной сети скопировать проверенный ebaz28_gpio_OFFLINE_ONLY.bit в новый каталог ebaz4205/ebaz28 на смонтированной SD (не BOOT.BIN); сравнить SHA-256 исходника/копии, вычислить CRC32 на ПК. Ожидаемые размер 2083878 bytes (0x1FCC26), SHA-256 D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2. После штатного reboot и перехвата d проверить fatload в RAM по 0x00100000 и точный filesize, CRC32. Если сеть недоступна, использовать отдельную исправную FAT32-карту или проверенный альтернативный транспорт; не выполнять автоматический ремонт исходной карты. Пока только staging в RAM, не fpga loadb, не hot PCAP, не NAND write/saveenv. HARDWARE APPROVAL: NO.

## EBAZ-28.2H — PS clock mismatch / HARDWARE HOLD (13.12.2026)

Фактические read-only показания U-Boot владельца: SLCR 0xf8000100: 00028008 00020008 0001e008 0000003f; 0xf8000170: 00200400; 0xf80001a0: 00101800; 0xf8000240: 00000000; 0xf8000900: 0000000f. DTB ps-clk-frequency=0x01fca034=33333300 Hz, memory 0x0/0x10000000, chosen bootargs console=ttyPS0,115200. clkc@100 phandle=1, fclk-enable=3 (bitmask, не показание физического gate). GEM0 okay, phy-mode mii, PHY reg 0; GEM1 disabled. nandroot задаёт console=ttyPS0,115200 root=/dev/mtdblock6 rootfstype=jffs2 noinitrd rw rootwait.

По AMD UG585, PLL_FDIV[18:12] = ARM40, DDR32, IO30, PLL_STATUS[5:0]=0x3f (locked/stable), FORCE=0, QUAL=1. При BOOT_MODE[4]=0 и фактическом входе 33333300 Hz: ARM PLL 1333332000 Hz, DDR PLL 1066665600 Hz, IO PLL 999999000 Hz. FCLK0 SRCSEL=0 (IO PLL), DIVISOR0[13:8]=4, DIVISOR1[25:20]=2 => 124999875 Hz (~125 MHz). FCLK3 source IO PLL, D0=24, D1=1 => 41666625 Hz (~41.667 MHz). Это расчёт настроек, не измерение на выводе; проверить BOOT_MODE и clock throttle/gating. FPGA_RST_CTRL[3:0]=0 (reset deasserted); LVL_SHFTR_EN[3:0]=0xf (all shifters enabled). Ссылки: https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA0_CLK_CTRL-Details ; https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA3_CLK_CTRL-Details ; https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-IO_PLL_CTRL-Details ; https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-PLL_STATUS-Details .

**Блокирующее расхождение:** текущий candidate прошёл STA при FCLK0 50 MHz, FCLK3 25 MHz. Не распространять STA PASS на 125/41.667 MHz. Сохранить готовый .bit/DCP; не повторять реализацию без основания. Предпочтительный план — отдельная проверенная временная процедура согласования FCLK divisors до загрузки PL (не менять PLL, DDR, MIO, NAND, factory boot); целевые D0*D1=20/40 при IO PLL ~1 GHz. Например, D0=10 D1=2 и D0=40 D1=1 дают расчётные значения 0x00200A00 и 0x00102800 соответственно. Это только вычисленные кандидаты, не разрешение на запись. Перед реализацией проверить clock gating/throttle, порядок UG585, состояние reset/shifters и GP0, влияние PCAP и Linux clock driver; повторно проверять фактические регистры до AXI accesses. Если не удастся гарантировать безопасный runtime clock contract, отдельный offline STA/build под фактическую PS. Электрический gate W13/W14, VCCO bank34, cooling и test DTB остаются обязательными.

Следующее действие: read-only md.l 0xf800025c 1; md.l 0xf8000174 3; md.l 0xf80001a4 3. После получения вывода вернуть штатную Linux через reset/autoboot или run bootcmd с неизменёнными настройками. Ethernet/MobaXterm — приоритет для переноса файла на смонтированную SD; проверить фактическую сеть/mount. Не выполнять SLCR writes, fpga loadb, fdt изменения оригинала, NAND writes/saveenv. HARDWARE APPROVAL: NO; CLOCK MATCH: FAIL; offline candidate PASS сохранён.

## EBAZ-28.2R — FACTORY-RUNTIME CLOCK ADAPTATION (решение владельца 13.12.2026)

**Прежний план временной записи делителей SLCR отменён.** Аппаратно проверенная инфраструктура PS имеет приоритет над неиспытанной PL. Никаких SLCR/PLL/divider/MIO/DDR изменений на плате ради сохранения старого bitstream. Ethernet + файловый менеджер остаются основным рабочим интерфейсом; собственная PL Ethernet — EBAZ-28.3.

Новый факт из pinned upstream `KeitetsuWorks/EBAZ4205@e72fd06a69686596ef210c8cc1d8a0ea071180e1:vivado/ebaz4205.tcl`, blob 8c4ba8116e9f9e58e8aeff3760a5a23ab36bf774: `PCW_IOPLL_CTRL_FBDIV=42`, `PCW_IO_IO_PLL_FREQMHZ=1400.000`, FCLK0 divisors 7*4 (50 MHz), FCLK3 8*7 (25 MHz). Фактический SLCR платы: IO_PLL_CTRL FDIV30 (~1000 MHz), FCLK0 4*2 (124999875 Hz по указанному DTB reference), FCLK3 24*1 (41666625 Hz). ARM/DDR PLL multipliers 40/32 совпадают с upstream, но полное PS7/DDR/MIO equivalence НЕ доказано. UG585 FPGA0_CLK_CTRL: https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA0_CLK_CTRL-Details .

Сохранить GP0_20261212_140442_276, SY_20261212_181940_411, RT_20261213_183307_461, BT_20261213_184556_475. Старые STA/bitgen PASS действительны только для 50/25 MHz; старый .bit не кандидат для физического испытания на 125/41.667 MHz. Не применять Start-Implementation/Start-Bitstream-Candidate к новой ветви: они содержат прежние clock guards, hashes и результаты STA.

### Первая операция: offline clock solver trial, отдельный FC_ каталог

```powershell
Set-Location C:\GitHub\EBAZ4205
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw 'Git pull failed' }
pwsh -NoProfile -ExecutionPolicy Bypass -File .\hardware\ebaz28-axi-gpio\Start-FactoryClock-Trial.ps1 -Source "C:\E28\GP0_20261212_140442_276"
```

Скрипт копирует проверенный GPIO BD, проверяет SHA исходных XPR/BD до и после, old BD markers, изменяет только requested FCLK0=125 и FCLK3=41.666667 MHz В КОПИИ, проверяет метаданные/неты, сравнивает IO PLL FDIV30 и divider products 8/24, пишет полный список CONFIG до/после set_property и validate_bd_design и все delta. Auto clock solver может пересчитать PLL/делители и другие частоты; при несоответствии STOP, отчёты сохраняются. Не предполагать, что requested values равны actual, не пробовать неизвестные manual-mode switches. Даже marker EBAZ28_FACTORY_CLOCK_TRIAL_REVIEW_READY означает только подготовку копии для независимого полного delta review; не разрешение на синтез. Если solver не даёт совпадение, отдельно изучить advanced clocking и реальные SLCR register values; не менять плату. FCLK3 пока не используется AXI; clock metadata не гарантирует, что FCLK3 физически активен. Требуется read-only review gating/PS clocks.

Прислать весь каталог FC_.../reports (или factory_clock.log и все factory_clock*.tcllist/factory_clocks*.tcllist), при ошибке тоже. После review: регенерация output products, новый synthesis, route, STA по новым периодам <=8/24 ns, DRC, новый .bit с новыми hashes, затем аппаратные gates. Не переиспользовать старые DCP/bitgen hashes как доказательство. Электрический gate W13/W14, VCCO, cooling, GP0/runtime и тестовый DTB обязательны. Vivado 2025.2.1 на ПК владельца, выполнение новых скриптов ещё PENDING; пока не выполнено реальное новое BD, synthesis, implementation или bitgen. HARDWARE APPROVAL: NO.

### 14.12.2026 — FC trial 1: baseline numeric-format false STOP, fix prepared

Фактический результат FC_20261214_040818_161: Vivado открыл копию XPR/BD, прочитал PS7 + AXI GPIO + interconnect/protocol converter + reset и остановился на строковом сравнении FCLK0/3 (5e+07 и 2.5e+07 против 50000000/25000000). Запрос новых частот не исполнялся. Это ошибка нашего guard, не отказ clock solver. Архив EBAZ28_FactoryClock_Reports.zip: 28883 bytes, SHA-256 e8798c1214261885c0b552a2b6f0686f1a5569809abb541be347599981ad27e7; ZIP CRC OK. factory_clock_before.tcllist: 878 строк, 32597 bytes, байт-в-байт совпадает с source_evidence/ps7_after.tcllist, SHA-256 61eabe8996aba9e4f54fc513b3407147190144d22324034b221fd4e13cc7c6b9. Подтверждены исходные IO PLL FDIV42, 1400 MHz, FCLK0 7*4, FCLK3 8*7. Исправлен числовой guard baseline и общий AXI clock guard: эквивалентные десятичные/экспоненциальные форматы принимаются, положительные целые Hz сравниваются точно, неверные значения/реальное расхождение — STOP. Добавлены mock regression tests; старый reference guard также использует ту же нормализацию. Проверка чистой функции в Tcl 8.6.16: 20/20 (8 допустимых и 12 недопустимых значений). Vivado новой редакции ещё не выполнялся. Повторить Start-FactoryClock-Trial.ps1 из исходного GP0_20261212_140442_276 в НОВЫЙ FC_ каталог; не использовать остановленный FC_ как исходник. Прислать весь reports при любом исходе. Без изменения платы, синтеза и bitgen. HARDWARE APPROVAL: NO.

## EBAZ-28.2R — 14.12.2026: FACTORY CLOCK TRIAL REVIEW READY

Фактический журнал владельца: 466 строк, 27722 bytes, SHA-256 `910b56b4205f84d85bcc83c84814073e054f3e51e952685c4a6a550f7d73dbf8` (вычислен по переданному текстовому файлу). Vivado 2025.2.1, начало 04:57:06, конец 04:57:38. Каталог `C:\E28\FC_20261214_045703_208`. Baseline scientific notation guard PASS; 16 CONFIG deltas после set_property, 17 после validate_bd_design. FCLK0 125000000 Hz, FCLK3 41666668 Hz. IO PLL FDIV42→30, 1400→1000 MHz. FCLK0 dividers 7*4→4*2; FCLK3 8*7→6*4, произведение 24 совпадает с наблюдаемым на плате 24*1, но отдельные делители и возможные характеристики сигнала не тождественны. GP0 metadata 50→125 MHz; PCAP divisor 7→5, SDIO 56→40, SMC и UART 14→10, т.е. при изменении модели IO PLL номинальные частоты этих доменов сохраняются. Полная физическая идентичность PS7/DDR/MIO и всех clock gates не доказана. FCLK3 не используется AXI. Все проверенные входы AXI/GPIO/reset подключены к общей сети FCLK0; явные метаданные 125 MHz согласованы, отсутствующие у interconnect унаследованы по сети. RESET metadata PASS.

Финал: EBAZ28_FACTORY_CLOCK_TRIAL_REVIEW_READY, ORIGINAL XPR/BD HASHES UNCHANGED (по выводу launcher), Vivado exit 0. Это подтверждает успешный offline clock trial, не synthesis/route/bitgen/hardware PASS. Старый 50/25 MHz вариант не изменять. Сохранить новый FC каталог и получить полный reports архив для проверки snapshots и 17 deltas; не повторять clock trial без причины. Только после review регенерировать output products и выполнить новый synthesis/route/STA/bitgen с новым контрактом 125/41.667 MHz. Старые hardcoded hashes/period guards не применять. HARDWARE APPROVAL: NO; SYNTHESIS APPROVAL: NO до review. Рабочие PS/NAND не изменять.

Владелец предложил отдельный диалог о загрузке без NAND. Это параллельное исследование, а не замена EBAZ-28.2R: [план NAND-independent boot](EBAZ4205_NAND_INDEPENDENT_BOOT_PLAN_RU.md). Не смешивать отсутствие записи NAND с полной независимостью от NAND FSBL/U-Boot/rootfs. Ethernet-first при доступной Linux сохраняется.

## EBAZ-28.2R — full FC evidence review / SYNTHESIS ONLY APPROVAL

14.12.2026. Получен EBAZ28_FactoryClock_PASS.zip (45507 bytes, SHA-256 28b9d1b714bd3e4c9ce9ce46bffb319da3d4963fc3b1840ce5b45341e3b00be6). Независимая проверка Python zipfile.testzip: OK, 14 members. Tcl splitlist: 878 уникальных CONFIG ключей в каждом snapshot, before равен source_evidence/ps7_after. Независимый diff совпал с обоими отчётами строка в строку: 16 after set, 17 after validate; 861 unchanged. Reviewed after_validate SHA-256 ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73. Изменения: ACT_FPGA0/3 freq, CLK0/3_FREQ, FCLK0/3 divisors, FPGA0/3 requested freq, IO PLL FDIV/frequency, GP0 frequency, PCAP/SDIO/SMC/UART dividers. Не обнаружено иных изменений CONFIG; физическая PS7/DDR/MIO equivalence НЕ доказана. FCLK3 6*4 не идентичен 24*1, только частота. Допуск исключительно к offline synthesis, не route/bitgen/hardware.

**Единый корень C:\E28 по решению владельца.** Не создавать FACTORY_125/JTAG_50 как отдельные root dirs, не перемещать старые проекты. Различать направления manifest, префиксами и exact source/clock/hash gates. ZIP отчётов также сохранять в C:\E28, чтобы архивировать весь корень после завершения. Репозиторий C:\GitHub\EBAZ4205 — отдельный checkout скриптов/документов, не рабочие Vivado проекты.

Следующий запуск: `Start-Factory125-Synthesis.ps1 -Source "C:\E28\FC_20261214_045703_208"`. Новый SY125_...; автоматический ZIP SY125_..._Reports.zip рядом в C:\E28 (DCP хранится в reports исходного запуска). Проверяются hash reviewed snapshot, полный CONFIG при reopen/revalidate, FCLK0/3 и shared AXI/reset, отсутствие внешних исходников/каталогов runs кроме reference XDC, копия XPR/BD, принудительная регенерация IP и новый synthesis run. Только после проверки фактического синтеза и отчётов — отдельный новый route/bitstream flow 8/24 ns. Скрипты подготовлены, ещё не запускались в Vivado. HARDWARE APPROVAL NO.

## EBAZ-28.2R — 14.12.2026: FACTORY_125 SYNTHESIS PASS / ROUTE ONLY APPROVAL

Получен архив SY125_20261214_140645_736_Reports.zip; проверен фактический файл Python zipfile.testzip: OK, 17 файлов, 53584 bytes, SHA-256 `9afcac363061f942a7d0ba457517ce53f421a6da0708fdc754c37579265ab3e6`. Паспорт branch=FACTORY_125, source=C:\E28\FC_20261214_045703_208, work=C:\E28\SY125_20261214_140645_736. Reviewed snapshot, reopened и revalidated содержат 878 строк, их SHA-256 одинаков: ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73; diff files пустые. В журнале actual snapshot/AXI/reset/IP regeneration gates PASS, synth_1 100%, 41 Infos/26 Warnings/0 Critical Warnings/0 Errors, открыты четыре IP DCP из SY125, clock 8/24 ns, LED W14/W13 LVCMOS33, записан reports/ebaz28_synth_private.dcp, EBAZ28_FACTORY125_SYNTH_ONLY_COMPLETE, Vivado 14:06:50–14:12:55. Launcher exit code и бинарный DCP не входят в ZIP; завершение подтверждено журналом, не независимым чтением DCP. LUT568 (502 logic, 66 SRL), FF672, BRAM/DSP0. WNS +2.272 ns/TNS0/0 of 1398, WHS +0.045/THS0/0 of 1398, WPWS +3.020/TPWS0/0 of 718. Worst data path 5.487 ns (logic 2.411, estimated route 3.076, 8 levels). Check timing: no_clock0, unconstrained_internal_endpoints20 all ENET0 constant-clock, no_output_delay2 LEDs; остальные категории 0. Не считать synthesis STA финальным. Ethernet пока отсутствует в PL.

**Открытый пункт OOC:** Timing 38-316 для ebaz28_axi_gpio/s_axi_aclk: OOC synthesis period 10 ns, top-level actual 8 ns. AMD UG896 Setting the Target Clock Period (https://docs.amd.com/r/2025.1-English/ug896-vivado-ip/Setting-the-Target-Clock-Period?contentId=MP5jAIpgLqeQijy7F~KDXg) объясняет потенциально отличающиеся результаты оптимизации OOC. Это не само по себе timing failure. Разрешить отдельный route-only опыт с текущим DCP без изменения constraints/waivers; до bitgen проверить routed setup/hold/pulse width, clocks, timing exceptions, unconstrained endpoints, DRC/methodology и обоснованность OOC mismatch. Если финальная STA не пройдёт либо останутся сомнения в корректности clock constraints, исправить OOC target и повторить синтез. Не скрывать предупреждение и не объявлять Ethernet/аппаратный PASS.

Следующий запуск: `Start-Factory125-Implementation.ps1 -Source "C:\E28\SY125_20261214_140645_736"`. Только новый RT125_... в C:\E28; автоматически RT125_..._Reports.zip туда же. Exact report hashes взяты из полученных ZIP bytes, проверяются source manifest/log/10 reports; DCP hash локально при копировании и сохранении исходника, не independently verified from archive. Проверить linked design без blackboxes, part, pins, 8/24 ns before/after route, no new constraints; DRC/methodology reports without waivers, routing flags, setup/hold; финальное review всех отчётов обязательно. По возможности копируются GPIO OOC XDC для диагностики, не модифицируются. Скрипты опубликованы, новый Vivado запуск PENDING. BITSTREAM/HARDWARE APPROVAL NO. Не использовать старые 50/25 MHz flow или их hashes.

## EBAZ-28.2H — 18.12.2026: UART, DDR, PCAP, AXI GPIO — FUNCTIONAL PASS

**18.12.2026 — EBAZ-28.2H: UART/DDR/PCAP + AXI GPIO FUNCTIONAL PASS.** Передан точный BIT от 13.12.2026 (2 083 878 B, SHA-256 `D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2`, CRC32 `A37BD434`); `fpga loadb` exit 0, DONE=1, подтверждены все четыре состояния LED из U-Boot. Без JTAG/Ethernet/SD и записи NAND. Один экземпляр, штатный FSBL/U-Boot; полноценный NAND-independent boot, новый Linux/DTB и timing sign-off этого BIT на штатных частотах не подтверждены. Ветка EBAZ-28.2R не заменена. [EBAZ-28.2H — UART → DDR → PCAP → AXI GPIO](EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md) · [Выдержки терминала](../evidence/public/EBAZ-28.2H_UART_DDR_PCAP_2026-12-18.md). PS регистры после загрузки: FCLK0 `00200400`, FCLK3 `00101800`, reset `00000000`, level shifters `0000000f` — как в baseline 13.12.2026. Прежняя STA 50/25 MHz не распространяется на фактическую штатную конфигурацию PS, CLOCK MATCH FAIL не закрыт. Владелец подтвердил все четыре состояния LED. Это наблюдение нового аппаратного опыта, не изменение старых guard/manifest и не универсальный hardware approval.
