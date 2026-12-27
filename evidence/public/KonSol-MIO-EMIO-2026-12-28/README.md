# KonSol v0.6.0 — MIO / EMIO Inspector: аппаратный протокол

**Дата стенда:** 28.12.2026 (МСК; снимки JSON от 27.12.2026 UTC). **BOARD PASS** для чтения, декодирования, сравнения и сохранения данных Inspector на одном физическом EBAZ4205 / XC7Z010. [Видео](https://youtu.be/S4StRxHhmmc) · [Инструкция](../../../tools/konsol-ebaz-loader/MIO_INSPECTOR_RU.md) · [Матрица](../../../docs/VERIFICATION_MATRIX_RU.md).

U-Boot 2015.07; штатная Linux 4.6.0-xilinx из NAND с сохранённой пользовательской PL. Файл `ebaz28_eth125_mii_TEST.bit`, 2 083 878 байт, CRC32 F43B51FE. Сам bitstream и полный личный UART не публикуются.

## Факты и критерии

| Стадия | SLCR | GPIO (banks 2/3) | Сравнение с предыдущей |
|---|---:|---:|---|
| U-Boot initial | 58/58 | 8/8 | База |
| U-Boot after PCAP | 58/58 | 8/8 | 0/66 изменено |
| Linux root, current PL | 58/58 | Не прочитаны: gate OFF | 1/58 общих изменён |

- 190 значений; исходные JSON сохранены побайтно. SHA256 каждого и значения сверены с фактическими строками UART. В каждом снимке 54 MIO декодированы без замечаний; Linux GPIO не подменены нулями.
- В U-Boot все 8 GPIO-регистров EMIO равны нулю. Это состояние PS, не доказательство внешней разводки. При Linux GPIO gate выключен: `APER_CLK_CTRL[22]` 1→0, `GPIO_RST_CTRL[0]` остаётся 0.
- Единственный изменённый общий регистр `0xF800012C APER_CLK_CTRL`: `0x017C844D → 0x01208440`, XOR `0x005C000D` (биты 0, 2, 3, 18, 19, 20, 22). Снимки неатомарны и включают промежуточные операции, это не установление причины изменения внутри драйвера.
- MIO: NAND 0, 2–14 (14); UART1 24/25; I2C0 26/27; UART0 30/31; SDIO0 40–45; SPI1 46–50; GPIO на оставшихся 23 выводах. Это выбранные функции, не функциональные испытания периферии и не подтверждение выведенных контактов.
- TFTP DDR и CRC PASS, PCAP DONE PASS; после PCAP DHCP и ping шлюза в U-Boot PASS; Linux root с текущей PL PASS. При загрузке Linux зафиксированы сообщения MACB о 25 MHz и link 100/Full, DHCP «No lease, forking to background». Последующий IP-тест Linux и AXI GPIO в этом архиве не выполнены. Отдельный неизменённый повторный снимок не сделан.
- 114/114 автоматических тестов на хосте (103 прежних + 11 MIO). Windows GUI/архивирование подтверждены одним сеансом. Inspector не пишет регистры и NAND; отсутствие доступности GPIO в Linux — штатная защитная ветка.

## Воспроизведение проверки без платы

Из корня репозитория:

```sh
python evidence/public/KonSol-MIO-EMIO-2026-12-28/verify_evidence.py
cd tools/konsol-ebaz-loader
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

[manifest.json](manifest.json) содержит исходный SHA256 архива, хеши снимков, время UTC, ожидаемые количества. [uart-register-extract.txt](uart-register-extract.txt) — выборочные строки исходных чтений по трём стадиям (без команд и приглашений, дубли guard сохранены). [uart-operation-extract.txt](uart-operation-extract.txt) — отдельные маркеры операций, не непрерывная стенограмма. [comparison.txt](comparison.txt) — повторно рассчитанные различия.

Следующая контрольная точка: AXI / Address Map Inspector v0.7.0. Физическая маршрутизация PL, измерение напряжений, GPIO при выключенном gate, собственный Linux/DTB и холодная загрузка остаются раздельными задачами.
