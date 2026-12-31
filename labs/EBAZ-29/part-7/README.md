# EBAZ-29.7 · Загружаем свой Device Tree из DDR

[Видео эксперимента](https://youtu.be/Xe35LXHjFW4) · [Полный комплект с KonSol 1.4.1 и ETH125](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-7/EBAZ-29.7-KonSol-1.4.1.zip) · [SHA-256 архива](EBAZ-29.7-KonSol-1.4.1.zip.sha256) · [Протокол](BOARD_RU.md) · [Инструкция](REPRODUCE.md)

Проверяем, что Linux принял нашу редакцию дерева. Меняем одно свойство корня, собираем DTB, загружаем через Ethernet и читаем /model из работающего ядра. В отдельном опыте прослеживаем путь от /pmu до драйвера armv7-pmu.

| Выбор | Проект редактора | Исходник | Бинарный файл до подготовки |
|---|---|---|---|
| Подтверждённая метка KonSol EBAZ4205 ETH125 | [JSON](build/ebaz4205-video.json) | [DTS](build/ebaz4205-video.dts) | [DTB](build/ebaz4205-video.dtb) |
| Вариант для повторной съёмки с суффиксом v1.0 | [JSON](build/ebaz4205-v1.0.json) | [DTS](build/ebaz4205-v1.0.dts) | [DTB](build/ebaz4205-v1.0.dtb) |

Файлы восстановлены из примера редактора. Для первой строки SHA-256 DTB совпал со снимком пользователя. Для второй подтверждена локальная сборка. Обе строки содержат учебный MAC и старый резерв FDT. Перед передачей см. шаг 5 инструкции. В NAND их не прошивать.

В архиве есть весь исходный код приложения, тесты, регистровые таблицы и bitstream. Распакуйте целиком. Начните с KonSol-1.4.1/Start-GUI.cmd. Файлы в build/ можно пересоздать командой python rebuild.py из распакованной папки. Сохраняйте свои изменения отдельно. [Сценарий сборки](rebuild.py) · [Контроль файлов](SHA256SUMS) · [Проверка Linux](verify-linux.sh) · [Данные для автоматизации](experiment.json).

[Журнал исправлений](https://github.com/AIDevelopersMonster/EBAZ4205/blob/main/labs/EBAZ-29/CORRECTIONS_RU.md) · [План и сторонние проекты](https://github.com/AIDevelopersMonster/EBAZ4205/blob/main/docs/EBAZ-29_DEVICE_TREE_RU.md)
