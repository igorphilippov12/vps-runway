"""Print low-balance and traffic alerts. Network delivery requires --send."""
import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

if __package__:
    from .runway import UTC, NoRedirect, report
else:
    from runway import UTC, NoRedirect, report


def conditions(data, hours, percent):
    for a in data['accounts']:
        if a['stop'] is not None and a['stop'] <= hours * 3600:
            end = datetime.fromtimestamp(data['timestamp'] + a['stop'], UTC)
            event = 'budget limit' if 'budget_usd' in a else 'funding risk'
            level = 3 if a['stop'] == 0 else 2 if a['stop'] <= 86400 else 1
            yield (event, a['name']), level, f"{a['name']} · {event} by {end:%Y-%m-%d %H:%M} UTC"
        for pool in a['traffic']:
            used = 100 * pool['used'] / pool['limit']
            if used >= percent:
                key = ('traffic', a['name'], pool['name'])
                yield key, 2 if used >= 100 else 1, f"{a['name']} · {pool['name']} · {used:.1f}% used"


def warnings(data, hours, percent):
    for _, _, text in conditions(data, hours, percent):
        yield text


def fingerprint(parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def deliver(config, path, hours, percent, reminder):
    """Serialize checks and update the sent ledger only on a confirmed response."""
    bot = os.environ.get('TELEGRAM_BOT_TOKEN', '').partition(':')[0]
    chat = os.environ.get('TELEGRAM_CHAT_ID', '')
    if not bot or not chat:
        raise ValueError('Missing destination')
    scope = fingerprint((bot, chat))
    with closing(sqlite3.connect(path, timeout=30)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS sent (scope TEXT, item TEXT, level INTEGER, '
                   'stamp INTEGER, PRIMARY KEY(scope, item))')
        # Fetch after locking so overlapping checks cannot apply stale observations.
        data = report(config, datetime.now(UTC).replace(microsecond=0))
        now = data['timestamp']
        previous = {k: (level, ts) for k, level, ts in db.execute(
            'SELECT item, level, stamp FROM sent WHERE scope=?', (scope,))}
        active = {}
        lines = []
        for key, level, line in conditions(data, hours, percent):
            item = fingerprint(key)
            if item in active:
                raise ValueError('Duplicate traffic pool name')
            old, stamp = previous.get(item, (0, 0))
            if level > old or (reminder and now - stamp >= reminder * 3600):
                lines.append(line)
                active[item] = (level, now)
            else:
                active[item] = (old, stamp)
        if active != previous:
            db.execute('DELETE FROM sent WHERE scope=?', (scope,))
            db.executemany('INSERT INTO sent VALUES (?,?,?,?)',
                           [(scope, k, v[0], v[1]) for k, v in active.items()])
        if lines:
            notify(lines)
        return len(lines)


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
    parser.add_argument('--state', type=Path, help='Private .sqlite file for repeated --send runs')
    parser.add_argument('--remind-hours', type=int, default=0, help='Optional reminder interval, 0 disables reminders')
    args = parser.parse_args()
    if args.state and (args.state.suffix.lower() != '.sqlite' or args.state.resolve() == args.config.resolve()):
        parser.error('Use a dedicated .sqlite file')
    if args.remind_hours < 0 or (args.remind_hours and not args.state):
        parser.error('Use --state and a nonnegative reminder interval')
    if not 0 <= args.hours <= 87600 or not 1 <= args.percent <= 100:
        parser.error('Invalid threshold')
    try:
        config = json.loads(args.config.read_text('utf-8-sig'))
        if args.send and args.state:
            count = deliver(config, args.state, args.hours, args.percent, args.remind_hours)
            print('Accepted by Telegram' if count else 'No new alerts')
            return 0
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
