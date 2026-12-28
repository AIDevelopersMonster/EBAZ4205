# EBAZ-21 — Атлас внешних проектов EBAZ4205 и план повторного использования

> **Актуализация справочника (07.11.2026):** Ранние разделы этого атласа отражают состояние исследования **до аппаратных проверок SD и SW2/SW3**. На нашем экземпляре SD и кнопки теперь имеют PASS; актуальная [матрица](VERIFICATION_MATRIX_RU.md). Все ссылки на проекты других авторов являются источниками для изучения, **не доказательством совместимости с заводским bitstream**.

**Дата исследования:** 2026-11-07. **Наш репозиторий:** https://github.com/AIDevelopersMonster/EBAZ4205

## Два выбранных источника для нашего переходника

1. [tomorrow56/EBAZ4205_tutorial](https://github.com/tomorrow56/EBAZ4205_tutorial) — архитектура последовательных лабораторий Vivado/Vitis, PS/PL, AXI и HDMI.
2. [Alex-Electron/ZX_BulbuLator](https://github.com/Alex-Electron/ZX_BulbuLator) — **проверены файлы первоисточника Step 0–7**: LED/KEY pinout, family-B HDMI, STARTUPE2, видеогенерация, управление через AXI. [Подробный разбор и применимость](ZX_BULBULATOR_REFERENCE_RU.md).

**Оба проекта — REFERENCE**, а не результат измерения нашей платы 660269A_Y13.

## Принцип оценки

Баллы 1–5 — инженерная *полезность для нашего уже работающего экземпляра* (Linux 4.6.0-xilinx, NAND, SSH, проверенные UARTLite и чтение AXI BRAM), а не популярность GitHub. Наличие проекта не доказывает совместимость с каждой ревизией платы. При любом заимствовании проверять лицензию, версию Vivado, питание, тактирование и Ethernet через EMIO.

| Приоритет | Проект и постоянная ссылка | Что внутри | Что брать / как улучшить | Ограничение |
|---|---|---|---|---|
| **5/5** | [xjtuecho/EBAZ4205](https://github.com/xjtuecho/EBAZ4205) | Базовая аппаратная документация, [PDF-схема](https://github.com/xjtuecho/EBAZ4205/blob/master/HW/ebaz4205/EBAZ4205-SCH.pdf), [PCB/Altium/KiCad](https://github.com/xjtuecho/EBAZ4205/tree/master/HW/ebaz4205), NAND/U-Boot, Wiki | Эталонное досье платы; сверить ревизию, банки, разъёмы, режимы BOOT. MIT | Не все компоненты установлены на каждой плате; PDF опубликован, не подтверждено наличие исходной редактируемой принципиальной схемы |
| **5/5** | [darktjm/ebaz](https://github.com/darktjm/ebaz) | [ebaz.xdc](https://github.com/darktjm/ebaz/blob/master/ebaz.xdc), [ebaz-eth.v](https://github.com/darktjm/ebaz/blob/master/ebaz-eth.v), zynq-ps7.v, clock PLL, примеры и платы расширения | Эталонная таблица контактов и минимальный Ethernet-мост EMIO/MII; сделать модуль Ethernet + PHY clock с автоматической проверкой конфликтов XDC | Не найден LICENSE в корне: код **не копировать** в наш публичный проект до выяснения разрешения. Есть конфликт DATA2_4/5 и вариации плат |
| **5/5** | [KeitetsuWorks/EBAZ4205](https://github.com/KeitetsuWorks/EBAZ4205) | Vivado + PetaLinux 2021.2, GPIO demo, плата без PHY кварца Y3 | Воспроизводимая PS/PL сборка, GPIO и тактирование IP101GA от PL; сделать независимый SD-тест, не заменять NAND | Требуется установленный microSD, SD boot strap; версия инструментов и BOM отличаются. MIT |
| **5/5** | [tomorrow56/EBAZ4205_tutorial](https://github.com/tomorrow56/EBAZ4205_tutorial) — **выбран для организации наших LAB** | Vivado/Vitis 2024.2, LED, кнопки, PS/PL, Ethernet, HDMI/AXI4-Lite, ST7789/LVGL; [pin CSV](https://github.com/tomorrow56/EBAZ4205_tutorial/blob/main/tutorials/ebaz4205_pin_assign.csv) | Брать идеи модульного AXI4-Lite управления, тест-паттерны, MMCM/DRP, Linux-драйвер/приложение и модульное обучение; связать с нашей BRAM-лабораторией | HDL относится к примерам/платам расширения; HDMI и LCD **не встроены** в нашу базовую плату. Тактирование N18 проверить. MIT |
| **5/5** | [nightseas/ebit_z7010](https://github.com/nightseas/ebit_z7010) | Vivado/SDK 2018.3 базовый PS-проект: DDR3, SDIO, UART1, Ethernet MII через EMIO, GPIO LED; FSBL, DT, U-Boot | Образец рабочего Ethernet/PS7 и исходных boot-конфигураций; отделить минимальное ядро PS/EMIO от наших новых AXI IP | Репозиторий обозначен GPLv3-or-later; изменения/распространение требуют соблюдения GPL. Текущая NAND-система не является его образом |
| **4/5** | [har-in-air/EBAZ4205_PETALINUX](https://github.com/har-in-air/EBAZ4205_PETALINUX) | TCL генерация Vivado, PetaLinux 2022.2, SD boot, изменения Y3/X5/D24 | Забрать *метод* скриптовой сборки hardware XSA → Linux; фиксировать сборочную цепочку и детерминированные проверки | На авторской плате допаяны компоненты; LICENSE в корне не найден |
| **4/5** | [dave18/EBAZ4205-Daughter-Board](https://github.com/dave18/EBAZ4205-Daughter-Board) | Плата расширения: VGA, PS/2, SD, шаг контактов 2.54 мм, Gerber/схема | Взять концепцию переходника DATA→2.54 мм, разнести питание/сигналы и пометить контакты, добавить защиту | Для SD/PS2 нужны схемы питания и переделки 3.3 В; не повторять пайку вслепую; LICENSE в корне не найден |
| **4/5** | [alexlargacha/ebaz4205_fpga](https://github.com/alexlargacha/ebaz4205_fpga) | Vivado 2018.3, TCL создания проекта, HDL top/wrapper, constraints | Второй независимый источник методики восстановления аппаратного проекта; сравнить XDC и настройку IP | Реальную совместимость с нашим bitstream не установили; LICENSE в корне не найден |
| **3/5** | [Stavros/ebaz4205](https://github.com/Stavros/ebaz4205) | PetaLinux/Vivado 2019.1 и образ PYNQ/Jupyter | Идея удалённой Python-лаборатории FPGA; сравнить минимальный пользовательский интерфейс с тяжёлым Jupyter | 256 МиБ DDR и старые зависимости ограничивают применимость; только отдельный SD-образ; в README автор указывает GNU Licence |
| **3/5** | [Alex-Electron/ZX_BulbuLator](https://github.com/Alex-Electron/ZX_BulbuLator) — **выбран для изучения LED/KEY/HDMI** | Пример комплексного проекта ретрокомпьютера для EBAZ4205 с видеовыходом и органами управления | Использовать как справочный ориентир для [LAB-05](../tutorials/05_pl_led_key_adapter/README.md), [LAB-06](../tutorials/06_pl_hdmi_adapter/README.md) и дальнейшей KonSol; исследовать XDC и ресурсы PL | Сложная архитектура, другие варианты переходника; подтверждения совпадения разводки с 660269A_Y13 пока нет |
| **3/5** | [Hackaday: EBAZ4205 HDMI](https://hackaday.io/project/189164-fpgahdmi-up-to-1920x108060hz-for-35) | Физическая демонстрация вывода HDMI на EBAZ4205 | Идея компактной видеолаборатории после стабилизации PS/PL | Встроенного HDMI-разъёма на штатной плате нет; требуется переходник и корректная электрика/тайминг |

Дополнительные постоянные справочники: [распиновка mwalle](https://gist.github.com/mwalle/d8291e241075d82d1d420afa9302bd91), [xjtuecho Hardware Build States](https://github-wiki-see.page/m/xjtuecho/EBAZ4205/wiki/Hardware-Build-States.-What-you-may-or-not-have-fitted-on-your-board.), [JTAG/bitstream guide](https://github-wiki-see.page/m/xjtuecho/EBAZ4205/wiki/JTAG-configuration-and-bitstream-downloading-guide), [CodeAsm board notes](https://gist.github.com/CodeAsm/57d5856370546adbc41941ca716988f8).

## Разбивка на независимые повторно используемые блоки

| Блок | Источник | Наш статус | Правильное улучшение |
|---|---|---|---|
| A. Надёжная загрузка, сохранение NAND | Наши EBAZ-19/20 + xjtuecho + nightseas | Рабочий NAND rootfs, SSH, UART, RAM rescue описаны в нашем репо | Сохранить штатный NAND/bootloader/bitstream как контрольную точку; изменения тестировать отдельно на SD/в RAM |
| B. PS7 DDR/UART/SDIO/GEM | nightseas / KeitetsuWorks / har-in-air | DDR/UART/Ethernet под Linux работают, SD-разъём на *нашем* экземпляре не подтверждён | Автогенерация PS7 конфигурации, device tree, таблица конфликтов MIO/EMIO |
| C. Ethernet PHY/MII/EMIO и 25 MHz | darktjm / KeitetsuWorks / nightseas | Ethernet работает в текущем PL | Минимальный Ethernet-safe baseline, отдельная проверка варианта Y3 установлен/не установлен |
| D. Аппаратный паспорт и XDC | xjtuecho / mwalle / darktjm / tomorrow56 | Физическую ревизию платы ещё не сверяли по фото | Единый CSV pin → connector → bank → reserved/conflict/status, тесты XDC |
| E. UARTLite в PL | Наш EBAZ-20 | /dev/ttyUL2 0x42C00000, прежний обмен подтверждён | Протокол с версией, CRC, диагностикой, без перезаписи PL |
| F. AXI BRAM 8 KiB | Наш EBAZ-20 | 32 слова/128 байт *прочитаны* из 0x40000000 | В **собственном новом** проекте — mailbox/version/capabilities/handshake и тест без изменения штатной BRAM |
| G. AXI4-Lite управление новыми IP | tomorrow56 | Не реализовано в текущем проекте EBAZ | Компактный register map, write/readback, timeout, watchdog, тестбенч |
| H. Дисплей и игры | tomorrow56 / dave18 / Hackaday / ZX_BulbuLator | Физически не установлены/не проверены | Отдельная mezzanine-плата с безопасным питанием, видео и управлением |
| I. PYNQ / Python web UI | Stavros | Не развёрнуто | Рассмотреть после минимального работающего FPGA и оценки RAM; альтернативой может быть лёгкий веб-интерфейс |

## Рекомендуемая очерёдность

1. Зафиксировать аппаратный паспорт и наличие компонентов по фото обеих сторон. **Не изменять штатный bitstream**.
2. Получить/проверить локальную резервную копию раздела NAND bitstream `mtd5` вне GitHub и сопоставить заголовок с примером `top_ctrl` (само наличие снимка mtd6 не равно наличию снимка mtd5).
3. Собрать минимальный Vivado проект **вне штатной NAND** на базе PS/EMIO с сохранением Ethernet; сначала лишь синтез, XDC pin conflict checks и отчёт ресурса.
4. Добавить собственные AXI BRAM/mailbox и AXI4-Lite control IP с тестбенчем; осторожный аппаратный тест после обеспечения UART/JTAG recovery.
5. Разработать переходник DATA1–3 с индивидуальной проверкой напряжений, затем выбрать HDMI/LCD/VGA/игровую периферию.

## Правила происхождения и заимствования

- Таблицы сигналов и ссылки могут использоваться как справочные сведения, но перед платой расширения требуется сверка с оригинальной схемой и фактическим экземпляром.
- Лицензии: xjtuecho, KeitetsuWorks, tomorrow56 — MIT; nightseas — GPLv3-or-later; Stavros README — GNU; для darktjm, har-in-air, dave18 и alexlargacha LICENSE в корне при проверке не обнаружен. **Отсутствие LICENSE не означает свободное разрешение копировать код.**
- Не публиковать дампы NAND, заводские бинарные bitstream, закрытые ключи SSH или приватные серийные данные без отдельного правового и технического анализа.
- В проекте [EBAZ-21_BOARD_PINOUT_AND_FACTORY_FPGA_RU.md](EBAZ-21_BOARD_PINOUT_AND_FACTORY_FPGA_RU.md) сохраняется карта физических интерфейсов и границы доказанного о штатном PL.

## Актуализация 2026-11-07 — навигация и новые проверенные результаты

**Это канонический единый каталог сторонних разработок EBAZ4205.** Ссылка на него уже имеется в корневом [README](../README.md), раздел «EBAZ-21 — внешние проекты, схемы, порты и FPGA». Технические детали по отдельным узлам находятся в [EBAZ-21 аппаратная карта](EBAZ-21_BOARD_PINOUT_AND_FACTORY_FPGA_RU.md) и [EBAZ-23 PS MIO/EMIO](EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md). Они не заменяют настоящий каталог.

**Фактические обновления относительно исторической таблицы выше:**
- На **нашем** экземпляре microSD уже работает под **NAND Linux 4.6** без смены boot strap: `mmc0: new high speed SDHC card`, `SC16G 14.8 GiB`, `/dev/mmcblk0p1`, FAT/VFAT и автоматическое монтирование в `/run/media/mmcblk0p1`. Пометка «SD не подтверждён» в разделе B выше теперь устарела.
- Оба PS MIO входа SW2 (MIO20, Linux GPIO926) и SW3 (MIO32, GPIO938) **проверены физическим нажатием**. Совместимая с BusyBox версия теста запущена **прямо с SD**: [sdcard/EBAZ4205/tests/buttons](../sdcard/EBAZ4205/tests/buttons/README.md), `EBAZ23_SD_BUTTONS_V02_PASS`.
- У нас подтверждён **только факт обнаружения/автомонтирования SD и запуска теста**; hotplug, перенос Linux rootfs на SD и использование SD вместо NAND как boot device — другие, не выполненные опыты.

### Другие известные открытые разработки, полезные для следующих этапов

| Проект | Конкретный объект изучения | Что НЕ переносить без проверки |
|---|---|---|
| [trebisky/ebaz4205_miner](https://github.com/trebisky/ebaz4205_miner) | Экспериментальные PL-дизайны `blink1` (автономное LED) и `blink2/axi_gpio.c` (управление LED через AXI GPIO); пример разделения ARM↔PL | AXI GPIO **0x41200000 относится к авторскому bitstream**, его существование в заводском PL не подтверждено; не читать/писать этот MMIO-адрес на нашей работающей плате |
| [embed-me/meta-ebaz4205](https://github.com/embed-me/meta-ebaz4205) и [ebaz4205_buildroot](https://github.com/embed-me/ebaz4205_buildroot) | Независимые системы и примеры управления LED | Их собственная ОС, Device Tree и LED-логика **не** описывают автоматически нашу штатную NAND-систему |
| [tonyho/EBAZ4205-Minimum-Board-Operating-Configuration](https://github.com/tonyho/EBAZ4205-Minimum-Board-Operating-Configuration) | Фотографии и минимальный вариант запуска EBAZ4205; ориентир при идентификации элементов PCB | Не считать совпадение фотографии гарантией установленной обвязки и ревизии |
| [Elrori/EBAZ4205](https://github.com/Elrori/EBAZ4205) | Опубликованная разводка платы `ebit.pcb` (уже упоминалась в аппаратной карте) | Для производства/переработки и опубликования производных файлов требуется отдельно проверить происхождение и права |
| [torvalds/linux — zynq-ebaz4205.dts](https://github.com/torvalds/linux/blob/master/arch/arm/boot/dts/xilinx/zynq-ebaz4205.dts) | **Это не сторонний проект-прошивка**, а справочный upstream Device Tree, включая SDIO0 и MIO-кнопки | Linux mainline DTS не идентичен DTB нашего заводского PetaLinux 2016.4 |

**Источник и лицензия:** в расширенной таблице выше не выполнялась новая независимая проверка лицензий каждого дополнительно названного проекта. До копирования HDL, ПО, платы или текста проверять конкретный файл LICENSE, правообладателя и условия распространения.

**Новая навигационная норма:** все новые сторонние EBAZ4205-проекты первоначально добавлять **в этот атлас** (название, ссылка, оборудование/ОС, статус проверки, применимость, лицензия); только затем включать необходимые отдельные сведения в EBAZ-21/23 и рабочие лаборатории. Не плодить конкурирующие каталоги.

## Аудит 2026-11-08 — EBAZ-25: кандидаты на собственную совместимую PL

**Проверено через исходные репозитории GitHub, а не по пересказам:** ссылки и доступность ранее найденных репозиториев, ключевые RTL/Tcl/BD/XDC/DT, версии инструментария, различия между настоящей платой и сторонними модификациями. Исходные Ebang HDL **не найдены**. Этот раздел уточняет приоритеты первоначального атласа, а не создаёт новый каталог. Рабочий план — [EBAZ-25 compatible PL](EBAZ-25_COMPATIBLE_PL_RECONSTRUCTION_RU.md).

| Источник | Проверенный материал | Решение для EBAZ-25 |
|---|---|---|
| [KeitetsuWorks/EBAZ4205](https://github.com/KeitetsuWorks/EBAZ4205) | [Vivado 2021.2 Tcl](https://github.com/KeitetsuWorks/EBAZ4205/blob/master/vivado/ebaz4205.tcl), [полный PHY XDC](https://github.com/KeitetsuWorks/EBAZ4205/blob/master/vivado/export/ebaz4205/ebaz4205.srcs/constrs_1/imports/new/ebaz4205.xdc), PS7 MII/MDIO, **FCLK3 25 МГц → U18**, LED W13/W14, MIT | **Исходная база Ethernet/PS7/PHY clock**. Не содержит ожидаемых заводской Linux UARTLite и AXI BRAM |
| [tomorrow56/EBAZ4205_tutorial](https://github.com/tomorrow56/EBAZ4205_tutorial) | [CQ публикации](https://github.com/tomorrow56/EBAZ4205_tutorial/tree/main/cq_pub): `02_z7000_ps/files/ps_setting.tcl`, [AXI HDMI](https://github.com/tomorrow56/EBAZ4205_tutorial/tree/main/cq_pub/04_hdmi/hdmi_axi), PetaLinux 2024.2 [`fpga_load.sh`](https://github.com/tomorrow56/EBAZ4205_tutorial/blob/main/cq_pub/05_petalinux/files/example/fpga_load.sh), MIT | **Высокоприоритетный второй шаблон PS7/AXI**. Скрипт программирует через **fpga_manager + .bin**, не совместим непосредственно с нашим `/dev/xdevcfg` Linux 4.6 |
| [nightseas/ebit_z7010](https://github.com/nightseas/ebit_z7010) | [block design PS7](https://github.com/nightseas/ebit_z7010/blob/master/ebit_z7010.srcs/sources_1/bd/ebit_z7010_top/ebit_z7010_top.bd), DDR/SD/UART, MII/MDIO, DT, Vivado 2018.3, GNU GPL-3.0-or-later в LICENSE | Независимая проверка PS7/EMIO и совместимости базовых портов, не переносить в MIT-проект без соблюдения GPL |
| [har-in-air/EBAZ4205_PETALINUX](https://github.com/har-in-air/EBAZ4205_PETALINUX) | [Vivado 2022.2 Tcl](https://github.com/har-in-air/EBAZ4205_PETALINUX/blob/main/hw/ebit_z7010_proj_gen.tcl), EMIO GEM, PetaLinux | **Сверять PS7**, но на плате автора **добавлены Y3 25 МГц и X5 внешний PL-генератор**, что исключает безусловную совместимость с нашей ревизией |
| [alexlargacha/ebaz4205_fpga](https://github.com/alexlargacha/ebaz4205_fpga) | [Tcl](https://github.com/alexlargacha/ebaz4205_fpga/blob/master/ebaz4205.tcl), XDC, VHDL wrapper, EMIO MII/MDIO. **Внутри Tcl Vivado v2020.2**, хотя README предлагает команду для Vivado 2018.3 | Резервный независимый пример; перед импортом в Vivado 2025.2 разобраться в расхождении версий. Явный LICENSE не установлен |
| [blkf2016/ebaz4205](https://github.com/blkf2016/ebaz4205) | [Tcl Vivado 2019.1](https://github.com/blkf2016/ebaz4205/blob/master/ebaz4205.tcl), EMIO GEM, [XDC](https://github.com/blkf2016/ebaz4205/blob/master/ebaz4205.xdc), U-Boot 2019/Linux 5.1/Buildroot | **Дополнительный найденный источник**, ранее не включённый отдельной строкой. Для сравнения MIO, clock и Ethernet; не модель заводской Linux. LICENSE не обнаружен |
| [Leungfung/ebaz4205_hw](https://github.com/Leungfung/ebaz4205_hw) | [аппаратное руководство (китайский)](https://github.com/Leungfung/ebaz4205_hw/blob/master/Doc/ebaz4205_introduce.md), [схема](https://github.com/Leungfung/ebaz4205_hw/blob/master/sch/ebit4205.pdf): описано согласование 8-битного GMII PS7 с 4-битным PHY MII через concat/slice | **Дополнительный найденный аппаратный источник**, полезен при восстановлении структуры блоков; не копировать непроверенные фрагменты без лицензии |
| [embed-me/meta-ebaz4205](https://github.com/embed-me/meta-ebaz4205) и [embed-me/ebaz4205_buildroot](https://github.com/embed-me/ebaz4205_buildroot) | BSP/Device Tree, SD boot, Ethernet и LED; meta-layer прямо описывает **две ревизии PHY с/без генератора** | Изучать DT/различия физической обвязки; это **собственные дистрибутивы**, не драйверный контракт заводской NAND |
| [Stavros/ebaz4205](https://github.com/Stavros/ebaz4205) | PetaLinux/Vivado 2019.1, полнофункциональная PYNQ SD-система | Доказательство пригодности платы для Linux с FPGA; не заменяет наши AXI IP и NAND |
| [trebisky/ebaz4205_miner](https://github.com/trebisky/ebaz4205_miner) | `blink2`, [AXI GPIO в ARM-примере](https://github.com/trebisky/ebaz4205_miner/tree/master/blink2), bare-metal подход, GPL-2.0 | Для PS→PL программного управления. **Авторский AXI GPIO 0x41200000 не относится к нашей штатной PL** |
| [Alex-Electron/ZX_BulbuLator](https://github.com/Alex-Electron/ZX_BulbuLator) | [ARM↔PL AXI3](https://github.com/Alex-Electron/ZX_BulbuLator/tree/main/research/07-arm-control-plane), [PCAP Tcl через XSDB/JTAG](https://github.com/Alex-Electron/ZX_BulbuLator/blob/main/research/07-arm-control-plane/flash/pcap_load.tcl), HDMI/Z80 | Ценный пример реальных AXI-транзакций и PCAP **в отладочном/JTAG-контуре, не из штатной Linux**. Функциональность Ethernet не является базовым свойством этих битстримов. Адрес `0x40000000` у автора — **не** заводской AXI BRAM нашей платы |
| [xjtuecho/EBAZ4205](https://github.com/xjtuecho/EBAZ4205), [darktjm/ebaz](https://github.com/darktjm/ebaz) | Исходная плата, PCI/XDC и референсный код моста EMIO MII; darktjm отдельно отмечает отсутствие генерации CLK25 в своём примере | Эталон **схемы и пинов**, проверять ревизию и R1485/Y3; код darktjm без установленной лицензии не копировать |

**Принципиальное ограничение:** среди проверенных открытых проектов не обнаружен готовый, подтверждённо совместимый с **нашим заводским DTB Linux 4.6** полный комплект **GEM0 EMIO MII + CLK25 + AXI BRAM 8KiB @0x40000000 + UARTLite @0x42C00000 (IRQ)**. Этот комплект предстоит самостоятельно реализовать и проверить.

**Критерий продолжения:** сначала снять неизменяемый аппаратно-программный контракт из нашей работающей Linux, затем создать Vivado 2025.2 проект, зафиксировать DRC/STA, отдельно проверить безопасную процедуру загрузки и штатный cold-boot rollback. Не использовать `cat > /dev/xdevcfg` на работающей Linux с неподготовленными AXI-драйверами.

**Статус ссылок:** корневые репозитории, перечисленные в этом разделе, проверены доступными через GitHub на 2026-11-08; это **не** означает проверку всех бинарных архивов, сборок и плат на физическом оборудовании.


## Актуализация 2026-12-28 — аппаратные ревизии, Vivado Board Files и upstream Linux

**Контекст:** KonSol v0.7.3, собственный ETH125 bitstream, подтверждённый SSH DIRECT и AXI / Address Map Inspector. Все внешние сведения ниже имеют статус **REFERENCE** (или ограниченный статус доступа); новые аппаратные испытания не проводились. [Наш протокол](../evidence/public/KonSol-AXI-SSH-2026-12-28/README.md).

| Источник | Что проверено и чем полезен | Решение / ограничения |
|---|---|---|
| [The Okelo — Getting Started](https://theokelo.co.ke/getting-starting-with-ebaz4205-zynq-7000/) | Статья прочитана: опциональная комплектация, первый запуск, JTAG/SD, простые PL-опыты и полярность LED. | Дополнение к Quickstart и аппаратному паспорту. Описанные автором изменения boot strap, питания и Y3/R1485 не выполнять автоматически; наши UART→DDR→PCAP и TFTP уже проверены без JTAG. |
| [xjtuecho — Hardware Build States](https://github.com/xjtuecho/EBAZ4205/wiki/Hardware-Build-States.-What-you-may-or-not-have-fitted-on-your-board.) | Уже учтённый источник; проверена непосредственно Wiki. Различается наличие UART/JTAG-разъёмов, microSD, D24, Y3 (25 MHz), U67/U68. При некоторых вариантах PHY clock подаётся из PL. | При повторении опытов вести паспорт конкретного экземпляра с фото обеих сторон и статусом installed / absent / unknown. Не считать отсутствие Y3 обязательным поводом для пайки. |
| [Mindaugas — Creating Xilinx Vivado Board Files](https://www.hackster.io/mindaugas2/creating-xilinx-vivado-board-files-for-ebaz4205-a7b120) | Доступен индексированный текст статьи: Vivado 2020.1, схема XML 2.1, выбор PS7, DDR, MIO и presets AXI GPIO. Полная страница недоступна при открытии. | Метод создания собственного board package, не готовый проверенный preset для Vivado 2025.2. Сверять с [официальным UG895](https://docs.amd.com/r/en-US/ug895-vivado-system-level-design-entry/Adding-User-Boards-to-a-Repository). |
| [Michael Walle — EBAZ4205 pinout](https://gist.github.com/mwalle/d8291e241075d82d1d420afa9302bd91) | Уже учтённый точный Gist, прочитан полностью: MIO, NAND, SD, UART, RTC, DATA, PHY, LED, предполагаемые внешние PS↔PL clock-связи. | Независимая сверка схемы и нашего CSV. В источнике имеются неоднозначности: названия RMII при четырёх линиях данных, обозначение U18 как CLK_50M_PHY, неизвестная частота N18, несогласованные заголовки DATA1/DATA2 и знаки вопроса у clock-связей. Не переносить обозначения слепо; лицензия Gist не установлена. |
| [XyleMora/EBAZ4205](https://github.com/XyleMora/EBAZ4205) | README и корневой LICENSE прочитаны через GitHub: MIT; указан каталог [Board files](https://github.com/XyleMora/EBAZ4205/tree/main/Documents/Board%20files/) и схема. README обозначает BSP PetaLinux 2020.1, reference design и XDC как TBU. | Кандидат для изучения структуры board package, не источник готового BSP. Содержимое XML и совместимость пока не проверены; перед заимствованием проверить права конкретных файлов. |
| [AMD Embedded Software Downloads](https://www.amd.com/en/support/downloads/adaptive-socs-and-fpgas/embedded-software.html) | Официальный каталог AMD: EDF на базе Yocto сменяет PetaLinux; доступны сведения о прежних BSP и legacy SDK. [UG821 для Zynq-7000](https://docs.amd.com/r/en-US/ug821-zynq-7000-swdev/AMD-Embedded-Development-Framework), [PetaLinux](https://docs.amd.com/r/en-US/ug821-zynq-7000-swdev/Application-Development-Using-PetaLinux-Tools) указывают на прекращение поддержки PetaLinux после 2026.2. | Справочник инструментов для будущего собственного Linux. Не означает наличия готового EDF/BSP именно для EBAZ4205; PetaLinux 2026.1/2026.2, Buildroot и EDF рассматриваются как отдельные варианты; см. уточнение ниже. |

### Upstream Device Tree — важное уточнение для собственного Linux

Michael Walle — автор не только распиновки, но и принятого в Linux upstream описания EBAZ4205. Первоначальный [коммит 00c2747814cc](https://github.com/torvalds/linux/commit/00c2747814cc0067c7603c06dcef26a583cfe489) от 2021 года явно отмечал отсутствие поддержки NAND на тот момент. **Это историческое ограничение:** позднее была добавлена поддержка NAND, см. [изменения для Linux v5.15](https://lists.infradead.org/pipermail/linux-arm-kernel/2021-August/679972.html) и проверенный исходник [DTS v5.15](https://github.com/torvalds/linux/blob/v5.15/arch/arm/boot/dts/zynq-ebaz4205.dts). В современном [DTS](https://github.com/torvalds/linux/blob/master/arch/arm/boot/dts/xilinx/zynq-ebaz4205.dts) также присутствуют включённые узлы NAND и SMC. Лицензия DTS: GPL-2.0; ссылки и факты приведены без копирования файла.

| Узел | Upstream REFERENCE | Что сверять у нас |
|---|---|---|
| RAM / PS_CLK | 256 MiB; номинальный PS_CLK 33.333333 MHz | bdinfo и SLCR Clock Inspector; частота не является физическим измерением |
| GEM0 | MII, PHY address 0, reference rate 25 MHz, FCLK3 сохраняется включённым | Наш ETH125 работает с текущей PL, но рецепт [ETH125](../hardware/ebaz28-axi-gpio/README_ETH125_TEST_BIT_RU.md) указывает, что U18 не используется; отдельно проверить реальный источник PHY clock и совместимость нового DT с текущей PL. Не менять clock регистры по чужому примеру. |
| SD/UART/GPIO | SDIO0; card detect MIO34; UART1 MIO24/25; GPIO MIO20/32 в актуальном DTS | Сопоставить с MIO Inspector, реальной платой и проверенными кнопками |
| NAND | nfc0 и smcc в v5.15 и современном DTS | Проверить чтением с отдельного RAM/SD Linux; NAND layout, ECC, MTD и заводской JFFS2 не считать совместимыми автоматически. Никакой записи/стирания до отдельного решения. |
| PL AXI | Не задаёт наш AXI GPIO 0x41200000; не описывает заводские AXI BRAM/UARTLite | Сопоставить с XSA, адресной картой Vivado, фактическим bitstream и снимком Linux; добавить только действительно реализованные устройства. |

### Задачи, которые следуют из обзора (PENDING)

1. Подготовить паспорт аппаратных комплектаций (Y3/R1485, D24, microSD, UART/JTAG, RTC, X5, optocouplers); не менять плату ради совпадения с чужим примером.
2. Сформировать собственные `board.xml`, `part0_pins.xml`, `preset.xml` из проверенной аппаратной карты и текущего PS7 проекта. Проверить XML и Vivado board validation, сравнить DDR/MIO/FCLK/pinout и отчёты STA/DRC с ETH125. Хранить board repository в проекте, а не в каталоге установки Vivado.
3. Для следующего этапа KonSol предусмотреть сравнение трёх независимых описаний: **Vivado/XSA (ожидаемая аппаратная конфигурация) ↔ Device Tree (декларация) ↔ Linux runtime (выделенные ресурсы и драйверы)**. Извлекать информацию по SSH без обращения к неизвестным MMIO-адресам.
4. При подготовке минимального Linux использовать upstream DTS как внешний контрольный образец, а не заменять им заводской DTB без сверки. Сначала загрузка экспериментального ядра/DTB в RAM либо отдельная SD, проверка UART/Ethernet/SD/GPIO и безопасное чтение NAND; отдельная проверка cold boot. Сохранить рабочую NAND как резерв до независимой загрузки собственной системы.

### Уточнение: PetaLinux 2026 остаётся в плане

**PetaLinux 2026 — REFERENCE / PENDING:** UG1144 [2026.1 Introduction](https://docs.amd.com/r/2026.1-English/ug1144-petalinux-tools-reference-guide/Introduction) подтверждает ARM SDK и System Device Tree для Zynq-7000. [UG1144 2026.2 — Zynq 7000](https://docs.amd.com/r/en-US/ug1144-petalinux-tools-reference-guide/Zynq-7000) (11.11.2026) описывает создание Zynq-проекта, импорт XSA и FPGA Manager; [загрузка SD](https://docs.amd.com/r/en-US/ug1144-petalinux-tools-reference-guide/Booting-PetaLinux-Image-on-Hardware-with-an-SD-Card) включает Zynq-7000. Завершение поддержки после 2026.2 не означает исчезновения инструментария. PetaLinux 2026.1/2026.2 остаётся самостоятельным приоритетным кандидатом на новый BSP EBAZ4205 наряду с Buildroot и EDF. Проверить соответствие версий Vivado/Vitis/XSA/SDT, требования к хосту, 256 MiB DDR, драйверы, MII/PHY clock и DT, сначала RAM или отдельная SD без записи NAND. Готовый BSP и успешная сборка/загрузка для нашей платы пока не подтверждены. Старую NAND Linux 2016.4 не обновлять на месте до испытаний нового образа.
