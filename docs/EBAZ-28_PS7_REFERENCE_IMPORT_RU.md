# EBAZ-28.2 — импорт опорных настроек PS7 (2026-12-12)

Продолжение EBAZ-25/28, не новая программа. Восстановление исходников EBAZ-19/28 подтверждено: все 26 файлов коммита 8fbd6b853ec6c209874128f28f9cfab03625028c совпали с резервным комплектом. Три приватных архива на Google Диске сверены с SHA256SUMS.txt; исходный полный mtd6 до очистки пока не найден. Приватные данные и ссылки на них не публикуются.

## Цель текущего шага

Восстановить воспроизводимый **кандидат**, а не объявить доверенный PS7 baseline без сверки с реально работающей платой. Используется [KeitetsuWorks/EBAZ4205](https://github.com/KeitetsuWorks/EBAZ4205/tree/e72fd06a69686596ef210c8cc1d8a0ea071180e1), Vivado 2021.2, MIT License (Copyright (c) 2021 Keitetsu). Скрипт скачивает неизменяемый revision и LICENSE, проверяет Git blob SHA обоих файлов. Из исходного Tcl извлекаются только 370 уникальных CONFIG.PCW_* пар; сторонний Tcl не исполняется.

Кандидат: DDR3 16 bit / 2048 Mbit / верхний адрес 0x0FFFFFFF; UART1 MIO 24–25 (аппаратный UART, не номер ttyPS); NAND MIO, SDIO0 MIO 40–45, GEM0 EMIO, FCLK0 50 MHz. **M_AXI_GP0 выключен в исходном проекте**, поэтому не запускать существующий build_existing_ps7.tcl на этой стадии. Включение GP0 будет отдельным контролируемым изменением после сверки.

## Запуск

На Windows с Vivado из корня репозитория запустить:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\hardware\ebaz28-axi-gpio\Start-PS7-Reference.ps1 -VivadoPath 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat'
```

Каталог создаётся вне публичного репозитория. Результаты: reference-vivado.log, ps7_reference_requested.tcllist, ps7_reference_actual.tcllist, ps7_reference_differences.tcllist, отдельные .xpr/.bd, оригинал и лицензия. Строковые различия могут включать нормализацию значений в новой версии Vivado; их следует изучить. Проект не является полным BD: не подключены остальные интерфейсы, не выполняется validate_bd_design, synth, route, bitstream или аппаратная загрузка. Ошибка импорта останавливает сценарий. Никаких записей NAND или горячего PCAP.

Проверено до публикации: извлечение и уникальность 370 пар из закреплённого upstream Tcl отдельным анализатором; Tcl parse_only на синтетической 370-парной структуре с многострочным значением. PowerShell и Vivado 2025.2.1 в инструментальной среде отсутствуют; реальный импорт и hardware equivalence PENDING. Следующий рубеж: фактический Vivado log и аудит DDR/MIO/clock до включения GP0 и интеграции AXI GPIO.
