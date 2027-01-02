# EBAZ-29.18 · Контроллер сбросов RSTC и KonSol v1.9.1

[Видео](https://youtu.be/9GPXBb0OYwM) · [Весь комплект](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-18/EBAZ-29.18.zip) · [Программа и исходники](KonSol-1.9.1.zip) · [Данные стенда](evidence/board.json) · [SHA256](SHA256SUMS)

![Контроллер сбросов Zynq-7010](media/cover.jpg)

На EBAZ4205 физически реализован один Ethernet-интерфейс. В Zynq два блока GEM. Разберём на примере GEM0, какие сведения дают регистры сброса, тактирование, дерево устройств и драйвер Linux.

## Без платы

1. Распакуйте комплект в отдельную папку. Выполните в ней `py -3 -B verify.py` или `python3 -B verify.py`. Нужен Python 3.10+. Ожидается `PASS OFFLINE | ETH125 | DT 45 | clocks 25 | resets 0 | RSTC 0x200 + 0x48`.
2. Распакуйте KonSol-1.9.1.zip. В папке KonSol-1.9.1 установите зависимости командой `py -3 -m pip install -r requirements.txt`. Нужны Tk и pyserial 3.5. Запустите Start-GUI.cmd → Reset → Reset / Clock / DT / Linux → Демо 29.18. Найдите GEM0. Выберите GEM0_REF_RST и перейдите в Clock, затем Device Tree. Демо использует локальный DTB, архив Clock и пример Reset без драйверов sysfs.
3. Для проверки кода из каталога программы выполните `py -3 -B -m unittest discover -s tests` и `py -3 -B configurator/test.py`. На Windows часть тестов POSIX может пропускаться. Кнопки «Узлы DT» и «Редактор DT» находятся в Device Tree Inspector. Профиль ETH125 + GPIO даёт 45 узлов и 25 ссылок clocks.

## На стенде

Использован XC7Z010, U-Boot 2015.07, Linux 4.6.0-xilinx и штатная JFFS2. При уже загруженной ETH125 и исправленном DT переходите к пункту 3. Не выполняйте сбросы и не записывайте образы в NAND.

1. Для восстановления сеанса используйте UART 115200 8N1, остановите загрузку в U-Boot. Проверьте профиль ядра 0x02080000, DTB 0x02000000 и root=/dev/mtdblock6. При несовпадении остановитесь. Через KonSol загрузите bit/ebaz28_eth125_mii_TEST.bit в DDR 0x00100000 по TFTP или UART. Сверьте 2083878 байт и CRC32 F43B51FE до программирования FPGA. Проверьте код 0 и DONE. [Подготовка стенда](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-15).
2. Проверьте сеть. «DTB → DDR» → dt/eth125-v1.3-fix.dtb, 7743 байта, Авто-MAC со своим ethaddr и удаление старого резерва 0x0F2FE000 + 0x3000. После обработки ожидаются 7735 байт. Сравните CRC с локальным расчётом для вашего MAC. После DTB_DDR_PASS выполните «Linux с DTB из DDR». Строка model прежняя, отличия — memory@0 и pmu@f8891000. [Изменения](dt/changes.diff) · [DTS для dtc](dt/eth125-v1.3-fix.dts) · [Проверка DT-04/05](dt/check.sh).
3. В SSH / Linux задайте IP, root и свой ключ OpenSSH. Сверьте ключ хоста, проверьте SSH. Нужны доступ к /sys и devmem от root. Reset → «Тест DT v1.3» автоматически делает снимок и проверяет его. Отчёты TXT и JSON сохраняются в experiments/<идентификатор>/reports. В консоли из папки программы можно выполнить `py -3 regression.py --ip IP_ПЛАТЫ --key "ПУТЬ_К_КЛЮЧУ"`. В этом случае результаты попадают в checks. Указывайте оба параметра для своего стенда.
4. Для независимой сверки из Bash на ПК выполните `ssh root@BOARD_IP 'sh -s' < read-board.sh`. Скрипт читает SLCR, DEVCFG и Linux без доступа к адресам AXI GPIO. Для нового снимка с навигацией используйте «Снимок SSH + DT». Комплект links19-*.json сохраняется в snapshots. Перед передачей журналов удалите персональные данные.

## Интерпретация

[Карта SLCR](media/01-RSTC.svg) · [Биты GEM](media/02-GEM.svg) · [Сравнение](media/03-Compare.svg) · [Домены](evidence/domains.png) · [Регистры](evidence/registers.png) · [REBOOT_STATUS](evidence/reboot.png)

- rstc@200 занимает 0xF8000200–0xF8000247. syscon указывает на SLCR, #reset-cells равен 1. Драйвер reset_zynq привязан. В этом DT нет явных ссылок resets. Связь аппаратного блока с тактированием в инспекторе сама по себе не создаёт ссылку DT.
- Для описанных линий ARM32 ID = 32 × ((адрес − 0xF8000200) / 4) + бит. У GEM0 биты 0, 4, 6 дают ID 160, 164, 166. У FPGA биты 0–3 дают 512–515. Ноль в GEM_RST_CTRL и FPGA_RST_CTRL означает снятый сброс. На стенде eth0 показал 100 Мбит/с full duplex.
- RS_AWDT_CTRL, REBOOT_STATUS и BOOT_MODE находятся за пределами области rstc. В 0x00480000 установлены POR и SLC_RST. Эти изменяемые флаги не определяют однозначно последовательность перезагрузок. DEVCFG_INT_STS хранит события, DONE не идентифицирует битстрим.
- [AMD UG585](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-GEM_RST_CTRL-Details) · [FPGA_RST_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA_RST_CTRL-Details) · [Драйвер Xilinx](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/drivers/reset/reset-zynq.c).

## Для повторного запуска и автоматизации

Начните с verify.py и evidence/board.json. В src вынесены ключевые модули для чтения. Полный запускаемый проект с зависимыми модулями, тестами, конфигуратором и битстримом находится в KonSol-1.9.1.zip. Проверка на плате завершилась PASS по сообщению оператора. board.json содержит сводку полученных значений. Исходный TXT остался на ПК стенда.

Коды regression.py — 0 PASS, 1 REVIEW при расхождении с профилем, 2 ERROR при ошибке сбора или разбора. Проверка охватывает структуру DT с исключениями загрузчика, выбранные драйверы, сбросы, FCLK0/1, GEM0 APER, IRQ, Ethernet, RAM, online CPU, консоль и rootfs. Нагрузочный тест SMP и физическая проверка выводов сюда не входят. При REVIEW сохраните отличия и проверьте модель, исправленные пути и Ethernet. Не меняйте эталон автоматически. Следующий этап — EBAZ-29.19, PINCTRL и MIO.
