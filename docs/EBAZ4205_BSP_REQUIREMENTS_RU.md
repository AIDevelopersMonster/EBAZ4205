# EBAZ4205 — каноническое ТЗ на полноценный Linux BSP для платы

**Дата уточнения:** 2026-12-11. **Статус:** проектное ТЗ, **не** готовая прошивка. Применяется к реальной плате EBAZ4205 (Zynq-7000 XC7Z010), с учётом ревизии и фактически распаянных деталей.

## 1. Главная цель и границы

Создать **собственную воспроизводимую прошивку и Board Support Package** (BSP) для EBAZ4205: PS7/DDR init + FSBL, U-Boot, ядро Linux, DTS/DTB, rootfs и собственная PL. Удалять **неиспользуемое майнинговое ПО, ненужные службы, пакеты, закрытые специфические протоколы ASIC и неприменимые драйверы**; **не удалять полезные возможности платы** ради минимального размера rootfs.

Главный критерий: установлена та минимальная ОС, в которой **вся реально установленная и поддерживаемая периферия платы доступна через штатные ядровые subsystem API/драйверы**, даже когда пользовательское приложение ещё не написано. Внешние функции не считать работающими только потому, что они возможны в Zynq или описаны сторонней XDC. Для опциональных нераспаянных узлов сохранять возможность сборки отдельной аппаратно-специфической конфигурации, но не создавать фиктивные работающие устройства.

**Что уже готово:** [EBAZ-14](EBAZ-14_AUTONOMOUS_LINUX_BOOT_RU.md) — автономная legacy Linux 4.6 без запущенного майнера, Ethernet/DHCP/SSH; [EBAZ-19](EBAZ-19_CLEAN_JFFS2_REBUILD_RU.md) — чистая JFFS2 на NAND и RAM rescue; [EBAZ-20](EBAZ-20_SYSTEM_INVENTORY_RU.md) — аппаратная инвентаризация. Однако *заводские kernel/FSBL/U-Boot/PL* пока остаются в цепочке: это **не самостоятельный полноценный BSP**.

## 2. Обязательная матрица подсистем платы

Условные статусы: **FACTORY_PASS** = доказано лишь со штатной Linux/PL нашего экземпляра; **SOURCE_ONLY** = подтверждено схемами/XDC, не аппаратным тестом; **BSP_PENDING** = готовая собственная связка kernel+DT+PL не проверена.

| Функция платы | Физический путь / подтверждение | Требуемый стандартный интерфейс новой Linux | Приёмочный критерий |
|---|---|---|---|
| ARM Cortex-A9 + DDR3 | PS7, 256 MiB номинально; FACTORY_PASS | SMP, RAM, clocks, PS init, сохранение DDR timing | Cold boot, memtest/стресс с контролем ошибок |
| PS UART | `ttyPS0`, 115200; FACTORY_PASS | kernel console, serial/tty, U-Boot recovery | Весь bootlog + логин + аварийный доступ без PL |
| NAND / MTD / JFFS2 | `mtd0..8`, mtd6 rootfs, RAM rescue; FACTORY_PASS | MTD, NAND ECC, NAND partitions, выбранная rootfs | Чтение, cold boot, backup/rollback; запись лишь после отдельного разрешения |
| microSD | `mmc0`, microSD 16 GiB работала; FACTORY_PASS | MMC/SDHCI, FAT/ext4 при необходимости | Обнаружение, mount, чтение файлов |
| Ethernet RJ45 | PS GEM0→PL EMIO/MII/MDIO→PHY IP101G, возможный PHY 25 MHz; FACTORY_PASS лишь factory PL | `eth0`/network stack, phylib, DHCP, SSH/Dropbear | Link/PHY ID, DHCP/ICMP/SSH, перезагрузка без потери SSH |
| PS GPIO / pinctrl | `e000a000.gpio`, `gpiochip906` с 118 линиями; FACTORY_PASS | `gpio-zynq`, pinctrl, gpiochip API | Запрет доступа к занятым MIO, стабильная карта функциональных линий |
| SW2 / SW3 | MIO20→GPIO926; MIO32→GPIO938 при PS gpiochip base 906; **нажатия подтверждены** | **`gpio-keys`** (IRQ + debounce) либо `gpio-keys-polled` по реальным свойствам IRQ → `/dev/input/eventX` | Нажатие и отпускание каждой кнопки, отсутствие фантомных событий; код KEY_* согласован |
| LED6 red/green | W14 red, W13 green, active-low согласно схемам; SOURCE_ONLY для новой PL | Xilinx AXI GPIO DATA/TRI (2 output) и **опциональный `gpio-leds`** через `/sys/class/leds` | Программно устанавливаются 4 состояния без автогенерации blink; драйверный и raw режимы взаимоисключающие |
| FAN J3 | Reference `PWM U12`, `SPEED V13`; SOURCE_ONLY | PWM provider → `pwm-fan`/hwmon; тахометр через IRQ/GPIO или отдельно driver hwmon | Подтверждённая электрическая полярность и безопасность, управляемое вращение + измеренная RPM (если тахосигнал физически доступен) |
| FAN J5 | Reference `PWM V12`, `SPEED V15`; SOURCE_ONLY | Второй PWM/tach канал, штатный hwmon, независимое управление | То же, включая loss-of-clock/reset failsafe |
| External PL GPIO | DATA1–DATA3, в опубликованном pinmap 42 сигнальных линии; не доказано, что все свободны | `gpiochipN` через PS EMIO или **AXI GPIO** с отдельными защищёнными line-names | Только электрически проверенные доступные линии; не занимать Ethernet/PWM/LED/конфликтные банки |
| UARTLite | Factory `0x42c00000`, `ttyUL2`; FACTORY_PASS для старой PL | `uartlite` при возвращённом IP и корректных clocks/IRQ/DT | Driver probe + фактический loopback/интерфейс по реальной разводке |
| AXI BRAM | Factory `0x40000000`, 8 KiB DT; 128 B READ PASS | Достоверный AXI responder и оформленный экспорт RAM/shared-memory или userspace-протокол | Safe read/write в собственной PL, version+range checks; не подменять factory content |
| PS I2C/SPI и резерв MIO/EMIO | Контроллеры в PS/iomem; физические внешние соединения не доказаны | Linux I2C/SPI **только для подтверждённого pinmux и устройств** | Устройство в `/dev/i2c-*`/`/dev/spidev*` лишь при обоснованном binding; `spidev` не создавать без потребителя |
| Watchdog / reset / clocks | PS watchdog `f8005000` обнаружен; способ управления не проверен | watchdog framework `/dev/watchdog`, common clock/reset | Пробный режим без потери системы, затем безопасное восстановление |
| Температура/мониторинг | PS/PL XADC возможен, конкретные цепи охлаждения и датчики не подтверждены | `hwmon`/thermal, только действительно измеряемые величины | Реальные показания; не изобретать датчик платы |
| RTC/время | Аппаратный RTC не установлен или не подтверждён, SNTP autoboot FACTORY_PASS | system clock + SNTP при сети, RTC лишь при аппаратном наличии | После DHCP корректные часы; без сети явно сообщается отсутствие достоверного времени |
| JTAG/boot/recovery | Dedicated JTAG, физический PS UART, U-Boot/RAM rescue | Отдельный recovery-процесс, не GPIO API | Невозможность заблокировать UART/восстановление ошибочной PL |

**Важный факт:** PS кнопки SW2/SW3 **уже физически испытаны** на нашем экземпляре, с реальными событиями; их новый Linux-драйвер `gpio-keys` пока **не испытан**. Номера GPIO926/938 относятся к заводской загрузке, а не гарантированным глобальным GPIO номерам новой Linux. Для DTS использовать PS gpio controller + *локальные offsets* 20 и 32, после проверки polarity/debounce.

## 3. Архитектурная политика по драйверам

1. **Функция → стандартная Linux subsystem → DT → реальный IP/пин.** Приоритет: `gpiochip` + libgpiod, `gpio-keys`/evdev, `gpio-leds`/LED class, PWM framework, hwmon/thermal, UART tty, MMC, MTD, PHY/netdev, watchdog. Не выдумывать частные ioctl для того, что уже стандартизовано.
2. **GPIO как регистры:** PL AXI GPIO — **стандартный Xilinx IP** с регистрами `GPIO_DATA`/`GPIO_TRI`, без мигания. Решение владельца линий — Linux Device Tree/драйвер или специальная программа на испытании. После binding к драйверу **не писать в те же регистры параллельно через /dev/mem**, чтобы не нарушать shadow-register и владение.
3. **Два режима светодиодов**: диагностический `raw AXI GPIO` и штатный `gpio-leds` (владение линиями драйвером). Не включать оба владельца одновременно. `linux,default-trigger` heartbeat не задавать автоматически.
4. **Кнопки**: штатный `gpio-keys` должен передавать нажатие/отпускание в evdev. Не назначать кнопкам жёстких действий вроде reboot/shutdown без отдельной задачи; приложения решают назначение.
5. **Вентиляторы**: сначала аппаратная схема и проверка полярности, уровня и тахометра; далее **двухканальный PWM** с возможностью безопасного постоянного уровня при старте и потере PS/Linux. Выбор схемы failsafe — только после реальных электрических измерений. Linux `pwm-fan` требует аппаратного/драйверного **PWM provider**; сам факт AXI GPIO не даёт PWM. Опциональный тахометр обрабатывается GPIO IRQ с импульсами/оборот или отдельным FPGA counter + подходящим hwmon драйвером; стандартный `pwm-fan` не умеет автоматически читать произвольный FPGA tach-регистр. Цель API: `/sys/class/hwmon/hwmonX/pwm1`, `fan1_input`, когда backend работает. Включение Thermal Cooling Device — после определения датчика.
6. **Оборудование не поддерживаемое физически** не изображать работающим устройством Linux. Контроллеры I2C/SPI/CAN/RTC могут присутствовать в Zynq, но без обвязки/внешнего разъёма они не обязательны и не должны пробовать неопределённые выводы.
7. **Config для нового ядра**: собирать в kernel необходимые PS драйверы (чтобы не потерять rootfs/console), включить `CONFIG_GPIO_XILINX` для нового AXI GPIO, gpio-keys, evdev, LED class, PWM, hwmon, network, MTD, MMC, watchdog и лишь те модули, которые соответствуют реальным интерфейсам. Не переносить слепо конфигурацию factory Linux 4.6. Если выбран kernel с character device GPIO — пользовательский API `/dev/gpiochipN`, не зависит от динамического global base.
8. **Rootfs**: минимальная понятная (например, Buildroot + BusyBox), SSH Dropbear по ключу, DHCP, SNTP, базовые средства диагностики, udev/mdev по необходимости, журналы преимущественно tmpfs с ограничением размера. Не включать майнера, ASIC daemons, непроверенные vendor services, SNMP/telnet/FTP/веб-панели только ради исторической совместимости. Не убирать нужные средства сервисного восстановления и загрузки драйверов.

## 4. Приоритеты сборки и аппаратные STOP-gates

1. **BSP-FIRST:** до новой PL сформировать полный inventory и скелет Buildroot+kernel+board DTS с **PS UART, DDR, NAND, SD, Ethernet, двумя PS кнопками и watchdog**, добавив стандартные драйверы для будущих GPIO/PWM. Первый независимый kernel/rootfs тестировать **в RAM**, ещё с заводской PL, что позволит сохранить Ethernet/SSH. Это промежуточный тест, не финальный релиз.
2. **PL PLATFORM:** новая PL должна начинаться не с декоративного LED demo, а с интерфейсов, необходимых платы: GEM0→EMIO→IP101G + PHY clock, безопасные PWM/tach J3/J5, AXI GPIO red/green и спланированные DATA GPIO. AXI UARTLite/BRAM добавлять по проверенному контракту. Никакой майнинговой ASIC logic. Зафиксировать XDC, PS7 init, clocks, reset, utilization, DRC, STA.
3. **COLD BOOT:** не hot `/dev/xdevcfg` и не замена `mtd5` по SSH. До реального теста PL подтвердить PS UART recovery, отключить в временном DT узлы отсутствующих AXI slaves, оценить охлаждение и безопасную полярность PWM на *обесточенном/испытательном стенде*; старый NAND неизменен.
4. **ГАРАНТИРОВАННЫЕ API:** принять каждую подсистему только после теста устройства + драйвера + userspace: SW2/SW3 evdev; LED 4 режима; FAN J3/J5 pwm / RPM / failsafe; GPIO безопасные line requests; UART, MMC/NAND и ETH/SSH; watchdog/thermal в пределах реально распаянного.
5. **ВЫПУСК:** после сборки и испытаний собственной full firmware (FSBL, U-Boot, kernel, DTB, rootfs, PL) и повторяемого восстановления — отдельным разрешённым этапом NAND deployment с проверенным rollback. Никаких заводских приватных NAND dumps/bitstreams/ключей в публичном GitHub.

**Приёмочная формула:** `CLEAN_LINUX` означает **без ненужного софта**, а не **без драйверов оборудования**. `EBAZ4205_BSP_COMPLETE_PASS` только после подтверждения физических обязательных функций и recovery; пока статус **PENDING**.

## 5. Проверенные источники и ограничения

- [Матрица реально проверенных функций](VERIFICATION_MATRIX_RU.md) — измерения одного экземпляра, factory PL.
- [EBAZ-21 — EBAZ4205 pinout](EBAZ-21_BOARD_PINOUT_AND_FACTORY_FPGA_RU.md), [EBAZ-23 — PS MIO/EMIO](EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md), [EBAZ-25 — собственная PL](EBAZ-25_COMPATIBLE_PL_RECONSTRUCTION_RU.md), [EBAZ-28 — safe boot](EBAZ-28_SAFE_BOOT_AND_DRIVER_STUBS_RU.md).
- [Физически проверенные кнопки SW2/SW3](../sdcard/EBAZ4205/tests/buttons/README.md).
- [Linux: subsystem drivers using GPIO](https://www.kernel.org/doc/html/v5.13/driver-api/gpio/drivers-on-gpio.html), [Linux pwm-fan hwmon](https://docs.kernel.org/next/hwmon/pwm-fan.html).
