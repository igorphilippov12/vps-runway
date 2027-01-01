"""Build the bilingual, crawlable landing pages from docs/index.html."""
import json
from traffic_page import traffic_page
import re
from html import escape, unescape
from pathlib import Path

DOCS = Path(__file__).resolve().parent / 'docs'
SITE = 'https://igorphilippov12.github.io/vps-runway/'
REPO = 'https://github.com/igorphilippov12/vps-runway'


def page(source, lang):
    ru = lang == 'ru'
    url = SITE + ('ru.html' if ru else '')
    title = 'VPS Runway · Калькулятор расходов на VPS' if ru else 'VPS Runway · Hosting cost calculator'
    desc = ('Рассчитайте, на сколько хватит баланса с учётом оплаты серверов и суточных расходов. '
            'Бесплатно, без регистрации и API-ключей.' if ru else
            'How long will prepaid server credit last? Test daily spend and upcoming VPS renewals in a free browser calculator. No sign-up or keys.')
    image = SITE + f'preview-{lang}.png'
    schema = {'@context':'https://schema.org','@type':'WebApplication','name':'VPS Runway',
              'url':url,'description':desc,'inLanguage':lang,'applicationCategory':'UtilitiesApplication',
              'operatingSystem':'Any','isAccessibleForFree':True,'image':image,
              'license':REPO+'/blob/main/LICENSE','sameAs':REPO}
    metadata = f'''<!-- begin discovery -->
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{SITE}">
<link rel="alternate" hreflang="ru" href="{SITE}ru.html">
<link rel="alternate" hreflang="x-default" href="{SITE}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="VPS Runway">
<meta property="og:locale" content="{'ru_RU' if ru else 'en_US'}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{title}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{image}">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<!-- end discovery -->'''
    html = re.sub(r'<!-- begin discovery -->.*?<!-- end discovery -->', metadata, source, flags=re.S)
    html = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', html)
    html = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">', html)
    if ru:
        html = html.replace('href="traffic.html"', 'href="traffic-ru.html"')
        def localize(m):
            en = escape(unescape(m[2]), quote=True)
            return f'data-en="{en}" data-ru="{m[1]}">{escape(unescape(m[1]))}<'
        html = re.sub(r'data-ru="([^"]*)">([^<]+)<', localize, html)
        html = html.replace('lang="en">', 'lang="ru">', 1)
        html = html.replace('hreflang="ru" href="ru.html">RU', 'hreflang="en" href="./">EN')
        html = html.replace(REPO + '#readme', REPO + '/blob/main/README.ru.md')
    return html


if __name__ == '__main__':
    source = (DOCS / 'index.html').read_text('utf8')
    for lang, name in [('en','index.html'),('ru','ru.html')]:
        (DOCS / name).write_bytes(page(source, lang).encode())
        traffic = 'traffic.html' if lang == 'en' else 'traffic-ru.html'
        (DOCS / traffic).write_bytes(traffic_page(SITE, REPO, lang).encode())
    entries = ''.join(f'  <url><loc>{SITE}{name}</loc></url>\n' for name in ('', 'ru.html', 'traffic.html', 'traffic-ru.html'))
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + entries + '</urlset>\n')
    (DOCS / 'sitemap.xml').write_bytes(sitemap.encode())
