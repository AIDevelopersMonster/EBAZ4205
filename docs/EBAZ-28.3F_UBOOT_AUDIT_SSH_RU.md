# EBAZ-28.3F — Аудит `U-Boot 2015.07`, карта NAND и рабочий цикл SSH/SCP (`MobaXterm`)

[Аппаратный протокол 23.12.2026](../evidence/public/EBAZ-28.3F_UBOOT_AUDIT_SSH_ETH125_2026-12-23.md) · [KonSol v0.3.0 (TFTP)](EBAZ-28.3E_KONSOL_TFTP_RESIZE_RU.md) · [Матрица верификации](VERIFICATION_MATRIX_RU.md)

**Статус: BOARD PASS (23.12.2026, один опытный экземпляр EBAZ4205, поверх PL `ETH125`).**

Краткое руководство фиксирует результаты read-only аудита штатного загрузчика `U-Boot 2015.07`, полную карту разделов 128 MiB SLC NAND, настройку повседневного доступа по SSH/SCP через `MobaXterm` (`Dropbear v2016.72`) и разбор статистики `eth0`.

---

## 1. Карта разделов NAND (128 MiB, блок стирания `128 KiB` / `0x20000`)

| Раздел | Смещения | Размер | Блоков | Назначение |
|---|---|---:|---:|---|
| `mtd0` | `0x00000000–0x00300000` | 3 MiB | 24 | `nand-fsbl-uboot` |
| `mtd1` | `0x00300000–0x00800000` | 5 MiB | 40 | `nand-linux` (читает `nandboot`) |
| `mtd2` | `0x00800000–0x00820000` | 128 KiB | 1 | `nand-device-tree` (читает `nandboot`) |
| `mtd3` | `0x00820000–0x01220000` | 10 MiB | 80 | `nand-rootfs` (не используется при `nandroot`) |
| `mtd4` | `0x01220000–0x02220000` | 16 MiB | 128 | `nand-jffs2` (не используется при `nandroot`) |
| `mtd5` | `0x02220000–0x02a20000` | 8 MiB | 64 | `nand-bitstream` (`nandboot` читает первые 3 MiB) |
| `mtd6` | `0x02a20000–0x06a20000` | 64 MiB | 512 | `nand-allrootfs` (`root=/dev/mtdblock6` JFFS2 `rw`) |
| `mtd7` | `0x06a20000–0x07e00000` | 19.875 MiB | 159 | `nand-release` |
| `mtd8` | `0x07e00000–0x08000000` | 2 MiB | 16 | `nand-reserve` (все 5 bad blocks `0x07f60000–0x07fe0000`) |

---

## 2. Что важно знать про штатный `U-Boot 2015.07`

- **Почему предупреждает о SPI flash:** `*** Warning - spi_flash_probe() failed, using default environment` — следствие сборки на базе эталонного профиля (`ZedBoard`) при отсутствии QSPI на EBAZ4205. Используется встроенное default-окружение (`5314/131068` B).
- **Почему `serverip` нужно задавать после `dhcp`:** в default-окружении жёстко прописаны чужие адреса; `saveenv` не требуется — сетевые параметры безопасно задавать только в RAM.
- **Сценарии на будущее (RAM/SD без записи в NAND):** в сборке скомпилированы `tftpboot`, `tftpput`, `bootz`, `bootm`, `fdt`, `fatload`/`fatwrite`, `ext4load`/`ext4write`, `mdio`, `mii`, `clk`, `gpio`, `dm` и `source`. Это позволяет испытывать свой чистый DTB и новое ядро (например, Buildroot) по TFTP или с microSD `SC16G` (4-bit, 50 MHz).
- **Предупреждение о перезапуске:** кнопка **«Перезапуск»** в `KonSol` отправляет `reset`/`reboot` (`System Software Reset`), который на Zynq-7000 сбрасывает PL — временный `ETH125` после перезапуска не сохраняется.

---

## 3. Подключение по SSH и SCP (`Dropbear v2016.72` + `MobaXterm`)

Демон Dropbear запускается с флагами `-s -j -k`: вход по паролю отключён (`publickey` only), проброс портов выключен. Домашний каталог `root` — **`/home/root`** (а не `/root`), ключи хранятся в `/home/root/.ssh/authorized_keys` (`drwx------` / `-rw-------`).

> **Ограничение старого Dropbear (`v2016.72`):** ключи **`ed25519`** в этой версии не поддерживаются. Используйте **`ecdsa-sha2-nistp256`** или **`rsa` 2048/4096 бит**. Никогда не перезаписывайте существующий `authorized_keys` через `>`, используйте `>>`.

1. Узнайте текущий IP платы в UART-консоли: `ifconfig eth0`.
2. В `MobaXterm`: `Session` → `SSH` → `Remote host`: IP платы, `Specify username`: `root`, порт `22`.
3. Вкладка `Advanced SSH settings`:
   - отметьте `Use private key` и укажите свой приватный ключ (`ecdsa-sha2-nistp256` или `rsa`);
   - для `SSH-browser type` выберите `SCP (normal)` (отдельного `sftp-server` в Dropbear обычно нет);
   - снимите `X11-forwarding`, чтобы убрать безвредное сообщение `sh: xauth: command not found`.
4. Для временных файлов и проверки записи/чтения используйте **`/tmp/`** (RAM), чтобы не изнашивать JFFS2 (`mtd6`).

---

## 4. Как проверять сеть при высоком `rx_dropped`

Если `ifconfig eth0` показывает растущий `dropped` при нулевых `errors`, `overruns` и `frame`:

```sh
ethtool -S eth0 | grep -v ': 0$'
cat /proc/net/dev
cat /proc/net/softnet_stat
cat /proc/net/ptype
```

- **Аппаратные счётчики `ethtool -S`** включают кадры, прошедшие ещё в U-Boot (в том числе TFTP-передачу `.bit`). Нулевые счётчики ошибок CRC/FIFO/length означают чистый канал `ETH125`/PHY.
- **Нулевые 2-й и 3-й столбцы в `/proc/net/softnet_stat`** означают отсутствие переполнения очереди приёма (`dropped = 0`, `time_squeeze = 0`).
- **Сравнение с `/proc/net/ptype`:** при отсутствии обработчиков (например, VLAN, LLDP и др.) Linux программно учитывает такие входящие broadcast/L2-кадры в `rx_dropped`.
