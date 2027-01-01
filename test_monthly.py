"""Calendar schedules share the same funding and notification logic as one-offs."""
from datetime import datetime, timezone
import unittest

import alerts
import runway


class Monthly(unittest.TestCase):
    now = datetime(2028, 1, 1, tzinfo=timezone.utc)
    charge = dict(name='Storage', due='2028-01-31T00:15:00+03:00', price=20, monthly_count=3)

    def account(self, *charges, now=None):
        return runway.account(dict(name='Cloud', currency='EUR', daily=0,
                                   balance=45, charges=charges), now or self.now)

    def dates(self, account):
        return [datetime.fromtimestamp(self.now.timestamp() + item['seconds'], timezone.utc)
                .strftime('%m-%d %H:%M') for item in account['charges']]

    def test_leap_year_and_offset(self):
        account = self.account(self.charge)
        self.assertEqual(self.dates(account), ['01-30 21:15', '02-28 21:15', '03-30 21:15'])
        self.assertEqual(account['stop'], account['charges'][2]['seconds'])

    def test_short_month_does_not_change_anchor(self):
        self.assertEqual(self.dates(self.account(dict(self.charge, due='2029-01-31T12:00:00Z'))),
                         ['01-31 12:00', '02-28 12:00', '03-31 12:00'])

    def test_elapsed_months_are_not_charged_twice(self):
        now = datetime(2028, 2, 28, 21, 15, tzinfo=timezone.utc)
        account = self.account(self.charge, now=now)
        self.assertEqual(len(account['charges']), 2)
        self.assertEqual(account['charges'][0]['seconds'], 0)
        self.assertIsNone(account['stop'])

    def test_inactive_never_triggers(self):
        account = self.account(dict(self.charge, active=False, price=500))
        self.assertEqual(account['charges'], [])
        self.assertIsNone(account['stop'])
        self.assertEqual(list(alerts.conditions({'accounts': [account]}, 8760, 90)), [])

    def test_simultaneous_one_off(self):
        account = self.account(self.charge, dict(name='Disk', price=6, due='2028-02-28T21:15:00Z'))
        self.assertEqual(account['stop'], account['charges'][1]['seconds'])

    def test_invalid_schedules(self):
        for fields in [dict(monthly_count=x) for x in (0, -1, 121, True, 1.5, '3')] + [
                dict(active='false'), dict(monthy_count=3), dict(due='2026-01-31T10:00:00Z'),
                dict(due='2028-01-31T10:00:00')]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.account(dict(self.charge, **fields))
