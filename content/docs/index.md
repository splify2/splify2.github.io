# Документация

Steer выбирает маршрут для каждого сервиса на роутере с OpenWrt: что открывать напрямую, что через VPN. Документация разбита по задачам.

## С чего начать

- [Быстрый старт](/docs/quickstart/): первое правило через SteerUI или файл спеки.
- [Установка](/docs/install/): ядро Steer и панель SteerUI на роутер, приложение на Android.
- [Помощь](/docs/help/): если что-то не работает.

## Продукты

| Что | Где работает | Документация |
|---|---|---|
| Steer | роутер с OpenWrt, ядро маршрутизации | [Руководство](/docs/steer/), [спека v2](/docs/steer/spec-v2/) |
| SteerUI | LuCI на роутере, веб-интерфейс Steer | [SteerUI](/docs/steerui/), [разделы панели](/docs/steerui/guide/) |
| SteerUI Mobile | телефон с Android | [SteerUI Mobile](/docs/mobile/) |
| xsteer | протокол и сеть нод Steer | [xsteer](/docs/xsteer/), [своя нода](/docs/xsteer/deploy/) |

## Подключения

Steer работает с готовым интерфейсом роутера (например, `wg0`) и с выходами из плагинов:

- [VLESS и Reality](/docs/protocols/vless/)
- [Hysteria2](/docs/protocols/hysteria2/)
- [WireGuard и AmneziaWG](/docs/protocols/amnezia/)
- [WARP](/docs/protocols/warp/)
- [Trojan, Shadowsocks, SOCKS, HTTP, VMess](/docs/protocols/proxy/)
- [xsteer](/docs/protocols/xsteer/)

## Для разработчиков

- [Спека v2](/docs/steer/spec-v2/) — формат конфигурации.
- [Управляющий сокет](/docs/steer/ctl/) — протокол команд `steer`.
- [Устройство Steer](/docs/steer/architecture/) — как ядро применяет правила.
- [SDK плагинов](/docs/sdk/) и [манифест](/docs/sdk/manifest/).
- [Протокол xsteer 2](/docs/xsteer/protocol/).

Исходники всех проектов — в организации [splify2 на GitHub](https://github.com/splify2).
