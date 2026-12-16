# Установка

На роутер ставятся два пакета: ядро `steer-core` и панель `luci-app-steer` (SteerUI). На телефон — приложение SteerUI Mobile.

## Роутер с OpenWrt

Нужны OpenWrt 23.05, 24.10 или 25.12, доступ по SSH от root и доступ роутера к репозиториям OpenWrt: зависимости (`nftables`, `ip-full`, `conntrack`, `kmod-nft-queue`, `kmod-tun`) ставятся оттуда.

### 1. Узнайте версию и архитектуру

```sh
grep -E '^DISTRIB_(RELEASE|ARCH)=' /etc/openwrt_release
command -v apk || command -v opkg
df -h /overlay /tmp
```

`DISTRIB_ARCH` нужен целиком, например `aarch64_cortex-a53`. OpenWrt 25.12 использует `apk`, 23.05 и 24.10 — `opkg`.

| Платформа | Архитектуры в релизе |
|---|---|
| AArch64 | `aarch64_cortex-a53`, `aarch64_cortex-a72`, `aarch64_cortex-a73`, `aarch64_generic` |
| ARM | `arm_cortex-a7`, `arm_cortex-a7_neon-vfpv4`, `arm_cortex-a9`, `arm_cortex-a9_neon`, `arm_cortex-a9_vfpv3-d16` |
| MIPS | `mipsel_24kc`, `mips_24kc` |
| x86 | `x86_64` |

Берите пакет с точно таким же именем архитектуры. Похожее имя (например, `arm_cortex-a9_neon` вместо `arm_cortex-a9`) может не запуститься: `Illegal instruction`. Если вашей архитектуры нет в списке, спросите в [чате](https://t.me/ssplify).

### 2. Скачайте пакеты

- Ядро: `steer-core` с вашей архитектурой из [релиза Steer 2.7.2](https://github.com/splify2/releases/releases/tag/steer-v2.7.2). `.apk` для 25.12, `.ipk` для 23.05 и 24.10.
- Панель: `luci-app-steer` из ветки [`steerui-dist`](https://github.com/splify2/releases/tree/steerui-dist). Пакет общий для всех архитектур. Номер версии — в `VERSION`, суммы — в `SHA256SUMS`.

Скопируйте оба файла в `/tmp` на роутере, например через `scp`.

### 3. Установите

Замените `x86_64` на свою архитектуру и номера версий на номера скачанных файлов.

```sh
# OpenWrt 25.12
apk update
apk add --allow-untrusted /tmp/steer-core-2.7.2-1_x86_64.apk /tmp/luci-app-steer-0.1.0-r43.apk
```

```sh
# OpenWrt 24.10 или 23.05
opkg update
opkg install /tmp/steer-core-2.7.2-1_x86_64.ipk /tmp/luci-app-steer_0.1.0-r43_all.ipk
```

### 4. Проверьте

```sh
steer version
steer plugin list
```

Первая команда покажет версию ядра, вторая — установленные плагины. Затем откройте LuCI → «Службы» → «SteerUI» и переходите к [быстрому старту](/docs/quickstart/).

Если пункт меню не появился:

```sh
/etc/init.d/rpcd reload
rm -f /tmp/luci-indexcache.*
```

## Обновление

1. Сохраните копии `/etc/steer/` и `/usr/lib/steer/plugins/`.
2. Скачайте новые пакеты той же архитектуры и установите их той же командой.
3. Проверьте `steer version`, `steer plugin list`, `steer status` и `steer diag`. Ошибки фоновой установки плагинов: `logread | grep steer-plugins`.

`apk` не переустанавливает пакет с тем же номером версии. Если стоит [steer-box-connector](/docs/connector/) 2.0.5, ядро не обновляйте: коннектор требует `steer-core` 2.0.5.

Если `apk` пишет `breaks: world[steer-core><Q1…]`, установка прервалась. Проверьте место (`df -h /overlay`), версию (`apk list -I steer-core`) и строку `grep '^steer-core' /etc/apk/world`. Подробнее — в [руководстве Steer](/docs/steer/#ошибка-apk-после-прерванной-установки).

## Удаление

```sh
apk del luci-app-steer steer-core      # OpenWrt 25.12
opkg remove luci-app-steer steer-core  # OpenWrt 24.10 и 23.05
```

Настройки в `/etc/steer` остаются.

## Телефон с Android

SteerUI Mobile работает на Android 10 и новее. Порядок установки и первого запуска — на странице [SteerUI Mobile](/docs/mobile/).

## Переход с splify2

Если на роутере стоит панель splify2, SteerUI работает только на чтение. Порядок перехода — на странице [перехода](/transition/).
