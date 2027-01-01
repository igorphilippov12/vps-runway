"""Check the transfer forecast and both generated pages offline."""
import shutil
import subprocess
import unittest

from build_site import DOCS, REPO, SITE
from traffic_page import traffic_page


class TrafficTests(unittest.TestCase):
    def test_published_pages(self):
        for lang, file in [('en', 'traffic.html'), ('ru', 'traffic-ru.html')]:
            self.assertEqual((DOCS / file).read_text('utf8'), traffic_page(SITE, REPO, lang))

    @unittest.skipUnless(shutil.which('node'), 'Requires Node')
    def test_quota(self):
        subprocess.run(['node', '-e', """
const assert = require('node:assert/strict')
const calc = require('./traffic.js')
const sample = calc(3000, 2400, 20, 30, 'GB')
assert.equal(sample.daily, 60)
assert.equal(sample.untilEmpty, 5)
assert.equal(sample.excess, 600)
assert.equal(sample.state, 'risk')
assert.equal(calc('0,3', '0,1', 1, 3, 'TB').state, 'safe')
assert.equal(calc(1, 0, 1, 2, 'GiB').untilEmpty, null)
assert.equal(calc(1, 2, 1, 2, 'TiB').remaining, 0)
assert.equal(calc(1, 1, 1, 2, 'TiB').state, 'empty')
assert.equal(calc(10.8, 0, 1, 2, 'GB').mbps, 1)
assert.equal(calc(1024, 0, 1, 2, 'GiB').mbps, calc(1, 0, 1, 2, 'TiB').mbps)
for (const args of [[0,0,1,2], [1,-1,1,2], [1,'',1,2], [1,0,1,1], [1,0,0,1], [1,0,1.5,2]])
  assert.equal(calc(...args, 'GB'), null)
"""], cwd=DOCS, check=True)
