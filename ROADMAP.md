# EBAZ4205 — дорожная карта и точка продолжения

**Восстановлена 11.12.2026 из ранее сохранённых журналов.** Это навигационный индекс прежней программы, а не новый план и не новый аппаратный результат. Исходная контрольная точка: [коммит 716e04a от 09.11.2026](https://github.com/AIDevelopersMonster/EBAZ4205/commit/716e04aba028ea7a4959ca28645093ff8585d21b).

## Назначение

Полноценная управляемая Linux-платформа EBAZ4205 без ненужной майнинговой логики и программ. Исторический порядок работ ниже сохранён; полезные штатные аппаратные интерфейсы возвращаются поэтапно. Уточнения владельца 11.12.2026 о полноте BSP (кнопки, вентиляторы, GPIO, драйверы и прочие возможности платы) отдельно зафиксированы в [требованиях BSP](docs/EBAZ4205_BSP_REQUIREMENTS_RU.md). Их нельзя считать пройденными испытаниями или датировать ноябрём.

**Источники прежней программы:** [EBAZ-25, редакция до 11.12.2026](https://github.com/AIDevelopersMonster/EBAZ4205/blob/716e04aba028ea7a4959ca28645093ff8585d21b/docs/EBAZ-25_COMPATIBLE_PL_RECONSTRUCTION_RU.md); [EBAZ-28, исходная ноябрьская редакция](https://github.com/AIDevelopersMonster/EBAZ4205/blob/716e04aba028ea7a4959ca28645093ff8585d21b/docs/EBAZ-28_SAFE_BOOT_AND_DRIVER_STUBS_RU.md). Подробности результатов — [матрица верификации](docs/VERIFICATION_MATRIX_RU.md), [оглавление](docs/README.md).

## Историческая последовательность и статус

| Этап | Результат / ограничение |
|---|---|
| [EBAZ-03](docs/EBAZ-03_UART_LINUX_SHELL_RU.md)–[14](docs/EBAZ-14_AUTONOMOUS_LINUX_BOOT_RU.md) | UART/U-Boot; автономная NAND Linux, DHCP, SSH, отключён майнер — подтверждено |
| [EBAZ-15](docs/EBAZ-15_CLIENT_HANDOFF_RU.md), [16](docs/EBAZ-16_JFFS2_CRC_AUDIT_RU.md), [19](docs/EBAZ-19_CLEAN_JFFS2_REBUILD_RU.md) | Резервные копии, восстановление и чистая JFFS2; cold NAND boot и RAM rescue — подтверждено |
| [EBAZ-20](docs/EBAZ-20_SYSTEM_INVENTORY_RU.md), [boot/CPU audit](docs/EBAZ-20_BOOT_INIT_CPU_AUDIT_RU.md) | ARM toolchain, чтение 128 B BRAM, работа SNTP с автозапуском — подтверждено на прежней PL |
| [EBAZ-21](docs/EBAZ-21_BOARD_PINOUT_AND_FACTORY_FPGA_RU.md)–[23](docs/EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md) | Карта аппаратуры, SD и кнопки SW2/MIO20, SW3/MIO32 — физически проверены; FAN, DATA и другие сигналы частично по схемам |
| [EBAZ-24](docs/EBAZ-24_FPGA_ETHERNET_SAFE_BRINGUP_RU.md) | Сборка экспериментальной LED PL; опыт показал риск повторного PCAP; [журнал зависания](rtl/ebaz24-led-blink/docs/PCAP_REPEAT_HANG_2026-11-08_RU.md). Не считать полноценной собственной PL |
| [EBAZ-25](docs/EBAZ-25_COMPATIBLE_PL_RECONSTRUCTION_RU.md) | План собственной совместимой PL с Ethernet, BRAM, UARTLite; исходные проекты исследованы |
| [EBAZ-26](docs/EBAZ-26_FACTORY_BITSTREAM_FORENSICS_RU.md)–[27](docs/EBAZ-27_FACTORY_PL_RESOURCE_MAPPING_RU.md) | Извлечение bitstream, FASM, ресурсы и ограниченные физические маршруты; не восстановлен полный netlist, не доказана свободная область |
| **EBAZ-28.0/28.1A–E — точка остановки** | Инвентаризация реального ядра/DT/GPIO; локальные 15/15 статических проверок AXI GPIO; offline mock MMIO PASS. Vivado новой PL, DTB и совместная аппаратная загрузка PENDING |
| EBAZ-28.2 | Минимальная AXI PL и безопасные регистры; реальные драйверы и проверка адресов |
| EBAZ-28.3 | GEM0/EMIO/MII/MDIO/IP101G, проверка 25 MHz PHY, DHCP/SSH; затем BRAM и UARTLite |
| EBAZ-28.4 | PWM/tach J3/J5, безопасное управление вентиляторами, LED/GPIO и дополнительные блоки |

## Контрольная точка 09.11.2026: EBAZ-28.1E

* Linux 4.6.0-xilinx, GCC 5.2.0, `CONFIG_GPIO_ZYNQ=y`, `CONFIG_GPIO_XILINX=n`, `CONFIG_MODVERSIONS=y`. Точное исходное дерево/Module.symvers для vendor-модуля не установлены.
* Стандартный AXI GPIO v2.0, два вывода LED W14/W13, proposed base 0x41200000. Без автономной мигалки. На старой PL этот адрес не использовать.
* Локальные комплекты `EBAZ28_AXI_GPIO_first_boot.zip` и `EBAZ28_AXI_GPIO_MMIO_offline_stage.zip` отмечены в историческом документе; **исходники архивов в публичном GitHub не подтверждены**. Локальный static PASS и native mock PASS не являются Vivado или аппаратным PASS.
* Прежние два трека: FPGA — совместимая PS7+AXI GPIO и безопасный холодный boot с отдельным DTB; KERNEL — воспроизведение vendor build или отдельное тестовое ядро.
* Прежний ближайший инженерный рубеж: собрать и проверить новую PL в Vivado (PS7/DDR/MIO baseline, clocks, reset, synth/route/DRC/STA), подготовить отдельный DTB и безопасную загрузку без записи NAND. Точное состояние PS7 проекта и артефактов требуется подтвердить, а не предполагать их готовыми.
* Установленный Vivado 2025.2.1, путь подтверждён владельцем 11.12.2026: `C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat`. Этот факт относится к декабрьскому восстановлению рабочего окружения.
* **Новая отдельная полная Linux+BSP не собрана и не испытана.** Предложенный 11.12.2026 пересмотр очередности BSP/PL в текущем EBAZ-28 не заменяет исходный ноябрьский порядок автоматически.

## Правила продолжения

Сначала читать этот файл, исторический документ EBAZ-28 и актуальный журнал. После каждого реально выполненного этапа дописывать дату, проверенный результат, источник/commit, ограничения, остаток работ и следующую конкретную операцию. Не начинать повторно завершённые исследования. Не заменять прежний план новыми задачами без явной фиксации изменения.

Рабочую NAND не менять и не делать hot PCAP из живой Linux до отдельно согласованного проверенного recovery. Сохранять физический PS UART, проверять охлаждение перед заменой PL, учитывать потерю Ethernet. Не публиковать заводские дампы, bitstreams и закрытые ключи.

**Текущий статус:** EBAZ-28.1E — OFFLINE/STATIC PASS, HARDWARE PENDING. Полноценный BSP — PENDING.

## Где хранится прежняя документация

* [Репозиторий EBAZ4205](https://github.com/AIDevelopersMonster/EBAZ4205) — технические журналы, исходники, карты и история Git.
