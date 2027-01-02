# EBAZ-29. Собственный Device Tree для ETH125

**[EBAZ-29.15 · KonSol DT Configurator v0.2](../labs/EBAZ-29/part-15/README.md)** · [Видео](https://youtu.be/T-n03Cik7Qw) · [Скачать конфигуратор](../labs/EBAZ-29/part-15/KonSol-DT-Configurator-0.2.zip) · [Комплект ZIP](../labs/EBAZ-29/part-15/EBAZ-29.15.zip) · DT v1.3-test GPIO, 45 узлов, LED6 проверен из U-Boot и Linux через MMIO. Драйвер GPIO_XILINX в ядре стенда отключён.

**[EBAZ-29.13 · Clock Inspector и KonSol v1.8.0](../labs/EBAZ-29/part-13/README.md)** · [Видео](https://youtu.be/yr10Edn5t5k) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/KonSol_EBAZ_Loader_v1.8.0.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-13/EBAZ-29.13.zip) · PLL, FCLK, GEM0 и потребители DT v1.2.

**[EBAZ-29.12 · SLCR Inspector и KonSol v1.7.0](../labs/EBAZ-29/part-12/README.md)** · [Видео](https://youtu.be/ih831w2juK0) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-12/KonSol_EBAZ_Loader_v1.7.0.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-12/EBAZ-29.12.zip) · SYSCON / REGMAP, DT v1.2.

**[EBAZ-29.11 · GIC и KonSol v1.6.1](../labs/EBAZ-29/part-11/README.md)** · [Видео](https://youtu.be/f0X6CPEMMRc) · [KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/KonSol_EBAZ_Loader_v1.6.1.zip) · [Лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-11/EBAZ-29.11.zip) · eth0 CPU0 → CPU1 → CPU0, DT v1.2 без изменений.

**[EBAZ-29.10 · Шина AMBA в Device Tree v1.2](../labs/EBAZ-29/part-10/README.md)** · simple-bus, ranges, Ethernet, SLCR и CLKC · [ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-10/EBAZ-29.10.zip) · [Проверка SSH и офлайн](../labs/EBAZ-29/part-10/check.py)

**[EBAZ-29.9 · KonSol v1.5.0 и Device Tree v1.2](../labs/EBAZ-29/part-9/README.md)** · [Видео](https://youtu.be/zJEPfizjyYk) · [Скачать KonSol](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/KonSol_EBAZ_Loader_v1.5.0.zip) · [Вся лабораторная ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-9/EBAZ-29.9.zip) · [DT-03 PASS](../labs/EBAZ-29/part-9/BOARD_RU.md)

**[EBAZ-29.8 · VCCPINT и Device Tree v1.1](../labs/EBAZ-29/part-8/README.md)** · [Видео](https://youtu.be/M4yABR4lxgg) · [Комплект ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-8/EBAZ-29.8.zip) · [DT-02 PASS](../labs/EBAZ-29/part-8/BOARD_RU.md)

**[EBAZ-29.7 · Собственный Device Tree из DDR](../labs/EBAZ-29/part-7/README.md)** · [Видео](https://youtu.be/Xe35LXHjFW4) · [KonSol 1.4.1 + ETH125 + проекты ZIP](https://github.com/AIDevelopersMonster/EBAZ4205/raw/main/labs/EBAZ-29/part-7/EBAZ-29.7-KonSol-1.4.1.zip) · [Протокол](../labs/EBAZ-29/part-7/BOARD_RU.md) · [Повторение](../labs/EBAZ-29/part-7/REPRODUCE.md)

**[Исходный черновик EBAZ-29.7](../labs/EBAZ-29/device-tree/ebaz4205-eth125.dts)** · [Сборка и решения по узлам](../labs/EBAZ-29/device-tree/README.md) · Публичный DTS проверен автономно. На плате загружена отдельная локальная редакция.

**[Единый журнал исправлений EBAZ-29](../labs/EBAZ-29/CORRECTIONS_RU.md)** · По 1–2 пункта на выпуск.

**31.12.2026 · [EBAZ-29 • Часть 6. Два Cortex-A9 и CPU Affinity](../labs/EBAZ-29/part-6/README.md)** · [ZIP](../labs/EBAZ-29/part-6/EBAZ-29-part6.zip) · [SHA256](../labs/EBAZ-29/part-6/EBAZ-29-part6.zip.sha256) · [Протокол](../labs/EBAZ-29/part-6/BOARD_RU.md) · [Повторение](../labs/EBAZ-29/part-6/REPRODUCE.md) · [MOD-01 XADC](../labs/EBAZ-29/part-6/MOD-01.md)

**31.12.2026 · [EBAZ-29 • Часть 5. Кеш Cortex-A9, PL310 и SCU](../labs/EBAZ-29/part-5/README.md)** · [ZIP](../labs/EBAZ-29/part-5/EBAZ-29-part5.zip) · [SHA256](../labs/EBAZ-29/part-5/EBAZ-29-part5.zip.sha256) · [Протокол](../labs/EBAZ-29/part-5/BOARD_RU.md) · [Повторение](../labs/EBAZ-29/part-5/REPRODUCE.md)

**30.12.2026 · [EBAZ-29 • Часть 4. Два ядра ARM Cortex-A9](../labs/EBAZ-29/part-4/README.md)** · [Видео](https://youtu.be/gmu0L0Mgf1U) · [ZIP](../labs/EBAZ-29/part-4/EBAZ-29-part4.zip) · [SHA256](../labs/EBAZ-29/part-4/EBAZ-29-part4.zip.sha256) · [Протокол](../labs/EBAZ-29/part-4/BOARD_RU.md) · [Повторение](../labs/EBAZ-29/part-4/REPRODUCE.md)

**EBAZ-29 · Часть 3** · [Опыт на плате](https://youtu.be/F0XEtdAIHU0) · [Видео с презентацией](https://youtu.be/73xCydfcZH8) · [Исследование памяти Zynq-7000, PDF](visual/EBAZ-29/memory.pdf)

**30.12.2026 · [EBAZ-29 • Часть 3. DDR, CMA и изменения FDT](../labs/EBAZ-29/part-3/README.md)** · [ZIP](../labs/EBAZ-29/part-3/EBAZ-29-part3.zip) · [SHA256](../labs/EBAZ-29/part-3/EBAZ-29-part3.zip.sha256) · [Протокол](../labs/EBAZ-29/part-3/BOARD_RU.md) · [Автоматизация](../labs/EBAZ-29/part-3/REPRODUCE.md) · [Сценарий](../labs/EBAZ-29/part-3/STORY_RU.md)

[Визуальная библиотека EBAZ-29](visual/EBAZ-29/README.md) · [Комикс о памяти](visual/EBAZ-29/comic.pdf) · [Презентация о Device Tree](visual/EBAZ-29/slides.pdf)

**30.12.2026 · [EBAZ-29 • Часть 2. Практика aliases](../labs/EBAZ-29/part-2/README.md)** · [ZIP](../labs/EBAZ-29/part-2/EBAZ-29-part2.zip) · [SHA256](../labs/EBAZ-29/part-2/EBAZ-29-part2.zip.sha256) · [Протокол](../labs/EBAZ-29/part-2/BOARD_RU.md) · [Автоматизация](../labs/EBAZ-29/part-2/REPRODUCE.md)

30.12.2026 • [EBAZ-29 • Часть 1](../labs/EBAZ-29/part-1/README.md) · [ZIP для повторения](../labs/EBAZ-29/part-1/EBAZ-29-part1.zip) · [Результаты](../labs/EBAZ-29/part-1/BOARD_RU.md) · [SHA256](../labs/EBAZ-29/part-1/EBAZ-29-part1.zip.sha256)

29.1–29.2.2 выполнены для дерева, переданного ядру. 60 узлов, 358 свойств, обратная сборка проверена. 29.2.3 — пять псевдонимов проверены на плате. 29.2.4 — исследованы DDR и CMA, сопоставлены фрагменты DTB из mtd2 и загрузочного FDT. Полный NAND DTB в учебной паре реконструирован. Далее 29.2.5, узел cpus. [Для автоматизации](../labs/EBAZ-29/part-1/REPRODUCE.md)

[Дорожная карта](../ROADMAP.md) · [Атлас проектов](EBAZ-21_COMMUNITY_PROJECTS_REVIEW_RU.md) · [Контрольная точка KonSol](../evidence/public/KonSol-Stable-2026-12-30/README.md)

## Первоначальный план (номера ниже не совпадают с выпусками)

| Этап | Результат |
|---|---|
| 29.1 | Сохранить исходный DTB, источник, размер и SHA256. Отдельно учесть изменения U-Boot |
| 29.2 | Декомпилировать копию в DTS. Сохранить нетронутый исходник и версию dtc |
| 29.3 | Сравнить с проектами ниже с учётом подключаемых DTSI и версий ядра |
| 29.4 | Сверить адреса, ширину GPIO, направления, полярность LED6 и тактирование с Vivado, XDC и Hardware Contract |
| 29.5 | Подготовить минимальные изменения DTS для ETH125. Сохранить UART1, GEM0, NAND, разметку и загрузочные параметры |
| 29.6 | Собрать DTB, разобрать обратно и проверить изменения |
| 29.7 | Передать в DDR, проверить размер, адреса и контрольную сумму. Загрузить с прежним ядром и ETH125 без прошивки NAND |
| 29.8 | VCCPINT и DT-02 PASS. Два изменения в Live DT. Проверки GPIO перенесены к практике GPIO. |
| 29.9 | DT-03 PASS. Регулятор VCCPINT, KonSol v1.5.0, сравнение v1.1 и v1.2. |
| 29.10 | План — AMBA, simple-bus и ranges. LED6 остаётся в плане GPIO. |

## 29.1. Определение источника

В терминале Linux на плате выполните `ls -l /sys/firmware/fdt`. Если файл читается, сохраните его бинарно на ПК как boot-fdt.dtb. Это дерево, переданное ядру, в которое U-Boot мог внести изменения. Для точной копии из NAND отдельно сверьте /proc/mtd, сценарий nandboot и границы разделов. Не считайте весь буфер чтения размером DTB. Проверьте FDT magic, totalsize и SHA256.

Если файла нет, проверьте /sys/firmware/devicetree/base и /proc/mtd. Дерево из sysfs подходит для логического сравнения. Восстановленный из него DTB не является побайтовой копией NAND. Оригиналы, MAC-адреса и журналы оставляйте локально.

## 29.3. Источники и вопросы для сверки

| Источник | Что проверить после декомпиляции |
|---|---|
| [Linux upstream](https://github.com/torvalds/linux/blob/master/arch/arm/boot/dts/xilinx/zynq-ebaz4205.dts) | 256 МиБ, PS_CLK 33333333 Гц, UART1, GEM0 MII, PHY 0, назначение 25 МГц, NAND, pinctrl. Зафиксировать ревизию при сравнении |
| [KeitetsuWorks — плата](https://github.com/KeitetsuWorks/EBAZ4205/blob/e72fd06a69686596ef210c8cc1d8a0ea071180e1/linux/ebaz4205/project-spec/meta-user/recipes-bsp/device-tree/files/ebaz4205.dtsi) · [подключение](https://github.com/KeitetsuWorks/EBAZ4205/blob/e72fd06a69686596ef210c8cc1d8a0ea071180e1/linux/ebaz4205/project-spec/meta-user/recipes-bsp/device-tree/files/system-user.dtsi) | LED через PS GPIO 54/55, кнопки 20/32, MII. В этом варианте NAND отключена, что несовместимо с нашей загрузкой JFFS2 из NAND |
| [tomorrow56 — system-user.dtsi](https://github.com/tomorrow56/EBAZ4205_tutorial/blob/ac103f3c7960c446524d8d0fcb1f293bcac01d22/cq_pub/05_petalinux/files/system-user.dtsi) | MII, PHY 0, clkc 18, 25 МГц, fclk-enable 8. Не переносить чужой MAC |
| [darktjm — Buildroot DTS](https://github.com/darktjm/ebaz/blob/1028a9596236b41eef30a9824e8b7004376f1c06/buildroot/board/ebaz4205/zynq-ebaz4205.dts) | UART Lite 0x42C00000 закомментирован. Режим rgmii-id отличается от MII на нашем стенде |
| [nightseas](https://github.com/nightseas/ebit_z7010) | По README изучить MII через EMIO, отдельно деревья U-Boot и Linux |
| [embed-me Buildroot](https://github.com/embed-me/ebaz4205_buildroot) · [Yocto](https://github.com/embed-me/meta-ebaz4205) | Проследить происхождение DTB в сборке |
| [har-in-air](https://github.com/har-in-air/EBAZ4205_PETALINUX) | Сопоставить экспорт XSA и генерацию PetaLinux |

Для каждого расхождения записать путь узла, свойство, значения у нас и в примере, версию ядра, подтверждение в Vivado и решение. Сравнивать связи по целевым узлам, а не по числам phandle. Проверить BRAM 0x40000000 и UART Lite 0x42C00000 перед отключением. Отсутствие в /proc/iomem само по себе не доказывает отсутствие блока.

## Почему GPIO 54/55 нельзя переносить в ETH125

[EMIO](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/MIO-EMIO) маршрутизирует сигналы PS через PL. В примере KeitetsuWorks линии 54 и 55 принадлежат встроенному контроллеру PS GPIO. Это локальные номера линий контроллера. В ETH125 [LED6](AXI_GPIO/LED/README.md) управляется отдельным [AXI GPIO](https://docs.amd.com/r/en-US/pg144-axi-gpio) в PL по адресу 0x41200000. Для Linux потребуется описание этого контроллера и ссылка на его линии. DTS не меняет разводку PL.

Сверить [binding GPIO Linux 4.6](https://github.com/torvalds/linux/blob/v4.6/Documentation/devicetree/bindings/gpio/gpio-xilinx.txt) и [драйвер](https://github.com/torvalds/linux/blob/v4.6/drivers/gpio/gpio-xilinx.c). Проверить CONFIG_GPIO_XILINX и фактическую поддержку в 4.6.0-xilinx отдельно.
