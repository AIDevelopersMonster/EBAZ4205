# EBAZ-29 · Единый журнал исправлений

**[EBAZ-29.13 · Clock Inspector и KonSol v1.8.0](part-13/README.md)** · [Видео](https://youtu.be/yr10Edn5t5k) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/KonSol_EBAZ_Loader_v1.8.0.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/EBAZ-29.13.zip) · PLL, FCLK, GEM0 и потребители DT v1.2.

**[EBAZ-29.12 · SLCR Inspector и KonSol v1.7.0](part-12/README.md)** · [Видео](https://youtu.be/ih831w2juK0) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-12/KonSol_EBAZ_Loader_v1.7.0.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-12/EBAZ-29.12.zip) · SYSCON / REGMAP, DT v1.2.

**[EBAZ-29.11 · GIC и KonSol v1.6.1](part-11/README.md)** · [Видео](https://youtu.be/f0X6CPEMMRc) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/KonSol_EBAZ_Loader_v1.6.1.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/EBAZ-29.11.zip) · eth0 CPU0 → CPU1 → CPU0, DT v1.2 без изменений.

**[EBAZ-29.10 · Шина AMBA в Device Tree v1.2](part-10/README.md)** · simple-bus, ranges, Ethernet, SLCR и CLKC · [ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-10/EBAZ-29.10.zip) · [Проверка SSH и офлайн](part-10/check.py)

**[EBAZ-29.9 · KonSol v1.5.0 и Device Tree v1.2](part-9/README.md)** · [Видео](https://youtu.be/zJEPfizjyYk) · [Скачать KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/KonSol_EBAZ_Loader_v1.5.0.zip) · [Вся лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/EBAZ-29.9.zip) · [DT-03 PASS](part-9/BOARD_RU.md)

**[EBAZ-29.8 · VCCPINT и Device Tree v1.1](part-8/README.md)** · [Видео](https://youtu.be/M4yABR4lxgg) · [Комплект ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-8/EBAZ-29.8.zip) · [DT-02 PASS](part-8/BOARD_RU.md)

**[EBAZ-29.7 · Собственный Device Tree из DDR](part-7/README.md)** · [Видео](https://youtu.be/Xe35LXHjFW4) · [KonSol 1.4.1 + ETH125 + проекты ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-7/EBAZ-29.7-KonSol-1.4.1.zip) · [Протокол](part-7/BOARD_RU.md) · [Повторение](part-7/REPRODUCE.md)

Срез 31.12.2026 · EBAZ4205 · XC7Z010 · ETH125. В каждой следующей части берём **один-два ID**. Сохраняем ID и историю закрытых пунктов. Участники и ИИ начинают с этой страницы.

**29.8 · DT-02 PASS.** Сопоставлены cpu0-supply и phandle VCCPINT. В 29.9 закрыто DT-03. Далее изучаем AMBA.

Основания решений — схема и комплектация конкретной платы, документация Zynq, фактический проект Vivado/XSA и опыт на стенде. Заводские файлы сохраняем для восстановления и истории. Их совпадение с новым деревом не является условием приёмки.

## Очередь Device Tree

| ID | Источник и наблюдение | Действие и критерий закрытия |
|---|---|---|
| DT-01 | [29.1](part-1/BOARD_RU.md), [29.7](device-tree/ebaz4205-eth125.dts) · в исходном корне нет model, в рабочем есть draft | **Проверено на плате.** [Live Linux](part-7/BOARD_RU.md) показал KonSol EBAZ4205 ETH125. [Проект без draft](part-7/build/ebaz4205-video.json). Исторический пример сохранён. |
| DT-02 | [29.1](part-1/BOARD_RU.md) · compatible содержит только xlnx,zynq-7000 | **[Проверено на плате](part-8/BOARD_RU.md)**. В v1.1 первым добавлен ebang,ebaz4205, вторым остался xlnx,zynq-7000. Изменились только compatible и model. |
| DT-03 | [29.1](part-1/BOARD_RU.md) · unit_address_vs_reg у /fixedregulator@0 | **[DT-03 PASS, 29.9](part-9/BOARD_RU.md)**. Узел /regulator-vccpint, phandle 2, драйвер reg-fixed-voltage. Предупреждение для регулятора устранено. Для v1.2 используйте [verify.sh](part-9/verify.sh). |
| DT-04 | [29.3](part-3/BOARD_RU.md) · /memory имеет reg без адреса в имени | Проверить переход на memory@0 и обновить потребителей пути. Сохранить reg = <0 0x10000000>, проверить System RAM 0–0x0fffffff и отсутствие предупреждения. |
| DT-05 | [29.7](device-tree/README.md) · /pmu имеет две области reg | Проверить pmu@f8891000 по первой области и зависимости старого пути. Сохранить обе области по 4 КиБ, &gic и INTID 37/38. Проверить of_node, armv7-pmu и отсутствие предупреждения. |
| DT-06 | [29.1](part-1/BOARD_RU.md) · 46 clocks_property при обратной сборке | **Частично.** В [рабочем DTS](device-tree/ebaz4205-eth125.dts) уже есть метки clocks и interrupt-parent. Проверить оставшиеся phandle и linux,phandle, каждую ссылку сверять по провайдеру и аргументам. Проверить предупреждения на исходнике и декомпиляции раздельно. |
| BOOT-01 | [29.1](part-1/BOARD_RU.md), [29.3](part-3/BOARD_RU.md) · /chosen/bootargs различается до и после загрузчика | Вынести root и параметры конкретного носителя в профиль запуска. Пока сохранить ttyPS0,115200 и JFFS2. Сверить /chosen, /proc/cmdline и фактический mountinfo с 31:6 для текущего профиля. |
| BOOT-02 | [29.3](part-3/BOARD_RU.md) · резерв 0x0f2fe000 длиной 0x3000 присутствует в снимке FDT | **Исправлено в локальном опыте 29.7.** Для нового загрузочного DTS исключить именно старый резерв после сверки размещения. Проверить карту резервов до и после U-Boot. Другие резервы сохранять. |
| NET-01 | [29.3](part-3/BOARD_RU.md) · local-mac-address менялся при загрузке | **Локально проверено при подготовке.** Для повторяемой сборки определить источник индивидуального MAC. Проверить совпадение дерева и eth0 и обмен по сети. Исключить адрес из публичных данных. |
| PL-01 | [29.2](part-2/BOARD_RU.md) · serial2 → UART Lite 0x42c00000, ttyUL2 зарегистрирован | Сверить с XSA именно загруженной PL. При отсутствии IP отключить узел и убрать зависимый alias вместе. Проверить ttyPS0 → e0001000, ttyPS1 → e0000000 и консоль. |
| PL-02 | [План ETH125](../../docs/EBAZ-29_DEVICE_TREE_RU.md) · BRAM 0x40000000 | Сверить Address Editor и аппаратный проект. Отключать только при подтверждённом отсутствии. Пустая строка в iomem или отсутствие драйвера ничего не доказывает. |
| PL-03 | [29.2](part-2/BOARD_RU.md), [LED6](../../docs/AXI_GPIO/LED/README.md) · AXI GPIO 0x41200000 | Сверить диапазон, каналы, ширину, направления, тактирование и полярность по Vivado и XDC. Добавить узел для соответствующей PL. В своём ядре включить CONFIG_GPIO_XILINX, проверить gpiochip и LED6 с восстановлением состояния. Линии PS GPIO 54/55 из чужого EMIO сюда не переносить. |
| NET-02 | [29.2](part-2/BOARD_RU.md), [источники](../../docs/EBAZ-29_DEVICE_TREE_RU.md) · GEM0, macb | Сверить PHY 0, MII через EMIO, реальные тактовые сигналы и pinctrl. Не копировать rgmii-id и чужие настройки FCLK. Проверить carrier, скорость и фактическую передачу в Linux и U-Boot отдельно. |

## Ядро, инструменты и аппаратные вопросы

| ID | Источник | Решение или опыт |
|---|---|---|
| SPI-01 | [29.2](part-2/BOARD_RU.md) | cdns-spi зарегистрирован, дочерних устройств нет, CONFIG_SPI_SPIDEV выключен. Сначала проверить подключённое устройство, CS и напряжение, затем его binding и драйвер. Проверить обмен. |
| CPU-01 | [29.4](part-4/BOARD_RU.md) | Две OPP при 1 В, cpufreq-dt.0 без драйвера. Связь cpu0-supply → VCCPINT подтверждена в 29.8, общий clock 3 рассмотрен в 29.4. В своём ядре проверить CONFIG_CPUFREQ_DT и политику CPUFreq. Номинал DT не заменяет измерение напряжения. |
| CACHE-01 | [29.5](part-5/BOARD_RU.md) | **Учесть в диагностике.** PL310 включён, 512 КиБ, 8 путей. Учитывать раннюю инициализацию PL310 и SCU при отсутствии driver или cache в sysfs. Оснований менять задержки нет. |
| SMP-01 | [29.6](part-6/BOARD_RU.md) | **Повторить после смены DTB.** Короткий тест same/split с проверкой сумм, affinity и загрузки обоих ядер. online 0-1 подтверждает доступность. Отдельный тест общей памяти остаётся открытым. |
| MOD-01 | [29.6 · карточка XADC](part-6/MOD-01.md) | **До конца курса отложено.** Все raw нулевые. В KonSol показывать «Нет данных». При возвращении проверить VCCADC и опору на конкретной ревизии. Необходимость двух перемычек не установлена. Без пайки и длительного стресс-теста. |
| PMU-01 | [29.7](device-tree/README.md) | Драйвер зарегистрирован. В собственной среде проверить реальный счёт событий на обоих ядрах и отдельно IRQ переполнения. Пустая выдача grep до запуска счётчиков не доказывает неисправность. |
| TOOL-01 | [Сборка 29.7](device-tree/build.sh) | Сохранить воспроизводимость исторического опыта. Для следующих редакций проверять заявленный набор правок относительно предыдущей собственной версии. Сейчас скрипт допускает только конкретный model. |
| TOOL-02 | Сеанс KonSol 29.7, дополнение автора | В 1.4.1 доступна загрузка одного DTB без фиксированного SHA. Проверить отдельно отчёт о готовности U-Boot и копирование монитора на Windows. |
| OBS-01 | [29.1](part-1/BOARD_RU.md), [29.3](part-3/BOARD_RU.md) | **Исследовать отдельно.** Назначение хвоста FDT в 1063 байта неизвестно. Полный исходный NAND DTB не архивирован в опыте 29.3. При необходимости снять локальную копию только чтением с проверкой totalsize. |
| OBS-02 | [29.1](part-1/BOARD_RU.md) | Расхождение df 27,3 и du 10,3 МиБ на SD не объяснено. Проверить при работе с SD. Загрузка с SD пока не подтверждена. |
| OBS-03 | [29.3](part-3/BOARD_RU.md) | Баланс памяти объяснён. CMA 16 МиБ задана ядром. Не уменьшать DDR из-за MemTotal. При необходимости отдельно установить владельцев страниц и занятость CMA. |

## Что уже проверено на плате в 29.7

Дополнение по журналу пользователя. [Публичный черновик](device-tree/README.md) прошёл автономную сборку. На плате запускали отдельный локальный DTB с индивидуальным MAC и без старого резерва FDT. Передача в DDR 0x02000000, 11 279 байт, CRC32 1D4AC92B. Linux показал `KonSol EBAZ4205 ETH125 (EBAZ-29.7 draft)`, 4.6.0-xilinx, MemTotal 252032 КиБ, CPU 0–1 online, armv7-pmu, carrier 1. В cmdline указан mtdblock6. Проверка не охватывала все устройства PL. Публичный DTS этим запуском побайтно не проверялся.

## Как вести журнал дальше

1. Выбрать 1–2 ID. Указать версию проекта PL, ядро, ожидаемые изменения и способ возврата.
2. Сохранить diff, вывод dtc, размер и хеш сборки. Для сравнения использовать также [сторонние проекты](../../docs/EBAZ-29_DEVICE_TREE_RU.md) с фиксацией ревизии, DTSI и версии ядра.
3. Загрузить из DDR без прошивки NAND. Сравнить Capture All до и после, консоль, корень, Ethernet и затронутый узел.
4. Обновить строку и добавить запись ниже. При неудаче сохранить результат и следующий шаг. Исключить ключи, личные адреса и необработанные дампы.

| Часть | ID | Результат | Доказательство |
|---|---|---|---|
| 29.7 | DT-01, BOOT-02, NET-01 | Локальный опыт выполнен, перенос в рабочее дерево открыт | Сводка выше |

| 29.7 · повтор | DT-01, TOOL-02 | Свойство model без draft подтверждено по SSH. Вариант v1.0 собран автономно | [Протокол](part-7/BOARD_RU.md) |
