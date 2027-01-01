"""Run the release artifact from a clean working directory."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import build_app


class Portable(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.app = self.root / 'vps-runway.pyz'
        build_app.build(self.app)

    def cli(self, *args):
        return subprocess.run([sys.executable, '-I', str(self.app), *args],
                              cwd=self.root, capture_output=True, timeout=15)

    def test_artifact(self):
        with ZipFile(self.app) as z:
            self.assertEqual(set(z.namelist()), set(build_app.FILES) | {'__main__.py'})
            self.assertIsNone(z.testzip())
        other = self.root / 'second.pyz'
        build_app.build(other)
        self.assertEqual(other.read_bytes(), self.app.read_bytes())

    def test_demo_ignores_neighbors(self):
        for name in ('demo.json', 'template.html'):
            (self.root / name).write_text('INVALID')
        run = self.cli()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('Northstar', (self.root / 'report.html').read_text('utf8'))

    def test_json_and_alerts(self):
        path = self.root / 'my data.json'
        path.write_text('{"accounts":[{"name":"Cloud","currency":"EUR","balance":1,"daily":1}]}')
        result = self.cli(str(path), '--check', '48', '--json')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout)['accounts'][0]['stop'], 86400)
        alert = self.cli('alerts', str(path))
        self.assertEqual(alert.returncode, 0, alert.stderr)
        self.assertIn(b'funding risk', alert.stdout)
