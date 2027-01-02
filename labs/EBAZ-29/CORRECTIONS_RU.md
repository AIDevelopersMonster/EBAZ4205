# EBAZ-29 · Единый журнал исправлений

## Точка продолжения · 02.01.2027

**[29.19 завершена](part-19/README.md). Далее 29.20 · DT-06 и TOOL-01.** [Дорожная карта](../../ROADMAP.md)

**[EBAZ-29.18 · RSTC и Reset Inspector](part-18/README.md)** · [Видео](https://youtu.be/9GPXBb0OYwM) · [KonSol v1.9.1](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-18/KonSol-1.9.1.zip) · [Весь комплект](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-18/EBAZ-29.18.zip)

**[29.15 · DT Configurator 0.2](part-15/README.md)** · [Видео](https://youtu.be/T-n03Cik7Qw) · [Профиль ETH125](part-15/configurator/profiles/eth125.json) · [Проверка без платы](part-15/verify.py) · [Стенд](part-15/board.json)

**[29.14 · KonSol 1.8.0 на плате](part-14/README.md)** · [Граф clocks](part-14/links.csv) · [Автономная проверка](part-14/verify.py)

**[EBAZ-29.13 · Clock Inspector и KonSol v1.8.0](part-13/README.md)** · [Видео](https://youtu.be/yr10Edn5t5k) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/KonSol_EBAZ_Loader_v1.8.0.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/EBAZ-29.13.zip) · PLL, FCLK, GEM0 и потребители DT v1.2.

**[EBAZ-29.12 · SLCR Inspector и KonSol v1.7.0](part-12/README.md)** · [Видео](https://youtu.be/ih831w2juK0) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-12/KonSol_EBAZ_Loader_v1.7.0.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-12/EBAZ-29.12.zip) · SYSCON / REGMAP, DT v1.2.

**[EBAZ-29.11 · GIC и KonSol v1.6.1](part-11/README.md)** · [Видео](https://youtu.be/f0X6CPEMMRc) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/KonSol_EBAZ_Loader_v1.6.1.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/EBAZ-29.11.zip) · eth0 CPU0 → CPU1 → CPU0, DT v1.2 без изменений.

**[EBAZ-29.10 · Шина AMBA в Device Tree v1.2](part-10/README.md)** · simple-bus, ranges, Ethernet, SLCR и CLKC · [ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-10/EBAZ-29.10.zip) · [Проверка SSH и офлайн](part-10/check.py)

**[EBAZ-29.9 · KonSol v1.5.0 и Device Tree v1.2](part-9/README.md)** · [Видео](https://youtu.be/zJEPfizjyYk) · [Скачать KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/KonSol_EBAZ_Loader_v1.5.0.zip) · [Вся лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/EBAZ-29.9.zip) · [DT-03 PASS](part-9/BOARD_RU.md)

**[EBAZ-29.8 · VCCPINT и Device Tree v1.1](part-8/README.md)** · [Видео](https://youtu.be/M4yABR4lxgg) · [Комплект ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-8/EBAZ-29.8.zip) · [DT-02 PASS](part-8/BOARD_RU.md)

**[EBAZ-29.7 · Собственный Device Tree из DDR](part-7/README.md)** · [Видео](https://youtu.be/Xe35LXHjFW4) · [KonSol 1.4.1 + ETH125 + проекты ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-7/EBAZ-29.7-KonSol-1.4.1.zip) · [Протокол](part-7/BOARD_RU.md) · [Повторение](part-7/REPRODUCE.md)

В каждом выпуске берём один-два ID. Для каждого результата указываем версию дерева, аппаратную конфигурацию и источник проверки.

**Исходная конфигурация 29.15–29.16.** [Снимок Linux](part-15/evidence/live.webp) · [Сверка с ETH125](part-15/evidence/eth125.png) · [Выдержки из сеанса](part-15/evidence/session.txt). Модель KonSol EBAZ4205 ETH125 v1.3-test GPIO. В Linux 45 узлов, 276 свойств, 29 связей драйверов и 0 предупреждений phandle. Сборщик насчитал 25 ссылок clocks.

Основания решений — схема и комплектация конкретной платы, документация Zynq, фактический проект Vivado/XSA и опыт на стенде. Заводские файлы сохраняем для восстановления и истории. Их совпадение с новым деревом не является условием приёмки.

## Очередь Device Tree

| ID | Источник и наблюдение | Действие и критерий закрытия |
|---|---|---|
| DT-01 | [29.1](part-1/BOARD_RU.md), [29.7](device-tree/ebaz4205-eth125.dts) · в исходном корне нет model, в рабочем есть draft | **Проверено на плате.** [Live Linux](part-7/BOARD_RU.md) показал KonSol EBAZ4205 ETH125. [Проект без draft](part-7/build/ebaz4205-video.json). Исторический пример сохранён. |
| DT-02 | [29.1](part-1/BOARD_RU.md) · compatible содержит только xlnx,zynq-7000 | **[Проверено на плате](part-8/BOARD_RU.md)**. В v1.1 первым добавлен ebang,ebaz4205, вторым остался xlnx,zynq-7000. Изменились только compatible и model. |
| DT-03 | [29.1](part-1/BOARD_RU.md) · unit_address_vs_reg у /fixedregulator@0 | **[DT-03 PASS, 29.9](part-9/BOARD_RU.md)**. Узел /regulator-vccpint, phandle 2, драйвер reg-fixed-voltage. Предупреждение для регулятора устранено. Для v1.2 используйте [verify.sh](part-9/verify.sh). |
| DT-04 | [29.3](part-3/BOARD_RU.md) · /memory имеет reg без адреса в имени | **PASS · 29.17.** [memory@0](part-18/dt/changes.diff), System RAM 00000000–0fffffff, 256 МиБ. |
| DT-05 | [29.7](device-tree/README.md) · /pmu имеет две области reg | **PASS · 29.17.** [pmu@f8891000](part-18/dt/check.sh), обе области reg и IRQ сохранены, драйвер armv7-pmu. PMU-01 отдельно. |
| DT-06 | [29.1](part-1/BOARD_RU.md) · 46 clocks_property при обратной сборке | **Частично · 29.20.** В 29.14 проверены 46 ссылок v1.2, в 29.15 сборщик проверил 25 ссылок нового дерева. Это отдельная проверка от предупреждений dtc. В [рабочем DTS](device-tree/ebaz4205-eth125.dts) уже есть метки clocks и interrupt-parent. Проверить оставшиеся phandle и linux,phandle, каждую ссылку сверять по провайдеру и аргументам. Проверить предупреждения на исходнике и декомпиляции раздельно. |
| BOOT-01 | [29.1](part-1/BOARD_RU.md), [29.3](part-3/BOARD_RU.md) · /chosen/bootargs различается до и после загрузчика | **Открыто.** Загрузка 29.15 прошла, полную сверку параметров сохранить отдельно. Вынести root и параметры конкретного носителя в профиль запуска. Пока сохранить ttyPS0,115200 и JFFS2. Сверить /chosen, /proc/cmdline и фактический mountinfo с 31:6 для текущего профиля. |
| BOOT-02 | [29.3](part-3/BOARD_RU.md) · резерв 0x0f2fe000 длиной 0x3000 присутствует в снимке FDT | **Проверено до передачи в 29.15.** В файле 7735 байт резерв сохранён. После его удаления и Авто-MAC в DDR 7719 байт. Сравнение карт после U-Boot остаётся открытым. **Исправлено в локальном опыте 29.7.** Для нового загрузочного DTS исключить именно старый резерв после сверки размещения. Проверить карту резервов до и после U-Boot. Другие резервы сохранять. |
| NET-01 | [29.3](part-3/BOARD_RU.md) · local-mac-address менялся при загрузке | **Частично.** В 29.15 воспроизведена CRC32 E11EAC22 с адресом стенда. На другой плате использовать её собственный ethaddr. Проверить local-mac-address, eth0 и обмен. |
| PL-01 | [29.2](part-2/BOARD_RU.md) · serial2 → UART Lite 0x42c00000, ttyUL2 зарегистрирован | **Выполнено для ETH125 · 29.15.** UARTLite отсутствует в карте проекта. Из DT исключены serial@42c00000 и serial2. Неиспользуемый PS UART0 и serial1 также в резерве. Консоль serial0 → UART1 @e0001000 сохранена. |
| PL-02 | [План ETH125](../../docs/EBAZ-29_DEVICE_TREE_RU.md) · BRAM 0x40000000 | **Выполнено для ETH125 · 29.15.** В отчёте маршрутизации RAMB36 и RAMB18 равны нулю, сегмента BRAM нет. Узел убран из рабочего DT, сохранён в v1.2. DDR не изменялась. |
| PL-03 | [29.2](part-2/BOARD_RU.md), [LED6](../../docs/AXI_GPIO/LED/README.md) · AXI GPIO 0x41200000 | **Частично · 29.15.** AXI GPIO 0x41200000, 64 КиБ, два выхода одного канала, FCLK0, без IRQ. Четыре состояния LED6 проверены в U-Boot и Linux, DATA через 5 с = 3. Устройство зарегистрировано, UNBOUND. CONFIG_GPIO_XILINX отключён. После 29.20 проверить gpiochip и LED6 через драйвер собственного ядра, восстановить состояние. При привязке драйвера исключить прямые записи MMIO. |
| NET-02 | [Протокол 29.19](part-19/README.md) | **Связь проверена.** U-Boot DHCP и ping по архиву ETH125. Linux macb, MII через EMIO, PHY 0, 100 Full, ping 10/10. Отдельно остаётся rx_dropped +10 за 10 с. У PHY собственный кварц, предупреждение macb о 25 МГц сохранено, инструментальных измерений не было. |

## Ядро, инструменты и аппаратные вопросы

| ID | Источник | Решение или опыт |
|---|---|---|
| RST-01 | [29.12 · SLCR](part-12/README.md) | **PASS · 29.18.** [rstc@200](part-18/README.md), syscon 4, reset_zynq, явных ссылок resets нет. Без подачи сбросов. |
| PIN-01 | [MIO](part-19/MIO.md) · [EMIO](part-19/EMIO.md) | **Проверено · 29.19.** zynq-pinctrl привязан, pinctrl-* отсутствуют. Из 54 MIO 13 оставлены в [резерве](https://github.com/AIDevelopersMonster/EBAZ4205/issues/2). 64 GPIO EMIO включены в PS7, наружу не выведены. 42 кандидата на DATA без проверки монтажа. |
| SPI-01 | [29.2](part-2/BOARD_RU.md) | **Для текущего стенда перенесено в резерв · 29.15.** SPI1 выведен на MIO46–50, подключённый клиент не найден. Удалены spi@e0007000 и alias spi0. При расширении вернуть из v1.2 и проверить CS, уровни, драйвер и обмен. |
| CPU-01 | [29.4](part-4/BOARD_RU.md) | Две OPP при 1 В, cpufreq-dt.0 без драйвера. Связь cpu0-supply → VCCPINT подтверждена в 29.8, общий clock 3 рассмотрен в 29.4. В своём ядре проверить CONFIG_CPUFREQ_DT и политику CPUFreq. Номинал DT не заменяет измерение напряжения. |
| CACHE-01 | [29.5](part-5/BOARD_RU.md) | **Учесть в диагностике.** PL310 включён, 512 КиБ, 8 путей. Учитывать раннюю инициализацию PL310 и SCU при отсутствии driver или cache в sysfs. Оснований менять задержки нет. |
| SMP-01 | [29.6](part-6/BOARD_RU.md) | **PASS · [29.16](#regression-2916).** Повтор same/split на v1.3 завершён. Тест общей памяти остаётся отдельной задачей. |
| MOD-01 | [29.6 · карточка XADC](part-6/MOD-01.md) | **До конца курса отложено.** Все raw нулевые. В KonSol показывать «Нет данных». При возвращении проверить VCCADC и опору на конкретной ревизии. Необходимость двух перемычек не установлена. Без пайки и длительного стресс-теста. |
| PMU-01 | [29.7](device-tree/README.md) | Драйвер зарегистрирован. В собственной среде проверить реальный счёт событий на обоих ядрах и отдельно IRQ переполнения. Пустая выдача grep до запуска счётчиков не доказывает неисправность. |
| TOOL-01 | [Сборка 29.7](device-tree/build.sh) | **Частично · 29.15.** Конфигуратор проверил 51 комбинацию и четыре профиля. В 29.20 сверить изменения относительно предыдущей ревизии. Ограничение на model относится только к историческому скрипту 29.7. |
| TOOL-02 | Сеанс KonSol 29.7, дополнение автора | В 1.4.1 доступна загрузка одного DTB без фиксированного SHA. Проверить отдельно отчёт о готовности U-Boot и копирование монитора на Windows. |
| OBS-01 | [29.1](part-1/BOARD_RU.md), [29.3](part-3/BOARD_RU.md) | **Исследовать отдельно.** Назначение хвоста FDT в 1063 байта неизвестно. Полный исходный NAND DTB не архивирован в опыте 29.3. При необходимости снять локальную копию только чтением с проверкой totalsize. |
| OBS-02 | [29.1](part-1/BOARD_RU.md) | Расхождение df 27,3 и du 10,3 МиБ на SD не объяснено. Проверить при работе с SD. Загрузка с SD пока не подтверждена. |
| OBS-03 | [29.3](part-3/BOARD_RU.md) | **PASS · [29.16](#regression-2916).** Баланс памяти повторно проверен. Сохраняем полный размер DDR в reg. |

## Что уже проверено на плате в 29.7

Дополнение по журналу пользователя. [Публичный черновик](device-tree/README.md) прошёл автономную сборку. На плате запускали отдельный локальный DTB с индивидуальным MAC и без старого резерва FDT. Передача в DDR 0x02000000, 11 279 байт, CRC32 1D4AC92B. Linux показал `KonSol EBAZ4205 ETH125 (EBAZ-29.7 draft)`, 4.6.0-xilinx, MemTotal 252032 КиБ, CPU 0–1 online, armv7-pmu, carrier 1. В cmdline указан mtdblock6. Проверка не охватывала все устройства PL. Публичный DTS этим запуском побайтно не проверялся.

## Как вести журнал дальше

1. Выбрать 1–2 ID. Указать версию проекта PL, ядро, ожидаемые изменения и способ возврата.
2. Сохранить diff, вывод dtc, размер и хеш сборки. Для сравнения использовать также [сторонние проекты](../../docs/EBAZ-29_DEVICE_TREE_RU.md) с фиксацией ревизии, DTSI и версии ядра.
3. Загрузить из DDR без прошивки NAND. Сравнить Capture All до и после, консоль, корень, Ethernet и затронутый узел.
4. Обновить строку, результаты и указатель следующего выпуска здесь и в ROADMAP.md одним коммитом. При неудаче сохранить результат и следующий шаг. Исключить ключи, личные адреса и необработанные дампы.

| Часть | ID | Результат | Доказательство |
|---|---|---|---|
| 29.7 | DT-01, BOOT-02, NET-01 | Локальный опыт выполнен, на момент опыта перенос в рабочее дерево был открыт | Сводка выше |
| 29.7 · повтор | DT-01, TOOL-02 | Свойство model без draft подтверждено по SSH. Вариант v1.0 собран автономно | [Протокол](part-7/BOARD_RU.md) |
| 29.8 | DT-02 | v1.1, изменены model и compatible. Проверена связь CPU и VCCPINT. | [Стенд](part-8/BOARD_RU.md) |
| 29.9 | DT-03 | v1.2, regulator-vccpint, сохранены phandle и драйвер. | [Стенд](part-9/BOARD_RU.md) |
| 29.10 | AMBA | Разобраны simple-bus, ranges и reg. Сверены GEM0 с /proc/iomem и отображение SLCR для CLKC. | [Опыт](part-10/README.md) |
| 29.11 | GIC | SPI 22 → GIC 54 → Linux IRQ 148 в данном сеансе. При переносе eth0 на CPU1 прирост 0 и 24. Маска 3 и цель CPU0 восстановлены. | [GIC Inspector](part-11/README.md) |
| 29.12 | SLCR | Одно физическое окно, два отображения. Проверены связи CLKC, RSTC и PINCTRL. Подробный разбор двух последних впереди. | [SLCR Inspector](part-12/README.md) |
| 29.13 | CLKC | PS_CLK по DT 33 333 300 Гц, расчёт PLL и делителей. Живую сверку перенесли на 29.14. | [Clock Inspector](part-13/README.md) |
| 29.14 | DT-06 | 46 ссылок v1.2 у 28 узлов, 40 разных ID, 16 ссылок у disabled. DT не изменяли. | [Таблица](part-14/links.csv) |
| 29.15 | PL-01…03, TOOL-01 | 60 → 50 → 44 → 45 узлов. Из v1.2 убраны десять disabled, I²C0 с RTC, UART0, SPI1, BRAM и UARTLite. Добавлен AXI GPIO. | [Отчёт](part-15/configurator/out/eth125/report.json), [фото X3 и Y2](part-15/evidence/rtc.jpg), [протокол](part-15/evidence/session.txt) |
| 29.16 | OBS-03, SMP-01 | Контроль после смены DTB, без отдельного выпуска. | [Результаты](#regression-2916) |
| 29.17 | DT-04, DT-05 | Проверка имён узлов на стенде. | [Файлы](part-18/dt/) |
| 29.18 | RST-01 | Reset Inspector, автоматический контроль PASS. | [Данные](part-18/evidence/board.json) |
| 29.19 | PIN-01, NET-02 | Карта базовой платы, ETH125 и проверка сети. | [Протокол](part-19/README.md) · [Vivado](part-19/evidence/eth125.txt) |

Перед удалением RTC проверены пустые площадки X3 и Y2. Варианты расширения храним в исходниках v1.2. Изменение DT само по себе не переключает MIO и не программирует PL. Причина прежнего Bus error при неизвестной PL не установлена. Доступ MMIO подтверждён после загрузки проверенной ETH125.

**Отдельные задачи.** Повтор SMP-01 не закрывает тест общей памяти. DT-05 не закрывает PMU-01. В инспекторе KonSol требуется проверить отображение нулевых 32-битных свойств AXI GPIO. В [снимке](part-15/evidence/live.webp) они выглядят как пустые строки.

<a id="regression-2916"></a>
## 29.16 · Контроль DDR и SMP после смены DTB

02.01.2027 · KonSol EBAZ4205 ETH125 v1.3-test GPIO · Linux 4.6.0-xilinx #5 SMP PREEMPT. По выводу терминала стенда. Дерево оставлено без изменений.

- **DDR.** `/memory/reg = <0 0x10000000>`, System RAM 0x00000000–0x0FFFFFFF, 256 МиБ. MemTotal 252044 КиБ против 252032 в 29.3. Баланс в КиБ после освобождения init: 234636 + 16384 (CMA) + 1024 = 252044. Вне MemTotal осталось 10100 КиБ. Разница +12 КиБ совпадает с размером старого резерва FDT. Причина не установлена отдельным сравнительным опытом.
- **SMP.** CPU0 и CPU1 online, core_id 0 и 1, пакет 0. Привязка к обоим ядрам и к каждому отдельно проверена. [Методика 29.6](part-6/REPRODUCE.md), один прогон, N = 230000. Оператор подтвердил проверку `check.py` для `EBAZ29-6-20270102-043438-604666.log`. Исходный лог в репозиторий не приложен.

| Режим | 29.6, с | 29.16, с | CPU0 | CPU1 |
|---|---:|---:|---:|---:|
| idle | 2,02 | 2,01 | 0,5% | 0% |
| seq | 1,98 | 1,97 | 0% | 99,5% |
| auto | 0,99 | 1,00 | 99% | 100% |
| same | 2,00 | 2,00 | 100% | 0,5% |
| split | 1,01 | 1,00 | 100% | 99% |

**PASS.** Для двух независимых задач seq/auto = 1,97×, same/split = 2,00×. В пределах этого прогона признаков регрессии нет. Проверка охватывает карту памяти и распределение нагрузки, без теста ячеек DDR или обмена через общую память.
