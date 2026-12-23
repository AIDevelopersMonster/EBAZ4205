# EBAZ-28.3B: MII, вариант с установленным кварцем PHY

Источник: C:\E28\ETH125_20261219_174953_170; BD_ONLY_COMPLETE (2026-12-19).
Отдельная копия ER125_*. В этой конфигурации U18 не используется, выход
eth125_phy_refclk25 и Clock Wizard удалены. На фотографии платы виден
резонатор рядом с IP101GA; его частота и монтаж R1485 ещё не измерены.

Разводка MII/MDIO — сопоставление
https://github.com/blkf2016/ebaz4205/blob/master/ebaz4205.xdc
и https://gist.github.com/mwalle/d8291e241075d82d1d420afa9302bd91 .
Схема EBAZ4205: https://github.com/xjtuecho/EBAZ4205 .
CRS, COL, RX_ER, EXT_INTIN привязаны к 0 в эксперименте; TX_ER не выведен.
Эксперимент предполагает 100 Мбит/с full duplex, не сертифицирует half duplex.
MII RX/TX clock 40 нс; внешние input/output delay пока не заданы,
поэтому даже успешная STA не является полным подтверждением MII.
Не снимаются ограничения dedicated clock routing, не задаются false paths.
Никакой записи bitstream или доступа к плате.

Запуск из C:\GitHub\EBAZ4205 после установки предыдущего пакета:
pwsh -NoProfile -ExecutionPolicy Bypass -File .\hardware\ebaz28-axi-gpio\Start-Ethernet125-Route.ps1

Отправить C:\E28\ER125_*_Reports.zip даже при ошибке.
