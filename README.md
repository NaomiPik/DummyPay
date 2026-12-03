# DummyPay – Test Automation Framework

Automated UI, API, and integration testing for [DummyPay](https://dummypay.vercel.app/), a simulated financial wallet application. All balances and transactions are fictional; no real money is moved.

**Technology stack:** Python · pytest · Playwright · Requests · Supabase · GitHub Actions

**Repository:** [NaomiPik/DummyPay](https://github.com/NaomiPik/DummyPay)

## Project objectives

- Verify critical financial workflows, input validation, and error handling.
- Validate consistency between the user interface and backend data.
- Build reusable, maintainable automation using the Page Object Model (POM) and pytest fixtures.
- Support repeatable regression testing and automated execution through CI.
- Provide actionable test results and transparent documentation of known limitations.

## Test strategy

| Layer | Approach |
|---|---|
| UI | Verify user journeys, navigation, displayed data, and validation using Playwright and POM. |
| API | Validate backend operations through Supabase RPC functions and REST tables. |
| Integration | Compare UI data with backend responses, such as dashboard totals against `get_wallet_summary`. |

The suite includes smoke, regression, and negative scenarios. Backend responses serve as the reference for UI consistency checks; independent API assertions are also important for validating backend behavior.

### Test coverage

| Feature | Scope |
|---|---|
| Authentication | Login and password recovery |
| Navigation | Movement between application pages |
| Dashboard | Financial overview and displayed totals |
| Wallets | Wallet management and creation |
| Send Money | Transfer workflows and API operations |
| Currency Conversion | Currency exchange workflows |
| Transaction History | Transaction records and filters |
| Notifications | Notification functionality |
| Payment Cards | Card management scenarios (see collection limitation below) |
| Bank Accounts | Bank account functionality |
| Profile Settings | Account preferences and settings |

This table describes documented feature coverage, not a measured coverage percentage or a claim that every test passes.

## Technology choices

| Technology | Role and rationale |
|---|---|
| Python | Readable syntax and a strong testing ecosystem. |
| pytest | Fixtures, parametrization, markers, assertions, and test reporting. |
| Playwright | Browser automation with auto-waiting, browser contexts, and modern locator support. |
| Requests | Direct HTTP requests for API testing. |
| Supabase | Backend RPC and REST interfaces used by API helpers. |
| GitHub Actions | Automated test execution and report collection. |

## Framework architecture

```mermaid
flowchart TD
    T[pytest test suites] --> F[Shared fixtures]
    T --> P[Page Objects]
    T --> A[Backend API helpers]
    F --> P
    F --> U[UI authentication helper]
    U --> B[Playwright browser contexts]
    P --> B
    B --> D[DummyPay web application]
    A --> S[Supabase RPC and REST]
    D --> S
    T --> R[Test results and reports]
    C[GitHub Actions] --> T
```

Tests define expected behavior, Page Objects encapsulate locators and browser actions, fixtures prepare test dependencies, and backend helpers encapsulate API access. This separation reduces duplication and makes UI changes easier to maintain.

## Project structure

```text
DummyPay/
├── pages/                  # Page Objects: locators and actions
├── tests/                  # Test suites organized by feature
│   └── send_money/         # Send Money UI and API tests
├── utilities/
│   ├── backend/            # Supabase API clients and helpers
│   ├── consts.py           # Shared constants and RPC names
│   └── ui_auth.py          # Reusable UI authentication
├── utils/
│   └── supabase.py         # Password-reset session helper
├── .github/
│   └── workflows/          # GitHub Actions CI configuration
├── .env.example            # Environment variable names
├── config.py               # Environment-based configuration
├── conftest.py             # Shared pytest fixtures
├── pytest.ini              # Test discovery and markers
├── requirements.txt        # Python dependencies
└── README.md               # Project documentation
```

Backend helpers include `rpc`, `table`, `send_funds`, and `get_wallet_summary`.

## Getting started

### Prerequisites

- Git
- Python 3.11 or later (the documented CI environment uses Python 3.14; dependency compatibility may vary by version)
- Access to the DummyPay test environment and designated test accounts

### 1. Clone the repository

```bash
git clone https://github.com/NaomiPik/DummyPay.git
cd DummyPay
python -m venv .venv
```

### 2. Activate the virtual environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies and browser binaries

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
```

### 4. Configure the environment

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

Populate `.env` in the repository root with the authorized test configuration. Never commit credentials or the populated `.env` file.

| Variable | Purpose |
|---|---|
| `DUMMYPAY_USER`, `DUMMYPAY_PASS` | Account for login tests |
| `BACKEND_EMAIL`, `BACKEND_PASSWORD` | Main account for API and authenticated UI tests |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Supabase project URL and public anon key |
| `TRANSFER_RECIPIENT` | Recipient email; dependent transfer tests are skipped if missing, as documented |
| `TEST_RECIPIENT_EMAIL`, `TEST_RECIPIENT_PASSWORD` | Second account for two-user scenarios |
| `RESET_USER`, `RESET_PASS` | Password-reset test account |
| `WALLET_TEST_EMAIL`, `WALLET_TEST_PASSWORD` | Dedicated wallet-creation account |

Use fictional test data and dedicated test accounts only. Keep credentials and authentication state out of version control.

## Running tests

Run commands from the repository root with the virtual environment activated.

| Command | Purpose |
|---|---|
| `python -m pytest` | Run all collected tests |
| `python -m pytest -v` | Show individual test results |
| `python -m pytest -m smoke` | Run critical smoke checks |
| `python -m pytest -m regression` | Run tests marked as regression |
| `python -m pytest -m negative` | Run negative tests |
| `python -m pytest -m "not slow"` | Exclude slow tests |
| `python -m pytest tests/test_wallets.py` | Run a feature suite |
| `python -m pytest --headed` | Show the browser during UI tests |
| `python -m pytest --lf` | Rerun previously failed tests |
| `python -m pytest -k "conversion"` | Select tests by name |
| `python -m pytest --collect-only -q` | Inspect collected tests without executing them |

### Test markers

| Marker | Purpose |
|---|---|
| `smoke` | Fast checks of critical functionality |
| `regression` | Checks for regressions in existing behavior |
| `negative` | Invalid input and error-handling scenarios |
| `slow` | Tests requiring longer waits or execution |

Markers are registered in `pytest.ini`. Not every test has a marker, so a marker-based run does not necessarily cover the entire suite.

## Fixtures and authentication

Shared fixtures are defined in `conftest.py`.

| Fixture | Responsibility |
|---|---|
| `login_page` | Provide the login Page Object |
| `logged_in` | Prepare an authenticated UI session |
| `login_as(email, password)` | Authenticate using another designated test account |
| `wallet_creation_page` | Provide the dedicated wallet-creation test context |

Login tests exercise the real UI login flow. Other UI tests using the authentication fixtures reuse a login per account per test session through `utilities/ui_auth.py`. Each test receives a fresh browser context initialized with its own copy of the saved authentication state.

This isolates browser state, but does not isolate shared server-side account data.

The documented authentication mechanism refreshes saved state when its TTL expires or when the application rejects it. A second rejection raises an `AuthenticationError`.

| Setting | Effect |
|---|---|
| `AUTH_STATE_TTL_SECONDS` | Authentication refresh interval; default: 1500 seconds |
| `UI_AUTH_REUSE=0` | Disable reuse and perform UI login for each test when troubleshooting |

## Reports and failure analysis

Generate a self-contained HTML report and a JUnit XML report:

```bash
python -m pytest --html=reports/report.html --self-contained-html --junitxml=reports/junit.xml
```

For a smoke-only report, add `-m smoke` to the command.

The HTML report summarizes test names, passed/failed/skipped outcomes, execution durations, and failure messages. JUnit XML provides machine-readable results for CI tooling.

When investigating a failure, review the assertion or exception, verify the test data and environment, and compare UI behavior with the relevant API response. A failed test may indicate a product defect, an automation issue, or an environment problem.

## Continuous integration (CI)

The documented GitHub Actions workflow executes tests automatically according to the following triggers:

| Trigger | Suite |
|---|---|
| Pull request targeting `main` | Smoke tests |
| Push or merge to `main` | All except `slow` |
| Nightly (02:00 UTC) | All tests |
| Manual (`workflow_dispatch`) | Smoke, regression, or all |

Credentials are supplied through GitHub Secrets. Required missing secrets cause an early failure according to the original documentation.

HTML and JUnit reports and failure screenshots are documented as being retained for 14 days. Reports are uploaded as the `test-reports` artifact, including failed runs.

## Automation conventions

- Keep locators and page actions inside Page Objects; keep assertions and scenario logic in test files.
- Use descriptive test names, unique test IDs (e.g., `DASH-005`, `WAL-012`, `CON-009`), and docstrings explaining the test purpose.
- Use dynamic expected values from API responses or configuration instead of hard-coded balances and exchange rates.
- Represent API monetary amounts in minor units (`1000` = 10.00 for a currency with two decimal places); use `Decimal` for monetary calculations rather than `float`.
- Use reusable fixtures and independent test scenarios wherever possible.
- Prefer Playwright's locator-based auto-waiting and assertions to arbitrary fixed delays.
- Restore modified account preferences or other reversible state in a `finally` block where possible.
- Do not run state-changing tests in parallel against the same account. Browser-context isolation alone does not prevent backend data conflicts.

## Known limitations

| Item | Documented limitation / action |
|---|---|
| Payment card test discovery | `tests/test-payments_cards.py` is reported as not collected. Rename it to `test_payment_cards.py` to match the documented naming convention, and verify discovery with `--collect-only`. |
| Send Money | `SendMoney_012` is documented as `xfail`: the Back button on the Review step does not return to Amount. |
| Test data | Transfers and data-creation scenarios require suitable account balances and setup. |
| Shared backend state | Tests that modify the same account must not execute concurrently. |
| Marker coverage | Marker-filtered execution may omit unmarked tests. |

## Troubleshooting

| Symptom | Suggested action |
|---|---|
| Missing Python package | Activate `.venv` and run `python -m pip install -r requirements.txt`. |
| Browser executable missing | Run `python -m playwright install chromium`. |
| Authentication failure | Check the designated test credentials and environment configuration. |
| UI timeout | Rerun the affected test with `--headed` and inspect the locator, application state, and readiness conditions. |
| Test not collected | Run `python -m pytest --collect-only -q` and check `pytest.ini` and test naming. |
| Unexpected balance or account state | Verify the account setup and API response; check for interference from previous tests. |

## Project links

- [DummyPay application](https://dummypay.vercel.app/)
- [Source repository](https://github.com/NaomiPik/DummyPay)
- [GitHub Actions](https://github.com/NaomiPik/DummyPay/actions)

---

*This framework is intended for testing and educational purposes in a simulated financial environment.*
