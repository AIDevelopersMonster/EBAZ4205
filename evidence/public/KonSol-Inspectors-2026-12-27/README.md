# KonSol Clock & Reset Inspectors — аппаратный протокол 27.12.2026

Стенд: EBAZ4205, XC7Z010-CLG400; U-Boot 2015.07, Linux 4.6.0-xilinx из NAND, собственная PL `ebaz28_eth125_mii_TEST.bit` (2 083 878 B, CRC32 F43B51FE, SHA256 в manifest). Заводские NAND/bitstream и полный приватный UART не публикуются. Снимки JSON сохранены побайтно из предоставленных архивов, проверены SHA-256. UART extracts — выборочные строки фактического журнала, не непрерывная стенограмма. Время в JSON — UTC.

## Результат

- v0.4.1 Clock Inspector: 4×44 значения; U-Boot initial → TFTP DDR (1/44), DDR → PCAP (0/44), PCAP → Linux (12/44).
- GEM0_CLK_CTRL 0xF8000140 изменился при сетевой загрузке 0x00100141 → 0x01400241, EMIO не изменён. Изменение не приписывается PCAP.
- Linux изменил PLL_BYPASS_QUAL, APER gates, отдельные периферийные clock gates и FCLK2/3 throttle. FCLK0/1 — конфигурация для номинальных 125/25 MHz, не измеренные частоты.
- v0.5.0 Reset Inspector: семь снимков по 20 регистров, все 6 последовательных сравнений 0/20. 18 регистров имеют нулевые значения; REBOOT_STATUS=0x00400000 (POR flag), BOOT_MODE=0x4 (NAND strap). Снимки неатомарны; не исключают кратких импульсов сброса. Флаг POR программно изменяем.
- Между снимками 03 и 04 Reset был перезапуск оператором после сбоя/попытки повторного программирования (сообщение оператора; не контролируемый тест причин сброса). Все последующие функциональные тесты успешны.
- Обе версии аппаратно подтвердили TFTP DDR CRC, PCAP DONE, Linux с текущей PL, AXI GPIO чтение и команды записи без ошибок, DHCP, ICMP маршрутизатор и внешний адрес 8.8.8.8 (3/3, 0% потерь). Визуальная LED проверка в этих логах не зафиксирована; ранее подтверждалась отдельной лабораторией. RTC PCF8563 probe error наблюдалась, не входит в критерии PASS.
- v0.5.0: 103/103 offline tests (92 прежних + 11 новых), Windows GUI и архивирование на стенде PASS. Загрузка заводской PL пропущена; запись NAND не выполнялась загрузчиком.

## PCAP: повторная проверка DDR

Перед первым fpga loadb CRC32 F43B51FE. После PCAP при повторной попытке CRC32 B866785D, KonSol остановил повторное программирование. UART: `zynq_align_dma_buffer: Align buffer at 10008a to 100020(swap 1)`. Модель преобразования исходного файла (payload с offset 0x8A, reverse bytes в каждом 32-битном слове, перенос в offset 0x20) даёт **точно B866785D**. Это свидетельство изменения буфера DDR U-Boot, а не ошибки передачи. Для повторного PCAP вновь загрузить исходный bitstream в DDR, затем проверить CRC. Причина отдельного перезапуска не доказана.

## Повторение без платы

Из корня репозитория:

```sh
python evidence/public/KonSol-Inspectors-2026-12-27/verify_evidence.py
# Опционально, при наличии собственного локального исходного BIT:
python evidence/public/KonSol-Inspectors-2026-12-27/verify_evidence.py --bit /path/to/ebaz28_eth125_mii_TEST.bit
cd tools/konsol-ebaz-loader
python -m unittest discover -s tests -q
```

С платой: [Clock Inspector](../../../tools/konsol-ebaz-loader/CLOCK_INSPECTOR_RU.md), [Reset Inspector](../../../tools/konsol-ebaz-loader/RESET_INSPECTOR_RU.md), [KonSol README](../../../tools/konsol-ebaz-loader/README_RU.md). [Видео Reset Inspector v0.5.0](https://youtu.be/QgwNsqObRXw).

## Точка продолжения для человека и ИИ

Сначала прочитать manifest.json, проверить verify_evidence.py, сверить поля с clock_registers.json / reset_registers.json и UG585. Основной код: ebaz_session.py (единственный UART-владелец), ebaz_experiment.py (снимки, журнал и SHA), ebaz_clock.py / ebaz_reset.py (декодирование), ebaz_gui.py (GUI). Не делать вывод о физической частоте или функциональной готовности по одному биту. Следующий этап MIO/EMIO Inspector в режиме только чтения, со сравнением физических сведений о плате и фактического MIO mux; EMIO соединения выводятся из проекта PL, а не только из SLCR. Не менять NAND, reset/mux и clock registers автоматически. Открыты: собственный DTB/Linux, драйвер AXI GPIO, независимый cold boot, отдельная проверка RTC, контролируемое сравнение причин сброса.
