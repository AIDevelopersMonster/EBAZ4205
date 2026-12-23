# EBAZ-28.3A — FACTORY_125 + Ethernet MII/MDIO (BD ONLY)

Статус: подготовлен скрипт; реальная проверка Vivado ожидается. Не использовать для программирования платы.

Исходный эталон `C:\E28\FC_20261214_045703_208`; сверить 878 CONFIG properties PS7 с SHA-256 EF2C883B6C1424EDF41DE5CF32FCA93D8CD280E330E2D08A5E773F3D66583F73. Старые FC/SY/RT/BT не изменяются. Новый проект — `C:\E28\ETH125_*`.

- AXI GPIO: 125 MHz, 0x41200000, исходные clock/reset/IP guards.
- GEM0: сохранённый PS7 EMIO; через XLConcat RX[7:4]=0, RX[3:0]=MII; TX[3:0] через XLSlice. RXCLK и TXCLK — входы от PHY (MII 100M 25 MHz; 10M 2.5 MHz). MDIO интерфейс двунаправленный.
- Отдельный логический Clocking Wizard 125→25 MHz; порт eth125_phy_refclk25 не имеет физического назначения. Не подключать к U18 до проверки монтажа Y3/R1485, схемы и напряжения банка. CLK_WIZ реальный output/lock и duty cycle ещё не проверены.
- CRS/COL/RX_ER/TX_ER и прочие ENET0 pins отражаются в отчётах; перед XDC/STA определить, какие реально разведены, и как безопасно обработать отсутствующие сигналы. До этого полный MII/half-duplex не считается реализованным.
- Без PS7 property writes; при любом отличии 878 CONFIG — STOP. Никаких synthesis, XDC для Ethernet, bitgen, NAND writes, board operations.

Основания: AMD UG585, GMII/MII Interface via EMIO и Ethernet Transmit Clocks; [опорный MIT-проект KeitetsuWorks (закреплённая ревизия)](https://github.com/KeitetsuWorks/EBAZ4205/blob/e72fd06a69686596ef210c8cc1d8a0ea071180e1/vivado/ebaz4205.tcl). Логическая топология использует стандартные IP Vivado, без копирования proprietary vendor outputs.

## Запуск (PowerShell)

```powershell
Set-Location C:\GitHub\EBAZ4205
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw 'git pull failed' }
pwsh -NoProfile -ExecutionPolicy Bypass -File .\hardware\ebaz28-axi-gpio\Start-Ethernet125-BD.ps1
```

Прислать `C:\E28\ETH125_*_Reports.zip` также при ошибке. Проверяются точные PS7 delta, GPIO address/reset/clock, имена/направления/связи GEM0, интерфейс MDIO и Clocking Wizard. После логического review — отдельный этап XDC, электрическая совместимость и timing constraints MII; только затем синтез.

Проверено здесь: Tcl procedures загружены в tclsh, тест cardinality guard PASS. Vivado и PowerShell здесь не запускались; фактическая BD validation ещё PENDING. Возможные несовпадения Vivado property/pin API останавливаются для анализа, не исправляются автоматическим изменением PS.
