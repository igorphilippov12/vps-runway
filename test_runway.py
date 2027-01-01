import io
import json
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from decimal import Decimal as D

import alerts
import runway as r

NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)
BASE = dict(name='A', balance='5', daily='1', currency='USD')


class Forecast(unittest.TestCase):
    def test_exact_fractional_day(self):
        self.assertEqual(r.forecast(D('1.25'), D('2.5'), [])[0], 43200)

    def test_same_time_burst(self):
        events = [dict(seconds=42, price=D(6))] * 2
        stop, curve = r.forecast(D(10), D(0), events)
        self.assertEqual(stop, 42)
        self.assertEqual(curve[-1], [42, 10.0])

    def test_paid_in_full_no_daily_cost(self):
        self.assertIsNone(r.forecast(D('0.30'), D(0), [dict(seconds=0, price=D('0.30'))])[0])

    def test_future_charge_beyond_chart(self):
        self.assertEqual(r.forecast(D(10), D(0), [dict(seconds=2000000, price=D(12))])[0], 2000000)

    def test_exact_funding_with_splits(self):
        events = [dict(seconds=1, price=D('0.01')), dict(seconds=86400, price=D('0.02'))]
        self.assertEqual(r.forecast(D('1.03'), D(1), events)[0], 86400)

    def test_nonpositive(self):
        self.assertEqual(r.forecast(D(-1), D(0), [])[0], 0)
        self.assertEqual(r.forecast(D(0), D(2), [])[0], 0)

    def test_mixed_currency(self):
        configs = [BASE, dict(BASE, name='B', balance='2', currency='EUR')]
        rows = r.report({'accounts': configs}, NOW)['accounts']
        self.assertEqual([x['currency'] for x in rows], ['EUR', 'USD'])

    def test_timezones(self):
        charges = [dict(name='VPS', due='2027-01-02T03:00:00+03:00', price=10)]
        self.assertEqual(r.account(dict(BASE, charges=charges), NOW)['stop'], 86400)
        for due in ('2026-01-01T00:00:00Z','2027-01-01T10:00:00'):
            charges[0]['due'] = due
            with self.assertRaises(ValueError):
                r.account(dict(BASE, charges=charges), NOW)

    def test_bad_values(self):
        for v in ('NaN','-1','1.0000000001','Infinity'):
            with self.assertRaises(ValueError):
                r.amount(v)
        with self.assertRaises(ValueError):
            r.account(dict(BASE, traffic=[dict(name='x', limit_gb=0, used_gb=1)]), NOW)

    def test_no_script_injection(self):
        row = dict(BASE, name='</script><img src=x>', password='DO-NOT-INCLUDE')
        html = r.render(r.report({'accounts':[row]}, NOW))
        self.assertNotIn('</script><img', html)
        self.assertNotIn('DO-NOT-INCLUDE', html)

    @patch('runway.urllib.request.build_opener')
    def test_demo_offline(self, opener):
        cfg = json.loads((r.HERE/'demo.json').read_text('utf8'))
        rows = r.report(cfg, NOW, True)['accounts']
        self.assertEqual(rows[0]['stop'], 112 * 3600)
        opener.assert_not_called()

    @patch.dict('os.environ', TIMEWEB_TOKEN='mock-only')
    @patch('runway.urllib.request.build_opener')
    def test_provider(self, opener):
        opener.return_value.open.return_value = io.BytesIO(
            b'{"finances":{"currency":"RUB","balance":24,"hourly_cost":0.5}}')
        row = r.account(dict(name='Cloud', source='timeweb'), NOW)
        self.assertEqual(row['daily'], 12)
        self.assertEqual(row['stop'], 172800)
        self.assertNotIn('mock-only', json.dumps(row))

    def test_thresholds(self):
        cfg = dict(BASE,traffic=[dict(name='x', limit_gb=100, used_gb=110)])
        data = r.report({'accounts':[cfg]}, NOW)
        self.assertEqual(len(list(alerts.warnings(data, 120, 90))), 2)
        self.assertEqual(len(list(alerts.warnings(data, 119, 90))), 1)

    @patch('alerts.notify')
    @patch('sys.argv', ['alerts.py',str(r.HERE/'examples/manual.json'),'--hours','600'])
    def test_dry_run(self, notify):
        self.assertEqual(alerts.main(), 0)
        notify.assert_not_called()


if __name__ == '__main__':
    unittest.main()
