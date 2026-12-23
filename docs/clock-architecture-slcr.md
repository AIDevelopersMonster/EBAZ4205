# EBAZ4205 — Clock Architecture / SLCR

Статус: аппаратный дамп от 2026-12-24; побитовая сверка с UG585 v1.15 (2026-02-06) завершена для всех документированных регистров диапазона. Не лабораторное измерение физических частот.

## Аппаратная платформа

Zynq XC7Z010, Linux 4.6.0-xilinx (штатная среда), консоль root@zedboard-zynq7. По макрофотографиям платы: генератор TXC с маркировкой 33.333 и отдельный кварц Ethernet 25.000. Точная модель и электрические характеристики генератора не установлены. Фотографии в данный файл не включены.

## Метод

debugfs отсутствует в /proc/filesystems; /sys/kernel/debug отсутствует, попытка mount завершилась ошибкой No such file or directory. Вероятно, CONFIG_DEBUG_FS отключён; конфигурация ядра не проверена. Чтение SLCR через devmem, без записи регистров. Исходная команда эксперимента (диапазон включает зарезервированные адреса; для будущих повторов предпочтителен список документированных регистров):

```sh
a=$((0xF8000100))
while [ "$a" -le $((0xF80001C4)) ]
do
    printf '0x%08X = ' "$a"
    devmem "$a" 32
    a=$((a+4))
done
```

## Первичные данные: полный дамп (50 слов)

```text
0xF8000100 = 0x00028000
0xF8000104 = 0x00020000
0xF8000108 = 0x0001E000
0xF800010C = 0x0000003F
0xF8000110 = 0x000FA220
0xF8000114 = 0x0012C220
0xF8000118 = 0x001452C0
0xF800011C = 0x00000000
0xF8000120 = 0x1F000200
0xF8000124 = 0x0C200003
0xF8000128 = 0x00700F01
0xF800012C = 0x01208440
0xF8000130 = 0x00101941
0xF8000134 = 0x00101941
0xF8000138 = 0x00000011
0xF800013C = 0x00000001
0xF8000140 = 0x01400241
0xF8000144 = 0x00003C00
0xF8000148 = 0x00000A01
0xF800014C = 0x00002820
0xF8000150 = 0x00001401
0xF8000154 = 0x00001402
0xF8000158 = 0x00000602
0xF800015C = 0x00501900
0xF8000160 = 0x00000000
0xF8000164 = 0x00000F03
0xF8000168 = 0x00000501
0xF800016C = 0x00000000
0xF8000170 = 0x00200400
0xF8000174 = 0x00000000
0xF8000178 = 0x00000000
0xF800017C = 0x00010000
0xF8000180 = 0x00500800
0xF8000184 = 0x00000000
0xF8000188 = 0x00000000
0xF800018C = 0x00010000
0xF8000190 = 0x00101800
0xF8000194 = 0x00000000
0xF8000198 = 0x00000001
0xF800019C = 0x00000000
0xF80001A0 = 0x00101800
0xF80001A4 = 0x00000000
0xF80001A8 = 0x00000001
0xF80001AC = 0x00000000
0xF80001B0 = 0x00000000
0xF80001B4 = 0x00000000
0xF80001B8 = 0x0000001F
0xF80001BC = 0x00000000
0xF80001C0 = 0x00000001
0xF80001C4 = 0x00000001
```

## 1. Методика и границы верификации

Источник определения регистров — AMD **Zynq 7000 SoC Technical Reference Manual, UG585 v1.15**, раздел [Register Summary (SLCR)](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-Summary?tocId=WWv9iZ11jDQACaJg_3n4Ag), подразделы Register Details (ссылки непосредственно в таблице ниже) и глава Clocks. Считаны 50 последовательных 32-битных слов; 44 имеют документированные имена; 6 не представлены в карте SLCR. Для каждого документированного слова проверены все именованные битовые поля, включая нули, особые зарезервированные поля и маска остальных разрядов.

Расшифровка поля [h:l]: `(value >> l) & ((1 << (h-l+1))-1)`. Для одиночного бита используется маска 1. Для остальных разрядов в таблице дана маска R; результат `value & R` равен 0. Маски и значения рассчитаны программно: проверено отсутствие перекрытия полей и ненулевых остатков. В USB-регистрах явно выделены reserved_fixed, в THR_CTRL — reserved_mode, в THR_CNT — reserved_keep (псевдоимена для удобства, не оригинальные имена AMD). Ненулевые фиксированные reserved USB допустимы и совпадают с документированными значениями сброса.

## 2. Полная побитовая декодировка

Адреса представлены смещением относительно базы SLCR `0xF8000000`. Значения полей — десятичные; значения регистров и масок — шестнадцатеричные.

| Offset | UG585 register details | Дамп | Все именованные и особые поля | Маска остальных reserved → результат | Интерпретация |
|---|---|---|---|---|---|
| 0x100 | [ARM_PLL_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-ARM_PLL_CTRL-Details) | `0x00028000` | `PLL_FDIV[18:12]=40`; `PLL_BYPASS_FORCE[4]=0`; `PLL_BYPASS_QUAL[3]=0`; `PLL_PWRDWN[1]=0`; `PLL_RESET[0]=0` | `0xFFF80FE4` → 0 | PLL ×40; bypass выключен, PLL питается и выведена из reset. |
| 0x104 | [DDR_PLL_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-DDR_PLL_CTRL-Details) | `0x00020000` | `PLL_FDIV[18:12]=32`; `PLL_BYPASS_FORCE[4]=0`; `PLL_BYPASS_QUAL[3]=0`; `PLL_PWRDWN[1]=0`; `PLL_RESET[0]=0` | `0xFFF80FE4` → 0 | PLL ×32; bypass выключен, PLL питается и выведена из reset. |
| 0x108 | [IO_PLL_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-IO_PLL_CTRL-Details) | `0x0001E000` | `PLL_FDIV[18:12]=30`; `PLL_BYPASS_FORCE[4]=0`; `PLL_BYPASS_QUAL[3]=0`; `PLL_PWRDWN[1]=0`; `PLL_RESET[0]=0` | `0xFFF80FE4` → 0 | PLL ×30; bypass выключен, PLL питается и выведена из reset. |
| 0x10C | [PLL_STATUS](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-PLL_STATUS-Details) | `0x0000003F` | `IO_PLL_STABLE[5]=1`; `DDR_PLL_STABLE[4]=1`; `ARM_PLL_STABLE[3]=1`; `IO_PLL_LOCK[2]=1`; `DDR_PLL_LOCK[1]=1`; `ARM_PLL_LOCK[0]=1` | `0xFFFFFFC0` → 0 | Все PLL захвачены и стабильны. |
| 0x110 | [ARM_PLL_CFG](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-ARM_PLL_CFG-Details) | `0x000FA220` | `LOCK_CNT[21:12]=250`; `PLL_CP[11:8]=2`; `PLL_RES[7:4]=2` | `0xFFC0000F` → 0 | Соответствует строке таблицы PLL для указанного FDIV. |
| 0x114 | [DDR_PLL_CFG](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-DDR_PLL_CFG-Details) | `0x0012C220` | `LOCK_CNT[21:12]=300`; `PLL_CP[11:8]=2`; `PLL_RES[7:4]=2` | `0xFFC0000F` → 0 | Соответствует строке таблицы PLL для указанного FDIV. |
| 0x118 | [IO_PLL_CFG](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-IO_PLL_CFG-Details) | `0x001452C0` | `LOCK_CNT[21:12]=325`; `PLL_CP[11:8]=2`; `PLL_RES[7:4]=12` | `0xFFC0000F` → 0 | Соответствует строке таблицы PLL для указанного FDIV. |
| 0x11C | — | `0x00000000` | Не описан | — | Не декодировать и не записывать. |
| 0x120 | [ARM_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-ARM_CLK_CTRL-Details) | `0x1F000200` | `CPU_PERI_CLKACT[28]=1`; `CPU_1XCLKACT[27]=1`; `CPU_2XCLKACT[26]=1`; `CPU_3OR2XCLKACT[25]=1`; `CPU_6OR4XCLKACT[24]=1`; `DIVISOR[13:8]=2`; `SRCSEL[5:4]=0` | `0xE0FFC0CF` → 0 | ARM PLL / 2; все пять gates включены. |
| 0x124 | [DDR_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-DDR_CLK_CTRL-Details) | `0x0C200003` | `DDR_2XCLK_DIVISOR[31:26]=3`; `DDR_3XCLK_DIVISOR[25:20]=2`; `DDR_2XCLKACT[1]=1`; `DDR_3XCLKACT[0]=1` | `0x000FFFFC` → 0 | DDR PLL / 3 и / 2; оба включены, делитель 3X чётный. |
| 0x128 | [DCI_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-DCI_CLK_CTRL-Details) | `0x00700F01` | `DIVISOR1[25:20]=7`; `DIVISOR0[13:8]=15`; `CLKACT[0]=1` | `0xFC0FC0FE` → 0 | DDR PLL / 15 / 7; DCI включён. |
| 0x12C | [APER_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-APER_CLK_CTRL-Details) | `0x01208440` | `SMC_CPU_1XCLKACT[24]=1`; `LQSPI_CPU_1XCLKACT[23]=0`; `GPIO_CPU_1XCLKACT[22]=0`; `UART1_CPU_1XCLKACT[21]=1`; `UART0_CPU_1XCLKACT[20]=0`; `I2C1_CPU_1XCLKACT[19]=0`; `I2C0_CPU_1XCLKACT[18]=0`; `CAN1_CPU_1XCLKACT[17]=0`; `CAN0_CPU_1XCLKACT[16]=0`; `SPI1_CPU_1XCLKACT[15]=1`; `SPI0_CPU_1XCLKACT[14]=0`; `SDI1_CPU_1XCLKACT[11]=0`; `SDI0_CPU_1XCLKACT[10]=1`; `GEM1_CPU_1XCLKACT[7]=0`; `GEM0_CPU_1XCLKACT[6]=1`; `USB1_CPU_1XCLKACT[3]=0`; `USB0_CPU_1XCLKACT[2]=0`; `DMA_CPU_2XCLKACT[0]=0` | `0xFE003332` → 0 | AMBA включён у SMC, UART1, SPI1, SDIO0, GEM0; остальные отключены. |
| 0x130 | [USB0_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-USB0_CLK_CTRL-Details) | `0x00101941` | `reserved_fixed[25:20]=1`; `reserved_fixed[13:8]=25`; `SRCSEL[6:4]=4`; `reserved_fixed[0]=1` | `0xFC0FC08E` → 0 | Источник MIO ULPI; три ненулевых reserved-поля совпадают со значениями сброса; AMBA USB0 отключён. |
| 0x134 | [USB1_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-USB1_CLK_CTRL-Details) | `0x00101941` | `reserved_fixed[25:20]=1`; `reserved_fixed[13:8]=25`; `SRCSEL[6:4]=4`; `reserved_fixed[0]=1` | `0xFC0FC08E` → 0 | Источник MIO ULPI; три ненулевых reserved-поля совпадают со значениями сброса; AMBA USB1 отключён. |
| 0x138 | [GEM0_RCLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-GEM0_RCLK_CTRL-Details) | `0x00000011` | `SRCSEL[4]=1`; `CLKACT[0]=1` | `0xFFFFFFEE` → 0 | EMIO RX, gate включён. |
| 0x13C | [GEM1_RCLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-GEM1_RCLK_CTRL-Details) | `0x00000001` | `SRCSEL[4]=0`; `CLKACT[0]=1` | `0xFFFFFFEE` → 0 | MIO RX, gate включён. |
| 0x140 | [GEM0_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-GEM0_CLK_CTRL-Details) | `0x01400241` | `DIVISOR1[25:20]=20`; `DIVISOR[13:8]=2`; `SRCSEL[6:4]=4`; `CLKACT[0]=1` | `0xFC0FC08E` → 0 | Ref/TX выбран из EMIO; делители PLL не задают частоту MII. Gate включён. |
| 0x144 | [GEM1_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-GEM1_CLK_CTRL-Details) | `0x00003C00` | `DIVISOR1[25:20]=0`; `DIVISOR[13:8]=60`; `SRCSEL[6:4]=0`; `CLKACT[0]=0` | `0xFC0FC08E` → 0 | IO PLL выбран, ref gate выключен; активная частота не выводится. |
| 0x148 | [SMC_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-SMC_CLK_CTRL-Details) | `0x00000A01` | `DIVISOR[13:8]=10`; `SRCSEL[5:4]=0`; `CLKACT[0]=1` | `0xFFFFC0CE` → 0 | IO PLL / 10 = 100 MHz, включён. |
| 0x14C | [LQSPI_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-LQSPI_CLK_CTRL-Details) | `0x00002820` | `DIVISOR[13:8]=40`; `SRCSEL[5:4]=2`; `CLKACT[0]=0` | `0xFFFFC0CE` → 0 | ARM PLL / 40 = 33.333 MHz (настройка источника); gate выключен. |
| 0x150 | [SDIO_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-SDIO_CLK_CTRL-Details) | `0x00001401` | `DIVISOR[13:8]=20`; `SRCSEL[5:4]=0`; `CLKACT1[1]=0`; `CLKACT0[0]=1` | `0xFFFFC0CC` → 0 | IO PLL / 20 = 50 MHz; SDIO0 включён, SDIO1 выключен. |
| 0x154 | [UART_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-UART_CLK_CTRL-Details) | `0x00001402` | `DIVISOR[13:8]=20`; `SRCSEL[5:4]=0`; `CLKACT1[1]=1`; `CLKACT0[0]=0` | `0xFFFFC0CC` → 0 | IO PLL / 20 = 50 MHz; UART1 включён, UART0 выключен. |
| 0x158 | [SPI_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-SPI_CLK_CTRL-Details) | `0x00000602` | `DIVISOR[13:8]=6`; `SRCSEL[5:4]=0`; `CLKACT1[1]=1`; `CLKACT0[0]=0` | `0xFFFFC0CC` → 0 | IO PLL / 6 = 166.667 MHz; SPI1 включён, SPI0 выключен. |
| 0x15C | [CAN_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-CAN_CLK_CTRL-Details) | `0x00501900` | `DIVISOR1[25:20]=5`; `DIVISOR0[13:8]=25`; `SRCSEL[5:4]=0`; `CLKACT1[1]=0`; `CLKACT0[0]=0` | `0xFC0FC0CC` → 0 | IO PLL / 25 / 5 = 8 MHz (настройка источника); оба gate выключены. |
| 0x160 | [CAN_MIOCLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-CAN_MIOCLK_CTRL-Details) | `0x00000000` | `CAN1_REF_SEL[22]=0`; `CAN1_MUX[21:16]=0`; `CAN0_REF_SEL[6]=0`; `CAN0_MUX[5:0]=0` | `0xFF80FF80` → 0 | Оба выбирают внутренний источник; MIO mux = 0, не используется. |
| 0x164 | [DBG_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-DBG_CLK_CTRL-Details) | `0x00000F03` | `DIVISOR[13:8]=15`; `SRCSEL[6:4]=0`; `CPU_1XCLKACT[1]=1`; `CLKACT_TRC[0]=1` | `0xFFFFC08C` → 0 | IO PLL / 15 = 66.667 MHz trace, TPIU 33.333 MHz; оба gate включены. |
| 0x168 | [PCAP_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-PCAP_CLK_CTRL-Details) | `0x00000501` | `DIVISOR[13:8]=5`; `SRCSEL[5:4]=0`; `CLKACT[0]=1` | `0xFFFFC0CE` → 0 | IO PLL / 5 = 200 MHz PCAP_2X, PCAP = 100 MHz; gate включён. |
| 0x16C | [TOPSW_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-TOPSW_CLK_CTRL-Details) | `0x00000000` | `CLK_DIS[0]=0` | `0xFFFFFFFE` → 0 | Отключение центрального interconnect clock не разрешено этим полем. |
| 0x170 | [FPGA0_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA0_CLK_CTRL-Details) | `0x00200400` | `DIVISOR1[25:20]=2`; `DIVISOR0[13:8]=4`; `SRCSEL[5:4]=0` | `0xFC0FC0CF` → 0 | IO PLL / 4 / 2 = 125 MHz; состояние определяет THR_CNT. |
| 0x174 | [FPGA0_THR_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA0_THR_CTRL-Details) | `0x00000000` | `reserved_mode3[3]=0`; `reserved_mode2[2]=0`; `CNT_RST[1]=0`; `CPU_START[0]=0` | `0xFFFFFFF0` → 0 | Режим по умолчанию 0; нет команды старта/сброса счётчика. |
| 0x178 | [FPGA0_THR_CNT](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA0_THR_CNT-Details) | `0x00000000` | `reserved_keep[19:16]=0`; `LAST_CNT[15:0]=0` | `0xFFF00000` → 0 | LAST_CNT=0: непрерывное тактирование по примеру UG585. |
| 0x17C | [FPGA0_THR_STA](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA0_THR_STA-Details) | `0x00010000` | `RUNNING[16]=1`; `CURR_VAL[15:0]=0` | `0xFFFE0000` → 0 | RUNNING=1, CURR_VAL=0; не измерение числа импульсов в непрерывном режиме. |
| 0x180 | [FPGA1_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA1_CLK_CTRL-Details) | `0x00500800` | `DIVISOR1[25:20]=5`; `DIVISOR0[13:8]=8`; `SRCSEL[5:4]=0` | `0xFC0FC0CF` → 0 | IO PLL / 8 / 5 = 25 MHz; состояние определяет THR_CNT. |
| 0x184 | [FPGA1_THR_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA1_THR_CTRL-Details) | `0x00000000` | `reserved_mode3[3]=0`; `reserved_mode2[2]=0`; `CNT_RST[1]=0`; `CPU_START[0]=0` | `0xFFFFFFF0` → 0 | Режим по умолчанию 0; нет команды старта/сброса счётчика. |
| 0x188 | [FPGA1_THR_CNT](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA1_THR_CNT-Details) | `0x00000000` | `reserved_keep[19:16]=0`; `LAST_CNT[15:0]=0` | `0xFFF00000` → 0 | LAST_CNT=0: непрерывное тактирование по примеру UG585. |
| 0x18C | [FPGA1_THR_STA](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA1_THR_STA-Details) | `0x00010000` | `RUNNING[16]=1`; `CURR_VAL[15:0]=0` | `0xFFFE0000` → 0 | RUNNING=1, CURR_VAL=0; не измерение числа импульсов в непрерывном режиме. |
| 0x190 | [FPGA2_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA2_CLK_CTRL-Details) | `0x00101800` | `DIVISOR1[25:20]=1`; `DIVISOR0[13:8]=24`; `SRCSEL[5:4]=0` | `0xFC0FC0CF` → 0 | IO PLL / 24 / 1 = 41.667 MHz; состояние определяет THR_CNT. |
| 0x194 | [FPGA2_THR_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA2_THR_CTRL-Details) | `0x00000000` | `reserved_mode3[3]=0`; `reserved_mode2[2]=0`; `CNT_RST[1]=0`; `CPU_START[0]=0` | `0xFFFFFFF0` → 0 | Режим по умолчанию 0; нет команды старта/сброса счётчика. |
| 0x198 | [FPGA2_THR_CNT](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA2_THR_CNT-Details) | `0x00000001` | `reserved_keep[19:16]=0`; `LAST_CNT[15:0]=1` | `0xFFF00000` → 0 | LAST_CNT=1: остановка по примеру UG585. |
| 0x19C | [FPGA2_THR_STA](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA2_THR_STA-Details) | `0x00000000` | `RUNNING[16]=0`; `CURR_VAL[15:0]=0` | `0xFFFE0000` → 0 | RUNNING=0, CURR_VAL=0; согласуется с остановкой через LAST_CNT=1. |
| 0x1A0 | [FPGA3_CLK_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA3_CLK_CTRL-Details) | `0x00101800` | `DIVISOR1[25:20]=1`; `DIVISOR0[13:8]=24`; `SRCSEL[5:4]=0` | `0xFC0FC0CF` → 0 | IO PLL / 24 / 1 = 41.667 MHz; состояние определяет THR_CNT. |
| 0x1A4 | [FPGA3_THR_CTRL](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA3_THR_CTRL-Details) | `0x00000000` | `reserved_mode3[3]=0`; `reserved_mode2[2]=0`; `CNT_RST[1]=0`; `CPU_START[0]=0` | `0xFFFFFFF0` → 0 | Режим по умолчанию 0; нет команды старта/сброса счётчика. |
| 0x1A8 | [FPGA3_THR_CNT](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA3_THR_CNT-Details) | `0x00000001` | `reserved_keep[19:16]=0`; `LAST_CNT[15:0]=1` | `0xFFF00000` → 0 | LAST_CNT=1: остановка по примеру UG585. |
| 0x1AC | [FPGA3_THR_STA](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-FPGA3_THR_STA-Details) | `0x00000000` | `RUNNING[16]=0`; `CURR_VAL[15:0]=0` | `0xFFFE0000` → 0 | RUNNING=0, CURR_VAL=0; согласуется с остановкой через LAST_CNT=1. |
| 0x1B0 | — | `0x00000000` | Не описан | — | Не декодировать и не записывать. |
| 0x1B4 | — | `0x00000000` | Не описан | — | Не декодировать и не записывать. |
| 0x1B8 | — | `0x0000001F` | Не описан | — | Не декодировать и не записывать. |
| 0x1BC | — | `0x00000000` | Не описан | — | Не декодировать и не записывать. |
| 0x1C0 | — | `0x00000001` | Не описан | — | Не декодировать и не записывать. |
| 0x1C4 | [CLK_621_TRUE](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Register-CLK_621_TRUE-Details) | `0x00000001` | `CLK_621_TRUE[0]=1` | `0xFFFFFFFE` → 0 | Режим 6:2:1 (четыре частоты 6:3:2:1). |

Зарезервированные области карты (`0x11C`, `0x1B0`, `0x1B4`, `0x1B8`, `0x1BC`, `0x1C0`) не имеют именованных регистров в указанной версии UG585. Ненулевые слова 0x1B8 и 0x1C0 сохранены как сырые наблюдения, смысл не установлен. Не считать эти области ошибкой PLL и не использовать при программировании.

## 3. Проверка PLL

По [Software-Controlled PLL Update, PLL Frequency Control Settings](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Software-Controlled-PLL-Update) все три комбинации настроечных кодов соответствуют нужным интервалам FDIV.

| PLL | PLL_FDIV | PLL_CP | PLL_RES | LOCK_CNT | Интервал FDIV из UG585 | Результат |
|---|---:|---:|---:|---:|---|---|
| ARM | 40 | 2 | 2 | 250 | 37–40 | PASS |
| DDR | 32 | 2 | 2 | 300 | 31–33 | PASS |
| IO | 30 | 2 | 12 | 325 | 29–30 | PASS |

У всех PLL: FORCE=0, QUAL=0, PWRDWN=0, RESET=0. Это означает рабочий режим без bypass и reset; при QUAL=0 выбор обхода задаётся FORCE, а не strap. PLL_STATUS=0x3F: три LOCK и три STABLE равны 1. STABLE сам по себе допускает bypass, поэтому важна совместная проверка CTRL и LOCK.

## 4. Расчёт частот

Допущение: номинальный PS_CLK = 33⅓ MHz; физическая частота не измерялась. Если опора действительно 33.333 MHz, рассчитанные значения пропорционально отличаются примерно на 10 ppm. Общая формула с двумя делителями: f=PS_CLK × PLL_FDIV / DIV0 / DIV1. Для одноуровневого делителя DIV1 не применяется. При источнике EMIO или MIO частота не определяется из PLL.

| Узел | Источник и делители | Номинально, MHz | Состояние по дампу |
|---|---|---:|---|
| ARM PLL | PS_CLK × 40 | 1333.333 | locked |
| DDR PLL | PS_CLK × 32 | 1066.667 | locked |
| IO PLL | PS_CLK × 30 | 1000 | locked |
| CPU_6OR4X | ARM PLL / 2 | 666.667 | gate=1 |
| CPU_3OR2X | CPU_6OR4X / 2 | 333.333 | gate=1 |
| CPU_2X | CPU_6OR4X / 3 | 222.222 | gate=1 |
| CPU_1X | CPU_6OR4X / 6 | 111.111 | gate=1 |
| DDR_3X | DDR PLL / 2 | 533.333 | gate=1 |
| DDR_2X | DDR PLL / 3 | 355.556 | gate=1 |
| DCI | DDR PLL / 15 / 7 | 10.159 | gate=1 |
| SMC reference | IO PLL / 10 | 100 | gate=1 |
| QSPI reference | ARM PLL / 40 | 33.333 | gate=0 |
| SDIO reference | IO PLL / 20 | 50 | SDIO0=1; SDIO1=0 |
| UART reference | IO PLL / 20 | 50 | UART1=1; UART0=0 |
| SPI reference | IO PLL / 6 | 166.667 | SPI1=1; SPI0=0 |
| CAN reference | IO PLL / 25 / 5 | 8 | CAN0=0; CAN1=0 |
| Debug trace | IO PLL / 15 | 66.667 | gate=1 |
| TPIU | Debug trace / 2 | 33.333 | производная trace |
| PCAP_2X | IO PLL / 5 | 200 | gate=1 |
| PCAP | PCAP_2X / 2 | 100 | производная PCAP_2X |
| FCLK0 | IO PLL / 4 / 2 | 125 | continuous |
| FCLK1 | IO PLL / 8 / 5 | 25 | continuous |
| FCLK2 | IO PLL / 24 / 1 | 41.667 | stopped |
| FCLK3 | IO PLL / 24 / 1 | 41.667 | stopped |
| GEM0 TX/RX | EMIO | Не вычисляется из PLL | gates=1 |
| GEM1 ref | IO PLL, DIVISOR=60, DIVISOR1=0 | Не определяем | gate=0 |
| GEM1 RX | MIO | Не вычисляется из PLL | RX gate=1; AMBA и ref gate=0 |
| USB0/1 ULPI | MIO | Не вычисляется из PLL | AMBA gates=0 |

CLK_621_TRUE=1 выбирает режим 6:2:1, в развёрнутом виде соотношение четырёх CPU-доменов 6:3:2:1. CPU_PERI gate также включён. Не путать опорные частоты контроллеров с их внешними сигналами UART baud, SPI SCLK, NAND/SDIO и т.п. Тактирование AMBA-интерфейсов независимо от reference gates; APER показывает только состояние интерфейсных clocks. GPIO_CPU_1XCLKACT=0 относится к GPIO в **PS**, а не к нашему AXI GPIO в **PL**.

Источники: [Clock Usage](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Clock-Usage), [System-wide Clock Frequency Examples](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/System-wide-Clock-Frequency-Examples).

## 5. PL — уточнённое состояние FCLK

У всех FCLK THR_CTRL=0, включая специальные reserved[3:2]. Для режима ограничения количества импульсов UG585 предписывает отдельную настройку этих битов; это не требуется для обычного stop/start согласно официальному [Example: Stop/Start Clock](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Example-Stop/Start-Clock). При THR_CTRL=0: LAST_CNT=0 соответствует непрерывному выводу, LAST_CNT=1 — остановленному выводу.

| FCLK | CLK_CTRL | THR_CTRL | THR_CNT / LAST_CNT | THR_STA / RUNNING | Вывод |
|---|---|---|---|---|---|
| 0 | 0x00200400 | 0 | 0 | 0x00010000 / 1 | 125 MHz continuous |
| 1 | 0x00500800 | 0 | 0 | 0x00010000 / 1 | 25 MHz continuous |
| 2 | 0x00101800 | 0 | 1 | 0 / 0 | stopped |
| 3 | 0x00101800 | 0 | 1 | 0 / 0 | stopped |

У FCLK2/3 41.667 MHz — рассчитанная частота генератора по PLL и делителям, **не частота непрерывно работающего выхода**. RUNNING=0 по таблице поля сам по себе неоднозначен (остановка или нормальный режим); состояние здесь установлено совместно с THR_CTRL и LAST_CNT, а не из одного бита. CURR_VAL=0 у всех; это не измерение физического числа импульсов в непрерывном режиме.

См. [Clock Throttle](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Clock-Throttle), а также прямые ссылки на поля каждого FPGAx_THR_* в разделе 2.

## 6. Ethernet — важное для нашего bitstream

- GEM0_RCLK_CTRL=0x11: `SRCSEL[4]=1` выбирает EMIO для RX clock, data и control; RX gate открыт.
- GEM0_CLK_CTRL=0x01400241: `SRCSEL[6:4]=4` выбирает EMIO clock для reference/TX; два поля делителей PLL равны 2 и 20. Их произведение **не доказывает 25 MHz на MII**, поскольку выбран внешний путь через PL.
- В MII-режиме PS GEM получает TX clock от PL через eth0_emio_tx_clk; ранее проверенный Linux device tree сообщает phy-mode=mii, линк 100 Mb/s Full Duplex. Это совместимо с отдельной тактовой областью PHY. Точное подключение и физические частоты TX/RX следует проверять по схеме и измерениям; наличие FCLK1=25 MHz само по себе не означает, что он подан на GEM0.
- APER_CLK_CTRL[6]=1: AMBA-интерфейс GEM0 включён; GEM1 AMBA выключен. Не считать наличие RX gate у GEM1 доказательством работающего контроллера.
- Ранее успешные DHCP, ping шлюза и внешних IPv4-адресов с собственным bitstream являются отдельными функциональными тестами; данный снимок регистров не является повтором сетевых испытаний.

Документация: [Ethernet Transmit Clocks](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Ethernet-Transmit-Clocks), [Ethernet Receiver Clocks](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Ethernet-Receiver-Clocks).

## 7. Итог и дальнейшая работа

- PASS: карта и раскладка полей всех 44 документированных регистров в заданном диапазоне; нулевые reserved вне специальных фиксированных полей; комбинации PLL_FDIV/PLL_CFG; статусы захвата.
- PASS (декодировка конфигурации): FCLK0=125 MHz и FCLK1=25 MHz в continuous; FCLK2/3 остановлены; GEM0 RX/TX источник EMIO; PCAP_2X=200 MHz, PCAP=100 MHz.
- NOT DECODED: 6 адресов, не описанных в UG585. 
- NOT MEASURED: реальная частота PS_CLK, точность/джиттер PLL, физические частоты и маршруты FCLK и MII; допустимость частот по speed grade/DS187, параметры DDR и источник/частота внешнего PHY требуют отдельных проверок. Дамп не доказывает наличие конкретной электрической разводки или конфигурации PL, и не является универсальным набором значений для записи в SLCR.

При повторном сборе читать только документированные адреса. Оригинальные фотографии могут быть добавлены отдельно после проверки маркировки. Дальнейшее развитие — read-only Clock Inspector для KonSol EBAZ Loader и аппаратная проверка. Никаких изменений прошивки или регистров в рамках этой сверки.

