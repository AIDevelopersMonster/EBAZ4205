# EBAZ-29 · Часть 4. Два ядра ARM Cortex-A9

[Видео на плате](https://youtu.be/gmu0L0Mgf1U) · [Протокол](BOARD_RU.md) · [Повторение и проверка](REPRODUCE.md) · [Эталон JSON](board-result.json) · [Исходный пример DTS](boot.dts#L26-L46)

Почему в дереве две рабочие частоты, а в Linux пуст каталог cpufreq? Проверим по отдельности, какие ядра запустились, кто подаёт тактовый сигнал и какой драйвер может изменить частоту.

На EBAZ4205 с XC7Z010 оба Cortex-A9 работают в SMP. Оба узла ссылаются на выход 3 одного контроллера. Две записи operating-points относятся к режимам работы, каждой частоте соответствует одно и то же напряжение. В исследованной сборке отсутствует драйвер CPUFreq DT. Тест переключения частоты не проводился.

## Начало работы

Скачайте [архив лаборатории](https://github.com/AIDevelopersMonster/EBAZ4205/raw/refs/heads/main/labs/EBAZ-29/part-4/EBAZ-29-part4.zip) и [контрольную сумму](https://github.com/AIDevelopersMonster/EBAZ4205/raw/refs/heads/main/labs/EBAZ-29/part-4/EBAZ-29-part4.zip.sha256) или откройте каталог part-4 в копии репозитория. Все команды ниже выполняются из каталога с collect.sh в Linux или WSL.

```sh
sha256sum -c SHA256SUMS
python3 test.py > sample.tsv && python3 check.py sample.tsv
```

Для своего стенда настройте SSH-псевдоним ebaz или подставьте собственный адрес.

```sh
ssh -T ebaz 'sh -s' < collect.sh > live.tsv && python3 check.py live.tsv
```

Ожидается MATCH 36 при совпадении с эталоном. Первый запуск моделирует файлы Linux. Только второй читает плату. Подробные ручные команды приведены в REPRODUCE.md.

## Границы выпуска

Часть 4 видео относится к разбору штатного дерева. Номер этапа 29.4 в инженерном плане сохранён за сверкой с Vivado. Кеш-память оставляем для отдельного выпуска.

[Предыдущая часть — DDR](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-3) · [План](https://github.com/AIDevelopersMonster/EBAZ4205/blob/main/docs/EBAZ-29_DEVICE_TREE_RU.md) · [Видео проекта](https://github.com/AIDevelopersMonster/EBAZ4205/blob/main/VIDEO_INDEX.md)
