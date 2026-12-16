#!/usr/bin/env python3
"""Собирает раздел /docs/ сайта из Markdown.

Источники: content/docs/*.md этого репозитория и файлы соседних клонов
репозиториев splify2 (по умолчанию ../<repo>). Результат — статические
страницы docs/**/index.html и docs/search.json. Только стандартная
библиотека Python.

    python3 tools/build_docs.py [--src ..]
"""
import argparse, html, json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GH = 'https://github.com/splify2'

# (раздел, [(адрес, источник, заголовок в меню)])
# Источник: "site:<file>" — content/docs, "<repo>:<path>" — соседний клон.
NAV = [
    ('Начало', [
        ('/docs/', 'site:index.md', 'Обзор'),
        ('/docs/quickstart/', 'site:quickstart.md', 'Быстрый старт'),
        ('/docs/install/', 'site:install.md', 'Установка'),
    ]),
    ('SteerUI', [
        ('/docs/steerui/', 'luci-app-steer:README.md', 'SteerUI'),
        ('/docs/steerui/guide/', 'luci-app-steer:docs/guide.md', 'Разделы панели'),
        ('/docs/mobile/', 'site:mobile.md', 'SteerUI Mobile'),
    ]),
    ('Подключения', [
        ('/docs/protocols/vless/', 'steer:docs/vless.md', 'VLESS и Reality'),
        ('/docs/protocols/hysteria2/', 'steer:docs/hysteria2.md', 'Hysteria2'),
        ('/docs/protocols/hysteria2-options/', 'steer:docs/hysteria2-options.md', 'Параметры Hysteria2'),
        ('/docs/protocols/amnezia/', 'steer:docs/amnezia.md', 'WireGuard и AmneziaWG'),
        ('/docs/protocols/warp/', 'steer:docs/warp.md', 'WARP'),
        ('/docs/protocols/proxy/', 'steer:docs/proxy.md', 'Trojan, Shadowsocks, SOCKS'),
        ('/docs/protocols/xsteer/', 'steer:docs/xsteer.md', 'xsteer на роутере'),
    ]),
    ('Steer', [
        ('/docs/steer/', 'steer:docs/guide.md', 'Руководство'),
        ('/docs/steer/spec-v2/', 'steer:docs/spec-v2.md', 'Спека v2'),
        ('/docs/steer/errors/', 'steer:docs/errors.md', 'Коды ошибок'),
        ('/docs/steer/recheck/', 'steer:docs/recheck.md', 'ReCheck'),
        ('/docs/steer/ctl/', 'steer:docs/ctl.md', 'Управляющий сокет'),
        ('/docs/steer/architecture/', 'steer:docs/architecture.md', 'Устройство'),
        ('/docs/steer/contract-v1/', 'steer:docs/contract-v1.md', 'Спека v1'),
    ]),
    ('Плагины и списки', [
        ('/docs/plugins/', 'plugins:README.md', 'Каталог плагинов'),
        ('/docs/lists/', 'splify2-lists:README.md', 'Списки доменов'),
        ('/docs/connector/', 'steer-box-connector:README.md', 'podkop и forkop'),
        ('/docs/sdk/', 'plugin-sdk:README.md', 'SDK плагинов'),
        ('/docs/sdk/guide/', 'plugin-sdk:docs/guide.md', 'Как написать плагин'),
        ('/docs/sdk/manifest/', 'plugin-sdk:docs/manifest.md', 'Манифест plugin.json'),
        ('/docs/sdk/steer-api/', 'plugin-sdk:docs/steer-api.md', 'steer-api'),
    ]),
    ('Сеть xsteer', [
        ('/docs/xsteer/', 'xsteer:README.md', 'xsteer'),
        ('/docs/xsteer/deploy/', 'xsteer:docs/node.md', 'Своя нода'),
        ('/docs/xsteer/windows/', 'xsteer:docs/windows-app.md', 'Клиент для Windows'),
        ('/docs/xsteer/detect/', 'xsteer:docs/detect.md', 'Отличия от TLS'),
        ('/docs/xsteer/protocol/', 'xsteer:docs/protocol.md', 'Протокол xsteer 2'),
    ]),
    ('Помощь', [
        ('/docs/help/', 'site:help.md', 'Диагностика и вопросы'),
    ]),
]

# Старые адреса, у которых нет своей страницы: редирект на точную замену.
REDIRECTS = {
    '/docs/overview/': '/docs/',
    '/docs/how-it-works/': '/docs/steer/architecture/',
    '/docs/protocols/': '/docs/protocols/vless/',
    '/docs/splify2/': '/transition/',
    '/docs/splify2/rpcd-api/': '/transition/',
    '/docs/splify2/telemetry/': '/transition/',
    '/docs/steer/server/': '/docs/xsteer/deploy/',
}

PAGES = [p for _, items in NAV for p in items]


def slug(text):
    s = re.sub(r'<[^>]+>', '', text).strip().lower()
    s = re.sub(r'[^\w\- ]', '', s, flags=re.U)
    return s.replace(' ', '-')


# ---------- Markdown ----------

class MD:
    def __init__(self, src_url, link_map):
        self.src_url = src_url      # (repo, path) для относительных ссылок
        self.link_map = link_map
        self.toc = []
        self.ids = {}
        self.text = []

    def uid(self, s):
        base = slug(s) or 'r'
        n = self.ids.get(base, 0)
        self.ids[base] = n + 1
        return base if n == 0 else f'{base}-{n}'

    def link(self, url):
        if re.match(r'^[a-z][a-z0-9+.-]*:', url) or url.startswith('//'):
            return url
        if url.startswith('#'):
            return url
        repo, path = self.src_url
        if repo == 'site':
            return url
        target, _, frag = url.partition('#')
        base = os.path.dirname(path)
        full = os.path.normpath(os.path.join(base, target)) if target else path
        key = f'{repo}:{full}'
        if key in self.link_map:
            return self.link_map[key] + (f'#{frag}' if frag else '')
        kind = 'tree' if not os.path.splitext(full)[1] else 'blob'
        return f'{GH}/{repo}/{kind}/{BRANCH.get(repo, "main")}/{full}' + (f'#{frag}' if frag else '')

    def img(self, url):
        if re.match(r'^[a-z]+:', url) or url.startswith('/'):
            return url
        repo, path = self.src_url
        full = os.path.normpath(os.path.join(os.path.dirname(path), url))
        if (ROOT / 'assets/img/shots' / os.path.basename(full)).exists():
            return '/assets/img/shots/' + os.path.basename(full)
        if os.path.basename(full).startswith('donate-'):
            return '/assets/img/' + os.path.basename(full)
        return f'https://raw.githubusercontent.com/splify2/{repo}/{BRANCH.get(repo, "main")}/{full}'

    def raw_img(self, tag):
        if not tag.startswith('<img'):
            return tag
        tag = re.sub(r'src="([^"]+)"', lambda m: f'src="{html.escape(self.img(m.group(1)))}"', tag)
        if 'loading=' not in tag:
            tag = tag.replace('<img', '<img loading="lazy"', 1)
        return tag

    def inline(self, s):
        out, i = [], 0
        codes = []
        def keep(m):
            codes.append('<code>' + html.escape(m.group(1)) + '</code>')
            return f'\x00{len(codes)-1}\x00'
        s = re.sub(r'`([^`]+)`', keep, s)
        raw_html = []
        def keep_html(m):
            raw_html.append(self.raw_img(m.group(0)))
            return f'\x01{len(raw_html)-1}\x01'
        s = re.sub(r'</?(?:br|kbd|sub|sup|img|details|summary|b|i|code|a)\b[^>]*>', keep_html, s)
        s = html.escape(s, quote=False)
        s = re.sub(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)',
                   lambda m: f'<img src="{html.escape(self.img(m.group(2)))}" alt="{m.group(1)}" loading="lazy">', s)
        def a(m):
            text, url = m.group(1), html.unescape(m.group(2))
            href = self.link(url)
            ext = href.startswith('http') and 'splify2.github.io' not in href
            mark = ' <svg class="icon ext" aria-hidden="true"><use href="/assets/icons.svg#out"/></svg>' if ext else ''
            return f'<a href="{html.escape(href)}">{text}{mark}</a>'
        s = re.sub(r'\[((?:[^\[\]]|\[[^\]]*\])+)\]\(([^)\s]+)(?:\s+"[^"]*")?\)', a, s)
        s = re.sub(r'(?<![\w"=/])(https?://[^\s<)]+[^\s<).,;:])', r'<a href="\1">\1</a>', s)
        s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
        s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', s)
        s = re.sub(r'\x01(\d+)\x01', lambda m: raw_html[int(m.group(1))], s)
        s = re.sub(r'\x00(\d+)\x00', lambda m: codes[int(m.group(1))], s)
        return s

    def render(self, text):
        text = re.sub(r'\n## Поддержать проект\n.*?(?=\n## |\Z)',
                      '\n## Поддержать проект\n\nКак поддержать разработку: [CloudTips, Bitcoin, TON, USDT, Ethereum](/support/).\n',
                      text, flags=re.S)
        lines = text.replace('\t', '    ').split('\n')
        out, i, n = [], 0, len(lines)
        para = []

        def flush():
            if para:
                t = ' '.join(x.strip() for x in para)
                out.append(f'<p>{self.inline(t)}</p>')
                self.text.append(re.sub(r'<[^>]+>', '', t))
                para.clear()

        while i < n:
            line = lines[i]
            st = line.strip()
            m = re.match(r'^(\s*)(```+|~~~+)\s*([\w+-]*)', line)
            if m:
                flush()
                fence, lang = m.group(2), m.group(3)
                i += 1
                body = []
                while i < n and not lines[i].strip().startswith(fence):
                    body.append(lines[i][len(m.group(1)):] if lines[i].startswith(m.group(1)) else lines[i])
                    i += 1
                i += 1
                code = html.escape('\n'.join(body))
                out.append(f'<div class="snippet"><pre><code{f" data-lang={chr(34)}{lang}{chr(34)}" if lang else ""}>{code}</code></pre><button class="copy" type="button" aria-label="Скопировать"><svg class="icon" aria-hidden="true"><use href="/assets/icons.svg#copy"/></svg></button></div>')
                continue
            if not st:
                flush(); i += 1; continue
            m = re.match(r'^(#{1,6})\s+(.*?)\s*#*$', st)
            if m:
                flush()
                lvl = len(m.group(1))
                title = m.group(2)
                if lvl == 1:
                    self.title = re.sub(r'<[^>]+>', '', self.inline(title))
                    i += 1; continue
                ident = self.uid(re.sub(r'`', '', title))
                inner = self.inline(title)
                if lvl in (2, 3):
                    self.toc.append((lvl, ident, re.sub(r'<[^>]+>', '', inner)))
                self.text.append(re.sub(r'<[^>]+>', '', inner))
                out.append(f'<h{lvl} id="{ident}"><a class="anchor" href="#{ident}" aria-hidden="true">#</a>{inner}</h{lvl}>')
                i += 1; continue
            if re.match(r'^(-{3,}|\*{3,}|_{3,})$', st):
                flush(); out.append('<hr>'); i += 1; continue
            if st.startswith('|') and i + 1 < n and re.match(r'^\s*\|?\s*:?-{2,}', lines[i + 1]):
                flush()
                def cells(row):
                    row = row.strip().strip('|')
                    parts, cur, code = [], '', False
                    for ch in row:
                        if ch == '`': code = not code
                        if ch == '|' and not code and not cur.endswith('\\'):
                            parts.append(cur); cur = ''
                        else:
                            cur += ch
                    parts.append(cur)
                    return [c.strip().replace('\\|', '|') for c in parts]
                head = cells(st)
                i += 2
                rows = []
                while i < n and lines[i].strip().startswith('|'):
                    rows.append(cells(lines[i])); i += 1
                t = '<div class="table"><table><thead><tr>' + ''.join(f'<th>{self.inline(c)}</th>' for c in head) + '</tr></thead><tbody>'
                for r in rows:
                    t += '<tr>' + ''.join(f'<td>{self.inline(c)}</td>' for c in r) + '</tr>'
                    self.text.append(' '.join(r))
                out.append(t + '</tbody></table></div>')
                continue
            if st.startswith('>'):
                flush()
                body = []
                while i < n and lines[i].strip().startswith('>'):
                    body.append(re.sub(r'^\s*>\s?', '', lines[i])); i += 1
                out.append('<blockquote>' + MDsub(self).render('\n'.join(body)) + '</blockquote>')
                continue
            m = re.match(r'^(\s*)([-*+]|\d+[.)])\s+', line)
            if m:
                flush()
                out.append(self.list_block(lines, i))
                i = self._end
                continue
            if re.match(r'^<(details|summary|/details|div|/div|img|p|/p|picture|/picture|source|br)\b', st):
                flush()
                if st.startswith('<details'):
                    out.append(st.replace('<details>', '<details class="fold">'))
                else:
                    out.append(self.raw_img(st) if st.startswith('<img') else st)
                i += 1; continue
            para.append(line)
            i += 1
        flush()
        return '\n'.join(out)

    def list_block(self, lines, i):
        n = len(lines)
        m = re.match(r'^(\s*)([-*+]|\d+[.)])\s+', lines[i])
        indent = len(m.group(1))
        ordered = m.group(2)[0].isdigit()
        start = int(re.match(r'\d+', m.group(2)).group(0)) if ordered else 1
        items = []
        while i < n:
            line = lines[i]
            m = re.match(r'^(\s*)([-*+]|\d+[.)])\s+(.*)', line)
            if m and len(m.group(1)) == indent:
                items.append([m.group(3)])
                i += 1
                continue
            if not line.strip():
                j = i + 1
                if j < n and lines[j].strip() and (len(lines[j]) - len(lines[j].lstrip())) > indent:
                    items[-1].append('')
                    i += 1
                    continue
                break
            if (len(line) - len(line.lstrip())) > indent or (m is None and not re.match(r'^\s*([-*+]|\d+[.)])\s', line) and items):
                if (len(line) - len(line.lstrip())) <= indent and re.match(r'^\s*(#|\||```|>)', line):
                    break
                items[-1].append(line[indent + 2:] if line.startswith(' ' * (indent + 2)) else line.strip())
                i += 1
                continue
            break
        self._end = i
        tag = 'ol' if ordered else 'ul'
        attr = f' start="{start}"' if ordered and start != 1 else ''
        body = []
        for it in items:
            text = '\n'.join(it)
            if '\n' in text.strip() and re.search(r'\n\s*([-*+]|\d+[.)])\s|\n\s*```|\n\n', text):
                inner = MDsub(self).render(text)
                body.append(f'<li>{inner}</li>')
            else:
                t = ' '.join(x.strip() for x in it)
                self.text.append(t)
                body.append(f'<li>{self.inline(t)}</li>')
        return f'<{tag}{attr}>' + ''.join(body) + f'</{tag}>'


def MDsub(parent):
    sub = MD(parent.src_url, parent.link_map)
    sub.ids = parent.ids
    sub.toc = []
    sub.text = parent.text
    return sub


BRANCH = {}

# ---------- Шаблон ----------

def shell(page_title, description, body, current='/docs/'):
    tpl = (ROOT / 'steerui/index.html').read_text()
    head_end = tpl.index('<main')
    foot_start = tpl.index('<footer')
    head = tpl[:head_end]
    head = re.sub(r'<title>.*?</title>', f'<title>{html.escape(page_title)} · Steer</title>', head)
    head = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{html.escape(description)}">', head)
    head = head.replace('<link rel="stylesheet" href="/assets/site.css">', '<link rel="stylesheet" href="/assets/site.css">\n  <link rel="stylesheet" href="/assets/docs.css">\n  <script src="/assets/docs.js" defer></script>')
    head = head.replace(' aria-current="page" href="/steerui/"', ' href="/steerui/"')
    head = head.replace('<a href="/docs/">Документация</a>', '<a aria-current="page" href="/docs/">Документация</a>', 1)
    return head + body + '\n' + tpl[foot_start:]


def sidebar(current):
    out = ['<nav class="doc-nav" aria-label="Разделы документации">'
           '<div class="doc-search" role="search"><label class="sr" for="doc-q">Поиск по документации</label>'
           '<input id="doc-q" type="search" placeholder="Поиск" autocomplete="off" aria-controls="doc-results">'
           '<ol id="doc-results" hidden></ol></div>'
           '<div class="doc-tree"><button class="tree-toggle" type="button" aria-expanded="false">Разделы</button>']
    for section, items in NAV:
        out.append(f'<p>{section}</p><ul>')
        for url, _, title in items:
            cur = ' aria-current="page"' if url == current else ''
            out.append(f'<li><a href="{url}"{cur}>{html.escape(title)}</a></li>')
        out.append('</ul>')
    out.append('</div></nav>')
    return ''.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=str(ROOT.parent), help='каталог с клонами репозиториев splify2')
    args = ap.parse_args()
    src = Path(args.src)

    link_map = {}
    for url, source, _ in PAGES:
        repo, path = source.split(':', 1)
        link_map[f'{repo}:{os.path.normpath(path)}'] = url
    # Файлы, которые не стали страницами, но на них ссылаются: адрес на сайте.
    link_map['steer:README.md'] = '/steer/'

    for repo in {s.split(':', 1)[0] for _, s, _ in PAGES} - {'site'}:
        try:
            BRANCH[repo] = os.popen(f'git -C {src/repo} symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null').read().strip().split('/')[-1] or 'main'
        except Exception:
            BRANCH[repo] = 'main'

    index = []
    for k, (url, source, menu) in enumerate(PAGES):
        repo, path = source.split(':', 1)
        file = ROOT / 'content/docs' / path if repo == 'site' else src / repo / path
        if not file.exists():
            sys.exit(f'нет источника {source}: {file}')
        text = file.read_text()
        md = MD((repo, path), link_map)
        md.title = menu
        body = md.render(text)
        desc = next((t for t in md.text if len(t) > 40), menu)[:180]
        toc = ''
        if len(md.toc) >= 2:
            toc = '<aside class="doc-toc" aria-label="На этой странице"><p>На странице</p><ul>' + ''.join(
                f'<li class="l{lvl}"><a href="#{i}">{html.escape(t)}</a></li>' for lvl, i, t in md.toc) + '</ul></aside>'
        prev_p = PAGES[k - 1] if k > 0 else None
        next_p = PAGES[k + 1] if k + 1 < len(PAGES) else None
        pager = '<nav class="pager" aria-label="Соседние страницы">'
        pager += f'<a class="prev" href="{prev_p[0]}"><span>Назад</span>{html.escape(prev_p[2])}</a>' if prev_p else '<span></span>'
        pager += f'<a class="next" href="{next_p[0]}"><span>Далее</span>{html.escape(next_p[2])}</a>' if next_p else '<span></span>'
        pager += '</nav>'
        edit = (f'{GH}/splify2.github.io/blob/main/content/docs/{path}' if repo == 'site'
                else f'{GH}/{repo}/blob/{BRANCH.get(repo, "main")}/{path}')
        section = next(s for s, items in NAV if any(u == url for u, _, _ in items))
        main = f'''<main id="main" class="wrap docs">
{sidebar(url)}
<article class="doc">
  <p class="crumbs"><a href="/docs/">Документация</a> · {html.escape(section)}</p>
  <h1>{html.escape(md.title)}</h1>
{body}
  <p class="edit"><a href="{edit}">Исходный текст на GitHub <svg class="icon ext" aria-hidden="true"><use href="/assets/icons.svg#out"/></svg></a></p>
  {pager}
</article>
{toc}
</main>
'''
        out = ROOT / url.strip('/') / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(shell(md.title, desc, main, url))
        # Поиск: по заголовкам разделов страницы.
        index.append({'url': url, 'title': md.title, 'section': section,
                      'heads': [[i, t] for _, i, t in md.toc],
                      'text': ' '.join(md.text)[:4000]})

    for old, new in REDIRECTS.items():
        out = ROOT / old.strip('/') / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0; url={new}"><link rel="canonical" href="{new}"><title>Steer</title></head>
<body><p>Страница переехала: <a href="{new}">{new}</a></p></body></html>
''')
    (ROOT / 'docs/search.json').write_text(json.dumps(index, ensure_ascii=False, separators=(',', ':')))
    print(f'страниц {len(PAGES)}, редиректов {len(REDIRECTS)}')


if __name__ == '__main__':
    main()
