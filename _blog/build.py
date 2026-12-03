#!/usr/bin/env python3
"""Builds the blog pages of artifyapp.com from the sources in _blog/posts/.

    python3 _blog/build.py           write the pages, the latest-posts list in index.html and sitemap.xml
    python3 _blog/build.py --check   fail if the committed pages differ from the sources
    python3 _blog/build.py --drafts --out DIR   write the pages, drafts included, into DIR to look at them

A post whose post.json says "draft": true is left out of the site until that line is removed.

A post is a folder _blog/posts/<slug>/ holding post.json (what every language shares:
date, images, download link) and one <lang>.html per language. A language file starts
with an HTML comment holding a JSON object (title, deck, ...) and the article body follows.
When the images carry text, a language file sets its own "hero", "gallery" and "kit" in
that object, and they replace the ones in post.json for that language.

English lives at /blog/ and /blog/<slug>/, every other language at /blog/<lang>/ and
/blog/<lang>/<slug>/. The folder name starts with "_" so GitHub Pages does not publish it.
"""
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = Path(__file__).resolve().parent / "posts"
SITE = "https://artifyapp.com"
CONTACT = "contact@artifyapp.com"
HOME_START, HOME_END = "<!-- blog:start -->", "<!-- blog:end -->"
HOME_LATEST = 3

# Google Analytics (property "artifyapp.com"). index.html carries the same tag by hand.
ANALYTICS_ID = "G-2F2W55950Q"
ANALYTICS = f"""<script async src="https://www.googletagmanager.com/gtag/js?id={ANALYTICS_ID}"></script>
<script>
window.dataLayer = window.dataLayer || [];
function gtag(){{dataLayer.push(arguments);}}
gtag('js', new Date());
gtag('config', '{ANALYTICS_ID}');
</script>"""

# Order here is the order of the language links.
LANGS = {
    "en": {
        "name": "English", "tag": "en", "og": "en_US",
        "months": ["January", "February", "March", "April", "May", "June", "July", "August",
                   "September", "October", "November", "December"],
        "date": "{month} {d}, {y}",
        "apps": "Apps", "blog": "Blog", "contact": "Contact",
        "blog_title": "Artify Blog", "blog_h1": "News from Artify",
        "blog_intro": "App launches and updates. Every post is free to republish.",
        "languages": "Languages", "facts": "App details", "about": "About Artify",
        "press": "For press and bloggers",
        "press_note": "You may republish the text and images on this page, in full or in part, with or without changes. No permission needed.",
        "copy_text": "Copy text", "copy_rich": "Copy with formatting", "copied": "Copied",
        "kit": "Download images (ZIP)", "press_contact": "Press contact",
        "all_posts": "All posts", "feed": "Feed", "privacy": "Privacy policies", "get": "Get it on {store}",
    },
    "ko": {
        "name": "한국어", "tag": "ko", "og": "ko_KR",
        "date": "{y}년 {m}월 {d}일",
        "apps": "앱", "blog": "블로그", "contact": "문의",
        "blog_title": "아티파이 블로그", "blog_h1": "아티파이 소식",
        "blog_intro": "앱 출시와 업데이트 소식입니다. 모든 글은 자유롭게 옮겨 실을 수 있습니다.",
        "languages": "언어", "facts": "앱 정보", "about": "아티파이 소개",
        "press": "기사 · 블로그에 옮겨 싣기",
        "press_note": "이 페이지의 글과 이미지는 전부 또는 일부를, 고쳐서도 자유롭게 옮겨 실을 수 있습니다. 따로 허락받지 않아도 됩니다.",
        "copy_text": "글 복사", "copy_rich": "서식 포함 복사", "copied": "복사했습니다",
        "kit": "이미지 내려받기 (ZIP)", "press_contact": "보도 문의",
        "all_posts": "전체 글", "feed": "피드", "privacy": "개인정보 처리방침", "get": "{store}에서 받기",
    },
    "pt-br": {
        "name": "Português", "tag": "pt-BR", "og": "pt_BR",
        "months": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
                   "setembro", "outubro", "novembro", "dezembro"],
        "date": "{d} de {month} de {y}",
        "apps": "Apps", "blog": "Blog", "contact": "Contato",
        "blog_title": "Blog da Artify", "blog_h1": "Novidades da Artify",
        "blog_intro": "Lançamentos e atualizações dos nossos apps. Todos os textos podem ser reproduzidos livremente.",
        "languages": "Idiomas", "facts": "Ficha do app", "about": "Sobre a Artify",
        "press": "Para imprensa e blogs",
        "press_note": "O texto e as imagens desta página podem ser reproduzidos livremente, no todo ou em parte, com ou sem alterações. Não é preciso pedir autorização.",
        "copy_text": "Copiar texto", "copy_rich": "Copiar com formatação", "copied": "Copiado",
        "kit": "Baixar imagens (ZIP)", "press_contact": "Contato para a imprensa",
        "all_posts": "Todos os textos", "feed": "Feed", "privacy": "Políticas de privacidade", "get": "Baixar na {store}",
    },
    "ja": {
        "name": "日本語", "tag": "ja", "og": "ja_JP",
        "date": "{y}年{m}月{d}日",
        "apps": "アプリ", "blog": "ブログ", "contact": "お問い合わせ",
        "blog_title": "Artify ブログ", "blog_h1": "Artify からのお知らせ",
        "blog_intro": "アプリのリリースとアップデートのお知らせです。記事はすべて自由に転載できます。",
        "languages": "言語", "facts": "アプリ情報", "about": "Artify について",
        "press": "メディア・ブログ向け",
        "press_note": "このページの文章と画像は、全部または一部を、改変の有無にかかわらず自由に転載できます。許可は不要です。",
        "copy_text": "テキストをコピー", "copy_rich": "書式付きでコピー", "copied": "コピーしました",
        "kit": "画像をダウンロード (ZIP)", "press_contact": "報道関係のお問い合わせ",
        "all_posts": "記事一覧", "feed": "フィード", "privacy": "プライバシーポリシー", "get": "{store}で入手",
    },
    "es": {
        "name": "Español", "tag": "es", "og": "es_ES",
        "months": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                   "septiembre", "octubre", "noviembre", "diciembre"],
        "date": "{d} de {month} de {y}",
        "apps": "Apps", "blog": "Blog", "contact": "Contacto",
        "blog_title": "Blog de Artify", "blog_h1": "Novedades de Artify",
        "blog_intro": "Lanzamientos y actualizaciones de nuestras apps. Todos los textos se pueden reproducir libremente.",
        "languages": "Idiomas", "facts": "Ficha de la app", "about": "Acerca de Artify",
        "press": "Para prensa y blogs",
        "press_note": "El texto y las imágenes de esta página se pueden reproducir libremente, en todo o en parte, con o sin cambios. No hace falta pedir permiso.",
        "copy_text": "Copiar texto", "copy_rich": "Copiar con formato", "copied": "Copiado",
        "kit": "Descargar imágenes (ZIP)", "press_contact": "Contacto de prensa",
        "all_posts": "Todos los textos", "feed": "Feed", "privacy": "Políticas de privacidad", "get": "Descargar en {store}",
    },
}

LANG_KEYS = ["kicker", "title", "deck", "description", "hero_alt", "captions", "facts", "about"]
POST_KEYS = ["date", "stores"]  # stores: [[store name, link], ...], one download button each
PER_LANG = ["hero", "gallery", "kit"]  # from post.json unless the language file sets its own

PRIVACY = [("/ccc_privacy.html", "Cotton Candy Camera"), ("/mcare-privacy.html", "Pill Reminder Max"),
           ("/sungong-timer-privacy.html", "Solid Study"), ("/tela-fofa-privacy.html", "Tela Fofa")]

ARROW = ('<svg viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
         'stroke-linejoin="round" aria-hidden="true"><path d="M3 9l6-6M4 3h5v5"/></svg>')


def esc(text):
    return html.escape(text, quote=True)


def fail(message):
    sys.exit("_blog/build.py: " + message)


def blog_url(lang, slug=None):
    base = "/blog/" if lang == "en" else f"/blog/{lang}/"
    return base + (slug + "/" if slug else "")


def long_date(lang, date):
    y, m, d = (int(part) for part in date.split("-"))
    months = LANGS[lang].get("months")
    return LANGS[lang]["date"].format(y=y, m=m, d=d, month=months[m - 1] if months else "")


class PlainText(HTMLParser):
    """The article body as plain text, for pasting into an email or an editor without formatting."""
    BLOCKS = {"p", "h2", "h3", "ul", "ol", "blockquote"}

    def __init__(self):
        super().__init__()
        self.out, self.href = [], None

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCKS or tag == "li":
            self.out.append("\n\n" if tag in self.BLOCKS else "\n")
        if tag == "li":
            self.out.append("• ")
        if tag == "br":
            self.out.append("\n")
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.link_start = len(self.out)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            shown = "".join(self.out[self.link_start:]).strip()
            if self.href.startswith("http") and self.href != shown:
                self.out.append(f" ({self.href})")
            self.href = None

    def handle_data(self, data):
        self.out.append(re.sub(r"\s+", " ", data))


def plain(fragment):
    parser = PlainText()
    parser.feed(fragment)
    text = "".join(parser.out)
    lines = [line.strip() for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def load_posts(drafts):
    posts = []
    for folder in sorted(POSTS.iterdir()):
        if not folder.is_dir():
            continue
        post = json.loads((folder / "post.json").read_text(encoding="utf-8"))
        if post.get("draft") and not drafts:
            continue
        missing = [key for key in POST_KEYS if key not in post]
        if missing:
            fail(f"{folder.name}/post.json is missing {missing}")
        post["slug"] = folder.name
        post["langs"] = {}
        for lang in LANGS:
            source = folder / f"{lang}.html"
            if not source.exists():
                continue
            match = re.match(r"\s*<!--(.*?)-->\s*(.*)", source.read_text(encoding="utf-8"), re.S)
            if not match:
                fail(f"{source} must start with an HTML comment holding the JSON header")
            head = json.loads(match.group(1))
            missing = [key for key in LANG_KEYS if key not in head]
            if missing:
                fail(f"{source} header is missing {missing}")
            for key in PER_LANG:
                head.setdefault(key, post.get(key))
                if head[key] is None:
                    fail(f"{source}: \"{key}\" is set neither in its header nor in post.json")
            if len(head["captions"]) != len(head["gallery"]):
                fail(f"{source} has {len(head['captions'])} captions for {len(head['gallery'])} gallery images")
            head["body"] = match.group(2).strip()
            post["langs"][lang] = head
        unknown = [p.stem for p in folder.glob("*.html") if p.stem not in LANGS]
        if unknown:
            fail(f"{folder.name} has files for unknown languages {unknown}")
        if not post["langs"]:
            fail(f"{folder.name} has no language file")
        posts.append(post)
    return sorted(posts, key=lambda post: (post["date"], post["slug"]), reverse=True)


def page_shell(lang, title, description, canonical, head_extra, main):
    t = LANGS[lang]
    privacy = "".join(f'<li><a href="{href}">{esc(name)}</a></li>' for href, name in PRIVACY)
    return f"""<!DOCTYPE html>
<html lang="{t['tag']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{SITE}{canonical}">
<link rel="icon" type="image/png" href="/assets/favicon.png">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b0b0c" media="(prefers-color-scheme: dark)">
{head_extra}
<link rel="alternate" type="application/atom+xml" title="{esc(t['blog_title'])}" href="{blog_url(lang)}feed.xml">
<link rel="stylesheet" href="/assets/blog.css">
{ANALYTICS}
</head>
<body>
<div class="wrap">

  <header class="top">
    <a class="brand" href="/" aria-label="Artify Inc.">
      <img src="/assets/artify-logo.png" alt="" width="40" height="40">
      Artify
    </a>
    <nav>
      <a href="/#apps">{esc(t['apps'])}</a>
      <a href="{blog_url(lang)}">{esc(t['blog'])}</a>
      <a href="/#contact">{esc(t['contact'])}</a>
    </nav>
  </header>

  <main>
{main}
  </main>

  <footer class="bottom">
    <nav aria-label="{esc(t['privacy'])}">
      <p>{esc(t['privacy'])}</p>
      <ul>{privacy}</ul>
    </nav>
    <p>© 2026 Artify Inc.</p>
  </footer>

</div>
<script src="/assets/blog.js" defer></script>
</body>
</html>
"""


def alternates(urls):
    """hreflang links for the same page in other languages; urls maps lang -> path."""
    links = [f'<link rel="alternate" hreflang="{LANGS[lang]["tag"]}" href="{SITE}{url}">' for lang, url in urls.items()]
    default = urls.get("en") or next(iter(urls.values()))
    links.append(f'<link rel="alternate" hreflang="x-default" href="{SITE}{default}">')
    return "\n".join(links)


def lang_links(lang, urls, label):
    if len(urls) < 2:
        return ""
    items = []
    for other, url in urls.items():
        name = esc(LANGS[other]["name"])
        if other == lang:
            items.append(f'<span aria-current="true">{name}</span>')
        else:
            items.append(f'<a href="{url}" hreflang="{LANGS[other]["tag"]}" lang="{LANGS[other]["tag"]}">{name}</a>')
    return f'<nav class="langs" aria-label="{esc(label)}">' + "".join(items) + "</nav>"


def article_page(post, lang):
    t, a = LANGS[lang], post["langs"][lang]
    slug = post["slug"]
    url = blog_url(lang, slug)
    urls = {other: blog_url(other, slug) for other in post["langs"]}
    hero = a["hero"]
    date = long_date(lang, post["date"])
    buttons = "".join(f'<a class="button" href="{link}">{esc(t["get"].format(store=store))} {ARROW}</a>'
                      for store, link in post["stores"])

    facts_html = "".join(f"<div><dt>{esc(label)}</dt><dd>{value}</dd></div>" for label, value in a["facts"])
    gallery = "".join(
        f'<figure><a href="{img["src"]}"><img src="{img["src"]}" alt="{esc(caption)}" width="{img["width"]}" '
        f'height="{img["height"]}" loading="lazy"></a><figcaption>{esc(caption)}</figcaption></figure>'
        for img, caption in zip(a["gallery"], a["captions"]))

    # What the copy buttons put on the clipboard: the whole article as one piece, links absolute.
    facts_text = "\n".join(f"{label}: {plain(value)}" for label, value in a["facts"])
    copy_text = "\n\n".join([
        a["title"], a["deck"], plain(a["body"]), t["facts"] + "\n" + facts_text,
        t["about"] + "\n" + plain(a["about"]), f"{t['press_contact']}: {CONTACT}", SITE + url])
    copy_html = (
        f"<h1>{esc(a['title'])}</h1><p><em>{esc(a['deck'])}</em></p>"
        f'<p><img src="{SITE}{hero["src"]}" alt="{esc(a["hero_alt"])}" width="{hero["width"]}"></p>'
        f"{a['body']}<h2>{esc(t['facts'])}</h2><ul>"
        + "".join(f"<li><strong>{esc(label)}:</strong> {value}</li>" for label, value in a["facts"])
        + f"</ul><h2>{esc(t['about'])}</h2><p>{a['about']}</p>"
        f'<p>{esc(t["press_contact"])}: <a href="mailto:{CONTACT}">{CONTACT}</a></p>')
    copy_json = json.dumps({"text": copy_text, "html": copy_html}, ensure_ascii=False).replace("</", "<\\/")

    schema = json.dumps({
        "@context": "https://schema.org", "@type": "NewsArticle",
        "headline": a["title"], "description": a["description"], "inLanguage": t["tag"],
        "datePublished": post["date"], "dateModified": post.get("updated", post["date"]),
        "image": [SITE + hero["src"]], "mainEntityOfPage": SITE + url,
        "author": {"@type": "Organization", "name": "Artify Inc.", "url": SITE + "/"},
        "publisher": {"@type": "Organization", "name": "Artify Inc.", "url": SITE + "/",
                      "logo": {"@type": "ImageObject", "url": SITE + "/assets/artify-logo.png"}},
    }, ensure_ascii=False).replace("</", "<\\/")

    head = f"""<meta property="og:type" content="article">
<meta property="og:site_name" content="Artify Inc.">
<meta property="og:locale" content="{t['og']}">
<meta property="og:url" content="{SITE}{url}">
<meta property="og:title" content="{esc(a['title'])}">
<meta property="og:description" content="{esc(a['description'])}">
<meta property="og:image" content="{SITE}{hero['src']}">
<meta property="og:image:width" content="{hero['width']}">
<meta property="og:image:height" content="{hero['height']}">
<meta property="article:published_time" content="{post['date']}">
<meta name="twitter:card" content="summary_large_image">
{alternates(urls)}
<script type="application/ld+json">{schema}</script>"""

    main = f"""    <article class="post">
      <p class="kicker">{esc(a['kicker'])} · <time datetime="{post['date']}">{esc(date)}</time></p>
      <h1>{esc(a['title'])}</h1>
      <p class="deck">{esc(a['deck'])}</p>
      {lang_links(lang, urls, t['languages'])}
      <figure class="hero"><img src="{hero['src']}" alt="{esc(a['hero_alt'])}" width="{hero['width']}" height="{hero['height']}"></figure>
      <div class="body">
{a['body']}
      </div>
      <p class="cta">{buttons}</p>
      <div class="gallery">{gallery}</div>
      <section class="facts">
        <h2>{esc(t['facts'])}</h2>
        <dl>{facts_html}</dl>
      </section>
      <section class="about">
        <h2>{esc(t['about'])}</h2>
        <p>{a['about']}</p>
      </section>
    </article>

    <aside class="press">
      <h2>{esc(t['press'])}</h2>
      <p>{esc(t['press_note'])}</p>
      <div class="actions">
        <button type="button" data-copy="text" data-done="{esc(t['copied'])}">{esc(t['copy_text'])}</button>
        <button type="button" data-copy="html" data-done="{esc(t['copied'])}">{esc(t['copy_rich'])}</button>
        <a class="button" href="{a['kit']}" download>{esc(t['kit'])}</a>
      </div>
      <p>{esc(t['press_contact'])}: <a href="mailto:{CONTACT}">{CONTACT}</a></p>
      <script type="application/json" id="press-copy">{copy_json}</script>
    </aside>

    <p class="back"><a href="{blog_url(lang)}">← {esc(t['all_posts'])}</a></p>"""
    return page_shell(lang, f"{a['title']} — Artify", a["description"], url, head, main)


def index_page(lang, posts, index_langs):
    t = LANGS[lang]
    url = blog_url(lang)
    urls = {other: blog_url(other) for other in index_langs}
    items = []
    for post in posts:
        a = post["langs"][lang]
        hero = a["hero"]
        link = blog_url(lang, post["slug"])
        items.append(f"""      <li>
        <a class="card" href="{link}">
          <img src="{hero['src']}" alt="" width="{hero['width']}" height="{hero['height']}" loading="lazy">
          <p class="kicker">{esc(a['kicker'])} · <time datetime="{post['date']}">{esc(long_date(lang, post['date']))}</time></p>
          <h2>{esc(a['title'])}</h2>
          <p class="deck">{esc(a['deck'])}</p>
        </a>
      </li>""")
    head = f"""<meta property="og:type" content="website">
<meta property="og:site_name" content="Artify Inc.">
<meta property="og:locale" content="{t['og']}">
<meta property="og:url" content="{SITE}{url}">
<meta property="og:title" content="{esc(t['blog_title'])}">
<meta property="og:description" content="{esc(t['blog_intro'])}">
<meta property="og:image" content="{SITE}/assets/artify-logo.png">
{alternates(urls)}"""
    main = f"""    <section class="list">
      <h1>{esc(t['blog_h1'])}</h1>
      <p class="deck">{esc(t['blog_intro'])}</p>
      {lang_links(lang, urls, t['languages'])}
      <ul class="posts">
{chr(10).join(items)}
      </ul>
    </section>"""
    return page_shell(lang, f"{t['blog_title']} — Artify Inc.", t["blog_intro"], url, head, main)


def feed(lang, posts):
    t = LANGS[lang]
    url = blog_url(lang)
    updated = max(post.get("updated", post["date"]) for post in posts)
    entries = []
    for post in posts:
        a = post["langs"][lang]
        hero = a["hero"]
        link = SITE + blog_url(lang, post["slug"])
        content = (f'<p><img src="{SITE}{hero["src"]}" alt="{esc(a["hero_alt"])}"></p>' + a["body"])
        entries.append(f"""  <entry>
    <title>{esc(a['title'])}</title>
    <link href="{link}"/>
    <id>{link}</id>
    <published>{post['date']}T00:00:00Z</published>
    <updated>{post.get('updated', post['date'])}T00:00:00Z</updated>
    <summary>{esc(a['deck'])}</summary>
    <content type="html">{esc(content)}</content>
  </entry>""")
    return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="{t['tag']}">
  <title>{esc(t['blog_title'])}</title>
  <link href="{SITE}{url}"/>
  <link rel="self" href="{SITE}{url}feed.xml"/>
  <id>{SITE}{url}</id>
  <updated>{updated}T00:00:00Z</updated>
  <author><name>Artify Inc.</name></author>
{chr(10).join(entries)}
</feed>
"""


def home_page(posts):
    """index.html with its latest-posts list replaced; the rest of the page is hand-written."""
    source = (ROOT / "index.html").read_text(encoding="utf-8")
    if source.count(HOME_START) != 1 or source.count(HOME_END) != 1:
        fail(f"index.html must contain {HOME_START} and {HOME_END} once each")
    items = []
    for post in [post for post in posts if "en" in post["langs"]][:HOME_LATEST]:
        a = post["langs"]["en"]
        items.append(f"""        <li>
          <a href="{blog_url('en', post['slug'])}">
            <time datetime="{post['date']}">{esc(long_date('en', post['date']))}</time>
            <span>{esc(a['title'])}</span>
          </a>
        </li>""")
    before, rest = source.split(HOME_START)
    after = rest.split(HOME_END)[1]
    return before + HOME_START + "\n" + "\n".join(items) + "\n        " + HOME_END + after


def sitemap(posts, index_langs):
    """Every page of the site, for search engines: the home page, the blog and the privacy policies."""
    urls = [("/", None)] + [(blog_url(lang), None) for lang in index_langs]
    for post in posts:
        urls += [(blog_url(lang, post["slug"]), post.get("updated", post["date"])) for lang in post["langs"]]
    urls += [(href, None) for href, _ in PRIVACY]
    entries = "".join(
        f"  <url><loc>{SITE}{path}</loc>" + (f"<lastmod>{date}</lastmod>" if date else "") + "</url>\n"
        for path, date in urls)
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + entries + "</urlset>\n")


def check_links(pages):
    """Every local file a generated page points at must exist, on disk or among the generated pages."""
    for path, content in pages.items():
        if not path.endswith(".html"):
            continue
        for target in re.findall(r'(?:href|src)="(/[^"#]*)', content):
            relative = target.lstrip("/")
            if relative.endswith("/") or relative == "":
                relative += "index.html"
            if relative not in pages and not (ROOT / relative).is_file():
                fail(f"{path} points at {target}, which does not exist")


def build(drafts=False):
    posts = load_posts(drafts)
    pages = {}
    index_langs = [lang for lang in LANGS if any(lang in post["langs"] for post in posts)]
    for lang in index_langs:
        mine = [post for post in posts if lang in post["langs"]]
        base = blog_url(lang).lstrip("/")
        pages[base + "index.html"] = index_page(lang, mine, index_langs)
        pages[base + "feed.xml"] = feed(lang, mine)
        for post in mine:
            pages[base + post["slug"] + "/index.html"] = article_page(post, lang)
    pages["index.html"] = home_page(posts)
    pages["sitemap.xml"] = sitemap(posts, index_langs)
    check_links(pages)
    return pages


def main():
    out = Path(sys.argv[sys.argv.index("--out") + 1]).resolve() if "--out" in sys.argv else ROOT
    pages = build(drafts="--drafts" in sys.argv)
    if "--drafts" in sys.argv and out == ROOT:
        fail("--drafts needs --out DIR, so that drafts are not written into the site")
    if "--check" in sys.argv:
        stale = [path for path, content in pages.items()
                 if not (ROOT / path).is_file() or (ROOT / path).read_text(encoding="utf-8") != content]
        expected = {path for path in pages if path.startswith("blog/")}
        on_disk = {str(p.relative_to(ROOT)) for p in (ROOT / "blog").rglob("*") if p.is_file()} if (ROOT / "blog").is_dir() else set()
        extra = sorted(on_disk - expected)
        if stale or extra:
            fail(f"pages are out of date; run python3 _blog/build.py (stale: {stale}, not from a source: {extra})")
        print(f"{len(pages)} pages up to date")
        return
    for path, content in pages.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    print(f"wrote {len(pages)} pages to {out}")


if __name__ == "__main__":
    main()
