#!/bin/sh
# Установка Steer и SteerUI на OpenWrt одной командой:
#   sh -c "$(wget -qO- https://splify2.github.io/steerui.sh)"
# С флагом: sh -c "$(wget -qO- https://splify2.github.io/steerui.sh)" _ --check
#
# Скрипт берёт последний выпуск ядра Steer и панели SteerUI, сверяет SHA-256 и ставит оба пакета
# менеджером OpenWrt (apk или opkg) вместе с зависимостями. Уже установленное ядро той же или более
# новой версии не трогает. Флаги: --core-only, --ui-only, --yes (без вопросов),
# --check (скачать и сверить, ничего не ставить).
set -eu

RELEASES=splify2/releases
CORE_REPO=splify2/steer
UI_RAW=https://raw.githubusercontent.com/$RELEASES/steerui-dist
API=https://api.github.com/repos
CORE_FALLBACK=2.7.6

G='\033[1;32m'; C='\033[1;36m'; Y='\033[1;33m'; R='\033[1;31m'; N='\033[0m'
say() { printf "${C}==>${N} %s\n" "$*"; }
ok() { printf "   ${G}✓${N} %s\n" "$*"; }
warn() { printf "   ${Y}!${N} %s\n" "$*"; }
die() { printf "${R}Ошибка:${N} %s\n" "$*" >&2; exit 1; }

want_core=1; want_ui=1; yes=0; check=0
for a in "$@"; do
	case "$a" in
		--core-only) want_ui=0 ;;
		--ui-only) want_core=0 ;;
		--yes|-y) yes=1 ;;
		--check) check=1 ;;
		*) die "неизвестный флаг $a (есть --core-only, --ui-only, --yes, --check)" ;;
	esac
done

[ "$(id -u)" = 0 ] || die "запустите от root"
[ -f /etc/openwrt_release ] && command -v uci >/dev/null 2>&1 || die "это не OpenWrt"
. /etc/openwrt_release
ARCH=${DISTRIB_ARCH:-}
[ -n "$ARCH" ] || die "не удалось узнать архитектуру (DISTRIB_ARCH)"
if command -v apk >/dev/null 2>&1; then PM=apk; EXT=apk
elif command -v opkg >/dev/null 2>&1; then PM=opkg; EXT=ipk
else die "нет менеджера пакетов apk или opkg"; fi
command -v jsonfilter >/dev/null 2>&1 || die "нет jsonfilter (входит в OpenWrt)"
command -v sha256sum >/dev/null 2>&1 || die "нет sha256sum"

TMP=$(mktemp -d /tmp/steerui-install.XXXXXX)
trap 'rm -rf "$TMP"' EXIT INT TERM

# Зеркала GitHub, как в Zapret Manager: если GitHub напрямую не отвечает, тот же адрес — через них.
# Пакеты всё равно сверяются по SHA-256 из выпуска.
GH_MIRRORS="gh-proxy.org ghfast.top gh.llkk.cc ghproxy.net"
GH_VIA=""  # сработавшее зеркало: дальше идём сразу через него
get1() { # url файл [секунды]
	if command -v curl >/dev/null 2>&1; then
		curl -fsSL -m "${3:-120}" -o "$2" "$1" 2>/dev/null && [ -s "$2" ] && return 0
	fi
	wget -4 -q -T "${3:-60}" -O "$2" "$1" 2>/dev/null && [ -s "$2" ] && return 0
	rm -f "$2"; return 1
}
fetch() { # url файл. curl надёжнее: uclient-fetch зависает на переадресации GitHub к CDN.
	case "$1" in
	https://github.com/*|https://raw.githubusercontent.com/*|https://api.github.com/*) ;;
	*) get1 "$1" "$2"; return ;;
	esac
	if [ -n "$GH_VIA" ]; then get1 "https://$GH_VIA/$1" "$2" 60 && return 0; fi
	get1 "$1" "$2" 30 && return 0
	for m in $GH_MIRRORS; do
		[ "$m" = "$GH_VIA" ] && continue
		if get1 "https://$m/$1" "$2" 60; then
			[ "$GH_VIA" = "$m" ] || warn "GitHub напрямую не ответил — качаю через $m" >&2
			GH_VIA=$m; return 0
		fi
	done
	return 1
}
installed_ver() { # пакет -> версия или пусто
	if [ "$PM" = apk ]; then apk list -I "$1" 2>/dev/null | sed -n "s/^$1-\([0-9][^ ]*\) .*/\1/p" | head -n1
	else opkg list-installed "$1" 2>/dev/null | sed -n "s/^$1 - //p" | head -n1; fi
}
newer_or_same() { # a b: a >= b по числам x.y.z
	[ "$(printf '%s\n%s\n' "$1" "$2" | sort -t. -k1,1n -k2,2n -k3,3n | tail -n1)" = "$1" ]
}

clear 2>/dev/null || true
printf "${G}Steer и SteerUI для OpenWrt — установка${N}\n\n"
say "Роутер: OpenWrt ${DISTRIB_RELEASE:-?}, $ARCH, пакеты $PM"

if [ -n "$(installed_ver luci-app-splify2)" ]; then
	warn "Стоит панель splify2: SteerUI будет работать только на чтение, пока вы не перейдёте."
	warn "Порядок перехода: https://splify2.github.io/transition/"
fi

files=""

if [ "$want_core" = 1 ]; then
	say "Ядро Steer"
	ver=$(fetch "$API/$CORE_REPO/releases/latest" "$TMP/core.json" && jsonfilter -i "$TMP/core.json" -e '@.tag_name' | sed 's/^v//') || true
	[ -n "${ver:-}" ] || { ver=$CORE_FALLBACK; warn "GitHub API не ответил, беру $ver"; }
	have=$(installed_ver steer-core)
	if [ "$check" = 0 ] && [ -n "$have" ] && newer_or_same "${have%%-*}" "$ver"; then
		ok "уже стоит $have — оставляю"
	else
		name="steer-core-$ver-1_$ARCH.$EXT"
		fetch "$API/$RELEASES/releases/tags/steer-v$ver" "$TMP/rel.json" || die "нет выпуска steer-v$ver"
		sum=$(jsonfilter -i "$TMP/rel.json" -e "@.assets[@.name='$name'].digest" | sed 's/^sha256://')
		[ -n "$sum" ] || die "в выпуске $ver нет сборки для $ARCH. Не берите похожую — спросите в чате: https://t.me/ssplify"
		fetch "https://github.com/$RELEASES/releases/download/steer-v$ver/$name" "$TMP/$name" || die "не скачался $name"
		echo "$sum  $TMP/$name" | sha256sum -c -s || die "SHA-256 у $name не совпал — файл повреждён или подменён"
		ok "$name скачан, сумма сошлась"
		files="$files $TMP/$name"
	fi
fi

if [ "$want_ui" = 1 ]; then
	say "Панель SteerUI"
	fetch "$UI_RAW/VERSION" "$TMP/VERSION" || die "не удалось узнать версию SteerUI"
	uv=$(tr -d ' \r\n' < "$TMP/VERSION")
	case "$uv" in [0-9]*.*-r[0-9]*) ;; *) die "странная версия SteerUI: $uv" ;; esac
	if [ "$PM" = apk ]; then uname="luci-app-steer-$uv.apk"; else uname="luci-app-steer_${uv}_all.ipk"; fi
	have=$(installed_ver luci-app-steer)
	if [ "$check" = 0 ] && [ "$have" = "$uv" ]; then
		ok "уже стоит $uv — оставляю"
	else
		fetch "$UI_RAW/SHA256SUMS" "$TMP/SUMS" || die "не скачались суммы SteerUI"
		fetch "$UI_RAW/$uname" "$TMP/$uname" || die "не скачался $uname"
		sum=$(awk -v f="$uname" '$2==f {print $1}' "$TMP/SUMS")
		[ -n "$sum" ] && echo "$sum  $TMP/$uname" | sha256sum -c -s || die "SHA-256 у $uname не совпал"
		ok "$uname скачан, сумма сошлась"
		files="$files $TMP/$uname"
	fi
fi

if [ "$check" = 1 ]; then
	say "Проверка: всё скачалось и сошлось, ничего не устанавливаю"
	exit 0
fi
if [ -z "$files" ]; then
	say "Всё уже установлено"
else
	if [ "$yes" = 0 ] && [ -t 0 ]; then
		printf "\nУстановить:%s\nПродолжить? [Y/n] " "$(for f in $files; do printf ' %s' "${f##*/}"; done)"
		read -r ans || ans=y
		case "$ans" in n|N|no|нет) die "отменено" ;; esac
	fi
	say "Обновляю список пакетов (для зависимостей)"
	$PM update >/dev/null 2>&1 || warn "список пакетов не обновился — если установка споткнётся, проверьте интернет на роутере"
	say "Устанавливаю"
	# shellcheck disable=SC2086
	if [ "$PM" = apk ]; then apk add --allow-untrusted $files || die "apk не смог установить пакеты"
	else opkg install $files || die "opkg не смог установить пакеты"; fi
	ok "пакеты установлены"
fi

# Прежняя панель splify2: пока она стоит, SteerUI только показывает (две панели не пишут одну спеку).
# Удаление пакета splify2 настройки не трогает: спека, списки и подписки лежат в /etc/steer и остаются.
if [ "$want_ui" = 1 ] && [ -n "$(installed_ver splify2)" ]; then
	say "Найдена прежняя панель splify2 $(installed_ver splify2)"
	drop=0
	if [ "$yes" = 1 ]; then drop=1
	elif [ -t 0 ]; then
		printf "Убрать её, чтобы SteerUI управлял ядром? Правила, списки и подписки останутся. [Y/n] "
		read -r ans || ans=y
		case "$ans" in n|N|no|нет) ;; *) drop=1 ;; esac
	fi
	if [ "$drop" = 1 ]; then
		if [ "$PM" = apk ]; then apk del splify2 >/dev/null 2>&1; else opkg remove splify2 >/dev/null 2>&1; fi
		if [ -z "$(installed_ver splify2)" ]; then
			ok "splify2 убран, настройки на месте"
			# Задача обновления списков splify2 вела в его программу: без пакета она только сыпала бы ошибками.
			if [ -f /etc/crontabs/root ] && grep -q '^# splify2-plugins begin' /etc/crontabs/root; then
				sed -i '/^# splify2-plugins begin$/,/^# splify2-plugins end$/d' /etc/crontabs/root
				/etc/init.d/cron restart >/dev/null 2>&1 || true
			fi
		else warn "splify2 не удалился — SteerUI пока будет только показывать"; fi
	else
		warn "splify2 оставлен: SteerUI будет только показывать, пока он стоит"
	fi
fi

say "Перечитываю панель LuCI"
/etc/init.d/rpcd reload >/dev/null 2>&1 || true
rm -f /tmp/luci-indexcache* /tmp/luci-modulecache/* 2>/dev/null || true

v=$(steer version 2>/dev/null | head -n1 || true)
[ -n "$v" ] && ok "$v"
[ -n "$(installed_ver luci-app-steer)" ] && ok "SteerUI $(installed_ver luci-app-steer)"
ip=$(uci -q get network.lan.ipaddr | cut -d/ -f1)
printf "\n${G}Готово.${N} Откройте http://%s/ → «Службы» → «SteerUI».\n" "${ip:-192.168.1.1}"
printf "Плагин xsteer ставится там же: «Настройки» → «Плагины ядра».\n"
