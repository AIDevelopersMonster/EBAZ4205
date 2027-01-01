# EBAZ-29.12 · Один SLCR, два отображения в Linux

[![SLCR Inspector](header.jpg)](https://youtu.be/ih831w2juK0)

[Видео](https://youtu.be/ih831w2juK0) · [KonSol v1.7.0](KonSol_EBAZ_Loader_v1.7.0.zip) · [Запуск и исходники](KonSol-1.7.0/README.md) · [Весь комплект](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-12/EBAZ-29.12.zip) · [Обложка](evidence/cover.png)

На EBAZ4205 с Zynq-7010, ETH125 и Linux 4.6.0-xilinx проверяем, как ядро использует System Level Control Registers. Сохраняем Device Tree v1.2 [из части 9](https://github.com/AIDevelopersMonster/EBAZ4205/tree/main/labs/EBAZ-29/part-9). Прошивать плату для чтения снимка не требуется.

## Повторение на плате

1. Распакуйте комплект. В Windows установите Python 3.10+ с Tk и OpenSSH. В каталоге KonSol-1.7.0 выполните `py -3 -m pip install -r requirements.txt`, запустите Start-GUI.cmd.
2. В SLCR нажмите «DTB v1.2». Проверьте карту ниже. Это локальный файл. Если Linux уже работает с таким деревом, оставьте плату включённой. Для другой версии сначала воспроизведите загрузку из DDR по части 9.
3. В «SSH / Linux» укажите IP платы, пользователя root и свой ключ. Сверьте ключ хоста и проверьте SSH. Откройте SLCR → «Снимок SSH». Проверьте модель, статус карты, вкладки «Проверка DT и ядро» и «Протокол SSH». Сохраните TXT и JSON из «Папка SLCR».
4. Сопоставьте строки с [экраном стенда](evidence/ssh.webp). Имя konsol опционально. Смена hostname действует до перезагрузки, старое приглашение UART может сохраниться. Проверка выполняется командой hostname. Для возврата есть кнопка «Вернуть zedboard…».

Из POSIX-оболочки на ПК можно собрать тот же снимок напрямую. Подставьте IP своего стенда. Сборщик только читает данные, обходится без debugfs и доступа к /dev/mem.

```sh
ssh -x root@192.168.1.67 'sh -s' < KonSol-1.7.0/slcr.sh > live.txt
python3 -B replay.py live.txt
```

## Как проверить результат

У /amba/slcr@f8000000 значение reg задаёт базу 0xF8000000 и размер 0x1000 (4096 байт). Совместимости по порядку — xlnx,zynq-slcr, syscon, simple-mfd. Phandle равен 4. В этой реализации смещения детей считаются от базы SLCR. Само пустое ranges не задаёт прибавление базы.

| Узел | Смещение / байт | Физический диапазон, hex | syscon | Драйвер в sysfs | Расчётный VA стенда |
|---|---|---|---|---|---|
| slcr@f8000000 | 0 / 4096 | F8000000–F8000FFF | — | UNBOUND | два отображения |
| clkc@100 | 0x100 / 256 | F8000100–F80001FF | — | UNBOUND | D0802100 |
| rstc@200 | 0x200 / 72 | F8000200–F8000247 | 4 | reset_zynq | D0804200 |
| pinctrl@700 | 0x700 / 512 | F8000700–F80008FF | 4 | zynq-pinctrl | D0804700 |

На плате выполните

```sh
S=/sys/firmware/devicetree/base/amba/slcr@f8000000
tr '\000' '\n' < "$S/compatible"
od -An -tx1 "$S/reg"
wc -c "$S/ranges"
od -An -tx1 "$S/phandle"
for n in clkc@100 rstc@200 pinctrl@700; do
  echo "$n"
  od -An -tx1 "$S/$n/reg"
  if test -f "$S/$n/syscon"; then od -An -tx1 "$S/$n/syscon"; else echo absent; fi
done
grep -i f8000000 /proc/vmallocinfo
dmesg | grep zynq_clock_init
zcat /proc/config.gz | grep -E 'DEBUG_FS|REGMAP|MFD_SYSCON'
```

В журнале стенда обе строки содержат phys=f8000000. Раннее отображение of_iomap даёт D0802000 + 100 hex, что совпадает с сообщением ядра «clkc starts at d0802100». Для SYSCON/REGMAP берём D0804000 из of_syscon_register и прибавляем 0x200 либо 0x700. Эти два VA получены расчётом. При другой загрузке базы могут измениться. Размер записи vmallocinfo 8192 не расширяет физический блок.

UNBOUND означает отсутствие ссылки driver у platform-устройства. Ранняя инициализация возможна и в этом случае. На стенде включены REGMAP, REGMAP_MMIO и MFD_SYSCON, DEBUG_FS отключён. Пустой поиск в /proc/iomem сам по себе не исключает отображений. При недоступном vmallocinfo пометьте VA как неизвестный.

## Проверка без платы и автоматизация

Из каталога этой инструкции выполните (в Windows замените python3 на py -3)

```sh
python3 -B replay.py
python3 -B replay.py KonSol-1.7.0/dt/ebaz4205-v1.2.dtb
(cd KonSol-1.7.0 && python3 -B -m unittest discover -s tests -q)
sha256sum -c SHA256SUMS
```

[Входной TXT](evidence/reconstructed.txt) реконструирован из DTB, вывода терминала и снимка экрана. Исходный SSH-файл со стенда отсутствует. Для своего опыта передайте путь к TXT или JSON с полем raw. Сравните с [ожидаемым JSON](evidence/expected.json). Адреса в JSON десятичные. Код 0 и dt_pass=true подтверждают модель и проверки карты SLCR в KonSol. При предупреждениях или ошибке чтения код ненулевой. Сверяйте bindings, maps и config отдельно. У локального DTB эти поля пусты. Не засчитывайте офлайн-проверку за испытание оборудования.

Для дальнейшего разбора ядра см. [SLCR](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/arch/arm/mach-zynq/slcr.c) и [syscon](https://github.com/Xilinx/linux-xlnx/blob/xilinx-v2016.4/drivers/mfd/syscon.c). Точный коммит сборки стенда неизвестен.
