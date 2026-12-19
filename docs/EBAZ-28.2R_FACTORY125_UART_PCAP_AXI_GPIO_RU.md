# EBAZ-28.2R — FACTORY_125: временная загрузка PL и контроль AXI GPIO

**19.12.2026 — ROUTE / STA / BITSTREAM / PCAP / AXI GPIO FUNCTIONAL PASS.** Один опытный экземпляр, работающий штатный PS/U-Boot; функциональные наблюдения оператора. Это не готовый BSP, не независимая от NAND загрузка, не сертификация всех ревизий.

[Главная](../README.md) · [Фактические выдержки](../evidence/public/EBAZ-28.2R_FACTORY125_2026-12-19.md) · [Матрица](VERIFICATION_MATRIX_RU.md) · [Предыдущий опыт EBAZ-28.2H](EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md)

## 1. Что изменилось

В EBAZ-28.2H отдельный BIT с проектными 50/25 MHz прошёл функциональный опыт, но его STA не соответствовала расчётным штатным частотам PS. FACTORY_125 — новый независимый кандидат с согласованными периодами 8/24 ns. Штатные PLL, делители SLCR, DDR/MIO, NAND и постоянный bootchain не перепрограммировались. Старый BIT и его временной статус не изменяются задним числом.

| Результат | FACTORY_125 |
|---|---:|
| Проектные FCLK0 / FCLK3 | 125 / 41.667 MHz |
| WNS / TNS | +1.335 / 0.000 ns |
| WHS / THS | +0.050 / 0.000 ns |
| WPWS / TPWS | +3.020 / 0.000 ns |
| Setup / hold / pulse-width failing endpoints | 0 / 0 / 0 |
| Routable nets | 1043/1043 routed, 0 errors |
| LUT / FF / slices | 426 / 543 / 185 |
| DRC | 0 |
| Methodology | 2 TIMING-18: только асинхронные LED outputs |
| Unconstrained internal endpoints | 0 |
| Vivado exit | 0 |

FCLK3 присутствует в отчёте clocks, но не используется в данном AXI-тракте. OOC GPIO был синтезирован с 10 ns, top-level — 8 ns: финальная STA при 8 ns прошла без изменения constraints/waivers; это не гарантия для иной реализации. Два LED output-delay warning сохранены. Hold margin 50 ps положителен, но не заменяет длительных аппаратных испытаний.

## 2. Точный артефакт

| Параметр | Значение |
|---|---|
| Vivado | 2025.2.1 |
| Target | xc7z010clg400-1 |
| BIT | ebaz28_factory125_gpio_OFFLINE_ONLY.bit |
| Локальный путь | C:\E28\BT125_20261219_102150_036\reports\ebaz28_factory125_gpio_OFFLINE_ONLY.bit |
| SHA-256 | `6CE0E275079967B5DADFB3347B4030690313A7098278B24687A085C02AAC9033` |
| CRC32 всего файла | C17D3A1C |
| Размер / payload | 2083878 / 2083740 B (весь BIT 0x1FCC26) |
| Заголовок | 7z010clg400; 2026/12/19 10:22:49; SW_CRC=0ba2da65 |

Артефакт и архивы были проверены по содержимому; хеш DCP проверялся локальным launcher и приведён в manifest, самого DCP у проверяющего не было. BIT остаётся приватным; не коммитить binary или vendor XDC. [Офлайн-процедура](../hardware/ebaz28-axi-gpio/README_FACTORY125_BITSTREAM_OFFLINE.md) воспроизводит только генерацию из точного routed DCP. Для повторения данного аппаратного опыта повторная сборка не нужна.

## 3. Штатные clocks

До PCAP: IO_PLL_CTRL=0x0001E008, PLL_STATUS=0x3F, BOOT_MODE=0x4, FCLK0_CTRL=0x00200400, FCLK3_CTRL=0x00101800, throttle controls=0, FPGA reset=0, level shifters=0xF. После PCAP зарегистрированные PLL, FCLK CTRL, reset и shifters совпали.

При reference DT 33333300 Hz, FDIV30 и делителях 4×2 / 24×1 получаем IO PLL 999999000 Hz, FCLK0 124999875 Hz, FCLK3 41666625 Hz. Это расчёт по настройкам и ранее считанному DT, не частотомер. Новый BIT прошёл STA для 125 MHz (8 ns). FCLK3 не обеспечивает 25 MHz PHY и пока не подключён к Ethernet.

## 4. Аппаратный опыт

Применён тот же маршрут, что в [EBAZ-28.2H](EBAZ-28.2H_UART_DDR_PCAP_AXI_GPIO_RU.md): PS UART 115200, Tera Term Kermit, DDR 0x00100000, остановленный U-Boot. Перед повтором подтвердить ревизию/IO bank/охлаждение, отсутствие активных несовместимых PL-драйверов, свежий сеанс и recovery; не делать повторный PCAP в одном сеансе. Использовать только точный проверенный файл. Сначала проверить PS/DDR/PL device, затем размер и CRC; при различиях STOP.

```text
loadb 0x00100000 115200
# отправить точный BIT в Tera Term через Kermit; дождаться приглашения
printenv filesize
crc32 0x00100000 0x1fcc26
```

Приёмка: filesize=1fcc26, CRC32=c17d3a1c. После отдельного аппаратного допуска выполнить однократно:

```text
fpga loadb 0 0x00100000 0x1fcc26
echo $?
md.l 0xf800700c 1
```

Факт: exit=0, DEVCFG.INT_STS 0x50021004 (PCFG_DONE bit2=1). Проверить PS clocks/reset/shifters повторно; если совпадают, только после успешной загрузки этой PL прочитать `md.l 0x41200000 2` (факт DATA=3, TRI=FFFFFFFF).

| U-Boot DATA write | LED по проектному контракту active-low |
|---|---|
| `mw.l 0x41200000 2 1` | Красный |
| `mw.l 0x41200000 1 1` | Зелёный |
| `mw.l 0x41200000 0 1` | Оба включены |
| `mw.l 0x41200000 3 1` | Оба выключены |

Оператор подтвердил все состояния. Единичное сообщение Unknown command на повторной команде отражено в [протоколе](../evidence/public/EBAZ-28.2R_FACTORY125_2026-12-19.md); последующий повтор прошёл. Изменение TRI не требовалось. Не проверять произвольное AXI окно, не запускать старую Linux поверх несовместимой PL, не выполнять NAND writes/saveenv. Для возврата — холодный запуск штатной цепочки; свежий результат возврата ещё требуется.

## 5. Следующий рубеж: EBAZ-28.3 — Ethernet собственной PL

Сохранить FACTORY_125 GPIO как неизменную контрольную точку. Вернуть штатную PL холодным стартом и собрать read-only Linux/GEM0/PHY baseline (UART, link, интерфейс, драйвер, DT). Затем на копии FACTORY_125 восстановить GEM0 EMIO MII/MDIO и электрически корректный источник 25 MHz PHY. FCLK3 здесь 41.667 MHz, поэтому прямое подключение его к PHY 25 MHz недопустимо; источник и монтаж Y3/R1485 необходимо подтвердить. Сначала проектирование/STA/DRC, затем изолированный опыт U-Boot или отдельный безопасный Linux/DTB, carrier/ping/SSH; BRAM/UARTLite остаются последующими задачами.

См. [EBAZ-25](EBAZ-25_COMPATIBLE_PL_RECONSTRUCTION_RU.md). Ни Ethernet собственной PL, ни новая Linux, ни NAND-independent cold boot в данном испытании ещё не доказаны.
