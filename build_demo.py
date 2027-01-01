"""Generate both public demos offline from synthetic data only."""
import io
import json
import os
from datetime import datetime, timezone
from unittest.mock import patch

import runway


def build():
    now = datetime(2027, 1, 1, tzinfo=timezone.utc)
    config = json.loads((runway.HERE / 'demo.json').read_text('utf8'))
    regular = runway.report(config, now, True)
    budgets = json.loads((runway.HERE / 'examples/budgets.json').read_text('utf8'))
    with patch.dict(os.environ, DIGITALOCEAN_TOKEN='offline', LINODE_TOKEN='offline'), \
            patch('runway.urllib.request.build_opener') as opener:
        opener.return_value.open.side_effect = [
            io.BytesIO(b'{"month_to_date_usage":"58.75"}'),
            io.BytesIO(b'{"balance_uninvoiced":70.5}'),
        ]
        sample = runway.report(budgets, now)
    sample['demo'] = True
    sample['accounts'].append(regular['accounts'][1])
    for page, data in [('demo', regular), ('budgets', sample)]:
        html = runway.render(data)
        html = html.replace('let ru=navigator', 'data.timestamp=Math.floor(Date.now()/1000)\nlet ru=navigator', 1)
        html = html.replace('<div class="brand">', '<a href="./" style="color:inherit;text-decoration:none" aria-label="VPS Runway home">←</a><div class="brand">', 1)
        (runway.HERE / 'docs' / (page + '.html')).write_bytes(html.encode('utf8'))


if __name__ == '__main__':
    build()
