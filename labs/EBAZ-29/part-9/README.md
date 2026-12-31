# EBAZ-29.9 · KonSol v1.5.0 и Device Tree v1.2

[Видео](https://youtu.be/zJEPfizjyYk) · [Вся лабораторная с программой](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/EBAZ-29.9.zip) · [Только KonSol 1.5.0](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/KonSol_EBAZ_Loader_v1.5.0.zip) · [Исходники](KonSol-1.5.0/) · [Протокол](BOARD_RU.md) · [Данные для автоматизации](experiment.json)

**DT-03 PASS.** Переименовали /fixedregulator@0 в /regulator-vccpint. Linux привязал reg-fixed-voltage по новому пути. Ссылка cpu0-supply осталась равна 2.

## 1. Подготовка

Распакуйте полный ZIP в отдельную доступную для записи папку. Он содержит исходники KonSol, ETH125, проверки и файлы лабораторной. Отдельный ZIP программы уже включает исходники и базу v1.1. Нужны Windows, Python 3.10+ с Tk, для стенда также OpenSSH и pyserial. В PowerShell из корня лабораторной выполните

```powershell
Set-Location .\KonSol-1.5.0
py -3 -m pip install -r requirements.txt
py -3 -m unittest discover -s tests
.\Start-Editor.cmd
```

При публикации прошли 267 тестов. Подробнее о навигации, сравнении, каталогах и внешних ярлыках см. [руководство](KonSol-1.5.0/README.md). Снимки demo-v1.0 и demo-v1.1 относятся к прошлой части.

## 2. Повторяем в редакторе без платы

1. Откройте [базу v1.1](KonSol-1.5.0/dt/ebaz4205-v1.1.dtb). Выберите fixedregulator@0 → F2 → введите `regulator-vccpint` без слеша. У узла нет reg, поэтому убираем @0.
2. В cpus → cpu@0 → cpu0-supply откройте «HEX и расшифровка». Проверьте путь /regulator-vccpint, VCCPINT, 1 В и 00 00 00 02. Пределы, флаги и обе формы phandle оставьте без изменений.
3. «К модели /» → model → введите без кавычек `KonSol EBAZ4205 ETH125 v1.2`. Нажмите «Проверить». Ожидаются 60 узлов, 19 строк изменений и один резерв.
4. Сохраните в dt собственные копии. Для сверки даны [проект JSON](build/ebaz4205-v1.2.json), [DTS](build/ebaz4205-v1.2.dts) и [DTB](build/ebaz4205-v1.2.dtb). Проект открывается в Editor. Inspector принимает снимки другого формата.

## 3. Проверка на EBAZ4205

Профиль опыта — XC7Z010, DDR 256 МиБ, U-Boot 2015.07, Linux 4.6.0-xilinx из NAND, корень JFFS2 mtdblock6. Для другой разметки сначала проверьте адреса и команду загрузки. Работаем без записи загрузочных разделов и saveenv. Корневая ФС Linux смонтирована rw.

1. Запустите Start-GUI.cmd. Если v1.1 ещё не работает, сначала выполните пункты 3–5 с базой v1.1. Для сравнения сохраняйте одинаковую PL.
2. Настройте SSH с существующим ключом. Device Tree → Читать SSH → проверьте model v1.1. Двойной щелчок на cpu0-supply должен открыть fixedregulator@0. Сохраните копию снимка как before.json. Не создавайте новый эксперимент между снимками.
3. Подключите UART 115200 8N1, включите «Авто-вход в U-Boot», перезапустите Linux. На приглашении zynq-uboot> нажмите «Проверить U-Boot». Адрес DTB 0x02000000, ядра 0x02080000. После холодного старта при необходимости передайте bit/ebaz28_eth125_mii_TEST.bit через UART Kermit в 0x00100000, проверьте CRC32 F43B51FE и нажмите «Программировать FPGA». Нужны FPGA_LOAD_COMMAND_PASS и PCFG_DONE=1. Один DONE не определяет проект.
4. «Сеть / TFTP» → встроенный сервер UDP 69. В изолированной сети укажите адрес ПК и свободный адрес платы одной подсети, отключите DHCP при статической настройке. Проверьте UBOOT_NET_PASS. В U-Boot проверьте уникальный ethaddr.
5. «DTB → DDR» → выберите v1.2. Для файлов этого комплекта включите «Авто-MAC» и снятие старого резерва FDT 0x0F2FE000 + 0x3000. «Только DDR + CRC» → DTB_DDR_PASS. На стенде 11 279 байт и C3055478. С другим MAC ожидается другая CRC. Сравнивайте с итоговой CRC KonSol. При ошибке остановитесь. Нажмите «Linux с DTB из DDR» для повторной передачи и старта. Обычная кнопка Linux может заменить DTB. Для возврата повторите с v1.1 либо загрузите штатную конфигурацию.
6. После запуска Linux снова нажмите «Читать SSH». Сохраните after.json. Проверьте model v1.2, переход от cpu0-supply к regulator-vccpint и драйвер reg-fixed-voltage. В «Сравнение» выберите before.json как базу, снимите HEX. [Пять ожидаемых строк](evidence/inspector.txt).

## 4. Проверки из корня лабораторной

```powershell
py -3 rebuild.py
py -3 selftest.py
py -3 compare.py before.json after.json
```

rebuild.py пересоздаёт три файла в build. Сохраняйте свои правки отдельно. selftest.py использует временные учебные данные. compare.py проверяет настоящие снимки с их внутренними SHA-256. REVIEW требует разбора отличий. Не заменяйте отсутствующие снимки учебными при отчёте о плате.

Linux/WSL, замените BOARD на SSH-имя своей платы. Первые две команды выполняются на соответствующих этапах загрузки.

```sh
ssh -x -T root@BOARD 'sh -s v1.1' < verify.sh
ssh -x -T root@BOARD 'sh -s v1.2' < verify.sh
sha256sum -c SHA256SUMS
dtc -I dts -O dtb -o /tmp/v12.dtb build/ebaz4205-v1.2.dts
```

Старые сценарии с фиксированным путём /fixedregulator@0 рассчитаны на прежние деревья. Для v1.2 используйте verify.sh из этой папки. [Предыдущая часть](https://youtu.be/M4yABR4lxgg). Далее — AMBA.
