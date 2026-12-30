# Повторение на стенде и правила проверки

## 1. Ручная проверка

Работаем в Linux платы через UART или SSH. Понадобятся права чтения системных файлов и для этапа MMIO — root с BusyBox devmem. Выполняйте блоки по очереди. Отсутствие cache в sysfs или пустой результат grep сохраните как наблюдение.

```sh
uname -r
ls -la /sys/devices/system/cpu/cpu0/
ls -la /sys/devices/system/cpu/cpu0/cache/ /sys/devices/system/cpu/cpu1/cache/
dmesg | grep -Ei 'cache|L1|L2|L2C|SCU|PL310'
zcat /proc/config.gz | grep -E 'CACHE|PL310|SMP|SCU'
find /sys/firmware/devicetree/base -iname '*cache*'
```

Сверьте узел с boot.dts. Читайте числа в байтах от старшего к младшему. У пустого логического свойства важен факт существования.

```sh
D=/sys/firmware/devicetree/base/amba/cache-controller@f8f02000
ls -la "$D"
tr '\000' '\n' < "$D/compatible"
for k in reg cache-level arm,data-latency arm,tag-latency interrupts; do
    echo "$k"
    od -An -tx1 "$D/$k"
done
wc -c "$D/cache-unified"
ls -la /sys/bus/platform/devices/f8f02000.cache-controller/
grep -Ei 'cache|f8f02' /proc/iomem
cat /proc/interrupts
```

Сначала вычислите значения по формуле BOARD_RU.md. Следующие команды только для исследуемой карты Zynq-7000 с PL310 по 0xF8F02000 и SCU по 0xF8F00000. На другой платформе адреса могут иметь другое назначение. При запрете доступа или Bus error остановитесь. У devmem два аргумента, добавление значения означает запись.

```sh
devmem 0xF8F02000 32
devmem 0xF8F02004 32
devmem 0xF8F02100 32
devmem 0xF8F02104 32
devmem 0xF8F02108 32
devmem 0xF8F0210C 32
```

Запустите sh addresses.sh на компьютере или передайте текст через SSH командой из следующего раздела. Затем проверьте SCU.

```sh
devmem 0xF8F00000 32
devmem 0xF8F00004 32
find /sys/firmware/devicetree/base -iname '*scu*'
dmesg | grep -Ei 'mpidr|SCU|coheren'
ls -la /sys/devices/system/cpu/cpu0/topology/
```

## 2. Сбор через SSH с компьютера

В Linux или WSL из part-5 используйте свой настроенный псевдоним SSH вместо ebaz. Перенаправление сохраняет файлы на компьютере. На плате скрипты ничего не записывают. Для сохранения контрольных сумм используйте исходные файлы с LF.

```sh
ssh -T ebaz 'sh -s' < collect.sh > dt-only.txt
ssh -T ebaz 'sh -s' < addresses.sh
```

Первый файл содержит только семь свойств DT. После проверки адресов выполните полный сбор.

```sh
ssh -T ebaz 'sh -s -- --registers' < collect.sh > live.txt && python3 check.py live.txt
```

Сборщик проверяет compatible и reg PL310, затем читает фиксированные адреса. Базу SCU нужно заранее подтвердить по документации платформы. На устройстве Python не нужен. При ошибке SSH не используйте частичный файл как полный.

## 3. Протокол для автоматизации и ИИ

- Вход проверки — 15 уникальных строк ключ=значение. DT представлен hex без разделителей, пустая строка после знака равенства у cache-unified обязательна. Ключ регистра — адрес с префиксом 0x. Перечень в board-result.json.
- Без аргументов check.py декодирует встроенный эталон. С аргументом сравнивает каждый вход с эталоном и независимо вычисляет поля задержек по маске 0x777. MATCH означает совпадение сравниваемых данных. REVIEW или INVALID дают ненулевой код. Формат файла не удостоверяет происхождение данных.
- test.py создаёт временную модель узла из конкретного boot.dts и подменяет devmem функцией с эталонными ответами. Проверяет отказ при неверном адресе, ошибке чтения, расхождении задержек, потере флага и дубликате. Разбор DTS ограничен форматом приложенного примера.
- При повторении фиксируйте версию Linux, источник (эталон, модель или плата), исходный stdout, ошибки и различия. Не подменяйте пропущенные значения. Проверяйте отдельно dmesg и привязку драйвера. Не публикуйте приватные ключи и идентификаторы стенда.

## 4. Первоисточники

- [AMD UG585](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM) и [CACHE_TYPE](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-L2Cpl310-reg0_cache_type)
- [Arm Cortex-A9 MPCore TRM, раздел 2, таблица 2-3](https://documentation-service.arm.com/static/5e8e108088295d1e18d347a5)
- Xilinx Linux xilinx-v2016.4 — [формат DT](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/Documentation/devicetree/bindings/arm/l2c2x0.txt), [инициализация L2](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/arch/arm/mm/cache-l2x0.c), [маски полей](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/arch/arm/include/asm/hardware/cache-l2x0.h), [адрес SCU](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/arch/arm/mach-zynq/common.c), [запуск SMP](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/arch/arm/mach-zynq/platsmp.c). Это база для сравнения с установленным ядром. Точный коммит заводской сборки не установлен.
