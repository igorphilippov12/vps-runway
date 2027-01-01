"""Print low-balance and traffic alerts. Network delivery requires --send."""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from runway import UTC, NoRedirect, report


def warnings(data, hours, percent):
    for a in data['accounts']:
        if a['stop'] is not None and a['stop'] <= hours * 3600:
            end = datetime.fromtimestamp(data['timestamp'] + a['stop'], UTC)
            event = 'budget limit' if 'budget_usd' in a else 'funding risk'
            yield f"{a['name']} · {event} by {end:%Y-%m-%d %H:%M} UTC"
        for pool in a['traffic']:
            used = 100 * pool['used'] / pool['limit']
            if used >= percent:
                yield f"{a['name']} · {pool['name']} · {used:.1f}% used"


def notify(lines):
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '')
    chat = os.environ.get('TELEGRAM_CHAT_ID', '')
    if not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+', token) or not re.fullmatch('-?[0-9]+', chat):
        raise ValueError()
    text = 'VPS Runway\n' + '\n'.join(lines)
    if len(text.encode('utf-16-le')) > 8000:
        raise ValueError()
    body = urllib.parse.urlencode(dict(chat_id=chat, text=text, disable_web_page_preview='true')).encode()
    req = urllib.request.Request('https://api.telegram.org/bot' + token + '/sendMessage', data=body)
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=12) as res:
        if not json.load(res).get('ok'):
            raise RuntimeError()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config', type=Path)
    parser.add_argument('--hours', type=int, default=72)
    parser.add_argument('--percent', type=int, default=90)
    parser.add_argument('--send', action='store_true', help='Send one Telegram summary to your configured chat')
    args = parser.parse_args()
    if not 0 <= args.hours <= 87600 or not 1 <= args.percent <= 100:
        parser.error('Invalid threshold')
    try:
        config = json.loads(args.config.read_text('utf-8-sig'))
        lines = list(warnings(report(config, datetime.now(UTC).replace(microsecond=0)), args.hours, args.percent))
        if not lines:
            print('No alerts')
        elif args.send:
            notify(lines)
            print('Accepted by Telegram')
        else:
            print('\n'.join(lines))
    except Exception:
        print('Check configuration and provider access. Delivery not confirmed.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
