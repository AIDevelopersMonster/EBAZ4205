# EBAZ-29.19 · PINCTRL, MIO, EMIO и Ethernet

[54 MIO](MIO.md) · [EMIO и DATA1–DATA3](EMIO.md) · [Журнал](../CORRECTIONS_RU.md) · [Дорожная карта](../../../ROADMAP.md)

02.01.2027 · EBAZ4205 XC7Z010 без платы расширения · ETH125 · DT v1.3-test GPIO · Linux 4.6.0-xilinx · KonSol 1.9.1. Текстовый протокол. DT и bitstream не меняли.

## PIN-01

В /amba/slcr@f8000000/pinctrl@700 есть compatible, name, reg и syscon. Дочерних групп и свойств pinctrl-* в живом дереве нет. Драйвер 700.pinctrl привязан к zynq-pinctrl. PINCTRL, PINMUX, PINCONF, GENERIC_PINCONF и PINCTRL_ZYNQ включены.

При сверке 54 слов MIO с архивом U-Boot различий не обнаружено. UART1 занимает MIO24–25, SDIO0 — MIO40–45, детектор карты — MIO34. Совпадение снимков не устанавливает, какой код первым настроил выводы. 13 кандидатов оставлены в [резерве № 2](https://github.com/AIDevelopersMonster/EBAZ4205/issues/2).

## NET-02 · Проверка связи

- [U-Boot 2015.07, архив 28.12.2026](../../../evidence/public/KonSol-MIO-EMIO-2026-12-28/README.md). ETH125 CRC32 F43B51FE, PCAP DONE, DHCP и ping шлюза после загрузки PL прошли. В 29.19 повторного запуска U-Boot не было.
- Linux, текущий сеанс. GEM0 e000b000, macb, IRQ 145, PHY ICPlus IP101A/G на MDIO 0 по dmesg. carrier 1, up, 100 Мбит/с full duplex. Ping узла локальной сети 10/10, min/avg/max 0,411/0,523/0,716 мс.
- В первом чтении rx_errors, tx_errors и tx_dropped равны 0, rx_dropped равен 18312. В следующем чтении rx_packets 39472, rx_dropped 18428, rx_errors, rx_fifo_errors и rx_missed_errors равны 0. В отдельном интервале за 10 с rx_dropped вырос на 10. Причина не установлена. Потерь в серии ping не наблюдалось.
- macb дважды сообщил об ошибке генерации 25 МГц. У PHY собственный кварц. Частоту инструментально не измеряли. Связь предупреждения с rx_dropped не установлена.

## Повторная проверка Linux

Указать доступный узел локальной сети в переменной PEER. Перед сравнением убедиться в загрузке ETH125 и нужной модели DT.

```sh
D=/sys/firmware/devicetree/base
tr '\000' '\n' < "$D/model"
ls "$D/amba/slcr@f8000000/pinctrl@700"
find "$D" -name 'pinctrl-*'
readlink -f /sys/bus/platform/devices/700.pinctrl/driver
zcat /proc/config.gz | grep -E 'PINCTRL|PINMUX|PINCONF'
N=/sys/class/net/eth0
readlink -f "$N/device/driver"
dmesg | grep -Ei 'macb|ICPlus|eth0'
for n in carrier speed duplex operstate; do echo "$n $(cat "$N/$n")"; done
S=$N/statistics
for n in rx_packets rx_errors tx_errors rx_dropped tx_dropped rx_fifo_errors rx_missed_errors; do
    echo "$n $(cat "$S/$n")"
done
A=$(cat "$S/rx_dropped")
sleep 10
B=$(cat "$S/rx_dropped")
echo "rx_dropped delta $((B-A))"
ping -c 10 "${PEER:?Укажите адрес узла в PEER}"
```

Далее **29.20 · DT-06 и TOOL-01**. Проверить исходники, сборку и обратное преобразование DT по ревизиям.
