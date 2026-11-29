# DummyPay – Test Automation

UI and API test automation for [DummyPay](https://dummypay.vercel.app), a simulated
wallet application (all balances are fictional, no real money is moved).

- **UI tests:** Python, pytest and Playwright, using the Page Object pattern.
- **API tests:** direct calls to the Supabase backend (RPC functions and REST tables).
- **Combined (integration) tests:** the API is treated as the source of truth, and the UI is
  verified against it (for example: the dashboard total equals `get_wallet_summary`).

## Project structure

| Path | Purpose |
|---|---|
| `pages/` | Page Objects: locators and actions for each page |
| `tests/` | Test files, one per page or feature |
| `utilities/backend/` | Supabase API helpers (`rpc`, `table`, `send_funds`, `get_wallet_summary`) |
| `utilities/consts.py` | Shared constants (currencies, RPC function names, symbols) |
| `config.py` | Settings read from environment variables |
| `conftest.py` | Shared fixtures: `login_page`, `logged_in` |
| `.github/workflows/ci.yml` | Runs the suite on every push and pull request to `main` |

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (on macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m playwright install chromium
```

Create a `.env` file in the project root (it is ignored by git; never commit it):

| Variable | Meaning |
|---|---|
| `DUMMYPAY_USER`, `DUMMYPAY_PASS` | Account used by the login tests |
| `BACKEND_EMAIL`, `BACKEND_PASSWORD` | Account used by the API tests and by the `logged_in` fixture |
| `TRANSFER_RECIPIENT` | Email of the account that receives money in the transfer tests (tests that need it are skipped if it is missing) |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Supabase project address and its public (anon) key |
| `RESET_USER`, `RESET_PASS` | Account used by the reset-password tests |

## Running the tests

```bash
python -m pytest                          # everything
python -m pytest -m smoke                 # fast critical checks
python -m pytest -m regression            # full regression
python -m pytest -m negative              # error handling and invalid input
python -m pytest tests/test_dashboard.py  # a single file
python -m pytest --headed                 # watch the browser
```

Markers: `smoke`, `regression`, `negative` (registered in `pytest.ini`).

## Conventions

- Every test has an ID (`DASH-005`, `WAL-012`, `CON-009`) and a docstring stating its purpose.
- Money is always in minor units in the API (`1000` = 10.00), and `Decimal` is used for calculations, never `float`.
- Tests compare the UI to values read from the API, and do not hard-code balances or exchange rates.
- A test that changes the account state (preferred currency, transfers) restores it in a `finally` block where possible.
- Tests that change state share one account, so do not run them in parallel against the same account.
