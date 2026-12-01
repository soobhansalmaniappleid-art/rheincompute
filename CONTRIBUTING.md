# Contributing

Thanks for helping. Before opening a pull request:

1. Open an issue first for anything larger than a small fix, so we can agree on the approach.
2. Keep changes focused; one topic per pull request.
3. Run the checks: `python3 scripts/check-backend.py` from the repository root, and `npm test`,
   `npm run i18n:check` and `npm run build` in `frontend/`.
4. Portal text needs a German translation (`npm run i18n:check` lists missing ones).
5. Never commit secrets, real customer data or provider keys. Examples use `example.com` and
   placeholders.

The product never shows invented data: no fake metrics, prices, usage or uptime. Features that are
not connected say so instead of pretending.

By contributing you agree that your contribution is licensed under AGPL-3.0.
