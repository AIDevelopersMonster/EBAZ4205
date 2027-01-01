# EBAZ-29.10 · Шина AMBA в Device Tree

Как из восьми байт reg получить диапазон регистров Ethernet и проверить, что им пользуется eth0? Почему у clkc@100 в дереве стоит 0x100, а Linux печатает d0802100?

[Архив опыта](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-10/EBAZ-29.10.zip) · [Подготовка стенда и загрузка v1.2 через DDR](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-9) · [KonSol 1.5.0](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/KonSol_EBAZ_Loader_v1.5.0.zip)

## Повторение

EBAZ4205, XC7Z010, ETH125, Linux 4.6.0-xilinx, BusyBox, Device Tree v1.2. Если v1.2 уже работает, оставьте плату включённой. В этой части дерево не меняем. [DTS](ebaz4205-v1.2.dts) и [DTB](ebaz4205-v1.2.dtb) — локальная сборка части 9 до подготовки передачи в DDR.

1. Распакуйте ZIP. В PowerShell из каталога с check.py запустите разбор [записанных данных](evidence/board.txt). Это нормализованная выборка из консоли и инспектора, собранная вручную. Проверка без платы воспроизводит расчёт.
   
   ~~~powershell
   py -3 check.py
   ~~~
2. Для нового опыта проверьте вход по SSH на свою плату. Укажите свой адрес или имя из SSH config. Нужны Python 3.8+ и OpenSSH на ПК. На плате достаточно sh и доступа root к диагностике ядра.

   ~~~powershell
   py -3 check.py --ssh root@192.168.1.67
   py -3 check.py --file live.txt
   ~~~

   [Сборщик](collect.sh) передаётся через stdin. Снимок live.txt рядом со скриптом заменяется при каждом успешном сборе. Сохраните его отдельно для сравнения. При ручном повторении выполните команды collect.sh в одной сессии Linux. Скрипт не обращается к MMIO и ничего не записывает на плату.
3. В KonSol откройте Device Tree → Читать SSH → Дерево / свойства. Выберите /amba, затем ethernet@e000b000 → reg и slcr@f8000000 → clkc@100 → reg. Сверьте HEX с таблицей. Снимки стенда — [AMBA](evidence/amba.png) и [CLKC](evidence/clkc.png).

## Как читать /amba

В этом DT compatible = "simple-bus" позволяет Linux перечислить дочерние устройства. UNBOUND у самой шины совместим с работающими дочерними драйверами. interrupt-parent указывает на /amba/interrupt-controller@f8f01000. Обе ячейки счётчиков #address-cells и #size-cells равны 1. Поэтому одна пара reg занимает восемь байт, по четыре на адрес и размер, старший байт первым. Пустое свойство ranges объявляет тождественное отображение. Отсутствующее свойство такого отображения не объявляет.

| Узел | Байты reg | Разбор |
|---|---|---|
| ethernet@e000b000 | e0 00 b0 00 00 00 10 00 | 0xE000B000, 4096 байт |
| slcr@f8000000 | f8 00 00 00 00 00 10 00 | 0xF8000000, 4096 байт |
| clkc@100 внутри SLCR | 00 00 01 00 00 00 01 00 | 0x100, 256 байт |

### Ethernet

Последний байт равен 0xE000B000 + 0x1000 − 1 = 0xE000BFFF. Проверьте диапазон в /proc/iomem и три ссылки в sysfs.

~~~sh
grep -i e000b000 /proc/iomem
for p in device device/driver device/of_node; do readlink -f "/sys/class/net/eth0/$p"; done
~~~

Ожидаем e000b000.ethernet, драйвер macb и исходный узел /amba/ethernet@e000b000. Проверяем привязку устройства, качество сети здесь не измеряем.

### SLCR и контроллер тактирования

~~~sh
S=/sys/firmware/devicetree/base/amba/slcr@f8000000
od -An -tx1 "$S/reg"
wc -c "$S/ranges"
od -An -tx1 "$S/clkc@100/reg"
dmesg | grep -Ei 'zynq_clock_init|zynq clock'
grep -iE 'slcr|f8000000|clkc' /proc/vmallocinfo
~~~

У SLCR ranges тоже пуст. Прибавление базы здесь выполняет код инициализации Zynq. [slcr.c](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/arch/arm/mach-zynq/slcr.c) сохраняет отображение SLCR, [clkc.c](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/drivers/clk/zynq/clkc.c) использует slcr->data + res.start. Это ориентир по исходникам Xilinx той эпохи. Точный коммит установленного ядра неизвестен.

- Физический адрес CLKC в данном опыте равен 0xF8000000 + 0x100 = 0xF8000100.
- В строке of_iomap физической базе соответствует 0xD0802000. Добавляем 0x100 и получаем 0xD0802100, как в dmesg. В другой загрузке виртуальная база может измениться.
- Вторая строка of_syscon_register показывает отдельное отображение той же физической базы. Размер записи vmallocinfo 8192 не меняет размер ресурса SLCR в DT.

Дополнительное чтение на стенде Zynq-7010 командой `devmem 0xF8000100 32` дало 0x00028000 (ARM_PLL_CTRL). Для ARM_CLK_CTRL по адресу 0xF8000120 результат не сохранился. Оба чтения исключены из автотеста. Виртуальные адреса ядра в devmem не передавайте.

## Критерии для повторного запуска и ИИ

[check.py](check.py) выдаёт JSON. Код 0 и PASS означают совпадение проверяемых полей с профилем стенда и согласованность адресов. Код 1 с REVIEW перечисляет расхождения. Проверьте модель, имена устройств, права и доступность ранних сообщений ядра. Ошибка SSH или чтения файла означает незавершённый сбор. Для нового отчёта сохраните вывод JSON, live.txt и версию ядра. Всегда указывайте источник данных. Прохождение архивного примера не подтверждает состояние подключённой платы.

