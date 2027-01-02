![VPS Runway](docs/cover.png)

# VPS Runway

[▶ 16-second walkthrough](https://igorphilippov12.github.io/vps-runway/runway-en.mp4)

[**Open calculator**](https://igorphilippov12.github.io/vps-runway/) · [**Traffic calculator**](https://igorphilippov12.github.io/vps-runway/traffic.html) · [**Hosting demo**](https://igorphilippov12.github.io/vps-runway/demo.html) · [**Budget demo**](https://igorphilippov12.github.io/vps-runway/budgets.html)

**When will your next server renewal exceed your balance?** See the first funding gap for each hosting account, even when hourly charges and fixed renewals share one wallet.

[**Download offline demo**](https://github.com/igorphilippov12/vps-runway/releases/download/v0.6.0/vps-runway-demo.html) · [Русский](README.ru.md) · [Mobile preview](docs/en-mobile.png) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

![VPS Runway dashboard showing three fictional accounts, a stepped balance forecast, upcoming renewals and traffic pools](docs/en.png)

### Install with pip

Use Python 3.10+ in an activated virtual environment. The wheel comes directly from GitHub Releases.

```sh
python -m pip install https://github.com/igorphilippov12/vps-runway/releases/download/v0.6.0/vps_runway-0.6.0-py3-none-any.whl
vps-runway
```

Open `report.html` for the fictional demo. Use `vps-runway my.local.json` for your own data. [Roadmap and starter issues](ROADMAP.md).

### One-file CLI

Download [vps-runway.pyz](https://github.com/igorphilippov12/vps-runway/releases/download/v0.6.0/vps-runway.pyz) and run it with Python 3.10+ in a folder where you can write files. The archive includes the HTML template and a fictional dataset. No external Python packages or account required.

```sh
python vps-runway.pyz
```

Open `report.html`. With your own JSON file, use `python vps-runway.pyz my.local.json`. To preview alerts, use `python vps-runway.pyz alerts my.local.json`. To build the file yourself from source, run `python build_app.py`.

### Run from source

Download the source, unpack it and run this from the project directory with Python 3.10 or later.

```sh
python runway.py
```

Open **report.html** in a browser. Click any account to change the chart. The fictional demo works offline. No packages, account, database or server required. Use the language button for English or Russian.

### Why simple division misses renewals

The demo starts Northstar at €42.80, burning €2.40 per day. That looks like nearly 18 days. A €14 renewal lands after 42 hours. By hour 112 the balance is €17.60, too little for the next €21 charge. Runway flags **4 days 16 hours**. The forecast stops at that event. A declined charge is never treated as a successful payment.

| Input | What happens |
| --- | --- |
| Hourly or daily spend | Assumes a constant rate between charges |
| Simultaneous renewals | Checks the combined cost against one wallet |
| Different currencies | Calculates each account independently, without exchange rates |
| Shared bandwidth | Enter one pool once, even if several servers use it |

### Use your own figures

Copy [examples/manual.json](examples/manual.json) **outside the repository**. Enter today's balances and future charges. This sample illustrates the format. Replace the sample date before use.

```json
{
  "accounts": [{
    "name": "Hosting",
    "currency": "EUR",
    "balance": "42.80",
    "daily": "2.40",
    "charges": [{"name": "Storage", "due": "2030-01-15T12:00:00+01:00", "price": "21"}],
    "traffic": [{"name": "EU", "used_gb": 4635, "limit_gb": 5000}]
  }]
}
```

```sh
python runway.py ../my.local.json -o ../report.html
python runway.py ../my.local.json --json
python runway.py ../my.local.json --check 72 -o ../report.html
```

Use a unique account name, a three-letter currency code and decimal strings for money. Set daily to zero for fixed renewals only. Charges are one-time events within the next ten years, with explicit time zones. Enter each renewal once. Remove paid charges and refresh manual balances before rerunning. The browser shows dates in local time. Reports are snapshots. The chart spans 14 days while the calculation includes later scheduled charges. Times are estimates rounded down to whole seconds. A zero balance with no further costs has no projected shortfall.

#### Shared traffic pool example

Suppose two servers share one provider allowance: the first has used 120 GB, the second 80 GB, against a single 1000 GB quota. Add the usage together and record the pool once in that account's `traffic` list, starting from [examples/manual.json](examples/manual.json):

```json
"traffic": [{"name": "Shared pool", "used_gb": 200, "limit_gb": 1000}]
```

Do not add one entry per server with the full 1000 GB limit on each: the report would show two pools and count the quota twice. One combined entry gives one row — 200 GB used and 800 GB remaining. From the project root, run `python runway.py examples/manual.json -o report.html` and open `report.html`. Traffic pools should show a single row at 20%. Run `python runway.py examples/manual.json --json` to see the `used` and `limit` values. Keep API keys and provider account details out of the example; the figures above are fictional.

**Exit codes** · 0 success · 1 invalid data or provider failure · 2 funding risk within the requested hours or invalid CLI syntax. A failed refresh can leave an older report on disk. Check its timestamp.

### Monthly renewals in the CLI

Try [examples/monthly.json](examples/monthly.json) with `vps-runway examples/monthly.json`. With €45 and no daily spend, three €20 renewals leave the third uncovered. Replace the dates with your own before scheduling checks.

- Add `"monthly_count": 3` to a manual charge for three payments **including** the first due date. Use 1–120 payments within 3,650 days. Without this field the charge runs once.
- January 31 becomes February 28 or 29, then March 31. The original UTC offset stays fixed. Use separate dates for daylight-saving changes.
- Earlier installments are assumed settled in the current balance. The forecast includes only the specified payments. Extend the count or advance the schedule before the final one. A fully expired active schedule raises a configuration error.
- Set `"active": false` on a cancelled charge to omit it from the report and alerts. Adjust daily spend separately. Active charges accept only name, due, price, monthly_count and active.

### Cloud budgets

[DigitalOcean](https://docs.digitalocean.com/reference/api/reference/billing/) and [Linode](https://techdocs.akamai.com/linode-api/reference/get-account) expose usage estimates. **Budget left** is your own USD limit minus the reported usage. It is not prepaid credit. A negative number indicates an overrun. Set a positive daily estimate in USD to project when the remaining budget would run out at a constant rate. This projection ignores future billing resets, taxes and changes in usage.

| Source | Environment variable | Usage deducted from budget |
| --- | --- | --- |
| digitalocean | `DIGITALOCEAN_TOKEN` | `month_to_date_usage` from the account balance endpoint |
| linode | `LINODE_TOKEN` | `balance_uninvoiced` excluding transfer fees |

Copy [examples/budgets.json](examples/budgets.json) outside this folder. Delete unused accounts. Change `budget_usd` and `daily` to your own estimates. Set the corresponding read-only provider credentials in your environment. The Linode account endpoint returns contact details as well. The report keeps only the usage amount from that response. Both adapters have been tested with simulated responses.

```sh
python runway.py ../budgets.local.json
```

[Download the offline budget example](https://github.com/igorphilippov12/vps-runway/releases/download/v0.6.0/vps-runway-budgets.html) to see both modes without credentials.

### Optional connections

**Timeweb Cloud** · Set `TIMEWEB_TOKEN` through your environment or a secret manager with the narrowest available permissions. Run `python runway.py examples/timeweb.json`. This adapter makes one authenticated GET to the [account finances endpoint](https://timeweb.cloud/tutorials/cloud/timeweb-cloud-api-poleznye-skripty-dlya-avtomatizacii-rutiny) and multiplies hourly cost by 24. It imports the balance and rate only. Do not double-count the same spending in another entry. Tested with a simulated response.

**Telegram** · Preview warnings in the terminal first.

```sh
python alerts.py ../my.local.json --hours 72 --percent 90
```

To deliver one summary, set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in your environment. Append `--send` only when you want to send messages. Telegram receives account or pool names, estimated dates and usage percentages.

#### Scheduled checks without repeated notifications

Run this command from your scheduler, using absolute paths and one dedicated state file per configuration.

```sh
python alerts.py ../my.local.json --send --state ../runway.sqlite
```

- A new risk triggers a summary. Runway alerts again when funding reaches 24 hours, then zero. Traffic alerts escalate at 100%. The default entry thresholds are 72 hours and 90%.
- A healthy check silently clears the condition. A later recurrence can notify again. Keep account names stable and pool names unique within each account.
- Reminders are off by default. Add `--remind-hours 24` for a daily reminder while a risk persists. The option does not schedule checks.
- Without `--state`, every `--send` run can notify. Without `--send`, preview always shows all current risks and never changes the ledger.

Use a private local folder for SQLite. It stores fingerprints of bot ID, destination and alert keys, plus severity and time. Overlapping checks use a transaction. If the provider or Telegram fails, sent state is not committed. A lost acknowledgment after actual delivery can still cause duplicates. A manual JSON file needs fresh inputs before each check.

### Containers and tests

```sh
docker build -t vps-runway .
docker run --rm --network none vps-runway
python -m unittest -v
```

The container defaults to demo JSON on stdout. To render a manual report on Linux, mount a read-only input file and a writable output directory.

```sh
mkdir -p out
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD/examples/manual.json:/input.json:ro" -v "$PWD/out:/out" vps-runway /input.json -o /out/report.html
```

### Privacy and limits

Keep reports private. A report contains all displayed account details and is readable by anyone who has the file. The HTML has no remote dependencies. The CLI has no payment operations. Provider discounts, variable rates, future credits and unlisted renewals can change the actual date. The tool does not enforce provider limits.

**Status** · Initial preview. Contributions with anonymized examples and tests are welcome.
