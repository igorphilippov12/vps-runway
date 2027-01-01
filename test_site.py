"""Verify published pages are current and point to real local assets."""
from html.parser import HTMLParser
import json
from pathlib import Path
import struct
import unittest
from xml.etree import ElementTree

from build_site import DOCS, SITE, page


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        for key in ('href','src'):
            url = attrs.get(key, '')
            if url and not url.startswith(('https://','./')):
                self.files.append(url)


class SiteTests(unittest.TestCase):
    def test_locales(self):
        src = (DOCS / 'index.html').read_text('utf8')
        for lang, file in [('en','index.html'),('ru','ru.html')]:
            html = (DOCS / file).read_text('utf8')
            self.assertEqual(html, page(src, lang))
            meta = json.loads(html.split('type="application/ld+json">')[1].split('</script>')[0])
            self.assertEqual(meta['inLanguage'], lang)
            parser = Links()
            parser.feed(html)
            for url in parser.files:
                if url.startswith('#'):
                    self.assertIn(url[1:], parser.ids)
                else:
                    self.assertTrue((DOCS / url).is_file(), url)
            image = (DOCS / Path(meta['image']).name).read_bytes()
            self.assertEqual(struct.unpack('>II', image[16:24]), (1200, 630))

    def test_sitemap(self):
        tree = ElementTree.parse(DOCS / 'sitemap.xml')
        urls = [e.text for e in tree.findall('.//{*}loc')]
        self.assertCountEqual(urls, [SITE, SITE+'ru.html', SITE+'traffic.html', SITE+'traffic-ru.html'])
