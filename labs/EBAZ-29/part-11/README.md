# EBAZ-29.11 · Как перенести прерывания Ethernet на второе ядро

[![GIC — переключаем прерывания](header.jpg)](https://youtu.be/f0X6CPEMMRc)

[Видео](https://youtu.be/f0X6CPEMMRc) · [Скачать KonSol v1.6.1](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/KonSol_EBAZ_Loader_v1.6.1.zip) · [Лабораторная с исходниками и протоколами](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/EBAZ-29.11.zip) · [Исходники](KonSol-1.6.1/) · [Обложка](evidence/cover.png)

На плате EBAZ4205 за пять секунд контрольного интервала CPU1 принял все 24 прерывания eth0. После опыта маска Linux вернулась к 3, а аппаратная цель GIC — к CPU0. Число прерываний зависит от трафика.

## Без платы · для читателя и ИИ

Распакуйте лабораторную. В её корне выполните с Python 3.10+ (в Linux замените py -3 на python3).

~~~powershell
py -3 replay.py
py -3 replay.py .\evidence\run-excerpt.txt
~~~

[Проверка](replay.py) использует парсер из папки KonSol-1.6.1. SSH не запускается. По умолчанию читается [выдержка из опыта](evidence/run-excerpt.txt), в которой из присланного автором текста оставлены диагностика, границы этапов, строки eth0, Err и SSH sample. Полный файл четырёх этапов отдельно не предоставлялся. [Ожидаемый JSON](evidence/result.json) получен из этой выдержки. Для просмотра в KonSol используйте GIC → Открыть TXT. Кнопка «Демо» загружает другой, синтетический пример.

Для нового отчёта передайте replay.py путь к собственному четырёхэтапному TXT, сохраните входной файл, JSON, версию Linux и DT. Указывайте источник данных. Код 0 — PASS, 1 — REVIEW, 2 — INVALID. Проверка строже GUI и дополнительно проверяет TYPER, соседние байты, монотонность счётчиков и четыре нулевых Err. Одиночный снимок для проверки полного опыта не подходит. Номер IRQ определяется во время запуска.

## Стенд и запуск

1. EBAZ4205 XC7Z010, два Cortex-A9, ETH125, Linux 4.6.0-xilinx, BusyBox, [DTS](KonSol-1.6.1/dt/ebaz4205-v1.2.dts) и [DTB v1.2](KonSol-1.6.1/dt/ebaz4205-v1.2.dtb). [Подготовка и загрузка через DDR](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-9). Если система уже работает, перезагрузка не нужна. В этой части DT не изменяли.
2. Из папки KonSol-1.6.1 запустите py -3 -m pip install -r requirements.txt и Start-GUI.cmd. Требуются Windows, Python с Tk, OpenSSH и проверенный ключ хоста. Подключите резервную консоль UART 115200 8N1. В SSH / Linux выберите адрес платы (у автора 192.168.1.67), root и свой ключ. Проверьте SSH.
3. В Device Tree Inspector прочитайте по SSH узлы [GIC](evidence/gic.png) и [Ethernet](evidence/eth0.png). У /amba свойство interrupt-parent ссылается на phandle 3. У контроллера #interrupt-cells = 3. В interrupts = <0 22 4> первая ячейка задаёт SPI, вторая — индекс 22, третья — активный высокий уровень. GIC ID = 32 + 22 = 54. Linux назначил IRQ 148 в этой загрузке. UNBOUND у GIC совместим с ранней инициализацией IRQCHIP_DECLARE.
4. GIC → Снимок SSH. Сравните [окно](evidence/ssh.webp) и [полный TXT](evidence/gic-20270101-165113-724173.txt). В [v1.6.0](evidence/gic-20270101-163215-150258.txt) чтение давало NA. Версия 1.6.1 нашла /sbin/devmem после дополнения PATH. При NA изучите DIAG и остановитесь до опыта.
5. Убедитесь, что маска равна 3, цель CPU0. Оставьте UART подключённым. Нажмите «Опыт CPU1 → возврат» один раз и подтвердите. [Скрипт](KonSol-1.6.1/gic.sh) пишет только в smp_affinity, передаёт пять сообщений SSH и пытается восстановить маску. Не запускайте второй экземпляр или irqbalance одновременно. [Инструкция и возврат через UART](KonSol-1.6.1/GIC_RU.md). При потере SSH проверьте через UART текущий номер eth0, маску и регистр. Для этого стенда с исходной маской 3 и подтверждённым IRQ 148 восстановление выполняет команда echo 3 > /proc/irq/148/smp_affinity. Не пишите в GIC через devmem.
6. Выберите этапы по очереди. Сохранённые TXT и JSON находятся в KonSol-1.6.1/gic. Повторите снимок после опыта, чтобы проверить текущую цель.

| Этап | Маска | ITARGETSR13 | CPU0 | CPU1 |
|---|---:|---|---:|---:|
| BEFORE | 3 | 0x01010101 | 115540 | 131 |
| CPU1 | 2 | 0x01020101 | 115544 | 135 |
| AFTER | 2 | 0x01020101 | 115544 | 159 |
| RESTORED | 3 | 0x01010101 | 115547 | 163 |

Вычитайте CPU1 из AFTER по каждой колонке счётчиков. Переходные интервалы в результат не входят. Маска 3 разрешает оба ядра. Драйвер выбирает одну цель. Счётчики накопительные.

## Независимая проверка через UART

Только для указанного профиля платы. Сначала проверьте адрес Distributor по reg. Первый диапазон начинается с 0xF8F01000, второй (CPU Interface) с 0xF8F00100. Читайте только перечисленные регистры.

~~~sh
A=/sys/firmware/devicetree/base/amba
G=$A/interrupt-controller@f8f01000
for f in "$G/reg" "$G/phandle" "$G/#interrupt-cells" "$A/interrupt-parent" "$A/ethernet@e000b000/interrupts"; do echo "$f"; od -An -tx1 "$f"; done
grep eth0 /proc/interrupts
/sbin/devmem 0xF8F01000 32
/sbin/devmem 0xF8F01004 32
/sbin/devmem 0xF8F01008 32
/sbin/devmem 0xF8F01834 32
~~~

На стенде CTLR = 0x00000001, TYPER = 0x0000FC22, IIDR = 0x0102043B. Поля TYPER [7:5] + 1 дают два интерфейса, ([4:0] + 1) × 32 даёт 96 идентификаторов. SGI 0–15, PPI 16–31, SPI 32–95. Для ID 54 адрес равен 0xF8F01000 + 0x800 + 4 × floor(54/4). Байт цели лежит в битах 23:16. В ручном опыте с ping -c 10 192.168.1.65 на адрес ПК прирост составил 0 и 68, потери 0%. Это отдельный опыт.

[Описание GIC](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/Documentation/devicetree/bindings/interrupt-controller/arm,gic.txt) · [Драйвер Xilinx](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/drivers/irqchip/irq-gic.c) · [IRQ Domain](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/kernel/irq/irqdomain.c). Версия исходников служит ориентиром, точный коммит ядра стенда неизвестен.

Проверка программы из каталога KonSol-1.6.1 — py -3 -m unittest discover -s tests. На Linux прошли 273 теста. Для сверки комплекта используйте SHA256SUMS из корня лабораторной и sha256sum -c SHA256SUMS. В Windows для архива используйте Get-FileHash с SHA256 и соответствующий файл .sha256.
