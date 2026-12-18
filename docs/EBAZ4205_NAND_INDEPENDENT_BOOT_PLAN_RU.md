# EBAZ4205 — независимая загрузка без NAND (параллельное исследование)

Дата открытия направления: 14.12.2026. По инициативе владельца. Статус: PLAN / NOT TESTED. Не заменяет EBAZ-28.2R и не меняет текущий аппаратный допуск.

## Актуализация 18.12.2026 — NAND-write-free

**18.12.2026 — EBAZ-28.2H: UART/DDR/PCAP + AXI GPIO FUNCTIONAL PASS.** Передан точный BIT от 13.12.2026 (2 083 878 B, SHA-256 `D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2`, CRC32 `A37BD434`); `fpga loadb` exit 0, DONE=1, подтверждены все четыре состояния LED из U-Boot. Без JTAG/Ethernet/SD и записи NAND. Один экземпляр, штатный FSBL/U-Boot; полноценный NAND-independent boot, новый Linux/DTB и timing sign-off этого BIT на штатных частотах не подтверждены. Ветка EBAZ-28.2R не заменена. [EBAZ-28.2H — UART → DDR → PCAP → AXI GPIO](EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md). Штатный PS/U-Boot уже работал: это достижение в NAND-write-free режиме, а не закрытие всей задачи NAND-independent. Исходный план холодной независимой загрузки ниже сохранён как самостоятельное исследование; для его завершения нового результата пока нет.

## Задача и различия

- NAND-write-free: текущий U-Boot из NAND загружает временный bitstream/образы в DDR/PL. Не записывает NAND, но зависит от существующего FSBL/U-Boot.
- NAND-independent: от холодного старта загрузка не требует чтения FSBL/U-Boot/ядра/rootfs/PL из NAND. Наличие физически установленной NAND допустимо; её стирание/демонтаж для проверки не требуется.
- JTAG configuration: volatile .bit в конфигурационную SRAM PL; не является самостоятельным PS boot. Для AXI GPIO нужен работающий PS, FCLK/reset, PS–PL интерфейсы.
- JTAG boot/debug PS + PL: проверенный non-secure JTAG boot/access, собственная PS init (OCM/DDR/MIO/clock/reset/shifters), .bit, bare-metal ELF, затем опционально U-Boot/Linux. Не считать загрузку через JTAG после factory FSBL доказательством независимости.
- SD cold boot: BootROM → FSBL → PL bitstream / standalone ELF либо U-Boot → kernel + DTB + rootfs на SD или RAM. BOOT.BIN по выбранной архитектуре. Наличие FAT-карты в U-Boot не доказывает boot straps SD и возможность холодного SD boot.

## Исходные данные

Один экземпляр: XC7Z010, DDR 256 MiB, PS UART ttyPS0 115200, NAND 128 MiB, SDHC SC16G 14.8 GiB; U-Boot 2015.07, Linux 4.6.0-xilinx, очищенный NAND rootfs, ранее работавшие DHCP/SSH. Фактический PS SLCR IO PLL FDIV30 (~1000 MHz), FCLK0 4*2 (~125 MHz), FCLK3 24*1 (~41.667 MHz). Архитектурный принцип: сохранять проверенную инфраструктуру PS; не менять штатные SLCR/PLL/NAND ради адаптации экспериментальной PL. Новая модель BD FC_20261214_045703_208 — CLOCK TRIAL REVIEW READY, 17 deltas, не новый bitstream. Полная PS7/DDR/MIO эквивалентность не установлена. Ethernet новой PL — EBAZ-28.3; Ethernet + файловый менеджер MobaXterm — приоритет обычной работы. UART/SD/JTAG — независимые каналы по мере фактической проверки.

Исторический EBAZ-19.17: RAM-rescue Linux PASS на заводской PL после NAND FSBL/U-Boot. Это не NAND-independent cold boot. Штатный SD/FAT directory read PASS из NAND U-Boot, не SD boot mode.


## Первый объект испытания — уже созданный bitstream

Уточнение владельца от 14.12.2026: начать с существующего собственного .bit, а не создавать новый проект/bitstream ради освоения JTAG. Исходный локальный файл `C:\E28\BT_20261213_184556_475\reports\ebaz28_gpio_OFFLINE_ONLY.bit`, размер 2083878 bytes, SHA-256 `D03FC48034B17E7B71050D72985E204A72A61403FDEDA4FD61CFE2D73BB3C1F2` (ранее сообщены launcher; перепроверить локально). Сохранить исходные GP0/SY/RT/BT и исходный .bit без изменений.

Первый практический этап после read-only проверки JTAG/boot mode и электрической совместимости — использовать именно этот кандидат. Для простого volatile PL configuration отдельно фиксировать только результат загрузки, не утверждать работоспособность AXI GPIO. Для функционального независимого AXI GPIO теста нужен отдельный проверенный PS init с соответствующими проекту 50/25 MHz, GP0, reset/level shifters и безопасной инициализацией PS; по возможности начать с OCM/bare-metal без зависимости от DDR. Не выполнять старый .bit при штатных 125/41.667 MHz. Не изменять SLCR работающей штатной системы ради старого .bit. Если безопасный независимый PS init ещё не готов, сначала подготовить и проверить его; не перепрыгивать аппаратные gates. Не считать загрузку через JTAG после NAND FSBL независимым cold boot. В основной ветке EBAZ-28.2R сохраняется отдельная адаптация к штатной PS 125/41.667 MHz. Не ждать её нового bitstream для начала read-only JTAG исследования.

## Предлагаемая последовательность (не аппаратный допуск)

1. Изучить PCB revision, BOOT_MODE straps и документированную схему, физическую доступность JTAG, Vref, GND и безопасные уровни. Установить фактическое состояние boot mode только read-only. Не паять/замыкать/менять straps по непроверенному pinout. Не стирать NAND.
2. JTAG chain discovery / read IDCODE без программирования; проверить доступ к PL TAP и ARM DAP. Сначала подтвердить recovery штатным холодным NAND boot и UART. Наличие JTAG-площадок не равно проверенному JTAG-доступу.
3. Изолированное JTAG bring-up: после проверки электрического gate и выбранного boot mode — отдельный автономный PL-only опыт (если требуется) либо PS init и bare-metal AXI GPIO с контролируемой FCLK и UART. Потребуются собственные проверенные PS init, безопасная DDR/MIO и соответствующий .bit. Не делать горячую замену PL при работающей Linux. Не использовать .bit 50/25 MHz на PS 125/41.667 MHz.
4. Независимый cold SD boot: проверенный способ выбора SD boot на конкретной ревизии платы, отдельная карта/BOOT.BIN/FSBL + ELF, затем U-Boot и Linux с SD/RAM rootfs. Никаких изменений существующей NAND; после холодного возврата в исходный режим проверить привычный UART boot. Не менять штатную карту автоматически.
5. Интегрировать удачные результаты в собственный BSP; NAND deployment только отдельным согласованным этапом. Полноценная независимость требует доказательства, что холодный запуск не зависит от чтения NAND, а не просто другого rootfs.

## Разграничение веток

Основная EBAZ-28.2R: полный clock delta review → новый synthesis → route/STA → bitstream → отдельный hardware gate. Не менять статус на PASS без физического результата. Параллельная ветка: исследование самостоятельной PS/PL загрузки по JTAG и SD, отдельные артефакты и контрольные точки. Номер следующей лаборатории назначить после сверки ROADMAP, не занимать существующие номера.

## Источники и handoff

- [Актуальный журнал EBAZ-28](EBAZ-28_PS7_REFERENCE_IMPORT_RU.md)
- [Восстановление контекста](EBAZ-28_RECOVERY_AND_RESUME_RU.md)
- [Требования BSP](EBAZ4205_BSP_REQUIREMENTS_RU.md)
- [Плата / pinout](EBAZ-21_BOARD_PINOUT_AND_FACTORY_FPGA_RU.md)
- [RAM rescue](EBAZ-19_CLEAN_JFFS2_REBUILD_RU.md)
- AMD [UG1283, Zynq 7000 boot modes](https://docs.amd.com/r/2025.1-English/ug1283-bootgen-user-guide/Zynq-7000-SoC-Boot-and-Configuration)
- AMD [UG585, Basic Boot Sequence](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Basic-Boot-Sequence)
- AMD [UG585, PL initialization](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/PL-Initialization-and-Configuration)

Старт нового диалога в проекте: «EBAZ4205 — независимая загрузка без NAND. Изучи этот план и текущий журнал. Начинаем с уже созданного ebaz28_gpio_OFFLINE_ONLY.bit: проверяем JTAG и boot mode, затем безопасную независимую конфигурацию PS/PL с подходящими частотами. Не изменяем NAND и не повторяем синтез без основания». Пока всё направление PLAN; реальный JTAG/SD cold boot не подтверждены.

## EBAZ-28.2R — full FC evidence review / SYNTHESIS ONLY APPROVAL

14.12.2026. Получен EBAZ28_FactoryClock_PASS.zip (45507 bytes, SHA-256 28b9d1b714bd3e4c9ce9ce46bffb319da3d4963fc3b1840ce5b45341e3b00be6). Независимая проверка Python zipfile.testzip: OK, 14 members. Tcl splitlist: 878 уникальных CONFIG ключей в каждом snapshot, before равен source_evidence/ps7_after. Независимый diff совпал с обоими отчётами строка в строку: 16 after set, 17 after validate; 861 unchanged. Reviewed after_validate SHA-256 ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73. Изменения: ACT_FPGA0/3 freq, CLK0/3_FREQ, FCLK0/3 divisors, FPGA0/3 requested freq, IO PLL FDIV/frequency, GP0 frequency, PCAP/SDIO/SMC/UART dividers. Не обнаружено иных изменений CONFIG; физическая PS7/DDR/MIO equivalence НЕ доказана. FCLK3 6*4 не идентичен 24*1, только частота. Допуск исключительно к offline synthesis, не route/bitgen/hardware.

**Единый корень C:\E28 по решению владельца.** Не создавать FACTORY_125/JTAG_50 как отдельные root dirs, не перемещать старые проекты. Различать направления manifest, префиксами и exact source/clock/hash gates. ZIP отчётов также сохранять в C:\E28, чтобы архивировать весь корень после завершения. Репозиторий C:\GitHub\EBAZ4205 — отдельный checkout скриптов/документов, не рабочие Vivado проекты.

Следующий запуск: `Start-Factory125-Synthesis.ps1 -Source "C:\E28\FC_20261214_045703_208"`. Новый SY125_...; автоматический ZIP SY125_..._Reports.zip рядом в C:\E28 (DCP хранится в reports исходного запуска). Проверяются hash reviewed snapshot, полный CONFIG при reopen/revalidate, FCLK0/3 и shared AXI/reset, отсутствие внешних исходников/каталогов runs кроме reference XDC, копия XPR/BD, принудительная регенерация IP и новый synthesis run. Только после проверки фактического синтеза и отчётов — отдельный новый route/bitstream flow 8/24 ns. Скрипты подготовлены, ещё не запускались в Vivado. HARDWARE APPROVAL NO.
