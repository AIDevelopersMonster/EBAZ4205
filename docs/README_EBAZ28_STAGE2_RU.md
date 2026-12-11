# EBAZ-28.2 — сборка минимальной PL с AXI GPIO (дополнение к предыдущему комплекту)

**На 2026-11-09:** Tcl сценарий сборки и проверки подготовлен; на тестовой машине выполнена **только статическая проверка текста/контракта и синтаксическая проверка структуры Tcl**. Нет установленного Vivado в инструментальной среде этого пакета, нет синтеза/DRC/STA/битстрима и нет аппаратного теста EBAZ4205.

## Что уже доказано на заводской плате

- PS UART0: `console=ttyPS0,115200`, NAND JFFS2 root `/dev/mtdblock6`; DDR3 работает.
- `CONFIG_MODULES=y`, **`CONFIG_MODVERSIONS=y`**, `CONFIG_GPIO_ZYNQ=y`, `CONFIG_GPIO_SYSFS=y`; **`CONFIG_GPIO_XILINX` отключён**.
- Для прямого AXI GPIO драйвер `gpio-xilinx` можно будет добавить в будущем при наличии точного vendor kernel build tree + `Module.symvers`; просто собрать из upstream mainline 4.6 недостаточно.
- Контракт AXI GPIO: `0x41200000` **проектный** адрес, 2 бита, DATA `+0x00`, TRI `+0x04`, начальная DATA=3/TRI=0, нет мигания; bit0/W14 red, bit1/W13 green по референсу (действительную PCB и банк I/O проверить отдельно).

## Что добавить к ранее распакованному ZIP

Новые файлы помещаются в `hardware/ebaz28-axi-gpio/` рядом с:

- `add_axi_gpio_to_ps7.tcl` (из ранее проверенного пакета EBAZ28_AXI_GPIO_first_boot.zip)
- `ebaz28_leds_reference.xdc` (из того же пакета)

При применении данного ZIP старые файлы не переписываются. В первом включении **только `bd_only`**, который даже при наличии Vivado не выполняет синтез и не создаёт bitstream.

### На Windows, read-only проверка хоста

```powershell
Expand-Archive -LiteralPath "$HOME\Downloads\EBAZ28_STAGE2_VIVADO_BUILD_GATES.zip" -DestinationPath "$HOME\EBAZ4205" -Force
py "$HOME\EBAZ4205\hardware\ebaz28-axi-gpio\test_stage2_static.py"
& "$HOME\EBAZ4205\hardware\ebaz28-axi-gpio\check_vivado_host.ps1"
```

Если Vivado не обнаружен, это не ошибка EBAZ4205: нужен Windows/Linux PC с Vivado, поддерживающим Zynq-7000 и Xilinx IP Integrator. WSL остаётся host для исследования и тестирования софта.

### Если Vivado найден — входные артефакты должны быть подлинными

Заранее создайте **отдельную тестовую копию** Vivado `.xpr` с реальным, подтверждённым PS7 block design `.bd`, совпадающим с PS DDR3/MIO/UART заводской платы. Скрипт **не генерирует generic PS7 preset** и откажет в работе без PS7/M_AXI_GP0/FCLK_CLK0/reset. Во время первых этапов ничего не грузить в плату.

В PowerShell на Vivado хосте (заменить пути на реальные):

```powershell
$env:EBAZ28_PROJECT_XPR = 'D:\EBAZ28_SAFE_TEST\ebaz28.xpr'
$env:EBAZ28_BD_FILE = 'D:\EBAZ28_SAFE_TEST\ebaz28.srcs\sources_1\bd\design_1\design_1.bd'
$env:EBAZ28_REPORT_DIR = 'D:\EBAZ28_PRIVATE_REPORTS'
$env:EBAZ28_PS_CELL = 'processing_system7_0'
$env:EBAZ28_BUILD_MODE = 'bd_only'
New-Item -ItemType Directory -Force -Path $env:EBAZ28_REPORT_DIR
& 'C:\Xilinx\Vivado\2025.2\bin\vivado.bat' -mode batch -source "$HOME\EBAZ4205\hardware\ebaz28-axi-gpio\build_existing_ps7.tcl"
```

Этот сценарий **меняет только указанный отдельный тестовый Vivado проект на диске**, не работающую FPGA и не оригинальный PS7 baseline. На выходе: 

- `ps7_before.tcllist` / `ps7_after.tcllist` со snapshot всех `CONFIG.*` настроек PS7, сравнение обязательное;
- применён AXI GPIO + interconnect, reset IP, выводы `ebaz28_led_o[0:1]`, XDC, Vivado block design validation;
- HDL wrapper;
- явная метка `EBAZ28_BD_ONLY_COMPLETE`, а не аппаратный PASS.

После просмотра логов, адресов, PS7 конфигурации и банка FPGA I/O на **отдельном тестовом проекте** можно повторить со **свежей** тестовой копией, указав `$env:EBAZ28_BUILD_MODE = 'route'`. Обратите внимание: повторный запуск на уже изменённом проекте остановится при существующих IP; это защита от повторной/неоднозначной вставки. В режиме `route` Vivado вызывает synthesis и implementation **только до `route_design`**, пишет отчёты DRC/STA/route/utilization и приватный `.dcp`. В скрипте **нет `write_bitstream`**.

## Критерии PASS

1. `EBAZ28_STAGE2_STATIC_TEST_PASS` — только исходный Tcl/контракт, **не** реализация.
2. `EBAZ28_BD_ONLY_COMPLETE` — BD/wrapper в Vivado, **не** synth/route.
3. `EBAZ28_ROUTE_COMPLETE_REPORTS_READY` — routing/report gate прошёл предварительную проверку; ручной аудит timing constraints, DDR settings, XDC, bank voltage **обязателен**.
4. `EBAZ28_NEW_PL_BOOT_PASS` — только после создания отдельного холодного тестового образа/DTB, безопасного UART recovery, контроля вентиляторов, и реального железного испытания. Пока **PENDING**.

## Запреты

- Не запускать `ebaz28_gpio_reg.arm --execute` на заводском образе или до подтверждения существования нового AXI GPIO.
- Не перепрограммировать PL через `/dev/xdevcfg` во время работы Linux.
- Не писать NAND `mtd5/mtd6`, U-Boot environment, FSBL.
- Не считать `gpiochip906` / 118 PS GPIO линий регистрацией нового AXI GPIO.
- Не заменять PS7 DDR3/MIO generic-board preset; любой отдельный Vivado PS7 design должен быть сверен с действующим FSBL/U-Boot.
- Если нет безопасного охлаждения вентиляторов без заводского PWM — не загружать тестовую PL.
