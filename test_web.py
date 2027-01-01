"""Cross-check the calculator in Node against the Python forecast without a network."""
import json
import random
import shutil
import subprocess
import unittest
from decimal import Decimal
from pathlib import Path

import runway


class WebTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Install Node to compare the JS calculator')
    def test_browser_forecast(self):
        rand = random.Random(2027)
        cases = [[4280, 240, [[42*3600, 1400], [112*3600, 2100]]],
                 [600, 0, [[3600, 300], [3600, 300]]],
                 [600, 0, [[3600, 300], [3600, 301]]],
                 [999999999, 1, []], [0, 0, []], [0, 20, []]]
        for _ in range(500):
            events = [[rand.randrange(900)*3600, rand.randrange(5000)] for _ in range(rand.randrange(10))]
            cases.append([rand.randrange(50000), rand.randrange(2000), events])
        expected = []
        for balance, daily, schedule in cases:
            charges = [dict(seconds=s, price=Decimal(p)/100) for s, p in schedule]
            expected.append(runway.forecast(Decimal(balance)/100, Decimal(daily)/100, charges)[0])
        js = """const calc=require('./docs/forecast.js')
        const cases=JSON.parse(require('fs').readFileSync(0,'utf8'))
        console.log(JSON.stringify(cases.map(row=>calc(...row).stop)))"""
        output = subprocess.check_output(['node', '-e', js], cwd=Path(__file__).parent,
                                         input=json.dumps(cases), text=True)
        self.assertEqual(expected, json.loads(output))
