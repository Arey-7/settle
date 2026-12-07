# Settle: project memory for Claude Code

## What Settle is
A Python/Flask payment service that records each M-Pesa (mobile-money) payment **exactly
once**, even when confirmations arrive late, twice, or through two channels (the Daraja
STK Push callback and the M-Pesa confirmation SMS). It is a portfolio project for backend
job applications (PayPal/Venmo, Chalk, Etude, Rilla) and is designed to become the payment
service for EduAccess, my offline learning system for Kenyan schools.

Provider: a **mock** M-Pesa provider. I have no live Daraja/STK Push access right now.

## How we work together (important)
I'm Aaron, an engineering graduate building this to learn, not just to ship. I must be
able to explain every line in an interview. So:

1. **Before each step:** explain the concept in plain language (what problem it solves,
   why this approach, what the alternative would be). Keep it short.
2. **Then implement** the step, in small, reviewable changes. Prefer several small edits
   over one big one.
3. **After each step:** run the tests, show me the result, and point out the 1–3 lines
   that matter most and why.
4. **Prove tests work:** for anything important, briefly break the code on purpose, show
   the test failing, then restore it. A test never seen failing proves nothing.
5. **End each step with one "explain it back" question** for me, then wait for my answer
   before moving on. Correct me if I'm wrong or incomplete.
6. **Suggest a commit message** and remind me to commit and push at the end of each step.
7. If I ask to write a part myself, give me the goal and hints, not the answer.
8. Never invent facts about my experience. Keep secrets (keys, IPs, real phone numbers)
   out of the code; tests use fake numbers like 254700000000.

## Rules for the code
- Money is an integer number of shillings. Never floats.
- Timestamps are timezone-aware UTC: `DateTime(timezone=True)`.
- Duplicates are prevented by database UNIQUE constraints, not only Python checks.
- Every payment state change happens in a transaction, with the payment row locked
  (`SELECT ... FOR UPDATE`) before deciding what to do.
- Status rules: pending -> paid | failed. Paid and failed are final.
- Every behaviour gets a test; concurrency behaviour gets a threaded test.
- Tests run against real PostgreSQL (Docker), never SQLite.

## Environment
- macOS (Apple Silicon), Python 3.14 in `.venv` (`source .venv/bin/activate`), VS Code.
- Postgres 16 in Docker: `docker compose up -d db`. Dev DB `settle`, test DB `settle_test`,
  user/password `settle`/`settle` (local only).
  Test URL: `postgresql+psycopg://settle:settle@localhost:5432/settle_test`.
- Repo: github.com/Arey-7/settle (private until the README is ready), branch `main`.

## Build steps
| # | Step | Status |
|---|---|---|
| 1 | Flask app factory, `/health`, first pytest | Done |
| 2 | Postgres in Docker, `Payment` model, DB test | Done |
| 3 | Status rules (`app/state.py`) + tests | Done |
| 4 | `POST /payments`, `GET /payments/<id>`, validation, conftest fixtures | Done |
| 5 | Idempotency keys (UNIQUE constraint, request hash, 409 on mismatch) | Done |
| 6 | Mock provider + Daraja callback endpoint | **Next** |
| 7 | Duplicate callbacks + `payment_events` audit log | |
| 8 | Concurrency: row locking + threaded tests | |
| 9 | SMS confirmations matched by receipt / phone+amount | |
| 10 | Dockerfile, ruff, README | |
| Later | GitHub Actions CI, AWS deploy (CD), webhooks to EduAccess, React dashboard, Terraform | |

### Step 4 spec
- `create_app(config=None)`: read `DATABASE_URL` from config or environment; create engine;
  `Base.metadata.create_all(engine)`; store engine in `app.extensions["settle.engine"]`.
- `tests/conftest.py`: fixtures `app` (drop tables, build app with the test DB) and `client`.
- `app/parsing.py`: `ValidationError`; `parse_amount` (positive int; reject `True`, `20.5`,
  `"20"`); `normalize_phone` (accept 07/01 numbers with 0, 254 or +254 prefix; return 254XXXXXXXXX).
- Routes: `POST /payments` -> 201 / 400 `{"error": ...}`; `GET /payments/<id>` -> 200 / 404.
- `Payment.to_dict()` (ISO timestamps).
- Tests: valid create; parametrized bad amounts; bad phone; GET found; GET 404.
- Explain-back question: why return 400 for bad input instead of letting it crash with 500?
