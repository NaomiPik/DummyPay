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
| `.github/workflows/ci.yml` | CI: smoke on pull requests, full run after merge, nightly run, HTML report as artifact |
| `.env.example` | List of required environment variables (names only, no values) |

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (on macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m playwright install chromium
```

Copy `.env.example` to `.env` in the project root and fill in the values (`.env` is ignored by git; never commit it):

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

Markers: `smoke`, `regression`, `negative`, `slow` (registered in `pytest.ini`).

### HTML report

```bash
python -m pytest -m smoke --html=reports/report.html --self-contained-html --junitxml=reports/junit.xml
```

The report shows totals, passed/failed/skipped, duration, test names and failure messages.
In CI it is uploaded as the `test-reports` artifact on every run (also when tests fail).

### CI (GitHub Actions)

| Trigger | Tests |
|---|---|
| Pull request to `main` | `smoke` |
| Push / merge to `main` | everything except `slow` |
| Nightly (02:00 UTC) | everything |
| Manual (`workflow_dispatch`) | smoke, regression or all |

Credentials are read from GitHub Secrets; the run fails early if a required secret is missing.

## Authentication in UI tests

- `tests/test_login.py` is the only place where every test performs a real UI login (it is what is being tested).
- All other UI tests use the `logged_in` fixture: one real UI login per account per test session
  (`utilities/ui_auth.py`), then every test gets its **own fresh browser context** seeded with a private copy
  of that session. Tests cannot affect each other's browser state.
- The saved session is refreshed automatically after `AUTH_STATE_TTL_SECONDS` (default 1500) or when the
  application rejects it; a second rejection fails with a clear `AuthenticationError`.
- Another account: use the `login_as(email, password)` fixture (see `wallet_creation_page`).
- `UI_AUTH_REUSE=0` switches back to a UI login in every test (for troubleshooting).

## Conventions

- Every test has an ID (`DASH-005`, `WAL-012`, `CON-009`) and a docstring stating its purpose.
- Money is always in minor units in the API (`1000` = 10.00), and `Decimal` is used for calculations, never `float`.
- Tests compare the UI to values read from the API, and do not hard-code balances or exchange rates.
- A test that changes the account state (preferred currency, transfers) restores it in a `finally` block where possible.
- Tests that change state share one account, so do not run them in parallel against the same account.
