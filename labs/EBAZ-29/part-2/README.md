# EBAZ-29 • Часть 2. Как Linux видит устройства Zynq

**29.2.3 • Практика с aliases** · [Протокол платы](BOARD_RU.md) · [Результаты JSON](board-result.json) · [Автоматизация](REPRODUCE.md)

На EBAZ4205 сопоставим пять свойств Device Tree с объектами Linux и драйверами. Понадобится уже загруженный Linux с sysfs и доступ к терминалу через UART или SSH. На стенде использовались XC7Z010, PetaLinux 2016.4 и ядро 4.6.0-xilinx. Перепрограммировать PL, менять DTB или записывать NAND не требуется.

## 1. Читаем дерево

Откройте строки 13–19 [публичного boot.dts первой части](https://github.com/AIDevelopersMonster/EBAZ4205/blob/main/labs/EBAZ-29/part-1/sample/boot.dts#L13-L19) или [локальный фрагмент](aliases.dtsi). Фрагмент предназначен для чтения, загружать его на плату нельзя.

В записи `serial0 = "/amba/serial@e0001000";` слева стоит имя свойства узла /aliases. Справа в кавычках записан абсолютный путь внутри дерева. Символ @ отделяет имя узла от его адреса на шине. Точка с запятой завершает свойство. Цифра в имени псевдонима сама по себе не определяет номер аппаратного блока.

Выполните на плате в одном сеансе Linux.

```sh
DT=/sys/firmware/devicetree/base
cd "$DT/aliases" || exit 1
ls -la
for f in *; do
    printf '%s = ' "$f"
    tr -d '\000' < "$f"
    echo
done
```

Свойство name содержит имя узла aliases. Его не включаем в число псевдонимов. Команда tr убирает завершающий нулевой байт при выводе строк в терминал. Для двоичных свойств используйте od.

## 2. Сверяем три последовательных порта

```sh
ls -l /dev/ttyPS* /dev/ttyUL*
for t in ttyPS0 ttyPS1 ttyUL2; do
    printf '%s\n' "$t"
    d=/sys/class/tty/$t/device
    readlink -f "$d"
    readlink -f "$d/driver"
    readlink -f "$d/of_node"
done
cat /proc/consoles
tr -d '\000' < "$DT/chosen/bootargs"
echo
```

device ведёт к устройству платформы, driver показывает привязанный драйвер, of_node ведёт к узлу дерева. Отбросьте префикс /sys/firmware/devicetree/base и сравните остаток с первым шагом. В журнале стенда console=ttyPS0,115200 соответствует активной консоли ttyPS0. Связь между номером и именем проверяем для каждого драйвера отдельно.

## 3. Сверяем Ethernet и SPI

```sh
for d in /sys/class/net/eth0/device /sys/class/spi_master/spi0/device; do
    readlink -f "$d"
    readlink -f "$d/driver"
    readlink -f "$d/of_node"
done
ls -la /sys/class/spi_master/
ls -la "$DT/amba/spi@e0007000"
ls -la /sys/bus/spi/devices/
ls -la /sys/bus/spi/drivers/
ls -l /dev/spidev*
```

На этом стенде последняя команда сообщает об отсутствии файлов. Проверьте отдельно дочерние узлы SPI, зарегистрированные устройства и список драйверов. Пустая шина в sysfs не позволяет судить о физическом подключении микросхем.

## 4. Проверяем сборку ядра

```sh
ls -l /proc/config.gz
zcat /proc/config.gz | grep -E 'CONFIG_SPI|CONFIG_GPIO_XILINX'
```

Значение y означает встроенную поддержку, m означает модуль, строка «is not set» означает отключённую опцию. При отсутствии config.gz или zcat оставьте статус неизвестным. Сверьте результат с [протоколом](BOARD_RU.md).

Следующий опыт 29.2.4 посвящён узлу memory. В эту часть проверка DDR не входит.
