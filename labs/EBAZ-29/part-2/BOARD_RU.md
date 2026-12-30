# Протокол EBAZ-29.2.3 • 30 декабря 2026

Сводка ручных команд из терминала EBAZ4205. В таблице приведены пути aliases, совпавшие с окончанием of_node во всех пяти случаях. Для driver приведено последнее имя из /sys/bus/platform/drivers/. Версия загруженной PL этим опытом не установлена.

| Свойство | Путь DT | Блок | Linux | Драйвер |
|---|---|---|---|---|
| ethernet0 | /amba/ethernet@e000b000 | GEM0 | eth0 | macb |
| serial0 | /amba/serial@e0001000 | PS UART1 | ttyPS0 (247:0) | xuartps |
| serial1 | /amba/serial@e0000000 | PS UART0 | ttyPS1 (247:1) | xuartps |
| serial2 | /amba_pl/serial@42c00000 | PL UART Lite по DT | ttyUL2 (204:189) | uartlite |
| spi0 | /amba/spi@e0007000 | PS SPI1 | spi0 | cdns-spi |

Из вывода /proc/consoles

```text
ttyPS0               -W- (EC p  )  247:0
```

Контроллер spi0 зарегистрирован. В узле spi@e0007000 дочерних каталогов нет. Каталог /sys/bus/spi/devices пуст, /dev/spidev* отсутствуют. В /sys/bus/spi/drivers зарегистрированы at25 и m25p80. Драйвер контроллера cdns-spi относится к шине platform.

Выдержка из /proc/config.gz

```text
CONFIG_SPI=y
CONFIG_SPI_MASTER=y
CONFIG_SPI_BITBANG=y
CONFIG_SPI_CADENCE=y
# CONFIG_SPI_GPIO is not set
CONFIG_SPI_XILINX=y
CONFIG_SPI_ZYNQ_QSPI=y
# CONFIG_SPI_SPIDEV is not set
# CONFIG_GPIO_XILINX is not set
```

## Выводы для собственного Linux

Для доступа через spidev потребуется поддержка ядра и привязка драйвера к конкретному устройству. Сначала проверить разводку, выбор кристалла и напряжение. Для штатного драйвера AXI GPIO потребуется CONFIG_GPIO_XILINX, корректный узел DT и соответствующий IP в PL. Успешный доступ через devmem в прежних опытах проверял другой способ управления.

Регистрация ttyUL2 не подтверждает наличие UART Lite в текущем битстриме. Открытие порта, чтение MMIO, проверка сигналов SPI и сетевой обмен в этот опыт не входили.
