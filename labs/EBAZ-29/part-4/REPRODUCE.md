# Повторение на плате и без неё

На плате нужен доступ к sysfs, procfs и журналу ядра. В опыте использовалась оболочка root. Все команды читают данные. Для ручной проверки подойдёт UART или SSH. Не вставляйте символ приглашения оболочки. Для строк DT заменяем нули переводом строки, для чисел смотрим байты в исходном порядке.

## 1. Ядра в дереве и Linux

```sh
D=/sys/firmware/devicetree/base
C=/sys/devices/system/cpu
cd "$D/cpus" || exit 1
ls -la . cpu@0 cpu@1
od -An -tx1 name
od -An -tx1 '#address-cells'
od -An -tx1 '#size-cells'
for n in cpu@0 cpu@1; do
    echo "$n"
    tr '\000' '\n' < "$n/compatible"
    tr '\000' '\n' < "$n/device_type"
    od -An -tx1 "$n/reg"
    od -An -tx1 "$n/clocks"
done
cat /proc/cpuinfo
for k in possible present online offline; do printf '%s = ' "$k"; cat "$C/$k"; done
dmesg | grep -Ei 'CPU0|CPU1|SMP|BogoMIPS|Cortex|processor'
```

## 2. Найдите поставщика тактового сигнала

Продолжайте в той же оболочке. Сопоставьте первые четыре байта clocks с phandle. Проверьте имена с индексами 3 и 4.

```sh
find "$D" -name 'clkc@*'
CLK="$D/amba/slcr@f8000000/clkc@100"
ls -la "$CLK"
ls -la /sys/bus/platform/devices/ | grep -i clk
for k in phandle '#clock-cells' ps-clk-frequency; do echo "$k"; od -An -tx1 "$CLK/$k"; done
tr '\000' '\n' < "$CLK/clock-output-names" | awk '{print NR-1, $0}'
od -An -tx1 "$D/amba/timer@f8f00200/clocks"
T=/sys/devices/system/clocksource/clocksource0
cat "$T/available_clocksource"
cat "$T/current_clocksource"
dmesg | grep -Ei 'cpufreq|opp|regulator|clock'
```

## 3. Проверьте поддержку управления частотой

```sh
zcat /proc/config.gz | grep -E 'CPU_FREQ|CPUFREQ|CONFIG_HZ'
ls -la "$C/cpufreq" "$C/cpu0/cpufreq" "$C/cpu1/cpufreq"
ls -la /sys/bus/platform/devices/ | grep -i cpufreq
ls -la /sys/bus/platform/drivers/ | grep -i cpufreq
ls -l /sys/bus/platform/devices/cpufreq-dt.0/driver
```

Отсутствие двух каталогов и ссылки driver ожидаемо для этой сборки. Если нет /proc/config.gz, конфигурация неизвестна до сверки с .config именно этого ядра.

## 4. Сопоставьте OPP и VCCPINT

```sh
for k in operating-points clock-latency cpu0-supply; do echo "$k"; od -An -tx1 "$D/cpus/cpu@0/$k"; done
REG="$D/fixedregulator@0"
ls -la "$REG"
tr '\000' '\n' < "$REG/regulator-name"
for k in phandle regulator-min-microvolt regulator-max-microvolt; do echo "$k"; od -An -tx1 "$REG/$k"; done
ls -la /sys/class/regulator/
for r in /sys/class/regulator/regulator.*; do echo "$r"; cat "$r/name"; done
```

## Воспроизводимая проверка для человека и ИИ

Хост Linux или WSL, Python 3.9+, sh, стандартные утилиты Linux. Запускайте команды README из распакованного каталога. Сохраняйте LF в скриптах. На плате Python не нужен. При работе через WSL используйте настроенный в WSL SSH. Ключи и параметры входа в архив не входят.

1. Прочитайте BOARD_RU.md и board-result.json. Сохраните исходный эталон. В fields пути DT без начального слеша содержат байты в hex, прочие поля — строки. Пустое значение флага допустимо. Номера phandle относятся к этой сборке.
2. test.py извлекает выбранные свойства из конкретного boot.dts и имитирует оставшиеся файлы по протоколу. Он запускает collect.sh на временной модели, проверяет декодирование и две ошибки. Это узкий тест образца, не универсальный парсер DTS. Не используйте python -O.
3. Для настоящего опыта сохраняйте stdout collect.sh в отдельный TSV на компьютере. Каждая строка — ключ, табуляция, значение. Не смешивайте UART, stderr и TSV. При ошибке SSH или чтения сохраните диагностику отдельно и повторите ручной шаг. Не подставляйте пример вместо пропущенных данных.
4. check.py возвращает 0 при точном совпадении. REVIEW показывает ключ, эталон и полученное значение. При пропуске, расхождении или неверном формате код ненулевой. Изменённый phandle или порядок имён требует проверки ссылок. На другом ядре возможны иные пути и драйверы.
5. В отчёте укажите тип входа (модель или плата), версию ядра, результаты, пропуски и расчётные допущения. Проверка 36 полей не охватывает весь dmesg, регистры SLCR, измерения, кеш или нагрузку. Для нового опыта приложите собственный обезличенный вывод ручных команд.
