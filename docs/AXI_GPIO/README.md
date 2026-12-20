# AXI GPIO — управление периферией EBAZ4205

[Главная](../../README.md) · [Оглавление](../README.md) · [Матрица](../VERIFICATION_MATRIX_RU.md) · [KonSol EBAZ Loader](../../tools/konsol-ebaz-loader/README_RU.md)

Область раздела — GPIO, реализованный **в собственной PL** и доступный процессорам Cortex-A9 через AXI4-Lite. Это не PS GPIO/MIO (для кнопок SW2/SW3 — [EBAZ-23](../EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md)). Наличие контакта на PCB не означает, что он уже подключён к AXI GPIO.

## 1. Набортные устройства

| Устройство | Статус | Лаборатория |
|---|---|---|
| Двухцветный LED6 (красный/зелёный) | **BOARD PASS — U-Boot и Linux** (разные сеансы, совместимые собственные PL) | [LED: первые опыты и Linux devmem](LED/README.md) |
| Набортные кнопки SW2/SW3 | **PASS — PS GPIO**, не AXI GPIO | [PS GPIO MIO20/32](../EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md) |
| FAN J3/J5, PWM/SPEED | PENDING — отдельное проектирование и проверка | [Pinout](../EBAZ-21_BOARD_PINOUT_AND_FACTORY_FPGA_RU.md) |

## 2. Внешние устройства

[Внешние устройства через AXI GPIO](EXTERNAL/README.md) — план подключения внешних LED, кнопок, датчиков и модулей к отдельно проверенным выводам DATA. Не считать текущий LED GPIO универсальным внешним портом.

## 3. Архитектура проверенной реализации

```text
ARM Cortex-A9 (Linux / U-Boot)
    │ MMIO
PS M_AXI_GP0 → AXI interconnect → AXI GPIO (PL)
    │ 0x41200000, 64 KiB address segment
    └── gpio_io_o[1:0] → LED6 W13/W14, active low
```

Контракт EBAZ-28.3C ETH125: FCLK0 — проектная частота 125 MHz (не инструментальное измерение), одно 2-битное выходное GPIO, All Outputs, начальное DATA=3, без прерываний. Ethernet GEM0/EMIO/MII работает одновременно с GPIO.

20.12.2026 штатная Linux 4.6.0-xilinx запущена вручную без повторной загрузки заводского BIT в U-Boot; в Linux подтверждены Ethernet и доступ к AXI GPIO через devmem, оператор подтвердил работу LED. [Аппаратный протокол](../../evidence/public/EBAZ-28.3C_ETH125_LINUX_AXI_GPIO_2026-12-20.md).

Не использовать этот адрес со случайной конфигурацией FPGA: обращение к отсутствующему AXI slave или остановленному тактированию может повесить систему. Проверки относятся к одному экземпляру и точным bitstream. Драйвер GPIO, Device Tree, управление через sysfs/LED class, независимая загрузка и внешние устройства остаются следующими этапами.
