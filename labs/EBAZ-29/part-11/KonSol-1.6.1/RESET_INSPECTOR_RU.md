# KonSol v0.5.0 — Reset Inspector

Статус: OFFLINE TEST PASS (103/103); HARDWARE PASS 27.12.2026 (7×20, одинаковые значения, SHA-256 7/7). [Протокол](../../evidence/public/KonSol-Inspectors-2026-12-27/README.md) · [Видео](https://youtu.be/QgwNsqObRXw).

После PCAP для повторного программирования заново загрузить исходный файл в DDR; преобразование DMA меняет CRC буфера.

## Цель

На одной реальной EBAZ4205 исследовать состояние контроллеров сброса Zynq-7000 до и после TFTP, PCAP, Linux и штатной перезагрузки. Сопоставить Reset Inspector с Clock Inspector, не меняя конфигурацию PS и не записывая NAND. Снимки неатомарны; краткие импульсы между чтениями не наблюдаются.

## Источники и границы

AMD UG585 v1.15 от 06.02.2026, [Peripheral Reset Control](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Peripheral-Reset-Control), [Reset Reason](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Reset-Reason), [Boot Mode Pin Settings](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Boot-Mode-Pin-Settings). В reset_registers.json для каждого регистра есть адрес, поля, значения сброса, зарезервированные диапазоны и индивидуальный URL UG585. 20 выбранных регистров, 56 незарезервированных полей; не вся система сбросов кристалла. Не читаются пробелы карты. В GUI нет управления сбросом: используются только md.l ADDRESS 1 и devmem ADDRESS 32 через прежний UART Session.

| Адрес | Регистр |
|---|---|
| 0xF8000200 | [PSS_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-PSS_RST_CTRL-Details) |
| 0xF8000204 | [DDR_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-DDR_RST_CTRL-Details) |
| 0xF8000208 | [TOPSW_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-TOPSW_RST_CTRL-Details) |
| 0xF800020C | [DMAC_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-DMAC_RST_CTRL-Details) |
| 0xF8000210 | [USB_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-USB_RST_CTRL-Details) |
| 0xF8000214 | [GEM_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-GEM_RST_CTRL-Details) |
| 0xF8000218 | [SDIO_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-SDIO_RST_CTRL-Details) |
| 0xF800021C | [SPI_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-SPI_RST_CTRL-Details) |
| 0xF8000220 | [CAN_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-CAN_RST_CTRL-Details) |
| 0xF8000224 | [I2C_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-I2C_RST_CTRL-Details) |
| 0xF8000228 | [UART_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-UART_RST_CTRL-Details) |
| 0xF800022C | [GPIO_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-GPIO_RST_CTRL-Details) |
| 0xF8000230 | [LQSPI_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-LQSPI_RST_CTRL-Details) |
| 0xF8000234 | [SMC_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-SMC_RST_CTRL-Details) |
| 0xF8000238 | [OCM_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-OCM_RST_CTRL-Details) |
| 0xF8000240 | [FPGA_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA_RST_CTRL-Details) |
| 0xF8000244 | [A9_CPU_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-A9_CPU_RST_CTRL-Details) |
| 0xF800024C | [RS_AWDT_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-RS_AWDT_CTRL-Details) |
| 0xF8000258 | [REBOOT_STATUS](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-REBOOT_STATUS-Details) |
| 0xF800025C | [BOOT_MODE](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-BOOT_MODE-Details) |

Особенности интерпретации:

- ASSERTED — выставлен управляющий бит удержания сброса; RELEASED — снят. Это не измерение сигнала и не доказательство работы устройства.
- FPGA_RST_CTRL [3:0] → FCLKRESETN[3:0], инверсия по отношению к биту: 1 означает активный сброс (низкий уровень), 0 — снятие сброса (высокий). Связи внутри нашей PL определяются её схемой.
- В FPGA_RST_CTRL некоторые reserved имеют значение 1 после POR, но должны записываться нулём согласно UG585. Их ненулевое чтение не считается ошибкой само по себе. Запись отсутствует.
- A9_CLKSTOP* — отдельные запросы остановки тактирования CPU, не reset.
- SOFT_RST — импульсное управление, не «текущий системный сброс».
- RS_AWDT_CTRL — маршрутизация watchdog к CPU или системному сбросу, не событие watchdog.
- REBOOT_STATUS — сохраняемые через не-POR сброс программно изменяемые флаги и код BootROM; их нельзя считать неизменяемым аппаратным журналом или гарантированно единственной причиной.
- BOOT_MODE — уровни strap, захваченные после POR, не доказательство фактической загрузки из NAND/SD.
- Нулевой код BootROM не доказывает, что вся загрузка успешна.
- Запуск Linux из NAND не заменяет PL только через штатную кнопку «Загрузить Linux (текущая PL)»; обычный nandboot включает заводской bitstream.

## Запуск на Windows

1. Закрыть прошлую версию KonSol. Скопировать каталог утилиты или распаковать собственный ZIP в новую папку C:\E28\Tools\KonSol-0.5.0 (не поверх предыдущей).
2. В PowerShell из папки выполнить py -3 -m pip install -r requirements.txt (если pyserial уже установлен — не нужно).
3. Запустить Start-GUI.cmd. COM4 (или фактический CH340), подключить UART, дождаться zynq-uboot>. Если сейчас Linux, можно тестировать чтение Linux; для полного эксперимента штатно перезапустить (это сбрасывает PL и DDR).
4. Reset Inspector → Прочитать плату. Не вводить команды во время чтения. Ожидается RESET_CAPTURE_PASS: 20/20. Вкладка домены, затем регистры/поля.
5. В Clock Inspector при желании снять 44/44 в том же эксперименте (снимки независимы по времени).
6. Поместить собственный локальный bitstream в bit/ (бинарник не публикуется), выбрать bit/ebaz28_eth125_mii_TEST.bit, загрузить в DDR по TFTP, CRC32 F43B51FE. Reset Inspector → Прочитать плату (после DDR).
7. Программировать FPGA, убедиться в FPGA_LOAD_COMMAND_PASS и DONE. Reset Inspector → Прочитать плату (после PCAP). Проверить FPGA_RST_CTRL, A9_CPU_RST_CTRL, GEM_RST_CTRL.
8. «Загрузить Linux (текущая PL)», дождаться root-приглашения. Reset Inspector → Прочитать плату. Проверить Ethernet и AXI GPIO отдельно. Clock Inspector также можно читать.
9. Папка эксперимента: снимки reset-01-...json, reset-02-...json, отчёты reports/reset-experiment-report.txt, manifest.json (reset_captures) и общий UART. Архивировать всю папку после штатного завершения GUI, прислать ZIP. В логах могут быть локальные адреса и ввод терминала; перед публичной публикацией проверить/очистить.
10. Необязательный отдельный эксперимент: сравнение до/после штатного reboot (нажатие «Перезапуск»), ожидание приглашения U-Boot и чтение REBOOT_STATUS. Сброс может уничтожить текущую PL и DDR — выполнять после сохранения результатов. Не создавать перепрограммированием искусственные watchdog-события.

## Критерии

- 20/20 во всех запланированных точках; исправный SHA-256 и журнал UART; неполное чтение не сохраняется.
- Сравнение регистров и полей, в т.ч. без отличий, отдельно от Clock Inspector.
- Никаких ожиданий заранее, что отличия обязаны быть ненулевыми. Выводы только по реальным снимкам.
- Отдельное подтверждение Ethernet и AXI GPIO после запуска Linux.
