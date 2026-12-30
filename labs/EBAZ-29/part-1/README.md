# EBAZ-29 • Часть 1. Как Linux видит FPGA

От загрузочного FDT до строк 1–19 [boot.dts](sample/boot.dts). [Протокол](BOARD_RU.md) · [Машинный результат стенда](board-result.json) · [Инструкции для автоматизации](REPRODUCE.md)

Плата EBAZ4205, XC7Z010, загрузка Linux 4.6.0-xilinx с NAND. Конфигурация ETH125 служит проектным ориентиром. По DTB нельзя установить, какой bitstream сейчас загружен. В этой части не перепрограммируем PL, не меняем U-Boot и не записываем разделы NAND. Все полученные DTB предназначены для анализа.

## 1. Повторить без платы

Распакуйте ZIP в отдельный каталог. В Ubuntu или WSL откройте каталог с repeat.py. Нужны Python 3.8+ и dtc из пакета device-tree-compiler. Если их нет, установите через пакетный менеджер Ubuntu. Дополнительные библиотеки Python не требуются.

```bash
dtc --version
python3 repeat.py
python3 -B test_lab.py
```

Первая строка вывода repeat.py указывает новый каталог e29-*. В нём sample.dtb, декомпилированный boot.dts, rebuilt.dtb, padded.dtb, inventory.tsv, журналы DTC и result.json. Получаем 60 узлов, 358 свойств и roundtrip=true. В sample/boot.dts MAC заменён учебным, неиспользуемый хвост оригинала исключён. Побайтовый SHA256 учебного DTB отличается от стендового. Для автономной работы готовый пример DTB дополнительно вложен в ZIP.

## 2. Снять собственный DTB (29.1)

В консоли Linux платы с правами root выполните по одной команде.

```sh
ls -l /sys/firmware/fdt
od -Ax -tx1 -N 40 /sys/firmware/fdt
sha256sum /sys/firmware/fdt
```

Это бинарное дерево, которое получил Linux. Загрузчик мог его модифицировать. Если файла нет, проверьте наличие /sys/firmware/devicetree/base. По одному sysfs нельзя восстановить точные байты исходного DTB. Не подменяйте его дампом всего mtd2.

На ПК заранее проверьте SSH-доступ к той же плате и отпечаток ключа хоста. Замените ebaz-board своим настроенным псевдонимом OpenSSH с пользователем root и локальным ключом. В PowerShell из каталога комплекта выполните

```powershell
New-Item -ItemType Directory -Force C:\E29\original
py -3 .\capture.py ebaz-board C:\E29\original\boot-fdt.dtb
Get-FileHash C:\E29\original\boot-fdt.dtb -Algorithm SHA256
```

capture.py читает stdout SSH как байты, подходит и для Windows PowerShell 5.1. Проверяет размер, сигнатуру и SHA256, исключает перезапись. Сверьте хеш с консолью платы. Если SSH не нужен, используйте уже имеющуюся локальную копию. При разных ПК перенесите её на сборочную машину без текстового преобразования и сравните SHA256.

## 3. Разбор и обратная сборка (29.2)

В Ubuntu из каталога комплекта укажите свой путь. Для первой лаборатории использовалось также имя ebaz4205-boot-original.dtb.

```bash
python3 repeat.py /mnt/c/E29/original/boot-fdt.dtb
```

Для сравнения с KonSol добавьте к этой команде `--snapshot /путь/к/снимку-DT.json`. Нужен JSON инспектора Device Tree из snapshots, указанный в dt_captures соответствующего manifest.json. Берите снимок той же загрузки. Локальные результаты, в том числе inventory.tsv, содержат значения свойств в открытом виде.

Ключевые команды для ручного повторения в отдельном пустом каталоге

```bash
dtc -I dtb -O dts -o boot.dts /mnt/c/E29/original/boot-fdt.dtb
dtc -I dts -O dtb -o rebuilt.dtb boot.dts
dtc -I dts -O dtb -S 12288 -o padded.dtb boot.dts
```

-I задаёт входной формат, -O выходной, -o файл, -S минимальный размер в байтах. 12288 относится к нашему опыту. Скрипт берёт размер своего входа. Исходные комментарии, метки и разбиение на DTSI при декомпиляции не восстанавливаются.

## 4. Строки 1–7 • Корень (29.2.1)

- /dts-v1/ задаёт синтаксис текста. Версия бинарного FDT равна 17. Версия программы dtc определяется отдельно.
- /memreserve/ содержит физический адрес и длину в байтах. В бинарной таблице это два 64-битных поля. Наш диапазон 0x0F2FE000–0x0F300FFF совпадает по началу с прежним логом размещения U-Boot. Кто создал эту запись, пока не установлено.
- / открывает корневой узел. Фигурные скобки ограничивают узел, точка с запятой завершает свойство или узел. Стандартная ячейка в угловых скобках занимает 32 бита в порядке big-endian.
- #address-cells и #size-cells равны 1. У непосредственных детей корня одна ячейка адреса и одна размера на диапазон reg. Эти параметры нужно проверять у каждой родительской шины.
- compatible содержит xlnx,zynq-7000 и завершающий ноль. Это описание семейства SoC. Свойства model здесь нет.

В Linux узлы представлены каталогами, свойства — бинарными файлами. Используйте кавычки для имён с #.

```sh
cd /sys/firmware/devicetree/base
ls -la
od -An -t x1 '#address-cells'
od -An -t x1 '#size-cells'
od -An -t x1 compatible
```

## 5. Строки 9–11 • chosen (29.2.2)

bootargs — единая строка. console=ttyPS0,115200 выбирает консоль ядра, root=/dev/mtdblock6 указывает корневое устройство, rootfstype=jffs2 задаёт формат. noinitrd исключает традиционный внешний initrd, rw запрашивает запись, rootwait включает ожидание устройства. Для проверки действительной загрузки сравните следующие источники.

```sh
cat /sys/firmware/devicetree/base/chosen/bootargs
echo
cat /proc/cmdline
cat /proc/mtd
cat /proc/mounts
grep ' / / ' /proc/self/mountinfo
cat /sys/class/block/mtdblock6/dev
df -h
```

В ранее записанном выводе U-Boot команда printenv nandroot показывает ту же строку. Ради этой проверки перезагрузка не нужна.

Дополнительная инвентаризация установленной microSD

```sh
cat /proc/partitions
cat /sys/block/mmcblk0/device/type
cat /sys/block/mmcblk0/device/name
blkid /dev/mmcblk0p1
du -ah /run/media/mmcblk0p1
find /run/media/mmcblk0p1/EBAZ4205 -type f -exec sha256sum {} \;
```

## 6. Строки 13–19 • aliases (29.2.3, теория)

Псевдоним содержит абсолютный путь к узлу. Он не создаёт устройство. Суффикс после @ задаёт адрес на родительской шине. Драйвер может использовать номер псевдонима для нумерации.

| Имя | Путь | Интерпретация |
|---|---|---|
| ethernet0 | /amba/ethernet@e000b000 | GEM0 |
| serial0 | /amba/serial@e0001000 | PS UART1, ожидается ttyPS0 |
| serial1 | /amba/serial@e0000000 | PS UART0, ожидается ttyPS1 |
| serial2 | /amba_pl/serial@42c00000 | AXI UART Lite, проверить наличие в PL |
| spi0 | /amba/spi@e0007000 | PS SPI1 |

## Граница первой части

Следующая работа начинается с проверки aliases в sysfs, затем строка 21, узел memory. Команды для следующего опыта, пока без статуса PASS

```sh
cd /sys/firmware/devicetree/base
for f in aliases/*; do echo "$f"; cat "$f"; echo; done
ls -l /dev/ttyPS* /dev/ttyUL*
readlink -f /sys/class/tty/ttyPS0/device
readlink -f /sys/class/tty/ttyPS1/device
readlink -f /sys/class/net/eth0/device
ls -la /sys/class/spi_master /sys/bus/spi/devices
```

[План и внешние исходники](https://github.com/AIDevelopersMonster/EBAZ4205/blob/main/docs/EBAZ-29_DEVICE_TREE_RU.md) · [Спецификация DTS](https://devicetree-specification.readthedocs.io/en/stable/source-language.html) · [Формат DTB](https://devicetree-specification.readthedocs.io/en/stable/flattened-format.html) · [Драйвер UART v4.6](https://github.com/torvalds/linux/blob/v4.6/drivers/tty/serial/xilinx_uartps.c)

