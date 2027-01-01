"""Integration tests with temporary databases and a simulated Telegram transport."""
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import alerts


class AlertTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / 'ledger.sqlite'
        env = patch.dict(os.environ, TELEGRAM_BOT_TOKEN='123:fake_secret', TELEGRAM_CHAT_ID='123456789')
        env.start()
        self.addCleanup(env.stop)
        transport = patch('alerts.notify')
        self.send = transport.start()
        self.addCleanup(transport.stop)

    def check(self, hours=60, used=80, now=1000, reminder=0):
        pool = dict(name='private-pool', used=used, limit=100)
        account = dict(name='private-cloud', stop=hours * 3600, traffic=[pool])
        data = dict(timestamp=now, accounts=[account])
        with patch('alerts.report', return_value=data):
            return alerts.deliver({}, self.db, 72, 90, reminder)

    def test_suppression_and_escalation(self):
        self.assertEqual([self.check(h) for h in (60, 59, 24, 26, 22, 0, 0)], [1, 0, 1, 0, 0, 1, 0])

    def test_recovery_rearms(self):
        self.assertEqual([self.check(h) for h in (50, 90, 50)], [1, 0, 1])

    def test_traffic_and_funding_are_independent(self):
        self.assertEqual(self.check(), 1)
        self.assertEqual(self.check(used=92), 1)
        self.assertIn('private-pool', self.send.call_args.args[0][0])
        self.assertEqual(self.check(used=93), 0)
        self.assertEqual(self.check(used=100), 1)

    def test_batch_and_optional_reminder(self):
        self.assertEqual(self.check(used=91), 2)
        self.send.assert_called_once()
        self.assertEqual(self.check(used=91, now=4599, reminder=1), 0)
        self.assertEqual(self.check(used=91, now=4600, reminder=1), 2)
        self.assertEqual(self.check(used=91, now=1000000), 0)

    def test_rollback_on_failure(self):
        self.check()
        self.send.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            self.check(hours=4)
        self.send.side_effect = None
        self.assertEqual(self.check(hours=4), 1)

    def test_different_chats(self):
        self.check()
        with patch.dict(os.environ, TELEGRAM_CHAT_ID='-500'):
            self.assertEqual(self.check(), 1)
        self.assertEqual(self.check(), 0)

    def test_no_plaintext_account_details(self):
        self.check(used=95)
        for word in (b'private-cloud', b'private-pool', b'123456789', b'fake_secret'):
            self.assertNotIn(word, self.db.read_bytes())

    def test_overlapping_checks(self):
        config = {'accounts': [dict(name='Demo', currency='USD', balance='1', daily='1')]}
        def run(_):
            return alerts.deliver(config, self.db, 72, 90, 0)
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(run, range(4))), 1)
        self.send.assert_called_once()

    def test_preview_has_no_side_effects(self):
        path = Path(__file__).parent / 'examples' / 'manual.json'
        with patch('sys.argv', ['alerts.py', str(path), '--state', str(self.db), '--hours', '600']):
            self.assertEqual(alerts.main(), 0)
        self.assertFalse(self.db.exists())
        self.send.assert_not_called()
