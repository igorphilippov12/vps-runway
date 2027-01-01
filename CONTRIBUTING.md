# Contributing to VPS Runway

Start with a small, reproducible example. Useful first contributions include localized text, billing edge cases, accessibility checks and read-only provider adapters.

1. Open an issue describing the result you expected and the result you saw. Use fictional names and prices.
2. Keep the offline demo independent of external accounts. For an adapter, link the provider's documentation and hardcode only its official HTTPS endpoint. Credentials come from environment variables.
3. Add a test with synthetic fixtures. Run `python -m unittest -v` and `python runway.py`.
4. For a UI change, check both languages at phone and desktop widths. Include a demo screenshot.

Do not upload real reports, screenshots of customer dashboards, access keys, environment files, raw API responses or account identifiers. For sensitive problems use GitHub private vulnerability reporting if enabled. Otherwise ask the maintainer for a private channel without disclosing details.

## Design constraints

- The CLI may forecast and display costs. Never initiate payments or change a subscription.
- Keep the standard-library-only demo and explicit opt-in for messaging.
- Show shared traffic pools once. Document units and rounding for any new adapter.
- Explain assumptions and error behavior in both guides.


## Website checks

Run `python build_demo.py` from the repository root to regenerate the two demo dashboards from fictional fixtures. Never use your own report as a public demo. Files under `docs/` are published through GitHub Pages.

The calculator takes whole-hour renewal offsets and up to two decimal places. With Node installed, `python -m unittest -v` also compares browser and CLI forecasts for 506 deterministic cases. Test the English and Russian interfaces with a narrow viewport before publishing a UI change.
