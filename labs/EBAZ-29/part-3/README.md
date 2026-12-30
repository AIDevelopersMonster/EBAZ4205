# EBAZ-29 • Часть 3. Куда исчезли 9,875 МиБ DDR?

**EBAZ-29 · Часть 3** · [Опыт на плате](https://youtu.be/F0XEtdAIHU0) · [Видео с презентацией](https://youtu.be/73xCydfcZH8) · [Исследование памяти Zynq-7000, PDF](../../../docs/visual/EBAZ-29/memory.pdf)

**29.2.4 · EBAZ4205 · XC7Z010 · 30.12.2026**

[Протокол измерений](BOARD_RU.md) · [Результаты JSON](board-result.json) · [Повторение и автоматизация](REPRODUCE.md) · [Сценарий презентации и комикса](STORY_RU.md)

На плате установлено 256 МиБ DDR3. Linux показывает MemTotal 246,125 МиБ. Сначала сведём баланс памяти, потом выясним, как загрузчик подготавливает описание оборудования для Linux. Закончим поиском двух байтов среди 9672.

**Без платы** распакуйте комплект и выполните `python3 check.py` из его каталога. Нужен Python 3.8+ без внешних библиотек. Обе учебные копии DTB обезличены, NAND реконструирован. Не загружайте образцы на плату.

**На плате** используйте терминал Linux через UART или SSH. На стенде работали U-Boot 2015.07 и PetaLinux 2016.4 с ядром 4.6.0-xilinx. Все команды ниже читают NAND. Временные файлы создаются только в проверенном tmpfs. Команды вводите по очереди в одном сеансе. Для пакетного сбора см. [capture.sh](capture.sh).

## 1. Как прочитать memory

В корне дерева #address-cells и #size-cells равны единице. У дочернего узла memory свойство reg занимает две 32-битные ячейки.

```dts
memory {
    device_type = "memory";
    reg = <0x00 0x10000000>;
};
```

Первая ячейка задаёт начало DDR, вторая — длину. Последний адрес равен 0 + 0x10000000 − 1 = 0x0FFFFFFF.

```sh
cd /sys/firmware/devicetree/base/memory
ls -la
od -An -tx1 device_type
od -An -tx1 name
od -An -tx1 reg
od -An -tx4 reg
```

Строка memory занимает семь байтов вместе с NUL. В reg идут 00 00 00 00 и 10 00 00 00. В FDT старший байт идёт первым. На нашем little-endian ARM команда od -tx4 показывает второе слово как 00000010. Для чтения чисел FDT используйте побайтовый вывод или явную распаковку big-endian.

## 2. Сравниваем карту RAM и счётчики Linux

```sh
cat /proc/iomem
head -n 15 /proc/meminfo
free
dmesg | grep -Ei 'memory:|reserved|cma|zone ranges'
grep -m 1 KernelPageSize /proc/self/smaps
```

В /proc/iomem найдите System RAM. Отступами выделены ресурсы ядра внутри RAM. Адреса UART и Ethernet относятся к MMIO. MemTotal показывает учитываемую ядром оперативную память, MemFree — свободные страницы, MemAvailable — оценку доступной приложениям памяти с учётом возможности вернуть часть кеша. Снимки free и meminfo сделаны последовательно, значения меняются.

## 3. Проверяем CMA

```sh
grep -i cma /proc/meminfo
zcat /proc/config.gz | grep -E 'CONFIG_(CMA|DMA_CMA|DEBUG_FS|PROC_PAGE_MONITOR|ARCH_KEEP_MEMBLOCK)'
cat /proc/cmdline
ls -la /sys/firmware/devicetree/base/reserved-memory
```

На стенде последняя команда сообщает об отсутствии узла. Проверьте параметр cma= и настройки размера в конфигурации ядра. При отсутствии config.gz результат неизвестен. Область CMA входит в MemTotal. Устройства получают буферы через драйвер и DMA API. Запись по адресу начала CMA может повредить данные Linux.

## 4. Сравниваем заголовки и резервы

```sh
cat /proc/mtd
ls -l /dev/mtd2* /dev/mtdblock2
wc -c /sys/firmware/fdt
od -Ax -tx1 -N 40 /sys/firmware/fdt
od -Ax -tx1 -j 40 -N 32 /sys/firmware/fdt
```

Продолжайте только если mtd2 обозначен nand-device-tree и имеет размер 00020000. Для другого раздела сначала установите реальную разметку.

```sh
od -Ax -tx1 -N 128 /dev/mtdblock2
od -Ax -tx1 -N 128 /sys/firmware/fdt
```

Сопоставьте первые 40 байт с [таблицей заголовков](BOARD_RU.md). Все последующие смещения относятся к этим двум образам. При другом заголовке остановитесь и пересчитайте смещения. Не используйте общий размер раздела в качестве размера DTB.

## 5. Находим chosen и bootargs

```sh
od -Ax -tx1 -j 120 -N 192 /dev/mtdblock2
od -Ax -tx1 -j 136 -N 192 /sys/firmware/fdt
dd if=/dev/mtd2ro bs=11153 count=1 | strings | head -n 25
strings /sys/firmware/fdt | head -n 25
```

В записи FDT_PROP следуют три слова по четыре байта — токен 3, длина значения и смещение имени в таблице строк. У bootargs значение nameoff равно 0x26. Утилита strings присоединяет печатаемый байт 0x26 к соседнему тексту, поэтому перед console видно &. Это часть служебного поля.

## 6. Сравниваем хвост структуры и таблицу строк

Проверьте tmpfs и наличие утилит. Если /run не tmpfs, пропустите этот блок. Ожидаемые длины и SHA256 указаны в [JSON](board-result.json).

```sh
df -h /run
grep ' /run tmpfs ' /proc/mounts
command -v cmp
command -v mktemp
```

Следующий блок выполняется в отдельной оболочке. Проверьте вывод dd. Короткое чтение делает сравнение недействительным.

```sh
(
set -eu
grep -q ' /run tmpfs ' /proc/mounts || exit 2
d=$(mktemp -d /run/ebaz29.XXXXXX)
trap 'rm -f "$d/n" "$d/b" "$d/ns" "$d/bs"; rmdir "$d"' EXIT
dd if=/dev/mtdblock2 of="$d/n" bs=1 skip=176 count=9672
dd if=/sys/firmware/fdt of="$d/b" bs=1 skip=248 count=9672
dd if=/dev/mtdblock2 of="$d/ns" bs=1 skip=9848 count=1305
dd if=/sys/firmware/fdt of="$d/bs" bs=1 skip=9920 count=1305
wc -c "$d"/*
sha256sum "$d"/*
cmp "$d/ns" "$d/bs"
cmp -l "$d/n" "$d/b" || [ "$?" = 1 ]
)
```

Позиции cmp начинаются с единицы, значения байтов выводятся в восьмеричной системе. Для смещения от начала фрагмента вычтите единицу. Сравните с последними двумя байтами следующего свойства. Адреса и логи оставляйте локально.

```sh
od -An -tx1 /sys/firmware/devicetree/base/amba/ethernet@e000b000/local-mac-address
cat /sys/class/net/eth0/address
```

На нашем стенде адреса совпали. Чтобы связать позиции с именем свойства, check.py разбирает структуру и таблицу имён. Следующая работа — узел cpus.

[Часть 1](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-1) · [Часть 2](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-2) · [Визуальные материалы](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/docs/visual/EBAZ-29)
