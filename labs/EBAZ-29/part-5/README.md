# EBAZ-29 · Часть 5. Кеш Cortex-A9, PL310 и SCU

[Протокол и расчёты](BOARD_RU.md) · [Пошаговое повторение](REPRODUCE.md) · [Эталон](board-result.json) · [Пример дерева](boot.dts)

Как проверить кеш на EBAZ4205, если Linux не показывает cpu0/cache и cpu1/cache? В этой работе сопоставляем Device Tree, журнал Linux и восемь 32-битных регистров процессорной системы XC7Z010. Показания взяты из сеанса автора. Воспроизведение на модели доступно без платы.

**Итог опыта.** Оба значения задержек, рассчитанные по DT, совпали с регистрами PL310. Общий L2 включён, 512 КиБ, восемь путей. SCU включён, CPU0 и CPU1 участвуют в когерентности. Адреса с шагом 64 КиБ попадают в один набор модели. Число реальных промахов и одновременное исполнение задач здесь не измерялись.

## Быстрый старт без оборудования

[ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/refs/heads/main/labs/EBAZ-29/part-5/EBAZ-29-part5.zip) · [SHA256](https://github.com/AIDevelopersMonster/EBAZ4205/raw/refs/heads/main/labs/EBAZ-29/part-5/EBAZ-29-part5.zip.sha256)

В Linux или WSL из распакованного каталога part-5 выполните

```sh
sha256sum -c SHA256SUMS
python3 test.py -v
python3 check.py
sh addresses.sh
```

Нужны Python 3.9+, sh и базовые команды Linux. Внешних пакетов Python нет. Для реального чтения следуйте REPRODUCE.md. Без аргументов check.py работает только с эталоном.

[Часть 4 и видео](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-4) · [План Device Tree](https://github.com/AIDevelopersMonster/EBAZ4205/blob/main/docs/EBAZ-29_DEVICE_TREE_RU.md)

Следующая работа — практическая проверка одновременной работы двух ядер.
