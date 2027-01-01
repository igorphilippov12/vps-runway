import io
import json
import os
import unittest
from unittest.mock import patch
from datetime import datetime, timezone

import alerts
import runway

NOW = datetime(2027, 1, 2, tzinfo=timezone.utc)


@patch.dict(os.environ, DIGITALOCEAN_TOKEN='mock-do', LINODE_TOKEN='mock-li')
class BudgetTests(unittest.TestCase):
    def read(self, source, payload, **kw):
        cfg = dict(name='test', source=source, daily='2.50', budget_usd='50')
        cfg.update(kw)
        with patch('runway.urllib.request.build_opener') as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(payload).encode())
            row = runway.account(cfg, NOW)
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual('GET', request.get_method())
            self.assertEqual(runway.PROVIDERS[source][1], request.full_url)
        return row

    def test_do_usage_not_invoice(self):
        row = self.read('digitalocean', {'month_to_date_usage':'40.00', 'account_balance':'123'})
        self.assertEqual(row['balance'], 10)
        self.assertEqual(row['stop'], 4 * 86400)

    def test_linode_discards_contacts(self):
        row = self.read('linode', {'balance_uninvoiced':12.5, 'email':'private', 'balance':900})
        self.assertEqual(row['balance'], 37.5)
        self.assertNotIn('private', json.dumps(row))
        self.assertNotIn('mock-li', json.dumps(row))

    def test_budget_limit_alert(self):
        row = self.read('linode', {'balance_uninvoiced':52})
        self.assertEqual(row['stop'], 0)
        self.assertEqual(row['balance'], -2)
        warning = next(alerts.warnings(dict(timestamp=0, accounts=[row]), 24, 90))
        self.assertIn('budget limit', warning)

    def test_missing_data_does_not_invent_zero(self):
        for bad in [{}, {'month_to_date_usage':None}, {'month_to_date_usage':'-10'}]:
            with self.assertRaises(ValueError):
                self.read('digitalocean', bad)

    def test_limits_and_unknown_fields(self):
        for kw in [dict(daily=0),dict(budget_usd='-1'),dict(url='example'),dict(token='secret')]:
            with self.assertRaises(ValueError):
                self.read('linode', {}, **kw)

    @patch('runway.urllib.request.build_opener')
    def test_never_connect_in_demo(self, opener):
        with self.assertRaises(ValueError):
            runway.account(dict(name='test', source='linode'), NOW, True)
        opener.assert_not_called()

    def test_missing_token(self):
        with patch.dict(os.environ, LINODE_TOKEN=''):
            with self.assertRaisesRegex(ValueError, 'Missing LINODE_TOKEN'):
                self.read('linode', {})
