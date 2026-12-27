# KonSol v0.4.0 — аппаратная проверка Clock Inspector, 27.12.2026

## Метод и результат

Пользователь на стенде EBAZ4205 (Zynq-7010, COM4, Windows) подтвердил работу GUI, 44/44 регистра непосредственно в U-Boot 2015.07 и Linux root, сравнение. Получены три оригинальных JSON, без реконструкции. Номинальная опора 33⅓ МГц, частоты не измерены. Снимки последовательные, не атомарные.

| Файл | Источник | UTC | SHA256 |
|---|---|---|---|
| [uboot-before.json](uboot-before.json) | Live U-Boot | 2026-12-27T01:37:40+00:00 | `6b40589ea3dc69b7421ac63f22c44139275b6c55a70eb27f2467a4157f418760` |
| [uboot-after-pcap.json](uboot-after-pcap.json) | Live U-Boot | 2026-12-27T01:46:33+00:00 | `c71cf6f9eb8626a09aa21c0e15537e85a1d2143c10bf8f2bde15f0173147e145` |
| [linux-after-boot.json](linux-after-boot.json) | Live Linux root | 2026-12-27T01:50:25+00:00 | `2820fd0d0462bea6a36408f7b89add0dc9a7595c184e82c3bb176f64c19c04d5` |

## U-Boot: первый → после PCAP

Изменение возникло в интервале передачи образа и программирования PL. Без отдельного снимка непосредственно после DDR/TFTP нельзя приписать изменение только PCAP.

```text
Изменено 1/44; совпадает 43/44.
0xF8000140 GEM0_CLK_CTRL: 0x00100141 → 0x01400241; XOR 0x01500300
  DIVISOR1[25:20]: 1 → 20
  DIVISOR[13:8]: 1 → 2
Расчётные частоты / источники / состояния:
Совпадают.
```

## U-Boot после PCAP → Linux

```text
Изменено 12/44; совпадает 32/44.
0xF8000100 ARM_PLL_CTRL: 0x00028008 → 0x00028000; XOR 0x00000008
  PLL_BYPASS_QUAL[3]: 1 → 0
0xF8000104 DDR_PLL_CTRL: 0x00020008 → 0x00020000; XOR 0x00000008
  PLL_BYPASS_QUAL[3]: 1 → 0
0xF8000108 IO_PLL_CTRL: 0x0001E008 → 0x0001E000; XOR 0x00000008
  PLL_BYPASS_QUAL[3]: 1 → 0
0xF800012C APER_CLK_CTRL: 0x017C844D → 0x01208440; XOR 0x005C000D
  GPIO_CPU_1XCLKACT[22]: 1 → 0
  UART0_CPU_1XCLKACT[20]: 1 → 0
  I2C1_CPU_1XCLKACT[19]: 1 → 0
  I2C0_CPU_1XCLKACT[18]: 1 → 0
  USB1_CPU_1XCLKACT[3]: 1 → 0
  USB0_CPU_1XCLKACT[2]: 1 → 0
  DMA_CPU_2XCLKACT[0]: 1 → 0
0xF8000144 GEM1_CLK_CTRL: 0x00003C01 → 0x00003C00; XOR 0x00000001
  CLKACT[0]: 1 → 0
0xF800014C LQSPI_CLK_CTRL: 0x00002821 → 0x00002820; XOR 0x00000001
  CLKACT[0]: 1 → 0
0xF8000154 UART_CLK_CTRL: 0x00001403 → 0x00001402; XOR 0x00000001
  CLKACT0[0]: 1 → 0
0xF800015C CAN_CLK_CTRL: 0x00501903 → 0x00501900; XOR 0x00000003
  CLKACT1[1]: 1 → 0
  CLKACT0[0]: 1 → 0
0xF8000198 FPGA2_THR_CNT: 0x00000000 → 0x00000001; XOR 0x00000001
  LAST_CNT[15:0]: 0 → 1
0xF800019C FPGA2_THR_STA: 0x00010000 → 0x00000000; XOR 0x00010000
  RUNNING[16]: 1 → 0
0xF80001A8 FPGA3_THR_CNT: 0x00000000 → 0x00000001; XOR 0x00000001
  LAST_CNT[15:0]: 0 → 1
0xF80001AC FPGA3_THR_STA: 0x00010000 → 0x00000000; XOR 0x00010000
  RUNNING[16]: 1 → 0
Расчётные частоты / источники / состояния:
ARM PLL: — / UNKNOWN / Bypass depends on boot strap → 1333.333 MHz / LOCKED / PS_CLK × 40
DDR PLL: — / UNKNOWN / Bypass depends on boot strap → 1066.667 MHz / LOCKED / PS_CLK × 32
IO PLL: — / UNKNOWN / Bypass depends on boot strap → 1000.000 MHz / LOCKED / PS_CLK × 30
CPU_6OR4X: — / UNKNOWN / ARM / 2 / 1 → 666.667 MHz / ON / ARM / 2 / 1
CPU_3OR2X: — / UNKNOWN / ARM / 2 / 2 → 333.333 MHz / ON / ARM / 2 / 2
CPU_2X: — / UNKNOWN / ARM / 2 / 3 → 222.222 MHz / ON / ARM / 2 / 3
CPU_1X: — / UNKNOWN / ARM / 2 / 6 → 111.111 MHz / ON / ARM / 2 / 6
DDR_3X: — / UNKNOWN / DDR / 2 → 533.333 MHz / ON / DDR / 2
DDR_2X: — / UNKNOWN / DDR / 3 → 355.556 MHz / ON / DDR / 3
DCI: — / UNKNOWN / DDR / 15 / 7 → 10.159 MHz / ON / DDR / 15 / 7
SMC ref: — / UNKNOWN / IO / 10 → 100.000 MHz / ON / IO / 10
QSPI ref: — / UNKNOWN / ARM / 40 → 33.333 MHz / OFF / ARM / 40
SDIO0 ref: — / UNKNOWN / IO / 20 → 50.000 MHz / ON / IO / 20
SDIO1 ref: — / OFF / IO / 20 → 50.000 MHz / OFF / IO / 20
UART0 ref: — / UNKNOWN / IO / 20 → 50.000 MHz / OFF / IO / 20
UART1 ref: — / UNKNOWN / IO / 20 → 50.000 MHz / ON / IO / 20
SPI0 ref: — / OFF / IO / 6 → 166.667 MHz / OFF / IO / 6
SPI1 ref: — / UNKNOWN / IO / 6 → 166.667 MHz / ON / IO / 6
CAN0 ref: — / UNKNOWN / IO / 25 / 5 → 8.000 MHz / OFF / IO / 25 / 5
CAN1 ref: — / UNKNOWN / IO / 25 / 5 → 8.000 MHz / OFF / IO / 25 / 5
GEM1 TX/ref: — / UNKNOWN / IO / 60 / 0 → — / OFF / IO / 60 / 0
Debug trace: — / UNKNOWN / IO / 15 → 66.667 MHz / ON / IO / 15
TPIU: — / UNKNOWN / IO / 15 / 2 → 33.333 MHz / ON / IO / 15 / 2
PCAP_2X: — / UNKNOWN / IO / 5 → 200.000 MHz / ON / IO / 5
PCAP: — / UNKNOWN / IO / 5 / 2 → 100.000 MHz / ON / IO / 5 / 2
FCLK0: — / UNKNOWN / IO / 4 / 2 → 125.000 MHz / CONTINUOUS / IO / 4 / 2
FCLK1: — / UNKNOWN / IO / 8 / 5 → 25.000 MHz / CONTINUOUS / IO / 8 / 5
FCLK2: — / UNKNOWN / IO / 24 / 1 → 41.667 MHz / STOPPED / IO / 24 / 1
FCLK3: — / UNKNOWN / IO / 24 / 1 → 41.667 MHz / STOPPED / IO / 24 / 1
APER GPIO: — / ON / AMBA gate → — / OFF / AMBA gate
APER UART0: — / ON / AMBA gate → — / OFF / AMBA gate
APER I2C1: — / ON / AMBA gate → — / OFF / AMBA gate
APER I2C0: — / ON / AMBA gate → — / OFF / AMBA gate
APER USB1: — / ON / AMBA gate → — / OFF / AMBA gate
APER USB0: — / ON / AMBA gate → — / OFF / AMBA gate
APER DMA: — / ON / AMBA gate → — / OFF / AMBA gate
```

## Ограничения

Чтение и сравнение v0.4.0 — PASS. Проверка работоспособности GPIO/Ethernet в рамках именно этого прогона не приложена; её нельзя считать подтверждённой этим дампом. Будущий повтор v0.4.1 включает отдельный снимок после DDR до PCAP. UNKNOWN в U-Boot из-за PLL_BYPASS_QUAL означает неопределённость источника, не доказательство неисправности.
