"""VPS Runway. Forecast independent prepaid balances. Python 3.10+."""
import argparse
from calendar import monthrange
import json
import os
import re
import sys
import tempfile
import urllib.request
import zipimport
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_FLOOR
from pathlib import Path

HERE = Path(__file__).resolve().parent
UTC = timezone.utc
DAY = Decimal(86400)


def amount(value, signed=False):
    x = Decimal(str(value))
    if not x.is_finite() or abs(x) > 10**12 or (not signed and x < 0):
        raise ValueError("Invalid amount")
    if x and x.normalize().as_tuple().exponent < -9:
        raise ValueError("Precision exceeds 9 decimal places")
    return x


def label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 80:
        raise ValueError("Expected a non-empty label up to 80 characters")
    return value.strip()


def billing_date(value):
    t = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if t.tzinfo is None:
        raise ValueError("Use timestamps with a UTC offset")
    return t


def scheduled_charges(charges, now):
    """Expand a finite calendar schedule in the original fixed offset."""
    for charge in charges:
        active = charge.get('active', True)
        if type(active) is not bool:
            raise ValueError("active must be true or false")
        if not active:
            continue
        if set(charge) - {'name', 'due', 'price', 'active', 'monthly_count'}:
            raise ValueError("Unknown charge field. Check the monthly_count and active keys")
        first = billing_date(charge['due'])
        count = charge.get('monthly_count', 1)
        if type(count) is not int or not 1 <= count <= 120:
            raise ValueError("monthly_count must be an integer from 1 to 120")
        future = False
        for offset in range(count):
            # Always anchor to the original day, even after a short month.
            year, month = divmod(first.month - 1 + offset, 12)
            year += first.year
            month += 1
            day = min(first.day, monthrange(year, month)[1])
            delta = first.replace(year=year, month=month, day=day).astimezone(UTC) - now
            seconds = delta.days * 86400 + delta.seconds
            if seconds < 0:
                continue
            future = True
            yield charge, seconds
        if not future:
            raise ValueError("Update past charges or extend the schedule, or mark it inactive")


def forecast(balance, daily, charges):
    """Return seconds to the first uncovered charge or depletion, and a 14-day curve."""
    # Keep money scaled by seconds per day until display, without rounding each interval.
    cash, prev, stop = balance * DAY, 0, None
    curve = [[0, float(max(0, balance))]]
    horizon = 14 * 86400
    events = {}
    for item in charges:
        events[item['seconds']] = events.get(item['seconds'], Decimal(0)) + item['price']
    for seconds in sorted(set(events) | {horizon}):
        cost = daily * (seconds - prev)
        if cash < cost or (daily and cash == cost):
            stop = prev + int((max(0, cash) / daily).to_integral_value(rounding=ROUND_FLOOR)) if daily else prev
            if stop <= horizon:
                curve.append([stop, 0])
            break
        cash -= cost
        if seconds <= horizon:
            curve.append([seconds, float(cash / DAY)])
        if seconds in events:
            cash -= events[seconds] * DAY
            if seconds <= horizon and cash >= 0:
                curve.append([seconds, float(cash / DAY)])
            if cash < 0 or (cash == 0 and daily):
                stop = seconds
                break
        prev = seconds
    if stop is None and daily:
        stop = prev + int((cash / daily).to_integral_value(rounding=ROUND_FLOOR))
    return stop, curve


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


# Fixed origins prevent configuration files from redirecting tokens to arbitrary hosts.
PROVIDERS = {
    'timeweb': ('TIMEWEB_TOKEN', 'https://api.timeweb.cloud/api/v1/account/finances'),
    'digitalocean': ('DIGITALOCEAN_TOKEN', 'https://api.digitalocean.com/v2/customers/my/balance'),
    'linode': ('LINODE_TOKEN', 'https://api.linode.com/v4/account'),
}


def provider_config(config):
    source = config['source']
    env, url = PROVIDERS[source]
    keys = {'name', 'source'}
    if source != 'timeweb':
        keys.update({'budget_usd', 'daily'})
    if set(config) != keys:
        raise ValueError(f"{source} requires exactly {', '.join(sorted(keys))}")
    if source != 'timeweb':
        budget = amount(config['budget_usd'])
        daily = amount(config['daily'])
        if budget <= 0 or daily <= 0:
            raise ValueError("Budget and daily estimate must be positive")
    token = os.environ.get(env, '').strip()
    if not token:
        raise ValueError(f"Missing {env}")
    try:
        req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token})
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=12) as res:
            data = json.load(res, parse_float=Decimal)
        if source == 'timeweb':
            info = data['finances']
            return dict(balance=info['balance'], currency=info['currency'],
                        daily=amount(info['hourly_cost']) * 24)
        field = 'month_to_date_usage' if source == 'digitalocean' else 'balance_uninvoiced'
        used = amount(data[field])
        return dict(balance=budget-used, currency='USD', daily=daily,
                    budget=float(budget), used=float(used))
    except Exception:
        raise ValueError(f"Could not read {source} finances. Check access and response format.") from None


def account(config, now, demo=False):
    source = config.get('source', 'manual')
    budget_fields = {}
    if source in PROVIDERS and not demo:
        config = {**config, **provider_config(config)}
        if source != 'timeweb':
            budget_fields = dict(budget_usd=config['budget'], usage_usd=config['used'])
    elif source != 'manual':
        raise ValueError("Unknown source")
    currency = config['currency'].upper()
    if not re.fullmatch('[A-Z]{3}', currency):
        raise ValueError("Use a three-letter currency code")
    balance = amount(config['balance'], signed=True)
    daily = amount(config['daily'])
    events = []
    charges = config.get('charges', [])
    schedule = (((obj, int(amount(obj['hours']) * 3600)) for obj in charges)
                if demo else scheduled_charges(charges, now))
    for obj, seconds in schedule:
        if not 0 <= seconds <= 86400 * 3650:
            raise ValueError("Update past charges or dates beyond ten years")
        events.append(dict(name=label(obj['name']), seconds=seconds, price=amount(obj['price'])))
    events.sort(key=lambda x: x['seconds'])
    stop, curve = forecast(balance, daily, events)
    for event in events:
        event['price'] = float(event['price'])
    traffic = []
    for obj in config.get('traffic', []):
        limit, used = amount(obj['limit_gb']), amount(obj['used_gb'])
        if not limit:
            raise ValueError("Traffic limit must be positive")
        traffic.append(dict(name=label(obj['name']), limit=float(limit), used=float(used)))
    return dict(name=label(config['name']), source=source, balance=float(balance),
                daily=float(daily), currency=currency, charges=events, traffic=traffic,
                stop=stop, curve=curve, **budget_fields)


def report(config, now, demo=False):
    accounts = [account(row, now, demo) for row in config['accounts']]
    if not accounts or len({a['name'] for a in accounts}) != len(accounts):
        raise ValueError("Use one unique name per account")
    accounts.sort(key=lambda a: a['stop'] if a['stop'] is not None else float('inf'))
    return dict(accounts=accounts, timestamp=int(now.timestamp()), demo=demo)


def bundled(name):
    if isinstance(__loader__, zipimport.zipimporter):
        return __loader__.get_data(name).decode('utf-8-sig')
    return (HERE / name).read_text('utf-8-sig')


def render(data):
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False).replace('<', r'\u003c')
    return bundled('template.html').replace('__REPORT__', payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config', nargs='?', type=Path, help='JSON input. Omit for offline demo.')
    parser.add_argument('-o', '--out', type=Path, default=Path('report.html'))
    parser.add_argument('--check', type=int, metavar='HOURS', help='Exit 2 if funding runs out within HOURS')
    parser.add_argument('--json', action='store_true', help='Write sanitized report data to stdout instead of HTML')
    args = parser.parse_args()
    src = args.config or HERE/'demo.json'
    if args.check is not None and args.check < 0:
        parser.error('HOURS must be nonnegative')
    try:
        demo = args.config is None
        now = datetime.now(UTC).replace(microsecond=0)
        raw = bundled('demo.json') if demo else src.read_text('utf-8-sig')
        config = json.loads(raw, parse_float=Decimal)
        data = report(config, now, demo)
        if args.json:
            print(json.dumps(data, allow_nan=False))
        else:
            if args.out.suffix.lower() != '.html' or args.out.resolve() in (src.resolve(), HERE/'template.html'):
                raise ValueError("Choose a separate .html output file")
            html = render(data)
            with tempfile.NamedTemporaryFile('w', dir=args.out.parent, encoding='utf8', delete=False) as f:
                temp = Path(f.name)
                f.write(html)
            try:
                temp.replace(args.out)
            finally:
                temp.unlink(missing_ok=True)
            print('Demo' if demo else 'Report', args.out)
        first = data['accounts'][0]['stop']
        return 2 if args.check is not None and first is not None and first <= args.check * 3600 else 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, InvalidOperation, OverflowError) as exc:
        print('Invalid configuration or provider error.', type(exc).__name__, file=sys.stderr)
        if type(exc) is ValueError:
            print(str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
