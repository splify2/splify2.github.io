"""Проверка ссылок статического сайта с необязательным обходом внешних адресов."""

import argparse
import json
import re
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.ids = set()
        self.urls = []
        self.errors = []
        self.feed((ROOT / path).read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        ident = data.get("id")
        if ident:
            if ident in self.ids:
                self.errors.append(f"{self.path} — повтор id={ident}")
            self.ids.add(ident)
        for key in ("href", "src", "srcset", "poster", "action"):
            if key in data:
                self.urls.append(data[key])
        if tag == "img" and not {"alt", "width", "height"} <= data.keys():
            self.errors.append(f'{self.path} — проверьте атрибуты {data.get("src")}')
        if data.get("http-equiv") == "refresh":
            self.urls.append(data["content"].split("url=", 1)[1])
        if "data-shot" in data:
            self.urls.append(data["href"].replace("-light.png", "-dark.png"))


def external_error(url):
    for delay in (0, 1, 3):
        time.sleep(delay)
        try:
            request = Request(url, headers={"User-Agent": "SteerDocs/1.0"})
            with urlopen(request, timeout=25) as response:
                if 200 <= response.status < 300:
                    return None
                error = str(response.status)
        except OSError as exc:
            error = str(exc)
    return error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--external", action="store_true", help="проверить внешние ссылки по HTTP")
    args = parser.parse_args()
    pages = {}
    refs = defaultdict(set)
    problems = []
    for path in sorted(ROOT.rglob("*.html")):
        name = path.relative_to(ROOT)
        if name.parts[0] == "_site":
            continue
        page = pages[name] = Page(name)
        problems.extend(page.errors)
        for ref in page.urls:
            refs[urljoin("/" + name.as_posix(), ref)].add(str(name))
    css = (ROOT / "assets/site.css").read_text(encoding="utf-8")
    for ref in re.findall(r"url\(([^)]+)\)", css):
        refs[urljoin("/assets/site.css", ref.strip("\"'"))].add("assets/site.css")
    for row in json.loads((ROOT / "docs/search.json").read_text(encoding="utf-8")):
        if set(row) != {"url", "title", "section", "heads", "text"}:
            problems.append(f"docs/search.json — неверные поля {sorted(row)}")
        refs[row["url"]].add("docs/search.json")
        for ident, _ in row["heads"]:
            refs[f'{row["url"]}#{ident}'].add("docs/search.json")

    remote = []
    for url, sources in refs.items():
        parsed = urlsplit(url)
        if parsed.scheme == "https":
            remote.append(url)
            continue
        name = Path(unquote(parsed.path).lstrip("/"))
        if (ROOT / name).is_dir():
            name /= "index.html"
        if parsed.netloc or parsed.scheme or not (ROOT / name).is_file():
            problems.append(f"{url} — неверный путь в {sorted(sources)}")
        elif parsed.fragment:
            if name not in pages:
                pages[name] = Page(name)
            if unquote(parsed.fragment) not in pages[name].ids:
                problems.append(f"{url} — нет такого якоря, см. {sorted(sources)}")

    # Страница без входящих ссылок (кроме поиска и самой себя) недоступна из навигации.
    linked = {Path(unquote(urlsplit(u).path).lstrip("/")) / "index.html" if u.endswith("/") else Path(unquote(urlsplit(u).path).lstrip("/"))
              for u, src in refs.items() if not urlsplit(u).scheme and src - {"docs/search.json"}}
    for name in pages:
        if name.name == "index.html" and name not in linked and name.parts[0] not in ("_site",) and str(name) not in ("index.html", "404.html"):
            if "http-equiv=\"refresh\"" not in (ROOT / name).read_text(encoding="utf-8"):
                problems.append(f"/{name.parent.as_posix()}/ — на страницу нет ссылок")

    print(f"Локальных адресов {len(refs) - len(remote)}, внешних {len(remote)}.")
    if args.external:
        with ThreadPoolExecutor(max_workers=5) as pool:
            for url, error in zip(remote, pool.map(external_error, remote)):
                if error:
                    problems.append(f"{url} — {error}, см. {sorted(refs[url])}")
    if problems:
        raise SystemExit("\n".join(problems))
    print("Ошибок в проверенных ссылках нет.")


if __name__ == "__main__":
    main()
