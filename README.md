# Сайт Steer

[Чат поддержки](https://t.me/ssplify) · [GitHub Issues](https://github.com/splify2/splify2.github.io/issues) · [Поддержать проект](https://pay.cloudtips.ru/p/fb925110)

В этом репозитории находится [сайт Steer](https://splify2.github.io/) организации [splify2](https://github.com/splify2). Steer задаёт маршруты на роутере с OpenWrt, SteerUI даёт доступ к настройкам через LuCI, а SteerUI Mobile предназначен для Android.

## Локальный запуск

Из корня репозитория запустите любой статический HTTP-сервер. Например, для Python 3 подойдёт команда

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Откройте в браузере `http://127.0.0.1:8000/`. Страницы, стили, сценарий и изображения уже лежат в репозитории. Сборка не требуется.

## Поддержка

- [Telegram](https://t.me/ssplify) для вопросов об установке и настройке.
- [Ошибки сайта](https://github.com/splify2/splify2.github.io/issues). Приложите адрес страницы, снимок экрана, название браузера и ширину окна.
- [Ошибки Steer](https://github.com/splify2/steer/issues) и [проблемы с пакетами](https://github.com/splify2/releases/issues).
- [CloudTips](https://pay.cloudtips.ru/p/fb925110) и [донаты в криптовалюте](support/index.html).

## Как обновить сайт

HTML каждой страницы лежит в своём каталоге. При изменении меню или подвала проверьте все страницы, включая `404.html`. Общие файлы находятся в `assets/site.css`, `assets/site.js` и `assets/icons.svg`. Оглавление и ссылки работают без JavaScript.

- Сверяйте версию на главной, инструкции в `install/` и историю в `releases/` с [выпусками Steer](https://github.com/splify2/steer/releases) и [каталогом пакетов](https://github.com/splify2/releases). Сохраняйте якоря прежних версий.
- Для пакетов LuCI сверьте имена и суммы с файлами `VERSION` и `SHA256SUMS` в [ветке steerui-dist](https://github.com/splify2/releases/tree/steerui-dist). Формат `.apk` используется и в OpenWrt. Для Android нужна отдельная публикация SteerUI Mobile.
- В `extensions/` обновляйте список и дату по [подписанному индексу](https://splify2.github.io/plugins/index.json). Путь `/plugins/` обслуживает [отдельный проект](https://github.com/splify2/plugins/tree/gh-pages). Там же лежат подпись и архивы.
- Сохраняйте переадресации `docs/*/index.html`. В `docs/search.json` поле `p` задаёт путь относительно `/docs/`, поля `t`, `h`, `a`, `x` содержат заголовок документа, заголовок раздела, якорь и текст. Поиск на новой странице фильтрует оглавление прямо в HTML.

## Проверка и публикация

```sh
python3 tools/check_links.py
python3 tools/check_links.py --external
```

Первая команда проверяет локальные пути, якоря, изображения, переадресации и индекс документации. Вторая дополнительно делает HTTP-запросы к внешним адресам страниц. Обе используют стандартную библиотеку Python 3.

[GitHub Actions](.github/workflows/pages.yml) копирует готовые страницы в GitHub Pages при изменении `main`, по расписанию, вручную или по событию `repository_dispatch` типа `releases`. Раз в час задача сравнивает опубликованный каталог с источником.

Роутеры и установщики читают `/releases/version.json`. Обновляйте локальную копию из `main` репозитория релизов без переформатирования. При публикации задача берёт свежий файл из конкретного коммита этой ветки и проверяет его до выгрузки. HTML обновляется вручную. Сохранены `/assets/ru-map.json` и старые адреса изображений.

## Документация

Раздел `/docs/` собирается скриптом `tools/build_docs.py` из Markdown: страницы сайта лежат в `content/docs/`, остальные берутся из соседних клонов репозиториев splify2. Список страниц и порядок меню задаёт `NAV` в начале скрипта.

```sh
# клоны steer, xsteer, plugins, plugin-sdk, splify2-lists, steer-box-connector, luci-app-steer рядом с этим репозиторием
python3 tools/build_docs.py --src ..
python3 tools/check_links.py
```

Результат (`docs/**/index.html`, `docs/search.json`) коммитится вместе с исходниками.

## Лицензия

Код сайта распространяется по лицензии [MIT](LICENSE). Тексты и иллюстрации распространяются по лицензии [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ru). Исключение — логотип Steer и QR-коды для поддержки: их можно показывать только без изменений.
