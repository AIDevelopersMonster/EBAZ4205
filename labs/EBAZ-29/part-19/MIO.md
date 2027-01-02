# EBAZ-29.19 · Карта 54 MIO платы EBAZ4205

[Итоги](README.md) · [EMIO](EMIO.md) · [Дорожная карта](../../../ROADMAP.md) · [Сверка площадок № 2](https://github.com/AIDevelopersMonster/EBAZ4205/issues/2) · [Исходная карта PS](../../../docs/EBAZ-23_PS_MIO_EMIO_AVAILABLE_PINS_RU.md)

В резерве **13 линий**. Это кандидаты для исследования на данной ревизии. Их электрическая доступность пока не подтверждена. DT v1.3-test GPIO и проект ETH125 оставляем без изменений.

| MIO | Выбор функции при снимке | Что проверяем |
|---|---|---|
| 26–27 | I²C0 | Пустое место X3 и последовательные разрывы до него |
| 28–29, 38–39 | GPIO | Площадки STRAPPING и подтяжки |
| 30–31 | UART0 | Возможность подключения второго UART |
| 46–50 | SPI1 | Разночтение обозначений на MIO46 и цепь между MIO49 и MIO50 |

Консоль ttyPS0 использует UART1 на MIO24–25. В резерв не включены загрузочная NAND, SDIO0, датчик карты и кнопки. Название STRAPPING взято из справочника mwalle. Его недостаточно, чтобы определить назначение цепи при загрузке.

## Снимок Linux от 02.01.2027 04:56 UTC

KonSol v1.9.1, файл `mio-01-linux-root.json`. Адрес MIO_PIN_n равен `0xF8000700 + 4 × n`. Значения приведены в HEX без старших нулей. Функция отражает настройку мультиплексора. Подключение устройства и работа драйвера проверяются отдельно. NC у компонента означает предполагаемое отсутствие монтажа по схеме. На конкретной плате возможны отличия.

| MIO | Шар | HEX | Функция | Цепь по схеме | Решение |
|---:|---|---|---|---|---|
| 0 | E6 | 1610 | NAND Flash Chip Select, OUT | U12 NAND_CE# | — |
| 1 | A7 | 1601 | GPIO 1 (bank 0), I/O | NC без показанной площадки | — |
| 2 | B8 | 0610 | NAND Flash ALEn, OUT | U12 NAND_ALE | — |
| 3 | D6 | 0610 | NAND WE_B, OUT | U12 NAND_WE# | — |
| 4 | B7 | 0610 | NAND Flash IO Bit 2, I/O | U12 NAND_IO2 | — |
| 5 | A6 | 0610 | NAND Flash IO Bit 0, I/O | U12 NAND_IO0 | — |
| 6 | A5 | 0610 | NAND Flash IO Bit 1, I/O | U12 NAND_IO1 | — |
| 7 | D8 | 0610 | NAND Flash CLE_B, OUT | U12 NAND_CLE | — |
| 8 | D5 | 0610 | NAND Flash RD_B, OUT | U12 NAND_RD# | — |
| 9 | B5 | 1610 | NAND Flash IO Bit 4, I/O | U12 NAND_IO4 | — |
| 10 | E9 | 1610 | NAND Flash IO Bit 5, I/O | U12 NAND_IO5 | — |
| 11 | C6 | 1610 | NAND Flash IO Bit 6, I/O | U12 NAND_IO6 | — |
| 12 | D9 | 1610 | NAND Flash IO Bit 7, I/O | U12 NAND_IO7 | — |
| 13 | E8 | 1610 | NAND Flash IO Bit 3, I/O | U12 NAND_IO3 | — |
| 14 | C5 | 1611 | NAND Flash Busy, IN | U12 NAND_RY_BY# | — |
| 15 | C8 | 1601 | GPIO 15 (bank 0), I/O | NC без показанной площадки | — |
| 16 | A19 | 1601 | GPIO 16 (bank 0), I/O | R2608 NC → PL N16 | — |
| 17 | E14 | 1601 | GPIO 17 (bank 0), I/O | NC без показанной площадки | — |
| 18 | B18 | 1601 | GPIO 18 (bank 0), I/O | R2609 NC → PL L14 | — |
| 19 | D10 | 1601 | GPIO 19 (bank 0), I/O | NC без показанной площадки | — |
| 20 | A17 | 1601 | GPIO 20 (bank 0), I/O | R2646 → S2 | — |
| 21 | F14 | 1601 | GPIO 21 (bank 0), I/O | NC без показанной площадки | — |
| 22 | B17 | 1601 | GPIO 22 (bank 0), I/O | NC без показанной площадки | — |
| 23 | D11 | 1601 | GPIO 23 (bank 0), I/O | NC без показанной площадки | — |
| 24 | A16 | 06E0 | UART 1 TxD, OUT | R2436 → J7.2 | — |
| 25 | F15 | 06E1 | UART 1 RxD, IN | R2437 → J7.3 | — |
| 26 | A15 | 0640 | I2C 0 Serial Clock, I/O | R2438 → R120 → X3.6 (NC) | **резерв** |
| 27 | D13 | 0640 | I2C 0 Serial Data, I/O | R2439 → R122 → X3.5 (NC) | **резерв** |
| 28 | C16 | 1601 | GPIO 28 (bank 0), I/O | R2441 NC | **резерв** |
| 29 | C13 | 1601 | GPIO 29 (bank 0), I/O | R2442 NC | **резерв** |
| 30 | C15 | 06E1 | UART 0 RxD, IN | R2434 NC (уточнить маркировку) | **резерв** |
| 31 | E16 | 06E0 | UART 0 TxD, OUT | R2435 NC | **резерв** |
| 32 | A14 | 1601 | GPIO 32 (bank 1), I/O | R2650 → S3 | — |
| 33 | D15 | 1601 | GPIO 33 (Bank 1), I/O | NC без показанной площадки | — |
| 34 | A12 | 1601 | GPIO 34 (bank 1), I/O | R167 → U7.9 CD | — |
| 35 | F12 | 1601 | GPIO 35 (bank 1), I/O | R2539 20 кОм → VCC | — |
| 36 | A11 | 1601 | GPIO 36 (bank 1), I/O | NC без показанной площадки | — |
| 37 | A10 | 1601 | GPIO 37 (bank 1), I/O | NC без показанной площадки | — |
| 38 | E13 | 1601 | GPIO 38 (bank 1), I/O | R2443 NC | **резерв** |
| 39 | C18 | 1601 | GPIO 39 (bank 1), I/O | R2444 NC | **резерв** |
| 40 | D14 | 0680 | SDIO 0 Clock, I/O | U7.5 | — |
| 41 | C17 | 0680 | SDIO 0 Command, I/O | U7.3 | — |
| 42 | E12 | 0680 | SDIO 0 IO Bit 0, I/O | U7.7 | — |
| 43 | A9 | 0680 | SDIO 0 IO Bit 1, I/O | U7.8 | — |
| 44 | F13 | 0680 | SDIO 0 IO Bit 2, I/O | U7.1 | — |
| 45 | B15 | 0680 | SDIO 0 IO Bit 3, I/O | U7.2 | — |
| 46 | D16 | 16A0 | SPI 1 MOSI, I/O | R2445B / R9998 NC (уточнить маркировку) | **резерв** |
| 47 | B14 | 16A0 | SPI 1 MISO, I/O | R2446 NC | **резерв** |
| 48 | B12 | 06A0 | SPI 1 Serial Clock, I/O | R2447 NC | **резерв** |
| 49 | C12 | 06A0 | SPI 1 Select 0, I/O | к R2445 NC со стороны C12 → R2543 → B13 | **резерв** |
| 50 | B13 | 16A0 | SPI 1 Slave Select 1, OUT | R2543 NC со стороны B13 → R2445 → C12 | **резерв** |
| 51 | B9 | 1601 | GPIO 51 (bank 1), I/O | NC без показанной площадки | — |
| 52 | C10 | 1601 | GPIO 52 (bank 1), I/O | NC без показанной площадки | — |
| 53 | C11 | 1601 | GPIO 53 (bank 1), I/O | NC без показанной площадки | — |

## Как повторить

В Linux с правами root прочитать только регистры MIO. Для сравнения с U-Boot можно открыть [архив снимков](../../../evidence/public/KonSol-MIO-EMIO-2026-12-28).

```sh
n=0
while [ "$n" -lt 54 ]; do
    a=$((0xF8000700 + 4*n))
    printf 'MIO%02d 0x%08X ' "$n" "$a"
    /sbin/devmem "$a" 32 || break
    n=$((n+1))
done
```

## Источники

[PDF платы](https://github.com/xjtuecho/EBAZ4205/blob/master/HW/ebaz4205/EBAZ4205-SCH.pdf) · [KiCad IO](https://github.com/xjtuecho/EBAZ4205/blob/master/HW/ebaz4205/kicad/IO.kicad_sch) · [KiCad X3](https://github.com/xjtuecho/EBAZ4205/blob/master/HW/ebaz4205/kicad/Phy-Sun.kicad_sch) · [Распиновка mwalle](https://gist.github.com/mwalle/d8291e241075d82d1d420afa9302bd91)
