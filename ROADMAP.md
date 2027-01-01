# VPS Runway roadmap

The goal is to catch the first renewal a prepaid account cannot cover. A useful report should explain the numbers and work with fictional data before anyone connects a provider.

## Available today

- [Compare a renewal](https://igorphilippov12.github.io/vps-runway/) or [estimate transfer overage](https://igorphilippov12.github.io/vps-runway/traffic.html) in a browser.
- Generate an offline HTML or JSON report, run funding checks and preview alerts locally.
- Read a Timeweb balance or use a manual daily rate with DigitalOcean and Linode budgets.

## Open to contributors

- [Accessible forecast table](https://github.com/igorphilippov12/vps-runway/issues/2) for readers who cannot inspect a chart.
- [Shared pool walkthrough](https://github.com/igorphilippov12/vps-runway/issues/3) for users with multiple servers on one quota.

## Next decisions

1. Support recurring monthly renewals. Define how to handle a charge on the 31st, leap years and time zones before implementing it.
2. Evaluate the next read-only provider adapter. We need a public API reference, a fictional response and an explanation of how prepaid credit differs from invoiced usage.
3. Compare projected depletion with real outcomes. Share only anonymized differences and synthetic inputs, never a private report.

[Suggest a use case](https://github.com/igorphilippov12/vps-runway/issues/new/choose) or read the [contribution guide](CONTRIBUTING.md). These are priorities, without promised release dates.
