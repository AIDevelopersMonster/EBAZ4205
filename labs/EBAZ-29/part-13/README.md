# EBAZ-29.13 · Откуда берутся 667 МГц CPU и 125 МГц FPGA?

[![Clock Inspector · KonSol v1.8.0](header.jpg)](https://youtu.be/yr10Edn5t5k)

[Смотреть видео](https://youtu.be/yr10Edn5t5k) · [Программа ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/KonSol_EBAZ_Loader_v1.8.0.zip) · [Полная лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/EBAZ-29.13.zip) · [Исходники и запуск](KonSol-1.8.0/README.md) · [Обложка](evidence/cover.png)

На EBAZ4205 с XC7Z010 и Linux 4.6.0-xilinx читаем узел /amba/slcr@f8000000/clkc@100, разбираем регистры и связываем выходы с потребителями. Продолжаем [исследование SLCR](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-12). Оставляем [DT v1.2](KonSol-1.8.0/dt/ebaz4205-v1.2.dts) без изменений.

## Что зафиксировано

* [Показания платы](evidence/board.json) перенесены из отдельных терминальных чтений. Это 15 регистров, свойства DT, состояние CPUFreq и Ethernet. Счётчики относятся к моменту опыта.
* [Экран Windows](evidence/demo.webp) показывает «Демо 29.13». Программа совместила [архив 44 регистров от 24.12.2026](KonSol-1.8.0/clock_reference.json) с [локальным DTB](KonSol-1.8.0/dt/ebaz4205-v1.2.dtb). Опора для демо берётся из DTB, поэтому отличается от номинала в архивном JSON. Все 15 общих регистров совпали. Остальные 29 в этом опыте отдельно не сверяли.
* Проверка нового режима «Снимок SSH + DT» на плате перенесена на следующий выпуск. Полного живого JSON v1.8.0 в этом комплекте нет.

## Без платы

1. Распакуйте полную лабораторную. В Windows нужны Python 3.10+ с Tk и pyserial. Из папки KonSol-1.8.0 выполните `py -3 -m pip install -r requirements.txt`, запустите Start-GUI.cmd.
2. Откройте Clock → Дерево / потребители DT → Демо 29.13. Проверьте 48 выходов, 46 ссылок, включая ссылки отключённых устройств. Найдите cpu@0, затем fclk и ethernet@e000b000. Очищайте поиск между проверками.
3. Сравните результаты с таблицей. На вкладке регистров найдите ARM_PLL_CTRL и APER_CLK_CTRL. Через Device Tree Inspector на работающей плате можно дополнительно сверить clocks и operating-points.

## Повторение на стенде

Нужны работающая ETH125, Linux с DT v1.2, OpenSSH, проверенный ключ хоста, доступ root и devmem. Для начальной загрузки см. [часть 9](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-9). Если Linux уже работает, перезапускать плату не нужно.

1. Для повторения ручных проверок из POSIX-оболочки ПК подставьте IP своей EBAZ4205. [Скрипт](read-board.sh) использует фиксированные адреса Zynq-7000, только чтение. Файл вывода создаётся на ПК.

   ```sh
   ssh -x root@192.168.1.67 'sh -s' < read-board.sh > terminal.txt
   ```

2. В KonSol откройте SSH / Linux, задайте адрес и ключ, проверьте SSH. В Clock выберите «Снимок SSH + DT». Убедитесь, что заголовок показывает SSH и адрес платы. При ошибке может остаться прежний снимок.
3. В каталоге clock18 рядом с программой найдите новый JSON. Проверьте время и источник. Для повторного открытия используйте «Открыть комплект». Верхняя «Копия JSON» сохраняет только SLCR. Перед передачей снимка проверьте адреса, MAC и параметры загрузки.

## Разбор

PS_CLK = 33 333 300 Гц по DT. Поле PLL_FDIV занимает биты 18…12. В этом опыте обход выключен, PLL_STATUS = 0x3F. Значения ниже вычислены по делителям. Независимых измерений частотомером нет.

| Выход | Расчёт | МГц |
|---|---|---:|
| ARM PLL | PS_CLK × 40 | 1333,332 |
| DDR PLL | PS_CLK × 32 | 1066,6656 |
| IO PLL | PS_CLK × 30 | 999,999 |
| CPU, ID 3 | ARM PLL / 2 | 666,666 |
| CPU, ID 4, 5, 6 | режим 6:3:2:1 | 333,333 / 222,222 / 111,111 |
| DDR_2X, DDR_3X | DDR PLL / 3 и / 2 | 355,5552 / 533,3328 |
| DCI | DDR PLL / 15 / 7 | 10,15872 |
| FCLK0 | IO PLL / 4 / 2 | 124,999875 |
| FCLK1 | IO PLL / 8 / 5 | 24,999975 |
| FCLK2 и FCLK3 | IO PLL / 24 / 1 | 41,666625 |

Маска fclk-enable = 3 запрашивает FCLK0 и FCLK1. Делители сами по себе не доказывают наличие импульсов. Пары OPP в DT — 666665 и 333332 кГц при 1 В. Разница с расчётом в 1 кГц остаётся открытым вопросом. В ядре CONFIG_CPUFREQ_DT отключён, каталог cpu0/cpufreq отсутствует.

GEM0 имеет pclk и hclk с ID 30 (gem0_aper), tx_clk с ID 13 (gem0). У 0x01208440 биты 6 и 7 равны 1 и 0. GEM0_RCLK_CTRL = 0x11 и GEM0_CLK_CTRL = 0x01400241 выбирают EMIO. Частота на этом входе требует проверки схемы PL. На стенде macb, MII, carrier 1, 100 Мбит/с full duplex. Номер IRQ и счётчики могут отличаться.

## Для автоматической проверки и ИИ

Из корня распакованной лабораторной выполните команды ниже. В Windows замените python3 на py -3. Для запуска без GUI достаточно импортируемых зависимостей программы.

```sh
python3 -B replay.py > result.json
diff -u evidence/demo-expected.json result.json
(cd KonSol-1.8.0 && python3 -B -m unittest discover -s tests -q)
sha256sum -c SHA256SUMS
```

Для нового комплекта выполните `python3 -B replay.py KonSol-1.8.0/clock18/ИМЯ.json`. [Анализатор](replay.py) заново рассчитывает rows и links по snapshot и nodes. Сверяет 15 регистров, PS_CLK, OPP, маску FCLK и ссылки GEM0. Код 0 означает совпадение проверяемых полей без предупреждений. При коде 1 смотрите different_from_board, warnings либо ошибку формата. Пустые частоты остаются null. Нагрузку, сеть, фактическую частоту сигналов и работу GUI проверяйте отдельно. [Ожидаемый JSON](evidence/demo-expected.json) относится только к демо.

[AMD UG585](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM) · [Реализация CLKC в Linux](https://github.com/torvalds/linux/blob/v4.6/drivers/clk/zynq/clkc.c) · [Тесты выпуска](KonSol-1.8.0/tests/test_clock18.py)
